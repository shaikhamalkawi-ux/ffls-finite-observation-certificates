const assert=require('node:assert/strict');
const d=require('../app/r04_data.js'), {R04_case,R04_bounds}=require('../app/r04.js');
assert.equal(d.cases.length,54);assert.equal(d.transfer.length,48);assert.equal(d.minimax.length,27);
let checks=0;
for(const c of d.cases){assert.equal(R04_case(c.site,c.scope,c.variant,d),c);assert.ok(c.joint_span<c.cart_span);assert.ok(c.joint_lo<=c.cart_lo);assert.ok(c.joint_hi>=c.joint_lo);assert.ok(c.cart_gate<=c.joint_gate);assert.equal(R04_bounds(c,'joint').startsWith('['),!c.joint_tight);checks++;}
assert.equal(d.cases.reduce((n,c)=>n+c.joint_gate,0),50);assert.equal(d.cases.reduce((n,c)=>n+c.cart_gate,0),6);
assert.equal(d.cases.reduce((n,c)=>n+c.joint_tight,0),38);assert.equal(d.cases.reduce((n,c)=>n+c.cart_tight,0),52);
assert.equal(d.sensitivity.oldRadius.toFixed(3),'406.749');assert.equal(d.sensitivity.newRadius.toFixed(3),'167.422');
console.log('R04 app cases checked:',checks,'heldout',d.transfer.length,'minimax',d.minimax.length);
