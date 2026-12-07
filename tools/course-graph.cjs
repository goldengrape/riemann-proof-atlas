"use strict";
function validateGraph(course) {
  const deps = new Map(course.map(row => [row[0], row[4]]));
  if (deps.size !== course.length) throw Error("Duplicate node ID");
  const active = new Set(), seen = new Set();
  function visit(id) {
    if (active.has(id)) throw Error("Cycle at " + id);
    if (seen.has(id)) return;
    if (!deps.has(id)) throw Error("Unknown dependency: " + id);
    active.add(id);
    for (const child of deps.get(id)) visit(child);
    active.delete(id); seen.add(id);
  }
  visit("rh");
  for (const id of deps.keys()) {
    if (id==="balance" && !seen.has(id)) continue; // Optional analogy, not an RH proof input.
    if (!seen.has(id)) throw Error("Missing from RH dependencies: "+id);
  }
  if (!deps.has("balance") || seen.has("balance") || deps.get("balance").length)
    throw Error("AM–GM must remain a separate, self-contained analogy");
}
module.exports={validateGraph};
