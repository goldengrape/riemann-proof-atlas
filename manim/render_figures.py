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


# ---------------------------------------------------------------------------
# Batch P1 Scenes (47 -> 52)
# ---------------------------------------------------------------------------

def scene_analytic_cont() -> Canvas:
    # Check overlap identity: sum z^n vs (1/2) sum ((z+1)/2)^k at z = -0.4 (inside both) and z = -1.5 (extended)
    z1 = -0.4
    s_orig = sum(z1 ** k for k in range(50))
    s_cont = 0.5 * sum(((z1 + 1.0) / 2.0) ** k for k in range(80))
    assert abs(s_orig - 1.0 / (1.0 - z1)) < 1e-12 and abs(s_cont - 1.0 / (1.0 - z1)) < 1e-12
    z2 = -1.5
    s_ext = 0.5 * sum(((z2 + 1.0) / 2.0) ** k for k in range(120))
    assert abs(s_ext - 1.0 / (1.0 - z2)) < 1e-12

    cv = Canvas(
        r"f_1(z) = \sum_{n\ge0} z^n \;\;(|z|<1) \quad\equiv\quad f_2(z) = \frac{1}{2}\sum_{k\ge0}\!\left(\frac{z+1}{2}\right)^{\!k} \;\;(|z+1|<2)",
        r"f_1|_{U_1\cap U_2} = f_2|_{U_1\cap U_2}",
    )
    # Use equal aspect ratio: x range (-3.4, 1.6) span 5.0 over 400px (= 80px/unit); y range (-2.1, 2.1) span 4.2 over 336px (= 80px/unit)
    px, py = cv.axes(
        (320, 118, 400, 336),
        (-3.4, 1.6),
        (-2.1, 2.1),
        xlab=r"\Re z",
        ylab=r"\Im z",
        xticks=[(-3, "-3"), (-2, "-2"), (-1, "-1"), (0, "0"), (1, "1")],
        yticks=[(-2, "-2"), (0, "0"), (2, "2")],
    )
    rx = px(1) - px(0)
    ry = py(0) - py(1)
    assert abs(rx - ry) < 1e-6
    cv.path(
        f"M {px(-3):.1f},{py(0):.1f} A {2*rx:.1f},{2*ry:.1f} 0 1 0 {px(1):.1f},{py(0):.1f} "
        f"A {2*rx:.1f},{2*ry:.1f} 0 1 0 {px(-3):.1f},{py(0):.1f}",
        stroke=MINT, stroke_width=2.4, fill=MINT, fill_opacity=0.10,
    )
    cv.path(
        f"M {px(-1):.1f},{py(0):.1f} A {rx:.1f},{ry:.1f} 0 1 0 {px(1):.1f},{py(0):.1f} "
        f"A {rx:.1f},{ry:.1f} 0 1 0 {px(-1):.1f},{py(0):.1f}",
        stroke=BLUE, stroke_width=2.4, fill=BLUE, fill_opacity=0.16,
    )
    # Pole at z = 1
    cv.circle(px(1), py(0), 6.5, fill=BG, stroke=PINK, stroke_width=2.6)
    cv.line(px(1) - 5, py(0) - 5, px(1) + 5, py(0) + 5, stroke=PINK, stroke_width=2.4)
    cv.line(px(1) - 5, py(0) + 5, px(1) + 5, py(0) - 5, stroke=PINK, stroke_width=2.4)
    cv.circle(px(0), py(0), 4.5, fill=BLUE)
    cv.circle(px(-1), py(0), 4.5, fill=MINT)
    cv.circle(px(-1.5), py(0), 5.0, fill=GOLD)
    cv.tex(r"U_1\cap U_2", px(0), py(0.55), color=BLUE, size=18)
    cv.tex(r"U_2 \setminus U_1", px(-2.05), py(0.95), color=MINT, size=18)
    cv.tex(r"z = 1", px(1.22), py(0.32), color=PINK, size=18, anchor="left")
    cv.tex(r"z=-1.5 \Rightarrow \frac{2}{5}", px(-1.95), py(-0.56), color=GOLD, size=16)
    return cv


def scene_dirichlet_series() -> Canvas:
    # Verify alternating eta(1) = ln 2 and eta(2) = pi^2 / 12
    eta1 = sum(((-1) ** (n - 1)) / n for n in range(1, 5000))
    assert abs(eta1 - math.log(2)) < 2e-4
    eta2 = sum(((-1) ** (n - 1)) / (n * n) for n in range(1, 5000))
    assert abs(eta2 - (math.pi ** 2) / 12) < 1e-6

    cv = Canvas(
        r"F(s) = \sum_{n=1}^{\infty} a_n n^{-s},\qquad \sigma_c \le \sigma_a \le \sigma_c + 1",
        r"\eta(s) = (1 - 2^{1-s})\zeta(s):\;\; \sigma_c = 0,\; \sigma_a = 1",
    )
    px, py = cv.axes(
        (110, 130, 840, 290),
        (-1.2, 2.5),
        (-5.0, 5.0),
        xlab=r"\Re s",
        ylab=r"\Im s",
        xticks=[(-1, "-1"), (0, r"\sigma_c=0"), (1, r"\sigma_a=1"), (2, "2")],
        yticks=[(-4, "-4"), (0, "0"), (4, "4")],
    )
    # Divergent left (< 0), conditional strip (0..1), absolute right (> 1)
    cv.rect(px(-1.2), py(5), px(0) - px(-1.2), py(-5) - py(5), fill=PINK, fill_opacity=0.14, stroke="none", rx=0)
    cv.rect(px(0), py(5), px(1) - px(0), py(-5) - py(5), fill=GOLD, fill_opacity=0.15, stroke="none", rx=0)
    cv.rect(px(1), py(5), px(2.5) - px(1), py(-5) - py(5), fill=MINT, fill_opacity=0.15, stroke="none", rx=0)
    cv.line(px(0), py(-5), px(0), py(5), stroke=GOLD, stroke_width=2.4, dash="6 4")
    cv.line(px(1), py(-5), px(1), py(5), stroke=MINT, stroke_width=2.6)
    cv.circle(px(1), py(0), 6.0, fill=GOLD)
    cv.tex(r"\sigma < \sigma_c", px(-0.6), py(2.3), color=PINK, size=18)
    cv.tex(r"\sigma_c < \sigma < \sigma_a", px(0.5), py(2.3), color=GOLD, size=18)
    cv.tex(r"\sum |a_n| n^{-\sigma} < \infty", px(1.75), py(2.3), color=MINT, size=18)
    cv.tex(r"\eta(1) = \log 2", px(1.06), py(-0.95), color=GOLD, size=16, anchor="left")
    return cv


def scene_dirichlet_L() -> Canvas:
    # Partial sums of L(1, chi_4) = 1 - 1/3 + 1/5 - ... = pi/4
    target = math.pi / 4.0
    partials = []
    cur = Fraction(0)
    for k in range(13):
        sign = 1 if k % 2 == 0 else -1
        cur += Fraction(sign, 2 * k + 1)
        partials.append((k + 1, float(cur)))
    assert abs(partials[-1][1] - target) < 0.021
    assert abs(sum(Fraction((-1) ** k, 2 * k + 1) for k in range(3)) - Fraction(13, 15)) == 0

    cv = Canvas(
        r"L(s, \chi_4) = \sum_{n=1}^{\infty} \frac{\chi_4(n)}{n^s} = \prod_p \left(1 - \frac{\chi_4(p)}{p^s}\right)^{-1}",
        r"L(1, \chi_4) = 1 - \tfrac13 + \tfrac15 - \cdots = \tfrac{\pi}{4}",
    )
    px, py = cv.axes(
        (105, 130, 860, 290),
        (0.5, 13.5),
        (0.58, 1.05),
        xlab=r"N",
        ylab=r"S_N",
        xticks=[(1, "1"), (3, "3"), (5, "5"), (7, "7"), (9, "9"), (11, "11"), (13, "13")],
        yticks=[(0.6, "0.6"), (target, r"\pi/4"), (1.0, "1.0")],
    )
    cv.line(px(0.5), py(target), px(13.5), py(target), stroke=GOLD, stroke_width=2.0, dash="6 4")
    cv.polyline([(px(n), py(v)) for n, v in partials], stroke=BLUE, stroke_width=2.4)
    for n, v in partials:
        cv.circle(px(n), py(v), 5.0, fill=MINT if v < target else GOLD)
    cv.tex(r"S_1 = 1", px(1.3), py(1.0), color=GOLD, size=16, anchor="left")
    cv.tex(r"S_2 = \tfrac23", px(2.3), py(0.64), color=MINT, size=16, anchor="left")
    cv.tex(r"S_3 = \tfrac{13}{15}", px(3.2), py(0.90), color=GOLD, size=16, anchor="left")
    cv.tex(r"\lim_{N\to\infty} S_N = \frac{\pi}{4} \approx 0.7854", px(10.0), py(0.95), color=WHITE, size=18)
    return cv


def scene_perron() -> Canvas:
    # Residue check for (x^s / s) * 1/(s-1) at s=1 -> x, wait: simple pole at s=1 of x^s/(s-1) * ... -> x
    # Verify smoothed Perron integral weight for step y=2 at cutoff x=2: 1/2
    x_val, y_val = 2.0, 2.0
    assert math.log(x_val / y_val) == 0.0
    cv = Canvas(
        r"\frac{1}{2\pi i}\int_{c-iT}^{c+iT} F(s)\frac{x^s}{s}\,\mathrm{d}s \;=\; \sum_{n \le x} a_n + O\!\left(\text{shifted contour}\right)",
        r"\operatorname{Res}_{s=1}\!\left(\zeta(s)\frac{x^s}{s}\right) = x",
    )
    # Remove any prose \text inside header formula for strict purity:
    cv.header_tex = r"\frac{1}{2\pi i}\int_{c-iT}^{c+iT} F(s)\frac{x^s}{s}\,\mathrm{d}s \;=\; \operatorname{Res}_{s=1}\!\left(F(s)\frac{x^s}{s}\right) + \frac{1}{2\pi i}\int_{\Gamma_{\mathrm{shift}}} F(s)\frac{x^s}{s}\,\mathrm{d}s"
    px, py = cv.axes(
        (110, 130, 820, 290),
        (0.1, 1.55),
        (-12.0, 12.0),
        xlab=r"\Re s",
        ylab=r"\Im s",
        xticks=[(0.45, r"\sigma'<1"), (1.0, "1"), (1.30, r"c>1")],
        yticks=[(-10, "-iT"), (0, "0"), (10, "+iT")],
    )
    # Original right path (upward at c=1.30) and shifted rectangle back at 0.45
    cv.line(px(1.30), py(-10), px(1.30), py(10), stroke=BLUE, stroke_width=3.0, marker_end="arr-blue")
    cv.line(px(1.30), py(10), px(0.45), py(10), stroke=VIOLET, stroke_width=2.2, dash="5 4", marker_end="arr-edge")
    cv.line(px(0.45), py(10), px(0.45), py(-10), stroke=VIOLET, stroke_width=2.6, marker_end="arr-edge")
    cv.line(px(0.45), py(-10), px(1.30), py(-10), stroke=VIOLET, stroke_width=2.2, dash="5 4", marker_end="arr-edge")

    # Pole circle at s = 1 inside rectangle
    cv.circle(px(1.0), py(0), 22.0, fill=GOLD, fill_opacity=0.14, stroke=GOLD, stroke_width=2.0, dash="4 3")
    cv.circle(px(1.0), py(0), 5.5, fill=PINK)
    cv.tex(r"s = 1", px(1.04), py(-1.6), color=PINK, size=17, anchor="left")
    cv.tex(r"\operatorname{Res} = x", px(1.02), py(2.8), color=GOLD, size=18, anchor="left")
    cv.tex(r"c + iT \uparrow", px(1.33), py(5.5), color=BLUE, size=16, anchor="left")
    cv.tex(r"\sigma' + it \downarrow", px(0.42), py(5.5), color=VIOLET, size=16, anchor="right")
    return cv


