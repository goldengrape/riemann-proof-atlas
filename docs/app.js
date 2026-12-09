"use strict";
const nodes=COURSE.map(([id,phase,zh,en,need,sz,se,fig,src])=>({id,phase,title:[zh,en],need,statement:[sz,se],fig,src}));
const by=Object.fromEntries(nodes.map(n=>[n.id,n]));
const phaseRank={F:0,B1:1,B2:2,D:3,S:4};
const depth=new Map();
function level(n){if(!depth.has(n.id))depth.set(n.id,n.need.length?1+Math.max(...n.need.map(id=>level(by[id]))):0);return depth.get(n.id);}
const order=(()=>{
 const proof=nodes.filter(n=>n.id!=="balance"), idx=new Map(proof.map((n,i)=>[n.id,i]));
 const indeg=new Map(), out=new Map(proof.map(n=>[n.id,[]]));
 for(const n of proof){
  const reqs=n.need.filter(id=>id!=="balance");
  indeg.set(n.id,reqs.length);
  for(const d of reqs)out.get(d).push(n.id);
 }
 const cmp=(a,b)=>(phaseRank[by[a].phase]??9)-(phaseRank[by[b].phase]??9)||level(by[a])-level(by[b])||idx.get(a)-idx.get(b);
 const ready=proof.map(n=>n.id).filter(id=>indeg.get(id)===0).sort(cmp), res=[];
 while(ready.length){
  const u=ready.shift();res.push(by[u]);
  for(const v of out.get(u)){indeg.set(v,indeg.get(v)-1);if(indeg.get(v)===0){ready.push(v);ready.sort(cmp);}}
 }
 return res;
})();
const $=s=>document.querySelector(s);
const ui={
 githubRepo:["GitHub 仓库","GitHub repository"],githubIssue:["提交反馈（GitHub Issue）","Report an issue on GitHub"],
 globalTitle:["展开总依赖树","Explore the complete dependency tree"],globalNote:["从 RH 往下追。点名称打开课程；点三角展开子分支。再次遇到同一节点时标为交叉引用。","Trace dependencies down from RH. Click a name to open its lesson and a triangle to expand its branch. Repeated nodes are marked as cross-references."],reused:["交叉引用","Cross-reference"],corollaryBranch:["终点推论：广义黎曼猜想（GRH）","Corollary extension: Generalized Riemann Hypothesis (GRH)"],intuitionBranch:["选读直觉支线（非正式证明依赖）","Optional intuition branch (not a formal proof dependency)"],
 labLabel:["Wolfram 语言实验与作业","Wolfram Language lab & homework"],
 labNav:["动手实验","Hands-on lab"],labGoal:["要观察什么","What to look for"],
 labHow:["将完整代码复制到 Mathematica 或 Wolfram Cloud 笔记本的单个输入单元格中，按 Shift + Enter 即可本地运行；本站不连接账号或云端内核。","Copy the full block into a single Mathematica or Wolfram Cloud notebook input cell and press Shift + Enter to run it locally; this site does not host a live kernel."],
 labOutput:["应当看到什么","Expected result"],labTask:["轮到你：改一处试试","Your turn: change one thing"],
 labAnswer:["参考解答","Reference solution"],labCopy:["复制代码","Copy code"],labCopied:["已复制","Copied"],labSelect:["已选中，请手动复制","Selected; copy manually"],labDown:["下载 .wl","Download .wl"],
 labSyntax:["Wolfram 语言四条语法要点","Wolfram Language: four quick syntax notes"],
 labSyntaxText:["函数用方括号，例如 Range[3] 得到 {1, 2, 3}。花括号装列表。Module[{…}, …] 把变量限制在本次实验；分号让前面的中间结果不显示，最后一行不加分号才能看到输出。(* … *) 为注释说明，不参与计算。","Functions use square brackets: Range[3] gives {1, 2, 3}. Curly braces make lists. Module[{…}, …] keeps variables local. Semicolons suppress intermediate outputs; leave the final expression without one to display it. (* … *) encloses comments."],
 labDocs:["官方 Notebook 操作说明","Official notebook instructions"],labCloud:["打开 Wolfram Cloud","Open Wolfram Cloud"],
 slowEdition:["慢读版 · 从符号讲起","Slow reading · start with the notation"],
 historyHead:["历史与人物","History & origins"],
 historyJump:["历史背景","History"],
 historyWho:["提出者","Mathematician(s)"],
 historyWhen:["年代","Year / era"],
 terms:["核心术语与符号","Core terms and symbols"],
 worked:["数值算例与演算","Concrete calculation"],
 figread:["图解说明","Reading the figure"],
 payoff:["在整条证明里，它解决什么？","What does this do in the full argument?"],
 checkHead:["读完试一题","Check your understanding"],
 reveal:["展开答案","Reveal the answer"],
 toc:["本课导航","In this lesson"],
 statementJump:["精确表述","Precise statement"],proofJump:["逐步推导","Step-by-step reasoning"],exampleJump:["算例","Worked example"],graphJump:["图解","Figure"],
 direct:["逐步证明","Step-by-step proof"],guide:["逐步还原证明路线","Proof route, step by step"],
 moreReading:["下一层：直接看原文或源码","Go deeper: original text or formal proof"],
 videoReferences:["视频讲座参考","Video references"],
 videoDirect:["直接对应","Directly related"],videoBackground:["前置知识","Background"],videoOverview:["证明导读","Proof overview"],
 videoSegment:["相关片段","Relevant segment"],videoAiNarration:["AI 生成解说","AI-generated narration"],
 navTree:["知识树","Knowledge tree"],navSources:["原始资料","Sources"],
 brandTitle:["黎曼证明图谱","Riemann Proof Atlas"],brandSub:["RIEMANN PROOF ATLAS","黎曼猜想证明图谱"],
 eyebrow:["双语学习图谱 · 2026 年路径","Bilingual study atlas · the 2026 proof"],title:["从大一数学到<br>黎曼猜想的证明","From first-year math<br>to the Riemann proof"],
 lead:["从几何级数、模算术与内积出发，一路追到素数余项、theta 提升与核心行列式不等式。","Start with series, modular arithmetic, and inner products, then follow the route through prime remainders and theta lifts to the determinant inequality."],
 start:["从基础开始","Start with the foundations"],end:["先看证明终点","See the destination"],heroNote:["本站逐节点标明证明深度，区分已通过形式核验的 Lean 结论与面向读者的导读说明。","Each node states its proof tier, separating machine-checked Lean formalization from human-readable exposition."],
 artNote:["函数方程对称示意 · 点位用作几何标示","Functional-equation symmetry sketch · markers show geometric pairing"],
 statusHead:["已独立核验的 Lean 证明","Independently checked in Lean"],statusText:["Alpöge 与 Claude 于 2026 年 11 月公布形式证明。Rubinstein 独立核验了 Sernau 等人的精简版；Clay 研究所随后声明，广泛的人工阐释与奖项评议属于独立程序。","Alpöge and Claude released the formal proof in November 2026, and Rubinstein independently checked Sernau and collaborators’ compact edition. Clay subsequently noted that broader human review and prize assessment follow separate procedures."],statusLink:["Clay 声明","Clay statement"],
 routeLabel:["先有工具，再有结论","THE PROOF IN FIVE STATIONS"],routeTitle:["先看五站主线","Five stations, one route"],routeNote:["按证明正向阅读。每站可点开查看所依赖的前置节点。","Read in proof order. Open any station to see its prerequisites."],
 treeLabel:["从熟悉的定理出发","THE LEARNING MAP"],treeTitle:["最简学习知识树","The lean learning tree"],treeNote:["全图按学习顺序整理为可交叉引用的五阶依赖树，顺藤列出各节点的前置基础。","Organized by learning order into a cross-linked five-tier dependency tree tracing each lesson’s prerequisites."],
 searchLabel:["查找节点","Find a lesson"],clearQuery:["清除搜索","Clear search"],searchPh:["定理、人物或年份","Theorem, author, year"],sourceLabel:["资料与边界","SOURCES & SCOPE"],sourceTitle:["资料与阅读边界","Sources and scope"],
 scope:["基础节点给出完整推导；研究级节点说明在全书证明里的作用、关键输入与文献出处，以直观模型配合原文链接展开阅读。","Foundational lessons provide full derivations; research-level lessons state each theorem’s role, key inputs, and primary citations, pairing intuitive models with links to formal proofs."],
 edTitle:["对原提纲的三处校正","Three corrections to the draft outline"],footer:["双语研读路线 · 资料核对：2026-12-07","Bilingual study route · sources checked 7 Dec 2026"],
 meaning:["含义与表述","Meaning and statement"],derivation:["证明与推导","Proof and derivation"],sketch:["证明导读","Proof guide"],example:["算例与示例","Worked or illustrative example"],need:["先学这些","Prerequisites"],use:["学完可读","Used by"],first:["此节点从大一常用知识起步，无需先读本站其他课程。","This is an entry lesson; no prior course node is required."],
 seen:["标记已读","Mark as studied"],unseen:["已读（可取消）","Studied (undo)"],next:["下一个节点","Next lesson"],notFound:["没有匹配课程。","No matching lessons."],back:["回到节点目录","Back to the directory"],
 sourcesLink:["来源与核验","Sources and verification"],
 depthF:["大一入口 · 直接推导","First-year entry · direct derivation"],
 depthB1:["分析与代数桥梁 · 证明或导读","Analytic & algebraic bridge · proof or guide"],
 depthB2:["算术与自守桥梁 · 核心接口与推导","Arithmetic & automorphic bridge · key interface and derivation"],
 depthD:["研究级节点 · 证明导读与原文","Research level · proof guide and source"],
 depthS:["主线节点 · 用已列输入推导","Main route · derivation from listed inputs"],
 deepNote:["本节梳理该定理在证明主线中的思路与接口，完整形式化细节见所附论文与 Lean 源码。","This guide outlines how the theorem enters the main proof; full formal details live in the linked papers and Lean repository."],
 lessons:["个节点","lessons"],progress:["已读","studied"]
};
const group={
 F:["大一数学","First-year foundations"],
 B1:["分析与代数桥梁","Analytic & algebraic bridges"],
 B2:["算术与自守桥梁","Arithmetic & automorphic bridges"],
 D:["深层算术","Research-level arithmetic"],
 S:["证明主线","Proof spine"]
};
const routes=[
 ["01","sandwich",["同一主项消去","Cancel the baseline"],["A、B、C 与 Hadamard","A, B, C and Hadamard"]],
 ["02","square-root",["得到平方根界","Gain the square root"],["两尺度与 m≈√x","Two cutoffs and m≈√x"]],
 ["03","density",["挑选不抵消的扭转","Choose noncancelling twists"],["固定盒中的零密度","Zero density in a fixed box"]],
 ["04","no-cancel",["正性排除右侧零点","Exclude right-side zeros"],["Landau 与 Mellin 极点","Landau and Mellin poles"]],
 ["05","functional",["对称性完成证明","Finish by symmetry"],["函数方程及 RH 终点","Functional equation and RH"]]
];
const sources={
 outline:["https://www.math.uwaterloo.ca/~mrubinst/alpoge_claude_grh/rh-outline.pdf",["Rubinstein · 15 步提纲","Rubinstein · 15-step outline"],["§§1–15 与附录算例；以 v1.5.7 为阅读基准。","Sections 1–15 and appendix examples; reading baseline v1.5.7."]],
 zhang:["https://www.ihes.fr/~rzhang/files/GRH%20note.pdf",["Robin Zhang · 源码史与数学来源","Robin Zhang · provenance and mathematical history"],["关于原始证明的背景与数学出处。","Mathematical provenance of the original proof."]],
 lean:["https://github.com/lsernau/grh-lean/blob/main/grh/GUIDE.md",["Sernau 等 · Lean 源码地图","Sernau et al. · Lean source map"],["定位解析归约、提升、张成与下界。","Locate analytic reduction, lifts, spanning and lower bounds."]],
 audit:["https://mrubinst.github.io/grh-lean-compact-check/",["Rubinstein · 独立核验","Rubinstein · independent verification"],["精简版编译、陈述与公理检查。","Compilation, theorem-statement and axiom checks of the compact edition."]],
 clay:["https://www.claymath.org/news/millennium-prize-problems-update/",["Clay · 状态声明","Clay · status statement"],["2026-12-04 公告。","Statement of 4 December 2026."]],
 original:["https://alpo.ge/remark.pdf",["Alpöge · 原始公告","Alpöge · original announcement"],["原始 Lean 发展与证明缘起。","Origin story and original Lean development."]],
 dlmf:["https://dlmf.nist.gov/25.4",["NIST DLMF · ζ 函数方程","NIST DLMF · ζ functional equations"],["核对经典 ζ 恒等式的记号。","Reference for classical ζ identities."]]
};
const editorial=[
 ["平方根：正式不等式包含 (log b)⁶/m 与第二截点余项；AM–GM 用作尺度直观类比，正式界定由双截点恒等式给出。","Square root: the formal inequality carries (log b)⁶/m and secondary-cutoff remainders; AM–GM illustrates the scale heuristically while the two-cutoff identity provides the proof bound."],
 ["二次扭转：Rubinstein §4 的均方估计直接采用 Pólya–Vinogradov 不等式；二次大筛作为背景参考保留。","Quadratic twists: Rubinstein’s §4 uses Pólya–Vinogradov directly in its mean-square estimate; the quadratic large sieve serves as background context."],
 ["高阶定理的依赖：定理 C 除乘积公式外还依赖 Arakelov 高度、Hecke L 值与 Euler 系统控制；图谱按文献链路区分研究级导读与基础层推导。","Deep dependencies: Theorem C draws on Arakelov height, Hecke L-values, and Euler-system bounds beyond the product formula; the atlas distinguishes source-guided research nodes from foundational derivations."]
];
function read(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}}
function write(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch{}}
const locale=window.atlasLocale;
const savedLanguage=read("rh-language",0);
let lang=Math.max(0,locale.packs.findIndex(p=>p.code===savedLanguage||p===locale.packs[savedLanguage])), current="geo", done=new Set(read("rh-studied",[])), q="";
const T=k=>locale.translate("ui",k,ui[k],lang);
const A=arr=>locale.read(arr,lang);
const name=n=>locale.title(n.id,n.title,lang);
const local=(zh,en)=>locale.translate("inline",en,[zh,en],lang);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function notation(tex,displayMode=false){
  if(!window.katex)return '<code>'+esc(tex)+'</code>';
  return window.katex.renderToString(tex,{displayMode,throwOnError:false,trust:false,output:"htmlAndMathml",strict:"warn"});
}
function mathBlock(tex){
  return '<div class="math-scroll" tabindex="0">'+notation(tex,true)+'</div>';
}
function prose(value){
 const str=String(value), pieces=[], reg=/⟦([^⟧]+)⟧|⟪([^⟫]+)⟫/g;
 let k=0;
 for(const m of str.matchAll(reg)){
  pieces.push(esc(str.slice(k,m.index)).replace(/\n/g,'<br>'));
  pieces.push(m[1]!==undefined?'<span class="math-inline">'+notation(m[1])+'</span>':mathBlock(m[2]));
  k=m.index+m[0].length;
 }
 pieces.push(esc(str.slice(k)).replace(/\n/g,'<br>'));
 return pieces.join("");
}

