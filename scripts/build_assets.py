"""Generate all static brand SVG assets for The Blue Serpent GitHub profile.

Every asset uses tokens exclusively from scripts/tokens.py, enforces WCAG AA
contrast, guarantees seamless infinite looping (master period T divisible by
all sub-loops, negative steady-state delays), preserves complete static base
states for prefers-reduced-motion, and maintains >= 10px legibility at 360px.
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.tokens import (
    FONTS,
    MOTION,
    TOKENS,
    catmull_rom_to_bezier,
    esc,
    laurel_branch_svg,
    meander_pattern_def,
    panel_frame_defs,
    starfield_svg,
    svg_doc,
    write_svg_checked,
)

ASSETS_DIR = ROOT / "assets"


# =============================================================================
# SHARED CUSTOM VECTOR ICONS (single consistent 1.6px geometric stroke style)
# =============================================================================
def section_icon(slug: str, primary: str, secondary: str, accent: str) -> str:
    """Return a custom-drawn 28x28 vector icon centered around (0, 0)."""
    s = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    if slug == "about":
        # Serpent Eye / Compass diamond
        return (
            f'<path d="M-12,0 Q0,-9 12,0 Q0,9 -12,0 Z" {s} stroke="{primary}" stroke-width="1.65"/>'
            f'<circle cx="0" cy="0" r="4.2" {s} stroke="{secondary}" stroke-width="1.4"/>'
            f'<path d="M0,-3.2 L1.3,0 L0,3.2 L-1.3,0 Z" fill="{accent}"/>'
        )
    if slug == "dashboard":
        # Astrolabe telemetry dial
        return (
            f'<circle cx="0" cy="0" r="10.5" {s} stroke="{primary}" stroke-width="1.5" stroke-dasharray="16 5"/>'
            f'<circle cx="0" cy="0" r="5.5" {s} stroke="{secondary}" stroke-width="1.35" opacity="0.8"/>'
            f'<path d="M0,0 L7.2,-5.4" {s} stroke="{accent}" stroke-width="1.8"/>'
            f'<circle cx="0" cy="0" r="2.0" fill="{accent}"/>'
        )
    if slug == "arsenal":
        # Draco constellation serpent sigil
        return (
            f'<path d="M-10,7 C-6,-2 -2,4 2,-4 C5,-9 9,-7 10,-3" {s} stroke="{primary}" stroke-width="1.75"/>'
            f'<circle cx="-10" cy="7" r="2.1" fill="{secondary}"/>'
            f'<circle cx="-2" cy="1" r="2.2" fill="{accent}"/>'
            f'<circle cx="4" cy="-6" r="2.2" fill="{primary}"/>'
            f'<circle cx="10" cy="-3" r="2.0" fill="{secondary}"/>'
        )
    if slug == "experience":
        # Vertical coiled chronometer spine
        return (
            f'<path d="M0,-11 C5,-7 -5,-1 0,3 C4,6 -2,9 0,11" {s} stroke="{primary}" stroke-width="1.7"/>'
            f'<circle cx="0" cy="-10" r="2.4" fill="{accent}"/>'
            f'<circle cx="0" cy="0" r="2.2" fill="{secondary}"/>'
            f'<circle cx="0" cy="10" r="2.4" fill="{primary}"/>'
        )
    if slug == "projects":
        # Trojan prism shield
        return (
            f'<path d="M0,-11 L10,-5.5 L10,4.5 L0,11 L-10,4.5 L-10,-5.5 Z" {s} stroke="{primary}" stroke-width="1.6"/>'
            f'<path d="M0,-11 V11 M-10,-5.5 L0,0 L10,-5.5" {s} stroke="{secondary}" stroke-width="1.3" opacity="0.8"/>'
            f'<circle cx="0" cy="0" r="2.3" fill="{accent}"/>'
        )
    if slug == "arena":
        # Engraved laurel trophy chalice
        return (
            f'<path d="M-6,-9 H6 V-2 C6,3 3,5.5 0,6 C-3,5.5 -6,3 -6,-2 Z" {s} stroke="{primary}" stroke-width="1.6"/>'
            f'<path d="M-6,-7 H-10 C-10,-2 -8,1 -5.5,1.5 M6,-7 H10 C10,-2 8,1 5.5,1.5" {s} stroke="{secondary}" stroke-width="1.4"/>'
            f'<path d="M0,6 V10 M-5,10 H5" {s} stroke="{accent}" stroke-width="1.65"/>'
        )
    if slug == "credentials":
        # Octagonal wax seal with ribbon
        return (
            f'<polygon points="0,-10 7,-7 10,0 7,7 0,10 -7,7 -10,0 -7,-7" {s} stroke="{primary}" stroke-width="1.6"/>'
            f'<circle cx="0" cy="0" r="4.5" {s} stroke="{accent}" stroke-width="1.4"/>'
            f'<circle cx="0" cy="0" r="1.8" fill="{secondary}"/>'
        )
    # contact: Signal beacon
    return (
        f'<rect x="-11" y="-7.5" width="22" height="15" rx="2.5" {s} stroke="{primary}" stroke-width="1.6"/>'
        f'<path d="M-10,-6.5 L0,1.5 L10,-6.5" {s} stroke="{secondary}" stroke-width="1.5"/>'
        f'<circle cx="0" cy="1.5" r="2.1" fill="{accent}"/>'
    )


def serpent_crest_svg(cx: float, cy: float, scale: float = 1.0) -> str:
    """Hand-built heraldic Blue Serpent crest medallion."""
    t = TOKENS
    return f"""
  <g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.3f})">
    <polygon points="0,-24 17,-17 24,0 17,17 0,24 -17,17 -24,0 -17,-17"
             fill="{t['bg_surface']}" stroke="{t['bronze']}" stroke-width="1.4" stroke-opacity="0.72"/>
    <polygon points="0,-19 13.5,-13.5 19,0 13.5,13.5 0,19 -13.5,13.5 -19,0 -13.5,-13.5"
             fill="none" stroke="{t['serpent_teal']}" stroke-width="0.9" stroke-opacity="0.45"/>
    <path d="M7,-11 C-3,-13 -10,-8 -8,-2 C-6,3 7,0 9,6 C10,11 2,14 -7,12"
          fill="none" stroke="{t['serpent_teal']}" stroke-width="2.6" stroke-linecap="round"/>
    <polygon points="7,-11 12,-13 10,-8" fill="{t['serpent_teal']}"/>
    <circle cx="8.8" cy="-10.8" r="1.2" fill="{t['bronze_bright']}"/>
    <circle cx="-7" cy="12" r="1.6" fill="{t['serpent_azure']}"/>
  </g>"""


def build_tapered_serpent_ribbon(
    pts: list[tuple[float, float]],
    r_head: float = 7.8,
    r_tail: float = 1.4,
) -> tuple[str, str, list[str]]:
    """Build a sculpted tapered vector serpent body + spine path + dorsal scale chevrons."""
    # Dense Catmull-Rom sampling for smooth normals
    dense: list[tuple[float, float]] = []
    n = len(pts)
    sub = 14
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        for k in range(sub):
            u = k / sub
            u2 = u * u
            u3 = u2 * u
            x = 0.5 * (
                (2 * p1[0])
                + (-p0[0] + p2[0]) * u
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3
            )
            y = 0.5 * (
                (2 * p1[1])
                + (-p0[1] + p2[1]) * u
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3
            )
            dense.append((x, y))
    dense.append(pts[-1])

    left_edge: list[tuple[float, float]] = []
    right_edge: list[tuple[float, float]] = []
    chevrons: list[str] = []
    m = len(dense)
    for i, (x, y) in enumerate(dense):
        frac = i / max(1, m - 1)  # 0 at head neck -> 1 at tail tip
        # Slight anatomical swell behind neck, smooth taper to tail
        swell = 1.0 + 0.22 * math.sin(min(1.0, frac * 3.5) * math.pi)
        radius = (r_head * (1.0 - frac) ** 0.78 + r_tail * frac) * swell
        prev_p = dense[max(0, i - 1)]
        next_p = dense[min(m - 1, i + 1)]
        tx = next_p[0] - prev_p[0]
        ty = next_p[1] - prev_p[1]
        length = math.hypot(tx, ty) or 1.0
        tx /= length
        ty /= length
        nx, ny = -ty, tx
        left_edge.append((x + nx * radius, y + ny * radius))
        right_edge.append((x - nx * radius, y - ny * radius))

        if 6 <= i <= m - 10 and i % 7 == 0:
            cw = radius * 0.62
            cb = radius * 0.55
            ax = x + nx * cw + tx * cb
            ay = y + ny * cw + ty * cb
            bx = x - tx * (cb * 0.55)
            by = y - ty * (cb * 0.55)
            cx = x - nx * cw + tx * cb
            cy = y - ny * cw + ty * cb
            chevrons.append(f"M{ax:.1f},{ay:.1f} L{bx:.1f},{by:.1f} L{cx:.1f},{cy:.1f}")

    ribbon_pts = left_edge + list(reversed(right_edge))
    ribbon_d = (
        f"M{ribbon_pts[0][0]:.1f},{ribbon_pts[0][1]:.1f} "
        + " ".join(f"L{x:.1f},{y:.1f}" for x, y in ribbon_pts[1:])
        + " Z"
    )
    spine_d = catmull_rom_to_bezier(pts)
    return ribbon_d, spine_d, chevrons


# =============================================================================
# 1. HERO BANNER (assets/banner.svg — 830x340, master loop T = 12s)
# =============================================================================
def build_banner() -> None:
    t = TOKENS
    w, h = 830, 340

    # Sculpted Draco-inspired serpent coil on right half (x: 515..780, y: 80..295)
    coil_pts = [
        (672.0, 96.0),   # neck below head
        (734.0, 118.0),  # upper-right arch
        (728.0, 166.0),  # outer right sweep
        (648.0, 174.0),  # inner mid coil
        (566.0, 168.0),  # left-mid inflection
        (542.0, 214.0),  # lower-left belly curve
        (608.0, 250.0),  # central lower swell
        (704.0, 236.0),  # lower-right return
        (748.0, 274.0),  # tail curl
        (676.0, 302.0),  # tail taper tip
    ]
    ribbon_d, spine_d, chevrons = build_tapered_serpent_ribbon(coil_pts, r_head=7.6, r_tail=1.5)

    # Constellation anchor stars aligned to serpent coil bends
    constellation_stars = [
        (644, 72, 4.4, "teal"),    # head crown star
        (672, 96, 3.8, "marble"),
        (734, 118, 3.6, "teal"),
        (728, 166, 3.2, "azure"),
        (648, 174, 4.2, "bronze"),
        (566, 168, 3.6, "teal"),
        (542, 214, 3.3, "azure"),
        (608, 250, 3.8, "marble"),
        (704, 236, 3.4, "teal"),
        (748, 274, 3.1, "azure"),
        (676, 302, 2.8, "bronze"),
    ]

    # Astrolabe ticks around (646, 186)
    cx_a, cy_a, r_a = 646.0, 186.0, 134.0
    ticks = []
    for deg in range(0, 360, 6):
        rad = math.radians(deg)
        major = deg % 30 == 0
        r1 = r_a
        r2 = r_a + (8.5 if major else 4.0)
        ticks.append(
            f"M{cx_a + r1*math.cos(rad):.1f},{cy_a + r1*math.sin(rad):.1f}"
            f"L{cx_a + r2*math.cos(rad):.1f},{cy_a + r2*math.sin(rad):.1f}"
        )

    star_nodes_svg = []
    for idx, (sx, sy, sr, kind) in enumerate(constellation_stars):
        color = (
            t["serpent_teal"]
            if kind == "teal"
            else t["bronze_bright"]
            if kind == "bronze"
            else t["serpent_azure"]
            if kind == "azure"
            else t["text_marble"]
        )
        halo_cls = f"halo-{(idx % 3) + 1}"
        flare = sr * 2.5
        star_nodes_svg.append(
            f'<g class="{halo_cls}">'
            f'<circle cx="{sx}" cy="{sy}" r="{sr*3.4:.1f}" fill="{color}" opacity="0.16"/>'
            f'<path d="M{sx-flare:.1f},{sy} H{sx+flare:.1f} M{sx},{sy-flare:.1f} V{sy+flare:.1f}" '
            f'stroke="{color}" stroke-width="0.9" opacity="0.6"/>'
            f'<circle cx="{sx}" cy="{sy}" r="{sr:.1f}" fill="{t["text_marble"]}"/>'
            f'<circle cx="{sx}" cy="{sy}" r="{sr*0.55:.1f}" fill="{color}"/>'
            f"</g>"
        )

    defs = f"""{panel_frame_defs('bn')}
  <radialGradient id="bn-nebula-teal" cx="655" cy="182" r="225" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['serpent_teal']}" stop-opacity="0.22"/>
    <stop offset="48%" stop-color="{t['serpent_azure']}" stop-opacity="0.09"/>
    <stop offset="100%" stop-color="{t['bg_base']}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="bn-nebula-bronze" cx="150" cy="80" r="240" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['bronze']}" stop-opacity="0.11"/>
    <stop offset="65%" stop-color="{t['bronze']}" stop-opacity="0.02"/>
    <stop offset="100%" stop-color="{t['bg_base']}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="bn-body" x1="650" y1="75" x2="710" y2="305" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['serpent_teal']}"/>
    <stop offset="46%" stop-color="{t['serpent_cyan']}"/>
    <stop offset="82%" stop-color="{t['serpent_azure']}"/>
    <stop offset="100%" stop-color="{t['serpent_deep']}"/>
  </linearGradient>
  <linearGradient id="bn-pulse" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="{t['text_marble']}"/>
    <stop offset="50%" stop-color="{t['serpent_teal']}"/>
    <stop offset="100%" stop-color="{t['serpent_azure']}"/>
  </linearGradient>
  <linearGradient id="bn-title-sheen" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{t['text_marble']}" stop-opacity="0"/>
    <stop offset="42%" stop-color="{t['serpent_teal']}" stop-opacity="0.14"/>
    <stop offset="50%" stop-color="{t['text_marble']}" stop-opacity="0.26"/>
    <stop offset="58%" stop-color="{t['bronze_bright']}" stop-opacity="0.10"/>
    <stop offset="100%" stop-color="{t['text_marble']}" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="bn-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  <clipPath id="bn-title-clip"><rect x="34" y="88" width="435" height="145"/></clipPath>
  {meander_pattern_def('bn-key', t['bronze'], opacity=0.34, width=24.0, height=9.0, stroke_width=1.15)}"""

    # Master loop T = 12s; sub-loops strictly 12s, 6s, 4s (all divide 12s evenly!)
    css = f"""
  .serpent-living {{
    transform-box: fill-box;
    transform-origin: center;
    animation: slither 12s {MOTION['ease_breath']} infinite;
  }}
  @keyframes slither {{
    0%, 100% {{ transform: translate(0px, 0px) rotate(0deg); }}
    25% {{ transform: translate(2.5px, -3.5px) rotate(0.65deg); }}
    50% {{ transform: translate(-1.5px, -5.5px) rotate(-0.45deg); }}
    75% {{ transform: translate(-2.5px, -2.0px) rotate(0.35deg); }}
  }}
  .energy-main {{
    stroke-dasharray: 0.16 0.84;
    animation: flow 6s linear infinite;
  }}
  .energy-spark {{
    stroke-dasharray: 0.05 0.95;
    animation: flow 4s linear -1.3s infinite;
  }}
  @keyframes flow {{
    0% {{ stroke-dashoffset: 1; }}
    100% {{ stroke-dashoffset: 0; }}
  }}
  .astrolabe {{
    transform-origin: 646px 186px;
    animation: sway 12s {MOTION['ease_breath']} infinite;
  }}
  @keyframes sway {{
    0%, 100% {{ transform: rotate(0deg); }}
    50% {{ transform: rotate(4.2deg); }}
  }}
  .eye-glow {{
    animation: eyePulse 4s ease-in-out infinite;
  }}
  @keyframes eyePulse {{
    0%, 100% {{ opacity: 0.72; }}
    50% {{ opacity: 1; }}
  }}
  .halo-1 {{ animation: starPulse 6s ease-in-out -0.5s infinite; }}
  .halo-2 {{ animation: starPulse 4s ease-in-out -1.8s infinite; }}
  .halo-3 {{ animation: starPulse 6s ease-in-out -3.4s infinite; }}
  @keyframes starPulse {{
    0%, 100% {{ opacity: 0.78; }}
    50% {{ opacity: 1; }}
  }}
  .stars-a {{ animation: driftA 12s ease-in-out infinite; }}
  .stars-b {{ animation: driftB 12s ease-in-out -4s infinite; }}
  .stars-c {{ animation: twinkleC 6s ease-in-out -1.5s infinite; }}
  @keyframes driftA {{
    0%, 100% {{ transform: translate(0px, 0px); opacity: 0.75; }}
    50% {{ transform: translate(3px, -3px); opacity: 1; }}
  }}
  @keyframes driftB {{
    0%, 100% {{ transform: translate(0px, 0px); opacity: 0.65; }}
    50% {{ transform: translate(-3px, 2.5px); opacity: 0.95; }}
  }}
  @keyframes twinkleC {{
    0%, 100% {{ opacity: 0.45; }}
    50% {{ opacity: 0.95; }}
  }}
  .title-sheen {{
    animation: sweep 12s {MOTION['ease_sweep']} infinite;
  }}
  @keyframes sweep {{
    0%, 14% {{ transform: translateX(-220px); opacity: 0; }}
    22% {{ opacity: 1; }}
    46% {{ transform: translateX(520px); opacity: 0; }}
    100% {{ transform: translateX(520px); opacity: 0; }}
  }}"""

    # Sculpted Serpent Head positioned at upper crest, boldly serpentine with brow horns & glowing ember eye
    head_svg = f"""
    <g transform="translate(652, 86) rotate(-146)">
      <!-- Drop shadow & ambient teal aura -->
      <polygon points="28,2 8,15 -14,10 -20,2 -14,-10 8,-15" fill="{t['bg_abyss']}" opacity="0.55"/>
      <polygon points="27,0 7,13.5 -13,9 -19,0 -13,-9 7,-13.5" fill="{t['serpent_teal']}" opacity="0.22"/>
      <!-- Subtle forked tongue hint -->
      <path d="M23,0 L31,0 M31,0 L36,-3.2 M31,0 L36,3.2" fill="none" stroke="{t['ember']}" stroke-width="1.25" stroke-linecap="round" opacity="0.82"/>
      <!-- Faceted obsidian-teal head crest -->
      <polygon points="24,0 6,11 -11,7.5 -16,0 -11,-7.5 6,-11"
               fill="{t['bg_surface']}" stroke="{t['serpent_teal']}" stroke-width="1.9" stroke-linejoin="round"/>
      <!-- Horned bronze brow crests -->
      <path d="M16,0 L4,6.8 L-10,4.8 L-14,7.5 M16,0 L4,-6.8 L-10,-4.8 L-14,-7.5"
            fill="none" stroke="{t['bronze_bright']}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" opacity="0.92"/>
      <!-- Center crown diamond -->
      <polygon points="10,0 2,3 -6,0 2,-3" fill="{t['serpent_cyan']}" opacity="0.45"/>
      <!-- Glowing Serpent Eye -->
      <g class="eye-glow">
        <circle cx="5" cy="4.2" r="4.8" fill="{t['serpent_teal']}" opacity="0.34"/>
        <polygon points="8.6,4.2 5,6.2 1.6,4.2 5,2.2" fill="{t['text_marble']}"/>
        <circle cx="5.2" cy="4.2" r="1.25" fill="{t['ember']}"/>
      </g>
    </g>"""

    body = f"""<g clip-path="url(#bn-clip)">
  <!-- Deep Obsidian Base & Dual Nebulae -->
  <rect width="{w}" height="{h}" fill="url(#bn-bg)"/>
  <rect width="{w}" height="{h}" fill="url(#bn-nebula-teal)"/>
  <rect width="{w}" height="{h}" fill="url(#bn-nebula-bronze)"/>

  <!-- Fine Celestial Horizon & Orbit Rings -->
  <g stroke="{t['border_hairline']}" stroke-opacity="0.045" stroke-width="1" fill="none">
    <line x1="24" y1="186" x2="{w-24}" y2="186"/>
    <circle cx="646" cy="186" r="192"/>
  </g>

  <!-- Multi-plane Ambient Starfield -->
  {starfield_svg(4207, w, h, 54, x_min=26, x_max=w-24, y_min=22, y_max=h-22)}

  <!-- Astrolabe Ring & Ticks -->
  <g class="astrolabe" fill="none">
    <circle cx="646" cy="186" r="134" stroke="{t['bronze']}" stroke-width="1.0" opacity="0.34"/>
    <circle cx="646" cy="186" r="102" stroke="{t['serpent_teal']}" stroke-width="0.9" stroke-dasharray="3 7" opacity="0.34"/>
    <circle cx="646" cy="186" r="68" stroke="{t['border_hairline']}" stroke-width="0.8" opacity="0.09"/>
    <path d="{' '.join(ticks)}" stroke="{t['bronze']}" stroke-width="1.0" opacity="0.32"/>
  </g>

  <!-- Living Sculpted Blue Serpent -->
  <g class="serpent-living">
    <!-- Layered GPU-friendly ambient aura + volumetric drop shadow -->
    <path d="{spine_d}" fill="none" stroke="{t['serpent_teal']}" stroke-width="28" stroke-linecap="round" opacity="0.07"/>
    <path d="{spine_d}" fill="none" stroke="{t['serpent_azure']}" stroke-width="17" stroke-linecap="round" opacity="0.12"/>
    <path d="{ribbon_d}" transform="translate(3, 5)" fill="{t['bg_abyss']}" opacity="0.62"/>
    <!-- Tapered Sculpted Body -->
    <path d="{ribbon_d}" fill="url(#bn-body)" opacity="0.94"/>
    <path d="{ribbon_d}" fill="none" stroke="{t['text_marble']}" stroke-width="0.8" stroke-opacity="0.34"/>
    <!-- Engraved Dorsal Scale Chevrons -->
    <path d="{' '.join(chevrons)}" fill="none" stroke="{t['bg_abyss']}" stroke-width="1.35" opacity="0.52" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Subtle Inner Dorsal Spine -->
    <path d="{spine_d}" fill="none" stroke="{t['text_marble']}" stroke-width="1.05" stroke-linecap="round" opacity="0.36"/>
    <!-- Continuous Bioluminescent Energy Pulses (looping seamlessly) -->
    <path class="energy-main" pathLength="1" d="{spine_d}" fill="none" stroke="url(#bn-pulse)" stroke-width="3.4" stroke-linecap="round" opacity="0.96"/>
    <path class="energy-spark" pathLength="1" d="{spine_d}" fill="none" stroke="{t['bronze_bright']}" stroke-width="2.0" stroke-linecap="round" opacity="0.94"/>
    <!-- Sculpted Serpent Head -->
    {head_svg}
    <!-- Draco Constellation Star Nodes -->
    {''.join(star_nodes_svg)}
  </g>

  <!-- Left Editorial Composition -->
  {serpent_crest_svg(68, 58, scale=0.82)}
  <text x="102" y="66" font-family="{FONTS['mono']}" font-size="23.5" font-weight="600" letter-spacing="1.6" fill="{t['serpent_teal']}">THE BLUE SERPENT</text>

  <!-- Primary Display Typography (all >= 23.5px -> >= 10.2px at 360px mobile) -->
  <g font-family="{FONTS['display']}">
    <text x="44" y="148" font-size="50" font-weight="600" fill="{t['text_marble']}">Muhammad Iqbal</text>
    <text x="44" y="204" font-size="50" font-weight="600" fill="{t['text_marble']}">Latif</text>
  </g>

  <!-- Bronze Rule + Classical Greek Epigraph Accent beside surname -->
  <line x1="176" y1="191" x2="256" y2="191" stroke="{t['bronze']}" stroke-width="1.4" opacity="0.72"/>
  <text x="270" y="199" font-family="{FONTS['display']}" font-size="24" letter-spacing="4" fill="{t['bronze_bright']}" opacity="0.90">ΔΡΑΚΩΝ</text>

  <!-- Soft Moving Light Sweep Over Headline -->
  <g clip-path="url(#bn-title-clip)">
    <rect class="title-sheen" x="34" y="88" width="170" height="145" fill="url(#bn-title-sheen)" transform="skewX(-18)"/>
  </g>

  <!-- Subtitle & Focus Line -->
  <text x="46" y="256" font-family="{FONTS['sans']}" font-size="24.5" font-weight="500" fill="{t['text_secondary']}">Offensive Security &amp; Red Teaming</text>
  <line x1="46" y1="274" x2="430" y2="274" stroke="url(#bn-serpent)" stroke-width="1.2" opacity="0.45"/>
  <text x="46" y="305" font-family="{FONTS['sans']}" font-size="23.5" fill="{t['text_muted']}">Islamabad  ·  Active Directory  ·  Supply Chain</text>

  <!-- Subtle Recessed Greek Meander Frieze (Top & Bottom Hairlines) -->
  <rect x="24" y="8" width="{w-48}" height="9" fill="url(#bn-key)"/>
  <rect x="24" y="{h-17}" width="{w-48}" height="9" fill="url(#bn-key)"/>

  <!-- Fine Mitered Corner Accents -->
  <g fill="none" stroke="{t['serpent_teal']}" stroke-width="1.3" opacity="0.55">
    <path d="M12,28 V12 H28"/>
    <path d="M{w-28},12 H{w-12} V28"/>
    <path d="M12,{h-28} V{h-12} H28"/>
    <path d="M{w-28},{h-12} H{w-12} V{h-28}"/>
  </g>

  <!-- Outer Specular Border -->
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#bn-rim)" stroke-width="1.4"/>
</g>"""

    svg = svg_doc(
        w,
        h,
        "Muhammad Iqbal Latif — The Blue Serpent",
        "Animated obsidian hero banner featuring a sculpted coiled Blue Serpent constellation, astrolabe rings, and offensive security identity.",
        defs,
        css,
        body,
    )
    write_svg_checked(str(ASSETS_DIR / "banner.svg"), svg)


# =============================================================================
# 2. SLIM LINK NAV STRIP (assets/nav-strip.svg — 760x58, master loop T = 8s)
# =============================================================================
def build_nav_strip() -> None:
    t = TOKENS
    w, h = 760, 58
    items = [
        ("Email", "mail", t["serpent_teal"]),
        ("Portfolio", "globe", t["serpent_azure"]),
        ("TryHackMe", "shield", t["bronze_bright"]),
        ("Hack The Box", "cube", t["serpent_teal"]),
    ]

    def nav_icon(kind: str, cx: float, cy: float, col: str) -> str:
        s = f'fill="none" stroke="{col}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"'
        if kind == "mail":
            return (
                f'<g transform="translate({cx:.1f},{cy:.1f})">'
                f'<rect x="-9" y="-6.5" width="18" height="13" rx="2" {s}/>'
                f'<path d="M-8.5,-5.5 L0,1 L8.5,-5.5" {s}/></g>'
            )
        if kind == "globe":
            return (
                f'<g transform="translate({cx:.1f},{cy:.1f})">'
                f'<circle cx="0" cy="0" r="8" {s}/>'
                f'<ellipse cx="0" cy="0" rx="3.8" ry="8" {s}/>'
                f'<line x1="-8" y1="0" x2="8" y2="0" {s}/></g>'
            )
        if kind == "shield":
            return (
                f'<g transform="translate({cx:.1f},{cy:.1f})">'
                f'<path d="M0,-8.5 L7.5,-5 V1 C7.5,5.5 4,8 0,9.5 C-4,8 -7.5,5.5 -7.5,1 V-5 Z" {s}/>'
                f'<circle cx="0" cy="0.5" r="2.1" fill="{col}"/></g>'
            )
        return (
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<polygon points="0,-8.5 7.5,-4.2 7.5,4.2 0,8.5 -7.5,4.2 -7.5,-4.2" {s}/>'
            f'<path d="M0,0 V8.5 M-7.5,-4.2 L0,0 L7.5,-4.2" {s}/></g>'
        )

    seg_w = w / 4.0
    cells = []
    for i, (label, kind, col) in enumerate(items):
        x0 = i * seg_w
        cx = x0 + seg_w / 2.0
        # Balance icon + label visually inside each 190px slot
        approx_w = len(label) * 11.4 + 28
        ix = cx - approx_w / 2.0 + 10
        tx = ix + 18
        cells.append(nav_icon(kind, ix, h / 2.0, col))
        cells.append(
            f'<text x="{tx:.1f}" y="36.5" font-family="{FONTS["sans"]}" font-size="21.5" '
            f'font-weight="500" fill="{t["text_marble"]}">{esc(label)}</text>'
        )
        if i > 0:
            cells.append(
                f'<line x1="{x0:.1f}" y1="15" x2="{x0:.1f}" y2="{h-15}" '
                f'stroke="{t["border_hairline"]}" stroke-opacity="0.12" stroke-width="1"/>'
            )
            cells.append(
                f'<polygon points="{x0:.1f},26 {x0+3:.1f},29 {x0:.1f},32 {x0-3:.1f},29" '
                f'fill="{t["bronze"]}" opacity="0.72"/>'
            )

    defs = f"""{panel_frame_defs('nv')}
  <clipPath id="nv-clip"><rect width="{w}" height="{h}" rx="10"/></clipPath>"""
    css = f"""
  .nv-sheen {{ animation: nvSweep 8s {MOTION['ease_sweep']} infinite; }}
  @keyframes nvSweep {{
    0%, 15% {{ transform: translateX(-180px); opacity: 0; }}
    25% {{ opacity: 1; }}
    60% {{ transform: translateX(820px); opacity: 0; }}
    100% {{ transform: translateX(820px); opacity: 0; }}
  }}
  .nv-rail {{ stroke-dasharray: 0.14 0.86; animation: nvFlow 8s linear infinite; }}
  @keyframes nvFlow {{
    0% {{ stroke-dashoffset: 1; }}
    100% {{ stroke-dashoffset: 0; }}
  }}"""
    body = f"""<g clip-path="url(#nv-clip)">
  <rect width="{w}" height="{h}" fill="url(#nv-bg)"/>
  <line x1="16" y1="2.5" x2="{w-16}" y2="2.5" stroke="{t['serpent_teal']}" stroke-opacity="0.18" stroke-width="1.2"/>
  <line class="nv-rail" pathLength="1" x1="16" y1="2.5" x2="{w-16}" y2="2.5" stroke="url(#nv-serpent)" stroke-width="1.8" stroke-linecap="round"/>
  {''.join(cells)}
  <rect class="nv-sheen" x="0" y="0" width="140" height="{h}" fill="url(#nv-sheen)" transform="skewX(-18)"/>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="9.5" fill="none" stroke="url(#nv-rim)" stroke-width="1.2"/>
