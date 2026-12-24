"use strict";
const gcd=(a,b)=>{a=a<0n?-a:a;b=b<0n?-b:b;while(b){[a,b]=[b,a%b]}return a||1n};
const norm=(n,d)=>{if(!d)throw Error("Zero denominator");if(d<0n){n=-n;d=-d}const g=gcd(n,d);return [n/g,d/g]};
const parse=s=>{s=String(s).trim(); if(/^[+-]?\d+\/\d+$/.test(s)){const [n,d]=s.split("/").map(BigInt);return norm(n,d)}if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(s))throw Error("Invalid rational: "+s);const neg=s.startsWith("-");s=s.replace(/^[+-]/,"");const [a,b=""]=s.split(".");let n=BigInt((a||"0")+b);return norm(neg?-n:n,10n**BigInt(b.length))};
const add=(a,b)=>norm(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>norm(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);
const cmp=(a,b)=>a[0]*b[1]>b[0]*a[1]?1:a[0]*b[1]<b[0]*a[1]?-1:0;
const abs=a=>[a[0]<0n?-a[0]:a[0],a[1]],half=a=>norm(a[0],a[1]*2n),show=a=>a[1]===1n?String(a[0]):a[0]+"/"+a[1];
const Z=[0n,1n],ONE=[1n,1n];
const CASES={reserve:[["-4/3","-1","4","-19/3","1","7"],["-4","-1","4/3","-3","1","31/3"],["-4","-1","4","-3","1","7"],["-118/27","-1","40/27","-203/81","1","274/27"],["-5","-1","4","-5/3","1","7"]],pv:[["1","2","2","-3","1","2","1","2","3"],["3/10","2","11/5","-57/20","1","11/5","19/20","2","38/15"]]};
const bits=x=>{let n=0;while(x){x&=x-1n;n++}return n};
function audit(X,e,cost,allowed){
 const pairs=[];for(let i=0;i<X.length;i++)for(let j=i+1;j<X.length;j++)pairs.push([i,j]);
 const target=(1n<<BigInt(pairs.length))-1n, two=add(e,e), d=X[0].length;
 const gaps=Array.from({length:d},(_,k)=>pairs.map(([i,j])=>abs(sub(X[i][k],X[j][k]))));
 const masks=gaps.map(gs=>gs.reduce((m,g,q)=>cmp(g,two)>0?m|(1n<<BigInt(q)):m,0n));
 let total=0n;for(const k of allowed)total|=masks[k];
 let lim=null;for(let q=0;q<pairs.length;q++){let a=Z;for(const k of allowed)if(cmp(gaps[k][q],a)>0)a=gaps[k][q];const h=half(a);if(lim===null||cmp(h,lim)<0)lim=h}
 let best=null;let bestCost=null;
 if(total===target)for(let b=0;b<2**allowed.length;b++){let sel=[],covered=0n,c=Z;for(let q=0;q<allowed.length;q++)if(b&(1<<q)){const k=allowed[q];sel.push(k);covered|=masks[k];c=add(c,cost[k])}
  const lexLess=(a,b)=>a.some((v,i)=>v!==b[i]&&a.slice(0,i).every((w,j)=>w===b[j])&&v<b[i]);
  if(covered===target&&(best===null||cmp(c,bestCost)<0||(cmp(c,bestCost)===0&&(sel.length<best.length||(sel.length===best.length&&lexLess(sel,best)))))){best=sel;bestCost=c}}
 return {pairs,masks,total,best,bestCost,lim,unresolved:pairs.filter((_,i)=>!(total&(1n<<BigInt(i))))};
}
const $=id=>document.getElementById(id);let last=null;
function change(){const name=$("example").value;if(CASES[name])$("matrix").value=CASES[name].map(r=>r.join(",")).join("\n");else $("matrix").value="0,0\n2,0\n0,3";$("costs").value="";$("allowed").value="all";run()}
function run(){
 try{
  $("err").textContent="";$("decode").textContent="";$("obs").style.display="none";$("download").disabled=true;last=null;
  const X=$("matrix").value.trim().split(/\n+/).map(r=>r.split(",").map(parse));const d=X[0].length;
  if(X.length<2||X.length>25||d<1||d>12||X.some(r=>r.length!==d))throw Error("Use 2–25 candidates of the same dimension (1–12 channels).");
  const set=new Set(X.map(r=>r.map(show).join(",")));if(set.size!==X.length)throw Error("Candidate rows must be distinct.");
  const e=parse($("error").value);if(cmp(e,Z)<0)throw Error("Error must be nonnegative.");
  const costs=$("costs").value.trim()?$("costs").value.split(",").map(parse):Array(d).fill(ONE);
  if(costs.length!==d||costs.some(c=>cmp(c,Z)<=0))throw Error("Supply one positive cost per channel.");
  const preset=$("example").value!=="custom";const names=Array.from({length:d},(_,k)=>preset&&d%3===0?"x"+(Math.floor(k/3)+1)+"."+["L","M","U"][k%3]:"Channel "+(k+1));
  const allowed=Array.from({length:d},(_,i)=>i).filter(i=>$("allowed").value==="all"||i%3===1);
  const out=audit(X,e,costs,allowed);const feasible=out.best!==null;
  $("summary").className="result"+(feasible?"":" fail");$("summary").replaceChildren();
  const title=document.createElement("h3");title.textContent=feasible?"Guaranteed pairwise separation":"No universal separation";$("summary").append(title);
  const p=document.createElement("p");p.textContent=feasible?"Optimal scope: "+out.best.map(k=>names[k]).join(", ")+" · exact cost "+show(out.bestCost):"Overlapping candidate pair(s): "+out.unresolved.map(([i,j])=>"S"+(i+1)+"/S"+(j+1)).join(", ");$("summary").append(p);
  $("k").textContent=X.length;$("pair").textContent=bits(out.total)+"/"+out.pairs.length;$("min").textContent=feasible?out.best.length:"—";$("limit").textContent=show(out.lim);
  $("channelRows").replaceChildren();
  for(const k of allowed){const row=document.createElement("tr");const td=document.createElement("td");td.textContent=names[k];if(feasible&&out.best.includes(k))td.textContent+=" ✓";const count=document.createElement("td");count.textContent=bits(out.masks[k])+"/"+out.pairs.length;const barCell=document.createElement("td"),bg=document.createElement("div"),fg=document.createElement("div");bg.className="bar";fg.style.width=(100*bits(out.masks[k])/out.pairs.length)+"%";bg.append(fg);barCell.append(bg);row.append(td,count,barCell);$("channelRows").append(row)}
  $("obs").style.display=feasible?"block":"none";$("y").value="";
  last={X,e,costs,names,allowed,out};$("download").disabled=false;
 }catch(err){$("err").textContent=err.message;$("summary").className="result fail";$("summary").textContent="Audit not available: invalid input.";["k","pair","min","limit"].forEach(id=>$(id).textContent="—");$("channelRows").replaceChildren()}
}
function decode(){try{if(!last?.out.best)throw Error("Run a feasible audit first.");const {X,e,out}=last;const y=$("y").value.split(",").map(parse);if(y.length!==out.best.length)throw Error("Supply one value per selected channel.");const matches=X.map((r,i)=>out.best.every((k,j)=>cmp(abs(sub(r[k],y[j])),e)<=0)?i+1:null).filter(Boolean);$("decode").textContent=matches.length?"Compatible: "+matches.map(i=>"S"+i).join(", "):"No candidate is compatible — withhold identification."}catch(err){$("decode").textContent=err.message}}
function download(){if(!last)return;const {X,e,costs,names,allowed,out}=last;const certificate={schema:"ffls-finite-observability-r01",scope:"Conditional on complete finite candidate list and independent closed error boxes",candidate_predictions:X.map(r=>r.map(show)),error:show(e),costs:costs.map(show),channels:names,allowed_channels:allowed.map(k=>names[k]),pairs:out.pairs.map(([i,j])=>[i+1,j+1]),separated_pair_indices:allowed.map(k=>({channel:names[k],pairs:out.pairs.flatMap(([i,j],q)=>(out.masks[k]&(1n<<BigInt(q)))?[[i+1,j+1]]:[])})),minimum_cost_channels:out.best?.map(k=>names[k])??null,minimum_cost:out.bestCost?show(out.bestCost):null,strict_half_error_threshold:show(out.lim),unresolved_pairs:out.unresolved.map(([i,j])=>[i+1,j+1])};const u=URL.createObjectURL(new Blob([JSON.stringify(certificate,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="ffls_observation_certificate.json";a.click();URL.revokeObjectURL(u)}
if(typeof module!=="undefined")module.exports={parse,show,audit,CASES};
if(typeof document!=="undefined"){$("example").addEventListener("change",change);$("run").addEventListener("click",run);$("check").addEventListener("click",decode);$("download").addEventListener("click",download);change()}
