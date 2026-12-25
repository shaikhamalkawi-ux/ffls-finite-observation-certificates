(function () {
  "use strict";
  const D=window.R05_DATA, get=id=>document.getElementById(id), fmt=x=>Number(x).toLocaleString("en",{maximumFractionDigits:3});
  if(!D || !get("r05-cohort")) return;
  const cohort=get("r05-cohort"), sel=get("r05-case"), split=get("r05-split");
  function option(parent,label,value){const e=document.createElement("option");e.value=value;e.textContent=label;parent.append(e);}
  for(const label of [...new Set(D.cases.map(x=>x.site))]) option(cohort,label,label);
  function fill(){sel.replaceChildren();const rows=D.cases.filter(x=>x.site===cohort.value);for(const x of rows)option(sel,x.scope+" · "+x.variant,D.cases.indexOf(x));render();}
  function row(label,value){const e=document.createElement("div");e.style.padding="7px 0";const b=document.createElement("strong");b.textContent=label+": ";e.append(b,document.createTextNode(value));return e;}
  function render(){
    const x=D.cases[Number(sel.value)]; if(!x)return;
    get("r05-status").textContent=({obstructed_faces:"Exact zero obstruction — active faces",obstructed_directed:"Exact zero obstruction — directed gap",finite:"Finite zero solutions",continuum:"Continuum of zero solutions"})[x.status]||x.status;
    const out=get("r05-detail");out.replaceChildren(row("Measured rows in scope",x.n),row("Certified endpoint discrepancy bracket (W)",fmt(x.lower)+" to "+fmt(x.upper)+(x.boundExact?" (coincident bounds)":" (not exact optimum)")),row("Minimum-width upper bound (W)",fmt(x.priorUpper)),row("Rational lower / upper",x.lowerExact+" / "+x.upperExact),row("Rational width witness (additional widths)",x.width.join(", ")),row("Enumerated zero-containment vertices",x.vertices+" (0 means directed early exit)"),row("Paired / Cartesian nonnegative minimum-support gate", (x.pairedGate?"pass":"fail")+" / "+(x.cartGate?"pass":"fail")));
    const spans=get("r05-spans");spans.replaceChildren();const max=Math.max(x.paired,x.cartesian,x.shuffled,1e-12);
    for(const [name,val,color] of [["Paired",x.paired,"#087d69"],["Cartesian",x.cartesian,"#244663"],["Shuffled median",x.shuffled,"#b86a24"]]){
      const wrap=document.createElement("div");wrap.style.margin="9px 0";wrap.append(row(name,fmt(val)+" W"));const bar=document.createElement("div");bar.style.cssText="height:12px;border-radius:4px;background:"+color+";width:"+(val/max*100)+"%;";wrap.append(bar);spans.append(wrap);}
    spans.append(row("Permutation range",fmt(x.shuffleMin)+"–"+fmt(x.shuffleMax)+" W"),row("Permuted gate passes",x.shufflePass+"/10"));
  }
  const median=xs=>{const a=[...xs].sort((a,b)=>a-b),n=a.length;return n%2?a[(n-1)/2]:(a[n/2-1]+a[n/2])/2};
  function transfer(){
    const dest=get("r05-transfer");dest.replaceChildren();
    for(const m of ["modal","ols","minimax_free","minimax_nonnegative"]){
      const rr=D.transfer.filter(x=>x.split===split.value&&x.model===m);
      dest.append(row(m.replaceAll("_"," "),fmt(median(rr.map(x=>x.mae)))+" W median module MAE; "+rr.reduce((a,x)=>a+x.c5,0)+"/"+rr.reduce((a,x)=>a+x.n,0)+" within 5 W"));
    }
  }
  cohort.addEventListener("change",fill);sel.addEventListener("change",render);split.addEventListener("change",transfer);
  fill();transfer();
})();