</g>"""
    svg = svg_doc(
        w,
        h,
        "Navigation portals — Email, Portfolio, TryHackMe, Hack The Box",
        "Obsidian navigation strip listing Email, Portfolio, TryHackMe, and Hack The Box portals.",
        defs,
        css,
        body,
    )
    write_svg_checked(str(ASSETS_DIR / "nav-strip.svg"), svg)


# =============================================================================
# 3. SERPENT DIVIDERS (assets/divider-dark.svg & assets/divider-light.svg)
# =============================================================================
def build_dividers() -> None:
    t = TOKENS
    w, h = 830, 22
    # Gentle rhythmic serpent sine wave along center of the rule
    wave_d = (
        "M24,11 H334 "
        "C354,11 360,3.5 378,3.5 "
        "C396,3.5 402,18.5 415,18.5 "
        "C428,18.5 434,3.5 452,3.5 "
        "C470,3.5 476,11 496,11 "
        "H806"
    )
    for mode in ("dark", "light"):
        if mode == "dark":
            c1, c2, star, base_op = t["serpent_teal"], t["serpent_azure"], t["bronze_bright"], "0.24"
        else:
            c1, c2, star, base_op = t["light_teal"], t["light_azure"], t["light_bronze"], "0.34"

        defs = f"""
  <linearGradient id="dv-{mode}" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{c1}" stop-opacity="0"/>
    <stop offset="16%" stop-color="{c1}" stop-opacity="0.9"/>
    <stop offset="50%" stop-color="{c2}" stop-opacity="1"/>
    <stop offset="84%" stop-color="{c1}" stop-opacity="0.9"/>
    <stop offset="100%" stop-color="{c2}" stop-opacity="0"/>
  </linearGradient>"""
        css = """
  .dv-pulse { stroke-dasharray: 0.14 0.86; animation: dvFlow 6s linear infinite; }
  @keyframes dvFlow { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }"""
        body = f"""
  <path d="{wave_d}" fill="none" stroke="url(#dv-{mode})" stroke-width="1.3" opacity="{base_op}" stroke-linecap="round"/>
  <path class="dv-pulse" pathLength="1" d="{wave_d}" fill="none" stroke="url(#dv-{mode})" stroke-width="2.1" stroke-linecap="round"/>
  <polygon points="415,6.5 418.2,11 415,15.5 411.8,11" fill="{star}" opacity="0.9"/>
  <circle cx="334" cy="11" r="2.1" fill="{c1}" opacity="0.72"/>
  <circle cx="496" cy="11" r="2.1" fill="{c2}" opacity="0.72"/>"""
        svg = svg_doc(
            w,
            h,
            "Section divider",
            "Thin animated serpent-wave horizontal divider.",
            defs,
            css,
            body,
            role="presentation",
        )
        write_svg_checked(str(ASSETS_DIR / f"divider-{mode}.svg"), svg)


# =============================================================================
# 4. SECTION HEADERS (assets/h-{slug}-{dark,light}.svg — 740x52, T = 8s)
# =============================================================================
def build_section_headers() -> None:
    t = TOKENS
    w, h = 740, 52
    sections = [
        ("about", "01", "About"),
        ("dashboard", "02", "Telemetry"),
        ("arsenal", "03", "Arsenal"),
        ("experience", "04", "Experience"),
        ("projects", "05", "Projects"),
        ("arena", "06", "CTF Arena"),
        ("credentials", "07", "Credentials"),
        ("contact", "08", "Contact"),
    ]
    for slug, num, label in sections:
        for mode in ("dark", "light"):
            if mode == "dark":
                ink = t["text_marble"]
                c_pri = t["serpent_teal"]
                c_sec = t["serpent_azure"]
                c_acc = t["bronze_bright"]
                badge_bg = t["bg_surface"]
                badge_bd = t["serpent_teal"]
                rule_op = "0.26"
            else:
                ink = t["light_ink"]
                c_pri = t["light_teal"]
                c_sec = t["light_azure"]
                c_acc = t["light_bronze"]
                badge_bg = "#F1F5F9"
                badge_bd = t["light_teal"]
                rule_op = "0.35"

            # Compute rule start cleanly past title
            title_x = 96
            rule_start = title_x + int(len(label) * 16.5) + 24
            rule_end = w - 82
            mid = (rule_start + rule_end) / 2.0
            wave_rule = (
                f"M{rule_start},28 H{mid-36:.1f} "
                f"C{mid-22:.1f},28 {mid-18:.1f},21 {mid-6:.1f},21 "
                f"C{mid+6:.1f},21 {mid+10:.1f},35 {mid+22:.1f},35 "
                f"C{mid+34:.1f},35 {mid+38:.1f},28 {mid+52:.1f},28 "
                f"H{rule_end}"
            )

            defs = f"""
  <linearGradient id="hd-{slug}-{mode}" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{c_pri}"/>
    <stop offset="65%" stop-color="{c_sec}"/>
    <stop offset="100%" stop-color="{c_acc}"/>
  </linearGradient>
  {meander_pattern_def(f'hk-{slug}-{mode}', c_acc, opacity=0.48, width=20.0, height=9.0, stroke_width=1.2)}"""

            css = """
  .hd-icon { animation: hdBreath 4s ease-in-out infinite; }
  @keyframes hdBreath { 0%, 100% { opacity: 0.86; } 50% { opacity: 1; } }
  .hd-flow { stroke-dasharray: 0.20 0.80; animation: hdSlide 8s linear infinite; }
  @keyframes hdSlide { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }"""

            body = f"""
  <!-- Custom Icon Medallion -->
  <rect x="4" y="7" width="38" height="38" rx="9" fill="{badge_bg}" stroke="{badge_bd}" stroke-opacity="0.34" stroke-width="1.2"/>
  <g class="hd-icon" transform="translate(23, 26)">
    {section_icon(slug, c_pri, c_sec, c_acc)}
  </g>
  <!-- Index + Editorial Title (min font 21px -> 10.2px on 360px mobile) -->
  <text x="54" y="34" font-family="{FONTS['mono']}" font-size="21" font-weight="600" fill="{c_acc}">{num}</text>
  <text x="{title_x}" y="35" font-family="{FONTS['display']}" font-size="28" font-weight="600" fill="{ink}">{esc(label)}</text>
  <!-- Living Serpent Extension Rule -->
  <path d="{wave_rule}" fill="none" stroke="url(#hd-{slug}-{mode})" stroke-width="1.35" opacity="{rule_op}" stroke-linecap="round"/>
  <path class="hd-flow" pathLength="1" d="{wave_rule}" fill="none" stroke="url(#hd-{slug}-{mode})" stroke-width="2.0" stroke-linecap="round"/>
  <!-- Delicate Meander Tail Accent -->
  <rect x="{w-68}" y="23.5" width="62" height="9" fill="url(#hk-{slug}-{mode})"/>"""

            svg = svg_doc(
                w,
                h,
                f"{num} — {label}",
                f"Section header for {label} with custom geometric icon and serpent line.",
                defs,
                css,
                body,
            )
            write_svg_checked(str(ASSETS_DIR / f"h-{slug}-{mode}.svg"), svg)


# =============================================================================
# 5. ARSENAL — LIVING SERPENT CONSTELLATION (assets/arsenal.svg — 780x490, T=12s)
# =============================================================================
def build_arsenal() -> None:
    t = TOKENS
    w, h = 780, 490

    # 11 real domains positioned cleanly with guaranteed >= 70px clearance between all labels
    nodes = [
        # (x, y, label, dx, dy, anchor, group)
        (114, 114, "Active Directory", 0, -26, "middle", "off"),
        (246, 166, "Web & API Testing", 0, 35, "middle", "off"),
        (376, 108, "Android Security", 0, -26, "middle", "off"),
        (536, 166, "Reverse Engineering", 0, 35, "middle", "off"),
        (686, 108, "Binary Exploitation", 62, -26, "end", "off"),
        (652, 262, "OSINT", 24, 7, "start", "both"),
        (520, 320, "Digital Forensics", 0, 36, "middle", "def"),
        (356, 266, "Malware Analysis", 0, -25, "middle", "def"),
        (194, 316, "Threat Intelligence", -6, -25, "middle", "def"),
        (144, 404, "Incident Response", -18, 34, "start", "def"),
        (480, 402, "SOC Automation", 0, 35, "middle", "def"),
    ]
    pts = [(n[0], n[1]) for n in nodes]
    spine_d = catmull_rom_to_bezier(pts)

    defs = f"""{panel_frame_defs('ar')}
  <radialGradient id="ar-glow-off" cx="380" cy="120" r="280" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['serpent_teal']}" stop-opacity="0.15"/>
    <stop offset="100%" stop-color="{t['bg_base']}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="ar-glow-def" cx="350" cy="360" r="280" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['bronze']}" stop-opacity="0.13"/>
    <stop offset="100%" stop-color="{t['bg_base']}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="ar-spine" x1="100" y1="80" x2="450" y2="420" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['serpent_teal']}"/>
    <stop offset="46%" stop-color="{t['serpent_azure']}"/>
    <stop offset="56%" stop-color="{t['text_marble']}"/>
    <stop offset="100%" stop-color="{t['bronze_bright']}"/>
  </linearGradient>
  <clipPath id="ar-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>"""

    css = f"""
  .ar-flow-1 {{ stroke-dasharray: 0.14 0.86; animation: arFlow 6s linear infinite; }}
  .ar-flow-2 {{ stroke-dasharray: 0.05 0.95; animation: arFlow 12s linear -3s infinite; }}
  @keyframes arFlow {{ 0% {{ stroke-dashoffset: 1; }} 100% {{ stroke-dashoffset: 0; }} }}
  .ar-ring-a {{ animation: arPulse 6s ease-in-out -0.5s infinite; }}
  .ar-ring-b {{ animation: arPulse 4s ease-in-out -1.5s infinite; }}
  .ar-ring-c {{ animation: arPulse 6s ease-in-out -3.5s infinite; }}
  @keyframes arPulse {{ 0%, 100% {{ opacity: 0.42; }} 50% {{ opacity: 0.95; }} }}
  .stars-a {{ animation: sDrift 12s ease-in-out infinite; }}
  .stars-b {{ animation: sDrift 12s ease-in-out -6s infinite; }}
  .stars-c {{ animation: sTw 6s ease-in-out -2s infinite; }}
  @keyframes sDrift {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-3px); }} }}
  @keyframes sTw {{ 0%, 100% {{ opacity: 0.35; }} 50% {{ opacity: 0.9; }} }}"""

    star_els = []
    label_els = []
    for i, (x, y, label, dx, dy, anchor, grp) in enumerate(nodes):
        col = (
            t["serpent_teal"]
            if grp == "off"
            else t["bronze_bright"]
            if grp == "def"
            else t["text_marble"]
        )
        cls = ("ar-ring-a", "ar-ring-b", "ar-ring-c")[i % 3]
        extra = ""
        if grp == "both":
            extra = (
                f'<circle cx="{x}" cy="{y}" r="16" fill="none" stroke="{t["serpent_teal"]}" '
                f'stroke-width="1.2" stroke-dasharray="4 4" opacity="0.75"/>'
            )
        star_els.append(
            f'<g class="{cls}">'
            f'<circle cx="{x}" cy="{y}" r="18" fill="{col}" opacity="0.16"/>'
            f'<circle cx="{x}" cy="{y}" r="10.5" fill="none" stroke="{col}" stroke-width="1.1" opacity="0.45"/>'
            f"{extra}</g>"
            f'<circle cx="{x}" cy="{y}" r="5.2" fill="{t["bg_base"]}" stroke="{col}" stroke-width="2.2"/>'
            f'<circle cx="{x}" cy="{y}" r="2.2" fill="{t["text_marble"]}"/>'
        )
        label_els.append(
            f'<text x="{x+dx}" y="{y+dy}" text-anchor="{anchor}" '
            f'font-family="{FONTS["sans"]}" font-size="22" font-weight="500" fill="{t["text_marble"]}">{esc(label)}</text>'
        )

    body = f"""<g clip-path="url(#ar-clip)">
  <rect width="{w}" height="{h}" fill="url(#ar-bg)"/>
  <rect width="{w}" height="{h}" fill="url(#ar-glow-off)"/>
  <rect width="{w}" height="{h}" fill="url(#ar-glow-def)"/>

  <!-- Celestial Coordinate Arcs -->
  <g fill="none" stroke="{t['border_hairline']}" stroke-opacity="0.06" stroke-width="1">
    <circle cx="390" cy="245" r="165"/>
    <circle cx="390" cy="245" r="275" stroke-dasharray="4 8"/>
    <line x1="26" y1="224" x2="{w-26}" y2="224" stroke-dasharray="3 6"/>
  </g>
  {starfield_svg(9011, w, h, 46, x_min=22, x_max=w-22, y_min=20, y_max=h-52)}

  <!-- Subtle Hemisphere Watermarks -->
  <text x="30" y="42" font-family="{FONTS['mono']}" font-size="22" fill="{t['serpent_teal']}" opacity="0.65">OFFENSE</text>
  <text x="30" y="252" font-family="{FONTS['mono']}" font-size="22" fill="{t['bronze_bright']}" opacity="0.65">DEFENSE</text>

  <!-- Living Serpent Constellation Spine -->
  <path d="{spine_d}" fill="none" stroke="url(#ar-spine)" stroke-width="13" stroke-linecap="round" opacity="0.10"/>
  <path d="{spine_d}" fill="none" stroke="url(#ar-spine)" stroke-width="2.4" stroke-linecap="round" opacity="0.58"/>
  <path class="ar-flow-1" pathLength="1" d="{spine_d}" fill="none" stroke="{t['serpent_teal']}" stroke-width="3.2" stroke-linecap="round"/>
  <path class="ar-flow-2" pathLength="1" d="{spine_d}" fill="none" stroke="{t['bronze_bright']}" stroke-width="2.2" stroke-linecap="round"/>

  <!-- Star Nodes & Labels -->
  {''.join(star_els)}
  {''.join(label_els)}

  <!-- Legend Bar (all >= 22px) -->
  <line x1="28" y1="452" x2="{w-28}" y2="452" stroke="{t['border_hairline']}" stroke-opacity="0.10" stroke-width="1"/>
  <g font-family="{FONTS['mono']}" font-size="22" fill="{t['text_secondary']}">
    <circle cx="48" cy="472" r="5" fill="{t['serpent_teal']}"/><text x="62" y="479">Offense</text>
    <circle cx="222" cy="472" r="5" fill="{t['text_marble']}" stroke="{t['serpent_teal']}" stroke-width="1.5"/><text x="236" y="479">Shared</text>
    <circle cx="384" cy="472" r="5" fill="{t['bronze_bright']}"/><text x="398" y="479">Defense</text>
    <text x="{w-28}" y="479" text-anchor="end" fill="{t['text_muted']}">11 Domains</text>
  </g>

  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#ar-rim)" stroke-width="1.4"/>
</g>"""
    svg = svg_doc(
        w,
        h,
        "Arsenal — Skills Serpent Constellation",
        "Eleven offensive, shared, and defensive security domains linked along an animated Blue Serpent constellation.",
        defs,
        css,
        body,
    )
    write_svg_checked(str(ASSETS_DIR / "arsenal.svg"), svg)


