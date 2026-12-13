"""Generate lean static Aegean Greek SVG assets (arsenal.svg & footer.svg).

Strictly uses ONLY the 5 canonical colours from scripts/tokens.py:
  Deep Navy #0B1F3A | Sand #E8D8B9 | Tangerine #FF7A1A | Warm Cream #F7F0E1 | Slate Blue #4A5F7A
Every SVG enforces WCAG AA contrast, >= 10px rendered legibility at 360px,
prefers-reduced-motion safety, and mathematically seamless infinite loops.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.tokens import (
    FONTS,
    TOKENS,
    catmull_rom_to_bezier,
    esc,
    laurel_branch_svg,
    marble_panel_defs,
    meander_pattern_def,
    svg_doc,
    write_svg_checked,
)

ASSETS_DIR = ROOT / "assets"


def heraldic_crest_svg(cx: float, cy: float, scale: float = 1.0) -> str:
    """Deep Navy octagonal Greek medallion with Warm Cream coiled S-serpent and Tangerine trim."""
    t = TOKENS
    return f"""
  <g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.3f})">
    <polygon points="0,-24 17,-17 24,0 17,17 0,24 -17,17 -24,0 -17,-17"
             fill="{t['navy']}" stroke="{t['tangerine']}" stroke-width="1.6"/>
    <polygon points="0,-19 13.5,-13.5 19,0 13.5,13.5 0,19 -13.5,13.5 -19,0 -13.5,-13.5"
             fill="none" stroke="{t['sand']}" stroke-width="0.95" stroke-opacity="0.55"/>
    <path d="M7,-11 C-3,-13 -10,-8 -8,-2 C-6,3 7,0 9,6 C10,11 2,14 -7,12"
          fill="none" stroke="{t['cream']}" stroke-width="2.7" stroke-linecap="round"/>
    <polygon points="7,-11 12.2,-13.2 10.2,-8" fill="{t['tangerine']}"/>
    <circle cx="-7" cy="12" r="1.8" fill="{t['sand']}"/>
  </g>"""


# =============================================================================
# 1. ARSENAL — GREEK CELESTIAL ASTROLABE CONSTELLATION (780x470, master T=12s)
# =============================================================================
def build_arsenal() -> None:
    t = TOKENS
    w, h = 780, 470

    # 11 real focus domains with >= 70px clearance between all labels (all fonts >= 22px -> 10.15px @360px)
    nodes = [
        (114, 118, "Active Directory", 0, -25, "middle", "off"),
        (246, 170, "Web & API Testing", 0, 35, "middle", "off"),
        (376, 112, "Android Security", 0, -25, "middle", "off"),
        (536, 170, "Reverse Engineering", 0, 35, "middle", "off"),
        (684, 112, "Binary Exploitation", 66, -25, "end", "off"),
        (652, 260, "OSINT", 24, 7, "start", "both"),
        (520, 316, "Digital Forensics", 0, 35, "middle", "def"),
        (356, 266, "Malware Analysis", 0, -24, "middle", "def"),
        (194, 326, "Threat Intelligence", -164, -34, "start", "def"),
        (144, 396, "Incident Response", -18, 33, "start", "def"),
        (482, 394, "SOC Automation", 0, 34, "middle", "def"),
    ]
    pts = [(n[0], n[1]) for n in nodes]
    spine_d = catmull_rom_to_bezier(pts)

    # Fine astrolabe ticks centered at (390, 240)
    cx_a, cy_a, r_a = 390.0, 240.0, 178.0
    ticks = []
    for deg in range(0, 360, 10):
        rad = math.radians(deg)
        major = deg % 30 == 0
        r1 = r_a
        r2 = r_a + (8.0 if major else 4.0)
        ticks.append(
            f"M{cx_a + r1*math.cos(rad):.1f},{cy_a + r1*math.sin(rad):.1f}"
            f"L{cx_a + r2*math.cos(rad):.1f},{cy_a + r2*math.sin(rad):.1f}"
        )

    defs = f"""{marble_panel_defs('ar')}
  <linearGradient id="ar-spine" x1="80" y1="90" x2="520" y2="410" gradientUnits="userSpaceOnUse">
    <stop offset="0%" stop-color="{t['tangerine']}"/>
    <stop offset="48%" stop-color="{t['navy']}"/>
    <stop offset="100%" stop-color="{t['slate']}"/>
  </linearGradient>
  <clipPath id="ar-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  {meander_pattern_def('ar-key', t['navy'], opacity=0.18, width=24.0, height=9.0, stroke_width=1.1)}"""

    css = """
  .ar-flow-1 { stroke-dasharray: 0.14 0.86; animation: arFlow 6s linear infinite; }
  .ar-flow-2 { stroke-dasharray: 0.05 0.95; animation: arFlow 12s linear -3s infinite; }
  @keyframes arFlow { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .ar-ring-a { animation: arPulse 6s ease-in-out -0.5s infinite; }
  .ar-ring-b { animation: arPulse 4s ease-in-out -1.5s infinite; }
  .ar-ring-c { animation: arPulse 6s ease-in-out -3.5s infinite; }
  @keyframes arPulse { 0%, 100% { opacity: 0.35; } 50% { opacity: 0.85; } }
  .ar-dial { transform-origin: 390px 240px; animation: arSway 12s ease-in-out infinite; }
  @keyframes arSway { 0%, 100% { transform: rotate(0deg); } 50% { transform: rotate(3.2deg); } }"""

    star_els = []
    label_els = []
    for i, (x, y, label, dx, dy, anchor, grp) in enumerate(nodes):
        if grp == "off":
            ring_col = t["tangerine"]
            core_fill = t["tangerine"]
        elif grp == "def":
            ring_col = t["slate"]
            core_fill = t["navy"]
        else:
            ring_col = t["navy"]
            core_fill = t["tangerine"]

        cls = ("ar-ring-a", "ar-ring-b", "ar-ring-c")[i % 3]
        extra = ""
        if grp == "both":
            extra = (
                f'<circle cx="{x}" cy="{y}" r="16" fill="none" stroke="{t["tangerine"]}" '
                f'stroke-width="1.4" stroke-dasharray="4 4"/>'
            )
        star_els.append(
            f'<g class="{cls}">'
            f'<circle cx="{x}" cy="{y}" r="16" fill="{ring_col}" opacity="0.16"/>'
            f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="{ring_col}" stroke-width="1.2" opacity="0.55"/>'
            f"{extra}</g>"
            f'<circle cx="{x}" cy="{y}" r="5.6" fill="{t["cream"]}" stroke="{t["navy"]}" stroke-width="2.2"/>'
            f'<circle cx="{x}" cy="{y}" r="2.6" fill="{core_fill}"/>'
        )
        label_els.append(
            f'<text x="{x+dx}" y="{y+dy}" text-anchor="{anchor}" '
            f'font-family="{FONTS["display"]}" font-size="22" font-weight="700" fill="{t["navy"]}">{esc(label)}</text>'
        )

    body = f"""<g clip-path="url(#ar-clip)">
  <!-- Warm Cream & Sand Parchment Marble Plate -->
  <rect width="{w}" height="{h}" fill="url(#ar-bg)"/>

  <!-- Classical Greek Astrolabe Coordinate Chart -->
  <g class="ar-dial" fill="none">
    <circle cx="390" cy="240" r="178" stroke="{t['slate']}" stroke-opacity="0.22" stroke-width="1.1"/>
    <circle cx="390" cy="240" r="126" stroke="{t['tangerine']}" stroke-opacity="0.26" stroke-width="0.95" stroke-dasharray="3 7"/>
    <circle cx="390" cy="240" r="265" stroke="{t['slate']}" stroke-opacity="0.14" stroke-width="1.0" stroke-dasharray="5 9"/>
    <path d="{' '.join(ticks)}" stroke="{t['navy']}" stroke-opacity="0.20" stroke-width="1.0"/>
  </g>
  <line x1="28" y1="224" x2="{w-28}" y2="224" stroke="{t['slate']}" stroke-opacity="0.22" stroke-width="1" stroke-dasharray="4 6"/>

  <!-- Subtle Hemisphere Headings (WCAG AA on Cream) -->
  <text x="30" y="48" font-family="{FONTS['mono']}" font-size="22" font-weight="700" fill="{t['ink_accent_text']}">OFFENSE</text>
  <text x="30" y="252" font-family="{FONTS['mono']}" font-size="22" font-weight="700" fill="{t['slate']}">DEFENSE</text>

  <!-- Living Deep Navy & Tangerine Draco Constellation Spine -->
  <path d="{spine_d}" fill="none" stroke="{t['sand']}" stroke-width="12" stroke-linecap="round" opacity="0.85"/>
  <path d="{spine_d}" fill="none" stroke="url(#ar-spine)" stroke-width="2.8" stroke-linecap="round" opacity="0.82"/>
  <path class="ar-flow-1" pathLength="1" d="{spine_d}" fill="none" stroke="{t['tangerine']}" stroke-width="3.4" stroke-linecap="round"/>
  <path class="ar-flow-2" pathLength="1" d="{spine_d}" fill="none" stroke="{t['navy']}" stroke-width="2.4" stroke-linecap="round"/>

  <!-- Star Nodes & Editorial Labels -->
  {''.join(star_els)}
  {''.join(label_els)}

  <!-- Bottom Legend Rail (all >= 22px) -->
  <line x1="28" y1="436" x2="{w-28}" y2="436" stroke="{t['border_stone']}" stroke-width="1"/>
  <g font-family="{FONTS['mono']}" font-size="22" font-weight="600" fill="{t['slate']}">
    <circle cx="46" cy="454" r="5" fill="{t['tangerine']}"/><text x="60" y="461" fill="{t['navy']}">Offense</text>
    <circle cx="212" cy="454" r="5" fill="{t['cream']}" stroke="{t['navy']}" stroke-width="2.2"/><text x="226" y="461" fill="{t['navy']}">Shared</text>
    <circle cx="364" cy="454" r="5" fill="{t['slate']}"/><text x="378" y="461" fill="{t['navy']}">Defense</text>
    <text x="{w-28}" y="461" text-anchor="end" fill="{t['slate']}">11 Domains</text>
  </g>

  <!-- Subtle Greek Key Top Accent & Architectural Rim -->
  <rect x="24" y="8" width="{w-48}" height="9" fill="url(#ar-key)"/>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#ar-rim)" stroke-width="1.5"/>
</g>"""

    svg = svg_doc(
        w,
        h,
        "Arsenal — Greek Serpent Constellation",
        "Sunlit Warm Cream and Sand Greek astrolabe chart mapping eleven offensive, shared, and defensive security domains.",
        defs,
        css,
        body,
    )
    write_svg_checked(str(ASSETS_DIR / "arsenal.svg"), svg)


