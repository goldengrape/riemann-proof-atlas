"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { PHASE_RANK, validateGraph, computePhaseOrder } = require("../tools/course-graph.cjs");
const { validateWolframDelimiters } = require("../tools/wolfram-delimiters.cjs");

global.window = {};
require("../docs/data.js");
require("../docs/manim-captions.js");
require("../docs/lessons.js");
require("../docs/wolfram-labs.js");

const course = window.COURSE;
assert.equal(course.length, 86, "Expected 86 course nodes");
for (const row of course) {
  assert.ok(row.length === 8 || row.length === 9, `Dead columns in data.js for ${row[0]}: len=${row.length}`);
}
validateGraph(course, { strictNoCliffJumps: true, strictTransitiveReduction: true, maxDirectDeps: 5 });
assert.equal(window.COURSE_PROOF_MATH, undefined, "Dead COURSE_PROOF_MATH should be removed");

const buildSrc = fs.readFileSync("tools/build-course.cjs", "utf8");
assert.ok(!buildSrc.includes("\x08"), "build-course.cjs must not contain literal backspace \\x08");
const sm = buildSrc.match(/const SHORTCUT_RE\s*=\s*(\/[^;]+\/[a-z]*);/);
assert.ok(sm, "SHORTCUT_RE must exist in build-course.cjs");
const sre = eval(sm[1]);
assert.equal(sre.test("Trivially follows."), true);
assert.equal(sre.test("Obviously holds."), true);
assert.equal(sre.test("展开即可。"), true);
assert.equal(sre.test("nontrivial zeros"), false);

const lessons = {};
for (const file of fs.readdirSync("lessons").filter(f => f.endsWith(".json")).sort()) {
  Object.assign(lessons, JSON.parse(fs.readFileSync(path.join("lessons", file), "utf8")));
}
const labs = {};
for (const file of fs.readdirSync("labs").filter(f => f.endsWith(".json")).sort()) {
  Object.assign(labs, JSON.parse(fs.readFileSync(path.join("labs", file), "utf8")));
}

assert.equal(Object.keys(lessons).length, course.length, "Lesson count must match COURSE");
assert.equal(Object.keys(labs).length, course.length, "Lab count must match COURSE");
assert.deepEqual(window.SLOW_LESSONS, lessons, "docs/lessons.js out of sync with lessons/*.json");
assert.deepEqual(window.WOLFRAM_LABS, labs, "docs/wolfram-labs.js out of sync with labs/*.json");

// Check every .wl file matches labs/*.json
for (const [id, lab] of Object.entries(labs)) {
  const wlPath = path.join("docs", "wolfram", id + ".wl");
  assert.ok(fs.existsSync(wlPath), "Missing .wl file: " + wlPath);
  const expectedWl = "(* Riemann Proof Atlas: " + id + " *)\n\n" + lab.code.trim() + "\n";
  assert.equal(fs.readFileSync(wlPath, "utf8").replace(/\r\n/g, "\n"), expectedWl, "Out-of-sync .wl file: " + wlPath);
  for (const field of ["code", "solutionCode"]) {
    if (!lab[field]) continue;
    validateWolframDelimiters(lab[field], id + "." + field);
    assert.ok(!lab[field].trim().endsWith(";"), "Trailing semicolon in " + id + "." + field);
    const lines = lab[field].split("\n");
    assert.ok(lines.length > 1, "Single-line Wolfram code in " + id + "." + field);
    const maxLen = Math.max(...lines.map(l => l.length));
    assert.ok(maxLen <= 105, `Wolfram line too long (${maxLen}) in ${id}.${field}`);
  }
}