# =============================================================================
# 6. EXPERIENCE VERTICAL TIMELINE (assets/experience.svg — 760x390, T=8s)
# =============================================================================
def build_experience() -> None:
    t = TOKENS
    w, h = 760, 390
    spine_d = "M60,52 C72,110 48,162 60,214 C72,266 48,312 60,348"

    defs = f"""{panel_frame_defs('ex')}
  <linearGradient id="ex-spine" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{t['serpent_teal']}"/>
    <stop offset="50%" stop-color="{t['serpent_azure']}"/>
    <stop offset="100%" stop-color="{t['bronze_bright']}"/>
  </linearGradient>
  <clipPath id="ex-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>"""

    css = """
  .ex-flow { stroke-dasharray: 0.22 0.78; animation: exFlow 8s linear infinite; }
  @keyframes exFlow { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .ex-ring-1 { animation: exPulse 4s ease-in-out infinite; }
  .ex-ring-2 { animation: exPulse 4s ease-in-out -2s infinite; }
  @keyframes exPulse { 0%, 100% { opacity: 0.35; } 50% { opacity: 0.95; } }"""

    def chip(x: float, y: float, text: str, col: str) -> tuple[str, float]:
        cw = int(len(text) * 12.6 + 26)
        el = (
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw}" height="34" rx="7" '
            f'fill="{t["bg_elevated"]}" stroke="{col}" stroke-opacity="0.34" stroke-width="1"/>'
            f'<text x="{x + cw/2:.1f}" y="{y + 24:.1f}" text-anchor="middle" '
            f'font-family="{FONTS["mono"]}" font-size="21.5" fill="{t["text_marble"]}">{esc(text)}</text>'
        )
        return el, cw

    c1a, w1a = chip(114, 134, "Wazuh + n8n", t["serpent_teal"])
    c1b, w1b = chip(114 + w1a + 12, 134, "ELK Telemetry", t["serpent_azure"])
    c1c, _ = chip(114 + w1a + w1b + 24, 134, "IoC & IR", t["bronze"])

    c2a, w2a = chip(114, 306, "Android RE", t["bronze_bright"])
    c2b, w2b = chip(114 + w2a + 12, 306, "API Testing", t["serpent_teal"])
    c2c, _ = chip(114 + w2a + w2b + 24, 306, "MASVS · CVSS", t["serpent_azure"])

    body = f"""<g clip-path="url(#ex-clip)">
  <rect width="{w}" height="{h}" fill="url(#ex-bg)"/>

  <!-- Living Vertical Serpent Spine -->
  <path d="{spine_d}" fill="none" stroke="url(#ex-spine)" stroke-width="10" stroke-linecap="round" opacity="0.10"/>
  <path d="{spine_d}" fill="none" stroke="url(#ex-spine)" stroke-width="2.4" stroke-linecap="round" opacity="0.50"/>
  <path class="ex-flow" pathLength="1" d="{spine_d}" fill="none" stroke="{t['serpent_teal']}" stroke-width="3.2" stroke-linecap="round"/>

  <!-- Milestone 1: ITSOLERA Pvt Ltd -->
  <g class="ex-ring-1">
    <circle cx="60" cy="84" r="18" fill="{t['serpent_teal']}" opacity="0.18"/>
    <circle cx="60" cy="84" r="12" fill="none" stroke="{t['serpent_teal']}" stroke-width="1.3"/>
  </g>
  <circle cx="60" cy="84" r="6" fill="{t['bg_base']}" stroke="{t['serpent_teal']}" stroke-width="2.4"/>
  <circle cx="60" cy="84" r="2.4" fill="{t['text_marble']}"/>
  <line x1="74" y1="84" x2="96" y2="84" stroke="{t['serpent_teal']}" stroke-opacity="0.45" stroke-width="1.3"/>

  <rect x="96" y="28" width="636" height="156" rx="11" fill="{t['bg_surface']}" stroke="{t['border_hairline']}" stroke-opacity="0.11" stroke-width="1.1"/>
  <rect x="96" y="28" width="4" height="156" rx="2" fill="{t['serpent_teal']}"/>
  <text x="114" y="64" font-family="{FONTS['display']}" font-size="26" font-weight="600" fill="{t['text_marble']}">SOC &amp; Cybersecurity Intern</text>
  <text x="714" y="62" text-anchor="end" font-family="{FONTS['mono']}" font-size="21.5" fill="{t['bronze_bright']}">Jun–Aug 2026</text>
  <text x="114" y="102" font-family="{FONTS['sans']}" font-size="22" fill="{t['text_secondary']}">ITSOLERA Pvt Ltd  ·  Islamabad</text>
  {c1a}{c1b}{c1c}

  <!-- Milestone 2: Watchium Digital Security -->
  <g class="ex-ring-2">
    <circle cx="60" cy="256" r="18" fill="{t['bronze']}" opacity="0.18"/>
    <circle cx="60" cy="256" r="12" fill="none" stroke="{t['bronze_bright']}" stroke-width="1.3"/>
  </g>
  <circle cx="60" cy="256" r="6" fill="{t['bg_base']}" stroke="{t['bronze_bright']}" stroke-width="2.4"/>
  <circle cx="60" cy="256" r="2.4" fill="{t['text_marble']}"/>
  <line x1="74" y1="256" x2="96" y2="256" stroke="{t['bronze_bright']}" stroke-opacity="0.45" stroke-width="1.3"/>

  <rect x="96" y="200" width="636" height="156" rx="11" fill="{t['bg_surface']}" stroke="{t['border_hairline']}" stroke-opacity="0.11" stroke-width="1.1"/>
  <rect x="96" y="200" width="4" height="156" rx="2" fill="{t['bronze_bright']}"/>
  <text x="114" y="236" font-family="{FONTS['display']}" font-size="26" font-weight="600" fill="{t['text_marble']}">Vulnerability Assessment Intern</text>
  <text x="714" y="234" text-anchor="end" font-family="{FONTS['mono']}" font-size="21.5" fill="{t['serpent_teal']}">Jun–Jul 2026</text>
  <text x="114" y="274" font-family="{FONTS['sans']}" font-size="22" fill="{t['text_secondary']}">Watchium Digital Security</text>
  {c2a}{c2b}{c2c}

  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#ex-rim)" stroke-width="1.4"/>
</g>"""
    svg = svg_doc(
        w,
        h,
        "Experience — Vertical Security Timeline",
        "Vertical timeline detailing internships at ITSOLERA Pvt Ltd and Watchium Digital Security.",
        defs,
        css,
        body,
    )
    write_svg_checked(str(ASSETS_DIR / "experience.svg"), svg)


