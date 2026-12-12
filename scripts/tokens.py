"""Design tokens and shared SVG utilities for The Blue Serpent profile.

Single source of truth for colour palette, typography, spacing, motion,
contrast verification, and SVG helpers across all static and dynamic assets.
"""

from __future__ import annotations

import html
import math
from typing import Iterable

# =============================================================================
# COLOUR TOKENS — "Obsidian, Sea-Glass & Bronze"
# Every foreground/background pair verified against WCAG 2.1 AA (>= 4.5:1).
# =============================================================================
TOKENS = {
    # Dark obsidian surfaces (framed panels, cards, banner, footer)
    "bg_abyss": "#060A14",
    "bg_base": "#0A0F1C",
    "bg_surface": "#111A2E",
    "bg_elevated": "#17233D",
    "bg_inset": "#0C1425",
    # Hairline structural borders (8-12% marble/white opacity equivalents)
    "border_hairline": "#F1EBDD",
    "border_hairline_op": "0.10",
    "border_subtle_op": "0.08",
    "border_strong_op": "0.14",
    "border_teal": "#3FD0C9",
    "border_bronze": "#D08A3C",
    # Primary accent — The Blue Serpent (sea-glass teal -> celestial azure)
    "serpent_teal": "#3FD0C9",
    "serpent_cyan": "#4ABDF0",
    "serpent_azure": "#5AA9FF",
    "serpent_deep": "#1D4E7A",
    "serpent_trench": "#132946",
    "serpent_mist": "#0F223B",
    # Secondary accent — Warm Bronze & Ember (sparing focal accents)
    "bronze_bright": "#E4A85C",
    "bronze": "#D08A3C",
    "bronze_muted": "#8C5C28",
    "ember": "#E4572E",
    # Text on dark surfaces (WCAG AA/AAA verified)
    "text_marble": "#F1EBDD",      # 16.0:1 on bg_base, 14.3:1 on bg_surface
    "text_secondary": "#9FB0CC",   # 8.6:1 on bg_base, 7.7:1 on bg_surface
    "text_muted": "#7A8EAD",       # 5.8:1 on bg_base, 5.2:1 on bg_surface
    # Light-mode canvas tokens (for transparent section headers & dividers on #FFF)
    "light_ink": "#0E172A",        # 17.8:1 on #FFFFFF
    "light_secondary": "#475569",  # 7.6:1 on #FFFFFF
    "light_teal": "#0E7C7B",       # 5.1:1 on #FFFFFF
    "light_azure": "#1D5FA8",      # 6.3:1 on #FFFFFF
    "light_bronze": "#9A5A17",     # 5.4:1 on #FFFFFF
    "light_rule": "#CBD5E1",
    # Heatmap levels (0 = empty, 1..4 = rising serpent luminescence)
    "heat_0": "#121C31",
    "heat_1": "#153652",
    "heat_2": "#1D5C78",
    "heat_3": "#2B95A8",
    "heat_4": "#3FD0C9",
    # Language / chart spectrum (palette-derived harmonious tints)
    "chart_1": "#3FD0C9",
    "chart_2": "#5AA9FF",
    "chart_3": "#D08A3C",
    "chart_4": "#7D95F2",
    "chart_5": "#48B59B",
    "chart_6": "#E4572E",
    "chart_other": "#64799C",
}

# =============================================================================
# TYPOGRAPHY TOKENS — System font stacks (no external network requests)
# =============================================================================
FONTS = {
    "display": (
        "'Iowan Old Style', 'Palatino Linotype', 'Book Antiqua', Palatino, "
        "Georgia, 'Bitstream Charter', 'Liberation Serif', serif"
    ),
    "sans": (
        "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Roboto, "
        "'Helvetica Neue', 'Adwaita Sans', Cantarell, Arial, sans-serif"
    ),
    "mono": (
        "ui-monospace, 'SFMono-Regular', 'Cascadia Code', 'JetBrains Mono', "
        "Menlo, Consolas, 'Liberation Mono', monospace"
    ),
}

# =============================================================================
# MOTION TOKENS — Harmonic loop durations (every sub-loop divides master T)
# =============================================================================
MOTION = {
    "fast": "4s",
    "medium": "6s",
    "standard": "8s",
    "slow": "10s",
    "epic": "12s",
    "ease_breath": "cubic-bezier(0.42, 0, 0.58, 1)",
    "ease_sweep": "cubic-bezier(0.35, 0, 0.25, 1)",
    "reduced_motion_css": (
        "@media (prefers-reduced-motion: reduce) {"
        " *, *::before, *::after { animation: none !important; transition: none !important; }"
        " }"
    ),
}

# =============================================================================
# SPACING & RADIUS GRID (8px modular rhythm)
# =============================================================================
GRID = {
    "radius_outer": 14,
    "radius_card": 10,
    "radius_chip": 6,
    "pad_sm": 16,
    "pad_md": 24,
    "pad_lg": 32,
}


def esc(text: str) -> str:
    """XML-escape text content safely."""
    return html.escape(str(text), quote=True)


