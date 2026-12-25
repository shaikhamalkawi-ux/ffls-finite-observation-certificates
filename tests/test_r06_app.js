const fs=require('fs'),vm=require('vm'),assert=require('assert');
const cx={window:{}};vm.runInNewContext(fs.readFileSync(__dirname+'/../app/r06_data.js','utf8'),cx);
const d=cx.window.R06_DATA,app=require('../app/r06.js');
assert.equal(d.cases.length,110);assert.equal(d.modules.length,8);
for(const c of d.cases){assert.equal(c.status,'exact');assert.equal(c.lower,c.upper);assert(app.rational(c.upper)>0);assert(app.rational(c.upper)<=app.rational(c.old_upper)+1e-8);}
class Elem{constructor(){this.children=[];this.selectedIndex=0;this.events={};this.textContent='';}appendChild(x){this.children.push(x);}addEventListener(k,v){this.events[k]=v;}}
const els={};const doc={createElement:()=>new Elem(),getElementById:k=>els[k]||(els[k]=new Elem())};
app.init(d,doc);assert.equal(els.r06Case.children.length,110);assert.equal(els.r06Module.children.length,8);
for(let i=0;i<110;i++){els.r06Case.selectedIndex=i;els.r06Case.events.change();assert(els.r06Exact.textContent.includes(d.cases[i].upper));}
for(let i=0;i<8;i++){els.r06Module.selectedIndex=i;els.r06Module.events.change();assert(els.r06ModuleNote.textContent.includes(d.modules[i].complete_sweeps));}
console.log('R06 app: all 110 case and 8 module selections passed');