const link=(id,body,extra="")=>'<a href="#node-'+id+'" '+extra+'>'+body+'</a>';
const external=(key,desc=false)=>{const [url,title,sub]=sources[key];return '<a href="'+url+'" target="_blank" rel="noopener">'+esc(A(title))+(desc?'<span>'+esc(A(sub))+'</span>':'')+'</a>'};
function figure(n){
  const cap=A(window.MANIM_CAPTIONS[n.id]);
  const label=local("Manim 示例图","Manim example");
  const showSlider=n.id==="balance";
  const toy=local("AM–GM 尺度类比，x = 100","AM–GM scale analogy, x = 100");
  return '<figure class="diagram manim-figure"><img width="1056" height="500" loading="lazy" decoding="async" src="./manim/'+n.id+'.webp" alt="'+esc(label)+': '+esc(name(n))+'"><figcaption><span class="manim-label">MANIM</span>'+prose(cap)+'</figcaption>'+
    (showSlider?'<div class="manim-playground"><p>'+esc(toy)+'</p><div class="slider"><label for="mSlider">m</label><input id="mSlider" type="range" min="1" max="30" value="10" aria-label="m"><output id="mValue"></output></div></div>':'')+'</figure>';
}
function catalog(){
 const lower=q.trim().toLocaleLowerCase(locale.packs[lang].code);const list=nodes.filter(n=>{if(!lower)return true;const h=window.SLOW_LESSONS?.[n.id]?.history;return [n.id,name(n),...n.title,A(n.statement),...n.statement,...(h?[A(h.who),A(h.when),...h.who,...h.when]:[])].join(" ").toLocaleLowerCase(locale.packs[lang].code).includes(lower);});
 $("#progress").textContent=(lang%2?done.size+" / "+nodes.length+" "+T("progress"):T("progress")+" "+done.size+" / "+nodes.length+" "+T("lessons"));
 $("#clearQuery").hidden=!lower;
 $("#groups").innerHTML=Object.keys(group).map(g=>{
  const match=list.filter(n=>n.phase===g);if(!match.length)return "";
  return '<details '+(lower||g===by[current].phase?'open':'')+'><summary>'+esc(locale.translate("group",g,group[g],lang))+' <span>('+match.length+')</span></summary><ul>'+match.map(n=>'<li>'+link(n.id,(done.has(n.id)?'<span class="tick" aria-hidden="true">✓</span>':'')+esc(name(n)),'class="node" '+(n.id===current?'aria-current="true"':''))+'</li>').join("")+'</ul></details>';
 }).join("")||'<p class="empty">'+esc(T("notFound"))+'</p>';
}
const chips=ids=>'<div class="chips">'+ids.map(id=>link(id,esc(name(by[id])))).join("")+'</div>';
function videoList(videos){
 const kindLabels={direct:"videoDirect",background:"videoBackground",overview:"videoOverview"};
 return '<ul class="video-references">'+videos.map(video=>{
  const meta=[video.channel,T(kindLabels[video.kind])];
  if(video.segment)meta.push(T("videoSegment")+" "+video.segment);
  if(video.aiNarration)meta.push(T("videoAiNarration"));
  return '<li><a href="'+esc(video.url)+'" target="_blank" rel="noopener">'+esc(video.title)+'</a>'+
   '<p class="lesson-meta">'+esc(meta.join(" · "))+'</p><p>'+prose(A(video.summary))+'</p></li>';
 }).join("")+'</ul>';
}
function labSection(n){
 const lab=window.WOLFRAM_LABS?.[n.id]; if(!lab)return '';
 const output=(x)=>'<div class="step-copy">'+prose(A(x))+'</div>';
 const answer='<details><summary>'+esc(T("labAnswer"))+'</summary>'+output(lab.solution)+(lab.solutionCode?'<pre><code>'+esc(lab.solutionCode)+'</code></pre>':'')+'</details>';
 return '<section class="reading wolfram-lab" id="lesson-lab"><h3 tabindex="-1">'+esc(T("labLabel"))+'</h3><p class="lab-instruction">'+esc(T("labHow"))+'</p>'+
 '<div class="lab-actions"><a href="https://www.wolframcloud.com/" target="_blank" rel="noopener">'+esc(T("labCloud"))+'</a><a href="https://reference.wolfram.com/language/tutorial/DoingComputationsInNotebooks.html" target="_blank" rel="noopener">'+esc(T("labDocs"))+'</a></div>'+
 '<details class="lab-primer"><summary>'+esc(T("labSyntax"))+'</summary><p>'+esc(T("labSyntaxText"))+'</p></details>'+
 '<h4>'+esc(T("labGoal"))+'</h4>'+output(lab.goal)+'<div class="lab-code"><div class="lab-toolbar"><span>Wolfram Language</span><button type="button" id="copy-lab">'+esc(T("labCopy"))+'</button><a href="./wolfram/'+n.id+'.wl" download>'+esc(T("labDown"))+'</a></div><pre tabindex="0"><code id="lab-code-text">'+esc(lab.code)+'</code></pre></div>'+
 '<div class="lab-status" role="status" id="lab-copy-status"></div><h4>'+esc(T("labOutput"))+'</h4>'+output(lab.expected)+'<h4>'+esc(T("labTask"))+'</h4>'+output(lab.task)+answer+'</section>';
}
function bindLab(n){
 const b=$("#copy-lab");if(!b)return;
 b.addEventListener("click",async()=>{
  const status=$("#lab-copy-status");try{
   await navigator.clipboard.writeText(window.WOLFRAM_LABS[n.id].code);
   status.textContent=T("labCopied");
  }catch{
   const range=document.createRange();range.selectNodeContents($("#lab-code-text"));
   const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);
   status.textContent=T("labSelect");
  }
 });
}

