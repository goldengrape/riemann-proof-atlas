(() => {
"use strict";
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
 for(const n of nodes){const angle=2*Math.PI*hash(n.id),radius=.08+.89*(1-n.h);n.x=radius*Math.cos(angle);n.z=radius*Math.sin(angle)}
 for(let pass=0;pass<240;pass++){
  const dx=nodes.map(()=>0),dz=nodes.map(()=>0);
  const pull=(i,j,target,k)=>{const a=nodes[i],b=nodes[j],x=b.x-a.x,z=b.z-a.z,d=Math.hypot(x,z)||.001,f=k*(d-target)/d;dx[i]+=x*f;dz[i]+=z*f;dx[j]-=x*f;dz[j]-=z*f};
  nodes.forEach((n,i)=>{for(const d of n.deps){const j=nodes.indexOf(by[d]);if(j>=0)pull(i,j,.14+.56*Math.abs(n.h-nodes[j].h),.017)}});
  for(const l of semantic.values())pull(l.i,l.j,.08+.35*(1-l.sim),.004*l.sim);
  for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
   const a=nodes[i],b=nodes[j],x=a.x-b.x,z=a.z-b.z,d2=x*x+z*z+.003,f=.00027/(d2*Math.sqrt(d2));dx[i]+=x*f;dz[i]+=z*f;dx[j]-=x*f;dz[j]-=z*f;
  }
  nodes.forEach((n,i)=>{if(n.id==="rh"){n.x=0;n.z=0;return}const r=Math.hypot(n.x,n.z)||.001,target=.08+.89*(1-n.h),f=.1*(target-r)/r;n.x=clamp(n.x+dx[i]+n.x*f,-1,1);n.z=clamp(n.z+dz[i]+n.z*f,-1,1)});
 }
 // Shepard interpolation passes through each course node and stays within [min(h), max(h)].
 const surface=(x,z)=>{let sum=.008,weighted=.008*.025;for(const n of nodes){const d2=(n.x-x)**2+(n.z-z)**2;if(d2<1e-9)return n.h;const w=1/(d2*d2+.000035);sum+=w;weighted+=w*n.h}return weighted/sum};
 return {nodes,by,surface,similarityLinks:semantic.size};
}
const colors={F:"#85c6b0",B1:"#8bc8dd",B2:"#e6bf82",D:"#e79c94",S:"#f5da8e"};
const states=new WeakMap();
function render(host,{lang,selected,done,onSelect}){
 let st=states.get(host);
 if(!st){
  const data=model(window.COURSE);host.className="course-mountain";
  host.innerHTML='<div class="mountain-head"><div><span class="mountain-kicker"></span><h3 class="mountain-title"></h3><p class="mountain-help"></p></div><div class="mountain-actions"><button type="button" data-action="reset"></button><button type="button" data-action="route"></button></div></div><div class="mountain-view"><canvas tabindex="0" role="img"></canvas><div class="mountain-tooltip" hidden></div></div><p class="mountain-note"></p>';
  st={...data,host,canvas:host.querySelector("canvas"),yaw:-.42,tilt:.7,zoom:1,hover:null,selected,lang,done,onSelect,route:true,points:[]};states.set(host,st);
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
 Object.assign(st,{lang,selected,done,onSelect});labels(st);draw(st);
}
function labels(st){const en=st.lang,host=st.host;host.querySelector(".mountain-kicker").textContent=en?"DIFFICULTY TERRAIN":"难度地形";host.querySelector(".mountain-title").textContent=en?"Choose your ascent":"选择自己的登山路线";host.querySelector(".mountain-help").textContent=en?"Drag to rotate · Scroll to zoom · Select a point to open its lesson":"拖动旋转 · 滚轮缩放 · 点击节点打开课程";host.querySelector('[data-action="reset"]').textContent=en?"Reset view":"复位视角";host.querySelector('[data-action="route"]').textContent=en?(st.route?"Hide prerequisites":"Show prerequisites"):(st.route?"隐藏前置路径":"显示前置路径");host.querySelector(".mountain-note").textContent=en?"Height is a heuristic difficulty score from course tiers and prerequisite chains; horizontal distance blends text similarity and prerequisite links. The RH summit excludes the optional analogy and GRH corollary.":"高度是按课程层级与前置链计算的启发式难度；水平距离结合文字相似度与依赖关系。山顶为 RH，选读类比和 GRH 推论不计入登山路线。"}
function draw(st){const c=st.canvas,box=c.parentElement,w=box.clientWidth,h=box.clientHeight;if(!w||!h)return;const dpr=Math.min(window.devicePixelRatio||1,2);if(c.width!==Math.round(w*dpr)||c.height!==Math.round(h*dpr)){c.width=Math.round(w*dpr);c.height=Math.round(h*dpr)}const ctx=c.getContext("2d");ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);ctx.fillStyle="#f7f8f4";ctx.fillRect(0,0,w,h);
 const scale=Math.min(w*.42,h*.47)*st.zoom,cy=h*.59;const project=(x,z,y)=>{const side=x*Math.cos(st.yaw)-z*Math.sin(st.yaw),depth=x*Math.sin(st.yaw)+z*Math.cos(st.yaw);return {u:w/2+side*scale,v:cy+(depth*Math.sin(st.tilt)-y*1.12)*scale,dist:depth}};
 const N=39,verts=[];for(let j=0;j<=N;j++){const row=[];for(let i=0;i<=N;i++){const x=-1+2*i/N,z=-1+2*j/N,r=Math.hypot(x,z),y=r>1.04?0:st.surface(x,z)*clamp((1.07-r)/.12,0,1);row.push({...project(x,z,y),y})}verts.push(row)}
 const faces=[];for(let j=0;j<N;j++)for(let i=0;i<N;i++){const a=verts[j][i],b=verts[j][i+1],d=verts[j+1][i],e=verts[j+1][i+1];faces.push([a,b,e],[a,e,d])}faces.sort((a,b)=>(a[0].dist+a[1].dist+a[2].dist)-(b[0].dist+b[1].dist+b[2].dist));
 for(const f of faces){const y=(f[0].y+f[1].y+f[2].y)/3,light=clamp(75-y*35,29,75);ctx.beginPath();ctx.moveTo(f[0].u,f[0].v);ctx.lineTo(f[1].u,f[1].v);ctx.lineTo(f[2].u,f[2].v);ctx.closePath();ctx.fillStyle=`hsl(${148-y*111} 29% ${light}%)`;ctx.fill()}
 const active=new Set();function trace(id){if(active.has(id))return;active.add(id);st.by[id]?.deps.forEach(trace)}if(st.route)trace(st.selected);
 for(const n of st.nodes){const p=project(n.x,n.z,n.h+.012);for(const dep of n.deps){const a=st.by[dep];if(!a)continue;const q=project(a.x,a.z,a.h+.012),highlight=active.has(n.id)&&active.has(dep);ctx.beginPath();ctx.moveTo(q.u,q.v);ctx.lineTo(p.u,p.v);ctx.strokeStyle=highlight?"rgba(102,45,42,.92)":"rgba(36,67,65,.19)";ctx.lineWidth=highlight?2.3:1;ctx.stroke()}}
 st.points=st.nodes.map(node=>({node,...project(node.x,node.z,node.h+.015)})).sort((a,b)=>a.dist-b.dist);
 for(const p of st.points){const n=p.node,s=n.id===st.selected||n===st.hover,r=s?7:4.1;ctx.beginPath();ctx.arc(p.u,p.v,r,0,2*Math.PI);ctx.fillStyle=colors[n.phase];ctx.fill();ctx.strokeStyle=s?"#392b31":"#fff";ctx.lineWidth=s?2.6:1.4;ctx.stroke();if(st.done.has(n.id)){ctx.beginPath();ctx.arc(p.u,p.v,1.3,0,7);ctx.fillStyle="#253a39";ctx.fill()}}
 const focus=st.hover||st.by[st.selected];if(focus){const p=st.points.find(p=>p.node===focus);if(p){ctx.font="600 13px system-ui";const title=focus.title[st.lang],tw=ctx.measureText(title).width,x=clamp(p.u-tw/2-9,8,w-tw-26),y=clamp(p.v-39,15,h-32);ctx.fillStyle="rgba(24,43,43,.94)";ctx.fillRect(x,y,tw+18,27);ctx.fillStyle="#fff";ctx.fillText(title,x+9,y+18)}}
 const tip=st.host.querySelector(".mountain-tooltip");if(st.hover){tip.hidden=false;tip.textContent=(st.lang?"Difficulty ":"难度估计 ")+(st.hover.h*10).toFixed(1)+" / 10 · "+st.hover.title[st.lang]}else tip.hidden=true;
}
window.buildMountainModel=model;
window.renderCourseMountain=render;
})();