# =============================================================================
# 7. PROJECTS — FLAGSHIP DEEPGUARD + TWIN COMPANION PLATES
# =============================================================================
def build_projects() -> None:
    t = TOKENS

    # --- 7A. Flagship DeepGuard (760x290, T=10s) ---
    w, h = 760, 290
    defs = f"""{panel_frame_defs('dg')}
  <radialGradient id="dg-glow" cx="620" cy="60" r="240" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['serpent_teal']}" stop-opacity="0.16"/>
    <stop offset="100%" stop-color="{t['bg_base']}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="dg-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>"""

    css = f"""
  .dg-pipe {{ stroke-dasharray: 0.18 0.82; animation: dgFlow 5s linear infinite; }}
  @keyframes dgFlow {{ 0% {{ stroke-dashoffset: 1; }} 100% {{ stroke-dashoffset: 0; }} }}
  .dg-node-1 {{ animation: dgNode 10s ease-in-out -0.0s infinite; }}
  .dg-node-2 {{ animation: dgNode 10s ease-in-out -2.5s infinite; }}
  .dg-node-3 {{ animation: dgNode 10s ease-in-out -5.0s infinite; }}
  .dg-node-4 {{ animation: dgNode 10s ease-in-out -7.5s infinite; }}
  @keyframes dgNode {{
    0%, 100% {{ opacity: 0.32; }}
    20% {{ opacity: 1; }}
    45% {{ opacity: 0.32; }}
  }}
  .dg-sheen {{ animation: dgSweep 10s {MOTION['ease_sweep']} infinite; }}
  @keyframes dgSweep {{
    0%, 18% {{ transform: translateX(-220px); opacity: 0; }}
    28% {{ opacity: 1; }}
    56% {{ transform: translateX(840px); opacity: 0; }}
    100% {{ transform: translateX(840px); opacity: 0; }}
  }}"""

    # 4-stage pipeline boxes cleanly aligned horizontally with generous symmetric padding
    stages = [
        ("npm Diff", "Code Delta", t["serpent_teal"], "dg-node-1"),
        ("Analysis", "Static & Dyn", t["serpent_azure"], "dg-node-2"),
        ("CodeBERT", "Explain ML", t["serpent_teal"], "dg-node-3"),
        ("Triage", "Chain Score", t["bronze_bright"], "dg-node-4"),
    ]
    box_w, gap = 166, 14
    start_x = 27
    stage_els = []
    for idx, (top_l, bot_l, col, cls) in enumerate(stages):
        bx = start_x + idx * (box_w + gap)
        by = 158
        stage_els.append(
            f'<g>'
            f'<rect x="{bx}" y="{by}" width="{box_w}" height="90" rx="10" '
            f'fill="{t["bg_elevated"]}" stroke="{col}" stroke-opacity="0.34" stroke-width="1.2"/>'
            f'<rect class="{cls}" x="{bx+14}" y="{by+1.5}" width="{box_w-28}" height="3" rx="1.5" fill="{col}"/>'
            f'<circle cx="{bx+20}" cy="{by+27}" r="4.0" fill="{col}"/>'
            f'<text x="{bx+32}" y="{by+34}" font-family="{FONTS["sans"]}" font-size="22" font-weight="600" fill="{t["text_marble"]}">{esc(top_l)}</text>'
            f'<text x="{bx+16}" y="{by+68}" font-family="{FONTS["sans"]}" font-size="21.5" fill="{t["text_secondary"]}">{esc(bot_l)}</text>'
            f"</g>"
        )

    pipe_d = f"M{start_x+box_w},202 H{start_x + 3*(box_w+gap)}"
    body = f"""<g clip-path="url(#dg-clip)">
  <rect width="{w}" height="{h}" fill="url(#dg-bg)"/>
  <rect width="{w}" height="{h}" fill="url(#dg-glow)"/>

  <!-- Top Header Strip -->
  <rect x="30" y="26" width="242" height="34" rx="7" fill="{t['bg_elevated']}" stroke="{t['bronze']}" stroke-opacity="0.48" stroke-width="1.1"/>
  <circle cx="48" cy="43" r="4.2" fill="{t['bronze_bright']}"/>
  <text x="62" y="51" font-family="{FONTS['mono']}" font-size="21.5" fill="{t['bronze_bright']}">FLAGSHIP · FYP</text>
  <text x="{w-30}" y="51" text-anchor="end" font-family="{FONTS['mono']}" font-size="21.5" fill="{t['text_muted']}">2026 – Present</text>

  <!-- Title & Concise Summary -->
  <text x="30" y="102" font-family="{FONTS['display']}" font-size="34" font-weight="600" fill="{t['text_marble']}">DeepGuard</text>
  <text x="220" y="100" font-family="{FONTS['sans']}" font-size="22" fill="{t['serpent_teal']}">npm Supply Chain Security Analyser</text>
  <text x="30" y="136" font-family="{FONTS['sans']}" font-size="21.5" fill="{t['text_secondary']}">Explainable detection of malicious package updates for faster triage</text>

  <!-- Animated Pipeline Spine Behind Nodes -->
  <path d="{pipe_d}" fill="none" stroke="{t['serpent_teal']}" stroke-opacity="0.28" stroke-width="3"/>
  <path class="dg-pipe" pathLength="1" d="{pipe_d}" fill="none" stroke="url(#dg-serpent)" stroke-width="3.6" stroke-linecap="round"/>

  <!-- 4 Pipeline Stage Nodes -->
  {''.join(stage_els)}

  <!-- Bottom Accent Line -->
  <rect class="dg-sheen" x="0" y="0" width="160" height="{h}" fill="url(#dg-sheen)" transform="skewX(-18)"/>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#dg-rim)" stroke-width="1.4"/>
</g>"""
    svg = svg_doc(
        w,
        h,
        "DeepGuard — npm Supply Chain Security Analyser",
        "Flagship final year project architectural card showing npm diff, static and dynamic analysis, CodeBERT ML, and attack-chain triage.",
        defs,
        css,
        body,
    )
    write_svg_checked(str(ASSETS_DIR / "project-deepguard.svg"), svg)

    # --- 7B. Chess Encryption Document System (394x218, paired left, T=8s) ---
    cw, ch = 394, 218
    defs_c = f"""{panel_frame_defs('ch')}
  <clipPath id="ch-clip"><rect width="{cw}" height="{ch}" rx="12"/></clipPath>"""
    css_c = """
  .ch-path { stroke-dasharray: 0.28 0.72; animation: chMove 8s linear infinite; }
  @keyframes chMove { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .ch-pulse { animation: chP 4s ease-in-out infinite; }
  @keyframes chP { 0%, 100% { opacity: 0.55; } 50% { opacity: 1; } }"""
    # Mini 4x4 geometric chessboard fragment + knight L-jump key trail
    squares = []
    ox, oy, sq = 286, 24, 21
    for r in range(4):
        for c in range(4):
            fill = t["bg_elevated"] if (r + c) % 2 == 0 else t["bg_inset"]
            squares.append(
                f'<rect x="{ox+c*sq}" y="{oy+r*sq}" width="{sq}" height="{sq}" fill="{fill}" '
                f'stroke="{t["border_hairline"]}" stroke-opacity="0.08" stroke-width="0.7"/>'
            )
    knight_d = (
        f"M{ox+10.5},{oy+73.5} L{ox+31.5},{oy+31.5} L{ox+73.5},{oy+52.5} "
        f"L{ox+52.5},{oy+10.5} L{ox+10.5},{oy+31.5}"
    )
    body_c = f"""<g clip-path="url(#ch-clip)">
  <rect width="{cw}" height="{ch}" fill="url(#ch-bg)"/>
  <rect x="0" y="0" width="{cw}" height="3" fill="url(#ch-serpent)"/>
  <!-- Chessboard Knight Cipher Diagram -->
  <g>{''.join(squares)}</g>
  <rect x="{ox}" y="{oy}" width="{sq*4}" height="{sq*4}" fill="none" stroke="{t['bronze']}" stroke-opacity="0.45" stroke-width="1"/>
  <path d="{knight_d}" fill="none" stroke="{t['serpent_teal']}" stroke-opacity="0.30" stroke-width="1.6"/>
  <path class="ch-path" pathLength="1" d="{knight_d}" fill="none" stroke="{t['serpent_teal']}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
  <circle class="ch-pulse" cx="{ox+52.5}" cy="{oy+10.5}" r="3.6" fill="{t['bronze_bright']}"/>
  <circle cx="{ox+10.5}" cy="{oy+73.5}" r="3.0" fill="{t['serpent_teal']}"/>

  <!-- Copy (min font 12.5px -> 11.2px on 360px mobile) -->
  <text x="22" y="38" font-family="{FONTS['mono']}" font-size="12.5" font-weight="600" fill="{t['bronze_bright']}">2024  ·  CRYPTOGRAPHY</text>
  <text x="22" y="70" font-family="{FONTS['display']}" font-size="20.5" font-weight="600" fill="{t['text_marble']}">Chess Encryption</text>
  <text x="22" y="95" font-family="{FONTS['display']}" font-size="20.5" font-weight="600" fill="{t['text_marble']}">Document System</text>
  <text x="22" y="132" font-family="{FONTS['sans']}" font-size="13.5" fill="{t['text_secondary']}">Secure document storage backed by a</text>
  <text x="22" y="152" font-family="{FONTS['sans']}" font-size="13.5" fill="{t['text_secondary']}">custom cipher keyed by chess piece</text>
  <text x="22" y="172" font-family="{FONTS['sans']}" font-size="13.5" fill="{t['text_secondary']}">movement patterns.</text>
  <line x1="22" y1="190" x2="{cw-22}" y2="190" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>
  <text x="22" y="206" font-family="{FONTS['mono']}" font-size="12" fill="{t['serpent_teal']}">Custom Cipher  ·  Key Derivation</text>
  <rect x="0.75" y="0.75" width="{cw-1.5}" height="{ch-1.5}" rx="11.5" fill="none" stroke="url(#ch-rim)" stroke-width="1.2"/>
</g>"""
    write_svg_checked(
        str(ASSETS_DIR / "project-chess.svg"),
        svg_doc(
            cw,
            ch,
            "Chess Encryption Document System (2024)",
            "Project card for Chess Encryption Document System with animated knight-move cipher trail.",
            defs_c,
            css_c,
            body_c,
        ),
    )

    # --- 7C. Local Gaming Platform (402x218, paired right, T=8s) ---
    defs_g = f"""{panel_frame_defs('gm')}
  <clipPath id="gm-clip"><rect width="{cw}" height="{ch}" rx="12"/></clipPath>"""
    css_g = """
  .gm-arc { stroke-dasharray: 0.25 0.75; animation: gmFlow 8s linear infinite; }
  @keyframes gmFlow { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .gm-hub { animation: gmPulse 4s ease-in-out infinite; }
  @keyframes gmPulse { 0%, 100% { opacity: 0.60; } 50% { opacity: 1; } }"""
    hx, hy = 328, 66
    mesh_pts = [(hx, hy - 34), (hx + 32, hy - 14), (hx + 24, hy + 28), (hx - 24, hy + 28), (hx - 32, hy - 14)]
    ring_d = "M" + " L".join(f"{x},{y}" for x, y in mesh_pts) + " Z"
    spokes = " ".join(f"M{hx},{hy} L{x},{y}" for x, y in mesh_pts)
    body_g = f"""<g clip-path="url(#gm-clip)">
  <rect width="{cw}" height="{ch}" fill="url(#gm-bg)"/>
  <rect x="0" y="0" width="{cw}" height="3" fill="{t['serpent_azure']}"/>
  <!-- Node.js Local Mesh Diagram -->
  <path d="{spokes}" stroke="{t['serpent_azure']}" stroke-opacity="0.28" stroke-width="1.2" fill="none"/>
  <path d="{ring_d}" stroke="{t['serpent_teal']}" stroke-opacity="0.30" stroke-width="1.3" fill="none"/>
  <path class="gm-arc" pathLength="1" d="{ring_d}" stroke="{t['serpent_azure']}" stroke-width="2.3" fill="none" stroke-linecap="round"/>
  {''.join(f'<circle cx="{x}" cy="{y}" r="3.4" fill="{t["bg_base"]}" stroke="{t["serpent_teal"]}" stroke-width="1.7"/>' for x, y in mesh_pts)}
  <g class="gm-hub">
    <circle cx="{hx}" cy="{hy}" r="12" fill="{t['serpent_azure']}" opacity="0.18"/>
    <circle cx="{hx}" cy="{hy}" r="5.2" fill="{t['serpent_teal']}"/>
  </g>

  <text x="22" y="38" font-family="{FONTS['mono']}" font-size="12.5" font-weight="600" fill="{t['serpent_azure']}">2025  ·  FULL-STACK NODE.JS</text>
  <text x="22" y="70" font-family="{FONTS['display']}" font-size="20.5" font-weight="600" fill="{t['text_marble']}">Local Gaming</text>
  <text x="22" y="95" font-family="{FONTS['display']}" font-size="20.5" font-weight="600" fill="{t['text_marble']}">Platform</text>
  <text x="22" y="132" font-family="{FONTS['sans']}" font-size="13.5" fill="{t['text_secondary']}">Browser-based gaming platform built</text>
  <text x="22" y="152" font-family="{FONTS['sans']}" font-size="13.5" fill="{t['text_secondary']}">across frontend and backend in Node.js,</text>
  <text x="22" y="172" font-family="{FONTS['sans']}" font-size="13.5" fill="{t['text_secondary']}">engineered for local hosting.</text>
  <line x1="22" y1="190" x2="{cw-22}" y2="190" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>
  <text x="22" y="206" font-family="{FONTS['mono']}" font-size="12" fill="{t['serpent_azure']}">Node.js  ·  Frontend &amp; Backend</text>
  <rect x="0.75" y="0.75" width="{cw-1.5}" height="{ch-1.5}" rx="11.5" fill="none" stroke="url(#gm-rim)" stroke-width="1.2"/>
</g>"""
    write_svg_checked(
        str(ASSETS_DIR / "project-gaming.svg"),
        svg_doc(
            cw,
            ch,
            "Local Gaming Platform (2025)",
            "Project card for Local Gaming Platform built in Node.js with animated local mesh emblem.",
            defs_g,
            css_g,
            body_g,
        ),
    )


