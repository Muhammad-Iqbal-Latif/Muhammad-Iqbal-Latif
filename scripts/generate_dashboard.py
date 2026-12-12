"""Generate live, themed, seamlessly looping GitHub dashboard SVGs.

Pulls real GitHub GraphQL and REST API data for Muhammad-Iqbal-Latif and
builds six custom SVG assets in assets/generated/:
  1. stats.svg          - Core telemetry KPIs (402x310)
  2. languages.svg      - Palette-harmonized radial language chart (402x310)
  3. contributions.svg  - 12-month heatmap + streaks + shimmer wave (820x286)
  4. serpent-trail.svg  - Signature Blue Serpent contribution circuit (820x176)
  5. activity.svg       - Recent public activity timeline (402x392)
  6. repos.svg          - Top repositories (pinned first, then stars) (402x392)

Uses only Python's standard library. Preserves last-good SVGs on API failure.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.tokens import (
    FONTS,
    MOTION,
    TOKENS,
    catmull_rom_to_bezier,
    esc,
    panel_frame_defs,
    svg_doc,
    truncate,
    write_svg_checked,
)

OUT_DIR = ROOT / "assets" / "generated"
DEFAULT_USERNAME = os.environ.get("GITHUB_USERNAME", "Muhammad-Iqbal-Latif")

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    followers { totalCount }
    repositories(
      privacy: PUBLIC
      ownerAffiliations: OWNER
      isFork: false
      first: 100
      orderBy: { field: STARGAZERS, direction: DESC }
    ) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        updatedAt
        isArchived
        primaryLanguage { name color }
        languages(first: 8, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          stargazerCount
          forkCount
          updatedAt
          isArchived
          primaryLanguage { name color }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
    pullRequests(states: [OPEN, MERGED, CLOSED]) { totalCount }
    issues(states: [OPEN, CLOSED]) { totalCount }
  }
}
"""


# =============================================================================
# API CLIENTS (GraphQL + REST with graceful fallback)
# =============================================================================
def _http_json(url: str, token: str | None = None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "TheBlueSerpent-ProfileDashboard/2.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data(username: str, token: str | None) -> dict[str, Any]:
    """Fetch complete dashboard data via GraphQL (when token exists) + REST events."""
    gql_user = None
    if token:
        res = _http_json(
            "https://api.github.com/graphql",
            token=token,
            payload={"query": GRAPHQL_QUERY, "variables": {"login": username}},
        )
        if res.get("errors") and not res.get("data", {}).get("user"):
            raise RuntimeError(f"GraphQL error: {res['errors']}")
        gql_user = (res.get("data") or {}).get("user")

    # Public events via REST (always works, even without GraphQL)
    events_raw: list[dict[str, Any]] = []
    try:
        events_raw = _http_json(
            f"https://api.github.com/users/{username}/events/public?per_page=30",
            token=token,
        )
    except Exception:
        events_raw = []

    if gql_user is None:
        # Full REST fallback when running without a token
        profile = _http_json(f"https://api.github.com/users/{username}", token=token)
        repos_rest = _http_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&sort=updated",
            token=token,
        )
        own_repos = [r for r in repos_rest if not r.get("fork")]
        own_repos.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("updated_at", "")), reverse=True)

        lang_totals: dict[str, int] = {}
        repo_nodes = []
        for r in own_repos:
            lang_name = r.get("language")
            if lang_name:
                lang_totals[lang_name] = lang_totals.get(lang_name, 0) + max(1, int(r.get("size", 1)))
            repo_nodes.append(
                {
                    "name": r.get("name", ""),
                    "description": r.get("description") or "",
                    "stars": int(r.get("stargazers_count", 0)),
                    "forks": int(r.get("forks_count", 0)),
                    "updated_at": r.get("updated_at", ""),
                    "language": lang_name or "",
                    "pinned": False,
                    "archived": bool(r.get("archived")),
                }
            )
        return {
            "synced": True,
            "updated_iso": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "stats": {
                "public_repos": int(profile.get("public_repos", len(repo_nodes))),
                "total_stars": sum(r["stars"] for r in repo_nodes),
                "followers": int(profile.get("followers", 0)),
                "commits_year": None,
                "pull_requests": None,
                "issues": None,
            },
            "languages": sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True),
            "calendar_weeks": [],
            "total_contributions": None,
            "repos": select_top_repos([], repo_nodes, username),
            "events": parse_events(events_raw, username),
        }

    # Parse GraphQL response
    repo_nodes_raw = (gql_user.get("repositories") or {}).get("nodes") or []
    pinned_raw = (gql_user.get("pinnedItems") or {}).get("nodes") or []

    lang_bytes: dict[str, int] = {}
    all_repos: list[dict[str, Any]] = []
    total_stars = 0
    for r in repo_nodes_raw:
        if not r:
            continue
        stars = int(r.get("stargazerCount", 0))
        total_stars += stars
        for edge in (r.get("languages") or {}).get("edges") or []:
            lname = (edge.get("node") or {}).get("name")
            size = int(edge.get("size", 0))
            if lname and size > 0:
                lang_bytes[lname] = lang_bytes.get(lname, 0) + size
        all_repos.append(
            {
                "name": r.get("name", ""),
                "description": r.get("description") or "",
                "stars": stars,
                "forks": int(r.get("forkCount", 0)),
                "updated_at": r.get("updatedAt", ""),
                "language": (r.get("primaryLanguage") or {}).get("name") or "",
                "pinned": False,
                "archived": bool(r.get("isArchived")),
            }
        )

    pinned_repos: list[dict[str, Any]] = []
    for r in pinned_raw:
        if not r or not r.get("name"):
            continue
        pinned_repos.append(
            {
                "name": r.get("name", ""),
                "description": r.get("description") or "",
                "stars": int(r.get("stargazerCount", 0)),
                "forks": int(r.get("forkCount", 0)),
                "updated_at": r.get("updatedAt", ""),
                "language": (r.get("primaryLanguage") or {}).get("name") or "",
                "pinned": True,
                "archived": bool(r.get("isArchived")),
            }
        )

    cc = gql_user.get("contributionsCollection") or {}
    cal = cc.get("contributionCalendar") or {}
    weeks = cal.get("weeks") or []
    commits_year = int(cc.get("totalCommitContributions", 0)) + int(
        cc.get("restrictedContributionsCount", 0)
    )

    return {
        "synced": True,
        "updated_iso": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "stats": {
            "public_repos": int((gql_user.get("repositories") or {}).get("totalCount", len(all_repos))),
            "total_stars": total_stars,
            "followers": int((gql_user.get("followers") or {}).get("totalCount", 0)),
            "commits_year": commits_year,
            "pull_requests": int((gql_user.get("pullRequests") or {}).get("totalCount", 0)),
            "issues": int((gql_user.get("issues") or {}).get("totalCount", 0)),
        },
        "languages": sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True),
        "calendar_weeks": weeks,
        "total_contributions": int(cal.get("totalContributions", 0)),
        "repos": select_top_repos(pinned_repos, all_repos, username),
        "events": parse_events(events_raw, username),
    }


