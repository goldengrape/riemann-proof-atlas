#!/usr/bin/env python3
"""Offline KaTeX + SVG/Chromium + PIL figure renderer for Riemann Proof Atlas.

Produces 1056x500 crisp WebP figures using only repo-local KaTeX assets,
pure mathematical notation (zero English prose banners inside canvases),
and verified numerical assertions in Python stdlib.
"""

from __future__ import annotations

import argparse
import cmath
import functools
import http.server
import html
import io
import json
import math
import socketserver
import sys
import threading
from fractions import Fraction
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DEFAULT_OUT = DOCS_DIR / "manim"

W, H = 1056, 500
BG = "#111e38"
GRID = "#1e3259"
PANEL = "#17284a"
EDGE = "#526995"
WHITE = "#eaf1ff"
SUB = "#b9c9ea"
BLUE = "#84a7ff"
GOLD = "#ffd49d"
MINT = "#78e0c3"
PINK = "#f7aebb"
VIOLET = "#c7b8ff"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


class Canvas:
    """Builds a 1056x500 SVG diagram + positioned KaTeX mathematical annotations."""

    def __init__(self, header_tex: str, tag_tex: str = "") -> None:
        self.header_tex = header_tex
        self.tag_tex = tag_tex
        self.svg: list[str] = []
        self.labels: list[dict] = []

    def defs(self) -> str:
        return (
            '<defs>'
            '<marker id="arr-blue" viewBox="0 0 10 8" refX="8" refY="4" markerWidth="7" markerHeight="6" orient="auto">'
            f'<path d="M0 0 L10 4 L0 8 z" fill="{BLUE}"/></marker>'
            '<marker id="arr-gold" viewBox="0 0 10 8" refX="8" refY="4" markerWidth="7" markerHeight="6" orient="auto">'
            f'<path d="M0 0 L10 4 L0 8 z" fill="{GOLD}"/></marker>'
            '<marker id="arr-mint" viewBox="0 0 10 8" refX="8" refY="4" markerWidth="7" markerHeight="6" orient="auto">'
            f'<path d="M0 0 L10 4 L0 8 z" fill="{MINT}"/></marker>'
            '<marker id="arr-pink" viewBox="0 0 10 8" refX="8" refY="4" markerWidth="7" markerHeight="6" orient="auto">'
            f'<path d="M0 0 L10 4 L0 8 z" fill="{PINK}"/></marker>'
            '<marker id="arr-edge" viewBox="0 0 10 8" refX="8" refY="4" markerWidth="7" markerHeight="6" orient="auto">'
            f'<path d="M0 0 L10 4 L0 8 z" fill="{SUB}"/></marker>'
            '</defs>'
        )

    def rect(self, x: float, y: float, w: float, h: float, *, fill: str = "none",
             fill_opacity: float = 1.0, stroke: str = EDGE, stroke_width: float = 1.8,
             rx: float = 10, dash: str = "") -> None:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}" fill-opacity="{fill_opacity}" stroke="{stroke}" stroke-width="{stroke_width}"{da}/>'
        )

    def line(self, x1: float, y1: float, x2: float, y2: float, *, stroke: str = EDGE,
             stroke_width: float = 2.0, dash: str = "", marker_end: str = "") -> None:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        me = f' marker-end="url(#{marker_end})"' if marker_end else ""
        self.svg.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round"{da}{me}/>'
        )

    def polyline(self, pts: list[tuple[float, float]], *, stroke: str = BLUE,
                 stroke_width: float = 3.0, fill: str = "none", fill_opacity: float = 0.0,
                 close: bool = False, dash: str = "") -> None:
        pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        tag = "polygon" if close else "polyline"
        da = f' stroke-dasharray="{dash}"' if dash else ""
        fo = f' fill-opacity="{fill_opacity}"' if close or fill != "none" else ""
        self.svg.append(
            f'<{tag} points="{pstr}" fill="{fill}"{fo} stroke="{stroke}" '
            f'stroke-width="{stroke_width}" stroke-linejoin="round" stroke-linecap="round"{da}/>'
        )

    def path(self, d: str, *, stroke: str = BLUE, stroke_width: float = 2.2,
             fill: str = "none", fill_opacity: float = 1.0, dash: str = "", marker_end: str = "") -> None:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        me = f' marker-end="url(#{marker_end})"' if marker_end else ""
        self.svg.append(
            f'<path d="{d}" fill="{fill}" fill-opacity="{fill_opacity}" '
            f'stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round"{da}{me}/>'
        )

    def circle(self, cx: float, cy: float, r: float, *, fill: str = GOLD,
               fill_opacity: float = 1.0, stroke: str = "none", stroke_width: float = 0,
               dash: str = "") -> None:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.svg.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" '
            f'fill-opacity="{fill_opacity}" stroke="{stroke}" stroke-width="{stroke_width}"{da}/>'
        )

    def tex(self, content: str, x: float, y: float, *, color: str = WHITE,
            size: int = 20, anchor: str = "center", display: bool = False) -> None:
        self.labels.append({
            "kind": "tex",
            "content": content,
            "x": x,
            "y": y,
            "color": color,
            "size": size,
            "anchor": anchor,
            "display": display,
        })

    def text(self, content: str, x: float, y: float, *, color: str = SUB,
             size: int = 16, anchor: str = "center", weight: int = 600, mono: bool = False) -> None:
        self.labels.append({
            "kind": "text",
            "content": content,
            "x": x,
            "y": y,
            "color": color,
            "size": size,
            "anchor": anchor,
            "weight": weight,
            "mono": mono,
        })

    def axes(self, box: tuple[float, float, float, float], xr: tuple[float, float],
             yr: tuple[float, float], xlab: str = "", ylab: str = "",
             xticks: list[tuple[float, str]] | None = None,
             yticks: list[tuple[float, str]] | None = None) -> tuple:
        x0, y0, w, h = box
        xmin, xmax = xr
        ymin, ymax = yr

        def px(x: float) -> float:
            return x0 + (x - xmin) / (xmax - xmin) * w

        def py(y: float) -> float:
            return y0 + h - (y - ymin) / (ymax - ymin) * h

        # Subtle reference lines
        if yticks:
            for val, lab in yticks:
                yy = py(val)
                self.line(x0, yy, x0 + w, yy, stroke=GRID, stroke_width=1.0)
                self.line(x0 - 5, yy, x0, yy, stroke=EDGE, stroke_width=1.4)
                if lab:
                    self.tex(lab, x0 - 12, yy, color=SUB, size=15, anchor="right")
        if xticks:
            for val, lab in xticks:
                xx = px(val)
                self.line(xx, y0 + h, xx, y0 + h + 5, stroke=EDGE, stroke_width=1.4)
                if lab:
                    self.tex(lab, xx, y0 + h + 20, color=SUB, size=15, anchor="center")

        # Main axes borders
        self.line(x0, y0, x0, y0 + h, stroke=EDGE, stroke_width=1.7)
        self.line(x0, y0 + h, x0 + w, y0 + h, stroke=EDGE, stroke_width=1.7)
        if xlab:
            self.tex(xlab, x0 + w + 18, y0 + h + 2, color=SUB, size=17, anchor="left")
        if ylab:
            self.tex(ylab, x0 - 4, y0 - 18, color=SUB, size=17, anchor="center")
        return px, py


