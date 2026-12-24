"use strict";
const R04_fmt=(x)=>Number(x).toFixed(3);
function R04_case(site,scope,variant,data=R04_DATA) {return data.cases.find(c=>c.site===site&&c.scope===scope&&c.variant===variant);}
function R04_bounds(c,prefix){const l=c[prefix+"_lo"],u=c[prefix+"_hi"];return c[prefix+"_tight"]?R04_fmt(l)+" W":"["+R04_fmt(l)+", "+R04_fmt(u)+"] W";}
function R04_row(parent,texts){const tr=document.createElement("tr");for(const text of texts){const td=document.createElement("td");td.textContent=text;tr.append(td)}parent.append(tr)}
function R04_render(reset=false){
 const site=$("jointSite").value;
 if(reset){$("jointScope").replaceChildren();const scopes=R04_DATA.cases.filter(c=>c.site===site&&c.variant==="crisp").map(c=>c.scope);
   for(const s of scopes){const o=document.createElement("option");o.value=s;o.textContent=s==="train_pool"?"Pooled training":site==="Mexico"?"Day "+s:s;$("jointScope").append(o)}$("jointScope").value="train_pool"}
 const c=R04_case(site,$("jointScope").value,$("jointVariant").value);if(!c)return;
 const mm=R04_DATA.minimax.find(r=>r.site===site&&r.scope===c.scope);
 $("jointOriginal").textContent=c.original_cart_status==="infeasible"?"No solution":c.original_cart_status;
 $("jointCart").textContent=R04_bounds(c,"cart");$("jointBound").textContent=R04_bounds(c,"joint");
 $("jointMinimax").textContent=R04_fmt(mm.radius_W)+" W";
 $("jointGate").textContent=(c.cart_gate?"Possible":"Impossible")+" → "+(c.joint_gate?"Possible":"Impossible");
 $("jointSpan").textContent=(100*(1-c.joint_span/c.cart_span)).toFixed(1)+"% narrower";
 $("jointRowGap").textContent=R04_fmt(c.max_gap)+" W";
 $("jointInfo").textContent=c.n.toLocaleString()+" source rows · "+(c.variant==="spread"?"training-only spread":"crisp narrowest support")+". A zero lower bound does not prove an exact solution; a bracket is not an optimum unless endpoints agree.";
 $("jointStatus").className="result"+(c.joint_gate?"":" fail");
 $("jointStatus").textContent=c.joint_gate?"Nonnegative joint support is possible at the narrowest declared box, but observed row matching and exact FFLS equality are separate contracts.":"Nonnegative support is impossible at any wider declared box under this fixed modal system.";
 $("jointTable").replaceChildren();
 const groups=["08–12","12–16"];for(let i=0;i<2;i++)R04_row($("jointTable"),[groups[i],r03tri(c.b[i]),r03tri(c.cart[i]),r03tri(c.joint[i])]);
 $("jointExact").textContent=JSON.stringify({case:c,minimax:mm},null,2);
 $("jointTransfer").replaceChildren();for(const a of R04_DATA.transfer.filter(r=>r.site===site)){
  R04_row($("jointTransfer"),[a.scope,a.model.replaceAll("_"," "),a.n,R04_fmt(a.mae),R04_fmt(a.max_gap),(100*a.cover0/a.n).toFixed(1)+"%",(100*a.cover10/a.n).toFixed(1)+"%"])
 }
}
if(typeof module!=="undefined")module.exports={R04_case,R04_bounds};
if(typeof document!=="undefined"){
 $("jointSite").addEventListener("change",()=>R04_render(true));
 ["jointScope","jointVariant"].forEach(s=>$(s).addEventListener("change",()=>R04_render(false)));
 $("jointExport").addEventListener("click",()=>{const c=R04_case($("jointSite").value,$("jointScope").value,$("jointVariant").value);const blob=new Blob([JSON.stringify(c,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="FFLS_R04_case.json";a.click();URL.revokeObjectURL(a.href)});
 R04_render(true);
}
