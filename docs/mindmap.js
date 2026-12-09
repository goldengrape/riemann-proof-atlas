(() => {
"use strict";
const ns="http://www.w3.org/2000/svg";
const states=new WeakMap();
const copy={
 label:["黎曼证明依赖脑图","Riemann proof dependency map"],
 badge:["交互式图谱","INTERACTIVE ATLAS"],
 title:["证明结构脑图","The shape of the proof"],
 instruction:["拖动浏览图谱，点 + 展开依赖，点卡片学习。","Drag to explore. Use + for dependencies, or open a lesson by selecting its card."],
 count:["证明图已显示","Proof graph"],
 focus:["沿当前节点","Focus selected"],
 two:["展开两层","2 tiers"],step:["+1 层","+1 tier"],
 all:["展开全部","Expand all"], overview:["收回主干","Main branches"],
 fit:["适配视图","Fit diagram"], plus:["放大","Zoom in"], minus:["缩小","Zoom out"], reset:["复位","Reset"],
 svg:["交互式依赖图。方向键平移，+／− 缩放，0 复位。","Interactive dependency map. Arrow keys pan, +/− zoom, 0 resets."],
 active:["正在学习","Current lesson"],
 expand:["展开依赖：","Expand dependencies for "], collapse:["收起依赖：","Collapse dependencies for "],
 leaf:["打开课程：","Open lesson: "], more:["选读类比（非证明依赖）：","Optional analogy (not a proof dependency): "],
 legendF:["大一基础","Foundations"],legendB1:["分析桥梁","Analytic bridges"],legendB2:["算术自守","Arithmetic & automorphic"],legendD:["研究级","Research level"],legendS:["证明主线","Proof spine"],
 cross:["虚线箭头：指向交叉前置依赖","Dashed arrow: points to cross-prerequisite"]
};
function S(tag,attrs={},content){
 const e=document.createElementNS(ns,tag);
 for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
 if(content!==undefined)e.textContent=content;
 return e;
}
function H(tag,classes,content){
 const e=document.createElement(tag);
 if(classes)e.className=classes;
 if(content!==undefined)e.textContent=content;
 return e;
}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function initialize(host){
 const meta=new Map(window.COURSE.map(n=>[n[0],{id:n[0],level:n[1],title:[n[2],n[3]],deps:n[4]}]));
 if(!meta.has("rh"))return;
 // A breadth-first spanning tree keeps each theorem in one place. Shared
 // prerequisites retain their true relationship as focus-sensitive dashed edges.
 // Post-RH corollary (grh-extension) sits above RH rather than acting as its prerequisite.
 const parents=new Map([["rh",null]]), children=new Map();
 const queue=["rh"];
 for(let i=0;i<queue.length;i++){
  const id=queue[i], kids=[];
  for(const k of meta.get(id).deps){
   if(meta.has(k)&&k!=="grh-extension"&&!parents.has(k)){parents.set(k,id);kids.push(k);queue.push(k);}
  }
  children.set(id,kids);
 }
 const isCorollary=id=>id==="grh-extension"&&meta.has("grh-extension");
 if(isCorollary("grh-extension")){parents.set("grh-extension","rh");children.set("grh-extension",[]);}
 const aside=[...meta.keys()].filter(id=>!parents.has(id));
 const graphSize=meta.size-aside.length;
 const initial=()=>new Set(["rh"]);
 const st={meta,parents,children,aside,graphSize,expanded:initial(),lang:0,selected:null,done:new Set(),onSelect:null,w:900,h:600,z:1,tx:0,ty:0,poses:new Map(),visible:[],pointers:new Map(),manual:false};
 states.set(host,st);
 host.classList.add("rh-mindmap");
 const top=H("div","mm-header"), intro=H("div","mm-intro"), eyebrow=H("div","mm-kicker"), heading=H("h3","mm-title"), hint=H("p","mm-hint");
 intro.append(eyebrow,heading,hint);top.append(intro);
 const main=H("div","mm-main");
 const canvas=S("svg",{class:"mm-canvas",tabindex:"0",role:"group",preserveAspectRatio:"xMidYMid meet"});
 const defs=S("defs");
 const marker=S("marker",{id:"mm-cross-arrow",viewBox:"0 0 10 8",refX:"8",refY:"4",markerWidth:"6.5",markerHeight:"5.5",orient:"auto-start-reverse"});
 marker.append(S("path",{d:"M0 0 L10 4 L0 8 z",fill:"#ffc588"}));
 const cMarker=S("marker",{id:"mm-cor-arrow",viewBox:"0 0 10 8",refX:"8",refY:"4",markerWidth:"6.5",markerHeight:"5.5",orient:"auto"});
 cMarker.append(S("path",{d:"M0 0 L10 4 L0 8 z",fill:"#f4a8d0"}));
 defs.append(marker,cMarker);
 const graph=S("g"), edges=S("g",{class:"mm-edges","aria-hidden":"true"}), items=S("g",{class:"mm-items"});
 graph.append(edges,items);canvas.append(defs,graph);
 const hud=H("div","mm-hud"), count=H("span","mm-count"), zoom=H("div","mm-zoom");
 function makeButton(box,label,symbol,act){
  const b=H("button","mm-button",symbol);
  b.type="button"; b.dataset.label=label;
  b.addEventListener("click",act);box.append(b);return b;
 }
 const tools=H("div","mm-controls");
 const overview=makeButton(tools,"overview","",()=>{st.expanded=initial();layout();fit(false)});
 const two=makeButton(tools,"two","",()=>{
  st.expanded=new Set(["rh",...(children.get("rh")||[]).filter(k=>children.get(k)?.length)]);
  layout();fit(false);
 });
 const stepBtn=makeButton(tools,"step","",()=>{
  const frontier=st.visible.filter(k=>!isCorollary(k)&&children.get(k)?.length&&!st.expanded.has(k));
  if(!frontier.length)return;
  for(const k of frontier)st.expanded.add(k);
  layout();fit(false);
 });
 const exp=makeButton(tools,"all","",()=>{st.expanded=new Set([...children].filter(([k,a])=>!isCorollary(k)&&a.length).map(([k])=>k));layout();fit(true)});
 const focus=makeButton(tools,"focus","",()=>{
  if(!st.selected)return;
  expose(st.selected);
  layout();
  center(st.selected,Math.max(st.z,.84));
 });
 makeButton(zoom,"minus","−",()=>zoomFrom(st.z/1.23,st.w/2,st.h/2));
 makeButton(zoom,"plus","+",()=>zoomFrom(st.z*1.23,st.w/2,st.h/2));
 makeButton(zoom,"fit","⊙",()=>fit(true));
 hud.append(count,zoom);main.append(canvas,hud);
 const foot=H("div","mm-foot"), key=H("div","mm-key"), cross=H("span","mm-cross"), extra=H("div","mm-extra");
 for(const level of ["F","B1","B2","D","S"]){const l=H("span","mm-level-key mm-level-"+level);l.dataset.label="legend"+level;key.append(l);}
 key.append(cross);foot.append(key,extra);host.replaceChildren(top,tools,main,foot);
 const tr=k=>window.atlasLocale.translate("map",k,copy[k],st.lang);
 const title=id=>window.atlasLocale.title(id,meta.get(id).title,st.lang);
 const glyphW=str=>Array.from(str).reduce((a,c)=>a+(/[\u3000-\u9fff\uff00-\uffef]/.test(c)?1.04:/[MW@mw]/.test(c)?.9:/[A-Z]/.test(c)?.74:/[ ilItj.,’'()1:]/.test(c)?.36:.65),0);
 const trimTo=(s,cap)=>{
  let out=s.trim();
  if(glyphW(out)<=cap)return out;
  const chars=Array.from(out);
  while(chars.length>2&&glyphW(chars.join("")+"…")>cap)chars.pop();
  return chars.join("").trimEnd()+"…";
 };
 const tokZh=s=>Array.from(s.matchAll(/[\p{Script=Latin}0-9_]+(?:[’'\-–—./][\p{Script=Latin}0-9_]+)*|\s+|[^\s]/gu),m=>m[0]);
 const splitTwo=(units,joiner,cap,isZh)=>{
  let best=null, bestScore=Infinity;
  for(let i=1;i<units.length;i++){
   const l=units.slice(0,i).join(joiner).trim(), r=units.slice(i).join(joiner).trim();
   if(!l||!r)continue;
   if(isZh&&(Array.from(l).length<2||Array.from(r).length<2))continue;
   const lw=glyphW(l), rw=glyphW(r);
   const over=(lw>cap?(lw-cap)*8:0)+(rw>cap?(rw-cap)*6:0);
   let pen=0;
   if(isZh){
    if(/[：、，）)]$/.test(r[0]))pen+=10;
    if(/[：、，与和及]$/.test(l))pen-=1.4;
    if(/^的/.test(r))pen+=1.6;
   }
   const score=Math.abs(lw-rw)+over+pen;
   if(score<bestScore){bestScore=score;best=[l,r];}
  }
  return best;
 };
 const showTitle=(id,w,has=false)=>{
  const full=title(id);
  const isMob=st.w<610, fontPx=isMob?11.5:12.2, rightPad=has?24:14, cap=(w-24-rightPad)/fontPx;
  if(glyphW(full)<=cap)return [full];
  if(window.atlasLocale.packs[st.lang].source===1){
   const words=full.split(/\s+/);
   const two=words.length>=2?splitTwo(words," ",cap,false):null;
   if(two&&glyphW(two[0])<=cap&&glyphW(two[1])<=cap)return two;
   if(isMob&&words.length>=3){
    const lines=[];let cur="";
    for(const wd of words){
     const cand=cur?cur+" "+wd:wd;
     if(cur&&glyphW(cand)>cap&&lines.length<2){lines.push(cur);cur=wd;}
     else cur=cand;
    }
    if(cur)lines.push(cur);
    if(lines.length<=3)return lines.map(x=>trimTo(x,cap));
   }
   return two?[trimTo(two[0],cap),trimTo(two[1],cap)]:[trimTo(full,cap)];
  }
  const toks=tokZh(full);
  const two=toks.length>=3?splitTwo(toks,"",cap,true):null;
  if(two&&glyphW(two[0])<=cap&&glyphW(two[1])<=cap)return two;
  if(isMob&&toks.length>=5){
   const lines=[];let cur="";
   for(const tk of toks){
    const cand=cur+tk;
    if(cur.trim()&&glyphW(cand.trim())>cap&&lines.length<2&&Array.from(cur.trim()).length>=2){
     lines.push(cur.trim());cur=tk.trimStart();
    }else cur=cand;
   }
   if(cur.trim())lines.push(cur.trim());
   if(lines.length<=3&&lines.every(l=>Array.from(l).length>=2))return lines.map(x=>trimTo(x,cap));
  }
  return two?[trimTo(two[0],cap),trimTo(two[1],cap)]:[trimTo(full,cap)];
 };
 function updateText(){
  host.setAttribute("aria-label",tr("label"));
  heading.textContent=tr("title");eyebrow.textContent=tr("badge"); hint.textContent=tr("instruction");cross.textContent=tr("cross");canvas.setAttribute("aria-label",tr("svg"));
  for(const b of host.querySelectorAll("[data-label]")){
   const v=tr(b.dataset.label);b.setAttribute("aria-label",v);b.title=v;
   if(!b.closest(".mm-zoom"))b.textContent=v;
  }
  extra.replaceChildren();
  if(aside.length){
   extra.append(H("span","mm-extra-label",tr("more")));
   for(const id of aside){
    const a=H("a",st.selected===id?"is-active":"",title(id));a.href="#node-"+id;
    if(st.selected===id)a.setAttribute("aria-current","true");
    a.addEventListener("click",e=>{e.preventDefault();st.onSelect?.(id)});
    extra.append(a);
   }
  }
  focus.disabled=!parents.has(st.selected);
 }
 function transform(){
  graph.setAttribute("transform","translate("+st.tx+" "+st.ty+") scale("+st.z+")");
  canvas.dataset.zoom=st.z.toFixed(4);
 }
 function zoomFrom(z,x,y){
  const old=st.z;z=clamp(z,.08,2.75);
  st.tx=x-(x-st.tx)*z/old;st.ty=y-(y-st.ty)*z/old;st.z=z;transform();
 }
 function center(id,z=st.z){
  const p=st.poses.get(id);if(!p)return;
  st.z=clamp(z,.08,2.75);st.tx=st.w/2-p.x*st.z;st.ty=st.h/2-p.y*st.z;transform();
 }
 function fit(all){
  const ps=st.visible.map(id=>st.poses.get(id));
  if(!ps.length)return;
  const hh=(st.nodeH||48)/2+4, nw=(st.nodeW||236)/2;
  const left=Math.min(...ps.map(p=>p.x-nw)),right=Math.max(...ps.map(p=>p.x+nw));
  const min=Math.min(...ps.map(p=>p.y-hh)),max=Math.max(...ps.map(p=>p.y+hh));
  const margin=st.w<500?18:40;
  const fitZ=Math.min((st.w-margin*2)/Math.max(1,right-left),(st.h-70)/Math.max(1,max-min),1.16);
  st.z=clamp(fitZ,all?.08:.54,1.16);
  st.tx=st.w/2-st.z*(left+right)/2;
  st.ty=st.h*.47-st.z*(min+max)/2;
  canvas.dataset.bboxAspect=((right-left)/Math.max(1,max-min)).toFixed(4);
  transform();
 }
 function expose(id){for(let parent=parents.get(id);parent;parent=parents.get(parent))st.expanded.add(parent);}
 function revealToggle(id,oldPoint){
  if(st.expanded.has(id))st.expanded.delete(id);else st.expanded.add(id);
  const old=st.poses.get(id);
  layout(id);
  const now=st.poses.get(id);
  if(old&&now){st.tx+=(old.x-now.x)*st.z;st.ty+=(old.y-now.y)*st.z;}
  if(st.expanded.has(id)&&now){
   const hh=(st.nodeH||48)/2;
   const group=[id,...children.get(id),...(id==="rh"&&isCorollary("grh-extension")?["grh-extension"]:[])]
    .filter(k=>st.poses.has(k)).map(k=>st.poses.get(k));
   const minX=Math.min(...group.map(p=>p.x-st.nodeW/2)), maxX=Math.max(...group.map(p=>p.x+st.nodeW/2));
   const minY=Math.min(...group.map(p=>p.y-hh-6)), maxY=Math.max(...group.map(p=>p.y+hh+10));
   const availW=Math.max(120,st.w-32), availH=Math.max(120,st.h-74);
   if((maxX-minX)*st.z>availW||(maxY-minY)*st.z>availH){
    const subZ=clamp(Math.min(availW/Math.max(1,maxX-minX),availH/Math.max(1,maxY-minY)),.34,st.z);
    if(subZ<st.z){
     const sx=now.x*st.z+st.tx, sy=now.y*st.z+st.ty;
     st.z=subZ;st.tx=sx-now.x*st.z;st.ty=sy-now.y*st.z;
    }
   }
   const sLeft=minX*st.z+st.tx, sRight=maxX*st.z+st.tx;
   const sTop=minY*st.z+st.ty, sBot=maxY*st.z+st.ty;
   if(sRight-sLeft<=availW){
    if(sLeft<16)st.tx+=16-sLeft;
    else if(sRight>st.w-16)st.tx+=st.w-16-sRight;
   }else st.tx=st.w/2-st.z*(minX+maxX)/2;
   if(sBot>st.h-64)st.ty+=st.h-64-sBot;
   if(minY*st.z+st.ty<16)st.ty+=16-(minY*st.z+st.ty);
  }
  transform();
  if(oldPoint)items.querySelector('[data-toggle="'+id+'"]')?.focus({preventScroll:true});
 }
 function permsUpTo5(n){
  if(n<=1)return [[0]];
  if(n>5)return [Array.from({length:n},(_,i)=>i)];
  const out=[], cur=[], used=new Array(n).fill(false);
  (function gen(){
   if(cur.length===n){out.push(cur.slice());return;}
   for(let i=0;i<n;i++){if(!used[i]){used[i]=true;cur.push(i);gen();cur.pop();used[i]=false;}}
  })();
  return out;
 }
 function layout(keepFocus=null){
  st.nodeW=st.w<610?186:236;
  st.nodeH=st.w<610?54:48;
  const hh=st.nodeH/2;
  const colStep=st.nodeW+(st.w<610?30:38), rowStep=st.nodeH+(st.w<610?10:10);
  const poses=new Map(), visible=[];
  function packSubtree(id,d){
   visible.push(id);
   const kids=st.expanded.has(id)?children.get(id):[];
   if(!kids.length){
    poses.set(id,{x:d*colStep,y:0});
    return {yRoot:0,minMap:new Map([[d,0]]),maxMap:new Map([[d,0]]),nodes:[id]};
   }
   const subs=kids.map(k=>packSubtree(k,d+1));
   const perms=permsUpTo5(subs.length);
   let bestPerm=perms[0], bestShifts=null, bestMin=null, bestMax=null, bestSpan=Infinity;
   for(const perm of perms){
    const cMin=new Map(subs[perm[0]].minMap), cMax=new Map(subs[perm[0]].maxMap);
    let lastYr=subs[perm[0]].yRoot;
    const shifts=[0];
    for(let idx=1;idx<perm.length;idx++){
     const s=subs[perm[idx]];
     let sh=(lastYr+rowStep)-s.yRoot;
     for(const [L,val] of s.minMap){
      if(cMax.has(L))sh=Math.max(sh,cMax.get(L)+rowStep-val);
     }
     shifts.push(sh);
     lastYr=s.yRoot+sh;
     for(const [L,val] of s.minMap)cMin.set(L,Math.min(cMin.get(L)??Infinity,val+sh));
     for(const [L,val] of s.maxMap)cMax.set(L,Math.max(cMax.get(L)??-Infinity,val+sh));
    }
    const span=Math.max(...cMax.values())-Math.min(...cMin.values());
    if(span<bestSpan-1e-6){bestSpan=span;bestPerm=perm;bestShifts=shifts;bestMin=cMin;bestMax=cMax;}
   }
   const childYs=[], allNodes=[];
   for(let j=0;j<bestPerm.length;j++){
    const s=subs[bestPerm[j]], sh=bestShifts[j];
    if(sh!==0)for(const nid of s.nodes)poses.get(nid).y+=sh;
    childYs.push(s.yRoot+sh);
    allNodes.push(...s.nodes);
   }
   const yU=0.5*(childYs[0]+childYs[childYs.length-1]);
   poses.set(id,{x:d*colStep,y:yU});
   bestMin.set(d,Math.min(bestMin.get(d)??Infinity,yU));
   bestMax.set(d,Math.max(bestMax.get(d)??-Infinity,yU));
   allNodes.push(id);
   return {yRoot:yU,minMap:bestMin,maxMap:bestMax,nodes:allNodes};
  }
  packSubtree("rh",0);
  const rhPos=poses.get("rh");
  for(const p of poses.values()){p.x-=rhPos.x;p.y-=rhPos.y;}
  if(isCorollary("grh-extension")){
   visible.unshift("grh-extension");
   poses.set("grh-extension",{x:0,y:-rowStep*1.28});
  }
  st.poses=poses;st.visible=visible;st.colStep=colStep;
  drawEdges();
  items.replaceChildren();
  for(const id of visible){
   const m=meta.get(id),p=poses.get(id),has=!isCorollary(id)&&children.get(id).length>0;
   const studied=st.done.has(id);
   const n=S("g",{transform:"translate("+p.x+" "+p.y+")",class:"mm-node mm-level-"+m.level+(id==="rh"?" mm-root":"")+(isCorollary(id)?" mm-corollary":"")+(id===st.selected?" mm-selected":"")+(studied?" mm-studied":"")});
   const a=S("a",{href:"#node-"+id,tabindex:"0",class:"mm-node-link","data-id":id,"aria-label":tr("leaf")+title(id)});
   if(id===st.selected)a.setAttribute("aria-current","true");
   a.append(S("title",{},title(id)));
   a.append(S("rect",{x:-st.nodeW/2,y:-hh,width:st.nodeW,height:st.nodeH,rx:11,class:"mm-card"}));
   if(studied){
    a.append(S("circle",{cx:-st.nodeW/2+13,cy:0,r:7,class:"mm-studied-badge"}));
    a.append(S("text",{x:-st.nodeW/2+13,y:3.5,"text-anchor":"middle",class:"mm-studied-mark","aria-hidden":"true"},"✓"));
   }else{
    a.append(S("circle",{cx:-st.nodeW/2+13,cy:0,r:3.5,class:"mm-status"}));
   }
   const caption=showTitle(id,st.nodeW,has), text=S("text",{class:"mm-text"});
   const yOff=i=>caption.length===1?4.2:caption.length===2?-4+16*i:-11+14.5*i;
   caption.forEach((line,i)=>text.append(S("tspan",{x:-st.nodeW/2+24,y:yOff(i)},line)));
   a.append(text);
   a.addEventListener("click",e=>{e.preventDefault();if(performance.now()-(st.draggedAt||0)>220)st.onSelect?.(id)});
   a.addEventListener("pointerenter",()=>drawEdges(id));a.addEventListener("pointerleave",()=>drawEdges());
   a.addEventListener("focus",()=>{ensureInView(id);drawEdges(id)});a.addEventListener("blur",()=>drawEdges());
   n.append(a);
   if(has){
    const enabled=st.expanded.has(id), label=tr(enabled?"collapse":"expand")+title(id);
    const toggle=S("g",{role:"button",tabindex:"0","aria-label":label,"aria-expanded":String(enabled),"data-toggle":id,class:"mm-toggle",transform:"translate("+(st.nodeW/2-1)+" 0)"});
    toggle.append(S("circle",{r:19,fill:"transparent"}),S("circle",{r:10,class:"mm-toggle-bg"}),S("text",{"text-anchor":"middle",y:4.2,class:"mm-toggle-text"},enabled?"−":"+"));
    toggle.addEventListener("click",e=>{e.preventDefault();revealToggle(id,e.detail===0)});
    toggle.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();revealToggle(id,true);}});
    toggle.addEventListener("focus",()=>ensureInView(id));
    n.append(toggle);
   }
   items.append(n);
  }
  count.textContent=tr("count")+" "+visible.length+" / "+graphSize;
  exp.setAttribute("aria-pressed",String(visible.length===graphSize));
  const hasMore=visible.some(k=>!isCorollary(k)&&children.get(k)?.length&&!st.expanded.has(k));
  stepBtn.disabled=!hasMore;
  if(keepFocus)items.querySelector('[data-toggle="'+keepFocus+'"]')?.classList.add("mm-recent");
 }
 function ensureInView(id){
  const p=st.poses.get(id);if(!p)return;
  const x=p.x*st.z+st.tx,y=p.y*st.z+st.ty,w=st.nodeW*st.z/2,h=(st.nodeH||48)*st.z/2;
  if(x-w<12||x+w>st.w-12||y-h<14||y+h>st.h-58)center(id,Math.max(st.z,.77));
 }
 function drawEdges(hov){
  const fs=hov||st.selected, list=[], path=new Set();
  for(let id=fs;id;id=parents.get(id))path.add(id);
  for(const id of st.visible){
   const p=st.poses.get(parents.get(id)),q=st.poses.get(id);
   if(p&&q)list.push(lines(id,p,q,"mm-edge mm-level-"+meta.get(id).level+(path.has(id)||fs===parents.get(id)?" mm-edge-strong":"")+(path.has(id)?" mm-edge-path":"")));
  }
  if(fs&&meta.has(fs)&&st.poses.has(fs)){
   for(const a of st.visible){
    for(const b of meta.get(a).deps){
     if((a===fs||b===fs)&&parents.get(b)!==a&&parents.get(a)!==b&&st.poses.has(b))
      list.push(crossLine(st.poses.get(a),st.poses.get(b),"mm-edge mm-edge-cross"));
    }
   }
  }
  edges.replaceChildren(...list);
 }
 function lines(childId,f,t,c){
  const nw=st.nodeW||236, hh=(st.nodeH||48)/2;
  if(isCorollary(childId)){
   const y1=f.y-hh, y2=t.y+hh+3;
   return S("path",{class:c,"d":"M "+f.x+","+y1+" L "+t.x+","+y2,"marker-end":"url(#mm-cor-arrow)"});
  }
  const x1=f.x+nw/2, x2=t.x-nw/2, m=(x1+x2)/2;
  return S("path",{class:c,d:"M "+x1+","+f.y+" C "+m+","+f.y+" "+m+","+t.y+" "+x2+","+t.y});
 }
 function crossLine(f,t,c){
  const nw=st.nodeW||236, gutter=Math.max(24,(st.colStep||274)-nw);
  let d;
  if(t.x>f.x+1){
   const x1=f.x+nw/2, x2=t.x-nw/2-3, m=(x1+x2)/2;
   d="M "+x1+","+f.y+" C "+m+","+f.y+" "+m+","+t.y+" "+x2+","+t.y;
  }else if(Math.abs(t.x-f.x)<=1){
   const x1=f.x+nw/2, x2=t.x+nw/2+3;
   const bow=clamp(gutter*0.64,18,gutter-6);
   const cy1=f.y+(t.y-f.y)*0.16, cy2=t.y-(t.y-f.y)*0.16;
   d="M "+x1+","+f.y+" C "+(x1+bow)+","+cy1+" "+(x1+bow)+","+cy2+" "+x2+","+t.y;
  }else{
   const x1=f.x-nw/2, x2=t.x+nw/2+3, m=(x1+x2)/2;
   const by=Math.abs(f.y-t.y)<12?-30:0;
   d="M "+x1+","+f.y+" C "+m+","+(f.y+by)+" "+m+","+(t.y+by)+" "+x2+","+t.y;
  }
  return S("path",{class:c,d,"marker-end":"url(#mm-cross-arrow)"});
 }
 function resize(){
  const w=canvas.clientWidth,h=canvas.clientHeight;
  if(!w||!h||w===st.w&&h===st.h&&st.lastSized)return;
  st.w=w;st.h=h;st.lastSized=true;canvas.setAttribute("viewBox","0 0 "+w+" "+h);layout();fit(false);
 }
 function coords(e){const rect=canvas.getBoundingClientRect();return [e.clientX-rect.left,e.clientY-rect.top];}
 function pair(){
  const [a,b]=st.pointers.values();
  return b?{x:(a[0]+b[0])/2,y:(a[1]+b[1])/2,d:Math.hypot(a[0]-b[0],a[1]-b[1])}:null;
 }
 canvas.addEventListener("pointerdown",e=>{
  if(e.button!==0||e.target.closest(".mm-node"))return;
  canvas.setPointerCapture?.(e.pointerId);st.pointers.set(e.pointerId,coords(e));canvas.classList.add("is-panning");
  e.preventDefault();
 });
 canvas.addEventListener("pointermove",e=>{
  if(!st.pointers.has(e.pointerId))return;
  const was=st.pointers.get(e.pointerId),before=pair(),now=coords(e);
  st.pointers.set(e.pointerId,now);const after=pair();
  if(before&&after&&before.d>0){
   zoomFrom(st.z*after.d/before.d,before.x,before.y);
   st.tx+=after.x-before.x;st.ty+=after.y-before.y;
  }else{st.tx+=now[0]-was[0];st.ty+=now[1]-was[1];}
  st.draggedAt=performance.now();transform();
 });
 function end(e){st.pointers.delete(e.pointerId);if(!st.pointers.size)canvas.classList.remove("is-panning");}
 canvas.addEventListener("pointerup",end);canvas.addEventListener("pointercancel",end);canvas.addEventListener("lostpointercapture",end);
 // Ctrl/trackpad zoom is scoped to the canvas; normal wheel still scrolls the page.
 canvas.addEventListener("wheel",e=>{if(!e.ctrlKey&&!e.metaKey)return;e.preventDefault();zoomFrom(st.z*Math.exp(-e.deltaY*.009),...coords(e));},{passive:false});
 canvas.addEventListener("keydown",e=>{
  if(e.altKey||e.ctrlKey||e.metaKey)return;
  const shift=52;
  switch(e.key){
   case "ArrowLeft":st.tx+=shift;break;
   case "ArrowRight":st.tx-=shift;break;
   case "ArrowUp":st.ty+=shift;break;
   case "ArrowDown":st.ty-=shift;break;
   case "+":case "=":zoomFrom(st.z*1.23,st.w/2,st.h/2);break;
   case "-":zoomFrom(st.z/1.23,st.w/2,st.h/2);break;
   case "0":fit(true);break;
   default:return;
  }
  e.preventDefault();transform();
 });
 st.update=opts=>{
  const prev=st.selected;
  st.lang=opts.lang??0;st.selected=opts.selected;st.done=opts.done instanceof Set?opts.done:new Set();st.onSelect=opts.onSelect;
  updateText();layout();
  if(prev&&prev!==st.selected&&st.poses.has(st.selected))ensureInView(st.selected);
 };
 resize();
 if(typeof ResizeObserver==="function")new ResizeObserver(resize).observe(canvas);
 else window.addEventListener("resize",resize,{passive:true});
 return st;
}
window.renderProofMindmap=(host,options={})=>{
 if(!host||!Array.isArray(window.COURSE))return;
 const st=states.get(host)||initialize(host);
 st?.update(options);
};
})();
