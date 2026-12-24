"use strict";
const fs=require("fs"),vm=require("vm"),assert=require("assert"),path=require("path");
const base=path.resolve(__dirname,"..");const ctx=vm.createContext({});
for(const f of ["audit.js","pv_r03_data.js","r03.js"])vm.runInContext(fs.readFileSync(path.join(base,"app",f),"utf8"),ctx);
const rows=fs.readFileSync(path.join(base,"results/parent_group_faults.csv"),"utf8").trim().split(/\r?\n/);
const cols=rows.shift().split(",");let n=0;
for(const line of rows){const r=Object.fromEntries(line.split(",").map((x,i)=>[cols[i],x]));
 const js=vm.runInContext(`(()=>{let X=CASES[${JSON.stringify(r.case==="Reserve"?"reserve":"pv")}].map(x=>x.map(parse));let G=Array.from({length:X[0].length/3},(_,j)=>[3*j,3*j+1,3*j+2]);const q=groupAudit(X,Array(X[0].length).fill(parse(${JSON.stringify(r.half_error)})),G,${Number(r.r)});return {groups:q.groups,min:q.min===null?"":String(q.min.length),lim:show(q.lim)}})()`,ctx);
 assert.equal(js.groups,Number(r.group_pairs_certified));assert.equal(js.min,r.group_opt_count);assert.equal(js.lim,r.strict_group_threshold);n++;
}
const pv=vm.runInContext("PV_R03",ctx);assert.equal(pv.cases.length,42);assert.equal(pv.transfer.length,36);
assert.equal(pv.cases.filter(x=>x.rawStatus==="infeasible").length,42);
assert.equal(pv.cases.filter(x=>x.minimal.status==="finite"&&x.minimal.count==="1").length,41);
assert.equal(pv.cases.filter(x=>x.spread.status==="finite"&&x.spread.count==="1").length,41);
assert.equal(pv.cases.filter(x=>!x.spread.physical).length,26);
assert(pv.cases.every(x=>x.minimal.tight&&x.spread.tight));
const pooled=pv.cases.find(x=>x.policy==="range"&&x.scope==="train_pool");assert(Math.abs(pooled.minimal.decimal-5.285863)<1e-6);assert(Math.abs(pooled.spread.decimal-5.825927)<1e-6);assert(!pooled.spread.physical);
console.log("Exact JS/Python group comparisons:",n,"; measured case data checks: 42 systems and 36 transfer rows");
