# Test-Driven Verification & Oracles (TDD)

## 1. Automated Verification Commands
All checks run from repository root and must exit `0`:
1. `node tools/build-course.cjs` — Compiles assets idempotently (`git diff` stays empty on repeat run), validates strict KaTeX (`strict: "error"`) across all metadata/lessons/history/labs/captions, enforces `COURSE` tuple shape (8/9), `/i` shortcut regex, Wolfram `code` + `solutionCode` delimiters/side-effects, and HTML `[data-i]` vs `app.js` `ui` parity.
2. `node tests/course-graph.cjs` — Validates DAG integrity, `COROLLARY_IDS` (`grh-extension -> rh`), transitive reduction (`0` redundant edges, `max fan-in <= 5`), phase monotonicity, `0` phase regressions in linear `computePhaseOrder`, `0 F -> D` cliff-jumps, and `9` explicit negative fixtures.
3. `node tests/wolfram-delimiters.cjs` — Validates nested Wolfram comments `(* (* ... *) *)`, escaped strings, and `5` malformed negative fixtures.
4. `node tests/content-integrity.cjs` — Enforces transitive reduction & `maxDirectDeps: 5`, sync of JSON/JS/`.wl`, dead code removal, banned Chinese mistranslations, zero prose `\text{...}` in lesson math, reference host/anchor monotonicity & deduplication, `64/64` `history` integrity/parity (`prose <= 2.15`, dates, substantive context), 21-bridge depth (`steps >= 6`, `example >= 2`), 64-node EN/ZH bilingual parity (`allRaw <= 4.5`, `stepsRaw <= 5.5/6.0`, `proseCjk <= 2.10`), `64/64` unified `manim/render_figures.py` `SCENES` & `.webp` coverage, zero ZH mindmap Latin splits, and 0% desktop EN truncation.
5. `python3 tests/ui-audit.py` — Runs headless Chromium across Desktop (`1440×900`), Tablet (`820×1180`), and Mobile (`390×844` & `360×780`), enforcing 0 runtime/HTTP errors, archival `#lesson-history` cards & author/year catalog search, `63 / 63` L→R contour-packed mindmap (`aspect in [0.8, 2.5]`, `zoom >= 0.44`, `0` card overlaps, `#mm-cor-arrow` marker), progressive `"two"`/`"step"` controls, L→R gutter cross-edge clearance, 3-branch `showGraph()` layout, sticky catalog (`>= 651px`), WCAG AA contrast, `prefers-reduced-motion`, `64 × 2 × 2` zero mobile overflow (`<details>` expanded), and `64/64` Manim `.webp` loads.

## 2. Explicit Negative Fixtures
- `build-course.cjs` regex catches `Trivially`, `obviously`, `展开即可`, `显然得` while allowing `nontrivial`.
- `course-graph.cjs` rejects duplicate IDs, unknown deps, cycles, orphan non-intuition nodes, `rh` depending on `balance`, phase inversions (`phaseRank(dep) > phaseRank(u)`), undeclared `F -> D` jumps, corollary direction inversion (`rh` depending on `grh-extension`), and redundant transitive edges.
- `wolfram-delimiters.cjs` rejects unclosed comments/strings/brackets and mismatched nesting.

## 3. §6.1 Proof Obligation & Requirement-to-Oracle Traceability Matrix

