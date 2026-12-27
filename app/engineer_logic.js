/* Plain-table and exact decision helpers. CC0. */
(function (root, factory) {
  if(typeof module==='object' && module.exports) module.exports=factory(require('./r09_solver.js').Q);
  else root.FFLSEngineer=factory(Q);
})(typeof window==='object'?window:this,function(Q){
  'use strict';
  const zero=Q.read('0');
  function number(value,label,nonnegative=false,maxChars=32){
    const s=String(value).trim();
    if(s.length>maxChars || !/^[+-]?\d+(?:\.\d+|\/[1-9]\d*)?$/.test(s))
      throw new Error(label+': enter an integer, decimal or fraction (maximum ' +maxChars+' characters).');
    const q=Q.read(s);
    if(nonnegative && q.cmp(zero)<0)throw new Error(label+': must be nonnegative.');
    return String(q);
  }
  function trustedRational(s){
    const a=String(s).split('/');
    return new Q(BigInt(a[0]),a.length===2?BigInt(a[1]):1n);
  }
  function decide(lower,upper,tau){
    const lo=trustedRational(lower),hi=trustedRational(upper),t=Q.read(number(tau,'Tolerance',true,300));
    if(lo.cmp(hi)>0)throw new Error('Invalid result bracket.');
    return hi.cmp(t)<=0?'compatible':lo.cmp(t)>0?'incompatible':'review';
  }
  function compareFrozen(rows,tau){
    const t=number(tau,'Tolerance',true,300);
    const results=rows.map(r=>({case_id:r.case_id,label:r.label,exact:r.exact,display:r.display,decision:decide(r.exact,r.exact,t)}));
    const common=results.every(r=>r.decision==='compatible')?'compatible':results.every(r=>r.decision==='incompatible')?'incompatible':'review';
    return {tolerance:t,rows:results,decision:common};
  }
  function contract(state){
    const k=state.mode.length;
    if(k<1||k>2||state.halfwidth.length!==k)throw new Error('Choose one or two coefficients.');
    if(state.groups.length<1||state.groups.length>3)throw new Error('Choose one to three observation groups.');
    return {
      mode:state.mode.map((s,i)=>number(s,'Center '+(i+1))),
      halfwidth:state.halfwidth.map((s,i)=>number(s,'Half-width '+(i+1),true)),
      groups:state.groups.map((g,j)=>{
        if(g.support.length<1||g.support.length>3)throw new Error('Each group needs 1–3 observed rows.');
        const lo=number(g.target[0],'Group '+(j+1)+' lower target');
        const hi=number(g.target[1],'Group '+(j+1)+' upper target');
        if(Q.read(lo).cmp(Q.read(hi))>0)throw new Error('Group '+(j+1)+': lower target exceeds upper target.');
        return {target:[lo,hi],support:g.support.map((r,i)=>{
          if(r.length!==k)throw new Error('Group '+(j+1)+': wrong number of inputs.');
          return r.map((s,jj)=>number(s,'Group '+(j+1)+', row '+(i+1)+', input '+(jj+1)));
        })};
      })
    };
  }
  return {number,decide,compareFrozen,contract};
});
