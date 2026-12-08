# Architecture Design Document (ADD) — Riemann Proof Atlas

## 1. Axiom-Guided Decoupling (FR → DP)

| Functional Requirement | Design Parameter (Single Owner) | Invariant |
| --- | --- | --- |
| Metadata, DAG edges, concise formulas | `docs/data.js` (`COURSE` 8/9-tuple + `COURSE_MATH`) | Zero duplicated legacy `proof`/`example` columns `[7..10]` |
| Slow-reading prose & references | `lessons/*.json` → compiled `docs/lessons.js` | Authoring edits live in JSON only; compiled JS generated deterministically |
| Wolfram labs & `.wl` exports | `labs/*.json` → `docs/wolfram-labs.js` + `docs/wolfram/*.wl` | Balanced delimiters, multi-line formatting, input domain guards |
| Course graph topology & phase rules | `tools/course-graph.cjs` (`validateGraph`, `computePhaseOrder`) | Shared DAG + phase-priority Kahn topological sort |
| Build & drift gate | `tools/build-course.cjs` | Enforces KaTeX strict mode, `/i` shortcut check, HTML `[data-i]` sync, Wolfram checks |
| Reproducible mathematical graphics | `manim/render_figures.py` → `docs/manim/*.webp` | Offline Chromium+KaTeX/PIL pipeline (`1056×500`), zero English banners |
| Interactive web UI & mindmap | `docs/index.html`, `docs/app.js`, `docs/mindmap.js`, `docs/*.css` | 5-phase badges/legend, token-aware CJK wrapping, sticky catalog, WCAG AA |

## 2. Phase Architecture (64 Nodes)
- **Layers & Ranks**: `F (0) → B1 (1) → B2 (2) → D (3) → S (4)`.
- **Edge Rule**: Every edge `u -> dep` in `rh`'s proof DAG satisfies `phaseRank(dep) <= phaseRank(u)`.
- **No Cliff-Jump Rule**: After `RMD-TASK-003` completion, zero edges jump directly from `D` down to `F` without an intervening `B1`/`B2` bridge.
- **Intuition Isolation**: `balance` has `deps: []`, zero incoming edges from the proof DAG, renders in an independent optional analogy section in both `mindmap.js` and `showGraph()`, and cross-links bidirectionally with `square-root`.
