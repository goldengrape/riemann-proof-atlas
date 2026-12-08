# Architecture Design Document (ADD) — Riemann Proof Atlas

## 1. Axiom-Guided Decoupling (FR → DP)

| Functional Requirement | Design Parameter (Single Owner) | Invariant |
| --- | --- | --- |
| Metadata, DAG edges, concise formulas | `docs/data.js` (`COURSE` 8/9-tuple + `COURSE_MATH`) | Zero duplicated legacy `proof`/`example` columns `[7..10]` |
| Slow-reading prose, history & references | `lessons/*.json` → compiled `docs/lessons.js` | Authoring edits live in JSON only; compiled JS generated deterministically |
| Wolfram labs & `.wl` exports | `labs/*.json` → `docs/wolfram-labs.js` + `docs/wolfram/*.wl` | Balanced delimiters, multi-line formatting, input domain guards |
| Course graph topology & phase rules | `tools/course-graph.cjs` (`validateGraph`, `computePhaseOrder`, `COROLLARY_IDS`) | Transitive-reduced DAG (`max fan-in <= 5`, `0` redundant edges) + phase-priority Kahn topo sort |
| Build, parity & drift gate | `tools/build-course.cjs`, `tests/content-integrity.cjs` | Enforces KaTeX strict mode, `/i` shortcut check, HTML `[data-i]` sync, Wolfram checks, 64-node `history` integrity/parity, 21-bridge depth & EN/ZH parity (`<= 4.5` / `<= 2.10`) |
| Reproducible mathematical graphics | `manim/render_figures.py` → `docs/manim/*.webp` (`64/64`) | Offline Chromium+KaTeX/PIL pipeline (`1056×500`), zero English banners, zero fabricated sequences |
| Interactive web UI & mindmap | `docs/index.html`, `docs/app.js`, `docs/mindmap.js`, `docs/*.css` | Archival `#lesson-history` card + author/year catalog search, L→R Reingold–Tilford contour tree, progressive `two`/`step` controls, `#mm-cor-arrow` corollary, WCAG AA |

## 2. Phase Architecture (64 Nodes)
- **Layers & Ranks**: `F (0) → B1 (1) → B2 (2) → D (3) → S (4)`.
- **Edge Rule**: Every edge `u -> dep` satisfies `phaseRank(dep) <= phaseRank(u)`, with strict transitive reduction (`0` redundant edges, `max fan-in <= 5`). `rh` depends solely on `["functional","no-cancel","square-root"]`; `grh-extension` (`S`) is the post-RH corollary depending on `["rh"]`.
- **No Cliff-Jump Rule**: Zero edges jump directly from `D` down to `F` without an intervening `B1`/`B2` bridge.
- **Intuition Isolation**: `balance` has `deps: []`, zero incoming edges from the proof DAG, renders in an independent optional analogy section in both `mindmap.js` and `showGraph()` (top-level 3-branch tree: `rh`, `corollary-grh`, `balance`), and cross-links bidirectionally with `square-root`.