// Check banned Chinese mistranslations & stale phrases
const bannedZh = [
  "值得",
  "角色", "积分系数", "日志账", "根单位", "见证条件",
  "形状长度", "平方自由", "正交换基", "第二矩", "谐波",
  "完成函数", "完成式", "本册", "余差", "相合", "张洛宾",
  "签名", "余循环", "处的集合"
];
const checkFiles = [
  "docs/data.js", "docs/app.js", "docs/manim-captions.js", "docs/index.html", "docs/mindmap.js",
  ...fs.readdirSync("lessons").filter(f => f.endsWith(".json")).map(f => path.join("lessons", f)),
  ...fs.readdirSync("labs").filter(f => f.endsWith(".json")).map(f => path.join("labs", f))
];
for (const file of checkFiles) {
  const text = fs.readFileSync(file, "utf8");
  for (const word of bannedZh) {
    assert.ok(!text.includes(word), `Banned term "${word}" found in ${file}`);
  }
}
for (const [id, cap] of Object.entries(window.MANIM_CAPTIONS)) {
  assert.ok(!cap[0].includes("integrand"), `Untranslated "integrand" in ZH caption ${id}`);
}
for (const [id, lesson] of Object.entries(lessons)) {
  const h = lesson.history;
  assert.ok(h && Array.isArray(h.who) && Array.isArray(h.when) && Array.isArray(h.context), `Missing history object in ${id}`);
  const zhTexts = [
    lesson.lead[0], h.who[0], h.when[0], h.context[0], lesson.figure[0], lesson.why[0],
    lesson.check.q[0], lesson.check.a[0],
    ...lesson.terms.flatMap(([t, d]) => [t[0], d[0]]),
    ...lesson.steps.map(s => s[0]), ...lesson.example.map(e => e[0])
  ];
  for (const s of zhTexts) assert.ok(!s.includes("integrand"), `Untranslated "integrand" in ZH lesson ${id}`);
}
// Prevent verbatim copy-paste between lesson example/steps, figure captions, and lab goals
for (const [id, lesson] of Object.entries(lessons)) {
  const figZh = lesson.figure[0].trim();
  for (const ex of lesson.example) {
    assert.notEqual(figZh, ex[0].trim(), `Verbatim figure === example duplication in ${id}`);
  }
  for (const st of lesson.steps) {
    assert.notEqual(figZh, st[0].trim(), `Verbatim figure === step duplication in ${id}`);
  }
  if (labs[id]) {
    assert.notEqual(labs[id].goal[0].trim(), figZh, `Verbatim lab.goal === figure duplication in ${id}`);
  }
}
for (const [id, lab] of Object.entries(labs)) {
  for (const k of ["goal", "expected", "task", "solution"]) {
    assert.ok(!lab[k][0].includes("integrand"), `Untranslated "integrand" in ZH lab ${id}.${k}`);
  }
}
assert.ok(!fs.readFileSync("docs/index.html", "utf8").includes("Gemini"), "Stale Gemini mention in index.html");
assert.ok(!fs.readFileSync("docs/mindmap.js", "utf8").includes("Also required"), "Inaccurate 'Also required' label in mindmap.js");

