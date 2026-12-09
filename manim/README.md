# Riemann Proof Atlas figure sources

Reproducible pure-notation mathematical figures for all 85 lessons under `docs/manim/*.webp`:

- **Unified pure-notation renderer (all 85 figures)**:
  Run offline using Playwright Chromium, local KaTeX fonts under `docs/vendor/katex`, and Pillow:

      python3 manim/render_figures.py

- **Historical Manim CE script (`manim/render.py`)**:
  Superseded after all 28 classical plots were ported into `manim/render_figures.py`; kept only for historical reference.

`manim/render_figures.py` computes numerical data directly from exact mathematical models and runs local Python `assert` invariants before writing `1056x500` `.webp` assets to `docs/manim/`. Bilingual figure captions are maintained in `docs/manim-captions.js` and synchronized with the `figure` fields in `lessons/*.json`.
