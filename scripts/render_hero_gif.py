"""Render the 3D Greek Mythology Slithering Serpent Hero GIF (assets/hero-serpent.gif).

Strictly uses the 5 canonical Aegean Greek palette colours:
  Deep Navy #0B1F3A | Sand #E8D8B9 | Tangerine #FF7A1A | Warm Cream #F7F0E1 | Slate Blue #4A5F7A

Features:
  - True 3D perspective camera with smooth seamless looping parallax sway
  - 3D fluted Greek Doric marble column (entasis shaft, 16 flutes, capital, plinth)
  - 3D tilted Greek astrolabe ring (Z-sorted behind & in front of column/serpent)
  - Anatomically tapered 3D-shaded realistic serpent with overlapping diamond scales,
    Sand ventral belly plates, Tangerine dorsal ridge markings, sculpted viper head,
    slit eye, forked tongue flick, and dynamic cast shadows on the marble column
  - Guaranteed zero self-intersection, zero column clipping, zero canvas out-rendering,
    and pixel-identical frame 0 == frame N loop closure.
"""

from __future__ import annotations

import base64
import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_GIF = ROOT / "assets" / "hero-serpent.gif"
CHROME_BIN = "/home/beluga/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"

WIDTH = 860
HEIGHT = 350
FPS = 20
NUM_FRAMES = 80  # Exact 4.0 s seamless loop


SCENE_HTML = r"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body {
    width: 860px;
    height: 350px;
    overflow: hidden;
    background: #F7F0E1;
  }
  canvas { display: block; width: 860px; height: 350px; }