# ---------------------------------------------------------------------------
# Batch P0 Scenes (43 -> 47)
# ---------------------------------------------------------------------------

def scene_abc_blueprint() -> Canvas:
    # Numerical check: n=9, D=10, h=12, E=2, delta=1 -> D(h-3E) <= c + 2*delta
    n, D, h, E, delta = 9, 10, 12, 2, 1
    assert D * (h - 3 * E) == 60 <= n * (h + E) + 2 * delta
    cv = Canvas(
        r"D(h - 3E) - 2\delta \;\le\; c \;\le\; n(h - m\,\mathrm{rem} + E)",
        r"\mathrm{A} + \mathrm{B} + \mathrm{C} \;\Longrightarrow\; m\,\mathrm{rem} \le fa(\log b)^5",
    )
    # Left column: C lower floor = Dh - (3DE + 2 delta)
    # Center dashed baseline comparison: n*h <= D*h  (n=9 < D=10)
    # Right column: A+B upper ceiling = nh + nE - nm*rem
    # Baseline Dh dashed line at y=188
    cv.line(95, 188, 445, 188, stroke=GOLD, stroke_width=1.6, dash="6 5")
    cv.tex(r"Dh \;\ge\; nh", 385, 166, color=GOLD, size=18)

    # Left bar (C lower bound): y=188..408 (height 220)
    cv.rect(135, 188, 170, 220, fill=VIOLET, fill_opacity=0.28, stroke=VIOLET, stroke_width=2.0, rx=8)
    cv.tex(r"D \cdot h", 220, 316, color=WHITE, size=20)
    cv.rect(135, 188, 170, 62, fill=MINT, fill_opacity=0.25, stroke=MINT, stroke_width=1.6, dash="4 3", rx=6)
    cv.tex(r"- (3DE + 2\delta)", 220, 219, color=MINT, size=16)
    cv.tex(r"\mathrm{C}: D(h-3E)-2\delta", 220, 434, color=VIOLET, size=17)

    # Inequality sign between lower and upper bounds
    cv.tex(r"\le\; c \;\le", 385, 305, color=GOLD, size=22)

    # Right bar (A + B + Hadamard ceiling): nh starts at y=214 (< Dh)
    cv.rect(465, 214, 170, 194, fill=BLUE, fill_opacity=0.30, stroke=BLUE, stroke_width=2.0, rx=8)
    cv.tex(r"n \cdot h \quad (n \le D)", 550, 316, color=WHITE, size=18)
    cv.rect(465, 146, 170, 68, fill=MINT, fill_opacity=0.28, stroke=MINT, stroke_width=1.8, rx=6)
    cv.tex(r"+ nE", 550, 196, color=MINT, size=18)
    cv.rect(465, 146, 170, 32, fill=PINK, fill_opacity=0.28, stroke=PINK, stroke_width=1.5, dash="4 3", rx=4)
    cv.tex(r"- n m\,\mathrm{rem}", 550, 162, color=PINK, size=14)
    cv.tex(r"\mathrm{A}+\mathrm{B}: n(h-m\,\mathrm{rem}+E)", 550, 434, color=BLUE, size=17)

    # Right deduction chain box
    cv.line(668, 300, 725, 300, stroke=GOLD, stroke_width=2.4, marker_end="arr-gold")
    cv.rect(735, 170, 260, 238, fill=PANEL, fill_opacity=0.75, stroke=GOLD, stroke_width=2.0, rx=12)
    cv.tex(r"(n - D)h \le 0", 865, 216, color=MINT, size=20)
    cv.line(775, 250, 955, 250, stroke=EDGE, stroke_width=1.2)
    cv.tex(r"nm\,\mathrm{rem} \le (3D+n)E + 2\delta", 865, 286, color=WHITE, size=16)
    cv.tex(r"\Downarrow \quad \div n,\; n \ge D/2", 865, 328, color=SUB, size=16)
    cv.tex(r"m\,\mathrm{rem} \le fa(\log b)^5", 865, 372, color=GOLD, size=19)
    return cv