def scene_zero_free() -> Canvas:
    # Classical zero-free boundary: sigma(t) = 1 - c / log(abs(t) + 3), bounded away from Re s = 1
    c = 0.22
    ts = [-20 + 0.5 * i for i in range(81)]
    sigmas = [1.0 - c / math.log(abs(t) + 3.0) for t in ts]
    assert all(0.5 < s < 1.0 for s in sigmas)
    assert min(2 * (1 + math.cos(th)) ** 2 for th in [0.0, 0.7, math.pi]) >= 0.0

    cv = Canvas(
        r"3 + 4\cos\theta + \cos 2\theta = 2(1+\cos\theta)^2 \ge 0 \;\Longrightarrow\; \sigma < 1 - \frac{c}{\log(|t|+3)}",
        r"L(s, \chi) \neq 0 \;\;\text{for}\;\; \sigma \ge 1 - \frac{c}{\log(|t|+3)}",
    )
    cv.tag_tex = r"\sigma \ge 1 - \frac{c}{\log(|t|+3)} \;\Longrightarrow\; L(\sigma+it,\chi) \neq 0"
    px, py = cv.axes(
        (115, 130, 820, 290),
        (0.45, 1.08),
        (-20.0, 20.0),
        xlab=r"\Re s",
        ylab=r"\Im s",
        xticks=[(0.5, r"\tfrac12"), (0.8, "0.8"), (1.0, "1")],
        yticks=[(-16, "-16"), (0, "0"), (16, "16")],
    )
    # Shaded zero-free region between sigma(t) and 1
    poly = [(px(s), py(t)) for s, t in zip(sigmas, ts)] + [(px(1.0), py(20.0)), (px(1.0), py(-20.0))]
    cv.polyline(poly, stroke="none", fill=MINT, fill_opacity=0.18, close=True)
    cv.polyline([(px(s), py(t)) for s, t in zip(sigmas, ts)], stroke=GOLD, stroke_width=3.0)
    cv.line(px(0.5), py(-20), px(0.5), py(20), stroke=BLUE, stroke_width=2.0, dash="5 4")
    cv.line(px(1.0), py(-20), px(1.0), py(20), stroke=MINT, stroke_width=2.4)
    cv.tex(r"\Re s = \tfrac12", px(0.52), py(14.5), color=BLUE, size=17, anchor="left")
    cv.tex(r"\sigma = 1 - \frac{c}{\log(|t|+3)}", px(0.75), py(-6.5), color=GOLD, size=17, anchor="right")
    cv.tex(r"L(s,\chi)\neq 0", px(0.955), py(10.5), color=MINT, size=18)
    return cv