def select_top_repos(
    pinned: list[dict[str, Any]], all_repos: list[dict[str, Any]], username: str
) -> list[dict[str, Any]]:
    """Select 4-5 best repositories: pinned first, then by stars and recency."""
    seen: set[str] = set()
    chosen: list[dict[str, Any]] = []
    for r in pinned:
        key = r["name"].lower()
        if key not in seen:
            seen.add(key)
            chosen.append(r)

    ranked = sorted(
        all_repos,
        key=lambda r: (
            0 if r.get("archived") else 1,
            0 if r["name"].lower() == username.lower() else 1,
            r["stars"],
            r["forks"],
            r["updated_at"],
        ),
        reverse=True,
    )
    for r in ranked:
        if len(chosen) >= 4:
            break
        key = r["name"].lower()
        if key not in seen:
            seen.add(key)
            chosen.append(r)
    return chosen[:4]


def relative_time(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        ts = dt.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        now = dt.datetime.now(dt.timezone.utc)
        delta = max(dt.timedelta(0), now - ts)
        secs = int(delta.total_seconds())
        if secs < 3600:
            return f"{max(1, secs // 60)}m ago"
        if secs < 86400:
            return f"{secs // 3600}h ago"
        days = secs // 86400
        if days < 30:
            return f"{days}d ago"
        return ts.strftime("%b %Y")
    except Exception:
        return iso_str[:10]


def parse_events(events_raw: list[dict[str, Any]], username: str) -> list[dict[str, str]]:
    """Convert raw GitHub public events into 5-6 concise timeline items."""
    out: list[dict[str, str]] = []
    for ev in events_raw:
        etype = ev.get("type", "")
        repo_full = (ev.get("repo") or {}).get("name", "")
        repo = repo_full.split("/")[-1] if "/" in repo_full else repo_full
        when = relative_time(ev.get("created_at", ""))
        payload = ev.get("payload") or {}

        if etype == "PushEvent":
            commits = payload.get("commits") or []
            n = int(payload.get("size") or len(commits) or 1)
            msg = (commits[0].get("message", "").splitlines()[0] if commits else "") or "Updated repository"
            branch = str(payload.get("ref", "")).replace("refs/heads/", "")
            out.append(
                {
                    "kind": "push",
                    "action": f"Push ({n})",
                    "repo": repo,
                    "detail": f"{branch}: {msg}" if branch else msg,
                    "when": when,
                }
            )
        elif etype == "PullRequestEvent":
            act = str(payload.get("action", "updated")).capitalize()
            pr = payload.get("pull_request") or {}
            title = pr.get("title") or "Pull request"
            out.append(
                {
                    "kind": "pr",
                    "action": f"PR {act.lower()}",
                    "repo": repo,
                    "detail": title,
                    "when": when,
                }
            )
        elif etype == "IssuesEvent":
            act = str(payload.get("action", "updated")).capitalize()
            issue = payload.get("issue") or {}
            out.append(
                {
                    "kind": "issue",
                    "action": f"Issue {act.lower()}",
                    "repo": repo,
                    "detail": issue.get("title") or "Issue update",
                    "when": when,
                }
            )
        elif etype == "CreateEvent":
            ref_type = payload.get("ref_type") or "repo"
            ref_name = payload.get("ref") or repo
            out.append(
                {
                    "kind": "create",
                    "action": f"New {ref_type}",
                    "repo": repo,
                    "detail": ref_name,
                    "when": when,
                }
            )
        elif etype == "ReleaseEvent":
            rel = payload.get("release") or {}
            tag = rel.get("tag_name") or "release"
            out.append(
                {
                    "kind": "release",
                    "action": "Release",
                    "repo": repo,
                    "detail": f"{tag} — {rel.get('name') or repo}",
                    "when": when,
                }
            )
        if len(out) >= 6:
            break
    return out


def compute_streaks(weeks: list[dict[str, Any]]) -> tuple[int, int, str]:
    """Compute (current_streak, longest_streak, peak_day_summary) from calendar weeks."""
    days: list[dict[str, Any]] = []
    for w in weeks:
        for d in w.get("contributionDays") or []:
            days.append(d)
    if not days:
        return (0, 0, "—")

    longest = 0
    run = 0
    peak_day = days[0]
    for d in days:
        c = int(d.get("contributionCount", 0))
        if c > int(peak_day.get("contributionCount", 0)):
            peak_day = d
        if c > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    # Current streak: allow today to be 0 if yesterday was active
    cur = 0
    idx = len(days) - 1
    if idx >= 0 and int(days[idx].get("contributionCount", 0)) == 0:
        idx -= 1
    while idx >= 0 and int(days[idx].get("contributionCount", 0)) > 0:
        cur += 1
        idx -= 1

    peak_c = int(peak_day.get("contributionCount", 0))
    if peak_c <= 0:
        peak_str = "0"
    else:
        try:
            pd = dt.date.fromisoformat(str(peak_day.get("date", "")))
            peak_str = f"{peak_c} ({pd.strftime('%b %d')})"
        except Exception:
            peak_str = str(peak_c)
    return (cur, longest, peak_str)


def fmt_num(val: int | None) -> str:
    if val is None:
        return "—"
    if val >= 10000:
        return f"{val / 1000:.1f}k"
    return f"{val:,}"


# =============================================================================
# BOOTSTRAP (ZERO FAKE NUMBERS) & TEST FIXTURE GENERATORS
# =============================================================================
def bootstrap_data() -> dict[str, Any]:
    """Honest pre-sync state with zero invented statistics."""
    today = dt.date.today()
    # Generate 52 empty calendar weeks so the heatmap structure is crisp & intentional
    start = today - dt.timedelta(days=52 * 7 - 1)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # align Sunday
    weeks = []
    cur = start
    for _ in range(52):
        wdays = []
        for wd in range(7):
            wdays.append({"date": cur.isoformat(), "contributionCount": 0, "weekday": wd})
            cur += dt.timedelta(days=1)
        weeks.append({"contributionDays": wdays})
    return {
        "synced": False,
        "updated_iso": "Awaiting first sync",
        "stats": {
            "public_repos": None,
            "total_stars": None,
            "followers": None,
            "commits_year": None,
            "pull_requests": None,
            "issues": None,
        },
        "languages": [],
        "calendar_weeks": weeks,
        "total_contributions": None,
        "repos": [],
        "events": [],
    }


def fixture_data() -> dict[str, Any]:
    """Deterministic populated dataset ONLY for local visual QA in scratch (never committed)."""
    today = dt.date(2026, 12, 13)
    start = today - dt.timedelta(days=52 * 7 - 1)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    weeks = []
    cur = start
    total = 0
    state = 20261213
    for w_idx in range(52):
        wdays = []
        for wd in range(7):
            state = (1664525 * state + 1013904223) & 0xFFFFFFFF
            r = state / 0xFFFFFFFF
            # Create organic clusters and an active recent streak
            if w_idx >= 50 and wd <= 4:
                cnt = 3 + int(r * 7)
            elif r < 0.36:
                cnt = 0
            elif r < 0.68:
                cnt = 1 + int(r * 3)
            elif r < 0.88:
                cnt = 4 + int(r * 5)
            else:
                cnt = 9 + int(r * 9)
            total += cnt
            wdays.append({"date": cur.isoformat(), "contributionCount": cnt, "weekday": wd})
            cur += dt.timedelta(days=1)
        weeks.append({"contributionDays": wdays})
    return {
        "synced": True,
        "updated_iso": "2026-12-13 00:00 UTC",
        "stats": {
            "public_repos": 14,
            "total_stars": 38,
            "followers": 27,
            "commits_year": 412,
            "pull_requests": 19,
            "issues": 11,
        },
        "languages": [
            ("Python", 184200),
            ("JavaScript", 112400),
            ("TypeScript", 68500),
            ("Shell", 39100),
            ("C", 28400),
            ("HTML", 16900),
            ("Dockerfile", 8200),
        ],
        "calendar_weeks": weeks,
        "total_contributions": total,
        "repos": [
            {
                "name": "DeepGuard",
                "description": "Explainable npm supply chain analyser combining diff analysis, static/dynamic checks, and CodeBERT.",
                "stars": 19,
                "forks": 4,
                "updated_at": "2026-12-11T14:20:00Z",
                "language": "Python",
                "pinned": True,
                "archived": False,
            },
            {
                "name": "Chess-Encryption-Document-System",
                "description": "Secure document vault using a custom symmetric cipher driven by chess piece movement keys.",
                "stars": 9,
                "forks": 2,
                "updated_at": "2026-09-18T10:15:00Z",
                "language": "Python",
                "pinned": True,
                "archived": False,
            },
            {
                "name": "Local-Gaming-Platform",
                "description": "Browser-based local multiplayer gaming platform built across frontend and backend in Node.js.",
                "stars": 6,
                "forks": 1,
                "updated_at": "2026-07-04T09:00:00Z",
                "language": "JavaScript",
                "pinned": False,
                "archived": False,
            },
            {
                "name": "wazuh-n8n-soc-playbooks",
                "description": "Automated IoC extraction and threat-intelligence enrichment workflows linking Wazuh and n8n.",
                "stars": 4,
                "forks": 1,
                "updated_at": "2026-11-28T16:40:00Z",
                "language": "Shell",
                "pinned": False,
                "archived": False,
            },
        ],
        "events": [
            {"kind": "push", "action": "Push (3)", "repo": "DeepGuard", "detail": "main: add attack-chain severity weighting", "when": "4h ago"},
            {"kind": "pr", "action": "PR merged", "repo": "DeepGuard", "detail": "CodeBERT diff tokeniser pipeline", "when": "2d ago"},
            {"kind": "push", "action": "Push (2)", "repo": "wazuh-n8n-playbooks", "detail": "main: enrich VirusTotal hash lookups", "when": "5d ago"},
            {"kind": "create", "action": "New tag", "repo": "DeepGuard", "detail": "v0.4.0-alpha", "when": "9d ago"},
            {"kind": "issue", "action": "Issue closed", "repo": "Local-Gaming-Platform", "detail": "WebSocket room reconnect edge case", "when": "14d ago"},
        ],
    }


# =============================================================================
# 1. CORE STATS SVG (assets/generated/stats.svg — 394x310, T = 8s)
# =============================================================================
def render_stats_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 310
    st = data["stats"]
    synced = data["synced"]

    def stat_icon(kind: str, col: str) -> str:
        s = f'fill="none" stroke="{col}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"'
        if kind == "repos":
            return f'<rect x="-7" y="-6" width="14" height="12" rx="2" {s}/><line x1="-7" y1="-2" x2="7" y2="-2" {s}/>'
        if kind == "stars":
            return f'<polygon points="0,-7.5 2.2,-2.4 7.5,-2.4 3.2,1.1 4.8,6.5 0,3.2 -4.8,6.5 -3.2,1.1 -7.5,-2.4 -2.2,-2.4" {s}/>'
        if kind == "followers":
            return f'<circle cx="-2.5" cy="-2.5" r="3" {s}/><path d="M-8,6 C-8,2.5 -5.5,1 -2.5,1 C0.5,1 3,2.5 3,6" {s}/><circle cx="4.5" cy="-2" r="2.2" {s}/>'
        if kind == "commits":
            return f'<circle cx="0" cy="0" r="3.4" {s}/><line x1="-8" y1="0" x2="-3.4" y2="0" {s}/><line x1="3.4" y1="0" x2="8" y2="0" {s}/>'
        if kind == "prs":
            return f'<circle cx="-4.5" cy="-4.5" r="2.3" {s}/><circle cx="-4.5" cy="4.5" r="2.3" {s}/><circle cx="4.5" cy="4.5" r="2.3" {s}/><path d="M-4.5,-2.2 V2.2 M4.5,2.2 V-1.5 C4.5,-3.5 3,-4.5 1,-4.5 H-2" {s}/>'
        return f'<circle cx="0" cy="0" r="6.8" {s}/><circle cx="0" cy="0" r="2.1" fill="{col}"/>'

    metrics = [
        ("Public Repos", fmt_num(st["public_repos"]), "repos", t["serpent_teal"]),
        ("Total Stars", fmt_num(st["total_stars"]), "stars", t["bronze_bright"]),
        ("Followers", fmt_num(st["followers"]), "followers", t["serpent_azure"]),
        ("Commits (Year)", fmt_num(st["commits_year"]), "commits", t["serpent_teal"]),
        ("Pull Requests", fmt_num(st["pull_requests"]), "prs", t["serpent_azure"]),
        ("Issues", fmt_num(st["issues"]), "issues", t["bronze"]),
    ]

    tiles = []
    tile_w, tile_h = 172, 68
    for idx, (label, val, icon_k, col) in enumerate(metrics):
        col_i = idx % 2
        row_i = idx // 2
        tx = 18 + col_i * (tile_w + 14)
        ty = 60 + row_i * (tile_h + 12)
        delay = -((idx * 1.33) % 8.0)
        tiles.append(
            f'<g>'
            f'<rect x="{tx}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="9" '
            f'fill="{t["bg_surface"]}" stroke="{t["border_hairline"]}" stroke-opacity="0.10" stroke-width="1"/>'
            f'<line class="st-bar" pathLength="1" x1="{tx+12}" y1="{ty+1.5}" x2="{tx+tile_w-12}" y2="{ty+1.5}" '
            f'stroke="{col}" stroke-width="2" stroke-linecap="round" style="animation-delay:{delay:.2f}s"/>'
            f'<g class="st-ico" transform="translate({tx+26}, {ty+34})" style="animation-delay:{delay:.2f}s">'
            f'<circle cx="0" cy="0" r="14" fill="{col}" opacity="0.11"/>'
            f'{stat_icon(icon_k, col)}</g>'
            f'<text x="{tx+49}" y="{ty+33}" font-family="{FONTS["mono"]}" font-size="20" font-weight="700" fill="{t["text_marble"]}">{esc(val)}</text>'
            f'<text x="{tx+49}" y="{ty+53}" font-family="{FONTS["sans"]}" font-size="12" fill="{t["text_secondary"]}">{esc(label)}</text>'
            f"</g>"
        )

    status_txt = f"SYNCED · {data['updated_iso'][:10]}" if synced else "AWAITING SYNC"
    status_col = t["serpent_teal"] if synced else t["bronze_bright"]
    dot_cx = w - 18 - int(len(status_txt) * 7.1) - 10

    defs = f"""{panel_frame_defs('st')}
  <clipPath id="st-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = f"""
  .st-dot {{ animation: stPulse 4s ease-in-out infinite; }}
  @keyframes stPulse {{ 0%, 100% {{ opacity: 0.40; }} 50% {{ opacity: 1; }} }}
  .st-ico {{ animation: stIco 8s ease-in-out infinite; }}
  @keyframes stIco {{ 0%, 100% {{ opacity: 0.78; }} 50% {{ opacity: 1; }} }}
  .st-bar {{ stroke-dasharray: 0.30 0.70; animation: stSlide 8s linear infinite; }}
  @keyframes stSlide {{ 0% {{ stroke-dashoffset: 1; }} 100% {{ stroke-dashoffset: 0; }} }}"""

    body = f"""<g clip-path="url(#st-clip)">
  <rect width="{w}" height="{h}" fill="url(#st-bg)"/>
  <text x="18" y="34" font-family="{FONTS['mono']}" font-size="12.5" font-weight="600" letter-spacing="1.0" fill="{t['serpent_teal']}">CORE TELEMETRY</text>
  <circle class="st-dot" cx="{dot_cx}" cy="29.5" r="3.4" fill="{status_col}"/>
  <text x="{w-18}" y="34" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" fill="{t['text_muted']}">{esc(status_txt)}</text>
  <line x1="18" y1="46" x2="{w-18}" y2="46" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>
  {''.join(tiles)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#st-rim)" stroke-width="1.2"/>
</g>"""

    return svg_doc(
        w,
        h,
        "GitHub Core Statistics",
        "Core GitHub telemetry: public repositories, total stars, followers, yearly commits, pull requests, and issues.",
        defs,
        css,
        body,
    )


# =============================================================================
# 2. LANGUAGE BREAKDOWN SVG (assets/generated/languages.svg — 394x310, T = 12s)
# =============================================================================
def render_languages_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 310
    langs = data.get("languages") or []
    palette = [t["chart_1"], t["chart_2"], t["chart_3"], t["chart_4"], t["chart_5"], t["chart_6"]]

    cx, cy, radius = 100.0, 174.0, 60.0
    circ = 2.0 * math.pi * radius

    segments_svg = []
    legend_svg = []
    center_top = "SYNC"
    center_bot = "PENDING"

    if langs:
        total = sum(sz for _, sz in langs) or 1
        top = list(langs[:5])
        if len(langs) > 5:
            rest = sum(sz for _, sz in langs[5:])
            if rest > 0:
                top.append(("Other", rest))

        top_name, top_sz = top[0]
        center_top = truncate(top_name, 10)
        center_bot = f"{(top_sz / total) * 100:.1f}%"

        offset_acc = 0.0
        for idx, (name, sz) in enumerate(top):
            frac = sz / total
            pct = frac * 100.0
            col = palette[idx] if name != "Other" else t["chart_other"]
            seg_len = max(2.0, frac * circ - 2.6)
            segments_svg.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="none" '
                f'stroke="{col}" stroke-width="14" stroke-dasharray="{seg_len:.2f} {circ:.2f}" '
                f'stroke-dashoffset="{-offset_acc:.2f}" transform="rotate(-90 {cx:.1f} {cy:.1f})"/>'
            )
            offset_acc += frac * circ

            ry = 76 + idx * 36
            bar_max = 172.0
            bar_w = max(8.0, bar_max * frac)
            delay = -(idx * 1.0)
            legend_svg.append(
                f'<g>'
                f'<circle cx="198" cy="{ry}" r="4.2" fill="{col}"/>'
                f'<text x="210" y="{ry+4.5}" font-family="{FONTS["sans"]}" font-size="12.8" font-weight="500" fill="{t["text_marble"]}">{esc(truncate(name, 13))}</text>'
                f'<text x="{w-18}" y="{ry+4.5}" text-anchor="end" font-family="{FONTS["mono"]}" font-size="12" fill="{t["text_secondary"]}">{pct:.1f}%</text>'
                f'<rect x="194" y="{ry+11}" width="{bar_max:.0f}" height="5" rx="2.5" fill="{t["bg_elevated"]}"/>'
                f'<rect class="lg-bar" x="194" y="{ry+11}" width="{bar_w:.1f}" height="5" rx="2.5" fill="{col}" style="animation-delay:{delay:.1f}s"/>'
                f"</g>"
            )
    else:
        segments_svg.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="none" '
            f'stroke="{t["serpent_deep"]}" stroke-width="12" stroke-dasharray="14 8" opacity="0.55"/>'
        )
        legend_svg.append(
            f'<text x="204" y="154" font-family="{FONTS["sans"]}" font-size="13.5" font-weight="600" fill="{t["text_marble"]}">Language Telemetry</text>'
            f'<text x="204" y="176" font-family="{FONTS["sans"]}" font-size="12.5" fill="{t["text_secondary"]}">Populated automatically</text>'
            f'<text x="204" y="195" font-family="{FONTS["sans"]}" font-size="12.5" fill="{t["text_secondary"]}">from live repository</text>'
            f'<text x="204" y="214" font-family="{FONTS["sans"]}" font-size="12.5" fill="{t["text_secondary"]}">byte counts via Actions.</text>'
        )

    defs = f"""{panel_frame_defs('lg')}
  <clipPath id="lg-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = """
  .lg-orbit { stroke-dasharray: 0.16 0.84; animation: lgSpin 12s linear infinite; }
  @keyframes lgSpin { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .lg-bar { animation: lgBreath 6s ease-in-out infinite; }
  @keyframes lgBreath { 0%, 100% { opacity: 0.78; } 50% { opacity: 1; } }"""

    body = f"""<g clip-path="url(#lg-clip)">
  <rect width="{w}" height="{h}" fill="url(#lg-bg)"/>
  <text x="18" y="34" font-family="{FONTS['mono']}" font-size="12.5" font-weight="600" letter-spacing="1.0" fill="{t['bronze_bright']}">LANGUAGE SPECTRUM</text>
  <text x="{w-18}" y="34" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" fill="{t['text_muted']}">BY CODEBASE VOLUME</text>
  <line x1="18" y1="46" x2="{w-18}" y2="46" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>

  <!-- Radial Donut Chart + Looping Orbital Halo -->
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius+13:.1f}" fill="none" stroke="{t['border_hairline']}" stroke-opacity="0.08" stroke-width="1"/>
  <circle class="lg-orbit" pathLength="1" cx="{cx:.1f}" cy="{cy:.1f}" r="{radius+13:.1f}" fill="none" stroke="{t['serpent_teal']}" stroke-width="1.8" stroke-linecap="round"/>
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="none" stroke="{t['bg_elevated']}" stroke-width="14"/>
  {''.join(segments_svg)}
  <text x="{cx:.1f}" y="{cy-3:.1f}" text-anchor="middle" font-family="{FONTS['display']}" font-size="16" font-weight="600" fill="{t['text_marble']}">{esc(center_top)}</text>
  <text x="{cx:.1f}" y="{cy+17:.1f}" text-anchor="middle" font-family="{FONTS['mono']}" font-size="13" font-weight="600" fill="{t['serpent_teal']}">{esc(center_bot)}</text>

  <!-- Ranked Breakdown Bars -->
  {''.join(legend_svg)}

  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#lg-rim)" stroke-width="1.2"/>
</g>"""

    return svg_doc(
        w,
        h,
        "Repository Language Breakdown",
        "Palette-derived radial chart and ranked breakdown of repository programming languages.",
        defs,
        css,
        body,
    )


# =============================================================================
# 3. CONTRIBUTION HEATMAP SVG (assets/generated/contributions.svg — 800x286, T=8s)
# =============================================================================
def _heat_level(count: int, max_c: int) -> int:
    if count <= 0:
        return 0
    if max_c <= 4:
        return min(4, count)
    ratio = count / max(1, max_c)
    if ratio <= 0.25:
        return 1
    if ratio <= 0.50:
        return 2
    if ratio <= 0.78:
        return 3
    return 4


def render_contributions_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 800, 286
    weeks = (data.get("calendar_weeks") or [])[-52:]
    total_c = data.get("total_contributions")
    cur_s, long_s, peak_s = compute_streaks(weeks) if data.get("synced") else (None, None, "—")

    max_c = 0
    for wk in weeks:
        for d in wk.get("contributionDays") or []:
            max_c = max(max_c, int(d.get("contributionCount", 0)))

    heat_colors = [t["heat_0"], t["heat_1"], t["heat_2"], t["heat_3"], t["heat_4"]]

    # Build 52x7 cells grouped into 16 smooth looping shimmer buckets (GPU-friendly)
    buckets: list[list[str]] = [[] for _ in range(16)]
    x0, y0 = 32.0, 118.0
    cell, step = 11.2, 14.15
    month_marks: list[tuple[float, str]] = []
    seen_months: set[str] = set()

    for wi, wk in enumerate(weeks):
        days = wk.get("contributionDays") or []
        if days:
            d0 = str(days[0].get("date", ""))
            if len(d0) >= 7:
                ym = d0[:7]
                if ym not in seen_months:
                    seen_months.add(ym)
                    try:
                        m_lbl = dt.date.fromisoformat(d0).strftime("%b")
                        month_marks.append((x0 + wi * step, m_lbl))
                    except Exception:
                        pass
        for d in days:
            wd = int(d.get("weekday", 0))
            cnt = int(d.get("contributionCount", 0))
            lvl = _heat_level(cnt, max_c)
            cx = x0 + wi * step
            cy = y0 + wd * step
            b_idx = (wi + wd) % 16
            stroke = f' stroke="{t["serpent_teal"]}" stroke-opacity="0.22" stroke-width="0.6"' if lvl >= 3 else ""
            buckets[b_idx].append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2.6" '
                f'fill="{heat_colors[lvl]}"{stroke}/>'
            )

    # Space month labels cleanly (all >= 22.5px -> 10.13px at 360px mobile)
    month_els = []
    last_mx = -100.0
    for mx, mlbl in month_marks:
        if mx - last_mx >= 90.0 and mx <= w - 215:
            month_els.append(
                f'<text x="{mx:.1f}" y="258" font-family="{FONTS["mono"]}" font-size="22.5" fill="{t["text_muted"]}">{esc(mlbl)}</text>'
            )
            last_mx = mx

    kpis = [
        ("12-MO TOTAL", fmt_num(total_c), t["text_marble"]),
        ("STREAK", f"{cur_s}d" if cur_s is not None else "—", t["ember"] if (cur_s or 0) > 0 else t["bronze_bright"]),
        ("LONGEST", f"{long_s}d" if long_s is not None else "—", t["serpent_teal"]),
        ("PEAK DAY", peak_s, t["bronze_bright"]),
    ]
    kpi_els = []
    kw = (w - 64) / 4.0
    for idx, (lbl, val, col) in enumerate(kpis):
        kx = 32 + idx * kw
        if idx > 0:
            kpi_els.append(
                f'<line x1="{kx-10:.1f}" y1="24" x2="{kx-10:.1f}" y2="86" '
                f'stroke="{t["border_hairline"]}" stroke-opacity="0.10"/>'
            )
        kpi_els.append(
            f'<text x="{kx:.1f}" y="46" font-family="{FONTS["mono"]}" font-size="22.5" fill="{t["text_muted"]}">{esc(lbl)}</text>'
            f'<text x="{kx:.1f}" y="82" font-family="{FONTS["mono"]}" font-size="26" font-weight="700" fill="{col}">{esc(val)}</text>'
        )

    bucket_groups = []
    for bi, rects in enumerate(buckets):
        delay = -(bi * 0.5)
        bucket_groups.append(
            f'<g class="hm-w" style="animation-delay:{delay:.1f}s">{"".join(rects)}</g>'
        )

    swatches = []
    sx_start = w - 144
    for si, hc in enumerate(heat_colors):
        swatches.append(
            f'<rect x="{sx_start + si*22}" y="242" width="15" height="15" rx="3" fill="{hc}" '
            f'stroke="{t["border_hairline"]}" stroke-opacity="0.12" stroke-width="0.8"/>'
        )

    defs = f"""{panel_frame_defs('hm')}
  <clipPath id="hm-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  <clipPath id="hm-grid-clip"><rect x="28" y="114" width="744" height="106" rx="6"/></clipPath>"""
    css = f"""
  .hm-w {{ animation: hmWave 8s ease-in-out infinite; }}
  @keyframes hmWave {{
    0%, 100% {{ opacity: 0.78; }}
    22% {{ opacity: 1; }}
    48% {{ opacity: 0.78; }}
  }}
  .hm-sweep {{ animation: hmSheen 8s {MOTION['ease_sweep']} infinite; }}
  @keyframes hmSheen {{
    0%, 14% {{ transform: translateX(-180px); opacity: 0; }}
    24% {{ opacity: 1; }}
    62% {{ transform: translateX(880px); opacity: 0; }}
    100% {{ transform: translateX(880px); opacity: 0; }}
  }}"""

    body = f"""<g clip-path="url(#hm-clip)">
  <rect width="{w}" height="{h}" fill="url(#hm-bg)"/>
  {''.join(kpi_els)}
  <line x1="32" y1="100" x2="{w-32}" y2="100" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>

  <!-- 52-Week Heatmap Grid + Shimmer Wave -->
  <g clip-path="url(#hm-grid-clip)">
    {''.join(bucket_groups)}
    <rect class="hm-sweep" x="0" y="110" width="140" height="118" fill="url(#hm-sheen)" transform="skewX(-18)"/>
  </g>

  <!-- Month Markers & Intensity Scale (all >= 22.5px -> >= 10px at 360px mobile) -->
  {''.join(month_els)}
  {''.join(swatches)}

  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#hm-rim)" stroke-width="1.4"/>
</g>"""

    return svg_doc(
        w,
        h,
        "12-Month Contribution Activity Heatmap",
        "Animated 52-week contribution calendar with total contributions, current streak, longest streak, and peak day.",
        defs,
        css,
        body,
    )


# =============================================================================
# 4. SIGNATURE SERPENT CONTRIBUTION TRAIL (serpent-trail.svg — 800x176, T=12s)
# =============================================================================
def render_serpent_trail_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 800, 176
    weeks = (data.get("calendar_weeks") or [])[-52:]
    max_c = max(
        (int(d.get("contributionCount", 0)) for wk in weeks for d in (wk.get("contributionDays") or [])),
        default=0,
    )
    heat_colors = [t["heat_0"], t["heat_1"], t["heat_2"], t["heat_3"], t["heat_4"]]

    x0, y0 = 32.0, 62.0
    step_x, step_y = 14.15, 13.0
    cells_svg = []
    # Pick 10 anchor waypoints across the 52 weeks biased toward the highest contribution row in each 5-week slice
    upper_way: list[tuple[float, float]] = []
    lower_way: list[tuple[float, float]] = []
    peak_nodes: list[tuple[float, float]] = []

    for wi, wk in enumerate(weeks):
        days = wk.get("contributionDays") or []
        for d in days:
            wd = int(d.get("weekday", 0))
            cnt = int(d.get("contributionCount", 0))
            lvl = _heat_level(cnt, max_c)
            cx = x0 + wi * step_x
            cy = y0 + wd * step_y
            op = 0.45 if lvl == 0 else (0.55 + lvl * 0.11)
            cells_svg.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="9.5" height="8.5" rx="2" '
                f'fill="{heat_colors[lvl]}" opacity="{op:.2f}"/>'
            )

    slices = 7
    for si in range(slices):
        lo = int(si * len(weeks) / slices)
        hi = max(lo + 1, int((si + 1) * len(weeks) / slices))
        best_wi, best_wd, best_c = (lo + hi) // 2, (1 if si % 2 == 0 else 5), -1
        for wi in range(lo, min(hi, len(weeks))):
            for d in weeks[wi].get("contributionDays") or []:
                c = int(d.get("contributionCount", 0))
                if c > best_c:
                    best_c = c
                    best_wi = wi
                    best_wd = int(d.get("weekday", 3))
        px = x0 + best_wi * step_x + 4.75
        py = y0 + best_wd * step_y + 4.25
        # Keep closed loop undulating gracefully across upper and lower lanes
        uy = y0 + (1.2 if si % 2 == 0 else 4.6) * step_y + 4.25
        if best_c > 0:
            uy = 0.65 * py + 0.35 * uy
            peak_nodes.append((px, py))
        upper_way.append((px, uy))

    # Build smooth closed circuit: left->right undulating wave, sweeping smoothly back below
    for si in range(slices - 1, -1, -1):
        px = upper_way[si][0]
        ly = y0 + (5.5 if si % 2 == 0 else 2.2) * step_y + 4.25
        lower_way.append((px, ly))

    circuit_pts = upper_way + lower_way
    circuit_d = catmull_rom_to_bezier(circuit_pts, closed=True)

    glow_nodes = []
    for idx, (px, py) in enumerate(peak_nodes[:8]):
        delay = -(idx * 1.5)
        glow_nodes.append(
            f'<g class="st-pk" style="animation-delay:{delay:.1f}s">'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="{t["serpent_teal"]}" opacity="0.22"/>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="{t["bronze_bright"]}"/>'
            f"</g>"
        )

    defs = f"""{panel_frame_defs('sn')}
  <linearGradient id="sn-body" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{t['serpent_teal']}"/>
    <stop offset="50%" stop-color="{t['serpent_cyan']}"/>
    <stop offset="100%" stop-color="{t['serpent_azure']}"/>
  </linearGradient>
  <clipPath id="sn-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>"""

    css = """
  .sn-tail { stroke-dasharray: 0.22 0.78; animation: snGlide 12s linear infinite; }
  .sn-core { stroke-dasharray: 0.14 0.86; animation: snGlide 12s linear infinite; }
  .sn-head { stroke-dasharray: 0.025 0.975; animation: snGlide 12s linear -0.06s infinite; }
  @keyframes snGlide { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .st-pk { animation: pkPulse 6s ease-in-out infinite; }
  @keyframes pkPulse { 0%, 100% { opacity: 0.45; } 50% { opacity: 1; } }"""

    body = f"""<g clip-path="url(#sn-clip)">
  <rect width="{w}" height="{h}" fill="url(#sn-bg)"/>
  <text x="32" y="38" font-family="{FONTS['mono']}" font-size="22.5" font-weight="600" fill="{t['serpent_teal']}">SERPENT TRAIL</text>
  <text x="{w-32}" y="38" text-anchor="end" font-family="{FONTS['mono']}" font-size="22.5" fill="{t['text_muted']}">52-WEEK CIRCUIT</text>

  <!-- Contribution Terrain -->
  <g>{''.join(cells_svg)}</g>

  <!-- Faint Circuit Track -->
  <path d="{circuit_d}" fill="none" stroke="{t['serpent_teal']}" stroke-opacity="0.16" stroke-width="1.6"/>

  <!-- Living Blue Serpent Gliding Seamlessly Around the Closed Circuit -->
  <path class="sn-tail" pathLength="1" d="{circuit_d}" fill="none" stroke="{t['serpent_azure']}" stroke-width="9" stroke-linecap="round" opacity="0.24"/>
  <path class="sn-core" pathLength="1" d="{circuit_d}" fill="none" stroke="url(#sn-body)" stroke-width="4.4" stroke-linecap="round"/>
  <path class="sn-head" pathLength="1" d="{circuit_d}" fill="none" stroke="{t['text_marble']}" stroke-width="6.4" stroke-linecap="round"/>
  <path class="sn-head" pathLength="1" d="{circuit_d}" fill="none" stroke="{t['bronze_bright']}" stroke-width="3.0" stroke-linecap="round"/>

  <!-- Illuminated Peak Contribution Nodes -->
  {''.join(glow_nodes)}

  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#sn-rim)" stroke-width="1.4"/>
</g>"""

    return svg_doc(
        w,
        h,
        "The Blue Serpent Contribution Trail",
        "Signature animated Blue Serpent gliding continuously in a seamless loop across the 52-week contribution terrain.",
        defs,
        css,
        body,
    )


# =============================================================================
# 5. RECENT ACTIVITY FEED (assets/generated/activity.svg — 394x392, T = 8s)
# =============================================================================
def render_activity_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 392
    events = (data.get("events") or [])[:5]
    synced = data.get("synced", False)

    kind_col = {
        "push": t["serpent_teal"],
        "pr": t["serpent_azure"],
        "create": t["bronze_bright"],
        "release": t["bronze_bright"],
        "issue": t["ember"],
    }

    rows = []
    if events:
        step = 62
        y_start = 74
        spine_d = f"M28,{y_start} V{y_start + (len(events) - 1) * step}"
        rows.append(
            f'<path d="{spine_d}" stroke="{t["serpent_teal"]}" stroke-opacity="0.24" stroke-width="2" fill="none"/>'
            f'<path class="ac-flow" pathLength="1" d="{spine_d}" stroke="url(#ac-serpent)" stroke-width="2.6" stroke-linecap="round" fill="none"/>'
        )
        for idx, ev in enumerate(events):
            ry = y_start + idx * step
            col = kind_col.get(ev.get("kind", "push"), t["serpent_teal"])
            delay = -(idx * 0.8)
            action_s = truncate(ev.get("action", ""), 14)
            repo_s = truncate(ev.get("repo", ""), 18)
            detail = truncate(ev.get("detail", ""), 36)
            rows.append(
                f'<g>'
                f'<circle class="ac-nd" cx="28" cy="{ry}" r="8.5" fill="{col}" opacity="0.18" style="animation-delay:{delay:.1f}s"/>'
                f'<circle cx="28" cy="{ry}" r="4.2" fill="{t["bg_base"]}" stroke="{col}" stroke-width="2"/>'
                f'<rect x="46" y="{ry-19}" width="{w-64}" height="50" rx="8" fill="{t["bg_surface"]}" '
                f'stroke="{t["border_hairline"]}" stroke-opacity="0.09" stroke-width="1"/>'
                f'<text x="58" y="{ry-1}" font-family="{FONTS["sans"]}" font-size="12.5" font-weight="600" fill="{t["text_marble"]}">'
                f'{esc(action_s)}<tspan fill="{t["text_muted"]}"> · </tspan>'
                f'<tspan fill="{col}">{esc(repo_s)}</tspan></text>'
                f'<text x="{w-28}" y="{ry-1}" text-anchor="end" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["text_muted"]}">{esc(ev.get("when", ""))}</text>'
                f'<text x="58" y="{ry+19}" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["text_secondary"]}">{esc(detail)}</text>'
                f"</g>"
            )
    else:
        msg_title = "Awaiting First Workflow Sync" if not synced else "Quiet Public Stream"
        msg_1 = "Scheduled Actions pull the latest" if not synced else "Recent work is active in private"
        msg_2 = "commits, PRs, issues, and releases" if not synced else "labs and university security repos."
        msg_3 = "every 6 hours automatically." if not synced else "Public events will appear here."
        rows.append(
            f'<rect x="20" y="96" width="{w-40}" height="180" rx="10" fill="{t["bg_surface"]}" '
            f'stroke="{t["border_hairline"]}" stroke-opacity="0.10"/>'
            f'<circle class="ac-nd" cx="197" cy="144" r="14" fill="{t["serpent_teal"]}" opacity="0.20"/>'
            f'<circle cx="197" cy="144" r="5" fill="{t["serpent_teal"]}"/>'
            f'<text x="197" y="182" text-anchor="middle" font-family="{FONTS["display"]}" font-size="18" font-weight="600" fill="{t["text_marble"]}">{esc(msg_title)}</text>'
            f'<text x="197" y="208" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["text_secondary"]}">{esc(msg_1)}</text>'
            f'<text x="197" y="227" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["text_secondary"]}">{esc(msg_2)}</text>'
            f'<text x="197" y="246" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["text_secondary"]}">{esc(msg_3)}</text>'
        )

    defs = f"""{panel_frame_defs('ac')}
  <clipPath id="ac-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = """
  .ac-flow { stroke-dasharray: 0.22 0.78; animation: acSlide 8s linear infinite; }
  @keyframes acSlide { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .ac-nd { animation: acPulse 4s ease-in-out infinite; }
  @keyframes acPulse { 0%, 100% { opacity: 0.14; } 50% { opacity: 0.42; } }"""

    body = f"""<g clip-path="url(#ac-clip)">
  <rect width="{w}" height="{h}" fill="url(#ac-bg)"/>
  <text x="18" y="34" font-family="{FONTS['mono']}" font-size="12.5" font-weight="600" letter-spacing="1.0" fill="{t['serpent_teal']}">RECENT ACTIVITY</text>
  <text x="{w-18}" y="34" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" fill="{t['text_muted']}">PUBLIC TIMELINE</text>
  <line x1="18" y1="46" x2="{w-18}" y2="46" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>
  {''.join(rows)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#ac-rim)" stroke-width="1.2"/>
</g>"""

    return svg_doc(
        w,
        h,
        "Recent Public GitHub Activity",
        "Animated vertical timeline of the latest public commits, pull requests, issues, and releases.",
        defs,
        css,
        body,
    )


# =============================================================================
# 6. TOP REPOSITORIES (assets/generated/repos.svg — 394x392, T = 10s)
# =============================================================================
def render_repos_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 392
    repos = (data.get("repos") or [])[:4]
    synced = data.get("synced", False)

    lang_dot_map = {
        "Python": t["chart_1"],
        "JavaScript": t["chart_3"],
        "TypeScript": t["chart_2"],
        "Shell": t["chart_5"],
        "C": t["chart_4"],
        "C++": t["chart_4"],
        "Go": t["serpent_cyan"],
        "Rust": t["chart_6"],
    }

    cards = []
    if repos:
        n = len(repos)
        avail = 320
        gap = 10
        card_h = min(92, int((avail - gap * (n - 1)) / n))
        y_cur = 58
        for idx, r in enumerate(repos):
            l_name = r.get("language") or "Code"
            l_col = lang_dot_map.get(l_name, t["serpent_teal"])
            name = truncate(r.get("name", ""), 24)
            desc = truncate(r.get("description") or "Security tooling and engineering repository.", 45)
            stars = int(r.get("stars", 0))
            forks = int(r.get("forks", 0))
            upd = relative_time(r.get("updated_at", ""))
            pin_badge = ""
            if r.get("pinned"):
                pin_badge = (
                    f'<rect x="{w-86}" y="{y_cur+10}" width="58" height="18" rx="4" '
                    f'fill="{t["bg_elevated"]}" stroke="{t["bronze"]}" stroke-opacity="0.45" stroke-width="0.9"/>'
                    f'<text x="{w-57}" y="{y_cur+22.5}" text-anchor="middle" font-family="{FONTS["mono"]}" '
                    f'font-size="11.5" fill="{t["bronze_bright"]}">PIN</text>'
                )
            delay = -(idx * 2.5)
            cards.append(
                f'<g>'
                f'<rect x="18" y="{y_cur}" width="{w-36}" height="{card_h}" rx="9" '
                f'fill="{t["bg_surface"]}" stroke="{t["border_hairline"]}" stroke-opacity="0.10" stroke-width="1"/>'
                f'<rect x="18" y="{y_cur+10}" width="3" height="{card_h-20}" rx="1.5" fill="{l_col}"/>'
                f'<text x="30" y="{y_cur+24}" font-family="{FONTS["sans"]}" font-size="13.8" font-weight="600" fill="{t["text_marble"]}">{esc(name)}</text>'
                f'{pin_badge}'
                f'<text x="30" y="{y_cur+44}" font-family="{FONTS["sans"]}" font-size="12" fill="{t["text_secondary"]}">{esc(desc)}</text>'
                f'<circle cx="34" cy="{y_cur+card_h-13}" r="3.6" fill="{l_col}"/>'
                f'<text x="44" y="{y_cur+card_h-9}" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["text_secondary"]}">{esc(truncate(l_name, 11))}</text>'
                f'<text x="150" y="{y_cur+card_h-9}" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["bronze_bright"]}">★ {stars}</text>'
                f'<text x="218" y="{y_cur+card_h-9}" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["serpent_azure"]}">⑂ {forks}</text>'
                f'<text x="{w-28}" y="{y_cur+card_h-9}" text-anchor="end" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["text_muted"]}">{esc(upd)}</text>'
                f'<rect class="rp-sheen" x="18" y="{y_cur}" width="96" height="{card_h}" fill="url(#rp-sheen)" '
                f'transform="skewX(-18)" style="animation-delay:{delay:.1f}s"/>'
                f"</g>"
            )
            y_cur += card_h + gap
    else:
        title = "Awaiting Repository Sync" if not synced else "Public Repositories"
        line1 = "Pinned and top-starred repositories" if not synced else "Active security research and FYP"
        line2 = "render here automatically on the" if not synced else "repositories are tracked here as"
        line3 = "first GitHub Actions run." if not synced else "public releases are published."
        cards.append(
            f'<rect x="20" y="96" width="{w-40}" height="180" rx="10" fill="{t["bg_surface"]}" '
            f'stroke="{t["border_hairline"]}" stroke-opacity="0.10"/>'
            f'<polygon points="197,128 211,136 211,152 197,160 183,152 183,136" fill="none" stroke="{t["bronze_bright"]}" stroke-width="1.6"/>'
            f'<text x="197" y="184" text-anchor="middle" font-family="{FONTS["display"]}" font-size="18" font-weight="600" fill="{t["text_marble"]}">{esc(title)}</text>'
            f'<text x="197" y="210" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["text_secondary"]}">{esc(line1)}</text>'
            f'<text x="197" y="229" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["text_secondary"]}">{esc(line2)}</text>'
            f'<text x="197" y="248" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["text_secondary"]}">{esc(line3)}</text>'
        )

    defs = f"""{panel_frame_defs('rp')}
  <clipPath id="rp-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = f"""
  .rp-sheen {{ animation: rpSweep 10s {MOTION['ease_sweep']} infinite; }}
  @keyframes rpSweep {{
    0%, 20% {{ transform: translateX(-160px); opacity: 0; }}
    30% {{ opacity: 1; }}
    52% {{ transform: translateX(460px); opacity: 0; }}
    100% {{ transform: translateX(460px); opacity: 0; }}
  }}"""

    body = f"""<g clip-path="url(#rp-clip)">
  <rect width="{w}" height="{h}" fill="url(#rp-bg)"/>
  <text x="18" y="34" font-family="{FONTS['mono']}" font-size="12.5" font-weight="600" letter-spacing="1.0" fill="{t['bronze_bright']}">TOP REPOSITORIES</text>
  <text x="{w-18}" y="34" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" fill="{t['text_muted']}">PINNED &amp; STARRED</text>
  <line x1="18" y1="46" x2="{w-18}" y2="46" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>
  {''.join(cards)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#rp-rim)" stroke-width="1.2"/>
</g>"""

    return svg_doc(
        w,
        h,
        "Top GitHub Repositories",
        "Pinned and top-starred repositories with primary language, stars, forks, and recent update timestamp.",
        defs,
        css,
        body,
    )


def render_all(data: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "stats.svg": render_stats_svg(data),
        "languages.svg": render_languages_svg(data),
        "contributions.svg": render_contributions_svg(data),
        "serpent-trail.svg": render_serpent_trail_svg(data),
        "activity.svg": render_activity_svg(data),
        "repos.svg": render_repos_svg(data),
    }
    for name, content in files.items():
        sz = write_svg_checked(str(out_dir / name), content)
        print(f"Wrote {out_dir / name} ({sz:,} bytes)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate themed GitHub profile dashboard SVGs.")
    parser.add_argument("--username", default=DEFAULT_USERNAME)
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    parser.add_argument(
        "--mode",
        choices=("live", "bootstrap", "fixture"),
        default="live",
        help="'live' pulls GitHub API; 'bootstrap' writes honest pre-sync SVGs; 'fixture' is for local visual QA only.",
    )
    args = parser.parse_args()
    out_dir = Path(args.out_dir)

    if args.mode == "bootstrap":
        render_all(bootstrap_data(), out_dir)
        return 0
    if args.mode == "fixture":
        render_all(fixture_data(), out_dir)
        return 0

    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN") or None
    try:
        data = fetch_github_data(args.username, token)
    except Exception as exc:
        # Graceful fallback: preserve last-good SVGs without failing destructively
        existing = list(out_dir.glob("*.svg"))
        print(f"WARNING: GitHub API fetch failed ({exc}).", file=sys.stderr)
        if len(existing) >= 6:
            print("Keeping last-good generated SVGs untouched.", file=sys.stderr)
            return 0
        print("No existing SVGs found; writing clean pre-sync bootstrap state.", file=sys.stderr)
        render_all(bootstrap_data(), out_dir)
        return 0

    render_all(data, out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
