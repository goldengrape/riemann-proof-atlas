"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const context={window:{}};
vm.runInNewContext(fs.readFileSync("docs/data.js","utf8"),context);
vm.runInNewContext(fs.readFileSync("docs/mountain.js","utf8"),context);
const build=context.window.buildMountainModel;
const a=build(context.window.COURSE),b=build(context.window.COURSE);
assert.equal(a.nodes.length,84);
assert.equal(a.by.rh.h,1);
assert.ok(a.communities.length>1&&a.communities.length<20,"expected nontrivial communities");
assert.ok(a.modularity>0,"communities must improve modularity over one group");
assert.equal(new Set(a.communities.flatMap(g=>g.members)).size,a.nodes.length);
assert.equal(a.communities.reduce((s,g)=>s+g.members.length,0),a.nodes.length);
assert.ok(a.similarityLinks>70,"semantic placement should connect related lessons");
for(const n of a.nodes){
 assert.ok(Number.isFinite(n.x)&&Number.isFinite(n.z)&&Number.isFinite(n.h));
 assert.ok(n.h>=0&&n.h<=1);
 assert.ok(a.communities[n.community].members.includes(n.id));
 assert.ok(Math.abs(a.surface(n.x,n.z)-n.h)<1e-8,`surface misses ${n.id}`);
 assert.deepEqual([n.x,n.z,n.h],[b.by[n.id].x,b.by[n.id].z,b.by[n.id].h],`unstable layout for ${n.id}`);
 for(const d of n.deps)if(a.by[d])assert.ok(n.h>a.by[d].h,`${d} does not climb to ${n.id}`);
}
for(let x=-1.3;x<=1.3;x+=.08)for(let z=-1.3;z<=1.3;z+=.08){const h=a.surface(x,z);assert.ok(Number.isFinite(h)&&h>=0&&h<=1,"terrain overshoot")}
assert.ok(!a.by.balance&&!a.by["grh-extension"]);
console.log(`Mountain model: ${a.nodes.length} nodes, ${a.similarityLinks} semantic links, monotone dependency ascent and exact node heights passed.`);
