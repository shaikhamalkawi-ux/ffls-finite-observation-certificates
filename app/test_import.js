const assert=require('assert'),fs=require('fs'),I=require('./engineer_import.js'),L=require('./engineer_logic.js'),S=require('./r09_solver.js');
const text=fs.readFileSync(__dirname+'/engineer_template.csv','utf8'),rows=I.csv(text),data=I.parse(rows),result=S.solve(L.contract(data.state),10000);
assert.equal(result.status,'exact');assert.equal(result.upper,'13799/3500000');assert.equal(L.decide(result.lower,result.upper,data.tau),'incompatible');
assert.equal(I.decimal('1.234E-3'),'0.001234');assert.deepEqual(I.csv('a,"b,c"\r\n"d""e",f'),[['a','b,c'],['d"e','f']]);
const mutate=(i,j,v)=>{const r=rows.map(x=>x.slice());r[i][j]=v;return r};
for(const r of [mutate(2,5,'0'),mutate(2,2,''),mutate(2,7,'-1'),mutate(2,9,'-1'),mutate(2,3,'9'),mutate(0,0,'wrong')])assert.throws(()=>I.parse(r));
const one=[I.HEAD,['A','1','','9','11','10','','0','','0.25','mm'],['B','1','','8.5','11.5','','','','','','']];
assert.equal(S.solve(L.contract(I.parse(one).state),10000).upper,'1/4');
console.log('CSV template, exact NIST 3-level replay, one-dimensional blanks, quoting/exponents, 6 invalid-input cases PASS');
