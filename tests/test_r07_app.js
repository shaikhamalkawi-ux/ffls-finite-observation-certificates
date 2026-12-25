const fs=require('fs'),vm=require('vm'),assert=require('assert');const cx={window:{}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../app/r07_data.js','utf8'),cx);
const d=cx.window.R07_DATA, app=require('../app/r07.js');
assert.equal(d.cases.length,48);assert.equal(d.sensitivity.length,8);assert.equal(d.eligible,474);assert.equal(d.eligible_modules,322);
for(const c of d.cases){assert.equal(c.status,'exact');assert.equal(c.lower_float,c.upper_float);assert(c.upper_float>0);assert.equal(c.physical_nonnegative,1);}
assert(d.sensitivity.some(c=>c.alternate===0));assert(d.sensitivity.some(c=>c.alternate>18));
class Elem{constructor(){this.children=[];this.selectedIndex=0;this.events={};this._t='';}set textContent(v){this._t=v;this.children=[];}get textContent(){return this._t;}appendChild(x){this.children.push(x);}addEventListener(k,v){this.events[k]=v;}}
let els={};let doc={createElement:()=>new Elem(),getElementById:k=>els[k]||(els[k]=new Elem())};app.init(d,doc);
for(let i=0;i<48;i++){els['r07-case'].selectedIndex=i;els['r07-case'].events.change();assert.equal(els['r07-cases'].children[0].children[3].textContent,app.fmt(d.cases[i].upper_float,d.cases[i].unit));}
for(let i=0;i<8;i++){els['r07-sensitivity'].selectedIndex=i;els['r07-sensitivity'].events.change();assert.equal(els['r07-sensitivity-rows'].children[0].children[1].textContent,app.fmt(d.sensitivity[i].alternate,d.sensitivity[i].unit));}
for(let i=0;i<4;i++){els['r07-prediction'].selectedIndex=i;els['r07-prediction'].events.change();assert.equal(els['r07-prediction-rows'].children.length,5);}
console.log('PASS R07 48 exact cases, 8 sensitivity cases, four heldout selectors and zero-radius boundary');
