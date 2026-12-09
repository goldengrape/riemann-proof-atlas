(() => {
"use strict";
const mountainRadius=1.22;
const radiusForHeight=h=>mountainRadius*Math.sqrt(1-Math.sqrt(h));
const phaseBase={F:.06,B1:.23,B2:.43,D:.65,S:.79};
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const hash=s=>{let h=2166136261;for(const c of s){h=Math.imul(h^c.charCodeAt(0),16777619)}return(h>>>0)/4294967296};
function model(course){
 // The optional analogy and post-proof GRH corollary are outside the ascent to RH.
 const rows=course.filter(r=>r[0]!=="balance"&&r[0]!=="grh-extension");
 const nodes=rows.map(r=>({id:r[0],phase:r[1],title:[r[2],r[3]],deps:r[4].filter(d=>d!=="balance"),text:(r[2]+" "+r[3]+" "+r[5]+" "+r[6]).toLowerCase()}));
 const by=Object.fromEntries(nodes.map(n=>[n.id,n]));
 const height=n=>{if(n.h!==undefined)return n.h;const dep=Math.max(0,...n.deps.filter(d=>by[d]).map(d=>height(by[d])+.042));return n.h=n.id==="rh"?1:Math.min(.94,Math.max(phaseBase[n.phase],dep))};
 nodes.forEach(height);
 const docs=nodes.map(n=>{const words=n.text.match(/[a-z]{3,}/g)||[];for(const segment of n.text.match(/[\u3400-\u9fff]+/g)||[])for(let i=0;i<segment.length-1;i++)words.push(segment.slice(i,i+2));return new Set(words)});
 const df=new Map();for(const words of docs)for(const w of words)df.set(w,(df.get(w)||0)+1);
 const weights=docs.map(words=>{const m=new Map();for(const w of words)if(df.get(w)<nodes.length*.55)m.set(w,Math.log((nodes.length+1)/(df.get(w)+1)));return m});
 const norms=weights.map(w=>Math.hypot(...w.values())||1);
 const links=[];
 for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
  const a=weights[i],b=weights[j];let dot=0;for(const [w,v] of a)dot+=v*(b.get(w)||0);
  const sim=dot/(norms[i]*norms[j]);if(sim>.065)links.push({i,j,sim});
 }
 const nearest=nodes.map((_,i)=>links.filter(l=>l.i===i||l.j===i).sort((a,b)=>b.sim-a.sim).slice(0,3));
 const semantic=new Map();for(const set of nearest)for(const l of set)semantic.set(l.i+":"+l.j,l);
 // Undirected affinity is for placement only; it never adds prerequisite edges.
 const count=nodes.length,index=new Map(nodes.map((n,i)=>[n.id,i]));
 const affinity=Array.from({length:count},()=>Array(count).fill(0));
 const add=(i,j,w)=>{affinity[i][j]+=w;affinity[j][i]+=w};
 nodes.forEach((n,i)=>n.deps.forEach(d=>{if(index.has(d))add(i,index.get(d),.7)}));
 for(const l of semantic.values())add(l.i,l.j,2*l.sim);
 for(let i=0;i<count;i++)for(let j=i+1;j<count;j++){
  const common=nodes[i].deps.filter(d=>nodes[j].deps.includes(d)).length;
  const union=new Set([...nodes[i].deps,...nodes[j].deps]).size;
  if(common)add(i,j,.6*common/union);
 }
 const degree=affinity.map(row=>row.reduce((a,b)=>a+b,0)),total=degree.reduce((a,b)=>a+b,0);
 let groups=nodes.map((_,i)=>({members:[i],degree:degree[i]}));
 // Greedy positive modularity gains: no preset disciplines or cluster count.
 for(;;){let gain=1e-10,pair=null;
  for(let i=0;i<groups.length;i++)for(let j=i+1;j<groups.length;j++){
   let cross=0;for(const u of groups[i].members)for(const v of groups[j].members)cross+=affinity[u][v];
   const delta=2*(cross/total-groups[i].degree*groups[j].degree/(total*total));
   if(delta>gain){gain=delta;pair=[i,j]}
  }
  if(!pair)break;const [i,j]=pair;groups[i]={members:[...groups[i].members,...groups[j].members],degree:groups[i].degree+groups[j].degree};groups.splice(j,1);
 }
 groups.sort((a,b)=>Math.min(...a.members)-Math.min(...b.members));
 const communities=groups.map((g,id)=>{
  g.members.forEach(i=>nodes[i].community=id);
  const representative=[...g.members].sort((i,j)=>g.members.reduce((s,k)=>s+affinity[j][k]-affinity[i][k],0))[0];
  const angle=2*Math.PI*hash(nodes[representative].id),r=.65;
  return {id,members:g.members.map(i=>nodes[i].id),representative:nodes[representative].id,title:nodes[representative].title,x:r*Math.cos(angle),z:r*Math.sin(angle)};
 });
 const groupWeights=communities.map(()=>communities.map(()=>0));
 for(let i=0;i<count;i++)for(let j=i+1;j<count;j++){const a=nodes[i].community,b=nodes[j].community;if(a!==b){groupWeights[a][b]+=affinity[i][j];groupWeights[b][a]+=affinity[i][j]}}
 for(let step=0;step<240;step++){
  const forces=communities.map(()=>({x:0,z:0}));
  for(let i=0;i<communities.length;i++)for(let j=i+1;j<communities.length;j++){
   const a=communities[i],b=communities[j],x=b.x-a.x,z=b.z-a.z,d=Math.hypot(x,z)||.001;
   const f=.003*groupWeights[i][j]*(d-.75)/d-.004/(d*d+.03);
   forces[i].x+=x*f;forces[i].z+=z*f;forces[j].x-=x*f;forces[j].z-=z*f;
  }
  communities.forEach((c,i)=>{c.x=clamp(c.x+forces[i].x-.004*c.x,-.95,.95);c.z=clamp(c.z+forces[i].z-.004*c.z,-.95,.95)});
 }
 const radii=nodes.map(n=>radiusForHeight(n.h));
 function place(n,radius,x,z){
  const angle=Math.hypot(x,z)>1e-9?Math.atan2(z,x):2*Math.PI*hash(n.id);
  n.x=radius*Math.cos(angle);
  n.z=radius*Math.sin(angle);
 }
 nodes.forEach((n,i)=>{
  const c=communities[n.community],angle=2*Math.PI*hash(n.id);
  place(n,radii[i],c.x+.15*Math.cos(angle),c.z+.15*Math.sin(angle));
 });
 for(let pass=0;pass<340;pass++){
  const dx=nodes.map(()=>0),dz=nodes.map(()=>0);
  for(let i=0;i<count;i++)for(let j=i+1;j<count;j++){
   const a=nodes[i],b=nodes[j],x=b.x-a.x,z=b.z-a.z,d=Math.hypot(x,z)||.001;
   const f=.012*affinity[i][j]*(d-.13-.35*Math.abs(a.h-b.h))/d-.000026/((d*d+.002)*d);
   dx[i]+=x*f;dz[i]+=z*f;dx[j]-=x*f;dz[j]-=z*f;
  }
  nodes.forEach((n,i)=>{
   const c=communities[n.community];
   const x=n.x+clamp(dx[i]+.018*(c.x-n.x),-.04,.04);
   const z=n.z+clamp(dz[i]+.018*(c.z-n.z),-.04,.04);
   place(n,radii[i],x,z);
  });
 }
 const modularity=groups.reduce((sum,g)=>{let internal=0;for(const i of g.members)for(const j of g.members)internal+=affinity[i][j];return sum+internal/total-(g.degree/total)**2},0);
 // The inverse contour radius fixes every course at its assigned height.
 const surface=(x,z)=>Math.max(0,1-(x*x+z*z)/(mountainRadius*mountainRadius))**2;
 return {nodes,by,surface,communities,modularity,similarityLinks:semantic.size};
}
const communityColors=["#297f7e","#af5a72","#5b68a8","#a07931","#b05e3e","#497c46","#78578d"];
const colors={F:"#85c6b0",B1:"#8bc8dd",B2:"#e6bf82",D:"#e79c94",S:"#f5da8e"};
function elevationColor(h){
 const stops=[[219,239,224],[110,183,157],[244,212,131],[214,135,102],[246,242,232]],t=clamp(h,0,1)*4,i=Math.min(3,Math.floor(t)),f=t-i;
 return `rgb(${stops[i].map((v,k)=>Math.round(v*(1-f)+stops[i+1][k]*f)).join(",")})`;
}
const terrainSize=96,terrainMin=-1.35,terrainStep=2.7/terrainSize;
function buildTerrain(data){
 const grid=Array.from({length:terrainSize+1},(_,j)=>Array.from({length:terrainSize+1},(_,i)=>{
  const x=terrainMin+i*terrainStep,z=terrainMin+j*terrainStep;
  return {x,z,y:data.surface(x,z)};
 }));
 const faces=[];
 for(let j=0;j<terrainSize;j++)for(let i=0;i<terrainSize;i++){
  const a=grid[j][i],b=grid[j][i+1],d=grid[j+1][i],e=grid[j+1][i+1];
  faces.push({vertices:[a,b,e],segments:[]},{vertices:[a,e,d],segments:[]});
 }
 const gridCoord=v=>(v-terrainMin)/terrainStep;
 const faceAt=(x,z)=>{
  const gx=gridCoord(x),gz=gridCoord(z),i=Math.floor(gx),j=Math.floor(gz);
  return faces[2*(j*terrainSize+i)+Number(gz-j>gx-i)];
 };
 const heightAt=(x,z)=>{
  const gx=gridCoord(x),gz=gridCoord(z),i=Math.floor(gx),j=Math.floor(gz);
  const u=gx-i,v=gz-j,a=grid[j][i].y,e=grid[j+1][i+1].y;
  return u>=v?(1-u)*a+(u-v)*grid[j][i+1].y+v*e:(1-v)*a+(v-u)*grid[j+1][i].y+u*e;
 };
 let edgeCount=0;
 for(const destination of data.nodes)for(const id of destination.deps){
  const from=data.by[id];if(!from)continue;
  edgeCount++;
  const startRadius=Math.hypot(from.x,from.z),endRadius=Math.hypot(destination.x,destination.z);
  const startAngle=Math.atan2(from.z,from.x);
  const angleDiff=Math.atan2(destination.z,destination.x)-startAngle;
  const turn=endRadius<1e-9?0:Math.atan2(Math.sin(angleDiff),Math.cos(angleDiff));
  const steps=Math.max(1,Math.ceil(Math.abs(turn)/.068));
  const foot=t=>{
   const radius=startRadius+(endRadius-startRadius)*t,angle=startAngle+turn*t;
   return {x:radius*Math.cos(angle),z:radius*Math.sin(angle)};
  };
  for(let step=0;step<steps;step++){
   const legStart=foot(step/steps),legEnd=foot((step+1)/steps);
   const point=t=>{
    const x=legStart.x+(legEnd.x-legStart.x)*t,z=legStart.z+(legEnd.z-legStart.z)*t;
    return {x,z,y:heightAt(x,z)+.005};
   };
   // Split at vertical, horizontal and diagonal triangle boundaries.
   const cuts=[0,1];
   function split(start,end){
    for(let boundary=Math.floor(Math.min(start,end))+1;boundary<Math.max(start,end);boundary++){
     const t=(boundary-start)/(end-start);if(t>0&&t<1)cuts.push(t);
    }
   }
   const ax=gridCoord(legStart.x),az=gridCoord(legStart.z),bx=gridCoord(legEnd.x),bz=gridCoord(legEnd.z);
   split(ax,bx);split(az,bz);split(ax-az,bx-bz);cuts.sort((a,b)=>a-b);
   for(let i=1;i<cuts.length;i++){
    const start=cuts[i-1],end=cuts[i];if(end-start<1e-9)continue;
    const mid=point((start+end)/2),arrow=.73*steps-step;
    faceAt(mid.x,mid.z).segments.push({
     from:id,to:destination.id,a:point(start),b:point(end),
     arrow:start<=arrow&&arrow<end?point(arrow):null
    });
   }
  }
 }
 return {faces,heightAt,edgeCount};
}
const states=new WeakMap();
function render(host,{lang,selected,done,onSelect}){
 let st=states.get(host);
 if(!st){
  const data=model(window.COURSE);host.className="course-mountain";
  host.innerHTML='<div class="mountain-head"><div><span class="mountain-kicker"></span><h3 class="mountain-title"></h3><p class="mountain-help"></p></div><div class="mountain-actions"><button type="button" data-action="reset"></button><button type="button" data-action="route"></button></div></div><div class="mountain-view"><canvas tabindex="0" role="img"></canvas><div class="mountain-tooltip" hidden></div></div><div class="mountain-communities"></div><p class="mountain-note"></p>';
  st={...data,terrain:buildTerrain(data),host,canvas:host.querySelector("canvas"),yaw:-.42,tilt:.7,zoom:1,hover:null,selected,lang,done,onSelect,route:true,points:[]};states.set(host,st);
  let drag=null;const c=st.canvas;
  c.addEventListener("pointerdown",e=>{drag={x:e.clientX,y:e.clientY,yaw:st.yaw,tilt:st.tilt,moved:false};c.setPointerCapture(e.pointerId)});
  c.addEventListener("pointermove",e=>{if(drag){const x=e.clientX-drag.x,y=e.clientY-drag.y;if(Math.abs(x)+Math.abs(y)>5)drag.moved=true;st.yaw=drag.yaw+x*.007;st.tilt=clamp(drag.tilt+y*.004,.25,1.18);draw(st)}else{const rect=c.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;st.hover=st.points.filter(p=>Math.hypot(p.u-x,p.v-y)<14).sort((a,b)=>a.dist-b.dist)[0]?.node||null;draw(st)}});
  c.addEventListener("pointerup",e=>{if(drag&&!drag.moved){const rect=c.getBoundingClientRect(),p=st.points.filter(p=>Math.hypot(p.u-(e.clientX-rect.left),p.v-(e.clientY-rect.top))<16).sort((a,b)=>a.dist-b.dist)[0];if(p)st.onSelect(p.node.id)}drag=null});
  c.addEventListener("pointerleave",()=>{if(!drag){st.hover=null;draw(st)}});
  c.addEventListener("wheel",e=>{e.preventDefault();st.zoom=clamp(st.zoom*Math.exp(-e.deltaY*.001),.65,2.4);draw(st)},{passive:false});
  c.addEventListener("keydown",e=>{if(e.key==="ArrowLeft"||e.key==="ArrowRight"){st.yaw+=(e.key==="ArrowLeft"?-.15:.15);draw(st);e.preventDefault()}if(e.key==="+"||e.key==="-"){st.zoom=clamp(st.zoom*(e.key==="+"?1.12:1/1.12),.65,2.4);draw(st);e.preventDefault()}});
  host.querySelector('[data-action="reset"]').onclick=()=>{st.yaw=-.42;st.tilt=.7;st.zoom=1;draw(st)};
  host.querySelector('[data-action="route"]').onclick=()=>{st.route=!st.route;labels(st);draw(st)};
  if(window.ResizeObserver)new ResizeObserver(()=>draw(st)).observe(host);
 }
 Object.assign(st,{lang,selected,done,onSelect});
 const legend=host.querySelector(".mountain-communities");legend.replaceChildren();
 for(const group of st.communities){const b=document.createElement("button");b.type="button";b.style.borderColor=communityColors[group.id%communityColors.length];b.textContent=group.title[lang]+" · "+group.members.length;b.title=(lang?"Community named by representative lesson: ":"以代表课程标识聚落：")+group.title[lang];b.onclick=()=>st.onSelect(group.representative);legend.append(b)}
 labels(st);draw(st);
}
function labels(st){const en=st.lang,host=st.host;host.querySelector(".mountain-kicker").textContent=en?"DIFFICULTY TERRAIN":"难度地形";host.querySelector(".mountain-title").textContent=en?"Choose your ascent":"选择自己的登山路线";host.querySelector(".mountain-help").textContent=en?"Drag to rotate · Scroll to zoom · Select a point to open its lesson":"拖动旋转 · 滚轮缩放 · 点击节点打开课程";host.querySelector('[data-action="reset"]').textContent=en?"Reset view":"复位视角";host.querySelector('[data-action="route"]').textContent=en?(st.route?"Hide route network":"Show route network"):(st.route?"隐藏路线网":"显示路线网");host.querySelector(".mountain-note").textContent=en?"Height is a heuristic difficulty score from course tiers and prerequisite chains; Lower difficulty places courses farther from the summit, and communities organize their positions around it. Node colors identify communities, named below by representative lessons. Terrain color encodes height; routes follow the surface, with arrows from prerequisites to successors. Routes touching the active lesson are highlighted.":"高度是按课程层级与前置链计算的启发式难度；难度越低越靠外；聚落决定节点围绕山顶的方位。节点颜色区分聚落，下方按钮以代表课程标识各组。色带从浅绿到金黄、赭红、雪白表示由低到高；路线沿曲面铺设，箭头从前置指向后继。当前节点的相邻路线以深色突出。"}
function draw(st){const c=st.canvas,box=c.parentElement,w=box.clientWidth,h=box.clientHeight;if(!w||!h)return;const dpr=Math.min(window.devicePixelRatio||1,2);if(c.width!==Math.round(w*dpr)||c.height!==Math.round(h*dpr)){c.width=Math.round(w*dpr);c.height=Math.round(h*dpr)}const ctx=c.getContext("2d");ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);ctx.fillStyle="#f7f8f4";ctx.fillRect(0,0,w,h);
 const scale=Math.min(w*.42,h*.47)*st.zoom,cy=h*.59;const project=(x,z,y)=>{const side=x*Math.cos(st.yaw)-z*Math.sin(st.yaw),depth=x*Math.sin(st.yaw)+z*Math.cos(st.yaw);return {u:w/2+side*scale,v:cy+(depth*Math.sin(st.tilt)-y*1.12)*scale,dist:depth}};
 const projectPoint=p=>project(p.x,p.z,p.y);
 const faces=st.terrain.faces.map(face=>{
  const points=face.vertices.map(projectPoint);
  return {face,points,depth:points.reduce((sum,p)=>sum+p.dist,0)};
 }).sort((a,b)=>a.depth-b.depth);
 const selected=st.hover?.id||st.selected;
 for(const {face,points:[a,b,c]} of faces){
  const y=face.vertices.reduce((sum,p)=>sum+p.y,0)/3;
  ctx.beginPath();ctx.moveTo(a.u,a.v);ctx.lineTo(b.u,b.v);ctx.lineTo(c.u,c.v);ctx.closePath();
  ctx.fillStyle=elevationColor(y);ctx.strokeStyle=ctx.fillStyle;ctx.lineWidth=.6;ctx.stroke();ctx.fill();
  if(!st.route)continue;
  for(const segment of face.segments){
   const active=segment.from===selected||segment.to===selected;
   const p=projectPoint(segment.a),q=projectPoint(segment.b);
   const color=active?"#203747":"#344e56";
   ctx.globalAlpha=active?.94:.34;
   ctx.beginPath();ctx.moveTo(p.u,p.v);ctx.lineTo(q.u,q.v);
   ctx.strokeStyle=color;ctx.lineWidth=active?2.1:1;ctx.lineCap="round";ctx.stroke();
   if(segment.arrow){
    const tip=projectPoint(segment.arrow),angle=Math.atan2(q.v-p.v,q.u-p.u),size=active?8:5;
    ctx.globalAlpha=active?1:.64;
    ctx.beginPath();ctx.moveTo(tip.u,tip.v);
    ctx.lineTo(tip.u-size*Math.cos(angle-.46),tip.v-size*Math.sin(angle-.46));
    ctx.lineTo(tip.u-size*Math.cos(angle+.46),tip.v-size*Math.sin(angle+.46));
    ctx.closePath();ctx.fillStyle=color;ctx.fill();
   }
   ctx.globalAlpha=1;
  }
 }
 st.points=st.nodes.map(node=>({node,...project(node.x,node.z,st.terrain.heightAt(node.x,node.z)+.015)})).sort((a,b)=>a.dist-b.dist);
 for(const p of st.points){const n=p.node,s=n.id===st.selected||n===st.hover,r=s?7:4.1;ctx.beginPath();ctx.arc(p.u,p.v,r,0,2*Math.PI);ctx.fillStyle=communityColors[n.community%communityColors.length];ctx.fill();ctx.strokeStyle=s?"#392b31":"#fff";ctx.lineWidth=s?2.6:1.4;ctx.stroke();if(st.done.has(n.id)){ctx.beginPath();ctx.arc(p.u,p.v,1.3,0,7);ctx.fillStyle="#253a39";ctx.fill()}}
 const focus=st.hover||st.by[st.selected];if(focus){const p=st.points.find(p=>p.node===focus);if(p){ctx.font="600 13px system-ui";const title=focus.title[st.lang],tw=ctx.measureText(title).width,x=clamp(p.u-tw/2-9,8,w-tw-26),y=clamp(p.v-39,15,h-32);ctx.fillStyle="rgba(24,43,43,.94)";ctx.fillRect(x,y,tw+18,27);ctx.fillStyle="#fff";ctx.fillText(title,x+9,y+18)}}
 const tip=st.host.querySelector(".mountain-tooltip");if(st.hover){tip.hidden=false;tip.textContent=(st.lang?"Difficulty ":"难度估计 ")+(st.hover.h*10).toFixed(1)+" / 10 · "+st.hover.title[st.lang]}else tip.hidden=true;
}
window.buildMountainModel=model;
window.buildMountainTerrain=buildTerrain;
window.renderCourseMountain=render;
})();
