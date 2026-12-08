# Test-Driven Verification & Oracles (TDD)

## 1. Automated Verification Commands
All checks run from repository root and must exit `0`:
1. `node tools/build-course.cjs` — Compiles assets idempotently (`git diff` stays empty on repeat run), validates strict KaTeX across all metadata/lessons/labs/captions, enforces `COURSE` tuple shape (8/9), `/i` shortcut regex, Wolfram `code` + `solutionCode` delimiters/side-effects, and HTML `[data-i]` vs `app.js` `ui` parity.
2. `node tests/course-graph.cjs` — Validates DAG integrity + 5+ negative fixtures, phase monotonicity, 0 phase regressions in linear `computePhaseOrder`, and zero `F -> D` cliff-jumps (enabled upon `RMD-TASK-003` P3 completion).
3. `node tests/wolfram-delimiters.cjs` — Validates nested Wolfram comments `(* (* ... *) *)`, escaped strings, and 5 malformed negative fixtures.
4. `node tests/content-integrity.cjs` — Verifies sync of JSON/JS/`.wl`, dead code removal (`COURSE_PROOF_MATH` undefined, `COURSE` length `<= 9`), banned Chinese mistranslations, zero prose `\text{...}` in lesson math, reference host/anchor monotonicity & deduplication, zero ZH mindmap Latin-word splits, and 0% desktop EN truncation.
5. `python3 tests/ui-audit.py` — Runs headless Chromium across Desktop (`1440×900`), Tablet (`820×1180`), and Mobile (`390×844` & `360×780`), enforcing 0 runtime/HTTP errors, `63 / 63` mindmap count, 5-phase badges/legend, cross-edge clearance, 0 ZH widows/Latin splits in SVG, sticky catalog (`>= 651px`), WCAG AA contrast, `prefers-reduced-motion`, `64 × 2 × 2` zero mobile overflow (`<details>` expanded), and `64/64` Manim `.webp` loads.

## 2. Explicit Negative Fixtures
- `build-course.cjs` regex catches `Trivially`, `obviously`, `展开即可`, `显然得` while allowing `nontrivial`.
- `course-graph.cjs` rejects duplicate IDs, unknown deps, cycles, orphan non-intuition nodes, `rh` depending on `balance`, phase inversions (`phaseRank(dep) > phaseRank(u)`), and undeclared `F -> D` jumps.
- `wolfram-delimiters.cjs` rejects unclosed comments/strings/brackets and mismatched nesting.