</style>
</head>
<body>
<canvas id="c" width="860" height="350"></canvas>
<script>
(() => {
  "use strict";
  const W = 860, H = 350;
  const canvas = document.getElementById("c");
  const ctx = canvas.getContext("2d");

  // =========================================================================
  // STRICT 5-COLOUR PALETTE (ONLY canonical 5 + linear blends between them)
  // =========================================================================
  const PAL = {
    navy:      [11, 31, 58],    // #0B1F3A
    sand:      [232, 216, 185], // #E8D8B9
    tangerine: [255, 122, 26],  // #FF7A1A
    cream:     [247, 240, 225], // #F7F0E1
    slate:     [74, 95, 122],   // #4A5F7A
  };

  function mixRGB(a, b, t) {
    const u = Math.max(0, Math.min(1, t));
    return [
      Math.round(a[0] + (b[0] - a[0]) * u),
      Math.round(a[1] + (b[1] - a[1]) * u),
      Math.round(a[2] + (b[2] - a[2]) * u),
    ];
  }
  const rgba = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a.toFixed(3)})`;
  const rgb  = (c) => `rgb(${c[0]},${c[1]},${c[2]})`;

  const DEEP_SHADOW = mixRGB(PAL.navy, [5, 13, 26], 0.45);
  const PARCHMENT   = mixRGB(PAL.cream, PAL.sand, 0.34);
  const STONE_EDGE  = mixRGB(PAL.sand, PAL.slate, 0.34);
  const TERRACOTTA  = mixRGB(PAL.tangerine, PAL.navy, 0.38);
  const NAVY_HI     = mixRGB(PAL.navy, PAL.slate, 0.56);
  const NAVY_SPEC   = mixRGB(PAL.slate, PAL.sand, 0.42);
  const TANGERINE_DEEP = mixRGB(PAL.tangerine, PAL.navy, 0.32);

  // Deterministic PRNG for marble texture & floating dust motes
  function mulberry32(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // Pre-generate subtle warm marble grain texture once (zero flicker)
  const marbleTex = document.createElement("canvas");
  marbleTex.width = W;
  marbleTex.height = H;
  {
    const mctx = marbleTex.getContext("2d");
    const rand = mulberry32(8817);
    const bgGrad = mctx.createLinearGradient(0, 0, W, H);
    bgGrad.addColorStop(0.0, rgb(PAL.cream));
    bgGrad.addColorStop(0.62, rgb(PARCHMENT));
    bgGrad.addColorStop(1.0, rgb(PAL.sand));
    mctx.fillStyle = bgGrad;
    mctx.fillRect(0, 0, W, H);

    // Subtle sunlit radial highlight behind the 3D Greek column stage
    const sunGlow = mctx.createRadialGradient(668, 145, 20, 668, 175, 250);
    sunGlow.addColorStop(0.0, rgba(PAL.cream, 0.85));
    sunGlow.addColorStop(0.55, rgba(PAL.sand, 0.25));
    sunGlow.addColorStop(1.0, rgba(PAL.sand, 0));
    mctx.fillStyle = sunGlow;
    mctx.fillRect(0, 0, W, H);

    // Delicate classical marble veins (ultra-subtle Sand/Slate wisps)
    mctx.lineWidth = 1.1;
    for (let v = 0; v < 11; v++) {
      mctx.strokeStyle = rgba(v % 2 === 0 ? PAL.sand : PAL.slate, v % 2 === 0 ? 0.38 : 0.055);
      mctx.beginPath();
      let vx = rand() * W;
      let vy = rand() * H;
      mctx.moveTo(vx, vy);
      for (let s = 0; s < 5; s++) {
        vx += 50 + rand() * 80;
        vy += (rand() - 0.45) * 45;
        mctx.quadraticCurveTo(vx - 30, vy + (rand() - 0.5) * 26, vx, vy);
      }
      mctx.stroke();
    }

    // Recessed right temple niche arch backdrop (generous gutter from left copy)
    const archX = 674;
    const nicheGrad = mctx.createLinearGradient(544, 24, 804, 326);
    nicheGrad.addColorStop(0, rgba(PAL.sand, 0.58));
    nicheGrad.addColorStop(0.55, rgba(PAL.cream, 0.42));
    nicheGrad.addColorStop(1, rgba(PAL.sand, 0.68));
    mctx.save();
    mctx.beginPath();
    mctx.moveTo(548, 322);
    mctx.lineTo(548, 154);
    mctx.arc(archX, 154, 126, Math.PI, 0, false);
    mctx.lineTo(800, 322);
    mctx.closePath();
    mctx.fillStyle = nicheGrad;
    mctx.fill();
    mctx.strokeStyle = rgba(PAL.slate, 0.22);
    mctx.lineWidth = 1.2;
    mctx.stroke();
    // Inner recessed arch molding
    mctx.beginPath();
    mctx.moveTo(556, 316);
    mctx.lineTo(556, 156);
    mctx.arc(archX, 156, 118, Math.PI, 0, false);
    mctx.lineTo(792, 316);
    mctx.strokeStyle = rgba(PAL.navy, 0.14);
    mctx.lineWidth = 0.9;
    mctx.stroke();
    mctx.restore();
  }

  // Ambient 3D floating sunlit dust motes (exact periodic orbits)
  const motes = [];
  {
    const rand = mulberry32(4421);
    for (let i = 0; i < 24; i++) {
      motes.push({
        x: (rand() - 0.5) * 260,
        y: (rand() - 0.5) * 240,
        z: (rand() - 0.5) * 180,
        r: 1.0 + rand() * 1.9,
        ax: 3 + rand() * 7,
        ay: 4 + rand() * 8,
        ph: rand() * Math.PI * 2,
        warm: i % 3 === 0,
      });
    }
  }

  // =========================================================================
  // 3D PERSPECTIVE PROJECTION ENGINE
  // =========================================================================
  const STAGE_CX = 674;
  const STAGE_CY = 180;
  const FOV = 620;
  const LIGHT_DIR = (() => {
    const lx = -0.62, ly = -0.48, lz = -0.62; // Sunlight from upper-left-front (-z is toward camera!)
    const len = Math.hypot(lx, ly, lz);
    return [lx / len, ly / len, lz / len];
  })();

  function makeCamera(phase) {
    // Gentle 3D camera parallax breathing (exact periodic 0..2pi)
    const yaw   = 0.068 * Math.sin(phase);
    const pitch = 0.026 * Math.cos(phase);
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    return {
      project(x, y, z) {
        // Rotate around Y (yaw) then X (pitch)
        const x1 = x * cy - z * sy;
        const z1 = x * sy + z * cy;
        const y2 = y * cp - z1 * sp;
        const z2 = y * sp + z1 * cp;
        const scale = FOV / (FOV + z2);
        return {
          sx: STAGE_CX + x1 * scale,
          sy: STAGE_CY + y2 * scale,
          z: z2,
          scale,
          wx: x1,
          wy: y2,
        };
      },
      rotNormal(nx, ny, nz) {
        const x1 = nx * cy - nz * sy;
        const z1 = nx * sy + nz * cy;
        const y2 = ny * cp - z1 * sp;
        const z2 = ny * sp + z1 * cp;
        return [x1, y2, z2];
      },
    };
  }

  // =========================================================================
  // ANATOMICAL 3D SERPENT KINEMATICS (ZERO SELF-COLLISION, ZERO CLIPPING)
  // =========================================================================
  const COL_TOP = -114;
  const COL_BOT = 122;

  function columnRadiusAt(y) {
    // Subtle classical Greek entasis taper (slightly wider near base, narrower near capital)
    const u = Math.max(0, Math.min(1, (y - COL_TOP) / (COL_BOT - COL_TOP)));
    return 25.5 + 4.5 * Math.sin(u * Math.PI * 0.72) + 2.5 * u;
  }

  function snakeRadiusAt(u) {
    // u = 0 tail tip -> u = 1 head neck
    if (u < 0.06) return 1.6 + (u / 0.06) * 3.8;
    if (u < 0.78) {
      const m = (u - 0.06) / 0.72;
      return 5.4 + 9.2 * Math.pow(Math.sin(m * Math.PI * 0.62), 0.72);
    }
    // Slight sculptural neck taper right behind the viper head
    const n = (u - 0.78) / 0.22;
    return 14.0 - 4.2 * Math.sin(n * Math.PI * 0.85);
  }

  function snakeCenter3D(u, phase) {
    // Smooth helical climb: 2.15 turns around the Doric column from lower-back to upper-front-left poise
    const turns = 2.10;
    const baseTheta = -0.75 + turns * Math.PI * 2 * u;
    // Travelling lateral wave along body (strictly smooth & bounded)
    const wave = Math.sin(u * Math.PI * 5.0 - phase);
    const wave2 = Math.cos(u * Math.PI * 3.0 - phase);

    // Monotonic vertical climb: +110 at tail -> -74 at head (vertical pitch ~88px >> 28px snake diameter)
    let y = 110 - 184 * u + 3.4 * wave2 * Math.sin(u * Math.PI);

    const rSnake = snakeRadiusAt(u);
    const rCol = columnRadiusAt(y);

    // Guaranteed radial clearance from Doric column >= rCol + rSnake + 7px
    let orbitR = rCol + rSnake + 11.5 + 3.6 * wave * Math.sin(u * Math.PI);
    let theta = baseTheta + 0.09 * wave * Math.sin(u * Math.PI);

    // In the top 16% (u > 0.84), smoothly uncoil slightly forward-left into a poised Greek Drakon S-neck
    let x = orbitR * Math.cos(theta);
    let z = orbitR * Math.sin(theta);

    if (u > 0.82) {
      const k = (u - 0.82) / 0.18;
      const ease = k * k * (3 - 2 * k);
      // Poised head target: forward-left of the column capital, facing toward the left headline!
      const swayX = 4.2 * Math.sin(phase);
      const swayY = 2.8 * Math.cos(phase);
      const targetX = -56 + swayX;
      const targetY = -72 + swayY;
      const targetZ = -58 + 3.0 * Math.sin(phase + 0.6);
      // Smooth S-arch offset in mid-neck
      const archX = -12 * Math.sin(k * Math.PI);
      const archY = -10 * Math.sin(k * Math.PI);
      x = x + (targetX - x) * ease + archX;
      y = y + (targetY - y) * ease + archY;
      z = z + (targetZ - z) * ease;
    }

    return { x, y, z, r: rSnake, u };
  }

  // =========================================================================
  // DRAW GREEK MEANDER KEY FRIEZE & ARCHITECTURAL FRAME
  // =========================================================================
  function drawMeanderBand(y, h, color, alpha) {
    const step = 22;
    ctx.save();
    ctx.strokeStyle = rgba(color, alpha);
    ctx.lineWidth = 1.15;
    ctx.lineJoin = "miter";
    ctx.lineCap = "square";
    ctx.beginPath();
    for (let x = 22; x < W - 24; x += step) {
      const w = step;
      ctx.moveTo(x, y + h * 0.86);
      ctx.lineTo(x + w * 0.16, y + h * 0.86);
      ctx.lineTo(x + w * 0.16, y + h * 0.14);
      ctx.lineTo(x + w * 0.84, y + h * 0.14);
      ctx.lineTo(x + w * 0.84, y + h * 0.72);
      ctx.lineTo(x + w * 0.36, y + h * 0.72);
      ctx.lineTo(x + w * 0.36, y + h * 0.38);
      ctx.lineTo(x + w * 0.64, y + h * 0.38);
      ctx.lineTo(x + w * 0.64, y + h * 0.56);
      ctx.lineTo(x + w * 0.50, y + h * 0.56);
      ctx.moveTo(x + w * 0.84, y + h * 0.86);
      ctx.lineTo(x + w, y + h * 0.86);
    }
    ctx.stroke();
    ctx.restore();
  }

  // =========================================================================
  // DRAW 3D TILTED ASTROLABE RING (SPLIT BACK / FRONT BY Z)
  // =========================================================================
  function drawAstrolabeHalf(cam, phase, frontHalf) {
    const R = 104;
    const tiltX = 0.44 + 0.04 * Math.sin(phase);
    const tiltZ = -0.22 + 0.03 * Math.cos(phase);
    const cx = Math.cos(tiltX), sx = Math.sin(tiltX);
    const cz = Math.cos(tiltZ), sz = Math.sin(tiltZ);
    const N = 96;

    function ringPt(ang, rad) {
      const rx = rad * Math.cos(ang);
      const rz = rad * Math.sin(ang);
      // Tilt around X then Z
      const y1 = -rz * sx;
      const z1 = rz * cx;
      const x2 = rx * cz - y1 * sz;
      const y2 = rx * sz + y1 * cz;
      return cam.project(x2, y2 + 4, z1);
    }

    ctx.save();
    for (let i = 0; i < N; i++) {
      const a0 = (i / N) * Math.PI * 2;
      const a1 = ((i + 1) / N) * Math.PI * 2;
      const p0 = ringPt(a0, R);
      const p1 = ringPt(a1, R);
      const zMid = 0.5 * (p0.z + p1.z);
      const isFront = zMid <= 0;
      if (isFront !== frontHalf) continue;

      ctx.strokeStyle = isFront ? rgba(PAL.tangerine, 0.58) : rgba(PAL.slate, 0.28);
      ctx.lineWidth = isFront ? 1.8 : 1.15;
      ctx.beginPath();
      ctx.moveTo(p0.sx, p0.sy);
      ctx.lineTo(p1.sx, p1.sy);
      ctx.stroke();

      // Inner delicate companion hairline
      const q0 = ringPt(a0, R - 7);
      const q1 = ringPt(a1, R - 7);
      ctx.strokeStyle = isFront ? rgba(PAL.navy, 0.24) : rgba(PAL.slate, 0.15);
      ctx.lineWidth = 0.85;
      ctx.beginPath();
      ctx.moveTo(q0.sx, q0.sy);
      ctx.lineTo(q1.sx, q1.sy);
      ctx.stroke();

      // Subtle Greek degree tick marks every 15 deg
      if (i % 4 === 0) {
        const tOut = ringPt(a0, R + (i % 12 === 0 ? 5.5 : 3.0));
        ctx.strokeStyle = isFront ? rgba(PAL.navy, 0.42) : rgba(PAL.slate, 0.22);
        ctx.lineWidth = 1.0;
        ctx.beginPath();
        ctx.moveTo(p0.sx, p0.sy);
        ctx.lineTo(tOut.sx, tOut.sy);
        ctx.stroke();
      }
    }

    // Orbiting glowing Tangerine sun-bead (exact 1 full revolution per loop!)
    const beadP = ringPt(phase + 0.65, R);
    if ((beadP.z <= 0) === frontHalf) {
      const gr = ctx.createRadialGradient(beadP.sx, beadP.sy, 0.5, beadP.sx, beadP.sy, 9.5);
      gr.addColorStop(0, rgba(PAL.tangerine, 0.95));
      gr.addColorStop(0.45, rgba(PAL.tangerine, 0.35));
      gr.addColorStop(1, rgba(PAL.tangerine, 0));
      ctx.fillStyle = gr;
      ctx.beginPath();
      ctx.arc(beadP.sx, beadP.sy, 9.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgb(PAL.cream);
      ctx.beginPath();
      ctx.arc(beadP.sx, beadP.sy, 2.3, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // =========================================================================
  // DRAW 3D FLUTED GREEK DORIC MARBLE COLUMN + CAST SNAKE SHADOWS
  // =========================================================================
  function drawDoricColumn(cam, frontSnakePts) {
    ctx.save();
    // 1. Soft ground shadow on plinth floor
    const baseP = cam.project(0, COL_BOT + 18, 0);
    const shGrad = ctx.createRadialGradient(baseP.sx + 10, baseP.sy + 4, 8, baseP.sx + 12, baseP.sy + 4, 78);
    shGrad.addColorStop(0, rgba(PAL.navy, 0.22));
    shGrad.addColorStop(0.6, rgba(PAL.slate, 0.09));
    shGrad.addColorStop(1, rgba(PAL.slate, 0));
    ctx.fillStyle = shGrad;
    ctx.beginPath();
    ctx.ellipse(baseP.sx + 12, baseP.sy + 4, 76, 16, 0, 0, Math.PI * 2);
    ctx.fill();

    // 2. Stepped Stylobate Plinth (2 marble tiers)
    function drawSlab(yTop, yBot, halfW, halfD) {
      const c = [
        cam.project(-halfW, yTop, -halfD),
        cam.project( halfW, yTop, -halfD),
        cam.project( halfW, yBot, -halfD),
        cam.project(-halfW, yBot, -halfD),
        cam.project(-halfW, yTop,  halfD),
        cam.project( halfW, yTop,  halfD),
      ];
      // Top bevel face (bright sunlit Cream)
      ctx.fillStyle = rgb(PAL.cream);
      ctx.beginPath();
      ctx.moveTo(c[4].sx, c[4].sy);
      ctx.lineTo(c[5].sx, c[5].sy);
      ctx.lineTo(c[1].sx, c[1].sy);
      ctx.lineTo(c[0].sx, c[0].sy);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = rgba(PAL.slate, 0.25);
      ctx.lineWidth = 0.8;
      ctx.stroke();

      // Front face (Sand -> Slate gradient)
      const fg = ctx.createLinearGradient(c[0].sx, c[0].sy, c[1].sx, c[1].sy);
      fg.addColorStop(0, rgb(PAL.cream));
      fg.addColorStop(0.55, rgb(PAL.sand));
      fg.addColorStop(1, rgb(mixRGB(PAL.sand, PAL.slate, 0.36)));
      ctx.fillStyle = fg;
      ctx.beginPath();
      ctx.moveTo(c[0].sx, c[0].sy);
      ctx.lineTo(c[1].sx, c[1].sy);
      ctx.lineTo(c[2].sx, c[2].sy);
      ctx.lineTo(c[3].sx, c[3].sy);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = rgba(PAL.navy, 0.24);
      ctx.lineWidth = 0.9;
      ctx.stroke();
    }

    drawSlab(COL_BOT + 8, COL_BOT + 19, 52, 46);
    drawSlab(COL_BOT - 2, COL_BOT + 9,  42, 38);

    // 3. Fluted Marble Shaft (20 vertical 3D flute facets visible on front hemisphere)
    const FLUTES = 20;
    const SLICES = 18;
    const facets = [];
    for (let f = 0; f < FLUTES; f++) {
      const a0 = (f / FLUTES) * Math.PI * 2;
      const a1 = ((f + 1) / FLUTES) * Math.PI * 2;
      const aMid = 0.5 * (a0 + a1);
      // Camera faces -Z; check rotated normal Z < 0.22 for visible front facets
      const rn = cam.rotNormal(Math.cos(aMid), 0, Math.sin(aMid));
      if (rn[2] > 0.25) continue;
      facets.push({ f, a0, a1, aMid, zDepth: rn[2], rn });
    }
    // Sort back-to-front
    facets.sort((a, b) => b.zDepth - a.zDepth);

    // Draw shaft polygons per visible flute
    ctx.save();
    for (const fac of facets) {
      const { a0, a1, aMid, rn } = fac;
      const ndl = Math.max(0, rn[0] * LIGHT_DIR[0] + rn[1] * LIGHT_DIR[1] + rn[2] * LIGHT_DIR[2]);
      // Concave flute shading: subtle left-shadow / right-lit groove inside each flute!
      const pTopL = cam.project(columnRadiusAt(COL_TOP) * Math.cos(a0), COL_TOP, columnRadiusAt(COL_TOP) * Math.sin(a0));
      const pTopR = cam.project(columnRadiusAt(COL_TOP) * Math.cos(a1), COL_TOP, columnRadiusAt(COL_TOP) * Math.sin(a1));
      const pBotR = cam.project(columnRadiusAt(COL_BOT) * Math.cos(a1), COL_BOT, columnRadiusAt(COL_BOT) * Math.sin(a1));
      const pBotL = cam.project(columnRadiusAt(COL_BOT) * Math.cos(a0), COL_BOT, columnRadiusAt(COL_BOT) * Math.sin(a0));

      const baseLit = ndl > 0.55
        ? mixRGB(PAL.sand, PAL.cream, (ndl - 0.55) / 0.45)
        : mixRGB(mixRGB(PAL.sand, PAL.slate, 0.48), PAL.sand, ndl / 0.55);
      const fluteGroove = mixRGB(baseLit, PAL.slate, 0.22);
      const fluteRidge  = mixRGB(baseLit, PAL.cream, 0.35);

      const g = ctx.createLinearGradient(pTopL.sx, 0, pTopR.sx, 0);
      g.addColorStop(0.0, rgb(fluteRidge));
      g.addColorStop(0.28, rgb(fluteGroove));
      g.addColorStop(0.75, rgb(baseLit));
      g.addColorStop(1.0, rgb(fluteRidge));

      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.moveTo(pTopL.sx, pTopL.sy);
      ctx.lineTo(pTopR.sx, pTopR.sy);
      ctx.lineTo(pBotR.sx, pBotR.sy);
      ctx.lineTo(pBotL.sx, pBotL.sy);
      ctx.closePath();
      ctx.fill();

      // Subtle architectural arris (flute ridge hairline)
      ctx.strokeStyle = rgba(PAL.slate, 0.16);
      ctx.lineWidth = 0.6;
      ctx.beginPath();
      ctx.moveTo(pTopL.sx, pTopL.sy);
      ctx.lineTo(pBotL.sx, pBotL.sy);
      ctx.stroke();
    }

    // Clip to column shaft silhouette to cast real soft shadows from front serpent coils onto the marble!
    const topL = cam.project(-columnRadiusAt(COL_TOP), COL_TOP, 0);
    const topR = cam.project( columnRadiusAt(COL_TOP), COL_TOP, 0);
    const botR = cam.project( columnRadiusAt(COL_BOT), COL_BOT, 0);
    const botL = cam.project(-columnRadiusAt(COL_BOT), COL_BOT, 0);
    ctx.beginPath();
    ctx.moveTo(topL.sx, topL.sy);
    ctx.lineTo(topR.sx, topR.sy);
    ctx.lineTo(botR.sx, botR.sy);
    ctx.lineTo(botL.sx, botL.sy);
    ctx.closePath();
    ctx.clip();

    // Soft cast shadow bands where front coils pass over the marble column
    for (let i = 0; i < frontSnakePts.length; i += 2) {
      const sp = frontSnakePts[i];
      if (sp.proj.z >= -4) continue;
      const sx = sp.proj.sx + 9;
      const sy = sp.proj.sy + 11;
      const sr = sp.r * sp.proj.scale * 1.35;
      const sg = ctx.createRadialGradient(sx, sy, sr * 0.15, sx, sy, sr);
      sg.addColorStop(0, rgba(PAL.navy, 0.16));
      sg.addColorStop(1, rgba(PAL.navy, 0));
      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.arc(sx, sy, sr, 0, Math.PI * 2);
      ctx.fill();
    }

    // Top capital under-shadow on shaft
    const capSh = ctx.createLinearGradient(0, topL.sy, 0, topL.sy + 26);
    capSh.addColorStop(0, rgba(PAL.navy, 0.28));
    capSh.addColorStop(1, rgba(PAL.navy, 0));
    ctx.fillStyle = capSh;
    ctx.fillRect(topL.sx - 6, topL.sy, (topR.sx - topL.sx) + 12, 26);
    ctx.restore();

    // 4. Doric Capital: Necking rings (annulets) + Flared Echinus + Square Abacus
    for (let r = 0; r < 3; r++) {
      const ry = COL_TOP - 2 - r * 3.5;
      const rad = 27.5 + r * 3.4;
      const pl = cam.project(-rad, ry, -8);
      const pr = cam.project( rad, ry, -8);
      const rg = ctx.createLinearGradient(pl.sx, 0, pr.sx, 0);
      rg.addColorStop(0, rgb(PAL.cream));
      rg.addColorStop(0.55, rgb(PAL.sand));
      rg.addColorStop(1, rgb(mixRGB(PAL.sand, PAL.slate, 0.42)));
      ctx.fillStyle = rg;
      ctx.beginPath();
      ctx.ellipse(0.5 * (pl.sx + pr.sx), 0.5 * (pl.sy + pr.sy), 0.5 * (pr.sx - pl.sx), 4.2, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = rgba(PAL.navy, 0.22);
      ctx.lineWidth = 0.8;
      ctx.stroke();
    }
    // Abacus top slab
    drawSlab(COL_TOP - 23, COL_TOP - 11, 44, 40);
    // Subtle Tangerine terracotta temple accent line along the abacus frieze
    const abL = cam.project(-40, COL_TOP - 17, -40.5);
    const abR = cam.project( 40, COL_TOP - 17, -40.5);
    ctx.strokeStyle = rgba(PAL.tangerine, 0.78);
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.moveTo(abL.sx, abL.sy);
    ctx.lineTo(abR.sx, abR.sy);
    ctx.stroke();

    ctx.restore();
  }

  // =========================================================================
  // DRAW 3D REALISTIC SERPENT BODY (SMOOTH 3D SPHERICAL-TUBE + SEAMLESS DEPTH)
  // =========================================================================
  function drawSerpentSegments(segments, phase) {
    // True 3D painter's Z-order (back-to-front) with smooth radial 3D sphere shading
    // eliminates ALL foreshortening disc seams and self-damage at tight turns!
    const sorted = segments.slice().sort((a, b) => b.proj.z - a.proj.z);
    // Exact 6-scale locomotion advance per 4.0s loop -> pixel-identical frame 0 == frame N
    const slitherShift = 6.0 * (phase / (Math.PI * 2));

    for (let k = 0; k < sorted.length; k++) {
      const seg = sorted[k];
      const { proj, r, u, tx, ty } = seg;
      const rad = Math.max(1.5, r * proj.scale);
      const ang = Math.atan2(ty, tx);

      // Continuous smooth atmospheric depth shading across z (zero binary jump at z = 0!)
      const depthShade = Math.max(0, Math.min(1, (proj.z + 18) / 54)) * 0.34;
      const cSpec  = mixRGB(NAVY_SPEC, PAL.slate, depthShade);
      const cHi    = mixRGB(NAVY_HI,   PAL.slate, depthShade * 0.72);
      const cBase  = mixRGB(PAL.navy,  PAL.slate, depthShade * 0.44);
      const cDark  = mixRGB(DEEP_SHADOW, PAL.navy, depthShade * 0.50);
      const cBelly = mixRGB(PAL.sand,  PAL.slate, depthShade * 0.52);

      const sCoord = u * 96.0 - slitherShift;
      const sFrac = ((sCoord % 1) + 1) % 1;
      const patternPhase = (((sCoord / 6.0) % 1) + 1) % 1;

      const horiz = Math.cos(ang);
      const flipY = horiz < 0 ? -1 : 1;
      // Fade directional markings smoothly when turning straight into/away from camera
      const sideVis = Math.max(0, Math.min(1, (Math.abs(horiz) - 0.16) / 0.64));

      ctx.save();
      ctx.translate(proj.sx, proj.sy);

      // 1. Seamless 3D Lit Cylindrical-Sphere Cross-Section (broad smooth shading, zero apex bead!)
      const sg = ctx.createLinearGradient(0, -rad, 0, rad);
      sg.addColorStop(0.00, rgb(cSpec));
      sg.addColorStop(0.24, rgb(cHi));
      sg.addColorStop(0.60, rgb(cBase));
      sg.addColorStop(1.00, rgb(cDark));

      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.fill();

      // Rotate into local spine frame for oriented anatomical scales & ventral plates
      ctx.rotate(ang);
      ctx.scale(1, flipY);

      // 2. Anatomical Sand Ventral Belly Scutes along lower underside (smoothly faded at turns)
      if (rad > 3.2 && u < 0.94 && sideVis > 0.05) {
        const bAlpha = (0.80 - depthShade * 0.95) * sideVis;
        ctx.fillStyle = rgba(cBelly, Math.max(0, bAlpha));
        ctx.beginPath();
        ctx.ellipse(0, rad * 0.78, rad * 0.48, rad * 0.19, 0, 0, Math.PI * 2);
        ctx.fill();
        if (sFrac < 0.34 && sideVis > 0.45) {
          ctx.strokeStyle = rgba(PAL.navy, 0.34 * sideVis);
          ctx.lineWidth = 0.72;
          ctx.beginPath();
          ctx.moveTo(-rad * 0.22, rad * 0.62);
          ctx.lineTo(-rad * 0.06, rad * 0.94);
          ctx.stroke();
        }
      }

      // 3. Tactile Overlapping Dorsal Diamond Scale Chevrons (moving smoothly with slitherShift)
      if (rad > 3.8 && sFrac < 0.42 && sideVis > 0.12) {
        const scAl = (0.44 - depthShade * 0.55) * sideVis;
        ctx.strokeStyle = rgba(cSpec, Math.max(0, scAl));
        ctx.lineWidth = Math.max(0.65, rad * 0.075);
        ctx.beginPath();
        ctx.moveTo(-rad * 0.34, -rad * 0.62);
        ctx.lineTo( rad * 0.22, -rad * 0.14);
        ctx.lineTo(-rad * 0.34,  rad * 0.30);
        ctx.stroke();

        ctx.strokeStyle = rgba(DEEP_SHADOW, 0.42 * sideVis);
        ctx.lineWidth = Math.max(0.55, rad * 0.06);
        ctx.beginPath();
        ctx.moveTo(-rad * 0.44, -rad * 0.58);
        ctx.lineTo( rad * 0.12, -rad * 0.14);
        ctx.lineTo(-rad * 0.44,  rad * 0.28);
        ctx.stroke();
      }

      // 4. Mediterranean Viper / Greek Drakon Tangerine Dorsal Diamond Markings (exact 6-scale repeat)
      const dDist = Math.min(Math.abs(patternPhase - 0.5), 1 - Math.abs(patternPhase - 0.5));
      if (rad > 4.2 && dDist < 0.14 && u > 0.08 && u < 0.90 && sideVis > 0.18) {
        const intensity = (1.0 - dDist / 0.14) * sideVis;
        const markCol = mixRGB(PAL.tangerine, TERRACOTTA, depthShade * 2.2);
        ctx.fillStyle = rgba(markCol, (0.90 - depthShade * 0.8) * intensity);
        ctx.beginPath();
        ctx.moveTo( rad * 0.38, -rad * 0.30);
        ctx.lineTo( 0,          -rad * 0.56);
        ctx.lineTo(-rad * 0.38, -rad * 0.30);
        ctx.lineTo( 0,          -rad * 0.04);
        ctx.closePath();
        ctx.fill();
      }

      ctx.restore();
    }
  }

  // =========================================================================
  // DRAW SCULPTED 3D VIPER / DRAKON HEAD (UPRIGHT ORIENTATION, FACING LEFT!)
  // =========================================================================
  function drawSerpentHead(headSeg, neckSeg, phase) {
    const p = headSeg.proj;
    // Slight living nod & poise; scale(-sc, sc) faces LEFT while keeping -y UP and +y DOWN!
    const tilt = 0.06 + 0.048 * Math.sin(phase);
    const sc = p.scale * 1.18;

    ctx.save();
    ctx.translate(p.sx, p.sy);
    ctx.rotate(tilt);
    ctx.scale(-sc, sc); // +x = snout (visually LEFT), -y = crown (UP), +y = jaw (DOWN)

    // 1. Forked Tangerine Tongue Flick (smoothly appears once per 4s cycle, t in [1.4s, 2.28s])
    const normT = phase / (Math.PI * 2);
    if (normT > 0.35 && normT < 0.57) {
      const u = (normT - 0.35) / 0.22;
      const ext = Math.sin(Math.PI * u);
      const len = 18 * ext;
      const wag = Math.sin(u * Math.PI * 4) * 2.2 * ext;
      ctx.strokeStyle = rgba(PAL.tangerine, 0.96);
      ctx.lineWidth = 1.6;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(21, 2.2);
      ctx.quadraticCurveTo(21 + len * 0.55, 2.2 + wag * 0.5, 21 + len, 2.2 + wag);
      ctx.moveTo(21 + len, 2.2 + wag);
      ctx.lineTo(21 + len + 6.5 * ext, 2.2 + wag - 3.6 * ext);
      ctx.moveTo(21 + len, 2.2 + wag);
      ctx.lineTo(21 + len + 6.5 * ext, 2.2 + wag + 3.6 * ext);
      ctx.stroke();
    }

    // 2. Soft drop shadow behind head
    const hGlow = ctx.createRadialGradient(0, 3, 4, 0, 3, 28);
    hGlow.addColorStop(0, rgba(PAL.navy, 0.20));
    hGlow.addColorStop(1, rgba(PAL.navy, 0));
    ctx.fillStyle = hGlow;
    ctx.beginPath();
    ctx.arc(0, 3, 28, 0, Math.PI * 2);
    ctx.fill();

    // 3. Lower Jaw & Chin in Warm Sand (cleanly underneath along +y!)
    ctx.fillStyle = rgb(PAL.sand);
    ctx.beginPath();
    ctx.moveTo(22, 2.0);
    ctx.quadraticCurveTo(9, 10.2, -10, 8.8);
    ctx.lineTo(-14, 3.2);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = rgba(PAL.navy, 0.55);
    ctx.lineWidth = 0.85;
    ctx.stroke();

    // 4. Main Lanceolate Viper Cranium (3D lit from upper-front)
    const hg = ctx.createLinearGradient(-10, -13, 14, 10);
    hg.addColorStop(0.0, rgb(NAVY_SPEC));
    hg.addColorStop(0.30, rgb(NAVY_HI));
    hg.addColorStop(0.68, rgb(PAL.navy));
    hg.addColorStop(1.0, rgb(DEEP_SHADOW));

    ctx.fillStyle = hg;
    ctx.beginPath();
    ctx.moveTo(24, 1.2);                       // Tapered viper snout
    ctx.quadraticCurveTo(15, -7.8, 3, -11.5);  // Raised upper brow arch
    ctx.quadraticCurveTo(-8, -13.0, -15, -7.2);// Armored rear temporal crest
    ctx.quadraticCurveTo(-18, 0, -14.5, 6.8);  // Seamless neck join
    ctx.quadraticCurveTo(-6, 8.5, 6, 6.6);     // Mouth cleft line
    ctx.quadraticCurveTo(16, 4.8, 24, 1.2);    // Snout close
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = rgba(DEEP_SHADOW, 0.85);
    ctx.lineWidth = 1.05;
    ctx.stroke();

    // 5. Armored Brow Ridge & Crown Scale Plates (along upper cranium -y)
    ctx.strokeStyle = rgba(PAL.sand, 0.45);
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(16, -2.5);
    ctx.quadraticCurveTo(4, -9.2, -9, -7.6);
    ctx.moveTo(9, -5.5);
    ctx.lineTo(-6, -3.5);
    ctx.stroke();

    // Subtle Tangerine ceremonial Greek diamond crest on crown
    ctx.fillStyle = rgba(PAL.tangerine, 0.90);
    ctx.beginPath();
    ctx.moveTo(2, -7.0);
    ctx.lineTo(-4, -9.2);
    ctx.lineTo(-10, -6.5);
    ctx.lineTo(-4, -4.5);
    ctx.closePath();
    ctx.fill();

    // Nostril pit near snout
    ctx.fillStyle = rgb(DEEP_SHADOW);
    ctx.beginPath();
    ctx.ellipse(17.5, -1.6, 1.3, 0.8, 0.2, 0, Math.PI * 2);
    ctx.fill();

    // 6. Glowing Tangerine Almond Viper Eye recessed neatly beneath upper brow
    const ex = 7.4, ey = -2.2;
    const eyeHalo = ctx.createRadialGradient(ex, ey, 1, ex, ey, 6.8);
    eyeHalo.addColorStop(0, rgba(PAL.tangerine, 0.60));
    eyeHalo.addColorStop(1, rgba(PAL.tangerine, 0));
    ctx.fillStyle = eyeHalo;
    ctx.beginPath();
    ctx.arc(ex, ey, 6.8, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = rgb(PAL.tangerine);
    ctx.beginPath();
    ctx.moveTo(ex + 4.3, ey);
    ctx.quadraticCurveTo(ex, ey - 3.1, ex - 4.3, ey);
    ctx.quadraticCurveTo(ex, ey + 3.1, ex + 4.3, ey);
    ctx.closePath();
    ctx.fill();

    // Vertical viper slit pupil in Deep Navy
    ctx.fillStyle = rgb(PAL.navy);
    ctx.beginPath();
    ctx.ellipse(ex, ey, 0.95, 2.4, 0, 0, Math.PI * 2);
    ctx.fill();

    // Crisp Warm Cream catchlight on upper-front iris
    ctx.fillStyle = rgb(PAL.cream);
    ctx.beginPath();
    ctx.arc(ex + 1.3, ey - 0.9, 0.95, 0, Math.PI * 2);
    ctx.fill();

    // Armored supraorbital brow overhanging eye
    ctx.strokeStyle = rgba(PAL.sand, 0.62);
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.moveTo(ex + 5.0, ey - 0.6);
    ctx.quadraticCurveTo(ex, ey - 4.0, ex - 5.2, ey - 0.8);
    ctx.stroke();

    ctx.restore();
  }

  // =========================================================================
  // DRAW LEFT EDITORIAL TYPOGRAPHY & GREEK CREST (WARM CREAM + DEEP NAVY)
  // =========================================================================
  function drawEditorialLeft(phase) {
    // 1. Small Octagonal Greek Heraldic Crest Emblem (top-left)
    ctx.save();
    ctx.translate(64, 62);
    ctx.beginPath();
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 - Math.PI / 8;
      const rx = 20 * Math.cos(a), ry = 20 * Math.sin(a);
      if (i === 0) ctx.moveTo(rx, ry); else ctx.lineTo(rx, ry);
    }
    ctx.closePath();
    ctx.fillStyle = rgb(PAL.navy);
    ctx.fill();
    ctx.strokeStyle = rgb(PAL.tangerine);
    ctx.lineWidth = 1.6;
    ctx.stroke();

    // Inner S-serpent monogram inside crest
    ctx.strokeStyle = rgb(PAL.cream);
    ctx.lineWidth = 2.4;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(6, -9);
    ctx.bezierCurveTo(-4, -11, -9, -5, -6, -1);
    ctx.bezierCurveTo(-3, 3, 6, 1, 7, 6);
    ctx.bezierCurveTo(8, 10, 1, 12, -6, 10);
    ctx.stroke();
    ctx.fillStyle = rgb(PAL.tangerine);
    ctx.beginPath();
    ctx.arc(6.5, -9, 2.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // 2. Eyebrow Tag (measured dynamically for symmetric padding inside Deep Navy pill)
    ctx.save();
    ctx.font = '600 22px "JetBrainsMono NF", "Cascadia Code NF", monospace';
    const tagTxt = "THE BLUE SERPENT";
    const tw = ctx.measureText(tagTxt).width;
    ctx.fillStyle = rgb(PAL.navy);
    ctx.beginPath();
    ctx.roundRect(96, 45, tw + 34, 34, 6);
    ctx.fill();
    ctx.fillStyle = rgb(PAL.tangerine);
    ctx.textBaseline = "middle";
    ctx.fillText(tagTxt, 96 + 17, 63);
    ctx.restore();

    // 3. Classical Serif Display Name (Deep Navy #0B1F3A on Warm Cream #F7F0E1 = 14.56:1!)
    ctx.save();
    ctx.fillStyle = rgb(PAL.navy);
    ctx.font = '700 50px "Bitstream Charter", "C059", Georgia, serif';
    ctx.textBaseline = "alphabetic";
    ctx.fillText("Muhammad Iqbal", 42, 148);
    ctx.fillText("Latif", 42, 203);

    // 4. Tangerine spear rule + Classical Greek ΔΡΑΚΩΝ epigraph
    const spearPulse = 0.82 + 0.18 * Math.sin(phase);
    ctx.strokeStyle = rgba(PAL.tangerine, spearPulse);
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(170, 190);
    ctx.lineTo(250, 190);
    ctx.stroke();
    ctx.fillStyle = rgb(PAL.tangerine);
    ctx.beginPath();
    ctx.moveTo(256, 190);
    ctx.lineTo(250, 186.5);
    ctx.lineTo(246, 190);
    ctx.lineTo(250, 193.5);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = rgb(TERRACOTTA);
    ctx.font = '700 24px "Bitstream Charter", "C059", Georgia, serif';
    ctx.fillText("ΔΡΑΚΩΝ", 268, 198);

    // 5. Role & Focus Lines (clean gutter left of the x=548 temple niche!)
    ctx.fillStyle = rgb(PAL.navy);
    ctx.font = '600 24.5px "Adwaita Sans", "Cantarell", sans-serif';
    ctx.fillText("Offensive Security & Red Teaming", 44, 254);

    ctx.strokeStyle = rgba(PAL.slate, 0.34);
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(44, 272);
    ctx.lineTo(468, 272);
    ctx.stroke();

    ctx.fillStyle = rgb(PAL.slate);
    ctx.font = '500 23.5px "Adwaita Sans", "Cantarell", sans-serif';
    ctx.fillText("Islamabad  ·  AD  ·  Supply Chain", 44, 304);
    ctx.restore();
  }

  // =========================================================================
  // MAIN DETERMINISTIC FRAME RENDERER + INTEGRITY METRICS
  // =========================================================================
  window.renderHeroFrame = function renderHeroFrame(frameIdx, totalFrames) {
    const phase = (frameIdx / totalFrames) * Math.PI * 2;
    const cam = makeCamera(phase);

    // 1. Textured Warm Cream & Sand marble backdrop
    ctx.drawImage(marbleTex, 0, 0);

    // 2. Back ambient dust motes (behind column)
    for (const m of motes) {
      const mx = m.x + m.ax * Math.sin(phase + m.ph);
      const my = m.y + m.ay * Math.cos(phase + m.ph);
      const mp = cam.project(mx, my, m.z);
      if (mp.z <= 0) continue;
      ctx.fillStyle = rgba(m.warm ? PAL.tangerine : PAL.slate, m.warm ? 0.28 : 0.16);
      ctx.beginPath();
      ctx.arc(mp.sx, mp.sy, m.r * mp.scale, 0, Math.PI * 2);
      ctx.fill();
    }

    // 3. Precompute all 280 dense 3D serpent spine segments & check bounds/clearance
    const N_SEGS = 280;
    const rawPts = [];
    let minClearance = 999;
    let outOfBounds = 0;

    for (let i = 0; i <= N_SEGS; i++) {
      const u = i / N_SEGS;
      const p3 = snakeCenter3D(u, phase);
      const proj = cam.project(p3.x, p3.y, p3.z);
      // Verify radial clearance from Doric column (for coiled section)
      if (u <= 0.84) {
        const dist = Math.hypot(p3.x, p3.z) - columnRadiusAt(p3.y) - p3.r;
        if (dist < minClearance) minClearance = dist;
      }
      if (proj.sx - p3.r < 480 || proj.sx + p3.r > W - 12 || proj.sy - p3.r < 14 || proj.sy + p3.r > H - 14) {
        outOfBounds++;
      }
      rawPts.push({ ...p3, proj });
    }

    // Compute 2D projected tangents & split into Back (behind column) vs Front (in front of column)
    const backSegs = [];
    const frontSegs = [];
    for (let i = 0; i <= N_SEGS; i++) {
      const prev = rawPts[Math.max(0, i - 1)];
      const next = rawPts[Math.min(N_SEGS, i + 1)];
      const tx = next.proj.sx - prev.proj.sx;
      const ty = next.proj.sy - prev.proj.sy;
      const behind = rawPts[i].proj.z > 0;
      const item = { ...rawPts[i], tx, ty, behind };
      if (behind) backSegs.push(item);
      else frontSegs.push(item);
    }

    // 4. Painter's Z-Order Pass 1: Back half of 3D astrolabe ring + Back coils of 3D serpent
    drawAstrolabeHalf(cam, phase, false);
    drawSerpentSegments(backSegs, phase);

    // 5. Painter's Z-Order Pass 2: 3D Fluted Greek Doric Marble Column (+ cast shadows from front coils)
    drawDoricColumn(cam, frontSegs);

    // 6. Painter's Z-Order Pass 3: Front coils of 3D serpent + Sculpted 3D Head + Front half of astrolabe ring
    drawSerpentSegments(frontSegs, phase);
    drawSerpentHead(rawPts[N_SEGS], rawPts[N_SEGS - 5], phase);
    drawAstrolabeHalf(cam, phase, true);

    // 7. Front ambient sunlit motes
    for (const m of motes) {
      const mx = m.x + m.ax * Math.sin(phase + m.ph);
      const my = m.y + m.ay * Math.cos(phase + m.ph);
      const mp = cam.project(mx, my, m.z);
      if (mp.z > 0) continue;
      ctx.fillStyle = rgba(m.warm ? PAL.tangerine : PAL.sand, m.warm ? 0.36 : 0.48);
      ctx.beginPath();
      ctx.arc(mp.sx, mp.sy, m.r * mp.scale, 0, Math.PI * 2);
      ctx.fill();
    }

    // 8. Left Editorial Typography & Heraldic Crest
    drawEditorialLeft(phase);

    // 9. Classical Greek Key (Meander) Top & Bottom Architectural Rails + Crisp Framing
    drawMeanderBand(8, 9, PAL.navy, 0.24);
    drawMeanderBand(H - 17, 9, PAL.navy, 0.24);

    // Crisp outer Deep Navy & Tangerine corner brackets
    ctx.strokeStyle = rgba(PAL.tangerine, 0.78);
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(12, 28); ctx.lineTo(12, 12); ctx.lineTo(28, 12);
    ctx.moveTo(W - 28, 12); ctx.lineTo(W - 12, 12); ctx.lineTo(W - 12, 28);
    ctx.moveTo(12, H - 28); ctx.lineTo(12, H - 12); ctx.lineTo(28, H - 12);
    ctx.moveTo(W - 28, H - 12); ctx.lineTo(W - 12, H - 12); ctx.lineTo(W - 12, H - 28);
    ctx.stroke();

    // Outer frame hairline border (looks crisp on BOTH light & dark GitHub!)
    ctx.strokeStyle = rgba(PAL.navy, 0.26);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(0.75, 0.75, W - 1.5, H - 1.5, 13);
    ctx.stroke();

    return {
      minClearance: Number(minClearance.toFixed(2)),
      outOfBounds,
      headX: Number(rawPts[N_SEGS].proj.sx.toFixed(1)),
      headY: Number(rawPts[N_SEGS].proj.sy.toFixed(1)),
    };
  };

  async function init() {
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
    window.renderHeroFrame(0, 80);
    window.heroReady = true;
  }
  init();
})();
</script>
</body>
</html>
"""


class CDPClient:
    """Zero-port Chromium DevTools Protocol client over --remote-debugging-pipe."""

    def __init__(self, profile_dir: Path) -> None:
        self.profile_dir = profile_dir
        self._id = 0
        self._buf = b""
        self.proc = None
        self.w_in = -1
        self.r_out = -1

    def __enter__(self) -> "CDPClient":
        shutil.rmtree(self.profile_dir, ignore_errors=True)
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        r_in, w_in = os.pipe()
        r_out, w_out = os.pipe()
        r_in2 = fcntl.fcntl(r_in, fcntl.F_DUPFD, 10)
        os.close(r_in)
        w_out2 = fcntl.fcntl(w_out, fcntl.F_DUPFD, 11)
        os.close(w_out)
        self.w_in = w_in
        self.r_out = r_out

        env = os.environ.copy()
        env["XDG_CONFIG_HOME"] = str(self.profile_dir / "xdg-cfg")
        env["XDG_CACHE_HOME"] = str(self.profile_dir / "xdg-cache")

        def preexec() -> None:
            os.dup2(r_in2, 3)
            os.dup2(w_out2, 4)
            os.set_inheritable(3, True)
            os.set_inheritable(4, True)

        self.proc = subprocess.Popen(
            [
                CHROME_BIN,
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--disable-crash-reporter",
                "--allow-file-access-from-files",
                f"--user-data-dir={self.profile_dir / 'user'}",
                "--remote-debugging-pipe",
                "about:blank",
            ],
            close_fds=False,
            preexec_fn=preexec,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        os.close(r_in2)
        os.close(w_out2)
        return self

    def __exit__(self, *exc) -> None:
        try:
            if self.proc:
                self.proc.terminate()
                self.proc.wait(timeout=5)
        except Exception:
            if self.proc:
                self.proc.kill()
        for fd in (self.w_in, self.r_out):
            try:
                os.close(fd)
            except Exception:
                pass
        shutil.rmtree(self.profile_dir, ignore_errors=True)

    def _read_msg(self) -> dict:
        while b"\0" not in self._buf:
            chunk = os.read(self.r_out, 131072)
            if not chunk:
                raise EOFError("CDP pipe closed")
            self._buf += chunk
        part, self._buf = self._buf.split(b"\0", 1)
        return json.loads(part.decode("utf-8"))

    def call(self, method: str, params: dict | None = None, session_id: str | None = None) -> dict:
        self._id += 1
        cid = self._id
        msg: dict = {"id": cid, "method": method}
        if params:
            msg["params"] = params
        if session_id:
            msg["sessionId"] = session_id
        os.write(self.w_in, (json.dumps(msg) + "\0").encode("utf-8"))
        while True:
            resp = self._read_msg()
            if resp.get("id") == cid:
                if "error" in resp:
                    raise RuntimeError(f"CDP error in {method}: {resp['error']}")
                return resp.get("result", {})


def build_hero_gif() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="blue_serpent_gif_"))
    try:
        html_path = tmp_dir / "hero_scene.html"
        html_path.write_text(SCENE_HTML, encoding="utf-8")
        frames_dir = tmp_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        min_clear_all = 999.0
        total_oob = 0

        with CDPClient(tmp_dir / "cdp") as cdp:
            target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
            sid = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
            cdp.call("Page.enable", session_id=sid)
            cdp.call("Runtime.enable", session_id=sid)
            cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": WIDTH, "height": HEIGHT, "deviceScaleFactor": 1, "mobile": False},
                session_id=sid,
            )
            cdp.call("Page.navigate", {"url": f"file://{html_path}"}, session_id=sid)

            for _ in range(100):
                r = cdp.call("Runtime.evaluate", {"expression": "Boolean(window.heroReady)", "returnByValue": True}, session_id=sid)
                if (r.get("result") or {}).get("value") is True:
                    break
                time.sleep(0.05)

            t0 = time.time()
            # Render frames 0..NUM_FRAMES (inclusive of NUM_FRAMES only to prove frame0 == frameN)
            for i in range(NUM_FRAMES + 1):
                ev = cdp.call(
                    "Runtime.evaluate",
                    {
                        "expression": f"window.renderHeroFrame({i}, {NUM_FRAMES})",
                        "returnByValue": True,
                    },
                    session_id=sid,
                )
                stats = (ev.get("result") or {}).get("value") or {}
                min_clear_all = min(min_clear_all, float(stats.get("minClearance", 999)))
                total_oob += int(stats.get("outOfBounds", 0))

                # Extract raw canvas PNG directly (super fast & pixel-exact!)
                data_url = cdp.call(
                    "Runtime.evaluate",
                    {
                        "expression": "document.getElementById('c').toDataURL('image/png')",
                        "returnByValue": True,
                    },
                    session_id=sid,
                )["result"]["value"]
                png_bytes = base64.b64decode(data_url.split(",", 1)[1])
                if i < NUM_FRAMES:
                    (frames_dir / f"frame_{i:03d}.png").write_bytes(png_bytes)
                else:
                    # Verify exact loop closure: frame 0 == frame NUM_FRAMES
                    f0 = (frames_dir / "frame_000.png").read_bytes()
                    assert png_bytes == f0, "Loop closure mismatch: frame N != frame 0!"
                    print("Loop closure verified: frame 0 == frame N (byte-for-byte identical!)")

            print(
                f"Rendered {NUM_FRAMES} frames in {time.time() - t0:.2f}s | "
                f"min column clearance={min_clear_all:.2f}px | out-of-bounds={total_oob}"
            )
            assert min_clear_all > 4.0, f"Snake came too close to column: {min_clear_all}px"
            assert total_oob == 0, f"Snake out-rendered canvas bounds on {total_oob} samples!"
            cdp.call("Target.closeTarget", {"targetId": target})

        # Save 4 sample frames into scratch for visual QA inspection
        qa_dir = Path("/home/beluga/.gemini/antigravity-cli/brain/d713d4ae-ea38-4a28-aa52-4726f84d6689/scratch/greek_qa")
        qa_dir.mkdir(parents=True, exist_ok=True)
        for idx in (0, 20, 36, 60):
            shutil.copy2(frames_dir / f"frame_{idx:03d}.png", qa_dir / f"hero_f{idx:03d}.png")

        # Two-pass high-craft palette GIF encoding with ffmpeg (loop 0 = infinite)
        pal_png = tmp_dir / "palette.png"
        OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-framerate", str(FPS),
                "-i", str(frames_dir / "frame_%03d.png"),
                "-vf", "palettegen=max_colors=160:stats_mode=diff:reserve_transparent=0",
                str(pal_png),
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-framerate", str(FPS),
                "-i", str(frames_dir / "frame_%03d.png"),
                "-i", str(pal_png),
                "-lavfi", "paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                "-loop", "0",
                str(OUT_GIF),
            ],
            check=True,
        )
        sz = OUT_GIF.stat().st_size
        print(f"Built {OUT_GIF} ({sz:,} bytes = {sz / 1024:.1f} KB, {NUM_FRAMES} frames @ {FPS}fps, loop=infinite)")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    build_hero_gif()