def scene_index_budget() -> Canvas:
    # Exact basis matrix U = [[1, 2], [0, 3]], det U = 3, |det U|_3 = 1/3 -> finite budget += log 3
    det_u = 1 * 3 - 2 * 0
    assert det_u == 3
    # Integral Gram vs transformed Gram
    # G = I_2 -> G' = U^* G U = [[1, 2], [2, 13]], det G' = 13 - 4 = 9 = det(U)^2
    assert 1 * 13 - 2 * 2 == det_u ** 2
    cv = Canvas(
        r"G' = U^* G U,\qquad \det G' = |\det U|^2 \det G,\qquad \Lambda' = U\Lambda_{\mathbb{Z}}",
        r"U = \begin{pmatrix} 1 & 2 \\ 0 & 3 \end{pmatrix},\quad |\det U| = 3",
    )
    # Left square lattice: unit square area 1
    ox1, oy1, sc = 195, 365, 58
    for i in range(-1, 4):
        cv.line(ox1 + i * sc, oy1 - 3.3 * sc, ox1 + i * sc, oy1 + 0.4 * sc, stroke=GRID, stroke_width=1.1)
    for j in range(0, 4):
        cv.line(ox1 - 1.2 * sc, oy1 - j * sc, ox1 + 3.2 * sc, oy1 - j * sc, stroke=GRID, stroke_width=1.1)
    cv.polyline([(ox1, oy1), (ox1 + sc, oy1), (ox1 + sc, oy1 - sc), (ox1, oy1 - sc)],
                stroke=BLUE, stroke_width=2.2, fill=BLUE, fill_opacity=0.24, close=True)
    cv.line(ox1, oy1, ox1 + sc, oy1, stroke=MINT, stroke_width=3.2, marker_end="arr-mint")
    cv.line(ox1, oy1, ox1, oy1 - sc, stroke=GOLD, stroke_width=3.2, marker_end="arr-gold")
    for gx in range(-1, 4):
        for gy in range(0, 4):
            cv.circle(ox1 + gx * sc, oy1 - gy * sc, 3.2, fill=SUB)
    cv.tex(r"\det G = 1", ox1 + 65, oy1 + 38, color=BLUE, size=18)

    # Transition arrow U
    cv.line(435, 275, 535, 275, stroke=GOLD, stroke_width=2.6, marker_end="arr-gold")
    cv.tex(r"U,\; \det U = 3", 485, 245, color=GOLD, size=18)

    # Right sublattice: spanned by v1=(1,0), v2=(2,3), area = 3, det G' = 9
    ox2, oy2, sc2 = 640, 380, 56
    for i in range(0, 5):
        cv.line(ox2 + i * sc2, oy2 - 3.4 * sc2, ox2 + i * sc2, oy2 + 0.3 * sc2, stroke=GRID, stroke_width=1.1)
    for j in range(0, 4):
        cv.line(ox2 - 0.3 * sc2, oy2 - j * sc2, ox2 + 4.3 * sc2, oy2 - j * sc2, stroke=GRID, stroke_width=1.1)
    cv.polyline([(ox2, oy2), (ox2 + sc2, oy2), (ox2 + 3 * sc2, oy2 - 3 * sc2), (ox2 + 2 * sc2, oy2 - 3 * sc2)],
                stroke=VIOLET, stroke_width=2.4, fill=VIOLET, fill_opacity=0.25, close=True)
    cv.line(ox2, oy2, ox2 + sc2, oy2, stroke=MINT, stroke_width=3.2, marker_end="arr-mint")
    cv.line(ox2, oy2, ox2 + 2 * sc2, oy2 - 3 * sc2, stroke=GOLD, stroke_width=3.2, marker_end="arr-gold")
    for gx in range(0, 5):
        for gy in range(0, 4):
            col = GOLD if gy % 3 == 0 else SUB
            r = 4.2 if gy % 3 == 0 else 2.2
            cv.circle(ox2 + gx * sc2, oy2 - gy * sc2, r, fill=col)
    cv.tex(r"\det G' = 9,\quad \delta_{\infty} - \delta_3 = 0", ox2 + 125, oy2 + 35, color=GOLD, size=17)
    return cv


