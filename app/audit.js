"use strict";
const gcd=(a,b)=>{a=a<0n?-a:a;b=b<0n?-b:b;while(b){[a,b]=[b,a%b]}return a||1n};
const norm=(n,d)=>{if(!d)throw Error("Zero denominator");if(d<0n){n=-n;d=-d}const g=gcd(n,d);return [n/g,d/g]};
const parse=s=>{s=String(s).trim();if(/^[+-]?\d+\/\d+$/.test(s)){const [n,d]=s.split("/").map(BigInt);return norm(n,d)}if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(s))throw Error("Invalid rational: "+s);const neg=s.startsWith("-");s=s.replace(/^[+-]/,"");const [a,b=""]=s.split(".");let n=BigInt((a||"0")+b);return norm(neg?-n:n,10n**BigInt(b.length))};
const add=(a,b)=>norm(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>norm(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);
const cmp=(a,b)=>a[0]*b[1]>b[0]*a[1]?1:a[0]*b[1]<b[0]*a[1]?-1:0;
const abs=a=>[a[0]<0n?-a[0]:a[0],a[1]],half=a=>norm(a[0],a[1]*2n),show=a=>a[1]===1n?String(a[0]):a[0]+"/"+a[1];
const Z=[0n,1n],ONE=[1n,1n];
const CASES={reserve:[["-4/3","-1","4","-19/3","1","7"],["-4","-1","4/3","-3","1","31/3"],["-4","-1","4","-3","1","7"],["-118/27","-1","40/27","-203/81","1","274/27"],["-5","-1","4","-5/3","1","7"]],pv:[["1","2","2","-3","1","2","1","2","3"],["3/10","2","11/5","-57/20","1","11/5","19/20","2","38/15"]]};
function audit(X,E,cost,allowed,r=1,labels=null){
 const pairs=[];for(let i=0;i<X.length;i++)for(let j=i+1;j<X.length;j++)if(labels===null||labels[i]!==labels[j])pairs.push([i,j]);
 const d=X[0].length,gaps=Array.from({length:d},(_,k)=>pairs.map(([i,j])=>abs(sub(X[i][k],X[j][k]))));
 const A=gaps.map((gs,k)=>gs.map(g=>cmp(g,add(E[k],E[k]))>0?1:0));
 const certified=S=>pairs.map((_,q)=>S.reduce((n,k)=>n+A[k][q],0)>=r);
 const full=certified(allowed),total=full.filter(Boolean).length;
 let lim=null;
 for(let q=0;q<pairs.length;q++){const v=allowed.map(k=>gaps[k][q]).sort((a,b)=>cmp(b,a));const h=v.length>=r?half(v[r-1]):Z;if(lim===null||cmp(h,lim)<0)lim=h}
 let best=null,bestCost=null;
 const lexLess=(a,b)=>a.some((v,i)=>v!==b[i]&&a.slice(0,i).every((w,j)=>w===b[j])&&v<b[i]);
 if(total===pairs.length)for(let b=0;b<2**allowed.length;b++){const sel=[];let c=Z;for(let q=0;q<allowed.length;q++)if(b&(1<<q)){const k=allowed[q];sel.push(k);c=add(c,cost[k])}
  if(certified(sel).every(Boolean)&&(best===null||cmp(c,bestCost)<0||(cmp(c,bestCost)===0&&(sel.length<best.length||(sel.length===best.length&&lexLess(sel,best)))))){best=sel;bestCost=c}}
 return {pairs,A,total,best,bestCost,lim,unresolved:pairs.filter((_,i)=>!full[i])};
}
const $=id=>document.getElementById(id);let last=null;
function change(){const name=$("example").value;if(CASES[name])$("matrix").value=CASES[name].map(r=>r.join(",")).join("\n");else $("matrix").value="0,0,0\n2,2,2\n4,4,4";$("costs").value="";$("labels").value="";$("allowed").value="all";$("error").value="1/5";$("erasures").value="0";$("corruptions").value="0";run()}
function run(){
 try{
  $("err").textContent="";$("decode").textContent="";$("obs").style.display="none";$("download").disabled=true;last=null;
  const X=$("matrix").value.trim().split(/\n+/).map(r=>r.split(",").map(parse));const d=X[0].length;
  if(X.length<2||X.length>25||d<1||d>12||X.some(r=>r.length!==d))throw Error("Use 2–25 candidates of the same dimension (1–12 channels).");
  let E=$("error").value.split(",").map(parse);if(E.length===1)E=Array(d).fill(E[0]);if(E.length!==d||E.some(e=>cmp(e,Z)<0))throw Error("Supply one nonnegative error or one per channel.");
  const s=Number($("erasures").value),t=Number($("corruptions").value),r=2*t+s+1;if(!Number.isInteger(s)||!Number.isInteger(t)||s<0||t<0||s>12||t>6)throw Error("Use valid nonnegative integer fault budgets.");
  const L=$("labels").value.trim()?$("labels").value.split(",").map(x=>x.trim()):null;
  if(L&&(L.length!==X.length||L.some(x=>!x)))throw Error("Provide one nonempty label per candidate.");
  const costs=$("costs").value.trim()?$("costs").value.split(",").map(parse):Array(d).fill(ONE);
  if(costs.length!==d||costs.some(c=>cmp(c,Z)<=0))throw Error("Supply one positive cost per channel.");
  const preset=$("example").value!=="custom";const names=Array.from({length:d},(_,k)=>preset&&d%3===0?"x"+(Math.floor(k/3)+1)+"."+["L","M","U"][k%3]:"Channel "+(k+1));
  const allowed=Array.from({length:d},(_,i)=>i).filter(i=>$("allowed").value==="all"||i%3===1);
  const out=audit(X,E,costs,allowed,r,L),feasible=out.best!==null;
  $("summary").className="result"+(feasible?"":" fail");$("summary").replaceChildren();
  const title=document.createElement("h3");title.textContent=!out.pairs.length?"No cross-label pair requires separation":feasible?"Guaranteed pairwise separation":"No universal separation";$("summary").append(title);
  const p=document.createElement("p");p.textContent="Required disjoint channels per pair: "+r+". "+(feasible?"Optimal scope: "+(out.best.map(k=>names[k]).join(", ")||"none")+" · exact cost "+show(out.bestCost):"Uncertified pair(s): "+out.unresolved.map(([i,j])=>"S"+(i+1)+"/S"+(j+1)).join(", "));$("summary").append(p);
  $("k").textContent=X.length;$("pair").textContent=out.total+"/"+out.pairs.length;$("min").textContent=feasible?out.best.length:"—";$("limit").textContent=out.lim===null?"N/A":show(out.lim);
  $("channelRows").replaceChildren();
  for(const k of allowed){const row=document.createElement("tr"),td=document.createElement("td"),count=document.createElement("td"),barCell=document.createElement("td"),bg=document.createElement("div"),fg=document.createElement("div");td.textContent=names[k]+(feasible&&out.best.includes(k)?" ✓":"");const N=out.A[k].reduce((a,b)=>a+b,0);count.textContent=N+"/"+out.pairs.length;bg.className="bar";fg.style.width=(out.pairs.length?100*N/out.pairs.length:0)+"%";bg.append(fg);barCell.append(bg);row.append(td,count,barCell);$("channelRows").append(row)}
  $("obs").style.display=feasible&&out.best.length?"block":"none";$("y").value="";
  last={X,E,costs,names,allowed,out,r,s,t,L};$("download").disabled=false;
 }catch(err){$("err").textContent=err.message;$("summary").className="result fail";$("summary").textContent="Audit not available: invalid input.";["k","pair","min","limit"].forEach(id=>$(id).textContent="—");$("channelRows").replaceChildren()}
}
function decode(){try{if(!last?.out.best)throw Error("Run a feasible audit first.");const {X,E,out,s,t,L}=last;const y=$("y").value.split(",").map(v=>v.trim()==="?"?null:parse(v));if(y.length!==out.best.length)throw Error("Supply one value per selected channel.");if(y.filter(v=>v===null).length>s)throw Error("Erasure budget exceeded — withhold identification.");const matches=X.flatMap((row,i)=>out.best.reduce((a,k,j)=>a+(y[j]!==null&&cmp(abs(sub(row[k],y[j])),E[k])>0?1:0),0)<=t?[i]:[]);const labels=[...new Set(matches.map(i=>L?L[i]:"S"+(i+1)))];$("decode").textContent=!labels.length?"No compatible candidate — withhold identification.":labels.length===1?"Unique compatible "+(L?"label: ":"candidate: ")+labels[0]:"Multiple compatible targets — withhold: "+labels.join(", ")}catch(err){$("decode").textContent=err.message}}
function download(){if(!last)return;const {X,E,costs,names,allowed,out,r,s,t,L}=last;const certificate={schema:"ffls-finite-observability-r02",scope:"Conditional on complete finite candidate list, Cartesian closed intervals and declared corruption/erasure contract",candidate_predictions:X.map(row=>row.map(show)),half_errors:E.map(show),costs:costs.map(show),decision_labels:L,required_pair_multiplicity:r,reported_erasures:s,arbitrary_corruptions:t,channels:names,allowed_channels:allowed.map(k=>names[k]),pairs:out.pairs.map(([i,j])=>[i+1,j+1]),separated_pair_indices:allowed.map(k=>({channel:names[k],pairs:out.pairs.flatMap(([i,j],q)=>out.A[k][q]?[[i+1,j+1]]:[])})),minimum_cost_channels:out.best?.map(k=>names[k])??null,minimum_cost:out.bestCost!==null?show(out.bestCost):null,strict_uniform_half_error_threshold:out.lim===null?null:show(out.lim),unresolved_pairs:out.unresolved.map(([i,j])=>[i+1,j+1])};const u=URL.createObjectURL(new Blob([JSON.stringify(certificate,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="ffls_r02_observation_certificate.json";a.click();URL.revokeObjectURL(u)}
function renderEV(){const rows=EV_SUMMARY.filter(x=>x.target===$("evTarget").value&&x.lambda===$("evStress").value&&String(x.r)===$("evR").value);$("evRows").replaceChildren();for(const x of rows){const row=document.createElement("tr");[x.budget,(x.scope||"none").replaceAll("_"," ").replaceAll(";"," · "),x.weeks+"/"+x.total,(100*x.pairs/x.pair_total).toFixed(2)+"%",x.oracle+"/"+x.total,x.full+"/"+x.total].forEach(v=>{const td=document.createElement("td");td.textContent=v;row.append(td)});$("evRows").append(row)}}
if(typeof module!=="undefined")module.exports={parse,show,audit,CASES};
if(typeof document!=="undefined"){$("example").addEventListener("change",change);$("run").addEventListener("click",run);$("check").addEventListener("click",decode);$("download").addEventListener("click",download);["evTarget","evStress","evR"].forEach(id=>$(id).addEventListener("change",renderEV));change();renderEV()}