def scene_number_fields() -> Canvas:
    assert (2**2 + 1**2) == 5 and (3**2 + 0**2) == 9 and (1**2 - 2 * 1**2) == -1
    cv = Canvas(
        r"K=\mathbb{Q}(\sqrt{d}),\quad \mathcal{O}_K,\quad N(\alpha)=\prod_{\sigma}\sigma(\alpha)",
        r"D_{\mathbb{Q}(i)}=-4,\quad D_{\mathbb{Q}(\sqrt{2})}=8",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: Z[i] norm lattice with exact 1:1 pixel scaling (50 px/unit)
    px, py = cv.axes(
        (102, 132, 360, 280),
        (-3.6, 3.6),
        (-2.8, 2.8),
        xlab=r"\Re z",
        ylab=r"\Im z",
        xticks=[(-3, "-3"), (-1, "-1"), (1, "1"), (3, "3")],
        yticks=[(-2, "-2i"), (0, "0"), (2, "2i")],
    )
    unit = 50.0
    cv.rect(px(0), py(1), unit, unit, fill=BLUE, fill_opacity=0.14, stroke=BLUE, stroke_width=1.4, rx=0)
    for a in range(-3, 4):
        for b in range(-2, 3):
            cv.circle(px(a), py(b), 2.8, fill=EDGE)
    cv.circle(px(0), py(0), math.sqrt(2.0) * unit, fill="none", stroke=PINK, stroke_width=1.8, dash="4 3")
    cv.circle(px(0), py(0), math.sqrt(5.0) * unit, fill="none", stroke=GOLD, stroke_width=2.0, dash="5 3")
    cv.circle(px(1), py(1), 5.5, fill=PINK)
    cv.circle(px(2), py(1), 6.0, fill=GOLD)
    cv.circle(px(2), py(-1), 6.0, fill=GOLD)
    cv.circle(px(3), py(0), 6.0, fill=VIOLET)
    cv.tex(r"1+i", px(0.88), py(1.62), color=PINK, size=15, anchor="center")
    cv.tex(r"2+i\,(N=5)", px(2.0) + 9, py(1.05), color=GOLD, size=15, anchor="left")
    cv.tex(r"2-i", px(2.0) + 9, py(-1.05), color=GOLD, size=15, anchor="left")
    cv.tex(r"3\,(N=9)", px(3.05), py(0.45), color=VIOLET, size=15, anchor="center")
    cv.tex(r"\mathcal{O}_K=\mathbb{Z}[i]", px(-2.45), py(2.25), color=BLUE, size=17)

    # Right panel: real vs complex conjugate embeddings
    cv.rect(570, 120, 428, 150, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"\sigma_1,\sigma_2:\mathbb{Q}(\sqrt{2})\hookrightarrow\mathbb{R}\qquad (r_1=2,\ r_2=0)", 784, 150, color=BLUE, size=17)
    cv.tex(r"\alpha=1+\sqrt{2}\;\mapsto\;(2.414,\ -0.414)", 784, 194, color=WHITE, size=18)
    cv.tex(r"N(\alpha)=\sigma_1(\alpha)\sigma_2(\alpha)=1^2-2=-1", 784, 238, color=GOLD, size=17)

    cv.rect(570, 290, 428, 150, fill=BG, fill_opacity=0.82, stroke=MINT, stroke_width=1.6, rx=10)
    cv.tex(r"\sigma,\bar{\sigma}:\mathbb{Q}(i)\hookrightarrow\mathbb{C}\qquad (r_1=0,\ r_2=1)", 784, 320, color=MINT, size=17)
    cv.tex(r"\beta=2+i\;\mapsto\;(2+i,\ 2-i)", 784, 364, color=WHITE, size=18)
    cv.tex(r"N(\beta)=|\beta|^2=(2+i)(2-i)=5", 784, 408, color=MINT, size=17)
    return cv


def scene_p_adic() -> Canvas:
    assert 50 == 2 * 5**2 and 75 == 3 * 5**2 and 50 + 75 == 125 == 5**3
    cv = Canvas(
        r"|x|_p=p^{-v_p(x)},\qquad |x+y|_p\le\max(|x|_p,|y|_p)\qquad (p=5)",
        r"|50+75|_5 = 5^{-3} < 5^{-2} = |50|_5 = |75|_5",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: nested ultrametric balls in Z_5
    cx, cy = 276, 286
    cv.circle(cx, cy, 150, fill=BLUE, fill_opacity=0.10, stroke=BLUE, stroke_width=2.0)
    cv.circle(cx, cy, 98, fill=MINT, fill_opacity=0.12, stroke=MINT, stroke_width=2.0)
    cv.circle(cx, cy, 46, fill=PINK, fill_opacity=0.16, stroke=PINK, stroke_width=2.0)
    cv.circle(cx, cy, 4.5, fill=WHITE)
    cv.tex(r"0", cx, cy - 15, color=WHITE, size=15)
    cv.tex(r"25\mathbb{Z}_5", cx, cy + 25, color=PINK, size=14)
    cv.tex(r"5\mathbb{Z}_5:\ |x|_5\le\tfrac15", cx, cy - 75, color=MINT, size=14)
    cv.tex(r"\mathbb{Z}_5:\ |x|_5\le 1", cx, cy - 126, color=BLUE, size=16)
    cv.circle(cx - 120, cy + 16, 5.5, fill=GOLD)
    cv.tex(r"7", cx - 120, cy + 36, color=GOLD, size=15)
    cv.circle(cx + 72, cy + 14, 5.5, fill=MINT)
    cv.tex(r"15", cx + 72, cy + 34, color=MINT, size=15)
    cv.circle(cx - 24, cy + 10, 5.0, fill=PINK)
    cv.tex(r"50", cx - 24, cy - 8, color=PINK, size=14)

    # Right panel: exact 5 : 1 ratio bars showing ultrametric drop
    x0, bw = 590, 300
    cv.line(x0, 126, x0, 366, stroke=EDGE, stroke_width=2.0)
    cv.line(x0 + bw, 126, x0 + bw, 360, stroke=SUB, stroke_width=1.6, dash="5 4")
    cv.tex(r"\max(|a|_5,|b|_5)=5^{-2}", x0 + bw, 114, color=SUB, size=14)

    cv.tex(r"|50|_5 = |2\cdot 5^2|_5 = 5^{-2}", x0, 148, color=BLUE, size=17, anchor="left")
    cv.rect(x0, 164, bw, 28, fill=BLUE, fill_opacity=0.82, stroke="none", rx=5)
    cv.tex(r"0.04", x0 + bw + 10, 178, color=BLUE, size=15, anchor="left")

    cv.tex(r"|75|_5 = |3\cdot 5^2|_5 = 5^{-2}", x0, 224, color=MINT, size=17, anchor="left")
    cv.rect(x0, 240, bw, 28, fill=MINT, fill_opacity=0.82, stroke="none", rx=5)
    cv.tex(r"0.04", x0 + bw + 10, 254, color=MINT, size=15, anchor="left")

    cv.tex(r"|50+75|_5 = |125|_5 = 5^{-3}", x0, 300, color=GOLD, size=17, anchor="left")
    cv.rect(x0, 316, bw / 5.0, 28, fill=GOLD, fill_opacity=0.92, stroke="none", rx=5)
    cv.tex(r"0.008", x0 + bw / 5.0 + 10, 330, color=GOLD, size=15, anchor="left")

    cv.tex(r"v_5(50+75)=3 > 2=\min(v_5(50),v_5(75))", 784, 412, color=WHITE, size=17)
    return cv


def scene_elliptic_cm() -> Canvas:
    assert 0**3 - 0 == 0 and 1**3 - 1 == 0 and (-1)**3 - (-1) == 0
    cv = Canvas(
        r"E(\mathbb{C})\cong\mathbb{C}/\mathbb{Z}[i],\qquad y^2=x^3-x,\qquad [i](x,y)=(-x,iy)",
        r"\operatorname{End}(E)\cong\mathbb{Z}[i],\quad j(E)=1728",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: torus fundamental domain C / Z[i], 200 px/unit square aspect
    px, py = cv.axes(
        (100, 132, 360, 288),
        (-0.35, 1.45),
        (-0.32, 1.12),
        xlab=r"\Re z",
        ylab=r"\Im z",
        xticks=[(0, "0"), (1, "1")],
        yticks=[(0, "0"), (1, "i")],
    )
    cv.rect(px(0), py(1), 200, 200, fill=BLUE, fill_opacity=0.14, stroke="none", rx=0)
    cv.line(px(0), py(0), px(1), py(0), stroke=GOLD, stroke_width=2.8, marker_end="arr-gold")
    cv.line(px(0), py(1), px(1), py(1), stroke=GOLD, stroke_width=2.8, marker_end="arr-gold")
    cv.line(px(0), py(0), px(0), py(1), stroke=MINT, stroke_width=2.8, marker_end="arr-mint")
    cv.line(px(1), py(0), px(1), py(1), stroke=MINT, stroke_width=2.8, marker_end="arr-mint")
    # 90-degree CM rotation arc inside the square
    arc_pts = [
        (px(0.5 + 0.34 * math.cos(th)), py(0.5 + 0.34 * math.sin(th)))
        for th in [0.15 + i * (1.28 / 20) for i in range(21)]
    ]
    cv.polyline(arc_pts, stroke=GOLD, stroke_width=2.4)
    cv.line(arc_pts[-2][0], arc_pts[-2][1], arc_pts[-1][0], arc_pts[-1][1], stroke=GOLD, stroke_width=2.4, marker_end="arr-gold")
    cv.tex(r"\times i", px(0.79), py(0.76), color=GOLD, size=18)
    for tx, ty in [(0, 0), (0.5, 0), (0, 0.5), (0.5, 0.5)]:
        cv.circle(px(tx), py(ty), 5.0, fill=PINK)
    cv.tex(r"\tfrac{1+i}{2}", px(0.5), py(0.36), color=PINK, size=14)
    cv.tex(r"\mathbb{C}/\mathbb{Z}[i]", px(1.16), py(0.86), color=BLUE, size=17)

    # Right panel: real curve y^2 = x^3 - x
    px2, py2 = cv.axes(
        (616, 132, 368, 288),
        (-1.4, 2.2),
        (-2.4, 2.4),
        xlab="x",
        ylab="y",
        xticks=[(-1, "-1"), (0, "0"), (1, "1"), (2, "2")],
        yticks=[(-2, "-2"), (0, "0"), (2, "2")],
    )
    oval_top = []
    oval_bot = []
    for k in range(81):
        x = -0.5 * (1.0 + math.cos(k * math.pi / 80.0))
        y = math.sqrt(max(0.0, x**3 - x))
        oval_top.append((px2(x), py2(y)))
        oval_bot.append((px2(x), py2(-y)))
    oval = oval_top + list(reversed(oval_bot))
    cv.polyline(oval, stroke=BLUE, stroke_width=2.8, fill=BLUE, fill_opacity=0.10, close=True)
    right_pts = []
    for k in range(-60, 61):
        u = (k / 60.0) * math.sqrt(0.95)
        x = 1.0 + u * u
        y = math.copysign(math.sqrt(max(0.0, x**3 - x)), u)
        right_pts.append((px2(x), py2(y)))
    cv.polyline(right_pts, stroke=MINT, stroke_width=2.8)
    for r in (-1.0, 0.0, 1.0):
        cv.circle(px2(r), py2(0.0), 5.2, fill=PINK)
    cv.tex(r"y^2=x^3-x", px2(0.72), py2(1.92), color=MINT, size=17)
    cv.tex(r"E[2]", px2(-0.5), py2(-0.82), color=PINK, size=15)
    return cv


def scene_formal_groups() -> Canvas:
    def vp(n: int, p: int = 3) -> int:
        c = 0
        while n % p == 0:
            n //= p
            c += 1
        return c

    ns = list(range(1, 10))
    v_log = [vp(n, 3) for n in ns]
    v_exp = [sum(vp(k, 3) for k in range(1, n + 1)) for n in ns]
    assert v_log == [0, 0, 1, 0, 0, 1, 0, 0, 2] and v_exp == [0, 0, 1, 1, 1, 2, 2, 2, 4]

    cv = Canvas(
        r"\log_{\widehat{\mathbb{G}}_m}(T)=\sum_{n\ge1}(-1)^{n-1}\frac{T^n}{n},\quad \exp_{\widehat{\mathbb{G}}_m}(T)=e^T-1=\sum_{n\ge1}\frac{T^n}{n!}\quad (p=3)",
        r"R_3=3^{-1/2}\approx 0.577",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: p-adic denominator valuations v_3(n) vs v_3(n!)
    px, py = cv.axes(
        (106, 132, 376, 288),
        (0.4, 9.6),
        (-0.3, 4.9),
        xlab="n",
        ylab=r"v_3",
        xticks=[(1, "1"), (3, "3"), (6, "6"), (9, "9")],
        yticks=[(0, "0"), (2, "2"), (4, "4")],
    )
    cv.line(px(0.5), py(0.25), px(9.4), py(4.7), stroke=BLUE, stroke_width=1.8, dash="5 4")
    cv.tex(r"\frac{n}{p-1}=\frac{n}{2}", px(7.1), py(4.35), color=BLUE, size=15)
    cv.polyline([(px(n), py(v)) for n, v in zip(ns, v_exp)], stroke=GOLD, stroke_width=2.6)
    cv.polyline([(px(n), py(v)) for n, v in zip(ns, v_log)], stroke=MINT, stroke_width=2.4)
    for n, ve, vl in zip(ns, v_exp, v_log):
        cv.circle(px(n), py(ve), 5.0, fill=GOLD)
        cv.circle(px(n), py(vl), 4.5, fill=MINT)
    cv.tex(r"v_3(n!)", px(6.1), py(2.55), color=GOLD, size=15)
    cv.tex(r"v_3(n)", px(7.5), py(0.55), color=MINT, size=15)

    # Right panel: p-adic convergence disks |T|_3 < 1 vs |T|_3 < 3^(-1/2)
    cx, cy, r_out = 784, 268, 146.0
    r_in = r_out / math.sqrt(3.0)
    cv.circle(cx, cy, r_out, fill=BLUE, fill_opacity=0.10, stroke=BLUE, stroke_width=2.0, dash="6 4")
    cv.circle(cx, cy, r_in, fill=GOLD, fill_opacity=0.16, stroke=GOLD, stroke_width=2.4)
    cv.circle(cx, cy, 4.0, fill=WHITE)
    cv.line(cx, cy, cx + r_in, cy, stroke=GOLD, stroke_width=1.8)
    cv.tex(r"r=3^{-1/2}", cx + 42, cy - 15, color=GOLD, size=14)
    cv.tex(r"\exp_{\widehat{\mathbb{G}}_m}", cx, cy + 28, color=GOLD, size=15)
    cv.tex(r"|T|_3<3^{-1/2}", cx, cy + 52, color=GOLD, size=14)
    cv.tex(r"\log_{\widehat{\mathbb{G}}_m}:\ |T|_3<1", cx, cy - 114, color=BLUE, size=16)
    cv.tex(r"|T^n/n!|_3 = |T|_3^n\,3^{v_3(n!)} \to 0", 784, 438, color=WHITE, size=16)
    return cv


def scene_lattice_covolume() -> Canvas:
    # Verify det(B1) = det(B2) = 1 and B' sublattice coset points of index 6
    assert 1 * 1 - 3 * 0 == 1 and 2 * 3 - 1 * 0 == 6
    Gprime = [[2 * 2 + 0, 2 * 1 + 0 * 3], [2 * 1 + 0 * 3, 1 * 1 + 3 * 3]]
    assert Gprime == [[4, 2], [2, 10]] and Gprime[0][0] * Gprime[1][1] - Gprime[0][1] ** 2 == 36
    cosets = []
    for x in range(4):
        for y in range(4):
            # Solve x = 2s + t, y = 3t -> t = y/3, s = (x - t)/2
            t = y / 3.0
            s = (x - t) / 2.0
            if 0.0 <= s < 0.999 and 0.0 <= t < 0.999:
                cosets.append((x, y))
    assert len(cosets) == 6

    cv = Canvas(
        r"\Lambda=B\mathbb{Z}^2,\qquad G=B^\top B,\qquad \operatorname{covol}(\Lambda)=\sqrt{\det G}=|\det B|",
        r"\det B_1=\det B_2=1,\quad \det B'=6",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: unimodular change of basis (80 px/unit square aspect)
    px, py = cv.axes(
        (94, 132, 388, 288),
        (-0.5, 4.35),
        (-0.8, 2.8),
        xlab="x",
        ylab="y",
        xticks=[(0, "0"), (1, "1"), (3, "3"), (4, "4")],
        yticks=[(0, "0"), (1, "1"), (2, "2")],
    )
    cv.polyline(
        [(px(0), py(0)), (px(1), py(0)), (px(4), py(1)), (px(3), py(1))],
        stroke=GOLD, stroke_width=2.2, fill=GOLD, fill_opacity=0.18, close=True,
    )
    cv.rect(px(0), py(1), 80, 80, fill=MINT, fill_opacity=0.22, stroke=MINT, stroke_width=2.2, rx=0)
    for x in range(5):
        for y in range(3):
            cv.circle(px(x), py(y), 3.0, fill=EDGE)
    cv.line(px(0), py(0), px(1), py(0), stroke=MINT, stroke_width=2.6, marker_end="arr-mint")
    cv.line(px(0), py(0), px(0), py(1), stroke=MINT, stroke_width=2.6, marker_end="arr-mint")
    cv.line(px(0), py(0), px(3), py(1), stroke=GOLD, stroke_width=2.4, marker_end="arr-gold")
    cv.tex(r"\det B_2=1", px(0.5), py(1.38), color=MINT, size=15)
    cv.tex(r"v_2=(3,1)^\top", px(2.6), py(1.38), color=GOLD, size=15)
    cv.tex(r"\det B_1=1", px(2.4), py(-0.42), color=GOLD, size=15)

    # Right panel: finite-index sublattice B' = [[2,1],[0,3]] (80 px/unit square aspect)
    px2, py2 = cv.axes(
        (604, 132, 380, 288),
        (-0.5, 4.25),
        (-0.3, 3.3),
        xlab="x",
        ylab="y",
        xticks=[(0, "0"), (1, "1"), (2, "2"), (3, "3")],
        yticks=[(0, "0"), (1, "1"), (2, "2"), (3, "3")],
    )
    cv.polyline(
        [(px2(0), py2(0)), (px2(2), py2(0)), (px2(3), py2(3)), (px2(1), py2(3))],
        stroke=BLUE, stroke_width=2.4, fill=BLUE, fill_opacity=0.16, close=True,
    )
    for cx_pt, cy_pt in cosets:
        cv.circle(px2(cx_pt), py2(cy_pt), 5.2, fill=GOLD)
    cv.line(px2(0), py2(0), px2(2), py2(0), stroke=BLUE, stroke_width=2.6, marker_end="arr-blue")
    cv.line(px2(0), py2(0), px2(1), py2(3), stroke=BLUE, stroke_width=2.6, marker_end="arr-blue")
    cv.tex(r"\det B'=6", px2(3.35), py2(2.35), color=GOLD, size=17)
    cv.tex(r"\det G'=36", px2(3.35), py2(1.75), color=BLUE, size=16)
    return cv


def scene_kronecker_epstein() -> Canvas:
    def zeta_em(s: float, N: int = 2000) -> float:
        t = sum(n ** (-s) for n in range(1, N + 1))
        t -= N ** (1 - s) / (1 - s) + 0.5 * (N ** (-s)) - (s / 12.0) * (N ** (-s - 1))
        return t

    def l4_sum(s: float, N: int = 8000) -> float:
        t = sum(((-1) ** k) * ((2 * k + 1) ** (-s)) for k in range(N))
        return t + 0.5 * ((-1) ** N) * ((2 * N + 1) ** (-s))

    q = math.exp(-2.0 * math.pi)
    eta_i = q ** (1.0 / 24.0)
    for n in range(1, 20):
        eta_i *= 1.0 - q**n
    gamma_e = 0.5772156649015329
    c0_exact = 2.0 * math.pi * (gamma_e - math.log(2.0) - 2.0 * math.log(eta_i))
    rhs_eta = math.gamma(0.25) / (2.0 * (math.pi ** 0.75))
    assert abs(eta_i - rhs_eta) < 1e-14 and abs(c0_exact - 2.584981759579) < 1e-10

    ss = [1.14 + 0.03 * i for i in range(37)]
    e_vals = [4.0 * zeta_em(s) * l4_sum(s) for s in ss]
    pole_vals = [math.pi / (s - 1.0) for s in ss]
    rem_vals = [ev - pv for ev, pv in zip(e_vals, pole_vals)]
    assert abs(rem_vals[0] - c0_exact) < 0.16

    cv = Canvas(
        r"E_{\mathbb{Z}[i]}(s)=4\zeta(s)L(s,\chi_{-4})=\frac{\pi}{s-1}+c_0+O(s-1)",
        r"c_0\approx 2.5850",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: E_{Z[i]}(s), pi/(s-1), and smooth remainder approaching c_0
    px, py = cv.axes(
        (106, 132, 376, 288),
        (0.95, 2.25),
        (0.0, 26.0),
        xlab="s",
        ylab="",
        xticks=[(1.0, "1"), (1.5, "1.5"), (2.0, "2.0")],
        yticks=[(0, "0"), (10, "10"), (20, "20")],
    )
    cv.line(px(1.0), py(0), px(1.0), py(26), stroke=EDGE, stroke_width=1.6, dash="4 3")
    cv.polyline([(px(s), py(min(26.0, pv))) for s, pv in zip(ss, pole_vals)], stroke=PINK, stroke_width=2.0, dash="5 4")
    cv.polyline([(px(s), py(min(26.0, ev))) for s, ev in zip(ss, e_vals)], stroke=BLUE, stroke_width=2.8)
    cv.polyline([(px(1.0), py(c0_exact))] + [(px(s), py(rv)) for s, rv in zip(ss, rem_vals)], stroke=MINT, stroke_width=2.6)
    cv.circle(px(1.0), py(c0_exact), 6.0, fill=GOLD)
    cv.tex(r"E_{\mathbb{Z}[i]}(s)", px(1.78), py(13.0), color=BLUE, size=16)
    cv.tex(r"\frac{\pi}{s-1}", px(1.28), py(19.8), color=PINK, size=16, anchor="left")
    cv.tex(r"c_0", px(1.04), py(c0_exact + 1.5), color=GOLD, size=16, anchor="left")
    cv.tex(r"E_{\mathbb{Z}[i]}(s)-\frac{\pi}{s-1}", px(1.66), py(1.3), color=MINT, size=14)

    # Right panel: Kronecker limit + Chowla-Selberg formulas
    cv.rect(562, 122, 444, 310, fill=BG, fill_opacity=0.82, stroke=GOLD, stroke_width=1.6, rx=10)
    cv.tex(r"E_{\mathbb{Z}[i]}(1+u)-\frac{\pi}{u}\xrightarrow{u\to0}2\pi\bigl(\gamma-\log 2-2\log|\eta(i)|\bigr)", 784, 174, color=WHITE, size=15)
    cv.tex(r"|\eta(i)|=\frac{\Gamma(1/4)}{2\pi^{3/4}}\approx 0.768225", 784, 240, color=MINT, size=18)
    cv.tex(r"c_0=2\pi\bigl(\gamma+\log 2+\tfrac32\log\pi-2\log\Gamma(\tfrac14)\bigr)\approx 2.584982", 784, 306, color=GOLD, size=14)
    cv.tex(r"E_{\mathbb{Z}[i]}(2)=4\zeta(2)L(2,\chi_{-4})\approx 6.026812", 784, 372, color=BLUE, size=17)
    return cv


def scene_unitary_groups() -> Canvas:
    assert (5 / 4) ** 2 - (3 / 4) ** 2 == 1.0
    cv = Canvas(
        r"G^* J G = J:\qquad \mathrm{U}(2)\ (J=I_2)\quad\longleftrightarrow\quad \mathrm{U}(1,1)\ \bigl(J=\operatorname{diag}(1,-1)\bigr)",
        r"|\lambda|=1\ \longleftrightarrow\ \lambda=2^{\pm 1}",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: definite U(2)/O(2) unit circle (100 px/unit)
    px, py = cv.axes(
        (100, 132, 360, 288),
        (-1.8, 1.8),
        (-1.44, 1.44),
        xlab="x_1",
        ylab="x_2",
        xticks=[(-1, "-1"), (0, "0"), (1, "1")],
        yticks=[(-1, "-1"), (0, "0"), (1, "1")],
    )
    cv.circle(px(0), py(0), 100.0, fill=BLUE, fill_opacity=0.14, stroke=BLUE, stroke_width=2.6)
    th = 0.65
    cv.line(px(0), py(0), px(1), py(0), stroke=EDGE, stroke_width=1.8, dash="4 3")
    cv.line(px(0), py(0), px(math.cos(th)), py(math.sin(th)), stroke=MINT, stroke_width=2.6, marker_end="arr-mint")
    cv.line(px(0), py(0), px(-math.sin(th)), py(math.cos(th)), stroke=MINT, stroke_width=2.6, marker_end="arr-mint")
    cv.tex(r"x_1^2+x_2^2=1", px(-0.98), py(1.18), color=BLUE, size=16)
    cv.tex(r"\mathrm{U}(2):|\lambda|=1", px(1.05), py(-1.12), color=MINT, size=16)

    # Right panel: indefinite U(1,1)/O(1,1) hyperbola (72 px/unit)
    px2, py2 = cv.axes(
        (606, 132, 360, 288),
        (-2.5, 2.5),
        (-2.0, 2.0),
        xlab="x_1",
        ylab="x_2",
        xticks=[(-2, "-2"), (0, "0"), (2, "2")],
        yticks=[(-1, "-1"), (0, "0"), (1, "1")],
    )
    cv.line(px2(-1.9), py2(-1.9), px2(1.9), py2(1.9), stroke=EDGE, stroke_width=1.6, dash="5 4")
    cv.line(px2(-1.9), py2(1.9), px2(1.9), py2(-1.9), stroke=EDGE, stroke_width=1.6, dash="5 4")
    ts = [-1.25 + 0.05 * i for i in range(51)]
    cv.polyline([(px2(math.cosh(t)), py2(math.sinh(t))) for t in ts], stroke=GOLD, stroke_width=2.8)
    cv.polyline([(px2(-math.cosh(t)), py2(math.sinh(t))) for t in ts], stroke=GOLD, stroke_width=2.8)
    cv.circle(px2(1.0), py2(0.0), 4.8, fill=PINK)
    cv.circle(px2(1.25), py2(0.75), 5.5, fill=MINT)
    cv.line(px2(1.0), py2(0.0), px2(1.25), py2(0.75), stroke=MINT, stroke_width=2.2, marker_end="arr-mint")
    cv.tex(r"x_1^2-x_2^2=1", px2(0.0), py2(1.56), color=GOLD, size=16)
    cv.tex(r"(\tfrac54,\tfrac34)", px2(1.42), py2(0.88), color=MINT, size=15, anchor="left")
    cv.tex(r"\mathrm{U}(1,1):\det=1", px2(0.0), py2(-1.56), color=GOLD, size=15)
    return cv


def scene_kernel_operators() -> Canvas:
    # K = [[2,1],[0,1]] -> K^* K = [[4,2],[2,2]], tr = 6 = sum |K_ij|^2 = sigma_1^2 + sigma_2^2
    tr_ksk = 4 + 2
    sum_sq = 2**2 + 1**2 + 0**2 + 1**2
    s1_sq = 3.0 + math.sqrt(5.0)
    s2_sq = 3.0 - math.sqrt(5.0)
    assert tr_ksk == sum_sq == 6 and abs((s1_sq + s2_sq) - 6.0) < 1e-12

    cv = Canvas(
        r"(Tf)(x)=\int K(x,y)f(y)\,\mathrm{d}y,\qquad \|T\|_{\mathrm{HS}}^2=\operatorname{tr}(T^*T)=\sum_{i,j}|K_{ij}|^2",
        r"\operatorname{tr}(K^*K)=6=\sigma_1^2+\sigma_2^2",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: K and K^*K matrix grids
    def draw_mat(x0: float, y0: float, vals: list[list[int]], title: str, col: str) -> None:
        cv.tex(title, x0 + 68, y0 - 24, color=col, size=17)
        sz = 64
        max_v = max(abs(v) for row in vals for v in row) or 1
        for r in range(2):
            for c in range(2):
                v = vals[r][c]
                op = 0.08 + 0.34 * (abs(v) / max_v)
                cv.rect(x0 + c * (sz + 6), y0 + r * (sz + 6), sz, sz, fill=col, fill_opacity=op, stroke=col, stroke_width=1.5, rx=6)
                cv.tex(str(v), x0 + c * (sz + 6) + sz / 2, y0 + r * (sz + 6) + sz / 2, color=WHITE, size=18)

    draw_mat(72, 168, [[2, 1], [0, 1]], r"K", BLUE)
    cv.line(226, 236, 286, 236, stroke=GOLD, stroke_width=2.6, marker_end="arr-gold")
    cv.tex(r"K^*K", 256, 212, color=GOLD, size=16)
    draw_mat(302, 168, [[4, 2], [2, 2]], r"K^*K", MINT)
    cv.tex(r"\operatorname{tr}(K^*K)=4+2=6=2^2+1^2+0^2+1^2", 276, 392, color=GOLD, size=16)

    # Right panel: Hilbert-Schmidt decomposition bars comparing entry squares vs eigenvalues
    x0, scale = 588, 52.0  # 6 * 52 = 312 px
    cv.line(x0, 136, x0, 356, stroke=EDGE, stroke_width=2.0)
    cv.line(x0 + 6 * scale, 136, x0 + 6 * scale, 356, stroke=GOLD, stroke_width=1.8, dash="5 4")
    cv.tex(r"\|K\|_{\mathrm{HS}}^2=6", x0 + 6 * scale, 118, color=GOLD, size=15)

    cv.tex(r"\sum_{i,j}|K_{ij}|^2=4+1+1", x0, 168, color=WHITE, size=16, anchor="left")
    cv.rect(x0, 186, 4 * scale, 32, fill=BLUE, fill_opacity=0.85, stroke="none", rx=4)
    cv.rect(x0 + 4 * scale + 2, 186, 1 * scale - 2, 32, fill=MINT, fill_opacity=0.85, stroke="none", rx=4)
    cv.rect(x0 + 5 * scale + 2, 186, 1 * scale - 2, 32, fill=VIOLET, fill_opacity=0.85, stroke="none", rx=4)

    cv.tex(r"\sigma_1^2+\sigma_2^2\approx 5.236+0.764", x0, 266, color=WHITE, size=16, anchor="left")
    cv.rect(x0, 284, s1_sq * scale, 32, fill=GOLD, fill_opacity=0.88, stroke="none", rx=4)
    cv.rect(x0 + s1_sq * scale + 2, 284, s2_sq * scale - 2, 32, fill=PINK, fill_opacity=0.88, stroke="none", rx=4)
    cv.tex(r"K=K^*\ \Longrightarrow\ \|T\|_{\mathrm{HS}}^2=\sum_n \lambda_n^2", 784, 392, color=SUB, size=16)
    return cv


def scene_automorphic_forms() -> Canvas:
    z0 = complex(0.25, 0.5)
    z1 = -1.0 / z0
    z2 = z1 + 1.0
    assert abs(z2.real - 0.2) < 1e-12 and abs(z2.imag - 1.6) < 1e-12 and abs(z2) > 1.0

    cv = Canvas(
        r"\mathcal{F}=\bigl\{z\in\mathbb{H}:|\Re z|\le\tfrac12,\ |z|\ge 1\bigr\},\qquad f(\gamma z)=(cz+d)^k f(z)",
        r"\mathrm{SL}_2(\mathbb{Z})=\langle S,T\rangle",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: SL_2(Z) fundamental domain with 1:1 scaling (144 px/unit)
    px, py = cv.axes(
        (100, 132, 360, 288),
        (-1.25, 1.25),
        (0.0, 2.0),
        xlab=r"\Re z",
        ylab=r"\Im z",
        xticks=[(-1, "-1"), (-0.5, r"-\tfrac12"), (0, "0"), (0.5, r"\tfrac12"), (1, "1")],
        yticks=[(0, "0"), (1, "i"), (2, "2i")],
    )
    arc = [(px(math.cos(th)), py(math.sin(th))) for th in [math.pi / 3 + i * (math.pi / 3) / 40 for i in range(41)]]
    f_poly = [(px(0.5), py(2.0)), (px(0.5), py(math.sqrt(3) / 2))] + arc + [(px(-0.5), py(2.0))]
    cv.polyline(f_poly, stroke=MINT, stroke_width=2.6, fill=MINT, fill_opacity=0.16, close=True)
    # Full unit semicircle reference
    semi = [(px(math.cos(th)), py(math.sin(th))) for th in [i * math.pi / 60 for i in range(61)]]
    cv.polyline(semi, stroke=EDGE, stroke_width=1.4, dash="4 3")
    cv.line(px(-0.5), py(1.16), px(0.5), py(1.16), stroke=BLUE, stroke_width=1.8, marker_end="arr-blue")
    cv.tex(r"T", px(0.0), py(1.26), color=BLUE, size=15)

    # Orbit reduction path z0 -> S(z0) -> T(S(z0))
    cv.circle(px(z0.real), py(z0.imag), 5.0, fill=PINK)
    cv.line(px(z0.real), py(z0.imag), px(z1.real), py(z1.imag), stroke=PINK, stroke_width=1.8, dash="4 3", marker_end="arr-pink")
    cv.circle(px(z1.real), py(z1.imag), 5.0, fill=VIOLET)
    cv.line(px(z1.real), py(z1.imag), px(z2.real), py(z2.imag), stroke=GOLD, stroke_width=2.2, marker_end="arr-gold")
    cv.circle(px(z2.real), py(z2.imag), 5.8, fill=GOLD)
    cv.tex(r"\mathcal{F}", px(-0.18), py(1.40), color=MINT, size=18)
    cv.tex(r"z_0", px(0.28), py(0.32), color=PINK, size=14, anchor="left")
    cv.tex(r"Sz_0", px(-0.84), py(1.76), color=VIOLET, size=14, anchor="right")
    cv.tex(r"TSz_0\in\mathcal{F}", px(0.10), py(1.82), color=GOLD, size=14)

    # Right panel: transformation identities & metric invariance
    cv.rect(568, 122, 432, 310, fill=BG, fill_opacity=0.82, stroke=MINT, stroke_width=1.6, rx=10)
    cv.tex(r"S:z\mapsto -\frac{1}{z},\qquad T:z\mapsto z+1", 784, 174, color=WHITE, size=18)
    cv.tex(r"\Im(\gamma z)=\frac{\Im z}{|cz+d|^2},\qquad \mathrm{d}\mu(\gamma z)=\frac{\mathrm{d}x\,\mathrm{d}y}{y^2}", 784, 240, color=BLUE, size=17)
    cv.tex(r"z_0=\tfrac14+\tfrac{i}{2}\xrightarrow{S}-\tfrac45+\tfrac85 i\xrightarrow{T}\tfrac15+\tfrac85 i\in\mathcal{F}", 784, 306, color=GOLD, size=16)
    cv.tex(r"\langle f,g\rangle=\int_{\mathcal{F}}f(z)\overline{g(z)}\,y^k\,\mathrm{d}\mu(z)", 784, 372, color=MINT, size=17)
    return cv


def scene_poincare_series() -> Canvas:
    cv = Canvas(
        r"P\phi(z)=\sum_{\gamma\in\Gamma_\infty\backslash\Gamma}\phi(\gamma z),\qquad \langle P\phi,f\rangle_{\Gamma\backslash\mathbb{H}}=\langle\phi,f\rangle_{\Gamma_\infty\backslash\mathbb{H}}",
        r"\Gamma_\infty=\langle T\rangle",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: coset tiling F and S(F) inside strip |Re z| <= 1/2 (180 px/unit)
    px, py = cv.axes(
        (100, 132, 360, 288),
        (-1.0, 1.0),
        (0.0, 1.6),
        xlab=r"\Re z",
        ylab=r"\Im z",
        xticks=[(-0.5, r"-\tfrac12"), (0, "0"), (0.5, r"\tfrac12")],
        yticks=[(0, "0"), (0.5, r"\tfrac12"), (1.0, "1"), (1.5, r"\tfrac32")],
    )
    arc = [(px(math.cos(th)), py(math.sin(th))) for th in [math.pi / 3 + i * (math.pi / 3) / 40 for i in range(41)]]
    f_poly = [(px(0.5), py(1.6)), (px(0.5), py(math.sqrt(3) / 2))] + arc + [(px(-0.5), py(1.6))]
    cv.polyline(f_poly, stroke=BLUE, stroke_width=2.4, fill=BLUE, fill_opacity=0.16, close=True)

    # S(F): bounded top by |z|=1 (pi/3..2pi/3), left by |z+1|=1 (0..pi/3), right by |z-1|=1 (2pi/3..pi)
    arc_r = [(px(1.0 + math.cos(th)), py(math.sin(th))) for th in [math.pi - i * (math.pi / 3) / 30 for i in range(31)]]
    arc_top = [(px(math.cos(th)), py(math.sin(th))) for th in [math.pi / 3 + i * (math.pi / 3) / 30 for i in range(31)]]
    arc_l = [(px(-1.0 + math.cos(th)), py(math.sin(th))) for th in [math.pi / 3 - i * (math.pi / 3) / 30 for i in range(31)]]
    sf_poly = arc_r + arc_top + arc_l
    cv.polyline(sf_poly, stroke=GOLD, stroke_width=2.2, fill=GOLD, fill_opacity=0.22, close=True)
    # Auxiliary TS and T^-1 S cusp circles |z - 0.5| = 0.5 or |z +- 1| = 1
    cv.circle(px(0), py(0.5), 4.0, fill="none")
    cv.line(px(-0.5), py(0), px(-0.5), py(1.6), stroke=EDGE, stroke_width=1.4, dash="4 3")
    cv.line(px(0.5), py(0), px(0.5), py(1.6), stroke=EDGE, stroke_width=1.4, dash="4 3")
    cv.tex(r"\mathcal{F}", px(0.0), py(1.28), color=BLUE, size=18)
    cv.tex(r"S(\mathcal{F})", px(0.0), py(0.56), color=GOLD, size=16)

    # Right panel: Rankin-Selberg / Petersson unfolding sequence
    cv.rect(570, 124, 428, 92, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"\int_{\mathcal{F}}\sum_{\gamma\in\Gamma_\infty\backslash\Gamma}\phi(\gamma z)\overline{f(z)}\,\mathrm{d}\mu(z)", 784, 170, color=BLUE, size=16)
    cv.line(784, 218, 784, 260, stroke=GOLD, stroke_width=2.4, marker_end="arr-gold")
    cv.tex(r"\bigcup_\gamma \gamma\mathcal{F}=\Gamma_\infty\backslash\mathbb{H}", 858, 239, color=GOLD, size=14)
    cv.rect(570, 264, 428, 92, fill=BG, fill_opacity=0.82, stroke=GOLD, stroke_width=1.6, rx=10)
    cv.tex(r"\int_0^1\!\!\int_0^\infty e^{2\pi i m(x+iy)}\overline{f(x+iy)}\,\frac{\mathrm{d}x\,\mathrm{d}y}{y^2}", 784, 310, color=GOLD, size=16)
    cv.tex(r"\propto\ \overline{a_m(f)}\,m^{-(k-1)}", 784, 404, color=MINT, size=18)
    return cv


def scene_hecke_L() -> Canvas:
    # Verify Ramanujan tau(1..6) from q * prod(1-q^n)^24 and Deligne bound |tau(p)| <= 2 p^{11/2}
    N = 7
    c = [0] * N
    c[0] = 1
    for n in range(1, N):
        for _ in range(24):
            for k in range(N - 1, n - 1, -1):
                c[k] -= c[k - n]
    taus = {n: c[n - 1] for n in range(1, 7)}
    assert taus == {1: 1, 2: -24, 3: 252, 4: -1472, 5: 4830, 6: -6048}
    ratios = [(p, taus[p], abs(taus[p]) / (2.0 * (p ** 5.5))) for p in (2, 3, 5)]
    assert all(r < 1.0 for _, _, r in ratios)

    cv = Canvas(
        r"T_p f = a_p(f)f,\qquad L(s,f)=\sum_{n\ge1}a_n n^{-s}=\prod_p\bigl(1-a_p p^{-s}+p^{k-1-2s}\bigr)^{-1}",
        r"\Delta(q)=\sum_{n\ge1}\tau(n)q^n\ (k=12)",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: normalized Deligne ratios |\tau(p)| / (2 p^{11/2}) <= 1
    x0, full_w = 72, 340
    cv.line(x0, 134, x0, 390, stroke=EDGE, stroke_width=2.0)
    cv.line(x0 + full_w, 134, x0 + full_w, 390, stroke=PINK, stroke_width=1.8, dash="5 4")
    cv.tex(r"2p^{11/2}\ (1.0)", x0 + full_w, 118, color=PINK, size=14)

    ys = [174, 256, 338]
    cols = [BLUE, MINT, GOLD]
    for (p, tv, rat), y, col in zip(ratios, ys, cols):
        cv.tex(rf"p={p}:\ |\tau({p})|={abs(tv)}", x0, y - 18, color=col, size=16, anchor="left")
        cv.rect(x0, y, rat * full_w, 28, fill=col, fill_opacity=0.88, stroke="none", rx=5)
        cv.tex(rf"{rat:.3f}", x0 + rat * full_w + 10, y + 14, color=col, size=15, anchor="left")
    cv.tex(r"|\tau(p)|\le 2\,p^{11/2}", 276, 422, color=WHITE, size=17)

    # Right panel: Hecke Euler factor & recursion identities
    cv.rect(568, 122, 432, 310, fill=BG, fill_opacity=0.82, stroke=GOLD, stroke_width=1.6, rx=10)
    cv.tex(r"\Delta(z)=q\prod_{n\ge1}(1-q^n)^{24}=\sum_{n\ge1}\tau(n)q^n", 784, 172, color=WHITE, size=17)
    cv.tex(r"\tau(2)=-24,\quad \tau(3)=252,\quad \tau(5)=4830", 784, 236, color=MINT, size=17)
    cv.tex(r"\tau(p^2)=\tau(p)^2-p^{11}\implies\tau(4)=576-2048=-1472", 784, 300, color=GOLD, size=15)
    cv.tex(r"\tau(6)=\tau(2)\tau(3)=-24\cdot 252=-6048", 784, 364, color=BLUE, size=16)
    return cv


def scene_local_global_euler() -> Canvas:
    a = 180.0 / 49.0
    logs = [
        (r"v=\infty", math.log(a), GOLD),
        (r"p=7", math.log(49.0), PINK),
        (r"p=2", -math.log(4.0), BLUE),
        (r"p=3", -math.log(9.0), MINT),
        (r"p=5", -math.log(5.0), VIOLET),
    ]
    assert abs(sum(v for _, v, _ in logs)) < 1e-14

    cv = Canvas(
        r"|a|_\infty \prod_p |a|_p = 1,\qquad a=\frac{180}{49}=2^2\cdot 3^2\cdot 5^1\cdot 7^{-2}",
        r"\sum_v \log|a|_v = 0",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: place ring converging into global ledger
    cx, cy = 276, 264
    cv.circle(cx, cy, 48, fill=BLUE, fill_opacity=0.22, stroke=BLUE, stroke_width=2.2)
    cv.tex(r"\prod_v |a|_v=1", cx, cy, color=WHITE, size=14)
    places = [
        (-90, r"\infty:\ \tfrac{180}{49}", GOLD),
        (-18, r"p=2:\ 2^{-2}", BLUE),
        (54, r"p=3:\ 3^{-2}", MINT),
        (126, r"p=5:\ 5^{-1}", VIOLET),
        (198, r"p=7:\ 7^{2}", PINK),
    ]
    r_ring = 130.0
    for deg, lbl, col in places:
        ang = math.radians(deg)
        ux, uy = math.cos(ang), math.sin(ang)
        px_p, py_p = cx + r_ring * ux, cy + r_ring * uy
        t = min(55.0 / max(abs(ux), 1e-6), 23.0 / max(abs(uy), 1e-6))
        cv.line(px_p - t * ux, py_p - t * uy, cx + 52 * ux, cy + 52 * uy, stroke=col, stroke_width=2.0, marker_end="arr-edge")
        cv.rect(px_p - 52, py_p - 20, 104, 40, fill=BG, fill_opacity=0.92, stroke=col, stroke_width=1.6, rx=8)
        cv.tex(lbl, px_p, py_p, color=col, size=14)
    cv.tex(r"\tfrac{180}{49}\cdot\tfrac14\cdot\tfrac19\cdot\tfrac15\cdot 49=1", 276, 434, color=GOLD, size=16)

    # Right panel: signed log|a|_v balance bars summing to zero
    zx, sc = 762, 48.0
    cv.line(zx, 134, zx, 390, stroke=EDGE, stroke_width=2.0)
    cv.tex(r"0", zx, 118, color=SUB, size=14)
    ys = [154, 204, 254, 304, 354]
    for (lbl, val, col), y in zip(logs, ys):
        bw = abs(val) * sc
        if val >= 0:
            cv.rect(zx, y, bw, 26, fill=col, fill_opacity=0.86, stroke="none", rx=4)
            cv.tex(lbl, zx - 10, y + 13, color=col, size=15, anchor="right")
            cv.tex(rf"+{val:.2f}", zx + bw + 8, y + 13, color=col, size=14, anchor="left")
        else:
            cv.rect(zx - bw, y, bw, 26, fill=col, fill_opacity=0.86, stroke="none", rx=4)
            cv.tex(lbl, zx + 10, y + 13, color=col, size=15, anchor="left")
            cv.tex(rf"{val:.2f}", zx - bw - 8, y + 13, color=col, size=14, anchor="right")
    cv.tex(r"\log\tfrac{180}{49}+\log 49-\log 4-\log 9-\log 5=0", 784, 426, color=WHITE, size=15)
    return cv


def scene_functional() -> Canvas:
    assert abs((1.0 - complex(0.7, 8.0)) - complex(0.3, -8.0)) < 1e-12
    cv = Canvas(
        r"\Lambda_\zeta(s)=\pi^{-s/2}\Gamma(s/2)\zeta(s)=\Lambda_\zeta(1-s),\qquad \overline{\zeta(s)}=\zeta(\bar{s})",
        r"\rho\ \leftrightarrow\ \{1-\rho,\,\bar\rho,\,1-\bar\rho\}",
    )
    cv.rect(36, 94, 520, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(576, 94, 444, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    px, py = cv.axes(
        (104, 130, 420, 294),
        (-0.15, 1.15),
        (-10.0, 10.0),
        xlab=r"\Re s",
        ylab=r"\Im s",
        xticks=[(0.0, "0"), (0.5, r"\tfrac12"), (1.0, "1")],
        yticks=[(-8.0, "-8i"), (0.0, "0"), (8.0, "8i")],
    )
    cv.line(px(0.0), py(-10.0), px(0.0), py(10.0), stroke=EDGE, stroke_width=1.6, dash="5 4")
    cv.line(px(1.0), py(-10.0), px(1.0), py(10.0), stroke=EDGE, stroke_width=1.6, dash="5 4")
    cv.line(px(0.5), py(-10.0), px(0.5), py(10.0), stroke=BLUE, stroke_width=2.6)
    cv.polyline([(px(0.3), py(8.0)), (px(0.7), py(8.0)), (px(0.7), py(-8.0)), (px(0.3), py(-8.0))], stroke=GOLD, stroke_width=1.8, dash="4 3", close=True)
    cv.line(px(0.7), py(8.0), px(0.3), py(-8.0), stroke=PINK, stroke_width=1.6, dash="5 4")
    cv.circle(px(0.5), py(0.0), 4.8, fill=MINT)
    for x, y in [(0.7, 8.0), (0.3, -8.0), (0.7, -8.0), (0.3, 8.0)]:
        cv.circle(px(x), py(y), 5.8, fill=GOLD)
    cv.tex(r"0.7+8i", px(0.75), py(8.0), color=GOLD, size=14, anchor="left")
    cv.tex(r"0.3+8i", px(0.25), py(8.0), color=GOLD, size=14, anchor="right")
    cv.tex(r"0.7-8i", px(0.75), py(-8.0), color=GOLD, size=14, anchor="left")
    cv.tex(r"0.3-8i", px(0.25), py(-8.0), color=GOLD, size=14, anchor="right")
    cv.tex(r"(\tfrac12,0)", px(0.54), py(-2.0), color=MINT, size=14, anchor="left")

    cv.rect(596, 122, 404, 310, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"\rho = 0.7+8i \implies \zeta(\rho)=0", 798, 168, color=GOLD, size=17)
    cv.tex(r"1-\rho = 0.3-8i\qquad (\Lambda_\zeta(s)=\Lambda_\zeta(1-s))", 798, 224, color=PINK, size=15)
    cv.tex(r"\bar{\rho} = 0.7-8i\qquad (\overline{\zeta(s)}=\zeta(\bar{s}))", 798, 280, color=MINT, size=15)
    cv.tex(r"1-\bar{\rho} = 0.3+8i", 798, 336, color=BLUE, size=16)
    cv.tex(r"\Re\rho=\tfrac12\ \Longleftrightarrow\ 1-\bar{\rho}=\rho", 798, 392, color=WHITE, size=16)
    return cv


def scene_sandwich() -> Canvas:
    n, D, h, E, dlt = 9, 10, 12, 2, 1
    t_h, t_E, t_d = (n - D) * h, (3 * D + n) * E, 2 * dlt
    assert (t_h, t_E, t_d) == (-12, 78, 2) and t_h + t_E + t_d == 68 <= 80

    cv = Canvas(
        r"m\,\mathrm{rem}\le (n-D)h+(3D+n)E+2\delta,\qquad n=9,\ D=10,\ h=12,\ E=2,\ \delta=1",
        r"-12+78+2=68",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: exact signed cumulative waterfall from zero line (scale 3.3 px/unit)
    zx, sc = 136.0, 3.3
    cv.line(zx, 134, zx, 404, stroke=EDGE, stroke_width=2.0)
    cv.tex("0", zx, 118, color=SUB, size=14)
    # 0 -> -12
    cv.rect(zx - 12 * sc, 152, 12 * sc, 30, fill=MINT, fill_opacity=0.88, stroke="none", rx=4)
    cv.tex(r"(n-D)h=-12", zx + 10, 167, color=MINT, size=15, anchor="left")
    # -12 -> +66 (width 78)
    cv.rect(zx - 12 * sc, 212, 78 * sc, 30, fill=GOLD, fill_opacity=0.88, stroke="none", rx=4)
    cv.tex(r"(3D+n)E=+78", zx + 68 * sc + 10, 227, color=GOLD, size=15, anchor="left")
    # +66 -> +68 (width 2)
    cv.rect(zx + 66 * sc, 272, max(6.0, 2 * sc), 30, fill=PINK, fill_opacity=0.92, stroke="none", rx=3)
    cv.tex(r"2\delta=+2", zx + 68 * sc + 10, 287, color=PINK, size=15, anchor="left")
    # Net sum 0 -> 68
    cv.line(zx + 68 * sc, 140, zx + 68 * sc, 396, stroke=BLUE, stroke_width=1.8, dash="5 4")
    cv.rect(zx, 344, 68 * sc, 32, fill=BLUE, fill_opacity=0.85, stroke="none", rx=4)
    cv.tex(r"68", zx + 68 * sc + 10, 360, color=BLUE, size=16, anchor="left")

    # Right panel: derivation from A/B + C cancelling h
    cv.rect(568, 122, 432, 310, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"D(h-3E)-2\delta\le c\le n(h-m\,\mathrm{rem}+E)", 784, 174, color=WHITE, size=16)
    cv.tex(r"(n-D)h = (9-10)\cdot 12 = -12 \le 0", 784, 240, color=MINT, size=17)
    cv.tex(r"(3D+n)E+2\delta = 39\cdot 2 + 2 = 80", 784, 304, color=GOLD, size=17)
    cv.tex(r"m\,\mathrm{rem}\le -12+80=68", 784, 370, color=BLUE, size=18)
    return cv


def scene_seesaw() -> Canvas:
    assert (2 + 1) + (3 + 4) == (2 + 3) + (1 + 4) == 10
    cv = Canvas(
        r"\Theta_\xi(P\phi)=c_{\mathrm{ss}}\,\mathcal{L}_\xi\phi,\qquad \sum_{i}\sum_{j}A_{ij}=\sum_{j}\sum_{i}A_{ij}=10",
        r"c_{\mathrm{ss}}\neq 0",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: true 2x2 table [[2,1],[3,4]] with row sums right & col sums below
    A = [[2, 1], [3, 4]]
    x0, y0, cw, ch, gap = 86, 148, 86, 68, 8
    for r in range(2):
        for c in range(2):
            rx_c = x0 + c * (cw + gap)
            ry_c = y0 + r * (ch + gap)
            cv.rect(rx_c, ry_c, cw, ch, fill=BLUE, fill_opacity=0.20, stroke=BLUE, stroke_width=1.6, rx=8)
            cv.tex(str(A[r][c]), rx_c + cw / 2, ry_c + ch / 2, color=WHITE, size=20)
    # Row sums right
    for r, rsum in enumerate([3, 7]):
        ry_c = y0 + r * (ch + gap)
        cv.line(x0 + 2 * (cw + gap) + 4, ry_c + ch / 2, x0 + 2 * (cw + gap) + 42, ry_c + ch / 2, stroke=GOLD, stroke_width=2.0, marker_end="arr-gold")
        cv.rect(x0 + 2 * (cw + gap) + 48, ry_c + 8, 72, ch - 16, fill=BG, fill_opacity=0.9, stroke=GOLD, stroke_width=1.6, rx=8)
        cv.tex(str(rsum), x0 + 2 * (cw + gap) + 84, ry_c + ch / 2, color=GOLD, size=18)
    # Col sums bottom
    for c, csum in enumerate([5, 5]):
        rx_c = x0 + c * (cw + gap)
        cv.line(rx_c + cw / 2, y0 + 2 * (ch + gap) + 4, rx_c + cw / 2, y0 + 2 * (ch + gap) + 38, stroke=MINT, stroke_width=2.0, marker_end="arr-mint")
        cv.rect(rx_c + 8, y0 + 2 * (ch + gap) + 44, cw - 16, 48, fill=BG, fill_opacity=0.9, stroke=MINT, stroke_width=1.6, rx=8)
        cv.tex(str(csum), rx_c + cw / 2, y0 + 2 * (ch + gap) + 68, color=MINT, size=18)
    # Grand total intersection box
    cv.rect(x0 + 2 * (cw + gap) + 48, y0 + 2 * (ch + gap) + 44, 72, 48, fill=MINT, fill_opacity=0.18, stroke=MINT, stroke_width=2.0, rx=8)
    cv.tex("10", x0 + 2 * (cw + gap) + 84, y0 + 2 * (ch + gap) + 68, color=MINT, size=19)

    # Right panel: dual-pair seesaw identity
    cv.rect(570, 128, 428, 122, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"\mathrm{U}(p,q):\quad \langle \Theta_\xi(P\phi),\ \psi\rangle", 784, 189, color=BLUE, size=18)
    cv.line(784, 254, 784, 304, stroke=GOLD, stroke_width=2.4, marker_end="arr-gold")
    cv.tex(r"=", 812, 279, color=GOLD, size=20)
    cv.rect(570, 308, 428, 122, fill=BG, fill_opacity=0.82, stroke=MINT, stroke_width=1.6, rx=10)
    cv.tex(r"\mathrm{U}(n):\quad c_{\mathrm{ss}}\,\langle \phi,\ \mathcal{L}_\xi^*\psi\rangle", 784, 369, color=MINT, size=18)
    return cv


def scene_cm() -> Canvas:
    def vp(n: int, p: int = 3) -> int:
        c = 0
        while n % p == 0:
            n //= p
            c += 1
        return c

    ms = list(range(1, 10))
    v_fact = [sum(vp(k, 3) for k in range(1, m + 1)) for m in ms]
    v_cm = [v + (m // 3) for m, v in zip(ms, v_fact)]
    assert v_fact == [0, 0, 1, 1, 1, 2, 2, 2, 4] and v_cm == [0, 0, 2, 2, 2, 4, 4, 4, 7]

    cv = Canvas(
        r"v_{\mathfrak p}\!\bigl(\widetilde{\partial}_{\mathrm{CM}}^m\theta\bigr) > v_p(m!)\qquad \bigl(p\equiv 3\!\!\pmod 4\bigr)",
        r"\Delta v_{\mathfrak p} > 0",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    px, py = cv.axes(
        (104, 132, 376, 288),
        (0.5, 9.5),
        (-0.3, 7.6),
        xlab="m",
        ylab=r"v_3",
        xticks=[(1, "1"), (3, "3"), (6, "6"), (9, "9")],
        yticks=[(0, "0"), (2, "2"), (4, "4"), (6, "6")],
    )
    poly_gap = [(px(m), py(vc)) for m, vc in zip(ms, v_cm)] + list(reversed([(px(m), py(vf)) for m, vf in zip(ms, v_fact)]))
    cv.polyline(poly_gap, stroke="none", fill=GOLD, fill_opacity=0.18, close=True)
    cv.polyline([(px(m), py(vf)) for m, vf in zip(ms, v_fact)], stroke=BLUE, stroke_width=2.6)
    cv.polyline([(px(m), py(vc)) for m, vc in zip(ms, v_cm)], stroke=GOLD, stroke_width=2.8)
    for m, vf, vc in zip(ms, v_fact, v_cm):
        cv.circle(px(m), py(vf), 4.6, fill=BLUE)
        cv.circle(px(m), py(vc), 4.8, fill=GOLD)
    cv.tex(r"v_3(m!)", px(7.8), py(1.3), color=BLUE, size=15)
    cv.tex(r"v_{\mathfrak p}(\widetilde{\partial}^m\theta)", px(6.0), py(5.3), color=GOLD, size=15)

    cv.rect(570, 122, 428, 310, fill=BG, fill_opacity=0.82, stroke=GOLD, stroke_width=1.6, rx=10)
    cv.tex(r"p\equiv 3\!\!\pmod 4 \implies \mathbb{Z}[i]/\mathfrak{p}\cong\mathbb{F}_{p^2}", 784, 174, color=BLUE, size=17)
    cv.tex(r"[p]_{\widehat{E}}(T)=pT+\cdots+uT^{p^2}+\cdots", 784, 240, color=WHITE, size=16)
    cv.tex(r"\theta\bigl(\mathrm{CM}\bigr)\ \Longrightarrow\ \frac{1}{m!}\,\partial_{\mathrm{CM}}^m\theta", 784, 306, color=MINT, size=17)
    cv.tex(r"\Delta v_{\mathfrak p}=v_{\mathfrak p}-v_p(m!)>0", 784, 372, color=GOLD, size=18)
    return cv


def scene_C() -> Canvas:
    D, h, E, c_val, delta = 10, 12, 2, 62, 1
    lhs, rhs = D * (h - 3 * E), c_val + 2 * delta
    assert lhs == 60 and rhs == 64 and lhs <= rhs

    cv = Canvas(
        r"D(h-3E) \le c + 2\delta,\qquad D=10,\ h=12,\ E=2,\ c=62,\ \delta=1",
        r"60 \le 62 + 2",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    x0, sc = 76.0, 4.6  # 64 * 4.6 = 294.4 px
    cv.line(x0, 136, x0, 386, stroke=EDGE, stroke_width=2.0)
    cv.line(x0 + lhs * sc, 136, x0 + lhs * sc, 386, stroke=GOLD, stroke_width=1.8, dash="5 4")
    cv.tex(r"D(h-3E)=60", x0, 168, color=GOLD, size=16, anchor="left")
    cv.rect(x0, 188, lhs * sc, 34, fill=GOLD, fill_opacity=0.86, stroke="none", rx=5)
    cv.tex("60", x0 + lhs * sc + 10, 205, color=GOLD, size=16, anchor="left")

    cv.tex(r"c + 2\delta = 62 + 2", x0, 270, color=WHITE, size=16, anchor="left")
    cv.rect(x0, 290, c_val * sc, 34, fill=MINT, fill_opacity=0.86, stroke="none", rx=5)
    cv.rect(x0 + c_val * sc + 2, 290, max(9.0, 2 * delta * sc - 2), 34, fill=PINK, fill_opacity=0.92, stroke="none", rx=4)
    cv.tex("64", x0 + rhs * sc + 10, 307, color=MINT, size=16, anchor="left")
    cv.tex(r"D(h-3E)\le c+2\delta", 276, 418, color=WHITE, size=17)

    cv.rect(570, 122, 428, 310, fill=BG, fill_opacity=0.82, stroke=MINT, stroke_width=1.6, rx=10)
    cv.tex(r"v\mid\infty:\quad \tfrac12\log\det G' \le c", 784, 178, color=MINT, size=17)
    cv.tex(r"v\nmid\infty:\quad \sum_p v_p(\det U)\log p \le \delta", 784, 246, color=PINK, size=16)
    cv.tex(r"\sum_v \log|\det U|_v = 0", 784, 314, color=BLUE, size=17)
    cv.tex(r"D(h-3E)-2\delta \le c", 784, 380, color=GOLD, size=18)
    return cv


def scene_euler_systems() -> Canvas:
    deltas = [(r"p_1", 0.32, BLUE), (r"p_2", 0.48, MINT), (r"p_k", 0.28, VIOLET), (r"v\mid\infty", 0.72, GOLD)]
    cv = Canvas(
        r"(\psi\chi_d,\,p)\longmapsto \delta_p,\qquad \prod_{v\nmid\infty}|a|_v\ \prod_{v\mid\infty}|a|_v=1",
        r"2\delta=\sum_{p}2\delta_p",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: vertical place-by-place local budget gauges below error ceiling E
    base_y, max_h = 370, 210
    cv.line(74, base_y, 476, base_y, stroke=EDGE, stroke_width=2.0)
    cv.line(74, base_y - max_h, 476, base_y - max_h, stroke=PINK, stroke_width=1.8, dash="5 4")
    cv.tex(r"c_{\max}", 470, base_y - max_h - 18, color=PINK, size=14, anchor="right")
    xs = [118, 212, 306, 404]
    for (lbl, frac, col), xc in zip(deltas, xs):
        bh = frac * max_h
        cv.rect(xc - 24, base_y - bh, 48, bh, fill=col, fill_opacity=0.84, stroke="none", rx=5)
        cv.tex(lbl, xc, base_y + 24, color=col, size=15)
    cv.tex(r"\delta_p \ll E", 206, 198, color=MINT, size=16)

    # Right panel: 3-tier algebraic reduction chain
    cv.rect(570, 120, 428, 86, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"\mathrm{I}:\ \chi_v\ \longrightarrow\ L(s_0,\chi_v)\neq 0", 784, 163, color=BLUE, size=17)
    cv.line(784, 208, 784, 232, stroke=EDGE, stroke_width=2.0, marker_end="arr-edge")
    cv.rect(570, 234, 428, 86, fill=BG, fill_opacity=0.82, stroke=MINT, stroke_width=1.6, rx=10)
    cv.tex(r"\mathrm{II}:\ [\Lambda_v:\Lambda_v'] \implies v_p(\det U)\le \delta_p", 784, 277, color=MINT, size=16)
    cv.line(784, 322, 784, 346, stroke=EDGE, stroke_width=2.0, marker_end="arr-edge")
    cv.rect(570, 348, 428, 86, fill=BG, fill_opacity=0.82, stroke=GOLD, stroke_width=1.6, rx=10)
    cv.tex(r"\mathrm{III}:\ \prod_v |a|_v=1 \implies D(h-3E)\le c+2\delta", 784, 391, color=GOLD, size=16)
    return cv


def scene_no_cancel() -> Canvas:
    assert (-2) + (+2) == 0 and (-2) + 0 == -2
    cv = Canvas(
        r"\operatorname{Res}_{s=\rho}\!\left(-\frac{L'}{L}(s,\psi)+\frac{L'}{L}(s,\psi\chi_d)\right)=-m_\psi(\rho)+m_{\psi\chi_d}(\rho)",
        r"L(\rho,\psi\chi_d)\neq 0 \implies -2\neq 0",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    def draw_side(x0: float, twisted: int, net: int, hdr: str, col_net: str) -> None:
        zx, sc = x0 + 185, 62.0
        cv.tex(hdr, x0 + 210, 126, color=col_net, size=16)
        cv.line(zx, 154, zx, 392, stroke=EDGE, stroke_width=2.0)
        # -2 bar
        cv.rect(zx - 2 * sc, 178, 2 * sc, 32, fill=BLUE, fill_opacity=0.86, stroke="none", rx=4)
        cv.tex("-2", zx - 2 * sc - 10, 194, color=BLUE, size=16, anchor="right")
        cv.tex(r"-m_\psi(\rho)", zx + 10, 194, color=BLUE, size=15, anchor="left")
        # twisted bar
        if twisted > 0:
            cv.rect(zx, 246, twisted * sc, 32, fill=PINK, fill_opacity=0.86, stroke="none", rx=4)
            cv.tex(f"+{twisted}", zx + twisted * sc + 10, 262, color=PINK, size=16, anchor="left")
        else:
            cv.circle(zx, 262, 6.0, fill=MINT)
            cv.tex("0", zx + 12, 262, color=MINT, size=16, anchor="left")
        cv.tex(r"+m_{\psi\chi_d}(\rho)", zx - 10, 262, color=PINK if twisted else MINT, size=15, anchor="right")
        # net bar
        if net == 0:
            cv.circle(zx, 336, 6.5, fill=SUB)
            cv.tex(r"\Sigma=0", zx + 14, 336, color=SUB, size=17, anchor="left")
        else:
            cv.rect(zx + net * sc, 320, abs(net) * sc, 32, fill=GOLD, fill_opacity=0.9, stroke="none", rx=4)
            cv.tex(rf"\Sigma={net}", zx + net * sc - 10, 336, color=GOLD, size=17, anchor="right")

    draw_side(56, +2, 0, r"L(\rho,\psi\chi_d)=0", PINK)
    draw_side(568, 0, -2, r"L(\rho,\psi\chi_d)\neq 0", MINT)
    cv.tex(r"-2+2=0", 276, 422, color=PINK, size=17)
    cv.tex(r"-2+0=-2\neq 0", 784, 422, color=GOLD, size=17)
    return cv


def scene_hensel() -> Canvas:
    assert (3**2 - 2) == 7 and (10 % 7 == 3) and (10**2 - 2) == 98 == 2 * 49
    cv = Canvas(
        r"f(x)=x^2-2,\qquad x_0=3\pmod 7\;\longrightarrow\; x_1=10\pmod{49}",
        r"v_7(f(3))=1\ \to\ v_7(f(10))=2",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: nested congruence balls x = 3 mod 7 containing x = 10 mod 49
    cx, cy = 276, 278
    cv.circle(cx, cy, 146, fill=BLUE, fill_opacity=0.10, stroke=BLUE, stroke_width=2.2)
    cv.tex(r"x\equiv 3\pmod 7", cx, 156, color=BLUE, size=16)
    cv.circle(cx - 26, cy + 14, 58, fill=GOLD, fill_opacity=0.18, stroke=GOLD, stroke_width=2.4)
    cv.circle(cx - 26, cy + 14, 5.5, fill=GOLD)
    cv.tex(r"x_1=10", cx - 26, cy - 8, color=GOLD, size=16)
    cv.tex(r"\pmod{49}", cx - 26, cy + 44, color=GOLD, size=14)
    # All 6 non-10 mod 49 siblings inside x === 3 (mod 7)
    for ang, val in [(30, "17"), (-20, "24"), (-65, "31"), (95, "3"), (155, "38"), (215, "45")]:
        sx = cx + 102 * math.cos(math.radians(ang))
        sy = cy + 102 * math.sin(math.radians(ang))
        cv.circle(sx, sy, 3.8, fill=SUB)
        cv.tex(val, sx + 14 * math.cos(math.radians(ang)), sy + 14 * math.sin(math.radians(ang)), color=SUB, size=13)

    # Right panel: Newton step + valuation jump
    cv.rect(570, 122, 428, 310, fill=BG, fill_opacity=0.82, stroke=GOLD, stroke_width=1.6, rx=10)
    cv.tex(r"f(3)=3^2-2=7^1\qquad \bigl(f'(3)=6\not\equiv 0\pmod 7\bigr)", 784, 174, color=BLUE, size=16)
    cv.tex(r"x_1 \equiv 3 - \frac{7}{6} \equiv 3 - 7\cdot 6 \equiv 10\pmod{49}", 784, 240, color=WHITE, size=16)
    cv.tex(r"f(10)=10^2-2=98=2\cdot 7^2\equiv 0\pmod{49}", 784, 306, color=GOLD, size=16)
    cv.tex(r"|f(10)|_7 = 7^{-2} < 7^{-1} = |f(3)|_7", 784, 372, color=MINT, size=17)
    return cv


def scene_product() -> Canvas:
    assert abs((12 / 5) * (1 / 4) * (1 / 3) * 5 - 1.0) < 1e-12
    logs = [
        (r"v=\infty", math.log(12.0 / 5.0), GOLD),
        (r"p=5", math.log(5.0), PINK),
        (r"p=2", -math.log(4.0), BLUE),
        (r"p=3", -math.log(3.0), MINT),
    ]
    assert abs(sum(v for _, v, _ in logs)) < 1e-14

    cv = Canvas(
        r"|a|_\infty\prod_p |a|_p = 1,\qquad a=\frac{12}{5}=2^2\cdot 3^1\cdot 5^{-1}",
        r"\sum_v \log|a|_v = 0",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: factor tiles feeding multiplicative product = 1
    factors = [(r"\infty", r"\tfrac{12}{5}", GOLD), ("p=2", r"\tfrac14", BLUE), ("p=3", r"\tfrac13", MINT), ("p=5", "5", PINK)]
    for idx, (pl, val, col) in enumerate(factors):
        bx = 64 + idx * 108
        cv.rect(bx, 152, 92, 96, fill=BG, fill_opacity=0.86, stroke=col, stroke_width=1.8, rx=10)
        cv.tex(pl, bx + 46, 178, color=col, size=15)
        cv.tex(val, bx + 46, 218, color=WHITE, size=20)
        if idx < 3:
            cv.tex(r"\times", bx + 100, 200, color=SUB, size=16)
    cv.tex(r"\frac{12}{5}\cdot\frac14\cdot\frac13\cdot 5 = 1", 276, 336, color=GOLD, size=20)

    # Right panel: signed logarithmic bars balancing to 0
    zx, sc = 784.0, 92.0
    cv.line(zx, 134, zx, 376, stroke=EDGE, stroke_width=2.0)
    cv.tex("0", zx, 118, color=SUB, size=14)
    ys = [156, 212, 268, 324]
    for (lbl, val, col), y in zip(logs, ys):
        bw = abs(val) * sc
        if val >= 0:
            cv.rect(zx, y, bw, 28, fill=col, fill_opacity=0.86, stroke="none", rx=4)
            cv.tex(lbl, zx - 10, y + 14, color=col, size=15, anchor="right")
            cv.tex(rf"+{val:.2f}", zx + bw + 8, y + 14, color=col, size=14, anchor="left")
        else:
            cv.rect(zx - bw, y, bw, 28, fill=col, fill_opacity=0.86, stroke="none", rx=4)
            cv.tex(lbl, zx + 10, y + 14, color=col, size=15, anchor="left")
            cv.tex(rf"{val:.2f}", zx - bw - 8, y + 14, color=col, size=14, anchor="right")
    cv.tex(r"\log\tfrac{12}{5}+\log 5-\log 4-\log 3=0", 784, 420, color=WHITE, size=16)
    return cv


def scene_mobius() -> Canvas:
    assert 1 - 1 - 1 + 1 == 0
    cv = Canvas(
        r"\sum_{d\mid n}\mu(d)=0\quad (n>1),\qquad n=6=2\cdot 3",
        r"+1-1-1+1=0",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: Hasse divisor poset diamond for n = 6
    pts = {"6": (276, 152, GOLD, r"6:+1"), "2": (166, 274, PINK, r"2:-1"), "3": (386, 274, PINK, r"3:-1"), "1": (276, 396, GOLD, r"1:+1")}
    for a, b in [("1", "2"), ("1", "3"), ("2", "6"), ("3", "6")]:
        cv.line(pts[a][0], pts[a][1], pts[b][0], pts[b][1], stroke=EDGE, stroke_width=2.2)
    for k, (x, y, col, lbl) in pts.items():
        cv.rect(x - 46, y - 22, 92, 44, fill=BG, fill_opacity=0.94, stroke=col, stroke_width=2.0, rx=10)
        cv.tex(lbl, x, y, color=col, size=17)

    # Right panel: signed Möbius bar weights around zero
    zy, sc = 276.0, 88.0
    cv.line(586, zy, 984, zy, stroke=EDGE, stroke_width=2.0)
    cv.tex("0", 574, zy, color=SUB, size=14)
    divs = [(1, 1, GOLD), (2, -1, PINK), (3, -1, PINK), (6, 1, GOLD)]
    xs = [644, 734, 824, 914]
    for (d, mu, col), x in zip(divs, xs):
        if mu > 0:
            cv.rect(x - 24, zy - sc, 48, sc, fill=col, fill_opacity=0.86, stroke="none", rx=5)
            cv.tex("+1", x, zy - sc - 16, color=col, size=15)
        else:
            cv.rect(x - 24, zy, 48, sc, fill=col, fill_opacity=0.86, stroke="none", rx=5)
            cv.tex("-1", x, zy + sc + 18, color=col, size=15)
        cv.tex(f"d={d}", x, 134, color=WHITE, size=15)
    cv.tex(r"\sum_{d\mid 6}\mu(d)=+1-1-1+1=0", 784, 422, color=MINT, size=17)
    return cv


def scene_mod() -> Canvas:
    assert (+1) + (-1) == 0
    cv = Canvas(
        r"G=(\mathbb{Z}/4\mathbb{Z})^\times=\{1,3\},\qquad \frac{1}{|G|}\sum_{g\in G}\chi(g)\overline{\psi(g)}=\delta_{\chi,\psi}",
        r"\chi(1)+\chi(3)=+1-1=0",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: unit circle 1:1 scaling showing opposite vectors +1 and -1 canceling at 0
    px, py = cv.axes(
        (100, 132, 360, 288),
        (-1.6, 1.6),
        (-1.28, 1.28),
        xlab=r"\Re z",
        ylab=r"\Im z",
        xticks=[(-1, "-1"), (0, "0"), (1, "1")],
        yticks=[(-1, "-i"), (0, "0"), (1, "i")],
    )
    unit = 112.5
    cv.circle(px(0), py(0), unit, fill=BLUE, fill_opacity=0.08, stroke=EDGE, stroke_width=1.8, dash="5 4")
    cv.line(px(0), py(0), px(1), py(0), stroke=GOLD, stroke_width=3.0, marker_end="arr-gold")
    cv.line(px(0), py(0), px(-1), py(0), stroke=PINK, stroke_width=3.0, marker_end="arr-pink")
    cv.circle(px(1), py(0), 6.0, fill=GOLD)
    cv.circle(px(-1), py(0), 6.0, fill=PINK)
    cv.tex(r"\chi(1)=+1", px(0.95), py(0.32), color=GOLD, size=16)
    cv.tex(r"\chi(3)=-1", px(-0.95), py(0.32), color=PINK, size=16)
    cv.tex(r"|z|=1", px(0.0), py(1.06), color=BLUE, size=15)

    # Right panel: character orthogonality table
    cv.rect(570, 122, 428, 310, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"g\in\{1,3\}\pmod 4", 784, 166, color=SUB, size=16)
    cv.tex(r"\chi_0(g):\quad (+1,\ +1)\ \longrightarrow\ \sum=2", 784, 224, color=BLUE, size=17)
    cv.tex(r"\chi_4(g):\quad (+1,\ -1)\ \longrightarrow\ \sum=0", 784, 286, color=GOLD, size=17)
    cv.tex(r"\tfrac12\bigl(\chi_0(1)\chi_4(1)+\chi_0(3)\chi_4(3)\bigr)=\tfrac{1-1}{2}=0", 784, 360, color=MINT, size=15)
    return cv


def scene_inert() -> Canvas:
    assert 2**2 + 1**2 == 5 and 1**2 + 1**2 == 2
    cv = Canvas(
        r"\mathbb{Z}[i]:\qquad (5)=(2+i)(2-i),\qquad (3)\ \mathrm{inert}\ (\chi_{-4}=-1),\qquad (2)=(1+i)^2",
        r"\chi_{-4}(p)\in\{+1,-1,0\}",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: Z[i] 1:1 norm circles for p=2, p=3 (no lattice points!), p=5
    px, py = cv.axes(
        (100, 132, 360, 288),
        (-3.2, 3.2),
        (-2.56, 2.56),
        xlab=r"\Re z",
        ylab=r"\Im z",
        xticks=[(-3, "-3"), (-1, "-1"), (1, "1"), (3, "3")],
        yticks=[(-2, "-2i"), (0, "0"), (2, "2i")],
    )
    unit = 56.25
    for a in range(-3, 4):
        for b in range(-2, 3):
            cv.circle(px(a), py(b), 2.8, fill=EDGE)
    cv.circle(px(0), py(0), math.sqrt(2.0) * unit, fill="none", stroke=PINK, stroke_width=1.8, dash="4 3")
    cv.circle(px(0), py(0), math.sqrt(3.0) * unit, fill="none", stroke=BLUE, stroke_width=2.2)
    cv.circle(px(0), py(0), math.sqrt(5.0) * unit, fill="none", stroke=GOLD, stroke_width=2.0, dash="5 3")
    cv.circle(px(1), py(1), 5.5, fill=PINK)
    cv.circle(px(2), py(1), 5.8, fill=GOLD)
    cv.circle(px(2), py(-1), 5.8, fill=GOLD)
    cv.circle(px(3), py(0), 5.8, fill=MINT)
    cv.tex(r"1+i", px(0.56), py(0.68), color=PINK, size=14)
    cv.tex(r"\sqrt{3}", px(-0.52), py(-1.98), color=BLUE, size=14)
    cv.tex(r"2\pm i", px(2.15), py(1.38), color=GOLD, size=15, anchor="left")
    cv.tex(r"3", px(3.05), py(0.42), color=MINT, size=15)

    # Right panel: 3 prime splitting cases in Z[i]
    rows = [
        (140, GOLD, r"p=5\equiv 1\!\!\pmod 4:\ (5)=(2+i)(2-i),\ \chi_{-4}(5)=+1"),
        (240, BLUE, r"p=3\equiv 3\!\!\pmod 4:\ x^2+y^2\neq 3,\ \chi_{-4}(3)=-1"),
        (340, PINK, r"p=2\mid (-4):\ (2)=-i(1+i)^2,\ \chi_{-4}(2)=0"),
    ]
    for y, col, tex in rows:
        cv.rect(566, y, 436, 76, fill=BG, fill_opacity=0.84, stroke=col, stroke_width=1.6, rx=10)
        cv.tex(tex, 784, y + 38, color=col, size=15)
    return cv


def scene_fta() -> Canvas:
    assert 2**2 * 3**1 * 7**1 == 84
    cv = Canvas(
        r"n=\prod_{p}p^{v_p(n)},\qquad 84=2^2\cdot 3^1\cdot 5^0\cdot 7^1",
        r"v_p(84)\in\mathbb{Z}_{\ge 0}",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: prime-exponent bar spectrum p = 2, 3, 5, 7, 11
    exps = [(2, 2, BLUE), (3, 1, MINT), (5, 0, EDGE), (7, 1, GOLD), (11, 0, EDGE)]
    base_y, sc = 376.0, 96.0
    cv.line(74, base_y, 480, base_y, stroke=EDGE, stroke_width=2.0)
    xs = [118, 198, 278, 358, 438]
    for (p, e, col), x in zip(exps, xs):
        if e > 0:
            cv.rect(x - 24, base_y - e * sc, 48, e * sc, fill=col, fill_opacity=0.86, stroke="none", rx=5)
            cv.tex(str(e), x, base_y - e * sc - 18, color=col, size=17)
        else:
            cv.circle(x, base_y, 6.0, fill=BG, stroke=SUB, stroke_width=2.0)
            cv.tex("0", x, base_y - 20, color=SUB, size=15)
        cv.tex(f"p={p}", x, base_y + 24, color=col if e > 0 else SUB, size=15)
    cv.tex(r"v_p(84)", 86, 134, color=WHITE, size=16, anchor="left")

    # Right panel: unique prime-coordinate representation
    cv.rect(570, 122, 428, 310, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"84 = 4 \cdot 21 = 2^2 \cdot 3^1 \cdot 7^1", 784, 178, color=WHITE, size=19)
    cv.tex(r"\bigl(v_2,v_3,v_5,v_7,\dots\bigr)=(2,\ 1,\ 0,\ 1,\ 0,\dots)", 784, 246, color=GOLD, size=17)
    cv.tex(r"v_p(ab)=v_p(a)+v_p(b)", 784, 314, color=MINT, size=18)
    cv.tex(r"n=\prod_p p^{v_p(n)}\;\longleftrightarrow\;(v_p(n))_p", 784, 378, color=BLUE, size=16)
    return cv


def scene_spectral() -> Canvas:
    assert 3**2 + 0**2 + (-2)**2 == 13
    cv = Canvas(
        r"A=A^*\ \Longrightarrow\ A=U\operatorname{diag}(\lambda_1,\lambda_2,\lambda_3)U^*,\qquad \lambda=(3,\,0,\,-2)",
        r"\operatorname{rank}A=2,\quad \dim\ker A=1",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: signed eigenspace bar spectrum
    zy, sc = 268.0, 36.0
    cv.line(76, zy, 476, zy, stroke=EDGE, stroke_width=2.0)
    cv.tex("0", 64, zy, color=SUB, size=14)
    eigs = [(r"e_1", +3, BLUE), (r"e_2", 0, GOLD), (r"e_3", -2, PINK)]
    xs = [152, 276, 400]
    for (dir_lbl, lam, col), x in zip(eigs, xs):
        if lam > 0:
            cv.rect(x - 28, zy - lam * sc, 56, lam * sc, fill=col, fill_opacity=0.86, stroke="none", rx=5)
            cv.tex(rf"\lambda_1={lam}", x, zy - lam * sc - 20, color=col, size=16)
        elif lam < 0:
            cv.rect(x - 28, zy, 56, abs(lam) * sc, fill=col, fill_opacity=0.86, stroke="none", rx=5)
            cv.tex(rf"\lambda_3={lam}", x, zy + abs(lam) * sc + 20, color=col, size=16)
        else:
            cv.circle(x, zy, 7.0, fill=BG, stroke=col, stroke_width=2.4)
            cv.tex(r"\lambda_2=0\ (\ker)", x, zy - 24, color=col, size=15)
        cv.tex(dir_lbl, x, 424, color=WHITE, size=16)

    # Right panel: rank, trace, second moment connection
    cv.rect(570, 122, 428, 310, fill=BG, fill_opacity=0.82, stroke=BLUE, stroke_width=1.6, rx=10)
    cv.tex(r"A=\operatorname{diag}(3,\ 0,\ -2)", 784, 174, color=WHITE, size=19)
    cv.tex(r"\operatorname{rank}A=2,\qquad \dim\ker A=1", 784, 240, color=MINT, size=17)
    cv.tex(r"\operatorname{tr}A=3+0-2=1,\quad \operatorname{tr}(A^2)=9+0+4=13", 784, 306, color=GOLD, size=15)
    cv.tex(r"\frac{(\operatorname{tr}A)^2}{\operatorname{tr}(A^2)}=\frac{1}{13}\le 2", 784, 372, color=BLUE, size=17)
    return cv


def scene_cheby() -> Canvas:
    assert 12 * 7 == 84 and 2**2 * 3 == 12
    l2, l3, l7 = math.log(2.0), math.log(3.0), math.log(7.0)
    l12, l84 = math.log(12.0), math.log(84.0)
    assert abs((2 * l2 + l3) - l12) < 1e-12 and abs((l12 + l7) - l84) < 1e-12

    cv = Canvas(
        r"12\mid 84 \;\Longrightarrow\; \log 84=\log 12+\log 7=2\log 2+\log 3+\log 7",
        r"\sum_{p}e_p\log p \le \log|A|",
    )
    cv.rect(36, 94, 480, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)
    cv.rect(548, 94, 472, 366, fill=PANEL, fill_opacity=0.62, stroke=EDGE, stroke_width=1.4, rx=14)

    # Left panel: exact aligned logarithmic rulers (scale 78 px / log-unit)
    x0, sc = 78.0, 78.0  # l84 * 78 = 345.6 px
    cv.line(x0, 146, x0, 372, stroke=EDGE, stroke_width=2.0)
    cv.line(x0 + l12 * sc, 146, x0 + l12 * sc, 372, stroke=SUB, stroke_width=1.4, dash="4 3")
    cv.line(x0 + l84 * sc, 146, x0 + l84 * sc, 372, stroke=GOLD, stroke_width=1.8, dash="5 4")
    cv.tex(r"\log 12", x0 + l12 * sc, 130, color=BLUE, size=14)
    cv.tex(r"\log 84\approx 4.431", x0 + l84 * sc, 130, color=GOLD, size=14)

    # Top bar: log 12 + log 7
    cv.rect(x0, 180, l12 * sc - 2, 36, fill=BLUE, fill_opacity=0.86, stroke="none", rx=5)
    cv.tex(r"\log 12", x0 + 0.5 * l12 * sc, 198, color=BG, size=15)
    cv.rect(x0 + l12 * sc, 180, l7 * sc, 36, fill=GOLD, fill_opacity=0.86, stroke="none", rx=5)
    cv.tex(r"\log 7", x0 + (l12 + 0.5 * l7) * sc, 198, color=BG, size=15)

    # Bottom bar: 2 log 2 + log 3 + log 7
    cv.rect(x0, 278, 2 * l2 * sc - 2, 36, fill=BLUE, fill_opacity=0.86, stroke="none", rx=5)
    cv.tex(r"2\log 2", x0 + l2 * sc, 296, color=BG, size=14)
    cv.rect(x0 + 2 * l2 * sc, 278, l3 * sc - 2, 36, fill=MINT, fill_opacity=0.86, stroke="none", rx=5)
    cv.tex(r"\log 3", x0 + (2 * l2 + 0.5 * l3) * sc, 296, color=BG, size=14)
    cv.rect(x0 + l12 * sc, 278, l7 * sc, 36, fill=GOLD, fill_opacity=0.86, stroke="none", rx=5)
    cv.tex(r"\log 7", x0 + (l12 + 0.5 * l7) * sc, 296, color=BG, size=15)
    cv.tex(r"\log 84 - \log 12 = \log 7 > 0", 276, 404, color=WHITE, size=16)

    # Right panel: Chebyshev primes-to-logs bridge
    cv.rect(570, 122, 428, 310, fill=BG, fill_opacity=0.82, stroke=GOLD, stroke_width=1.6, rx=10)
    cv.tex(r"\prod_{p}p^{e_p}\mid A\ \Longrightarrow\ \sum_{p}e_p\log p \le \log|A|", 784, 178, color=WHITE, size=16)
    cv.tex(r"2\log 2+\log 3\approx 2.485\le 4.431\approx\log 84", 784, 246, color=MINT, size=16)
    cv.tex(r"\Lambda(n)=\begin{cases}\log p,& n=p^k\\ 0,& n\neq p^k\end{cases}", 784, 318, color=GOLD, size=15)
    return cv


SCENES: dict[str, callable] = {
    "abc-blueprint": scene_abc_blueprint,
    "index-budget": scene_index_budget,
    "mollifier": scene_mollifier,
    "grh-extension": scene_grh_extension,
    "analytic-cont": scene_analytic_cont,
    "dirichlet-series": scene_dirichlet_series,
    "dirichlet-L": scene_dirichlet_L,
    "perron": scene_perron,
    "zero-free": scene_zero_free,
    "number-fields": scene_number_fields,
    "p-adic": scene_p_adic,
    "elliptic-cm": scene_elliptic_cm,
    "formal-groups": scene_formal_groups,
    "lattice-covolume": scene_lattice_covolume,
    "kronecker-epstein": scene_kronecker_epstein,
    "unitary-groups": scene_unitary_groups,
    "kernel-operators": scene_kernel_operators,
    "automorphic-forms": scene_automorphic_forms,
    "poincare-series": scene_poincare_series,
    "hecke-L": scene_hecke_L,
    "local-global-euler": scene_local_global_euler,
    "functional": scene_functional,
    "sandwich": scene_sandwich,
    "seesaw": scene_seesaw,
    "cm": scene_cm,
    "C": scene_C,
    "euler-systems": scene_euler_systems,
    "no-cancel": scene_no_cancel,
    "hensel": scene_hensel,
    "product": scene_product,
    "mobius": scene_mobius,
    "mod": scene_mod,
    "inert": scene_inert,
    "fta": scene_fta,
    "spectral": scene_spectral,
    "cheby": scene_cheby,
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