| PO ID | Obligation | Oracle Command / Assertion | Status |
| --- | --- | --- | --- |
| `PO-CORR-01` | 64-node 5-phase DAG (`grh-extension -> rh`, `balance` isolated, `0` redundant edges, `max fan-in <= 5`, `0 F->D`) | `node tests/course-graph.cjs` & `tests/content-integrity.cjs` (`validateGraph`) | PROVEN |
| `PO-CORR-02` | Unfabricated figure/lesson math (`sandwich.webp` `nm rem`, `cm.webp` exact ODE, `abc-blueprint.webp` downward deduction) | `manim/render_figures.py` Python assertions + visual WebP audit | PROVEN |
| `PO-CORR-03` | Zero KaTeX errors, zero prose `\text{...}`, balanced delimiters | `node tools/build-course.cjs` (`9427 strict KaTeX checks`) + `tests/content-integrity.cjs` | PROVEN |
| `PO-CORR-04` | 64/64 Wolfram labs valid syntax, domain guards, verified `p-adic` & `local-global-euler` outputs | `node tests/wolfram-delimiters.cjs` + `tests/content-integrity.cjs` | PROVEN |
| `PO-CORR-05` | Build & export determinism (`docs/lessons.js`, `docs/wolfram-labs.js`, `docs/wolfram/*.wl`) | Consecutive `node tools/build-course.cjs` + idempotency check in `tests/content-integrity.cjs` | PROVEN |
| `PO-CORR-06` | Reference integrity & unified `64/64` pure-notation WebP generation | `tests/content-integrity.cjs` (`SCENES` 64/64 + `docs/manim/*.webp` non-empty) | PROVEN |
| `PO-CLAR-01` | 21 bridges `steps >= 6, example >= 2` & 64-lesson EN/ZH parity (`raw <= 4.5, prose <= 2.10`) | `tests/content-integrity.cjs` | PROVEN |
| `PO-CLAR-02` | Legible L→R mindmap (`aspect=1.6717`, `zoom=0.4889`, `0` overlap, `two`/`step` progressive disclosure, `#mm-cor-arrow`) | `python3 tests/ui-audit.py` (126 cross-edges, EN/ZH sweeps) | PROVEN |
| `PO-HIST-01` | 64/64 historical provenance (`who`, `when`, `context`), bilingual parity, archival UI card & author/year search | `tools/build-course.cjs`, `tests/content-integrity.cjs`, `tests/ui-audit.py` | PROVEN |
| `PO-STYLE-01` | v1.9.3 nonfiction prose rewrite (`bannedZh` includes `值得`, 0 defensive/hype/preaching/em-dash hits, 64/64 Wolfram code invariance, EN/ZH parity) | `tests/content-integrity.cjs`, corpus regex audit (`AUTHOR_HITS_AFTER=0`), `git diff 766f8ee -- labs/`, `AGENT_TEXTUAL_REVIEW` | PROVEN |
| `PO-UI-01..04` | `64 × 2 × 2` zero mobile overflow, WCAG AA contrast, 3-branch `showGraph()`, visual screenshot audit | `python3 tests/ui-audit.py` + inspected screenshot suite | PROVEN |

| URD Requirement | Primary Implementation | Verification Oracle (`tests/`) |
| --- | --- | --- |
| `FR-1` (64-node DAG & `balance` isolation) | `docs/data.js`, `tools/course-graph.cjs`, `docs/app.js` | `tests/course-graph.cjs`, `tests/ui-audit.py` |
| `FR-2` (Monotonic reading & transitive reduction) | `tools/course-graph.cjs`, `docs/data.js` | `tests/course-graph.cjs`, `tests/content-integrity.cjs` |
| `FR-3` (Bilingual parity, `history` & KaTeX strict) | `lessons/*.json`, `tools/build-course.cjs` | `tools/build-course.cjs`, `tests/content-integrity.cjs` |
| `FR-4` (Safe Wolfram labs & `.wl` exports) | `labs/*.json`, `tools/wolfram-delimiters.cjs` | `tests/wolfram-delimiters.cjs`, `tests/content-integrity.cjs` |
| `FR-5` (64/64 pure-notation WebPs) | `manim/render_figures.py`, `docs/manim/*.webp` | `manim/render_figures.py`, `tests/content-integrity.cjs`, `tests/ui-audit.py` |
| `FR-6` (Responsive UI & L→R legible mindmap) | `docs/mindmap.js`, `docs/mindmap.css`, `docs/style.css` | `tests/ui-audit.py` |
