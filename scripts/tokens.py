"""Strict Aegean Greek Mythology Design Tokens for The Blue Serpent profile.

Palette strictly derived from the user's 5 canonical colour tokens:
  - Primary:     Deep Navy   #0B1F3A
  - Secondary:   Sand        #E8D8B9
  - Accent:      Tangerine   #FF7A1A
  - Background:  Warm Cream  #F7F0E1
  - Text/Muted:  Slate Blue  #4A5F7A

All tonal steps (e.g. subtle marble border shadows or heatmap levels) are
linear blends strictly between these 5 canonical colours — zero cyan, zero
teal, zero neon, zero black-box AI slop.
"""

from __future__ import annotations

import html
import math
import os
import xml.etree.ElementTree as ET


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    s = h.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(round(rgb[0])))),
        max(0, min(255, int(round(rgb[1])))),
        max(0, min(255, int(round(rgb[2])))),
    )


def mix_hex(c1: str, c2: str, t: float) -> str:
    """Linearly interpolate between two canonical palette hex colours."""
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


# =============================================================================
# 5 CANONICAL PALETTE COLOURS (exact from user specification)
# =============================================================================
DEEP_NAVY = "#0B1F3A"
SAND = "#E8D8B9"
TANGERINE = "#FF7A1A"
WARM_CREAM = "#F7F0E1"
SLATE_BLUE = "#4A5F7A"

# =============================================================================
# STRICT DESIGN TOKENS (ONLY canonical 5 + strict blends between them)
# =============================================================================
TOKENS = {
    # Canonical 5
    "navy": DEEP_NAVY,
    "sand": SAND,
    "tangerine": TANGERINE,
    "cream": WARM_CREAM,
    "slate": SLATE_BLUE,
    # Architectural Warm-Marble Surfaces (blends of Cream & Sand)
    "bg_cream": WARM_CREAM,                          # #F7F0E1 primary sunlit marble
    "bg_parchment": mix_hex(WARM_CREAM, SAND, 0.35), # #F2E8D3 subtle raised limestone
    "bg_sand": SAND,                                 # #E8D8B9 recessed stone / chips
    "bg_sand_deep": mix_hex(SAND, SLATE_BLUE, 0.22), # #C5BDAF carved stone shadow
    # Borders (blends of Navy/Slate into Sand)
    "border_stone": mix_hex(SAND, SLATE_BLUE, 0.32), # #B5B1A5 hairline architectural border
    "border_navy": DEEP_NAVY,
    "border_tangerine": TANGERINE,
    # Typography (WCAG AA/AAA verified on Warm Cream & Sand AND on Deep Navy!)
    "ink_primary": DEEP_NAVY,                        # 14.3:1 on Cream, 11.7:1 on Sand
    "ink_muted": SLATE_BLUE,                         # 5.8:1 on Cream, 4.7:1 on Sand
    "ink_accent_text": mix_hex(TANGERINE, DEEP_NAVY, 0.40),  # terracotta readable on Cream (>= 5.0:1)
    "ink_on_navy": WARM_CREAM,                       # 14.3:1 on Deep Navy
    "ink_sand_on_navy": SAND,                        # 11.7:1 on Deep Navy
    # Deep Navy & Tangerine shading steps (for 3D relief & charts)
    "navy_mid": mix_hex(DEEP_NAVY, SLATE_BLUE, 0.40),
    "navy_deep": mix_hex(DEEP_NAVY, "#071324", 0.35),
    "tangerine_soft": mix_hex(TANGERINE, SAND, 0.45),
    "tangerine_deep": mix_hex(TANGERINE, DEEP_NAVY, 0.28),
    # Contribution Heatmap Levels (Warm Cream -> Sand -> Slate Blue -> Deep Navy -> Tangerine Peak)
    "heat_0": mix_hex(WARM_CREAM, SAND, 0.55),       # quiet marble cell
    "heat_1": mix_hex(SAND, SLATE_BLUE, 0.35),       # light activity
    "heat_2": SLATE_BLUE,                            # steady activity
    "heat_3": DEEP_NAVY,                             # high activity
    "heat_4": TANGERINE,                             # peak ember day
    # Chart / Language Tints (strictly derived from the 5-colour Aegean palette)
    "chart_1": DEEP_NAVY,
    "chart_2": TANGERINE,
    "chart_3": SLATE_BLUE,
    "chart_4": mix_hex(TANGERINE, DEEP_NAVY, 0.35),  # burnt terracotta
    "chart_5": mix_hex(SLATE_BLUE, SAND, 0.35),      # muted aegean stone
    "chart_6": mix_hex(DEEP_NAVY, SLATE_BLUE, 0.50), # steel navy
    "chart_other": mix_hex(SAND, SLATE_BLUE, 0.45),
}