def truncate(text: str, max_chars: int) -> str:
    """Truncate text cleanly at word boundary with an ellipsis."""
    clean = " ".join(str(text or "").split())
    if len(clean) <= max_chars:
        return clean
    clipped = clean[: max(1, max_chars - 1)].rstrip()
    if " " in clipped and len(clipped) > max_chars * 0.6:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(".,;:- ") + "…"


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def relative_luminance(hex_color: str) -> float:
    def channel(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def catmull_rom_to_bezier(points: list[tuple[float, float]], closed: bool = False) -> str:
    """Convert a sequence of (x, y) points into a smooth cubic Bezier SVG path."""
    if len(points) < 2:
        return ""
    pts = list(points)
    n = len(pts)
    cmds = [f"M{pts[0][0]:.2f},{pts[0][1]:.2f}"]
    count = n if closed else n - 1
    for i in range(count):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i % n]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0
        cmds.append(f"C{c1x:.2f},{c1y:.2f} {c2x:.2f},{c2y:.2f} {p2[0]:.2f},{p2[1]:.2f}")
    if closed:
        cmds.append("Z")
    return " ".join(cmds)


def meander_pattern_def(
    pat_id: str,
    color: str,
    opacity: float = 0.36,
    width: float = 28.0,
    height: float = 12.0,
    stroke_width: float = 1.35,
) -> str:
    """Return an SVG <pattern> definition for a subtle Greek meander key border."""
    w, h = width, height
    p1 = (
        f"M0,{h*0.86:.2f} H{w*0.15:.2f} V{h*0.14:.2f} H{w*0.85:.2f} "
        f"V{h*0.72:.2f} H{w*0.36:.2f} V{h*0.38:.2f} H{w*0.64:.2f} "
        f"V{h*0.56:.2f} H{w*0.50:.2f}"
    )
    p2 = f"M{w*0.85:.2f},{h*0.86:.2f} H{w:.2f}"
    return (
        f'<pattern id="{pat_id}" width="{w:.1f}" height="{h:.1f}" patternUnits="userSpaceOnUse">'
        f'<g fill="none" stroke="{color}" stroke-width="{stroke_width:.2f}" '
        f'stroke-linejoin="miter" stroke-linecap="square" opacity="{opacity:.2f}">'
        f'<path d="{p1}"/><path d="{p2}"/>'
        f"</g></pattern>"
    )


def panel_frame_defs(prefix: str) -> str:
    """Standard obsidian layered panel gradients & sheen gradient."""
    t = TOKENS
    return f"""
  <linearGradient id="{prefix}-bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="{t['bg_surface']}"/>
    <stop offset="48%" stop-color="{t['bg_base']}"/>
    <stop offset="100%" stop-color="{t['bg_abyss']}"/>
  </linearGradient>
  <linearGradient id="{prefix}-rim" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="{t['serpent_teal']}" stop-opacity="0.30"/>
    <stop offset="35%" stop-color="{t['border_hairline']}" stop-opacity="0.11"/>
    <stop offset="72%" stop-color="{t['serpent_azure']}" stop-opacity="0.14"/>
    <stop offset="100%" stop-color="{t['bronze']}" stop-opacity="0.26"/>
  </linearGradient>
  <linearGradient id="{prefix}-serpent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{t['serpent_teal']}"/>
    <stop offset="55%" stop-color="{t['serpent_cyan']}"/>
    <stop offset="100%" stop-color="{t['serpent_azure']}"/>
  </linearGradient>
  <linearGradient id="{prefix}-sheen" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{t['text_marble']}" stop-opacity="0"/>
    <stop offset="45%" stop-color="{t['serpent_teal']}" stop-opacity="0.06"/>
    <stop offset="52%" stop-color="{t['text_marble']}" stop-opacity="0.12"/>
    <stop offset="100%" stop-color="{t['text_marble']}" stop-opacity="0"/>
  </linearGradient>"""


def starfield_svg(
    seed: int,
    width: float,
    height: float,
    count: int,
    x_min: float = 16.0,
    x_max: float | None = None,
    y_min: float = 16.0,
    y_max: float | None = None,
) -> str:
    """Deterministic multi-depth ambient starfield grouped into 3 lightweight animated layers."""
    if x_max is None:
        x_max = width - 16.0
    if y_max is None:
        y_max = height - 16.0
    layers: list[list[str]] = [[], [], []]
    state = seed & 0xFFFFFFFF
    for i in range(count):
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        rx = state / 0xFFFFFFFF
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        ry = state / 0xFFFFFFFF
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        rr = state / 0xFFFFFFFF
        x = x_min + rx * (x_max - x_min)
        y = y_min + ry * (y_max - y_min)
        r = 0.65 + rr * 1.15
        op = 0.18 + (rr * 0.36)
        fill = TOKENS["text_marble"] if (i % 5 != 0) else TOKENS["serpent_teal"]
        layers[i % 3].append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{fill}" opacity="{op:.2f}"/>'
        )
    return (
        f'<g class="stars-a">{"".join(layers[0])}</g>'
        f'<g class="stars-b">{"".join(layers[1])}</g>'
        f'<g class="stars-c">{"".join(layers[2])}</g>'
    )


