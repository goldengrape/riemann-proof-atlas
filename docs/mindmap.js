(() => {
"use strict";
const ns="http://www.w3.org/2000/svg";
const states=new WeakMap();
const copy={
 label:["黎曼证明依赖脑图","Riemann proof dependency map"],
 badge:["交互式图谱","INTERACTIVE ATLAS"],
 title:["证明结构脑图","The shape of the proof"],
 instruction:["拖动浏览图谱，点 + 展开依赖，点卡片学习。","Drag to explore. Use + for dependencies, or open a lesson by selecting its card."],
 count:["已显示","Visible"],
 focus:["沿当前节点","Focus selected"],
 all:["展开全部","Expand all"], overview:["收回主干","Main branches"],
 fit:["适配视图","Fit diagram"], plus:["放大","Zoom in"], minus:["缩小","Zoom out"], reset:["复位","Reset"],
 svg:["交互式依赖图。方向键平移，+／− 缩放，0 复位。","Interactive dependency map. Arrow keys pan, +/− zoom, 0 resets."],
 active:["正在学习","Current lesson"],
 expand:["展开依赖：","Expand dependencies for "], collapse:["收起依赖：","Collapse dependencies for "],
 leaf:["打开课程：","Open lesson: "], more:["另见：","Also required: "],
 legendF:["大一基础","Foundations"],legendL:["桥梁定理","Bridge theorems"],legendD:["研究级","Research level"],legendS:["证明主线","Proof spine"],
 cross:["虚线：当前节点的交叉依赖","Dashed: cross-dependencies of the active node"]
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
 const parents=new Map([["rh",null]]), children=new Map();
 const queue=["rh"];
 for(let i=0;i<queue.length;i++){
  const id=queue[i], kids=[];
  for(const k of meta.get(id).deps){if(meta.has(k)&&!parents.has(k)){parents.set(k,id);kids.push(k);queue.push(k);}}
  children.set(id,kids);
 }
 const aside=[...meta.keys()].filter(id=>!parents.has(id));
 const initial=()=>new Set(["rh"]);
 const st={meta,parents,children,aside,expanded:initial(),lang:0,selected:null,onSelect:null,w:900,h:470,z:1,tx:0,ty:0,poses:new Map(),visible:[],pointers:new Map(),manual:false};
 states.set(host,st);
 host.classList.add("rh-mindmap");
 const top=H("div","mm-header"), intro=H("div","mm-intro"), eyebrow=H("div","mm-kicker"), heading=H("h3","mm-title"), hint=H("p","mm-hint");
 intro.append(eyebrow,heading,hint);top.append(intro);
 const main=H("div","mm-main");
 const canvas=S("svg",{class:"mm-canvas",tabindex:"0",role:"group",preserveAspectRatio:"xMidYMid meet"});
 const graph=S("g"), edges=S("g",{class:"mm-edges","aria-hidden":"true"}), items=S("g",{class:"mm-items"});
 graph.append(edges,items);canvas.append(graph);
 const hud=H("div","mm-hud"), count=H("span","mm-count"), zoom=H("div","mm-zoom");
 function makeButton(box,label,symbol,act){
  const b=H("button","mm-button",symbol);
  b.type="button"; b.dataset.label=label;
  b.addEventListener("click",act);box.append(b);return b;
 }
 const tools=H("div","mm-controls");
 const exp=makeButton(tools,"all","",()=>{st.expanded=new Set([...children].filter(([,a])=>a.length).map(([k])=>k));layout();fit(true)});
 const overview=makeButton(tools,"overview","",()=>{st.expanded=initial();layout();fit(false)});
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
 for(const level of "FLDS"){const l=H("span","mm-level-key mm-level-"+level);l.dataset.label="legend"+level;key.append(l);}
 key.append(cross);foot.append(key,extra);host.replaceChildren(top,tools,main,foot);
 const tr=k=>copy[k][st.lang];
 const title=id=>meta.get(id).title[st.lang];
 const showTitle=(id,w)=>{
  const full=id==="rh"?(st.lang?"Riemann hypothesis":"黎曼猜想（RH）"):title(id);
  const width=str=>Array.from(str).reduce((a,c)=>a+(/[^\x00-\xff]/.test(c)?1:/[MWm@]/.test(c)?.8:/[ ilIt.,]/.test(c)?.35:.60),0);
  const cap=(w-30)/13;
  if(width(full)<=cap)return [full];
  const parts=st.lang?full.split(/(?<=\s)/):Array.from(full);
  const out=[""];
  for(const part of parts){
   const k=out.length-1;
   if(out[k]&&width(out[k]+part)>cap){
    if(out.length<2)out.push(part.trimStart());
    else{
     while(out[k]&&width(out[k]+"…")>cap)out[k]=out[k].slice(0,-1);
     out[k]=out[k].trimEnd()+"…";
     break;
    }
   }else out[k]+=part;
  }
  return out.map(line=>line.trimEnd());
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
 function transform(){graph.setAttribute("transform","translate("+st.tx+" "+st.ty+") scale("+st.z+")");}
 function zoomFrom(z,x,y){
  const old=st.z;z=clamp(z,.13,2.75);
  st.tx=x-(x-st.tx)*z/old;st.ty=y-(y-st.ty)*z/old;st.z=z;transform();
 }
 function center(id,z=st.z){
  const p=st.poses.get(id);if(!p)return;
  st.z=clamp(z,.13,2.75);st.tx=st.w/2-p.x*st.z;st.ty=st.h/2-p.y*st.z;transform();
 }
 function fit(all){
  const ps=st.visible.map(id=>st.poses.get(id));
  if(!ps.length)return;
  const left=Math.min(...ps.map(p=>p.x-st.nodeW/2)),right=Math.max(...ps.map(p=>p.x+st.nodeW/2));
  const min=Math.min(...ps.map(p=>p.y-26)),max=Math.max(...ps.map(p=>p.y+26));
  const margin=st.w<500?18:54;
  const fitZ=Math.min((st.w-margin*2)/(right-left),(st.h-112)/(max-min),1.19);
  st.z=clamp(fitZ,all?.13:.62,1.19);
  st.tx=st.w/2-st.z*(left+right)/2;
  st.ty=st.h*.46-st.z*(min+max)/2;transform();
 }
 function expose(id){for(let parent=parents.get(id);parent;parent=parents.get(parent))st.expanded.add(parent);}
 function revealToggle(id,oldPoint){
  if(st.expanded.has(id))st.expanded.delete(id);else st.expanded.add(id);
  const old=st.poses.get(id);
  layout(id);
  const now=st.poses.get(id);
  if(old&&now){st.tx+=(old.x-now.x)*st.z;st.ty+=(old.y-now.y)*st.z;transform();}
  if(oldPoint)items.querySelector('[data-toggle="'+id+'"]')?.focus({preventScroll:true});
 }
 function layout(keepFocus=null){
  st.nodeW=st.w<610?124:182;
  const step=st.nodeW+(st.w<610?20:32), row=st.w<610?94:102;
  const poses=new Map(), visible=[];let leaf=0;
  function put(id,d){
   visible.push(id);
   const kids=st.expanded.has(id)?children.get(id):[];
   let x;
   if(!kids.length)x=leaf++*step;
   else{const ordered=kids.map(k=>put(k,d+1));x=(ordered[0]+ordered[ordered.length-1])/2;}
   poses.set(id,{x,y:d*row});
   return x;
  }
  put("rh",0);
  const zero=poses.get("rh").x;
  for(const p of poses.values())p.x-=zero;
  st.poses=poses;st.visible=visible;
  drawEdges();
  items.replaceChildren();
  for(const id of visible){
   const m=meta.get(id),p=poses.get(id),has=children.get(id).length>0;
   const n=S("g",{transform:"translate("+p.x+" "+p.y+")",class:"mm-node mm-level-"+m.level+(id==="rh"?" mm-root":"")+(id===st.selected?" mm-selected":"")});
   const a=S("a",{href:"#node-"+id,tabindex:"0",class:"mm-node-link","data-id":id,"aria-label":tr("leaf")+title(id)});
   if(id===st.selected)a.setAttribute("aria-current","true");
   a.append(S("title",{},title(id)));
   a.append(S("rect",{x:-st.nodeW/2,y:-23,width:st.nodeW,height:46,rx:10,class:"mm-card"}));
   a.append(S("circle",{cx:-st.nodeW/2+12,cy:0,r:3.5,class:"mm-status"}));
   const caption=showTitle(id,st.nodeW), text=S("text",{class:"mm-text"});
   caption.forEach((line,i)=>text.append(S("tspan",{x:-st.nodeW/2+23,y:caption.length===1?4:-2+13*i},line)));
   a.append(text);
   a.addEventListener("click",e=>{e.preventDefault();if(performance.now()-(st.draggedAt||0)>220)st.onSelect?.(id)});
   a.addEventListener("pointerenter",()=>drawEdges(id));a.addEventListener("pointerleave",()=>drawEdges());
   a.addEventListener("focus",()=>{ensureInView(id);drawEdges(id)});a.addEventListener("blur",()=>drawEdges());
   n.append(a);
   if(has){
    const enabled=st.expanded.has(id), label=tr(enabled?"collapse":"expand")+title(id);
    const toggle=S("g",{role:"button",tabindex:"0","aria-label":label,"aria-expanded":String(enabled),"data-toggle":id,class:"mm-toggle",transform:"translate("+(st.nodeW/2-12)+" 20)"});
    toggle.append(S("circle",{r:19,fill:"transparent"}),S("circle",{r:10,class:"mm-toggle-bg"}),S("text",{"text-anchor":"middle",y:4,class:"mm-toggle-text"},enabled?"−":"+"));
    toggle.addEventListener("click",e=>{e.preventDefault();revealToggle(id,e.detail===0)});
    toggle.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();revealToggle(id,true);}});
    toggle.addEventListener("focus",()=>ensureInView(id));
    n.append(toggle);
   }
   items.append(n);
  }
  count.textContent=tr("count")+" "+visible.length+" / "+meta.size;
  exp.setAttribute("aria-pressed",String(visible.length===meta.size-aside.length));
  if(keepFocus)items.querySelector('[data-toggle="'+keepFocus+'"]')?.classList.add("mm-recent");
 }
 function ensureInView(id){
  const p=st.poses.get(id);if(!p)return;
  const x=p.x*st.z+st.tx,y=p.y*st.z+st.ty,w=st.nodeW*st.z/2;
  if(x-w<12||x+w>st.w-12||y<34||y>st.h-62)center(id,Math.max(st.z,.77));
 }
 function drawEdges(hov){
  const fs=hov||st.selected, list=[], path=new Set();
  for(let id=fs;id;id=parents.get(id))path.add(id);
  for(const id of st.visible){
   const p=st.poses.get(parents.get(id)),q=st.poses.get(id);
   if(p&&q)list.push(lines(p,q,"mm-edge mm-level-"+meta.get(id).level+(path.has(id)||fs===parents.get(id)?" mm-edge-strong":"")+(path.has(id)?" mm-edge-path":"")));
  }
  if(fs&&meta.has(fs)&&st.poses.has(fs)){
   for(const a of st.visible){
    for(const b of meta.get(a).deps){
     if((a===fs||b===fs)&&parents.get(b)!==a&&st.poses.has(b))
      list.push(lines(st.poses.get(a),st.poses.get(b),"mm-edge mm-edge-cross"));
    }
   }
  }
  edges.replaceChildren(...list);
 }
 function lines(f,t,c){
  const y1=f.y+23,y2=t.y-23,m=(y1+y2)/2;
  return S("path",{class:c,d:"M "+f.x+","+y1+" C "+f.x+","+m+" "+t.x+","+m+" "+t.x+","+y2});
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
  st.lang=opts.lang?1:0;st.selected=opts.selected;st.onSelect=opts.onSelect;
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
