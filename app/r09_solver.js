/* Exact rational tiny-contract oracle, original code CC0. Node or Web Worker. */
'use strict';
function gcd(a,b){a=a<0n?-a:a;b=b<0n?-b:b;while(b){let r=a%b;a=b;b=r;}return a||1n}
class Q{
 constructor(n,d=1n){if(!d)throw Error('zero denominator');if(d<0n){n=-n;d=-d}const g=gcd(n,d);this.n=n/g;this.d=d/g}
 static read(v){if(typeof v!=='string'&&typeof v!=='number')throw Error('invalid rational');let s=String(v).trim();if(!/^[+-]?\d+(?:\/\d+|\.\d+)?$/.test(s)||s.length>300)throw Error('use integer, decimal or p/q (max 300 characters)');if(s.includes('/')){let [a,b]=s.split('/');return new Q(BigInt(a),BigInt(b))}if(s.includes('.')){let [a,b]=s.split('.');let neg=a.startsWith('-');return new Q(BigInt(a+b)*(neg&&BigInt(a+b)>0n?-1n:1n),10n**BigInt(b.length))}return new Q(BigInt(s))}
 add(b){return new Q(this.n*b.d+b.n*this.d,this.d*b.d)} sub(b){return this.add(b.neg())} neg(){return new Q(-this.n,this.d)} mul(b){return new Q(this.n*b.n,this.d*b.d)} div(b){return new Q(this.n*b.d,this.d*b.n)} cmp(b){const c=this.n*b.d-b.n*this.d;return c<0n?-1:c>0n?1:0} abs(){return this.n<0n?this.neg():this} toString(){return this.d===1n?String(this.n):this.n+'/'+this.d} 
}
const Z=new Q(0n),O=new Q(1n);const sum=a=>a.reduce((x,y)=>x.add(y),Z), dot=(a,b)=>sum(a.map((x,i)=>x.mul(b[i]))),max=a=>a.reduce((x,y)=>x.cmp(y)>0?x:y),min=a=>a.reduce((x,y)=>x.cmp(y)<0?x:y);
function make(C){
 if(!C||!Array.isArray(C.mode)||!Array.isArray(C.halfwidth)||!Array.isArray(C.groups))throw Error('provide mode, halfwidth, groups');
 const k=C.mode.length;if(k<1||k>2||C.halfwidth.length!==k||C.groups.length<1||C.groups.length>3)throw Error('browser limit: 1–2 coefficients and 1–3 blocks; use Python for larger cases');
 let m=C.mode.map(Q.read),h=C.halfwidth.map(Q.read),fs=[];if(h.some(v=>v.cmp(Z)<0))throw Error('negative halfwidth');
 for(let g of C.groups){
  if(!Array.isArray(g.support)||g.support.length<1||g.support.length>3||!Array.isArray(g.target)||g.target.length!==2||g.support.some(a=>!Array.isArray(a)||a.length!==k))throw Error('each block needs 1–3 support vectors of matching dimension and two target endpoints');
  let [lo,hi]=g.target.map(Q.read);if(lo.cmp(hi)>0)throw Error('unordered target');
  for(let side=0;side<2;side++){
   let f=[],seen=new Set();
   for(let a of g.support.map(x=>x.map(Q.read))){
    let p=a.map(x=>max([Z,x])),n=a.map(x=>max([Z,x.neg()])),b=dot(a,m),s=dot(a.map(x=>x.abs()),h);
    let q=side?n.concat(p):p.concat(n),c=side?hi.sub(b).sub(s):b.sub(s).sub(lo),key=q.map(String).join(',')+';'+c;
    if(!seen.has(key)){seen.add(key);f.push([q,c])}
   }fs.push(f)
  }
 }return fs;
}
function E(fs,d){return max(fs.map(g=>min(g.map(([q,c])=>c.sub(dot(q,d)))).abs()))}
function square(rows,n){
 let M=rows.map(([a,b])=>[...a,b]);for(let j=0;j<n;j++){
  let k=M.findIndex((r,i)=>i>=j&&r[j].n!==0n);if(k<0)return null;[M[j],M[k]]=[M[k],M[j]];let v=M[j][j];M[j]=M[j].map(x=>x.div(v));
  for(let i=0;i<n;i++)if(i!==j&&M[i][j].n!==0n){let z=M[i][j];M[i]=M[i].map((x,l)=>x.sub(z.mul(M[j][l])))}
 }return M.map(r=>r[n])
}
function solve(C,limit=45000){
 let fs=make(C),n=fs[0][0][0].length,p=n+1,zero=Array(n).fill(Z),best=E(fs,zero),d=zero,cnt=0,leaves=0,capped=false;
 const directed=max([Z,...fs.flat().map(([q,c])=>c.neg())]);
 let base=fs.flat().map(([q,c])=>[[...q,O.neg()],c]);for(let j=0;j<p;j++)base.push([Array.from({length:p},(_,i)=>i===j?O.neg():Z),Z]);
 function branch(path,i){
  if(capped||best.cmp(directed)===0)return;
  if(i<fs.length){for(let j=0;j<fs[i].length;j++)branch([...path,[i,j]],i+1);return}
  leaves++;let rows=base.concat(path.map(([g,j])=>{let [q,c]=fs[g][j];return [[...q.map(v=>v.neg()),O.neg()],c.neg()]}));
  function combos(ix,start){
   if(capped||best.cmp(directed)===0)return;
   if(ix.length===p){
    if(++cnt>limit){capped=true;return}let x=square(ix.map(j=>rows[j]),p);if(x&&rows.every(([q,c])=>dot(q,x).cmp(c)<=0)){let e=E(fs,x.slice(0,n));if(e.cmp(best)<0){best=e;d=x.slice(0,n)}}return;
   }
   for(let j=start;j<=rows.length-(p-ix.length);j++)combos([...ix,j],j+1);
  }combos([],0)
 }branch([],0);
 let exact=!capped||best.cmp(directed)===0;
 return {status:exact?'exact':'unresolved',lower:String(exact?best:directed),upper:String(best),width:d.map(String),bases:cnt,selectorLeaves:leaves,method:'rational vertex enumeration, or directed-bound equality'};
}
if(typeof module!=='undefined')module.exports={solve,Q,make};
if(typeof self!=='undefined'&&typeof document==='undefined')self.onmessage=e=>{try{self.postMessage({result:solve(e.data)})}catch(err){self.postMessage({error:String(err.message||err)})}};