# =============================================================================
# 8. CTF ARENA ENGRAVED PLAQUES (arena-rank.svg & arena-team.svg — 394x252, T=8s)
# =============================================================================
def build_arena() -> None:
    t = TOKENS
    w, h = 394, 252

    # --- 8A. Competitive Standings Plaque ---
    defs_r = f"""{panel_frame_defs('ar1')}
  <clipPath id="ar1-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css_r = f"""
  .pl-sheen {{ animation: plSweep 8s {MOTION['ease_sweep']} infinite; }}
  @keyframes plSweep {{
    0%, 16% {{ transform: translateX(-160px); opacity: 0; }}
    26% {{ opacity: 1; }}
    58% {{ transform: translateX(460px); opacity: 0; }}
    100% {{ transform: translateX(460px); opacity: 0; }}
  }}
  .pl-glow {{ animation: plGlow 4s ease-in-out infinite; }}
  @keyframes plGlow {{ 0%, 100% {{ opacity: 0.68; }} 50% {{ opacity: 1; }} }}"""

    body_r = f"""<g clip-path="url(#ar1-clip)">
  <rect width="{w}" height="{h}" fill="url(#ar1-bg)"/>
  <text x="22" y="34" font-family="{FONTS['mono']}" font-size="12" font-weight="600" letter-spacing="1.1" fill="{t['bronze_bright']}">COMPETITIVE STANDINGS</text>
  <line x1="22" y1="45" x2="{w-22}" y2="45" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>

  <!-- Engraved Plaque 1: NahamCon CTF -->
  <rect x="20" y="58" width="{w-40}" height="84" rx="9" fill="{t['bg_surface']}" stroke="{t['bronze']}" stroke-opacity="0.36" stroke-width="1.1"/>
  <g class="pl-glow">
    {laurel_branch_svg(56, 100, 19, -1, t['bronze_bright'], t['bronze_muted'], leaves=5)}
    {laurel_branch_svg(56, 100, 19, 1, t['bronze_bright'], t['bronze_muted'], leaves=5)}
    <circle cx="56" cy="97" r="4" fill="{t['bronze_bright']}"/>
  </g>
  <text x="94" y="88" font-family="{FONTS['display']}" font-size="19" font-weight="600" fill="{t['text_marble']}">NahamCon CTF</text>
  <text x="94" y="110" font-family="{FONTS['sans']}" font-size="13" fill="{t['text_secondary']}">Global international competition</text>
  <text x="{w-34}" y="94" text-anchor="end" font-family="{FONTS['mono']}" font-size="22" font-weight="700" fill="{t['bronze_bright']}">17th</text>
  <text x="{w-34}" y="114" text-anchor="end" font-family="{FONTS['mono']}" font-size="12" fill="{t['text_muted']}">of 1,000</text>

  <!-- Engraved Plaque 2: COMSICON CTF -->
  <rect x="20" y="154" width="{w-40}" height="78" rx="9" fill="{t['bg_surface']}" stroke="{t['serpent_teal']}" stroke-opacity="0.30" stroke-width="1.1"/>
  <g transform="translate(56, 193)">
    {section_icon('arena', t['serpent_teal'], t['serpent_azure'], t['bronze_bright'])}
  </g>
  <text x="94" y="184" font-family="{FONTS['display']}" font-size="19" font-weight="600" fill="{t['text_marble']}">COMSICON CTF</text>
  <text x="94" y="206" font-family="{FONTS['sans']}" font-size="13" fill="{t['text_secondary']}">Second Runner-Up</text>
  <text x="{w-34}" y="196" text-anchor="end" font-family="{FONTS['mono']}" font-size="13.5" font-weight="600" fill="{t['serpent_teal']}">PODIUM</text>

  <rect class="pl-sheen" x="0" y="0" width="120" height="{h}" fill="url(#ar1-sheen)" transform="skewX(-18)"/>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#ar1-rim)" stroke-width="1.2"/>