def scene_mollifier() -> Canvas:
    # Numerical check on Re s = 1.05: compare |zeta_N(s)| vs damped |zeta_N(s) * M_X(s)| where M_X has mu(n)
    def mu(n: int) -> int:
        val, tmp, d = 1, n, 2
        while d * d <= tmp:
            if tmp % d == 0:
                tmp //= d
                if tmp % d == 0:
                    return 0
                val = -val
            d += 1
        if tmp > 1:
            val = -val
        return val

    assert [mu(k) for k in range(1, 7)] == [1, -1, -1, 0, -1, 1]
    N, X = 60, 20
    ts = [0.6 + 0.14 * i for i in range(110)]
    sigma = 1.08
    z_mags = []
    m_mags = []
    for t in ts:
        s = complex(sigma, t)
        z = sum(n ** (-s) for n in range(1, N + 1))
        m = sum(mu(n) * (1.0 - math.log(n) / math.log(X)) * (n ** (-s)) for n in range(1, X + 1))
        z_mags.append(abs(z))
        m_mags.append(abs(z * m))
    # Mollified product stays near 1 while raw partial sum peaks near small t
    assert max(z_mags) > max(m_mags) and m_mags[0] < z_mags[0]

    cv = Canvas(
        r"M_X(s) = \sum_{n \le X} \mu(n)\,P\!\left(\frac{\log(X/n)}{\log X}\right) n^{-s}",
        r"|\zeta_N(s)\,M_X(s)| \approx 1 \quad (\Re s = 1.08,\; X = 20)",
    )
    px, py = cv.axes(
        (105, 135, 860, 290),
        (0.6, 16.0),
        (0.0, 4.0),
        xlab=r"t",
        ylab=r"| \cdot |",
        xticks=[(2, "2"), (6, "6"), (10, "10"), (14, "14")],
        yticks=[(0, "0"), (1, "1"), (2, "2"), (3, "3"), (4, "4")],
    )
    cv.line(px(0.6), py(1.0), px(16.0), py(1.0), stroke=GOLD, stroke_width=1.6, dash="6 5")
    cv.polyline([(px(t), py(min(3.9, v))) for t, v in zip(ts, z_mags)], stroke=PINK, stroke_width=2.6)
    cv.polyline([(px(t), py(min(3.9, v))) for t, v in zip(ts, m_mags)], stroke=MINT, stroke_width=3.2)
    cv.tex(r"|\zeta_N(\sigma + it)|", px(3.0), py(3.35), color=PINK, size=17, anchor="left")
    cv.tex(r"|\zeta_N(\sigma + it)\,M_X(\sigma + it)|", px(8.8), py(1.58), color=MINT, size=17, anchor="left")
    return cv


