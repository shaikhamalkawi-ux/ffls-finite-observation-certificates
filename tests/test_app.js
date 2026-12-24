const assert=require("assert");
const {parse,show,audit,CASES}=require("../app/audit.js");
const fs=require("fs"),path=require("path");
let checks=0;
const lines=fs.readFileSync(path.join(__dirname,"../results/parent_robust.csv"),"utf8").trim().split(/\r?\n/).slice(1);
for(const line of lines){const [name,r,e,n,p,cost,scope,gr,mc,lim]=line.split(",");const X=CASES[name==="Reserve"?"reserve":"pv"].map(row=>row.map(parse));const d=X[0].length;const result=audit(X,Array(d).fill(parse(e)),Array(d).fill(parse("1")),Array.from({length:d},(_,k)=>k),+r);assert.equal(result.pairs.length,+n);assert.equal(result.total,+p);assert.equal(result.bestCost===null?"":show(result.bestCost),cost);assert.equal(show(result.lim),lim);checks++}
const X=[[0,0],[1,0],[3,3]].map(row=>row.map(parse));const E=[parse(1),parse("1/10")];const c=[parse(1),parse(1)];
assert.deepEqual(audit(X,E,c,[0,1],1,["A","A","B"]).best,[1]);checks++;
assert.equal(audit(X,E,c,[0,1],2,["A","A","B"]).best,null);checks++;
console.log("Python CSV / browser exact rational checks: "+checks);
