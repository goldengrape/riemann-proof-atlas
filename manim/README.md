# Riemann Proof Atlas figure sources

Reproducible Cairo figures for the 43 lessons, rendered by Manim CE 0.20.1.
Run from the project root in a Manim environment with Pillow and mpmath:

    python manim/render.py

The script computes marked numerical data locally, including the example zeta
zeros. Some advanced lessons use explicitly labelled schematic or toy scenes.
WebP stills are emitted to docs/manim. Pass one or more lesson IDs to render
only those figures. Bilingual captions are maintained in docs/manim-captions.js.
