# User Requirements Document (URD) — Riemann Proof Atlas

## 1. Purpose & Audience
- Bilingual (**Chinese `zh-CN` / English `en`**) interactive study atlas guiding learners smoothly from first-year mathematics to the architecture of the 2026 Lean-verified proof of the Riemann Hypothesis (and GRH for Dirichlet $L$-functions).
- Honest separation of proof depth across **5 tiers**:
  1. `F` — **First-year foundations / 大一数学** (direct proofs & entry tools)
  2. `B1` — **Analytic & algebraic bridges / 基础分析与代数桥梁** (complex analysis, $L$-series, contour shifting, local arithmetic foundations)
  3. `B2` — **Arithmetic & automorphic bridges / 算术与自守桥梁** (number fields, $p$-adic valuations, CM/formal groups, covolumes, unitary groups, Poincaré/Hecke/Euler interfaces, main blueprint)
  4. `D` — **Research-level arithmetic / 深层算术** (proof guides to advanced theorems + source links)
  5. `S` — **Proof spine / 证明主线** (`sandwich`, `square-root`, `grh-extension`, `rh`)
- Explicit separation of **non-proof intuition** (`balance`, AM–GM toy model) from the formal dependency graph.

## 2. Functional Requirements
- **FR-1**: Complete **64-node curriculum** (`63` proof nodes: `rh` main proof tree reaching `62` prerequisites + post-RH corollary `grh-extension -> rh`, alongside `1` isolated optional intuition node `balance`), eliminating cliff-jumps from `F` directly into `D`.
- **FR-2**: Transitively reduced DAG (`max fan-in <= 5`, `0` redundant edges) and monotonic 5-layer topological reading progression (**0 phase regressions** on `Next lesson`, **0 forward-definition leaks**).
- **FR-3**: Strictly verified bilingual content (`lead`, `history` [`who`, `when`, `context`], `terms`, `steps`, `example`, `figure`, `why`, `check`, `refs`) with full EN/ZH depth parity (all 21 bridges `steps >= 6, example >= 2`; full lesson `zhRaw/enWords <= 4.5` & prose `<= 2.10`; `history` prose `<= 2.15` & author/year search indexing), compiled deterministically with strict KaTeX validation (`strict: "error"`).
- **FR-4**: Reproducible Wolfram Language labs (`code`, optional `solutionCode`, exported `.wl`) with domain/boundary safety guards and balanced nested syntax.
- **FR-5**: Visual figures (`docs/manim/*.webp`, `64/64` unified in `manim/render_figures.py`) using **pure mathematical syntax / visual encoding** (no generic `cards()` box-flowcharts, no English-only prose banners, no fabricated sequences, exact Python `assert` invariants).
- **FR-6**: Responsive, accessible UI (Desktop `1440px`, Tablet `820px`, Mobile `390px`/`360px`) with zero horizontal overflow across all `64 × 2 × 2` lesson views, legible L→R contour-packed mindmap (`aspect in [0.8, 2.5]`, `zoom >= 0.44`, `0` card overlap), WCAG AA contrast, single-line mobile nav, sticky catalog (`>= 651px`), and unobscured mindmap titles (0 ZH Latin-word splits, 0% desktop truncation).

## 3. Publishing Constraint
- `docs/` is served verbatim by GitHub Pages. All internal specifications, tests, build tools, and temporary screenshots live outside `docs/` (`specs/`, `tools/`, `tests/`, `lessons/`, `labs/`, `manim/`).
