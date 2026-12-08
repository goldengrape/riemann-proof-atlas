"use strict";

const PHASE_RANK = { F: 0, B1: 1, B2: 2, D: 3, S: 4 };
const COROLLARY_IDS = new Set(["grh-extension"]);

function validateGraph(course, opts = {}) {
  const strictNoCliffJumps = Boolean(opts.strictNoCliffJumps);
  const strictTransitiveReduction = Boolean(opts.strictTransitiveReduction);
  const maxDirectDeps = opts.maxDirectDeps ?? (strictTransitiveReduction ? 5 : Infinity);
  const deps = new Map(course.map(row => [row[0], row[4]]));
  const phases = new Map(course.map(row => [row[0], row[1]]));
  if (deps.size !== course.length) throw Error("Duplicate node ID");

  for (const [id, phase] of phases) {
    if (!Object.hasOwn(PHASE_RANK, phase)) {
      throw Error("Unknown phase " + phase + " for node " + id);
    }
  }

  const active = new Set(), seen = new Set();
  function visit(id) {
    if (active.has(id)) throw Error("Cycle at " + id);
    if (seen.has(id)) return;
    if (!deps.has(id)) throw Error("Unknown dependency: " + id);
    active.add(id);
    const parentRank = PHASE_RANK[phases.get(id)];
    for (const child of deps.get(id)) {
      visit(child);
      if (id !== "balance") {
        const childPhase = phases.get(child);
        if (PHASE_RANK[childPhase] > parentRank) {
          throw Error(
            "Phase inversion: " + id + "(" + phases.get(id) + ") depends on " + child + "(" + childPhase + ")"
          );
        }
        if (strictNoCliffJumps && phases.get(id) === "D" && childPhase === "F") {
          throw Error("Cliff jump F -> D: " + id + " depends directly on " + child);
        }
      }
    }
    active.delete(id);
    seen.add(id);
  }
  visit("rh");
  for (const cid of COROLLARY_IDS) {
    if (!deps.has(cid)) throw Error("Missing corollary node: " + cid);
    if (seen.has(cid)) {
      throw Error("Corollary inversion: rh must not depend on " + cid);
    }
    const revSeen = new Set();
    const queue = [...deps.get(cid)];
    let reachesRh = false;
    while (queue.length) {
      const u = queue.shift();
      if (u === "rh") { reachesRh = true; break; }
      if (!revSeen.has(u) && deps.has(u)) {
        revSeen.add(u);
        queue.push(...deps.get(u));
      }
    }
    if (!reachesRh) throw Error("Corollary " + cid + " must depend on rh");
    visit(cid);
  }
  for (const id of deps.keys()) {
    if (id === "balance" && !seen.has(id)) continue; // Optional analogy, not an RH proof input.
    if (!seen.has(id)) throw Error("Missing from RH dependencies: " + id);
  }
  if (!deps.has("balance") || seen.has("balance") || deps.get("balance").length) {
    throw Error("AM–GM must remain a separate, self-contained analogy");
  }
  if (strictTransitiveReduction) {
    const canReachExcludingDirect = (start, target) => {
      const visited = new Set();
      const stack = (deps.get(start) || []).filter(x => x !== target);
      while (stack.length) {
        const cur = stack.pop();
        if (cur === target) return true;
        if (!visited.has(cur)) {
          visited.add(cur);
          for (const nxt of (deps.get(cur) || [])) stack.push(nxt);
        }
      }
      return false;
    };
    for (const [id, reqs] of deps) {
      if (reqs.length > maxDirectDeps) {
        throw Error("Fan-in exceeded on " + id + ": " + reqs.length + " > " + maxDirectDeps);
      }
      for (const req of reqs) {
        if (canReachExcludingDirect(id, req)) {
          throw Error("Redundant transitive dependency: " + id + " -> " + req);
        }
      }
    }
  }
}

function computePhaseOrder(course) {
  const proofRows = course.filter(r => r[0] !== "balance");
  const idxMap = new Map(proofRows.map((r, i) => [r[0], i]));
  const rowMap = new Map(proofRows.map(r => [r[0], r]));
  const depthMap = new Map();
  const depth = id => {
    if (!depthMap.has(id)) {
      const need = rowMap.get(id)[4].filter(d => rowMap.has(d));
      depthMap.set(id, need.length ? 1 + Math.max(...need.map(depth)) : 0);
    }
    return depthMap.get(id);
  };
  const indeg = new Map();
  const out = new Map(proofRows.map(r => [r[0], []]));
  for (const r of proofRows) {
    const reqs = r[4].filter(d => rowMap.has(d));
    indeg.set(r[0], reqs.length);
    for (const d of reqs) out.get(d).push(r[0]);
  }
  const ready = proofRows.map(r => r[0]).filter(id => indeg.get(id) === 0);
  const cmp = (a, b) =>
    PHASE_RANK[rowMap.get(a)[1]] - PHASE_RANK[rowMap.get(b)[1]] ||
    depth(a) - depth(b) ||
    idxMap.get(a) - idxMap.get(b);
  ready.sort(cmp);
  const order = [];
  while (ready.length) {
    const u = ready.shift();
    order.push(rowMap.get(u));
    for (const v of out.get(u)) {
      indeg.set(v, indeg.get(v) - 1);
      if (indeg.get(v) === 0) {
        ready.push(v);
        ready.sort(cmp);
      }
    }
  }
  if (order.length !== proofRows.length) {
    throw Error("Topological sort incomplete: cycle detected");
  }
  return order;
}

module.exports = { PHASE_RANK, COROLLARY_IDS, validateGraph, computePhaseOrder };
