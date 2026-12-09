"use strict";
const assert = require("node:assert/strict");
const { PHASE_RANK, validateGraph, computePhaseOrder } = require("../tools/course-graph.cjs");
global.window = {};
require("../docs/data.js");
const base = window.COURSE;
const tweak = (id, f) => base.map(r => r[0] === id ? [...r.slice(0, 4), f(r[4]), ...r.slice(5)] : r);

assert.doesNotThrow(() => validateGraph(base, { strictNoCliffJumps: true, strictTransitiveReduction: true, maxDirectDeps: 5 }));
assert.throws(() => validateGraph([...base, base[0]]), /Duplicate node/);
assert.throws(() => validateGraph(tweak("rh", d => [...d, "ghost"])), /Unknown dependency/);
assert.throws(() => validateGraph(tweak("rh", d => [...d, "rh"])), /Cycle/);
assert.throws(() => validateGraph([...base, ["unused", "F", "Unused", "Unused", []]]), /Missing from RH dependencies/);
assert.throws(() => validateGraph(tweak("rh", d => [...d, "balance"])), /separate/);
assert.throws(() => validateGraph(tweak("cs", d => [...d, "functional"])), /Phase inversion/);
assert.throws(() => validateGraph(tweak("C", d => [...d, "geo"]), { strictNoCliffJumps: true }), /Cliff jump/);
assert.throws(() => validateGraph(base.map(r => r[0] === "rh" ? [...r.slice(0, 4), [...r[4], "grh-extension"], ...r.slice(5)] : r[0] === "grh-extension" ? [...r.slice(0, 4), ["square-root"], ...r.slice(5)] : r)), /Corollary inversion/);
assert.throws(() => validateGraph(tweak("cm", d => [...d, "hensel"]), { strictNoCliffJumps: true, strictTransitiveReduction: true }), /Redundant transitive dependency/);

const order = computePhaseOrder(base);
const proofRows = base.filter(r => r[0] !== "balance");
assert.equal(order.length, proofRows.length, "Phase order must include all non-balance nodes");
assert.ok(order.findIndex(r => r[0] === "rh") < order.findIndex(r => r[0] === "grh-extension"), "rh must precede corollary grh-extension");

const pos = new Map(order.map((r, i) => [r[0], i]));
assert.deepEqual(
  ["divisor-sums", "mobius-weights", "mobius"].map(id => {
    const row = order[pos.get(id)];
    return [row[1], row[4]];
  }),
  [["F", ["fta"]], ["F", ["divisor-sums"]], ["B1", ["mobius-weights"]]]
);
assert.deepEqual(
  ["galois-groups", "splitting-law", "galois-reps", "galois-cohomology", "selmer-toy"].map(id => {
    const row = order[pos.get(id)];
    return [row[1], row[4]];
  }),
  [
    ["B2", ["number-fields", "reciprocity"]],
    ["B2", ["galois-groups"]],
    ["B2", ["hecke-L", "splitting-law"]],
    ["B2", ["galois-reps"]],
    ["D", ["galois-cohomology", "product"]],
  ]
);
for (let i = 0; i < order.length - 1; i++) {
  const rA = PHASE_RANK[order[i][1]], rB = PHASE_RANK[order[i + 1][1]];
  assert.ok(rB >= rA, `Phase regression in linear order: ${order[i][0]}(${order[i][1]}) -> ${order[i + 1][0]}(${order[i + 1][1]})`);
}
for (const r of order) {
  for (const dep of r[4]) {
    if (dep === "balance") continue;
    assert.ok(pos.get(dep) < pos.get(r[0]), `Prerequisite ${dep} placed after ${r[0]}`);
  }
}

console.log(`Graph baseline (${order.length} proof nodes, max fan-in <= 5, 0 phase regressions, 0 F->D cliff jumps, 0 redundant edges) and 9 negative fixture cases passed.`);
