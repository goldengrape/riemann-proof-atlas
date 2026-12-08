"use strict";
const assert = require("node:assert/strict");
const { PHASE_RANK, validateGraph, computePhaseOrder } = require("../tools/course-graph.cjs");
global.window = {};
require("../docs/data.js");
const base = window.COURSE;
const tweak = (id, f) => base.map(r => r[0] === id ? [...r.slice(0, 4), f(r[4]), ...r.slice(5)] : r);

assert.doesNotThrow(() => validateGraph(base, { strictNoCliffJumps: true }));
assert.throws(() => validateGraph([...base, base[0]]), /Duplicate node/);
assert.throws(() => validateGraph(tweak("rh", d => [...d, "ghost"])), /Unknown dependency/);
assert.throws(() => validateGraph(tweak("rh", d => [...d, "rh"])), /Cycle/);
assert.throws(() => validateGraph([...base, ["unused", "F", "Unused", "Unused", []]]), /Missing from RH dependencies/);
assert.throws(() => validateGraph(tweak("rh", d => [...d, "balance"])), /separate/);
assert.throws(() => validateGraph(tweak("cs", d => [...d, "functional"])), /Phase inversion/);
assert.throws(() => validateGraph(tweak("C", d => [...d, "geo"]), { strictNoCliffJumps: true }), /Cliff jump/);

const order = computePhaseOrder(base);
const proofRows = base.filter(r => r[0] !== "balance");
assert.equal(order.length, proofRows.length, "Phase order must include all non-balance nodes");

const pos = new Map(order.map((r, i) => [r[0], i]));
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

console.log(`Graph baseline (${order.length} proof nodes, 0 phase regressions, 0 F->D cliff jumps) and 7 negative fixture cases passed.`);