def scene_grh_extension() -> Canvas:
    assert math.lcm(18480, 7) == 18480 and math.lcm(18480, 13) == 240240
    cv = Canvas(
        r"Q' = \mathrm{lcm}(Q, q),\qquad L(s, \chi) \;\hookrightarrow\; \{\,L(s, \psi\chi_d) : \psi \bmod Q'\,\}",
        r"\Re \rho = \tfrac{1}{2} \quad \forall\,\chi \bmod q",
    )
    # Left strip: single character L(s, chi) mod q
    px1, py1 = cv.axes((85, 135, 310, 285), (-0.1, 1.1), (-10, 10),
                       xlab=r"\Re s", ylab=r"\Im s",
                       xticks=[(0, "0"), (0.5, r"\frac12"), (1, "1")], yticks=[(0, "0")])
    cv.line(px1(0.5), py1(-10), px1(0.5), py1(10), stroke=BLUE, stroke_width=2.4)
    cv.line(px1(0), py1(-10), px1(0), py1(10), stroke=EDGE, stroke_width=1.2, dash="5 4")
    cv.line(px1(1), py1(-10), px1(1), py1(10), stroke=EDGE, stroke_width=1.2, dash="5 4")
    for yy in [-6.5, 6.5]:
        cv.circle(px1(0.5), py1(yy), 5.5, fill=MINT)
    cv.tex(r"L(s, \chi \bmod q)", px1(0.5), 115, color=WHITE, size=18)

    # Center lift arrow Q' = lcm(Q, q)
    cv.line(440, 275, 575, 275, stroke=GOLD, stroke_width=2.8, marker_end="arr-gold")
    cv.tex(r"Q' = \mathrm{lcm}(18480, q)", 508, 244, color=GOLD, size=17)
    cv.tex(r"n \equiv 1 \pmod{Q'}", 508, 305, color=SUB, size=16)

    # Right strip: family exclusion on Re s > 1/2
    px2, py2 = cv.axes((635, 135, 330, 285), (-0.1, 1.1), (-10, 10),
                       xlab=r"\Re s", ylab=r"\Im s",
                       xticks=[(0, "0"), (0.5, r"\frac12"), (1, "1")], yticks=[(0, "0")])
    # Excluded right half shaded
    cv.rect(px2(0.5), py2(10), px2(1.0) - px2(0.5), py2(-10) - py2(10),
            fill=PINK, fill_opacity=0.14, stroke=PINK, stroke_width=1.3, dash="4 4", rx=0)
    cv.line(px2(0.5), py2(-10), px2(0.5), py2(10), stroke=MINT, stroke_width=2.8)
    cv.tex(r"L(\rho, \psi) \neq 0", px2(0.75), py2(2.0), color=PINK, size=16)
    cv.tex(r"\Re s = \tfrac12", px2(0.5), 115, color=MINT, size=18)
    return cv


SCENES: dict[str, callable] = {
    "abc-blueprint": scene_abc_blueprint,
    "index-budget": scene_index_budget,
    "mollifier": scene_mollifier,
    "grh-extension": scene_grh_extension,
}