function renderLesson(){
 const n=by[current], used=nodes.filter(v=>v.need.includes(n.id)).map(v=>v.id), pos=order.indexOf(n);
 const detailed=window.SLOW_LESSONS?.[n.id];
 const refs=[n.src,n.id==="functional"?"dlmf":null,n.id==="rh"?"audit":null,...((n.phase==="S"||n.phase==="D")?["lean"]:[])].filter((v,i,a)=>v&&a.indexOf(v)===i);
 const p=v=>'<div class="step-copy"'+(locale.packs[lang].notice?' lang="en"':"")+'>'+prose(A(v))+'</div>';
 const sequence=(rows,klass)=>'<ol class="step-sequence '+klass+'">'+rows.map(x=>'<li>'+p(x)+'</li>').join('')+'</ol>';
 const section=(id,title,body)=>'<section class="reading" id="'+id+'"><h3 tabindex="-1">'+esc(T(title))+'</h3>'+body+'</section>';
 const videos=detailed?.videos??[];
 const jump=[...(detailed?.history?[["lesson-history","historyJump"]]:[]),["lesson-terms","terms"],["lesson-claim","statementJump"],["lesson-proof","proofJump"],["lesson-example","exampleJump"],["lesson-figure","graphJump"]];
 if(window.WOLFRAM_LABS?.[n.id])jump.push(["lesson-lab","labNav"]);
 if(videos.length)jump.push(["lesson-videos","videoReferences"]);
 const nav='<nav class="lesson-toc" aria-label="'+esc(T("toc"))+'"><span>'+esc(T("toc"))+'</span>'+jump.map(([id,name])=>'<button type="button" data-read-jump="'+id+'">'+esc(T(name))+'</button>').join("")+'</nav>';
 const foot='<div class="lesson-bottom"><button type="button" id="studied" aria-pressed="'+done.has(n.id)+'">'+esc(T(done.has(n.id)?"unseen":"seen"))+'</button><a href="#atlas">'+esc(T("back"))+'</a>'+(pos>=0&&pos<order.length-1?link(order[pos+1].id,esc(T("next"))):'')+'</div>';
 const intro='<span class="badge '+n.phase+'">'+esc(T("depth"+n.phase))+'</span><h2>'+esc(name(n))+'</h2><p class="translation" lang="'+(lang===1?'zh-CN':'en')+'">'+esc(n.title[lang===1?0:1])+'</p>';
 const claim=section("lesson-claim","meaning",'<div class="statement">'+prose(A(n.statement))+(window.COURSE_MATH?.[n.id]?mathBlock(window.COURSE_MATH[n.id]):'')+'</div>');
 const companion=n.id==="square-root"?'<p class="lesson-meta">'+link("balance",esc(local("选读类比：AM–GM 尺度直观（独立于正式依赖）","Optional analogy: AM–GM scale intuition")))+'</p>':n.id==="balance"?'<p class="lesson-meta">'+link("square-root",esc(local("返回正式证明中的平方根步骤","Return to the two-cutoff square-root step")))+'</p>':"";
 const need=companion+'<h3>'+esc(T("need"))+'</h3>'+(n.need.length?chips(n.need):'<p class="lesson-meta">'+esc(T("first"))+'</p>')+(used.length?'<h3>'+esc(T("use"))+'</h3>'+chips(used):'');
 const ownList=(detailed?.refs??[]).filter(r=>/^https:\/\//.test(r.url));
 const ownBases=new Set(ownList.map(r=>r.url.split("#")[0]));
 const ownRefs=ownList.map(r=>'<a href="'+esc(r.url)+'" target="_blank" rel="noopener">'+esc(A(r.title))+'</a>');
 const extraRefs=refs.filter(k=>sources[k]&&!ownBases.has(sources[k][0].split("#")[0])).map(k=>external(k));
 const more=ownRefs.concat(extraRefs);
 const sourceLinks=more.length?'<h3>'+esc(T("moreReading"))+'</h3><div class="lesson-refs">'+more.join("")+'</div>':'';
 const glossary='<dl class="glossary">'+detailed.terms.map(([term,definition])=>'<dt>'+prose(A(term))+'</dt><dd>'+prose(A(definition))+'</dd>').join("")+'</dl>';
 const hist=detailed?.history?'<section class="reading history-card" id="lesson-history"><h3 tabindex="-1">'+esc(T("historyHead"))+'</h3><dl class="history-meta"><div class="history-fact"><dt>'+esc(T("historyWho"))+'</dt><dd>'+prose(A(detailed.history.who))+'</dd></div><div class="history-fact"><dt>'+esc(T("historyWhen"))+'</dt><dd>'+prose(A(detailed.history.when))+'</dd></div></dl><div class="step-copy history-story">'+prose(A(detailed.history.context))+'</div></section>':'';
 $("#lesson").innerHTML=intro+(locale.packs[lang].notice?'<p class="lesson-meta">'+esc(locale.packs[lang].notice)+'</p>':'')+'<div class="lesson-lead">' +p(detailed.lead)+'</div>'+nav+hist+section("lesson-terms","terms",glossary)+claim+
  section("lesson-proof",n.phase==="D"?"guide":"direct",sequence(detailed.steps,"proof"))+
  section("lesson-example","worked",sequence(detailed.example,"example"))+
  section("lesson-figure","figread",p(detailed.figure)+figure(n))+
  section("lesson-role","payoff",p(detailed.why))+
  '<aside class="knowledge-check"><h3>'+esc(T("checkHead"))+'</h3>'+p(detailed.check.q)+'<details><summary>'+esc(T("reveal"))+'</summary>'+p(detailed.check.a)+'</details></aside>'+
  labSection(n)+(videos.length?section("lesson-videos","videoReferences",videoList(videos)):"")+need+sourceLinks+foot;
 bindLab(n);
 for(const b of $("#lesson").querySelectorAll("[data-read-jump]"))b.addEventListener("click",()=>{
   const el=document.getElementById(b.dataset.readJump);el.querySelector("h3").focus({preventScroll:true});el.scrollIntoView({block:"start"});
 });
 if($("#mSlider")){const slider=$("#mSlider");const update=()=>{const m=Number(slider.value);$("#mValue").textContent="m="+m+" · "+(m+100/m).toFixed(2);};slider.addEventListener("input",update);update();}
 $("#studied").addEventListener("click",()=>{done.has(current)?done.delete(current):done.add(current);write("rh-studied",[...done]);catalog();renderMap();const b=$("#studied");b.setAttribute("aria-pressed",String(done.has(current)));b.textContent=T(done.has(current)?"unseen":"seen")});
}
function route(){ $("#route").innerHTML=routes.map(([num,id,title,sub])=>link(id,'<b>'+num+'</b><strong>'+esc(locale.packs[lang].route?.[id]?.[0]??A(title))+'</strong><small>'+esc(locale.packs[lang].route?.[id]?.[1]??A(sub))+'</small>',id===current?'aria-current="true"':'')).join(""); }
function showGraph(){
 const seen=new Set(), used=new Set();
 const oldOpen=new Set([...$("#dependencyGraph").querySelectorAll("details[open]")].map(x=>x.dataset.node));
 const draw=(id,depth)=>{
  const n=by[id], exists=seen.has(id), anchor=link(id,esc(name(n)));
  if(exists)return '<li class="xref">'+anchor+' <small>'+esc(T("reused"))+'</small></li>';
  seen.add(id);used.add(id);
  if(!n.need.length)return '<li>'+anchor+'</li>';
  const open=depth===0||oldOpen.has(id);
  return '<li><details data-node="'+id+'" '+(open?'open':'')+'><summary>'+anchor+'</summary><ul>'+n.need.map(k=>draw(k,depth+1)).join("")+'</ul></details></li>';
 };
 const crown=draw("rh",0);
 const corollary=by["grh-extension"]?'<li><details data-node="corollary-grh"><summary>'+esc(T("corollaryBranch"))+'</summary><ul>'+draw("grh-extension",1)+'</ul></details></li>':"";
 const extraNodes=nodes.filter(n=>!used.has(n.id));
 const extras=extraNodes.length?'<li><details open><summary>'+esc(T("intuitionBranch"))+'</summary><ul>'+extraNodes.map(n=>'<li>'+link(n.id,esc(name(n)))+'</li>').join("")+'</ul></details></li>':"";
 $("#dependencyGraph").innerHTML='<ul>'+crown+corollary+extras+'</ul>';
}
function renderMap(){
 const mountain=$("#mountain");
 if(mountain&&window.renderCourseMountain)window.renderCourseMountain(mountain,{lang,selected:current,done,onSelect:id=>{const h="#node-"+id;if(location.hash===h)select(id,true);else location.hash=h;}});
 const mount=$("#mindmap");
 if(mount&&window.renderProofMindmap)window.renderProofMindmap(mount,{lang,selected:current,done,onSelect:id=>{const h="#node-"+id;if(location.hash===h)select(id,true);else location.hash=h;}});
}
function updateLanguage(){
 document.documentElement.lang=locale.packs[lang].code;
 document.querySelectorAll("[data-i]").forEach(el=>{const k=el.dataset.i;if(k==="title")el.innerHTML=T(k);else el.textContent=T(k)});
 $("#language").value=String(lang);$("#language").setAttribute("aria-label",local("语言","Language"));$("#search").placeholder=T("searchPh");
 $("#sourceGrid").innerHTML=Object.keys(sources).map(k=>external(k,true)).join("");
 $("#editorial").innerHTML=editorial.map(v=>'<li>'+esc(A(v))+'</li>').join("");
 route();catalog();renderLesson();showGraph();renderMap();
}
function select(id,move){
 if(!by[id])return; current=id;route();catalog();renderLesson();renderMap();
 if(move){const el=$("#lesson");el.focus({preventScroll:true});el.scrollIntoView({block:"start"});}
}
function hashTarget(){const h=location.hash.slice(6);return location.hash.startsWith("#node-")&&by[h]?h:null}
window.addEventListener("hashchange",()=>{const t=hashTarget();if(t)select(t,true)});
document.addEventListener("click",e=>{const a=e.target.closest('a[href^="#node-"]');if(a&&location.hash===a.hash)select(a.hash.slice(6),true)});
$("#language").replaceChildren(...locale.packs.map((pack,i)=>{const option=new Option(pack.label,String(i));option.lang=pack.code;return option;}));
$("#language").addEventListener("change",e=>{lang=Number(e.target.value);write("rh-language",locale.packs[lang].code);updateLanguage()});
$("#search").addEventListener("input",e=>{q=e.target.value;catalog()});
$("#clearQuery").addEventListener("click",()=>{q="";$("#search").value="";catalog();$("#search").focus()});
$("#start").addEventListener("click",()=>select("geo",false));
current=hashTarget()||"geo";updateLanguage();
if(hashTarget())requestAnimationFrame(()=>select(current,true));
