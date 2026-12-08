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
assert.equal(course.length, 64, "Expected 64 course nodes after Batch P3");
for (const row of course) {
  assert.ok(row.length === 8 || row.length === 9, `Dead columns in data.js for ${row[0]}: len=${row.length}`);
}
validateGraph(course, { strictNoCliffJumps: true });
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
  "角色", "积分系数", "日志账", "根单位", "见证条件",
  "形状长度", "平方自由", "正交换基", "第二矩", "谐波",
  "完成函数", "完成式", "本册", "余差", "相合"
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
  const zhTexts = [
    lesson.lead[0], lesson.figure[0], lesson.why[0],
    lesson.check.q[0], lesson.check.a[0],
    ...lesson.terms.flatMap(([t, d]) => [t[0], d[0]]),
    ...lesson.steps.map(s => s[0]), ...lesson.example.map(e => e[0])
  ];
  for (const s of zhTexts) assert.ok(!s.includes("integrand"), `Untranslated "integrand" in ZH lesson ${id}`);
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
  const texts = [
    lesson.lead[0], lesson.lead[1], lesson.figure[0], lesson.figure[1], lesson.why[0], lesson.why[1],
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

// Verify docs/mindmap.js desktop title wrapping across all 64 nodes
const glyphW = str => Array.from(str).reduce((a, c) => a + (/[^\x00-\xff]/.test(c) ? 1 : /[MWm@]/.test(c) ? 0.78 : /[ ilItj.,’'()]/.test(c) ? 0.34 : 0.56), 0);
const tokZh = s => Array.from(s.matchAll(/[A-Za-z0-9_]+(?:[’'\-–—./][A-Za-z0-9_]+)*|\s+|[^\s]/gu), m => m[0]);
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
const capDesktop = (228 - 34) / 12.2;
for (const row of course) {
  const zhFull = row[0] === "rh" ? "黎曼猜想（RH）" : row[2];
  const enFull = row[0] === "rh" ? "Riemann hypothesis" : row[3];
  const zhLines = glyphW(zhFull) <= capDesktop ? [zhFull] : splitTwo(tokZh(zhFull), "", capDesktop, true);
  assert.ok(zhLines && zhLines.every(l => glyphW(l) <= capDesktop && Array.from(l).length >= 2), `ZH mindmap wrap overflow/widow on ${row[0]}: ${zhFull}`);
  if (zhLines.length === 2) {
    assert.ok(!(/[A-Za-z0-9_]$/.test(zhLines[0]) && /^[A-Za-z0-9_]/.test(zhLines[1])), `ZH Latin split on ${row[0]}: ${JSON.stringify(zhLines)}`);
  }
  const enWords = enFull.split(/\s+/);
  const enLines = glyphW(enFull) <= capDesktop ? [enFull] : splitTwo(enWords, " ", capDesktop, false);
  assert.ok(enLines && enLines.every(l => glyphW(l) <= capDesktop), `EN desktop mindmap truncation on ${row[0]}: ${enFull} -> ${JSON.stringify(enLines)}`);
}

// Check build-course.cjs idempotency
const beforeLessons = fs.readFileSync("docs/lessons.js", "utf8");
const beforeLabs = fs.readFileSync("docs/wolfram-labs.js", "utf8");
execFileSync(process.execPath, ["tools/build-course.cjs"], { stdio: "pipe" });
assert.equal(fs.readFileSync("docs/lessons.js", "utf8"), beforeLessons, "build-course.cjs not idempotent for lessons.js");
assert.equal(fs.readFileSync("docs/wolfram-labs.js", "utf8"), beforeLabs, "build-course.cjs not idempotent for wolfram-labs.js");

console.log(`Content integrity, terminology, math/Wolfram safety, ref dedup, 64-node mindmap wrapping, and build idempotency checks passed (${course.length} nodes).`);
