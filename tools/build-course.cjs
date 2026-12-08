"use strict";
const fs = require("node:fs");
const path = require("node:path");
const katex = require("../docs/vendor/katex/katex.min.js");
const { validateGraph, computePhaseOrder } = require("./course-graph.cjs");
const { validateWolframDelimiters } = require("./wolfram-delimiters.cjs");

const writeIfChanged = (file, data) => {
  if (!fs.existsSync(file) || fs.readFileSync(file, "utf8").replace(/\r\n/g, "\n") !== data) {
    fs.writeFileSync(file, data);
  }
};

global.window = {};
require("../docs/data.js");
require("../docs/manim-captions.js");

const strictCliff = fs.existsSync("lessons/bridges-p3.json") || process.argv.includes("--strict-cliff");
validateGraph(window.COURSE, { strictNoCliffJumps: strictCliff, strictTransitiveReduction: strictCliff, maxDirectDeps: 5 });
const phaseOrder = computePhaseOrder(window.COURSE);

const ids = window.COURSE.map(n => n[0]), base = new Set(ids);
const read = dir => {
  const result = {};
  for (const file of fs.readdirSync(dir).filter(x => x.endsWith(".json")).sort()) {
    const obj = JSON.parse(fs.readFileSync(path.join(dir, file), "utf8"));
    for (const [id, entry] of Object.entries(obj)) {
      if (!base.has(id) || Object.hasOwn(result, id)) throw Error("Unknown/duplicate " + dir + " ID: " + id);
      result[id] = entry;
    }
  }
  return result;
};

const lessons = read("lessons"), labs = read("labs");
const partial = process.argv.includes("--partial");
const SHORTCUT_RE = /展开即可|显然(得|有)|\btrivially\b|\bobvious(ly)?\b/i;

let formulaCount = 0;
const checkText = (s, where) => {
  if (typeof s !== "string" || s.trim().length === 0) throw Error("Empty string " + where);
  if (SHORTCUT_RE.test(s)) throw Error("Unexplained shortcut " + where + ": " + s.slice(0, 120));
  const clean = s.replace(/⟦([^⟧]+)⟧|⟪([^⟫]+)⟫/g, (m, a, b) => {
    try {
      katex.renderToString(a ?? b, { displayMode: !!b, strict: "error", throwOnError: true });
      formulaCount++;
    } catch (e) {
      throw Error("Formula error " + where + " " + (a ?? b) + ": " + e.message);
    }
    return "";
  });
  if (/[⟦⟧⟪⟫]/.test(clean)) throw Error("Unpaired LaTeX delimiter " + where);
};

const pair = (x, where) => {
  if (!Array.isArray(x) || x.length !== 2) throw Error("Bad bilingual pair " + where);
  checkText(x[0], where + "[zh]");
  checkText(x[1], where + "[en]");
};