</g>"""
    write_svg_checked(
        str(ASSETS_DIR / "arena-rank.svg"),
        svg_doc(
            w,
            h,
            "CTF Arena — Competitive Standings",
            "Engraved achievement plaques for NahamCon CTF (17th of 1000) and COMSICON CTF (Second Runner-Up).",
            defs_r,
            css_r,
            body_r,
        ),
    )

    # --- 8B. Team & Community Organizing Plaque ---
    defs_t = f"""{panel_frame_defs('ar2')}
  <clipPath id="ar2-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css_t = f"""
  .tm-sheen {{ animation: tmSweep 8s {MOTION['ease_sweep']} -4s infinite; }}
  @keyframes tmSweep {{
    0%, 16% {{ transform: translateX(-160px); opacity: 0; }}
    26% {{ opacity: 1; }}
    58% {{ transform: translateX(460px); opacity: 0; }}
    100% {{ transform: translateX(460px); opacity: 0; }}
  }}
  .tm-dot {{ animation: tmP 4s ease-in-out infinite; }}
  @keyframes tmP {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 1; }} }}"""

    body_t = f"""<g clip-path="url(#ar2-clip)">
  <rect width="{w}" height="{h}" fill="url(#ar2-bg)"/>
  <text x="22" y="34" font-family="{FONTS['mono']}" font-size="12" font-weight="600" letter-spacing="1.1" fill="{t['serpent_teal']}">TEAM &amp; ORGANIZING</text>
  <line x1="22" y1="45" x2="{w-22}" y2="45" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>

  <!-- OWLSEC -->
  <rect x="20" y="58" width="{w-40}" height="68" rx="9" fill="{t['bg_surface']}" stroke="{t['serpent_teal']}" stroke-opacity="0.32" stroke-width="1.1"/>
  <g transform="translate(50, 92)">
    <polygon points="0,-13 11,-6 11,6 0,13 -11,6 -11,-6" fill="none" stroke="{t['serpent_teal']}" stroke-width="1.6"/>
    <circle cx="-3.5" cy="-1" r="2" fill="{t['bronze_bright']}"/>
    <circle cx="3.5" cy="-1" r="2" fill="{t['bronze_bright']}"/>
    <path d="M-3,4 L0,6.5 L3,4" fill="none" stroke="{t['serpent_azure']}" stroke-width="1.3"/>
  </g>
  <text x="76" y="87" font-family="{FONTS['display']}" font-size="19" font-weight="600" fill="{t['text_marble']}">OWLSEC</text>
  <text x="76" y="108" font-family="{FONTS['sans']}" font-size="13" fill="{t['text_secondary']}">Official CTF Team Member</text>
  <circle class="tm-dot" cx="{w-36}" cy="92" r="4" fill="{t['serpent_teal']}"/>

  <!-- Cyber-Hacktivators Club -->
  <rect x="20" y="136" width="{w-40}" height="96" rx="9" fill="{t['bg_surface']}" stroke="{t['bronze']}" stroke-opacity="0.30" stroke-width="1.1"/>
  <text x="34" y="162" font-family="{FONTS['display']}" font-size="18" font-weight="600" fill="{t['text_marble']}">Cyber-Hacktivators Club</text>
  <text x="34" y="182" font-family="{FONTS['sans']}" font-size="12.8" fill="{t['text_secondary']}">Tech &amp; Organizing Team · Since May 2024</text>
  <line x1="34" y1="194" x2="{w-34}" y2="194" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>
  <text x="32" y="216" font-family="{FONTS['mono']}" font-size="12" fill="{t['bronze_bright']}">50 Teams</text>
  <text x="112" y="216" font-family="{FONTS['mono']}" font-size="12" fill="{t['serpent_teal']}">30 Finalists</text>
  <text x="218" y="216" font-family="{FONTS['mono']}" font-size="12" fill="{t['text_secondary']}">CTFd · OSINT/DFIR</text>

  <rect class="tm-sheen" x="0" y="0" width="120" height="{h}" fill="url(#ar2-sheen)" transform="skewX(-18)"/>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#ar2-rim)" stroke-width="1.2"/>
