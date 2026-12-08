# Roadmap & Delivery Slices (RMD)

Execution order on branch `feat/smooth-learning-curve-64` (based on `origin/main` `59c0699`):

| Slice | Scope | Node Count | Status |
| --- | --- | --- | --- |
| `RMD-TASK-001/002` | `specs/`, `data.js` 8/9-tuple slimming, 5-phase migration, HTML `[data-i]` build parity gate, `/i` shortcut regex, phase-priority Kahn topo sort (0 regressions), `showGraph()` intuition branch grouping, ZH Latin-preserving mindmap word wrap | 43 | DONE |
| `RMD-TASK-003 P0` | Core blueprint & main-route bridges: `abc-blueprint`, `index-budget`, `mollifier`, `grh-extension` + offline KaTeX/PIL renderer `manim/render_figures.py` | 47 | DONE |
| `RMD-TASK-003 P1` | Complex analysis & analytic NT bridges: `analytic-cont`, `dirichlet-series`, `dirichlet-L`, `perron`, `zero-free` | 52 | DONE |
| `RMD-TASK-003 P2` | Number fields & $p$-adic bridges: `number-fields`, `p-adic`, `elliptic-cm`, `formal-groups`, `lattice-covolume`, `kronecker-epstein` | 58 | DONE |
| `RMD-TASK-003 P3` | Automorphic & representation bridges: `automorphic-forms`, `unitary-groups`, `kernel-operators`, `poincare-series`, `hecke-L`, `local-global-euler` + zero `F -> D` cliff-jump gate | 64 | DONE |
| `RMD-TASK-004` | Overhaul 15 legacy `cards()`/box/English-banner figures into pure-notation mathematical visuals + sync captions/lesson text + full Playwright & screenshot visual audit | 64 | DONE |
| `RMD-TASK-005` | Post-PR #2 adversarial review resolution: fix `sandwich`/`cm`/`abc-blueprint` + unify 64/64 figures in `render_figures.py`, reverse `grh-extension -> rh` & apply transitive reduction (`max fan-in <= 5`), fix `p-adic` & rewrite `local-global-euler` labs, redesign mindmap as L→R Reingold–Tilford contour tree, expand 21 bridges to `steps>=6, ex>=2` + EN/ZH parity gates, sync §6.1 `PO`/`TRACE` docs | 64 | DONE |