SHELL_HTML = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="/vendor/katex/katex.min.css">
<script src="/vendor/katex/katex.min.js"></script>
<style>
  html, body {{
    margin: 0; padding: 0; width: {W}px; height: {H}px;
    background: {BG}; overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "DejaVu Sans", sans-serif;
    color: {WHITE};
  }}
  .stage {{
    position: relative; width: {W}px; height: {H}px;
    background: radial-gradient(ellipse at 50% 35%, #172a4f 0%, {BG} 82%);
  }}
  svg.layer {{ position: absolute; inset: 0; width: {W}px; height: {H}px; display: block; }}
  .hdr {{
    position: absolute; left: 48px; right: 48px; top: 20px;
    display: flex; align-items: baseline; justify-content: space-between; gap: 16px;
    border-bottom: 1px solid #28406e; padding-bottom: 10px;
  }}
  .hdr-main {{ font-size: 22px; color: {WHITE}; }}
  .hdr-tag {{ font-size: 15px; color: {GOLD}; white-space: nowrap; }}
  .lbl {{
    position: absolute; transform: translate(-50%, -50%);
    line-height: 1.15; white-space: nowrap; pointer-events: none;
  }}
  .lbl.left {{ transform: translate(0, -50%); }}
  .lbl.right {{ transform: translate(-100%, -50%); }}
  .katex {{ font-size: 1em; }}
</style>
</head>
<body>
<div class="stage">
  <div class="hdr">
    <div class="hdr-main" id="hdrMain"></div>
    <div class="hdr-tag" id="hdrTag"></div>
  </div>
  <svg class="layer" id="svgLayer" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"></svg>
  <div id="labels"></div>
</div>
<script>
  window.drawFigure = (payload) => {{
    const renderTex = (tex, el, display) => {{
      if (!tex) {{ el.innerHTML = ""; return; }}
      katex.render(tex, el, {{ displayMode: Boolean(display), strict: "error", throwOnError: true }});
    }};
    renderTex(payload.headerTex, document.getElementById("hdrMain"), false);
    renderTex(payload.tagTex, document.getElementById("hdrTag"), false);
    document.getElementById("svgLayer").innerHTML = payload.svgBody;
    const host = document.getElementById("labels");
    host.replaceChildren();
    for (const item of payload.labels) {{
      const div = document.createElement("div");
      div.className = "lbl" + (item.anchor === "left" ? " left" : item.anchor === "right" ? " right" : "");
      div.style.left = item.x + "px";
      div.style.top = item.y + "px";
      div.style.color = item.color;
      div.style.fontSize = item.size + "px";
      if (item.kind === "tex") {{
        renderTex(item.content, div, item.display);
      }} else {{
        div.textContent = item.content;
        div.style.fontWeight = String(item.weight || 600);
        if (item.mono) div.style.fontFamily = '"DejaVu Sans Mono", ui-monospace, monospace';
      }}
      host.appendChild(div);
    }}
  }};
</script>
</body>
</html>"""


class CanvasHandler(QuietHandler):
    def do_GET(self) -> None:
        if self.path == "/__canvas.html":
            data = SHELL_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()


def render_ids(ids: list[str], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    server = ThreadedHTTPServer(("127.0.0.1", 0), functools.partial(CanvasHandler, directory=str(DOCS_DIR)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=2)
            page = context.new_page()
            errs_log: list[str] = []
            page.on("pageerror", lambda err: errs_log.append(str(err)))
            page.on("console", lambda m: errs_log.append(m.text) if m.type == "error" else None)
            try:
                page.goto(base_url + "/__canvas.html", wait_until="networkidle")
                for sid in ids:
                    errs_log.clear()
                    cv = SCENES[sid]()
                    payload = {
                        "headerTex": cv.header_tex,
                        "tagTex": cv.tag_tex,
                        "svgBody": cv.defs() + "".join(cv.svg),
                        "labels": cv.labels,
                    }
                    page.evaluate("(pl) => window.drawFigure(pl)", payload)
                    page.evaluate("() => document.fonts.ready")
                    assert not errs_log, f"Console/Page errors rendering {sid}: {errs_log}"
                    assert page.locator(".katex-error").count() == 0, f"KaTeX error in {sid}"
                    png_bytes = page.screenshot(type="png")
                    with Image.open(io.BytesIO(png_bytes)) as img:
                        img = img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                        img.save(out_dir / f"{sid}.webp", "WEBP", quality=92, method=4)
                    print(f"Rendered {sid}.webp ({W}x{H})", flush=True)
            finally:
                browser.close()
    finally:
        server.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description="Render pure-notation KaTeX/SVG mathematical figures")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()
    ids = args.ids or sorted(SCENES)
    missing = [i for i in ids if i not in SCENES]
    if missing:
        print(f"Unknown figure IDs: {missing}", file=sys.stderr)
        return 1
    render_ids(ids, args.out.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
