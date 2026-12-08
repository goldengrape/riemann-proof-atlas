# Riemann Proof Atlas · 黎曼猜想证明知识树

[Read the atlas / 打开知识树](https://goldengrape.github.io/riemann-proof-atlas/)

A bilingual, interactive guide from first-year mathematics to the architecture of the formally verified Riemann hypothesis proof. The 64 lessons span a 5-layer smooth learning curve (`F / B1 / B2 / D / S`) with worked examples, Manim figures, and Wolfram Language labs. The atlas distinguishes direct derivations, advanced proof guides, and illustrative experiments. It is not a replacement for the formal proof or a complete human proof. See **Sources and scope** in the atlas for references.

这是一个从大一数学通向黎曼猜想形式证明架构的双语学习网站。64 个节点贯穿 5 层平滑学习曲线（`F / B1 / B2 / D / S`），包含逐步推导、Manim 图解和 Wolfram Language 实验。高级节点讲解证明架构与关键输入，不冒充完整的人类可读证明；数值实验也不是证明。

## Run locally / 本地查看

```sh
python3 -m http.server 8000 --directory docs
```

Open `http://localhost:8000/`. To regenerate the lesson and lab assets with Node.js 18 or later, run `node tools/build-course.cjs` from the repo root. Edit the bilingual lesson text in `lessons/` and lab definitions in `labs/`. Figure generation covers the 36 pure-notation KaTeX/PIL figures in `manim/render_figures.py` alongside the legacy plots in `manim/render.py` (64 figures total), documented in `manim/README.md`.

GitHub Pages serves the static files in `docs/`. The KaTeX distribution carries its own license in `docs/vendor/katex/`.

## Verification / 校验与测试

Run the 64-node build idempotency, dependency graph, Wolfram delimiter, content integrity, and headless Chromium UI/responsive/accessibility checks from the repository root (Python Playwright required for `tests/ui-audit.py`):

在仓库根目录运行 64 节点构建幂等性、依赖图、Wolfram 定界符、内容一致性与无头浏览器界面/响应式/无障碍回归检查（`tests/ui-audit.py` 需安装 Python Playwright）：

```sh
node tools/build-course.cjs
node tests/course-graph.cjs
node tests/wolfram-delimiters.cjs
node tests/content-integrity.cjs
python3 tests/ui-audit.py
```