</g>"""
    write_svg_checked(
        str(ASSETS_DIR / "arena-team.svg"),
        svg_doc(
            w,
            h,
            "CTF Arena — Team and Organizing",
            "Plaques for OWLSEC CTF team membership and Cyber-Hacktivators Club CTF organizing and challenge authoring.",
            defs_t,
            css_t,
            body_t,
        ),
    )


# =============================================================================
# 9. CREDENTIALS & RANKINGS (credentials-certs.svg & credentials-ranks.svg)
# =============================================================================
def build_credentials() -> None:
    t = TOKENS
    w, h = 394, 266

    # --- 9A. Certifications & Training ---
    defs_c = f"""{panel_frame_defs('cr1')}
  <clipPath id="cr1-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css_c = """
  .cr-live { animation: crPulse 4s ease-in-out infinite; }
  @keyframes crPulse { 0%, 100% { opacity: 0.42; } 50% { opacity: 1; } }
  .cr-ring { animation: crSpin 8s linear infinite; stroke-dasharray: 0.35 0.65; }
  @keyframes crSpin { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }"""

    body_c = f"""<g clip-path="url(#cr1-clip)">
  <rect width="{w}" height="{h}" fill="url(#cr1-bg)"/>
  <text x="22" y="34" font-family="{FONTS['mono']}" font-size="12" font-weight="600" letter-spacing="1.1" fill="{t['serpent_teal']}">CREDENTIALS &amp; TRAINING</text>
  <line x1="22" y1="45" x2="{w-22}" y2="45" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>

  <!-- CRTA -->
  <rect x="20" y="58" width="{w-40}" height="58" rx="8" fill="{t['bg_surface']}" stroke="{t['serpent_teal']}" stroke-opacity="0.34" stroke-width="1.1"/>
  <circle cx="46" cy="87" r="13" fill="{t['bg_elevated']}" stroke="{t['serpent_teal']}" stroke-width="1.5"/>
  <path d="M40.5,87 L44.5,91 L52,82.5" fill="none" stroke="{t['serpent_teal']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <text x="70" y="82" font-family="{FONTS['sans']}" font-size="14.5" font-weight="600" fill="{t['text_marble']}">CRTA — Red Team Analyst</text>
  <text x="70" y="102" font-family="{FONTS['sans']}" font-size="12.5" fill="{t['text_secondary']}">CyberWarFare Labs  ·  2026</text>

  <!-- AD-RTS (In Progress) -->
  <rect x="20" y="126" width="{w-40}" height="58" rx="8" fill="{t['bg_surface']}" stroke="{t['bronze']}" stroke-opacity="0.38" stroke-width="1.1"/>
  <circle cx="46" cy="155" r="13" fill="{t['bg_elevated']}" stroke="{t['bronze']}" stroke-opacity="0.35" stroke-width="1.4"/>
  <circle class="cr-ring" pathLength="1" cx="46" cy="155" r="13" fill="none" stroke="{t['bronze_bright']}" stroke-width="2" stroke-linecap="round"/>
  <circle class="cr-live" cx="46" cy="155" r="4.2" fill="{t['ember']}"/>
  <text x="70" y="150" font-family="{FONTS['sans']}" font-size="14.5" font-weight="600" fill="{t['text_marble']}">AD-RTS — AD Red Team</text>
  <text x="70" y="170" font-family="{FONTS['mono']}" font-size="12" fill="{t['bronze_bright']}">IN PROGRESS  ·  CyberWarFare Labs</text>

  <!-- CEH Training Course (explicitly labeled Training Course) -->
  <rect x="20" y="194" width="{w-40}" height="56" rx="8" fill="{t['bg_surface']}" stroke="{t['border_hairline']}" stroke-opacity="0.12" stroke-width="1"/>
  <circle cx="46" cy="222" r="12" fill="{t['bg_elevated']}" stroke="{t['serpent_azure']}" stroke-width="1.4"/>
  <circle cx="46" cy="222" r="3.6" fill="{t['serpent_azure']}"/>
  <text x="70" y="217" font-family="{FONTS['sans']}" font-size="14" font-weight="600" fill="{t['text_marble']}">Ethical Hacking (CEH) Course</text>
  <text x="70" y="237" font-family="{FONTS['sans']}" font-size="12.2" fill="{t['text_secondary']}">Training Course · MetaPi / NAVTTC · 2024</text>

  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#cr1-rim)" stroke-width="1.2"/>
