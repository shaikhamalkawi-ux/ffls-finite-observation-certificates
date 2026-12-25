(function(root){
'use strict';
const fmt=(x,u)=>u==='ratio'?Number(x).toFixed(6):Number(x).toFixed(3);
function init(d,doc){
 const el=id=>doc.getElementById(id);
 if(!d||!el('r07-case'))return;
 const add=(e,t)=>{let o=doc.createElement('option');o.textContent=t;e.appendChild(o);};
 const fill=(body,rows)=>{body.textContent='';for(let row of rows){let tr=doc.createElement('tr');for(let val of row){let td=doc.createElement('td');td.textContent=val;tr.appendChild(td);}body.appendChild(tr);}};
 d.cases.forEach(c=>add(el('r07-case'),[c.scope,c.model,c.response,c.support].join(' · ')));
 d.sensitivity.forEach(c=>add(el('r07-sensitivity'),[c.model,c.response,c.support].join(' · ')));
 let modes=['ratio_raw|group5','ratio_reported|group5','ratio_raw|family','ratio_reported|family'];modes.forEach(x=>add(el('r07-prediction'),x));
 function showCase(){let c=d.cases[el('r07-case').selectedIndex];if(!c)return;fill(el('r07-cases'),[[c.curves,c.modules,fmt(c.lower_float,c.unit),fmt(c.upper_float,c.unit),c.unit,c.status,c.nodes,c.physical_nonnegative?'yes':'no']]);}
 function showSensitivity(){let c=d.sensitivity[el('r07-sensitivity').selectedIndex];if(!c)return;fill(el('r07-sensitivity-rows'),[[fmt(c.primary,c.unit),fmt(c.alternate,c.unit),fmt(c.signed_change,c.unit),c.unit,c.status,c.affected_curves]]);}
 function showPrediction(){let key=modes[el('r07-prediction').selectedIndex];let rows=d.metrics.filter(x=>x.variant+'|'+x.split===key);fill(el('r07-prediction-rows'),rows.map(x=>[x.model,x.modules,x.curves,(x.module_mean_MAE*100).toFixed(3),(x.worst_curve*100).toFixed(3),x.negative]));}
 el('r07-count').textContent=d.cases.filter(c=>c.status==='exact').length+' / '+d.cases.length+' exact primary scopes; '+d.eligible+' later current curves from '+d.eligible_modules+' modules. '+d.sensitivity.length+' post-audit exact sensitivity scopes.';
 el('r07-case').addEventListener('change',showCase);el('r07-sensitivity').addEventListener('change',showSensitivity);el('r07-prediction').addEventListener('change',showPrediction);
 showCase();showSensitivity();showPrediction();
}
if(typeof module!=='undefined')module.exports={fmt,init};else init(root.R07_DATA,document);
})(typeof window!=='undefined'?window:globalThis);