def laurel_branch_svg(
    cx: float,
    cy: float,
    radius: float,
    side: int,
    color: str,
    stem_color: str,
    leaves: int = 8,
) -> str:
    """Hand-built geometric Greek laurel arc (side = 1 right, -1 left)."""
    pts: list[tuple[float, float]] = []
    start_deg = 74.0
    end_deg = -46.0
    steps = 18
    for i in range(steps + 1):
        ang = math.radians(start_deg + (end_deg - start_deg) * (i / steps))
        x = cx + side * radius * math.cos(ang)
        y = cy + radius * math.sin(ang)
        pts.append((x, y))
    stem = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    parts = [f'<path d="{stem}" fill="none" stroke="{stem_color}" stroke-width="1.4" stroke-linecap="round" opacity="0.85"/>']
    for k in range(leaves):
        frac = 0.12 + 0.78 * (k / max(1, leaves - 1))
        ang_deg = start_deg + (end_deg - start_deg) * frac
        ang = math.radians(ang_deg)
        bx = cx + side * radius * math.cos(ang)
        by = cy + radius * math.sin(ang)
        scale = 1.0 - 0.28 * frac
        rx = 2.4 * scale
        ry = 7.4 * scale
        op = 0.88 - 0.22 * frac
        tangent = ang_deg + (90.0 if side > 0 else -90.0)
        for offset_ang, dr in ((34.0 * side, 3.6), (-34.0 * side, -3.6)):
            lx = bx + side * dr * math.cos(ang)
            ly = by + dr * math.sin(ang)
            rot = tangent + offset_ang
            parts.append(
                f'<ellipse cx="{lx:.1f}" cy="{ly:.1f}" rx="{rx:.2f}" ry="{ry:.2f}" '
                f'transform="rotate({rot:.1f} {lx:.1f} {ly:.1f})" fill="{color}" opacity="{op:.2f}"/>'
            )
    return "".join(parts)


def verify_palette_contrast() -> list[tuple[str, str, str, float, bool]]:
    """Audit key token foreground/background combinations for WCAG AA (4.5:1)."""
    checks = [
        ("Marble heading on Base", TOKENS["text_marble"], TOKENS["bg_base"]),
        ("Marble heading on Surface", TOKENS["text_marble"], TOKENS["bg_surface"]),
        ("Secondary text on Base", TOKENS["text_secondary"], TOKENS["bg_base"]),
        ("Secondary text on Surface", TOKENS["text_secondary"], TOKENS["bg_surface"]),
        ("Muted metadata on Base", TOKENS["text_muted"], TOKENS["bg_base"]),
        ("Muted metadata on Surface", TOKENS["text_muted"], TOKENS["bg_surface"]),
        ("Serpent Teal on Base", TOKENS["serpent_teal"], TOKENS["bg_base"]),
        ("Serpent Teal on Surface", TOKENS["serpent_teal"], TOKENS["bg_surface"]),
        ("Serpent Azure on Surface", TOKENS["serpent_azure"], TOKENS["bg_surface"]),
        ("Warm Bronze on Surface", TOKENS["bronze"], TOKENS["bg_surface"]),
        ("Bright Bronze on Surface", TOKENS["bronze_bright"], TOKENS["bg_surface"]),
        ("Light Ink on White", TOKENS["light_ink"], "#FFFFFF"),
        ("Light Secondary on White", TOKENS["light_secondary"], "#FFFFFF"),
        ("Light Teal on White", TOKENS["light_teal"], "#FFFFFF"),
        ("Light Bronze on White", TOKENS["light_bronze"], "#FFFFFF"),
    ]
    results = []
    for label, fg, bg in checks:
        ratio = contrast_ratio(fg, bg)
        results.append((label, fg, bg, ratio, ratio >= 4.5))
    return results


def svg_doc(
    width: int,
    height: int,
    title: str,
    desc: str,
    defs: str,
    css: str,
    body: str,
    role: str = "img",
) -> str:
    """Assemble a clean, self-contained, GitHub-safe SVG document."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="{role}" aria-labelledby="t d">\n'
        f'<title id="t">{esc(title)}</title>\n'
        f'<desc id="d">{esc(desc)}</desc>\n'
        f"<defs>{defs}\n</defs>\n"
        f"<style>\n{css}\n{MOTION['reduced_motion_css']}\n</style>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def write_svg_checked(path: str, content: str, max_bytes: int = 150_000) -> int:
    """Validate XML well-formedness and size budget before atomically writing an SVG."""
    import os
    import xml.etree.ElementTree as ET

    ET.fromstring(content.encode("utf-8"))
    size = len(content.encode("utf-8"))
    if size > max_bytes:
        raise ValueError(f"{path} exceeds size budget: {size} > {max_bytes} bytes")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(tmp, path)
    return size


if __name__ == "__main__":
    all_ok = True
    for label, fg, bg, ratio, passed in verify_palette_contrast():
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {label:28s} {fg} / {bg}  ->  {ratio:.2f}:1")
        all_ok = all_ok and passed
    if not all_ok:
        raise SystemExit(1)
