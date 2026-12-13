"""Generate live, Aegean Greek marble GitHub dashboard SVGs.

Pulls real GitHub GraphQL and REST API data for Muhammad-Iqbal-Latif and
builds five lean, ultra-fast custom SVG tablets in assets/generated/:
  1. stats.svg         - Core telemetry KPIs (394x298, paired left)
  2. languages.svg     - Palette-derived radial language chart (394x298, paired right)
  3. contributions.svg - 12-month heatmap + streaks + living Greek Serpent trail (800x294)
  4. activity.svg      - Recent public activity timeline (394x382, paired left)
  5. repos.svg         - Top pinned/starred repositories (394x382, paired right)

Strictly uses ONLY the 5 canonical palette tokens from scripts/tokens.py.
Uses Python standard library only. Preserves last-good SVGs on API failure.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.tokens import (
    FONTS,
    TOKENS,
    catmull_rom_to_bezier,
    esc,
    marble_panel_defs,
    meander_pattern_def,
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


def _http_json(url: str, token: str | None = None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "TheBlueSerpent-AegeanDashboard/3.0",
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

    events_raw: list[dict[str, Any]] = []
    try:
        events_raw = _http_json(
            f"https://api.github.com/users/{username}/events/public?per_page=30",
            token=token,
        )
    except Exception:
        events_raw = []

    if gql_user is None:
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
            "events": parse_events(events_raw),
        }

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
        "events": parse_events(events_raw),
    }


def select_top_repos(
    pinned: list[dict[str, Any]], all_repos: list[dict[str, Any]], username: str
) -> list[dict[str, Any]]:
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
        secs = int(max(dt.timedelta(0), now - ts).total_seconds())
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


def parse_events(events_raw: list[dict[str, Any]]) -> list[dict[str, str]]:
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
            out.append({"kind": "push", "action": f"Push ({n})", "repo": repo, "detail": f"{branch}: {msg}" if branch else msg, "when": when})
        elif etype == "PullRequestEvent":
            act = str(payload.get("action", "updated")).lower()
            pr = payload.get("pull_request") or {}
            out.append({"kind": "pr", "action": f"PR {act}", "repo": repo, "detail": pr.get("title") or "Pull request", "when": when})
        elif etype == "IssuesEvent":
            act = str(payload.get("action", "updated")).lower()
            issue = payload.get("issue") or {}
            out.append({"kind": "issue", "action": f"Issue {act}", "repo": repo, "detail": issue.get("title") or "Issue update", "when": when})
        elif etype == "CreateEvent":
            ref_type = payload.get("ref_type") or "repo"
            ref_name = payload.get("ref") or repo
            out.append({"kind": "create", "action": f"New {ref_type}", "repo": repo, "detail": ref_name, "when": when})
        elif etype == "ReleaseEvent":
            rel = payload.get("release") or {}
            tag = rel.get("tag_name") or "release"
            out.append({"kind": "release", "action": "Release", "repo": repo, "detail": f"{tag} — {rel.get('name') or repo}", "when": when})
        if len(out) >= 5:
            break
    return out


def compute_streaks(weeks: list[dict[str, Any]]) -> tuple[int, int, str]:
    days = [d for wk in weeks for d in (wk.get("contributionDays") or [])]
    if not days:
        return (0, 0, "—")
    longest = run = 0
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


def bootstrap_data() -> dict[str, Any]:
    today = dt.date.today()
    start = today - dt.timedelta(days=52 * 7 - 1)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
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
        "updated_iso": "Awaiting sync",
        "stats": {"public_repos": None, "total_stars": None, "followers": None, "commits_year": None, "pull_requests": None, "issues": None},
        "languages": [],
        "calendar_weeks": weeks,
        "total_contributions": None,
        "repos": [],
        "events": [],
    }


def fixture_data() -> dict[str, Any]:
    """Deterministic populated dataset ONLY for local visual QA (never committed as fake stats)."""
    today = dt.date(2026, 12, 13)
    start = today - dt.timedelta(days=52 * 7 - 1)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    weeks = []
    cur = start
    total = 0
    state = 20261213
    for wi in range(52):
        wdays = []
        for wd in range(7):
            state = (1664525 * state + 1013904223) & 0xFFFFFFFF
            r = state / 0xFFFFFFFF
            if wi >= 50 and wd <= 4:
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
        "stats": {"public_repos": 14, "total_stars": 38, "followers": 27, "commits_year": 412, "pull_requests": 19, "issues": 11},
        "languages": [("Python", 184200), ("JavaScript", 112400), ("TypeScript", 68500), ("Shell", 39100), ("C", 28400), ("HTML", 16900)],
        "calendar_weeks": weeks,
        "total_contributions": total,
        "repos": [
            {"name": "DeepGuard", "description": "Explainable npm supply chain analyser combining diff checks and CodeBERT.", "stars": 19, "forks": 4, "updated_at": "2026-12-11T14:20:00Z", "language": "Python", "pinned": True, "archived": False},
            {"name": "Chess-Encryption-Vault", "description": "Secure document vault keyed by chess piece movement patterns.", "stars": 9, "forks": 2, "updated_at": "2026-09-18T10:15:00Z", "language": "Python", "pinned": True, "archived": False},
            {"name": "Local-Gaming-Platform", "description": "Browser-based local gaming platform built across Node.js.", "stars": 6, "forks": 1, "updated_at": "2026-07-04T09:00:00Z", "language": "JavaScript", "pinned": False, "archived": False},
            {"name": "wazuh-n8n-soc-playbooks", "description": "Automated IoC extraction and threat-intel workflows in Wazuh and n8n.", "stars": 4, "forks": 1, "updated_at": "2026-11-28T16:40:00Z", "language": "Shell", "pinned": False, "archived": False},
        ],
        "events": [
            {"kind": "push", "action": "Push (3)", "repo": "DeepGuard", "detail": "main: attack-chain severity scoring", "when": "4h ago"},
            {"kind": "pr", "action": "PR merged", "repo": "DeepGuard", "detail": "CodeBERT diff tokeniser pipeline", "when": "2d ago"},
            {"kind": "push", "action": "Push (2)", "repo": "wazuh-n8n-playbooks", "detail": "main: enrich hash lookups", "when": "5d ago"},
            {"kind": "create", "action": "New tag", "repo": "DeepGuard", "detail": "v0.4.0-alpha", "when": "9d ago"},
            {"kind": "issue", "action": "Issue closed", "repo": "Local-Gaming-Platform", "detail": "Room reconnect edge case", "when": "14d ago"},
        ],
    }


# =============================================================================
# 1. CORE STATS TABLET (394x298, paired left, master loop T = 8s)
# =============================================================================
def render_stats_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 298
    st = data["stats"]
    synced = data["synced"]

    def icon(kind: str, col: str) -> str:
        s = f'fill="none" stroke="{col}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
        if kind == "repos":
            return f'<rect x="-7" y="-5.5" width="14" height="11" rx="2" {s}/><line x1="-7" y1="-1.5" x2="7" y2="-1.5" {s}/>'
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
        ("Public Repos", fmt_num(st["public_repos"]), "repos", t["navy"]),
        ("Total Stars", fmt_num(st["total_stars"]), "stars", t["tangerine"]),
        ("Followers", fmt_num(st["followers"]), "followers", t["slate"]),
        ("Commits (Year)", fmt_num(st["commits_year"]), "commits", t["tangerine"]),
        ("Pull Requests", fmt_num(st["pull_requests"]), "prs", t["navy"]),
        ("Issues", fmt_num(st["issues"]), "issues", t["slate"]),
    ]

    tiles = []
    tile_w, tile_h = 172, 65
    for idx, (label, val, ik, col) in enumerate(metrics):
        ci, ri = idx % 2, idx // 2
        tx = 18 + ci * (tile_w + 14)
        ty = 56 + ri * (tile_h + 12)
        delay = -((idx * 1.33) % 8.0)
        icon_fg = t["tangerine"] if col == t["tangerine"] else t["cream"]
        tiles.append(
            f'<g>'
            f'<rect x="{tx}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="9" '
            f'fill="{t["bg_sand"]}" stroke="{t["border_stone"]}" stroke-width="1"/>'
            f'<line class="st-bar" pathLength="1" x1="{tx+12}" y1="{ty+1.5}" x2="{tx+tile_w-12}" y2="{ty+1.5}" '
            f'stroke="{col}" stroke-width="2.2" stroke-linecap="round" style="animation-delay:{delay:.2f}s"/>'
            f'<g class="st-ico" transform="translate({tx+25}, {ty+33})" style="animation-delay:{delay:.2f}s">'
            f'<circle cx="0" cy="0" r="14" fill="{t["navy"]}"/>'
            f'{icon(ik, icon_fg)}</g>'
            f'<text x="{tx+48}" y="{ty+32}" font-family="{FONTS["mono"]}" font-size="20" font-weight="700" fill="{t["navy"]}">{esc(val)}</text>'
            f'<text x="{tx+48}" y="{ty+51}" font-family="{FONTS["sans"]}" font-size="12" font-weight="500" fill="{t["slate"]}">{esc(label)}</text>'
            f"</g>"
        )

    status_txt = f"SYNCED · {data['updated_iso'][:10]}" if synced else "AWAITING SYNC"
    dot_cx = w - 18 - int(len(status_txt) * 7.1) - 10

    defs = f"""{marble_panel_defs('st')}
  <clipPath id="st-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = """
  .st-dot { animation: stP 4s ease-in-out infinite; }
  @keyframes stP { 0%, 100% { opacity: 0.40; } 50% { opacity: 1; } }
  .st-ico { animation: stI 8s ease-in-out infinite; }
  @keyframes stI { 0%, 100% { opacity: 0.86; } 50% { opacity: 1; } }
  .st-bar { stroke-dasharray: 0.30 0.70; animation: stS 8s linear infinite; }
  @keyframes stS { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }"""

    body = f"""<g clip-path="url(#st-clip)">
  <rect width="{w}" height="{h}" fill="url(#st-bg)"/>
  <text x="18" y="33" font-family="{FONTS['mono']}" font-size="12.5" font-weight="700" letter-spacing="1.0" fill="{t['navy']}">I · CORE TELEMETRY</text>
  <circle class="st-dot" cx="{dot_cx}" cy="28.5" r="3.5" fill="{t['tangerine']}"/>
  <text x="{w-18}" y="33" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" font-weight="600" fill="{t['slate']}">{esc(status_txt)}</text>
  <line x1="18" y1="44" x2="{w-18}" y2="44" stroke="{t['border_stone']}" stroke-width="1"/>
  {''.join(tiles)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#st-rim)" stroke-width="1.3"/>
</g>"""

    return svg_doc(w, h, "GitHub Core Statistics", "Core GitHub telemetry in the Warm Cream, Sand, Deep Navy, and Tangerine theme.", defs, css, body)


# =============================================================================
# 2. LANGUAGE SPECTRUM TABLET (394x298, paired right, master loop T = 12s)
# =============================================================================
def render_languages_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 298
    langs = data.get("languages") or []
    palette = [t["chart_1"], t["chart_2"], t["chart_3"], t["chart_4"], t["chart_5"], t["chart_6"]]

    cx, cy, radius = 98.0, 168.0, 58.0
    circ = 2.0 * math.pi * radius
    segments_svg, legend_svg = [], []
    center_top, center_bot = "SYNC", "PENDING"

    if langs:
        total = sum(sz for _, sz in langs) or 1
        top = list(langs[:5])
        if len(langs) > 5:
            rest = sum(sz for _, sz in langs[5:])
            if rest > 0:
                top.append(("Other", rest))
        center_top = truncate(top[0][0], 10)
        center_bot = f"{(top[0][1] / total) * 100:.1f}%"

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

            ry = 72 + idx * 35
            bar_max = 172.0
            bar_w = max(8.0, bar_max * frac)
            delay = -(idx * 1.0)
            legend_svg.append(
                f'<g>'
                f'<circle cx="198" cy="{ry}" r="4.2" fill="{col}"/>'
                f'<text x="210" y="{ry+4.5}" font-family="{FONTS["sans"]}" font-size="12.5" font-weight="600" fill="{t["navy"]}">{esc(truncate(name, 13))}</text>'
                f'<text x="{w-18}" y="{ry+4.5}" text-anchor="end" font-family="{FONTS["mono"]}" font-size="12" font-weight="600" fill="{t["slate"]}">{pct:.1f}%</text>'
                f'<rect x="194" y="{ry+11}" width="{bar_max:.0f}" height="5.5" rx="2.7" fill="{t["bg_sand"]}"/>'
                f'<rect class="lg-bar" x="194" y="{ry+11}" width="{bar_w:.1f}" height="5.5" rx="2.7" fill="{col}" style="animation-delay:{delay:.1f}s"/>'
                f"</g>"
            )
    else:
        segments_svg.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="none" '
            f'stroke="{t["slate"]}" stroke-width="12" stroke-dasharray="14 8" opacity="0.45"/>'
        )
        legend_svg.append(
            f'<text x="198" y="148" font-family="{FONTS["display"]}" font-size="16" font-weight="700" fill="{t["navy"]}">Language Telemetry</text>'
            f'<text x="198" y="170" font-family="{FONTS["sans"]}" font-size="12.5" fill="{t["slate"]}">Populated automatically</text>'
            f'<text x="198" y="189" font-family="{FONTS["sans"]}" font-size="12.5" fill="{t["slate"]}">from live repository</text>'
            f'<text x="198" y="208" font-family="{FONTS["sans"]}" font-size="12.5" fill="{t["slate"]}">volume via Actions.</text>'
        )

    defs = f"""{marble_panel_defs('lg')}
  <clipPath id="lg-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = """
  .lg-orbit { stroke-dasharray: 0.16 0.84; animation: lgS 12s linear infinite; }
  @keyframes lgS { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .lg-bar { animation: lgB 6s ease-in-out infinite; }
  @keyframes lgB { 0%, 100% { opacity: 0.80; } 50% { opacity: 1; } }"""

    body = f"""<g clip-path="url(#lg-clip)">
  <rect width="{w}" height="{h}" fill="url(#lg-bg)"/>
  <text x="18" y="33" font-family="{FONTS['mono']}" font-size="12.5" font-weight="700" letter-spacing="1.0" fill="{t['navy']}">II · LANGUAGES</text>
  <text x="{w-18}" y="33" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" font-weight="600" fill="{t['slate']}">BY CODE VOLUME</text>
  <line x1="18" y1="44" x2="{w-18}" y2="44" stroke="{t['border_stone']}" stroke-width="1"/>

  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius+12:.1f}" fill="none" stroke="{t['border_stone']}" stroke-width="1"/>
  <circle class="lg-orbit" pathLength="1" cx="{cx:.1f}" cy="{cy:.1f}" r="{radius+12:.1f}" fill="none" stroke="{t['tangerine']}" stroke-width="2" stroke-linecap="round"/>
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="none" stroke="{t['bg_sand']}" stroke-width="14"/>
  {''.join(segments_svg)}
  <text x="{cx:.1f}" y="{cy-3:.1f}" text-anchor="middle" font-family="{FONTS['display']}" font-size="16" font-weight="700" fill="{t['navy']}">{esc(center_top)}</text>
  <text x="{cx:.1f}" y="{cy+16:.1f}" text-anchor="middle" font-family="{FONTS['mono']}" font-size="13" font-weight="700" fill="{t['ink_accent_text']}">{esc(center_bot)}</text>

  {''.join(legend_svg)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#lg-rim)" stroke-width="1.3"/>
</g>"""

    return svg_doc(w, h, "Repository Language Breakdown", "Palette-derived radial chart and ranked volume breakdown of repository languages.", defs, css, body)


# =============================================================================
# 3. CONTRIBUTION HEATMAP + LIVING SERPENT TRAIL (800x294, master loop T = 12s)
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
    w, h = 800, 294
    weeks = (data.get("calendar_weeks") or [])[-52:]
    total_c = data.get("total_contributions")
    cur_s, long_s, peak_s = compute_streaks(weeks) if data.get("synced") else (None, None, "—")

    max_c = max(
        (int(d.get("contributionCount", 0)) for wk in weeks for d in (wk.get("contributionDays") or [])),
        default=0,
    )
    heat_colors = [t["heat_0"], t["heat_1"], t["heat_2"], t["heat_3"], t["heat_4"]]

    buckets: list[list[str]] = [[] for _ in range(12)]
    x0, y0 = 32.0, 120.0
    cell, step = 11.2, 14.15
    month_marks: list[tuple[float, str]] = []
    seen_months: set[str] = set()

    for wi, wk in enumerate(weeks):
        days = wk.get("contributionDays") or []
        if days:
            d0 = str(days[0].get("date", ""))
            if len(d0) >= 7 and d0[:7] not in seen_months:
                seen_months.add(d0[:7])
                try:
                    month_marks.append((x0 + wi * step, dt.date.fromisoformat(d0).strftime("%b")))
                except Exception:
                    pass
        for d in days:
            wd = int(d.get("weekday", 0))
            cnt = int(d.get("contributionCount", 0))
            lvl = _heat_level(cnt, max_c)
            cx = x0 + wi * step
            cy = y0 + wd * step
            b_idx = (wi + wd) % 12
            buckets[b_idx].append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2.6" '
                f'fill="{heat_colors[lvl]}" stroke="{t["cream"]}" stroke-opacity="0.35" stroke-width="0.5"/>'
            )

    # Integrated closed sinusoidal Greek Serpent path weaving gracefully across peak days!
    upper_way, lower_way = [], []
    slices = 7
    for si in range(slices):
        lo = int(si * len(weeks) / slices)
        hi = max(lo + 1, int((si + 1) * len(weeks) / slices))
        best_wi, best_wd, best_c = (lo + hi) // 2, (1 if si % 2 == 0 else 5), -1
        for wi in range(lo, min(hi, len(weeks))):
            for d in weeks[wi].get("contributionDays") or []:
                c = int(d.get("contributionCount", 0))
                if c > best_c:
                    best_c, best_wi, best_wd = c, wi, int(d.get("weekday", 3))
        px = x0 + best_wi * step + cell / 2
        uy = y0 + (1.3 if si % 2 == 0 else 4.7) * step + cell / 2
        if best_c > 0:
            uy = 0.55 * (y0 + best_wd * step + cell / 2) + 0.45 * uy
        upper_way.append((px, uy))
    for si in range(slices - 1, -1, -1):
        px = upper_way[si][0]
        ly = y0 + (5.4 if si % 2 == 0 else 1.8) * step + cell / 2
        lower_way.append((px, ly))
    serpent_d = catmull_rom_to_bezier(upper_way + lower_way, closed=True)

    month_els = []
    last_mx = -100.0
    for mx, mlbl in month_marks:
        if mx - last_mx >= 90.0 and mx <= w - 215:
            month_els.append(
                f'<text x="{mx:.1f}" y="264" font-family="{FONTS["mono"]}" font-size="22.5" font-weight="600" fill="{t["slate"]}">{esc(mlbl)}</text>'
            )
            last_mx = mx

    kpis = [
        ("12-MO TOTAL", fmt_num(total_c), t["navy"]),
        ("STREAK", f"{cur_s}d" if cur_s is not None else "—", t["ink_accent_text"]),
        ("LONGEST", f"{long_s}d" if long_s is not None else "—", t["navy"]),
        ("PEAK DAY", peak_s, t["ink_accent_text"]),
    ]
    kpi_els = []
    kw = (w - 64) / 4.0
    for idx, (lbl, val, col) in enumerate(kpis):
        kx = 32 + idx * kw
        if idx > 0:
            kpi_els.append(f'<line x1="{kx-10:.1f}" y1="26" x2="{kx-10:.1f}" y2="88" stroke="{t["border_stone"]}" stroke-width="1"/>')
        kpi_els.append(
            f'<text x="{kx:.1f}" y="48" font-family="{FONTS["mono"]}" font-size="22.5" font-weight="600" fill="{t["slate"]}">{esc(lbl)}</text>'
            f'<text x="{kx:.1f}" y="84" font-family="{FONTS["mono"]}" font-size="26" font-weight="700" fill="{col}">{esc(val)}</text>'
        )

    bucket_groups = [
        f'<g class="hm-w" style="animation-delay:{-(bi * 0.5):.1f}s">{"".join(rects)}</g>'
        for bi, rects in enumerate(buckets)
    ]

    swatches = [
        f'<rect x="{w - 144 + si * 22}" y="248" width="15" height="15" rx="3" fill="{hc}" stroke="{t["navy"]}" stroke-opacity="0.18" stroke-width="0.8"/>'
        for si, hc in enumerate(heat_colors)
    ]

    defs = f"""{marble_panel_defs('hm')}
  <clipPath id="hm-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  <clipPath id="hm-grid-clip"><rect x="28" y="116" width="744" height="106" rx="6"/></clipPath>
  {meander_pattern_def('hm-key', t['navy'], opacity=0.16, width=24.0, height=8.0, stroke_width=1.05)}"""

    # Master loop T = 12s; wave = 6s, serpent glide = 12s (both divide 12s cleanly!)
    css = """
  .hm-w { animation: hmWave 6s ease-in-out infinite; }
  @keyframes hmWave { 0%, 100% { opacity: 0.82; } 25% { opacity: 1; } 55% { opacity: 0.82; } }
  .hm-snake-body { stroke-dasharray: 0.16 0.84; animation: snGlide 12s linear infinite; }
  .hm-snake-head { stroke-dasharray: 0.022 0.978; animation: snGlide 12s linear -0.04s infinite; }
  @keyframes snGlide { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }"""

    body = f"""<g clip-path="url(#hm-clip)">
  <rect width="{w}" height="{h}" fill="url(#hm-bg)"/>
  <rect x="24" y="8" width="{w-48}" height="8" fill="url(#hm-key)"/>
  {''.join(kpi_els)}
  <line x1="32" y1="102" x2="{w-32}" y2="102" stroke="{t['border_stone']}" stroke-width="1"/>

  <g clip-path="url(#hm-grid-clip)">
    {''.join(bucket_groups)}
    <!-- Living Greek Serpent Gliding Over Contribution Terrain -->
    <path d="{serpent_d}" fill="none" stroke="{t['navy']}" stroke-opacity="0.10" stroke-width="1.5"/>
    <path class="hm-snake-body" pathLength="1" d="{serpent_d}" fill="none" stroke="{t['navy']}" stroke-width="5.2" stroke-linecap="round" opacity="0.72"/>
    <path class="hm-snake-body" pathLength="1" d="{serpent_d}" fill="none" stroke="{t['tangerine']}" stroke-width="2.2" stroke-linecap="round" opacity="0.92"/>
    <path class="hm-snake-head" pathLength="1" d="{serpent_d}" fill="none" stroke="{t['tangerine']}" stroke-width="7.2" stroke-linecap="round"/>
    <path class="hm-snake-head" pathLength="1" d="{serpent_d}" fill="none" stroke="{t['cream']}" stroke-width="2.8" stroke-linecap="round"/>
  </g>

  {''.join(month_els)}
  {''.join(swatches)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#hm-rim)" stroke-width="1.5"/>
</g>"""

    return svg_doc(
        w,
        h,
        "12-Month Contribution Heatmap and Serpent Trail",
        "Animated 52-week contribution heatmap with total contributions, streaks, peak day, and a gliding Greek serpent trail.",
        defs,
        css,
        body,
    )


# =============================================================================
# 4. RECENT ACTIVITY TIMELINE (394x382, paired left, master loop T = 8s)
# =============================================================================
def render_activity_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 382
    events = (data.get("events") or [])[:5]
    synced = data.get("synced", False)

    kind_col = {
        "push": t["navy"],
        "pr": t["tangerine"],
        "create": t["slate"],
        "release": t["tangerine"],
        "issue": t["ink_accent_text"],
    }

    rows = []
    if events:
        step = 61
        y_start = 72
        spine_d = f"M28,{y_start} V{y_start + (len(events) - 1) * step}"
        rows.append(
            f'<path d="{spine_d}" stroke="{t["border_stone"]}" stroke-width="2.2" fill="none"/>'
            f'<path class="ac-flow" pathLength="1" d="{spine_d}" stroke="url(#ac-navy-accent)" stroke-width="2.8" stroke-linecap="round" fill="none"/>'
        )
        for idx, ev in enumerate(events):
            ry = y_start + idx * step
            col = kind_col.get(ev.get("kind", "push"), t["navy"])
            repo_col = t["ink_accent_text"] if col == t["tangerine"] else t["slate"]
            delay = -(idx * 0.8)
            action_s = truncate(ev.get("action", ""), 14)
            repo_s = truncate(ev.get("repo", ""), 18)
            detail = truncate(ev.get("detail", ""), 36)
            rows.append(
                f'<g>'
                f'<circle class="ac-nd" cx="28" cy="{ry}" r="8.5" fill="{col}" opacity="0.20" style="animation-delay:{delay:.1f}s"/>'
                f'<circle cx="28" cy="{ry}" r="4.4" fill="{t["cream"]}" stroke="{col}" stroke-width="2.2"/>'
                f'<rect x="46" y="{ry-19}" width="{w-64}" height="49" rx="8" fill="{t["bg_sand"]}" stroke="{t["border_stone"]}" stroke-width="1"/>'
                f'<text x="58" y="{ry-1}" font-family="{FONTS["sans"]}" font-size="12.5" font-weight="700" fill="{t["navy"]}">'
                f'{esc(action_s)}<tspan fill="{t["slate"]}"> · </tspan>'
                f'<tspan fill="{repo_col}">{esc(repo_s)}</tspan></text>'
                f'<text x="{w-28}" y="{ry-1}" text-anchor="end" font-family="{FONTS["mono"]}" font-size="11.5" font-weight="600" fill="{t["slate"]}">{esc(ev.get("when", ""))}</text>'
                f'<text x="58" y="{ry+18}" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["slate"]}">{esc(detail)}</text>'
                f"</g>"
            )
    else:
        title = "Awaiting Workflow Sync" if not synced else "Quiet Public Stream"
        l1 = "Scheduled Actions pull your latest" if not synced else "Active research and security labs"
        l2 = "commits, PRs, issues, and releases" if not synced else "are running in private repos."
        l3 = "automatically every 6 hours." if not synced else "Public events will appear here."
        rows.append(
            f'<rect x="20" y="92" width="{w-40}" height="176" rx="10" fill="{t["bg_sand"]}" stroke="{t["border_stone"]}" stroke-width="1"/>'
            f'<circle class="ac-nd" cx="197" cy="138" r="13" fill="{t["tangerine"]}" opacity="0.22"/>'
            f'<circle cx="197" cy="138" r="5" fill="{t["navy"]}"/>'
            f'<text x="197" y="176" text-anchor="middle" font-family="{FONTS["display"]}" font-size="18" font-weight="700" fill="{t["navy"]}">{esc(title)}</text>'
            f'<text x="197" y="202" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["slate"]}">{esc(l1)}</text>'
            f'<text x="197" y="221" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["slate"]}">{esc(l2)}</text>'
            f'<text x="197" y="240" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["slate"]}">{esc(l3)}</text>'
        )

    defs = f"""{marble_panel_defs('ac')}
  <clipPath id="ac-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = """
  .ac-flow { stroke-dasharray: 0.22 0.78; animation: acS 8s linear infinite; }
  @keyframes acS { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .ac-nd { animation: acP 4s ease-in-out infinite; }
  @keyframes acP { 0%, 100% { opacity: 0.16; } 50% { opacity: 0.45; } }"""

    body = f"""<g clip-path="url(#ac-clip)">
  <rect width="{w}" height="{h}" fill="url(#ac-bg)"/>
  <text x="18" y="33" font-family="{FONTS['mono']}" font-size="12.5" font-weight="700" letter-spacing="1.0" fill="{t['navy']}">III · RECENT ACTIVITY</text>
  <text x="{w-18}" y="33" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" font-weight="600" fill="{t['slate']}">TIMELINE</text>
  <line x1="18" y1="44" x2="{w-18}" y2="44" stroke="{t['border_stone']}" stroke-width="1"/>
  {''.join(rows)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#ac-rim)" stroke-width="1.3"/>
</g>"""

    return svg_doc(w, h, "Recent Public GitHub Activity", "Vertical timeline of recent public commits, pull requests, issues, and releases.", defs, css, body)


# =============================================================================
# 5. TOP REPOSITORIES TABLET (394x382, paired right, master loop T = 10s)
# =============================================================================
def render_repos_svg(data: dict[str, Any]) -> str:
    t = TOKENS
    w, h = 394, 382
    repos = (data.get("repos") or [])[:4]
    synced = data.get("synced", False)

    lang_dot_map = {
        "Python": t["navy"],
        "JavaScript": t["tangerine"],
        "TypeScript": t["slate"],
        "Shell": t["ink_accent_text"],
        "C": t["navy_mid"],
    }

    cards = []
    if repos:
        n = len(repos)
        avail = 310
        gap = 10
        card_h = min(90, int((avail - gap * (n - 1)) / n))
        y_cur = 56
        for idx, r in enumerate(repos):
            l_name = r.get("language") or "Code"
            l_col = lang_dot_map.get(l_name, t["navy"])
            name = truncate(r.get("name", ""), 24)
            desc = truncate(r.get("description") or "Security tooling and research repository.", 45)
            stars = int(r.get("stars", 0))
            forks = int(r.get("forks", 0))
            upd = relative_time(r.get("updated_at", ""))
            pin_badge = ""
            if r.get("pinned"):
                pin_badge = (
                    f'<rect x="{w-78}" y="{y_cur+9}" width="50" height="18" rx="4" fill="{t["navy"]}"/>'
                    f'<text x="{w-53}" y="{y_cur+21.5}" text-anchor="middle" font-family="{FONTS["mono"]}" '
                    f'font-size="11.5" font-weight="700" fill="{t["tangerine"]}">PIN</text>'
                )
            delay = -(idx * 2.5)
            cards.append(
                f'<g>'
                f'<rect x="18" y="{y_cur}" width="{w-36}" height="{card_h}" rx="9" '
                f'fill="{t["bg_sand"]}" stroke="{t["border_stone"]}" stroke-width="1"/>'
                f'<rect x="18" y="{y_cur+9}" width="3.5" height="{card_h-18}" rx="1.8" fill="{l_col}"/>'
                f'<text x="30" y="{y_cur+23}" font-family="{FONTS["display"]}" font-size="14.5" font-weight="700" fill="{t["navy"]}">{esc(name)}</text>'
                f'{pin_badge}'
                f'<text x="30" y="{y_cur+42}" font-family="{FONTS["sans"]}" font-size="12" fill="{t["slate"]}">{esc(desc)}</text>'
                f'<circle cx="34" cy="{y_cur+card_h-13}" r="3.6" fill="{l_col}"/>'
                f'<text x="44" y="{y_cur+card_h-9}" font-family="{FONTS["mono"]}" font-size="11.5" font-weight="600" fill="{t["navy"]}">{esc(truncate(l_name, 11))}</text>'
                f'<text x="148" y="{y_cur+card_h-9}" font-family="{FONTS["mono"]}" font-size="11.5" font-weight="700" fill="{t["ink_accent_text"]}">★ {stars}</text>'
                f'<text x="214" y="{y_cur+card_h-9}" font-family="{FONTS["mono"]}" font-size="11.5" font-weight="600" fill="{t["slate"]}">⑂ {forks}</text>'
                f'<text x="{w-28}" y="{y_cur+card_h-9}" text-anchor="end" font-family="{FONTS["mono"]}" font-size="11.5" fill="{t["slate"]}">{esc(upd)}</text>'
                f'<rect class="rp-sheen" x="18" y="{y_cur}" width="92" height="{card_h}" fill="url(#rp-sheen)" '
                f'transform="skewX(-18)" style="animation-delay:{delay:.1f}s"/>'
                f"</g>"
            )
            y_cur += card_h + gap
    else:
        title = "Awaiting Repository Sync" if not synced else "Public Repositories"
        l1 = "Pinned and top-starred repos" if not synced else "Active security tooling & FYP"
        l2 = "render automatically on the" if not synced else "repositories appear here as"
        l3 = "first GitHub Actions run." if not synced else "public releases go live."
        cards.append(
            f'<rect x="20" y="92" width="{w-40}" height="176" rx="10" fill="{t["bg_sand"]}" stroke="{t["border_stone"]}" stroke-width="1"/>'
            f'<polygon points="197,124 211,132 211,148 197,156 183,148 183,132" fill="{t["navy"]}" stroke="{t["tangerine"]}" stroke-width="1.6"/>'
            f'<text x="197" y="180" text-anchor="middle" font-family="{FONTS["display"]}" font-size="18" font-weight="700" fill="{t["navy"]}">{esc(title)}</text>'
            f'<text x="197" y="206" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["slate"]}">{esc(l1)}</text>'
            f'<text x="197" y="225" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["slate"]}">{esc(l2)}</text>'
            f'<text x="197" y="244" text-anchor="middle" font-family="{FONTS["sans"]}" font-size="13" fill="{t["slate"]}">{esc(l3)}</text>'
        )

    defs = f"""{marble_panel_defs('rp')}
  <clipPath id="rp-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css = """
  .rp-sheen { animation: rpSw 10s cubic-bezier(0.35, 0, 0.25, 1) infinite; }
  @keyframes rpSw {
    0%, 20% { transform: translateX(-160px); opacity: 0; }
    30% { opacity: 1; }
    52% { transform: translateX(460px); opacity: 0; }
    100% { transform: translateX(460px); opacity: 0; }
  }"""

    body = f"""<g clip-path="url(#rp-clip)">
  <rect width="{w}" height="{h}" fill="url(#rp-bg)"/>
  <text x="18" y="33" font-family="{FONTS['mono']}" font-size="12.5" font-weight="700" letter-spacing="1.0" fill="{t['navy']}">IV · TOP REPOSITORIES</text>
  <text x="{w-18}" y="33" text-anchor="end" font-family="{FONTS['mono']}" font-size="11.5" font-weight="600" fill="{t['slate']}">PINNED &amp; STARRED</text>
  <line x1="18" y1="44" x2="{w-18}" y2="44" stroke="{t['border_stone']}" stroke-width="1"/>
  {''.join(cards)}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#rp-rim)" stroke-width="1.3"/>
</g>"""

    return svg_doc(w, h, "Top GitHub Repositories", "Pinned and top-starred repositories with primary language, stars, forks, and recent updates.", defs, css, body)


def render_all(data: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "stats.svg": render_stats_svg(data),
        "languages.svg": render_languages_svg(data),
        "contributions.svg": render_contributions_svg(data),
        "activity.svg": render_activity_svg(data),
        "repos.svg": render_repos_svg(data),
    }
    for name, content in files.items():
        sz = write_svg_checked(str(out_dir / name), content)
        print(f"Wrote {out_dir / name} ({sz:,} bytes)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Aegean Greek GitHub dashboard SVGs.")
    parser.add_argument("--username", default=DEFAULT_USERNAME)
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    parser.add_argument("--mode", choices=("live", "bootstrap", "fixture"), default="live")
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
        existing = list(out_dir.glob("*.svg"))
        print(f"WARNING: GitHub API fetch failed ({exc}).", file=sys.stderr)
        if len(existing) >= 5:
            print("Preserving last-good generated SVGs untouched.", file=sys.stderr)
            return 0
        render_all(bootstrap_data(), out_dir)
        return 0

    render_all(data, out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