// Check no prose inside \text{...} across lessons/*.json & verify rh-outline.pdf monotonicity
const sectionOrder = [];
const outlineRegex = /rh-outline\.pdf(?:#page=(\d+))?/;
for (const [id, lesson] of Object.entries(lessons)) {
  const h = lesson.history;
  const texts = [
    lesson.lead[0], lesson.lead[1],
    h.who[0], h.who[1], h.when[0], h.when[1], h.context[0], h.context[1],
    lesson.figure[0], lesson.figure[1], lesson.why[0], lesson.why[1],
    lesson.check.q[0], lesson.check.q[1], lesson.check.a[0], lesson.check.a[1],
    ...lesson.terms.flatMap(([t, d]) => [t[0], t[1], d[0], d[1]]),
    ...lesson.steps.flat(), ...lesson.example.flat()
  ];
  for (const s of texts) {
    for (const m of s.matchAll(/⟦([^⟧]+)⟧|⟪([^⟫]+)⟫/g)) {
      const tex = m[1] ?? m[2];
      assert.ok(!/\\text\{/.test(tex), `Prose \\text{...} inside lesson math (${id}): ${tex}`);
    }
  }
  for (const r of (lesson.refs || [])) {
    assert.ok(!r.url.includes("://math.uwaterloo.ca/"), `Non-canonical uwaterloo host in ${id}: ${r.url}`);
    const m = r.url.match(outlineRegex);
    if (m && m[1]) {
      const page = Number(m[1]);
      const secMatch = r.title[1].match(/§+\s*(\d+)/);
      if (secMatch) sectionOrder.push({ id, sec: Number(secMatch[1]), page, title: r.title[1] });
    }
  }
}

// Verify monotonic section -> page order on rh-outline.pdf
for (let i = 0; i < sectionOrder.length; i++) {
  for (let j = i + 1; j < sectionOrder.length; j++) {
    const a = sectionOrder[i], b = sectionOrder[j];
    if (a.sec < b.sec) assert.ok(a.page <= b.page, `Out-of-order rh-outline page: §${a.sec} p.${a.page} vs §${b.sec} p.${b.page}`);
    if (a.sec > b.sec) assert.ok(a.page >= b.page, `Out-of-order rh-outline page: §${a.sec} p.${a.page} vs §${b.sec} p.${b.page}`);
  }
}

// Verify no duplicate base URLs per lesson using the exact same app.js deduplication rule
const appJs = fs.readFileSync("docs/app.js", "utf8");
const sourcesMatch = appJs.match(/const sources=\{([\s\S]*?)\n\};/);
assert.ok(sourcesMatch, "Could not parse sources from docs/app.js");
const sourceUrls = {};
for (const m of sourcesMatch[1].matchAll(/^\s*(\w+):\["([^"]+)"/gm)) {
  sourceUrls[m[1]] = m[2];
}
for (const row of course) {
  const [id, phase, , , , , , , src] = row;
  const refs = [src, id === "functional" ? "dlmf" : null, id === "rh" ? "audit" : null, ...((phase === "S" || phase === "D") ? ["lean"] : [])]
    .filter((v, i, a) => v && a.indexOf(v) === i);
  const ownList = (lessons[id]?.refs || []).filter(r => /^https:\/\//.test(r.url));
  const ownBases = new Set(ownList.map(r => r.url.split("#")[0]));
  const extraUrls = refs.filter(k => sourceUrls[k] && !ownBases.has(sourceUrls[k].split("#")[0])).map(k => sourceUrls[k]);
  const allUrls = ownList.map(r => r.url).concat(extraUrls);
  assert.equal(new Set(allUrls).size, allUrls.length, `Duplicate reference URLs in ${id}: ${allUrls.join(", ")}`);
  for (const base of extraUrls.map(u => u.split("#")[0])) {
    assert.ok(!ownBases.has(base), `Duplicate base PDF in ${id}: ${base}`);
  }
}

// Verify 0 phase regressions in computePhaseOrder
const phaseOrder = computePhaseOrder(course);
for (let i = 0; i < phaseOrder.length - 1; i++) {
  assert.ok(PHASE_RANK[phaseOrder[i + 1][1]] >= PHASE_RANK[phaseOrder[i][1]], "Phase regression detected");
}

// Verify docs/mindmap.js desktop title wrapping across all 86 nodes
const glyphW = str => Array.from(str).reduce((a, c) => a + (/[\u3000-\u9fff\uff00-\uffef]/.test(c) ? 1.04 : /[MW@mw]/.test(c) ? 0.90 : /[A-Z]/.test(c) ? 0.74 : /[ ilItj.,’'()1:]/.test(c) ? 0.36 : 0.65), 0);
const tokZh = s => Array.from(s.matchAll(/[\p{Script=Latin}0-9_]+(?:[’'\-–—./][\p{Script=Latin}0-9_]+)*|\s+|[^\s]/gu), m => m[0]);
const splitTwo = (units, joiner, cap, isZh) => {
  let best = null, bestScore = Infinity;
  for (let i = 1; i < units.length; i++) {
    const l = units.slice(0, i).join(joiner).trim(), r = units.slice(i).join(joiner).trim();
    if (!l || !r) continue;
    if (isZh && (Array.from(l).length < 2 || Array.from(r).length < 2)) continue;
    const lw = glyphW(l), rw = glyphW(r);
    const over = (lw > cap ? (lw - cap) * 8 : 0) + (rw > cap ? (rw - cap) * 6 : 0);
    let pen = 0;
    if (isZh) {
      if (/[：、，）)]$/.test(r[0])) pen += 10;
      if (/[：、，与和及]$/.test(l)) pen -= 1.4;
      if (/^的/.test(r)) pen += 1.6;
    }
    const score = Math.abs(lw - rw) + over + pen;
    if (score < bestScore) { bestScore = score; best = [l, r]; }
  }
  return best;
};
const capDesktop = (236 - 48) / 12.2;
for (const row of course) {
  const zhFull = row[0] === "rh" ? "黎曼猜想（RH）" : row[2];
  const enFull = row[0] === "rh" ? "Riemann hypothesis" : row[3];
  const zhLines = glyphW(zhFull) <= capDesktop ? [zhFull] : splitTwo(tokZh(zhFull), "", capDesktop, true);
  assert.ok(zhLines && zhLines.every(l => glyphW(l) <= capDesktop && Array.from(l).length >= 2), `ZH mindmap wrap overflow/widow on ${row[0]}: ${zhFull}`);
  if (zhLines.length === 2) {
    assert.ok(!(/[\p{Script=Latin}0-9_]$/u.test(zhLines[0]) && /^[\p{Script=Latin}0-9_]/u.test(zhLines[1])), `ZH Latin split on ${row[0]}: ${JSON.stringify(zhLines)}`);
  }
  const enWords = enFull.split(/\s+/);
  const enLines = glyphW(enFull) <= capDesktop ? [enFull] : splitTwo(enWords, " ", capDesktop, false);
  assert.ok(enLines && enLines.every(l => glyphW(l) <= capDesktop), `EN desktop mindmap truncation on ${row[0]}: ${enFull} -> ${JSON.stringify(enLines)}`);
}

// Enforce bridge depth (>=6 steps, >=2 examples) and bilingual parity across all 86 lessons
const bridgeFiles = ["bridges-p0.json", "bridges-p1.json", "bridges-p2.json", "bridges-p3.json", "bridge-prerequisites.json"];
const bridgeIds = new Set();
for (const bf of bridgeFiles) {
  const bObj = JSON.parse(fs.readFileSync(path.join("lessons", bf), "utf8"));
  for (const [id, lesson] of Object.entries(bObj)) {
    bridgeIds.add(id);
    assert.ok(lesson.steps.length >= 6, `Bridge ${id} has only ${lesson.steps.length} steps (need >= 6)`);
    assert.ok(lesson.example.length >= 2, `Bridge ${id} has only ${lesson.example.length} examples (need >= 2)`);
  }
}
assert.equal(bridgeIds.size, 41, `Expected 41 bridge lessons, found ${bridgeIds.size}`);

const stripMath = s => s.replace(/⟦[^⟦⟧]*⟧|⟪[^⟪⟫]*⟫/g, " ");
const countCjk = s => (stripMath(s).match(/[\u4e00-\u9fff]/g) || []).length;
const countProseWords = s => (stripMath(s).match(/[A-Za-z0-9'-]+/g) || []).length;
const countRawWords = s => s.trim().split(/\s+/).filter(Boolean).length;

for (const [id, lesson] of Object.entries(lessons)) {
  const h = lesson.history;
  assert.ok(Array.isArray(h.who) && h.who.length === 2, `Bad history.who in ${id}`);
  assert.ok(Array.isArray(h.when) && h.when.length === 2, `Bad history.when in ${id}`);
  assert.ok(Array.isArray(h.context) && h.context.length === 2, `Bad history.context in ${id}`);
  const dateRe = /\d{3,4}|公元前|BCE|世纪|century/i;
  assert.ok(dateRe.test(h.when[0]), `history.when[zh] lacks date/era marker in ${id}: ${h.when[0]}`);
  assert.ok(dateRe.test(h.when[1]), `history.when[en] lacks date/era marker in ${id}: ${h.when[1]}`);
  assert.ok(countCjk(h.context[0]) >= 55, `history.context[zh] too brief (${countCjk(h.context[0])} CJK chars < 55) in ${id}`);
  assert.ok(countProseWords(h.context[1]) >= 35, `history.context[en] too brief (${countProseWords(h.context[1])} words < 35) in ${id}`);

  const termPairs = lesson.terms.flatMap(([t, d]) => [t, d]);
  const histPairs = [h.who, h.when, h.context];
  const allPairs = [
    lesson.lead, ...histPairs, ...termPairs, ...lesson.steps, ...lesson.example,
    lesson.figure, lesson.why, lesson.check.q, lesson.check.a
  ];
  const sePairs = [...lesson.steps, ...lesson.example];

  const ratio = pairs => {
    const zhRaw = pairs.reduce((a, [z]) => a + z.length, 0);
    const enRaw = Math.max(1, pairs.reduce((a, [, e]) => a + countRawWords(e), 0));
    const zhCjk = pairs.reduce((a, [z]) => a + countCjk(z), 0);
    const enProse = Math.max(1, pairs.reduce((a, [, e]) => a + countProseWords(e), 0));
    return { raw: zhRaw / enRaw, prose: zhCjk / enProse };
  };
  const histStat = ratio(histPairs);
  const allStat = ratio(allPairs);
  const stepsStat = ratio(lesson.steps);
  const seStat = ratio(sePairs);

  assert.ok(histStat.raw <= 4.5, `Lesson ${id} history zhRaw/enWords=${histStat.raw.toFixed(2)} > 4.5`);
  assert.ok(histStat.prose <= 2.15, `Lesson ${id} history zhCjk/enProse=${histStat.prose.toFixed(2)} > 2.15`);
  assert.ok(allStat.raw <= 4.5, `Lesson ${id} full zhRaw/enWords=${allStat.raw.toFixed(2)} > 4.5`);
  const stepsLimit = bridgeIds.has(id) ? 5.5 : 6.0;
  assert.ok(stepsStat.raw <= stepsLimit, `Lesson ${id} steps zhRaw/enWords=${stepsStat.raw.toFixed(2)} > ${stepsLimit}`);
  assert.ok(allStat.prose <= 2.1, `Lesson ${id} full zhCjk/enProse=${allStat.prose.toFixed(2)} > 2.10`);
  assert.ok(seStat.prose <= 2.1, `Lesson ${id} steps+example zhCjk/enProse=${seStat.prose.toFixed(2)} > 2.10`);
}

// Enforce 86/86 unified pure-notation figure coverage in manim/render_figures.py and docs/manim/*.webp
const figSrc = fs.readFileSync("manim/render_figures.py", "utf8");
const scenesBlock = figSrc.match(/SCENES:\s*dict\[[^\]]+\]\s*=\s*\{([\s\S]*?)\n\}/);
assert.ok(scenesBlock, "Could not parse SCENES dictionary in manim/render_figures.py");
const sceneIds = new Set([...scenesBlock[1].matchAll(/"([^"]+)":\s*scene_/g)].map(m => m[1]));
assert.equal(sceneIds.size, course.length, `Expected ${course.length} SCENES entries in render_figures.py, got ${sceneIds.size}`);
for (const row of course) {
  const id = row[0];
  assert.ok(sceneIds.has(id), `Missing scene_${id} in manim/render_figures.py SCENES`);
  const webpPath = path.join("docs", "manim", id + ".webp");
  assert.ok(fs.existsSync(webpPath) && fs.statSync(webpPath).size > 0, `Missing or empty figure: ${webpPath}`);
}

// Check build-course.cjs idempotency
const beforeLessons = fs.readFileSync("docs/lessons.js", "utf8");
const beforeLabs = fs.readFileSync("docs/wolfram-labs.js", "utf8");
execFileSync(process.execPath, ["tools/build-course.cjs"], { stdio: "pipe" });
assert.equal(fs.readFileSync("docs/lessons.js", "utf8"), beforeLessons, "build-course.cjs not idempotent for lessons.js");
assert.equal(fs.readFileSync("docs/wolfram-labs.js", "utf8"), beforeLabs, "build-course.cjs not idempotent for wolfram-labs.js");

console.log(`Content integrity, terminology, math/Wolfram safety, ref dedup, 41-bridge depth/parity, 86/86 figures, mindmap wrapping, and build idempotency checks passed (${course.length} nodes).`);