# =============================================================================
# 2. FOOTER — GREEK PEDIMENT & LAUREL CREST SEAL (760x192, master T=12s)
# =============================================================================
def build_footer() -> None:
    t = TOKENS
    w, h = 760, 192
    defs = f"""{marble_panel_defs('ft')}
  <clipPath id="ft-clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  {meander_pattern_def('ft-key', t['navy'], opacity=0.26, width=26.0, height=11.0, stroke_width=1.25)}"""

    css = """
  .ft-orbit { stroke-dasharray: 0.18 0.82; animation: ftFlow 12s linear infinite; }
  @keyframes ftFlow { 0% { stroke-dashoffset: 1; } 100% { stroke-dashoffset: 0; } }
  .ft-pulse { animation: ftP 6s ease-in-out infinite; }
  @keyframes ftP { 0%, 100% { opacity: 0.55; } 50% { opacity: 1; } }"""

    body = f"""<g clip-path="url(#ft-clip)">
  <rect width="{w}" height="{h}" fill="url(#ft-bg)"/>

  <!-- Subtle Horizon Rules Flanking Laurel Medallion -->
  <line x1="34" y1="74" x2="292" y2="74" stroke="{t['border_stone']}" stroke-width="1.3"/>
  <line x1="468" y1="74" x2="{w-34}" y2="74" stroke="{t['border_stone']}" stroke-width="1.3"/>

  <!-- Centered Greek Laurel Wreath & Deep Navy Heraldic Crest -->
  <circle cx="380" cy="74" r="42" fill="{t['sand']}" opacity="0.55"/>
  <circle cx="380" cy="74" r="42" fill="none" stroke="{t['slate']}" stroke-opacity="0.28" stroke-width="1"/>
  <circle class="ft-orbit" pathLength="1" cx="380" cy="74" r="42" fill="none" stroke="{t['tangerine']}" stroke-width="2.1" stroke-linecap="round"/>
  {laurel_branch_svg(380, 74, 51, -1, t['tangerine_deep'], t['navy'], leaves=7)}
  {laurel_branch_svg(380, 74, 51, 1, t['tangerine_deep'], t['navy'], leaves=7)}
  {heraldic_crest_svg(380, 74, scale=1.12)}

  <!-- Flanking Editorial Brand Wordmark (min font 21.5px -> 10.18px at 360px) -->
  <text x="296" y="82" text-anchor="end" font-family="{FONTS['display']}" font-size="28" font-style="italic" font-weight="700" fill="{t['navy']}">The Blue</text>
  <text x="464" y="82" text-anchor="start" font-family="{FONTS['display']}" font-size="28" font-style="italic" font-weight="700" fill="{t['ink_accent_text']}">Serpent</text>

  <text x="380" y="152" text-anchor="middle" font-family="{FONTS['mono']}" font-size="21.5" font-weight="600" fill="{t['slate']}">Muhammad Iqbal Latif  ·  Islamabad, Pakistan</text>

  <!-- Classical Greek Key Frieze Base -->
  <rect x="24" y="{h-22}" width="{w-48}" height="11" fill="url(#ft-key)"/>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="13.5" fill="none" stroke="url(#ft-rim)" stroke-width="1.5"/>
</g>"""

    svg = svg_doc(
        w,
        h,
        "The Blue Serpent — Islamabad, Pakistan",
        "Greek marble pediment footer featuring The Blue Serpent heraldic crest, laurel branches, and meander key frieze.",
        defs,
        css,
        body,
    )
    write_svg_checked(str(ASSETS_DIR / "footer.svg"), svg)


def build_all() -> None:
    build_arsenal()
    build_footer()
    print("Built lean Greek static SVGs (arsenal.svg, footer.svg).")


if __name__ == "__main__":
    build_all()
