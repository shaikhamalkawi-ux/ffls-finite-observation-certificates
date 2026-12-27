/* Regression tests for table input and the recorded real-case decision boundaries. */
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const {solve,Q}=require('./r09_solver.js'),L=require('./engineer_logic.js');
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(__dirname+'/engineer_cases.js','utf8'),ctx);
const cases=ctx.window.FFLS_ENGINEER_CASES.cases;
for(const c of cases){
  let r=L.compareFrozen(c.rows,c.tau);
  assert.equal(r.rows[0].decision,'compatible');assert.equal(r.rows[1].decision,'incompatible');assert.equal(r.decision,'review');
  assert.equal(L.compareFrozen(c.rows,'0').decision,'incompatible');
  assert.equal(L.compareFrozen(c.rows,'100').decision,'compatible');
  for(const row of c.rows)assert.equal(L.decide(row.exact,row.exact,row.exact),'compatible');
  console.log(c.id,'PASS exact stored threshold, extremes and equality');
}
const c=L.contract({mode:['10'],halfwidth:['0'],groups:[{target:['9','11'],support:[['1']]},{target:['8.5','11.5'],support:[['1']]}]});
let r=solve(c,10000);assert.equal(r.upper,'1/4');assert.equal(r.status,'exact');assert.equal(L.decide(r.lower,r.upper,'0.25'),'compatible');assert.equal(L.decide(r.lower,r.upper,'0.24'),'incompatible');console.log('gauge: exact 1/4, both decisions PASS');
let c2=L.contract({mode:['0','0'],halfwidth:['0','0'],groups:[{target:['-1','1'],support:[['1','0'],['0','1']]},{target:['-1','1'],support:[['1','0']]},{target:['-1','1'],support:[['0','1']]}]});
r=solve(c2,10000);assert.equal(r.upper,'0');assert.equal(r.status,'exact');console.log('2D table: exact 0 PASS');
assert.equal(L.decide('1/10','1/2','1/4'),'review');
assert.throws(()=>L.number('-1','Tolerance',true));assert.throws(()=>L.number('1/0','value'));assert.throws(()=>L.contract({...c,groups:[{target:['2','1'],support:[['1']]}]}));assert.throws(()=>L.contract({...c,halfwidth:['-1']}));
console.log('Input errors and unresolved bracket PASS');