for (const id of ids) {
  const courseRow = window.COURSE.find(n => n[0] === id);
  if (courseRow.length !== 8 && courseRow.length !== 9) {
    throw Error("Unexpected COURSE tuple length (" + courseRow.length + ") for " + id + "; expected 8 or 9");
  }
  pair(courseRow.slice(2, 4), id + " title");
  pair(courseRow.slice(5, 7), id + " statement");
  const mathTex = window.COURSE_MATH?.[id];
  if (typeof mathTex !== "string" || !mathTex.trim()) {
    throw Error("Missing COURSE_MATH display formula for " + id);
  }
  try {
    katex.renderToString(mathTex, { displayMode: true, strict: "error", throwOnError: true });
    formulaCount++;
  } catch (e) {
    throw Error("Invalid display formula " + id + ": " + e.message);
  }

  const n = lessons[id], lab = labs[id];
  if (!partial && (!n || !lab)) throw Error("Missing " + id + " lesson/lab: " + [!!n, !!lab]);
  if (n) {
    for (const key of ["lead", "figure", "why"]) pair(n[key], id + "." + key);
    if (!n.history || typeof n.history !== "object") throw Error("Missing history " + id);
    for (const hk of ["who", "when", "context"]) pair(n.history[hk], id + ".history." + hk);
    if (n.terms.length < 2 || n.steps.length < 5 || n.example.length < 1) throw Error("Insufficient detail " + id);
    n.terms.forEach(([name, def], i) => {
      pair(name, id + " glossary name " + i);
      pair(def, id + " glossary detail " + i);
    });
    for (const k of ["steps", "example"]) n[k].forEach((p, i) => pair(p, id + " " + k + " " + i));
    pair(n.check.q, id + " question");
    pair(n.check.a, id + " answer");
    for (const ref of n.refs || []) {
      pair(ref.title, id + " reference");
      if (!/^https:\/\/[^\s]+$/.test(ref.url)) throw Error("Bad URL " + id + " " + ref.url);
    }
    if ((!partial || n.videos !== undefined) && (!Array.isArray(n.videos) || !n.videos.length)) {
      throw Error("Missing video references " + id);
    }
    const videoIds = new Set();
    for (const video of n.videos || []) {
      const match = /^https:\/\/www\.youtube\.com\/watch\?v=([\w-]{11})(?:&t=\d+)?$/.exec(video.url);
      if (!match || videoIds.has(match[1])) throw Error("Bad or duplicate video URL " + id + " " + video.url);
      videoIds.add(match[1]);
      if (!["direct", "background", "overview"].includes(video.kind)) throw Error("Bad video reference type " + id);
      checkText(video.title, id + " video title");
      checkText(video.channel, id + " video channel");
      pair(video.summary, id + " video summary");
    }
  }
  if (lab) {
    for (const k of ["goal", "expected", "task", "solution"]) pair(lab[k], id + " lab " + k);
    const checkWolfram = (code, label) => {
      if (typeof code !== "string" || code.trim().length < 30) throw Error("Missing Wolfram input " + label);
      validateWolframDelimiters(code, label);
      if (code.trim().endsWith(";")) throw Error("Wolfram output suppressed " + label);
      if (/\b(?:Run|StartProcess|URLRead|Import|Put|ExternalEvaluate)\s*\[/.test(code)) {
        throw Error("Unwanted Wolfram side effect " + label);
      }
    };
    checkWolfram(lab.code, id);
    if (lab.solutionCode !== undefined) checkWolfram(lab.solutionCode, id + " solutionCode");
  }
  if (!fs.existsSync("docs/manim/" + id + ".webp")) throw Error("Missing figure " + id);
  pair(window.MANIM_CAPTIONS[id], id + " figure caption");
}

// Verify static HTML [data-i] copy matches docs/app.js default Chinese UI dictionary
const html = fs.readFileSync("docs/index.html", "utf8");
const appSrc = fs.readFileSync("docs/app.js", "utf8");
for (const m of html.matchAll(/data-i="([^"]+)"[^>]*>([\s\S]*?)<\/[a-z0-9]+>/gi)) {
  const key = m[1], htmlVal = m[2];
  const re = new RegExp("\\b" + key + '\\s*:\\s*\\["((?:\\\\.|[^"])*)"');
  const m2 = appSrc.match(re);
  if (!m2) throw Error("Missing ui key in docs/app.js for data-i=" + key);
  const appVal = JSON.parse('"' + m2[1] + '"');
  if (htmlVal !== appVal) {
    throw Error("Static HTML drift for data-i=" + key + ": html=" + JSON.stringify(htmlVal) + " vs app.js=" + JSON.stringify(appVal));
  }
}

writeIfChanged("docs/lessons.js", "window.SLOW_LESSONS = " + JSON.stringify(lessons) + ";\n");
writeIfChanged("docs/wolfram-labs.js", "window.WOLFRAM_LABS = " + JSON.stringify(labs) + ";\n");
fs.mkdirSync("docs/wolfram", { recursive: true });
for (const [id, lab] of Object.entries(labs)) {
  writeIfChanged("docs/wolfram/" + id + ".wl", "(* Riemann Proof Atlas: " + id + " *)\n\n" + lab.code.trim() + "\n");
}
console.log(
  Object.keys(lessons).length + " bilingual lessons; " +
  Object.keys(labs).length + " bilingual Wolfram labs; " +
  phaseOrder.length + " topological proof nodes; " +
  formulaCount + " strict KaTeX checks; 0 HTML/JS drifts."
);
