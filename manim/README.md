# Riemann Proof Atlas figure sources

Reproducible mathematical figures for all 64 lessons under `docs/manim/*.webp`:

- **Primary pure-notation renderer (36 figures: 21 bridge scenes + 15 refactored core figures)**:
  Run offline using Playwright Chromium, local KaTeX fonts under `docs/vendor/katex`, and Pillow:

      python3 manim/render_figures.py

- **Legacy Manim CE renderer** (used for the remaining 28 classical plots; requires Manim CE 0.20.1, Cairo, and `mpmath`):

      python3 manim/render.py

Both pipelines compute numerical data and run assertions locally in Python before writing `1056x500` `.webp` assets to `docs/manim/`. Bilingual figure captions are maintained in `docs/manim-captions.js` and synchronized with the `figure` fields in `lessons/*.json`.
