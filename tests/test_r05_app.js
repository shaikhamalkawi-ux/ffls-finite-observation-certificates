const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const root=path.resolve(__dirname,".."),context={window:{}};vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(root,"app/r05_data.js"),"utf8"),context);
const d=context.window.R05_DATA;assert.equal(d.cases.length,106);assert.equal(d.transfer.length,160);assert.equal(d.sourceQA.completeCurves,1360);assert.equal(d.sourceQA.endpointObserved+d.sourceQA.endpointMissing,d.sourceQA.completeCurves);
for(const x of d.cases){
 assert(x.lower>=0&&x.upper>=x.lower&&x.priorUpper+1e-9>=x.upper);
 assert(x.paired<=x.cartesian+1e-8);assert(x.shuffled<=x.cartesian+1e-8);
 assert(x.shuffleMin<=x.shuffled&&x.shuffled<=x.shuffleMax);
 assert(x.status==="obstructed_faces"||x.status==="obstructed_directed");
 assert(x.width.length===4&&x.width.every(w=>typeof w==="string"));
}
assert.equal(d.cases.filter(x=>x.status==="obstructed_faces"&&["Mexico","Switzerland"].includes(x.site)).length,12);
assert.equal(d.cases.filter(x=>x.site.startsWith("OptimalPV")).length,12);
assert.equal(d.cases.filter(x=>x.site==="NREL").length,40);
// Minimal DOM replay exercises the real application's first load and every control.
class E {constructor(){this.children=[];this.value="";this.style={};this.handlers={};this.textContent="";}append(...a){this.children.push(...a);if(!this.value&&a[0] instanceof E&&a[0].value)this.value=a[0].value;}replaceChildren(...a){this.children=[...a];this.value="";}addEventListener(k,f){this.handlers[k]=f;}}
const els=Object.fromEntries(["r05-cohort","r05-case","r05-status","r05-detail","r05-spans","r05-split","r05-transfer"].map(k=>[k,new E()]));
els["r05-split"].value="leave_one_module_out_STC_normalized";
context.document={getElementById:k=>els[k],createElement:()=>new E(),createTextNode:s=>s};
vm.runInContext(fs.readFileSync(path.join(root,"app/r05.js"),"utf8"),context);
for(const c of new Set(d.cases.map(x=>x.site))){
 els["r05-cohort"].value=c;els["r05-cohort"].handlers.change();
 for(const [i,x] of d.cases.entries())if(x.site===c){els["r05-case"].value=String(i);els["r05-case"].handlers.change();assert(els["r05-status"].textContent.includes("obstruction"));assert.equal(els["r05-detail"].children.length,7);}
}
for(const s of ["leave_one_module_out_STC_normalized","held_irradiance_800_1100"]){els["r05-split"].value=s;els["r05-split"].handlers.change();assert.equal(els["r05-transfer"].children.length,4);}
console.log("R05 app verified: 106 measured records, 160 transfer records, every case selection and both holdout controls");