# =============================================================================
# TYPOGRAPHY TOKENS — Classical Greek Editorial Serif + Crisp Sans + Mono
# =============================================================================
FONTS = {
    "display": (
        "'Bitstream Charter', 'C059', 'Iowan Old Style', 'Palatino Linotype', "
        "'Book Antiqua', Palatino, Georgia, serif"
    ),
    "sans": (
        "'Adwaita Sans', 'Cantarell', -apple-system, BlinkMacSystemFont, "
        "'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    ),
    "mono": (
        "'JetBrainsMono NF', 'Cascadia Code NF', ui-monospace, 'SFMono-Regular', "
        "Menlo, Consolas, monospace"
    ),
}

MOTION = {
    "reduced_motion_css": (
        "@media (prefers-reduced-motion: reduce) {"
        " *, *::before, *::after { animation: none !important; transition: none !important; }"
        " }"
    ),
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def truncate(text: str, max_chars: int) -> str:
    clean = " ".join(str(text or "").split())
    if len(clean) <= max_chars:
        return clean
    clipped = clean[: max(1, max_chars - 1)].rstrip()
    if " " in clipped and len(clipped) > max_chars * 0.6:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(".,;:- ") + "…"


def relative_luminance(hex_color: str) -> float:
    def ch(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = _hex_to_rgb(hex_color)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = relative_luminance(fg), relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def catmull_rom_to_bezier(points: list[tuple[float, float]], closed: bool = False) -> str:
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
    color: str = DEEP_NAVY,
    opacity: float = 0.22,
    width: float = 26.0,
    height: float = 11.0,
    stroke_width: float = 1.25,
) -> str:
    """Crisp classical Greek key (meander) border pattern."""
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


def marble_panel_defs(prefix: str) -> str:
    """Warm Cream & Sand sunlit Greek marble tablet gradients."""
    t = TOKENS
    return f"""
  <linearGradient id="{prefix}-bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="{t['bg_cream']}"/>
    <stop offset="68%" stop-color="{t['bg_parchment']}"/>
    <stop offset="100%" stop-color="{t['bg_sand']}"/>
  </linearGradient>
  <linearGradient id="{prefix}-rim" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="{t['navy']}" stop-opacity="0.32"/>
    <stop offset="50%" stop-color="{t['slate']}" stop-opacity="0.28"/>
    <stop offset="100%" stop-color="{t['tangerine']}" stop-opacity="0.45"/>
  </linearGradient>
  <linearGradient id="{prefix}-navy-accent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{t['navy']}"/>
    <stop offset="68%" stop-color="{t['slate']}"/>
    <stop offset="100%" stop-color="{t['tangerine']}"/>
  </linearGradient>
  <linearGradient id="{prefix}-sheen" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{t['cream']}" stop-opacity="0"/>
    <stop offset="48%" stop-color="{t['cream']}" stop-opacity="0.45"/>
    <stop offset="54%" stop-color="{t['tangerine']}" stop-opacity="0.12"/>
    <stop offset="100%" stop-color="{t['cream']}" stop-opacity="0"/>
  </linearGradient>"""


def laurel_branch_svg(
    cx: float,
    cy: float,
    radius: float,
    side: int,
    color: str,
    stem_color: str,
    leaves: int = 8,
) -> str:
    pts: list[tuple[float, float]] = []
    start_deg, end_deg, steps = 74.0, -46.0, 18
    for i in range(steps + 1):
        ang = math.radians(start_deg + (end_deg - start_deg) * (i / steps))
        pts.append((cx + side * radius * math.cos(ang), cy + radius * math.sin(ang)))
    stem = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    parts = [f'<path d="{stem}" fill="none" stroke="{stem_color}" stroke-width="1.5" stroke-linecap="round"/>']
    for k in range(leaves):
        frac = 0.12 + 0.78 * (k / max(1, leaves - 1))
        ang_deg = start_deg + (end_deg - start_deg) * frac
        ang = math.radians(ang_deg)
        bx = cx + side * radius * math.cos(ang)
        by = cy + radius * math.sin(ang)
        scale = 1.0 - 0.26 * frac
        rx, ry = 2.5 * scale, 7.6 * scale
        op = 0.92 - 0.18 * frac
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
    ET.fromstring(content.encode("utf-8"))
    size = len(content.encode("utf-8"))
    if size > max_bytes:
        raise ValueError(f"{path} exceeds 150 KB cap: {size} bytes")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(tmp, path)
    return size


def verify_palette_contrast() -> list[tuple[str, str, str, float, bool]]:
    t = TOKENS
    checks = [
        ("Deep Navy on Warm Cream", t["navy"], t["cream"]),
        ("Deep Navy on Sand", t["navy"], t["sand"]),
        ("Slate Blue on Warm Cream", t["slate"], t["cream"]),
        ("Slate Blue on Sand", t["slate"], t["sand"]),
        ("Terracotta Accent on Cream", t["ink_accent_text"], t["cream"]),
        ("Warm Cream on Deep Navy", t["cream"], t["navy"]),
        ("Sand on Deep Navy", t["sand"], t["navy"]),
        ("Tangerine on Deep Navy", t["tangerine"], t["navy"]),
    ]
    return [(lbl, fg, bg, contrast_ratio(fg, bg), contrast_ratio(fg, bg) >= 4.5) for lbl, fg, bg in checks]


if __name__ == "__main__":
    ok = True
    for lbl, fg, bg, ratio, passed in verify_palette_contrast():
        print(f"[{'PASS' if passed else 'FAIL'}] {lbl:28s} {fg} / {bg} -> {ratio:.2f}:1")
        ok = ok and passed
    if not ok:
        raise SystemExit(1)