</g>"""
    write_svg_checked(
        str(ASSETS_DIR / "credentials-certs.svg"),
        svg_doc(
            w,
            h,
            "Credentials and Training",
            "CRTA certified, AD-RTS in progress, and Ethical Hacking (CEH) training course.",
            defs_c,
            css_c,
            body_c,
        ),
    )

    # --- 9B. Active Platform Rankings ---
    defs_p = f"""{panel_frame_defs('cr2')}
  <clipPath id="cr2-clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>"""
    css_p = """
  .rk-arc { stroke-dasharray: 0.96 0.04; animation: rkBreath 4s ease-in-out infinite; }
  @keyframes rkBreath { 0%, 100% { opacity: 0.78; } 50% { opacity: 1; } }
  .rk-orbit { stroke-dasharray: 0.16 0.84; animation: rkFlow 8s linear infinite; }
  @keyframes rkFlow { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }"""

    body_p = f"""<g clip-path="url(#cr2-clip)">
  <rect width="{w}" height="{h}" fill="url(#cr2-bg)"/>
  <text x="22" y="34" font-family="{FONTS['mono']}" font-size="12" font-weight="600" letter-spacing="1.1" fill="{t['bronze_bright']}">LIVE ARENA RANKINGS</text>
  <line x1="22" y1="45" x2="{w-22}" y2="45" stroke="{t['border_hairline']}" stroke-opacity="0.10"/>

  <!-- TryHackMe Top 1% -->
  <rect x="20" y="58" width="{w-40}" height="96" rx="9" fill="{t['bg_surface']}" stroke="{t['serpent_teal']}" stroke-opacity="0.34" stroke-width="1.1"/>
  <g transform="translate(64, 106)">
    <circle cx="0" cy="0" r="28" fill="{t['bg_elevated']}" stroke="{t['border_hairline']}" stroke-opacity="0.10" stroke-width="4"/>
    <circle class="rk-arc" pathLength="1" cx="0" cy="0" r="28" fill="none" stroke="{t['serpent_teal']}" stroke-width="4" stroke-linecap="round" transform="rotate(-90)"/>
    <circle class="rk-orbit" pathLength="1" cx="0" cy="0" r="28" fill="none" stroke="{t['text_marble']}" stroke-width="2.4" stroke-linecap="round" transform="rotate(-90)"/>
    <text x="0" y="5" text-anchor="middle" font-family="{FONTS['mono']}" font-size="14" font-weight="700" fill="{t['bronze_bright']}">1%</text>
  </g>
  <text x="110" y="88" font-family="{FONTS['display']}" font-size="20" font-weight="600" fill="{t['text_marble']}">TryHackMe</text>
  <text x="110" y="110" font-family="{FONTS['sans']}" font-size="13.5" fill="{t['serpent_teal']}">Top 1% Globally · Since 2023</text>
  <text x="110" y="132" font-family="{FONTS['mono']}" font-size="12" fill="{t['text_muted']}">@TheBlueSerpent</text>

  <!-- Hack The Box Active -->
  <rect x="20" y="166" width="{w-40}" height="84" rx="9" fill="{t['bg_surface']}" stroke="{t['serpent_azure']}" stroke-opacity="0.30" stroke-width="1.1"/>
  <g transform="translate(64, 208)">
    <polygon points="0,-20 18,-10 18,10 0,20 -18,10 -18,-10" fill="{t['bg_elevated']}" stroke="{t['serpent_azure']}" stroke-width="1.6"/>
    <path d="M0,0 V20 M-18,-10 L0,0 L18,-10" fill="none" stroke="{t['serpent_teal']}" stroke-width="1.4"/>
    <circle cx="0" cy="0" r="3.4" fill="{t['bronze_bright']}"/>
  </g>
  <text x="110" y="196" font-family="{FONTS['display']}" font-size="20" font-weight="600" fill="{t['text_marble']}">Hack The Box</text>
  <text x="110" y="218" font-family="{FONTS['sans']}" font-size="13" fill="{t['text_secondary']}">Pentesting · Binary Exploitation</text>
  <text x="110" y="236" font-family="{FONTS['mono']}" font-size="12" fill="{t['serpent_azure']}">OSINT · Active Operator</text>

  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="11.5" fill="none" stroke="url(#cr2-rim)" stroke-width="1.2"/>
</g>"""
    write_svg_checked(
        str(ASSETS_DIR / "credentials-ranks.svg"),
        svg_doc(
            w,
            h,
            "Active Arena Rankings — TryHackMe and Hack The Box",
            "TryHackMe Top 1% globally since 2023 and Hack The Box active in pentesting, binary exploitation, and OSINT.",
            defs_p,
            css_p,
            body_p,
        ),
    )


# =============================================================================
# 10. ANIMATED FOOTER (assets/footer.svg — 760x196, master loop T = 12s)
# =============================================================================
def build_footer() -> None:
    t = TOKENS
    w, h = 760, 196
    defs = f"""{panel_frame_defs('ft')}
  <radialGradient id="ft-glow" cx="380" cy="78" r="130" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['serpent_teal']}" stop-opacity="0.22"/>
    <stop offset="55%" stop-color="{t['serpent_azure']}" stop-opacity="0.06"/>
    <stop offset="100%" stop-color="{t['bg_base']}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="ft-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  {meander_pattern_def('ft-key', t['bronze'], opacity=0.38, width=26.0, height=11.0, stroke_width=1.3)}"""

    css = f"""
  .ft-aura {{ animation: ftPulse 6s {MOTION['ease_breath']} infinite; }}
  @keyframes ftPulse {{ 0%, 100% {{ opacity: 0.55; }} 50% {{ opacity: 1; }} }}
  .ft-orbit {{ stroke-dasharray: 0.16 0.84; animation: ftFlow 12s linear infinite; }}
  @keyframes ftFlow {{ 0% {{ stroke-dashoffset: 1; }} 100% {{ stroke-dashoffset: 0; }} }}
  .stars-a {{ animation: ftStar 12s ease-in-out infinite; }}
  .stars-b {{ animation: ftStar 6s ease-in-out -2s infinite; }}
  .stars-c {{ animation: ftStar 4s ease-in-out -1s infinite; }}
  @keyframes ftStar {{ 0%, 100% {{ opacity: 0.35; }} 50% {{ opacity: 0.92; }} }}"""

    body = f"""<g clip-path="url(#ft-clip)">
  <rect width="{w}" height="{h}" fill="url(#ft-bg)"/>
  <rect class="ft-aura" width="{w}" height="{h}" fill="url(#ft-glow)"/>
  {starfield_svg(7731, w, h, 34, x_min=24, x_max=w-24, y_min=16, y_max=150)}

  <!-- Subtle Serpent Line Horizon -->
  <line x1="36" y1="78" x2="292" y2="78" stroke="url(#ft-serpent)" stroke-width="1.2" opacity="0.32"/>
  <line x1="468" y1="78" x2="{w-36}" y2="78" stroke="url(#ft-serpent)" stroke-width="1.2" opacity="0.32"/>

  <!-- Centered Heraldic Laurel & Blue Serpent Crest -->
  <circle cx="380" cy="78" r="44" fill="none" stroke="{t['serpent_teal']}" stroke-opacity="0.22" stroke-width="1"/>
  <circle class="ft-orbit" pathLength="1" cx="380" cy="78" r="44" fill="none" stroke="{t['serpent_teal']}" stroke-width="1.8" stroke-linecap="round"/>
  {laurel_branch_svg(380, 78, 52, -1, t['bronze_bright'], t['bronze_muted'], leaves=7)}
  {laurel_branch_svg(380, 78, 52, 1, t['bronze_bright'], t['bronze_muted'], leaves=7)}
  {serpent_crest_svg(380, 78, scale=1.18)}

  <!-- Flanking Editorial Brand Wordmark (all >= 21.5px -> >= 10.2px at 360px) -->
  <text x="298" y="86" text-anchor="end" font-family="{FONTS['display']}" font-size="27" font-style="italic" fill="{t['text_marble']}">The Blue</text>
  <text x="462" y="86" text-anchor="start" font-family="{FONTS['display']}" font-size="27" font-style="italic" fill="{t['serpent_teal']}">Serpent</text>

  <text x="380" y="150" text-anchor="middle" font-family="{FONTS['mono']}" font-size="21.5" fill="{t['text_secondary']}">Muhammad Iqbal Latif  ·  Islamabad, Pakistan</text>

  <!-- Subtle Meander Frieze Base -->
  <rect x="24" y="{h-24}" width="{w-48}" height="11" fill="url(#ft-key)"/>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#ft-rim)" stroke-width="1.4"/>
</g>"""
    write_svg_checked(
        str(ASSETS_DIR / "footer.svg"),
        svg_doc(
            w,
            h,
            "The Blue Serpent — Islamabad, Pakistan",
            "Animated obsidian footer with heraldic Blue Serpent crest, Greek laurel arcs, and meander key frieze.",
            defs,
            css,
            body,
        ),
    )


def build_all() -> None:
    build_banner()
    build_nav_strip()
    build_dividers()
    build_section_headers()
    build_arsenal()
    build_experience()
    build_projects()
    build_arena()
    build_credentials()
    build_footer()
    print("Static SVG assets built successfully.")


if __name__ == "__main__":
    build_all()
