"use strict";
function groupAudit(X,E,groups,r){
 const a=audit(X,E,Array(X[0].length).fill(ONE),Array.from({length:X[0].length},(_,i)=>i),r);
 const G=groups.map(g=>a.pairs.map((_,q)=>g.some(k=>a.A[k][q])?1:0));
 const total=a.pairs.filter((_,q)=>G.reduce((n,g)=>n+g[q],0)>=r).length;
 let min=null;for(let b=0;b<2**groups.length;b++){
  const S=groups.map((g,i)=>i).filter(i=>b&(1<<i));
  if(a.pairs.every((_,q)=>S.reduce((n,k)=>n+G[k][q],0)>=r)&&(min===null||S.length<min.length))min=S;
 }
 let lim=null;
 for(const [i,j] of a.pairs){
  const gaps=groups.map(g=>g.map(k=>half(abs(sub(X[i][k],X[j][k])))).sort((a,b)=>cmp(b,a))[0]).sort((a,b)=>cmp(b,a));
  const v=gaps.length>=r?gaps[r-1]:Z;if(lim===null||cmp(v,lim)<0)lim=v;
 }
 return {pairs:a.pairs.length,coord:a.total,groups:total,min,lim};
}
const R03policy={range:"Range (min / median / max)",p10p90:"10th / 50th / 90th percentile",p25p75:"25th / 50th / 75th percentile"};
function r03fmt(x){if(typeof x!=="string")return String(x);const q=x.split("/");return (Number(q[0])/(q.length===2?Number(q[1]):1)).toFixed(4)}
function r03tri(t){return "("+t.map(r03fmt).join(", ")+")"}
function r03row(table,values){const tr=document.createElement("tr");values.forEach(v=>{const td=document.createElement("td");td.textContent=v;tr.append(td)});table.append(tr)}
function r03case(){
 const p=$("pvPolicy").value,s=$("pvScope").value,c=PV_R03.cases.find(x=>x.policy===p&&x.scope===s);if(!c)return;
 $("pvOriginal").textContent="No exact FFLS solution";
 $("pvCount").textContent=c.minimal.status==="continuum"?"Continuum":c.minimal.count+" finite solution";
 $("pvPhysical").textContent=c.spread.physical?"Possible (not validated)":"Impossible with fixed modal";
 $("pvDelta").textContent=c.minimal.decimal.toFixed(3)+" W";
 $("pvSpread").textContent=c.spread.decimal.toFixed(3)+" W";
 $("pvInfo").textContent="Morning "+c.n[0]+" observations · afternoon "+c.n[1]+" · policy "+R03policy[p]+". Model discrepancy is not measurement error; the original measured RHS is unchanged.";
 $("pvTable").replaceChildren();
 for(let i=0;i<2;i++)r03row($("pvTable"),[i===0?"Morning":"Afternoon",r03tri(c.A[i][0]),r03tri(c.A[i][1]),r03tri(c.b[i]),r03tri(c.minimal.rhs[i]),r03tri(c.spread.rhs[i])]);
 $("pvCoef").replaceChildren();for(let j=0;j<2;j++)r03row($("pvCoef"),["x"+(j+1),r03tri(c.minimal.model[j]),r03tri(c.spread.model[j]),r03fmt(c.spread.h[j])]);
 $("pvStatus").className="result"+(c.spread.physical?"":" fail");
 $("pvStatus").textContent=c.spread.physical?"The nonnegative support gate is possible, but held-out measurements still test model adequacy.":"Nonnegative power support is impossible for these fixed modal equations and coefficient intervals. Do not use the repaired model as physical truth.";
 $("pvExact").textContent=JSON.stringify(c,null,2);
 const rows=PV_R03.transfer.filter(a=>a.policy===p&&a.mode===$("pvMode").value);
 $("pvTransfer").replaceChildren();for(const a of rows)r03row($("pvTransfer"),[a.day,a.status,a.ols.toFixed(3),a.modal.toFixed(3),a.minError.toFixed(3),a.spreadError.toFixed(3)]);
}
function r03group(){
 try{const X=CASES[$("groupCase").value].map(x=>x.map(parse));let e=parse($("groupWidth").value);if(cmp(e,Z)<0)throw Error("Use a nonnegative width.");const r=Number($("groupR").value);
 const G=Array.from({length:X[0].length/3},(_,j)=>[3*j,3*j+1,3*j+2]);const q=groupAudit(X,Array(X[0].length).fill(e),G,r);
 $("groupResult").textContent="Scalar certification: "+q.coord+"/"+q.pairs+" pairs. Group certification: "+q.groups+"/"+q.pairs+" pairs. "+(q.min===null?"No feasible group subset.":"Minimum "+q.min.length+" groups.")+" Strict group half-width threshold: "+show(q.lim)+".";
 }catch(err){$("groupResult").textContent=err.message}
}
if(typeof module!=="undefined"){module.exports={groupAudit};}
if(typeof document!=="undefined"){
 ["pvPolicy","pvScope","pvMode"].forEach(x=>$(x).addEventListener("change",r03case));
 ["groupCase","groupWidth","groupR"].forEach(x=>$(x).addEventListener("change",r03group));
 $("pvExport").addEventListener("click",()=>{const c=PV_R03.cases.find(x=>x.policy===$("pvPolicy").value&&x.scope===$("pvScope").value);const u=URL.createObjectURL(new Blob([JSON.stringify(c,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="ffls_r03_measured_case.json";a.click();URL.revokeObjectURL(u)});
 r03case();r03group();
}
