# Riemann Proof Atlas · 黎曼猜想证明知识树

[Read the atlas / 打开知识树](https://goldengrape.github.io/riemann-proof-atlas/)

A bilingual, interactive guide from first-year mathematics to the architecture of the formally verified Riemann hypothesis proof. The 86 lessons span a 5-layer smooth learning curve (`F / B1 / B2 / D / S`) with worked examples, Manim figures, and Wolfram Language labs. The atlas distinguishes direct derivations, advanced proof guides, and illustrative experiments. It is not a replacement for the formal proof or a complete human proof. See **Sources and scope** in the atlas for references.

这是一个从大一数学通向黎曼猜想形式证明架构的双语学习网站。86 个节点贯穿 5 层平滑学习曲线（`F / B1 / B2 / D / S`），包含逐步推导、Manim 图解和 Wolfram Language 实验。高级节点讲解证明架构与关键输入，不冒充完整的人类可读证明；数值实验也不是证明。

## Run locally / 本地查看

```sh
python3 -m http.server 8000 --directory docs
```

Open `http://localhost:8000/`. To regenerate the lesson and lab assets with Node.js 18 or later, run `node tools/build-course.cjs` from the repo root. Edit the bilingual lesson text in `lessons/` and lab definitions in `labs/`. Figure generation covers all 86 pure-notation KaTeX/PIL figures unified inside `manim/render_figures.py` (documented in `manim/README.md`).

GitHub Pages serves the static files in `docs/`. The KaTeX distribution carries its own license in `docs/vendor/katex/`.

## Verification / 校验与测试

Run the 86-node build idempotency, transitively reduced dependency graph (`max fan-in <= 5`), Wolfram delimiter, bilingual depth/parity + figure integrity, and headless Chromium L→R mindmap & responsive accessibility checks from the repository root (Python Playwright required for `tests/ui-audit.py`):

在仓库根目录运行 86 节点构建幂等性、传递约简依赖图（最大扇入 `<= 5`）、Wolfram 定界符、双语深度/对等与全图谱完整性，以及无头浏览器横排脑图/响应式/无障碍回归检查（`tests/ui-audit.py` 需安装 Python Playwright）：

```sh
node tools/build-course.cjs
node tests/course-graph.cjs
node tests/wolfram-delimiters.cjs
node tests/content-integrity.cjs
python3 tests/ui-audit.py
```

### Interface locales

Load `docs/locale.js` first, then register locale packs from `docs/locales/` before the application scripts. Each pack supplies a BCP 47 code, a native label, the source language index (0 for Simplified Chinese, 1 for English), and optional translations keyed by component and message or lesson ID. The language menu reads the registered packs. An optional text transform lets Traditional Chinese reuse Chinese course content while preserving delimited math. Turkish currently covers the interface and course titles, with an English fallback for lesson content.
