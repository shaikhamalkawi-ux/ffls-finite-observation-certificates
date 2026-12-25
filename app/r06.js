(function(root){
'use strict';
function rational(s){let a=String(s).split('/');return a.length===2?Number(a[0])/Number(a[1]):Number(a[0]);}
function format(s){return rational(s).toFixed(3);}
function init(d,doc){
 const el=id=>doc.getElementById(id);
 if(!d||!el('r06Case'))return;
 const add=(e,t)=>{const o=doc.createElement('option');o.textContent=t;e.appendChild(o);};
 const td=(body,vals)=>{body.textContent='';const tr=doc.createElement('tr');for(const v of vals){const x=doc.createElement('td');x.textContent=v;tr.appendChild(x);}body.appendChild(tr);};
 d.cases.forEach(c=>add(el('r06Case'),[c.site,c.scope,c.variant].join(' · ')));
 d.modules.forEach(m=>add(el('r06Module'),m.module));
 function showCase(){const c=d.cases[el('r06Case').selectedIndex];if(!c)return;
 td(el('r06CaseRows'),[format(c.old_lower),format(c.old_upper),format(c.lower)+' – '+format(c.upper),c.nodes,c.status]);
 el('r06Exact').textContent='lower = '+c.lower+'\nupper = '+c.upper+'\nadditional widths [u low, u high, v low, v high] = '+c.width;}
 function showModule(){const m=d.modules[el('r06Module').selectedIndex];if(!m)return;
 td(el('r06ModuleRows'),[format(m.source_Pmax_W),format(m.processed_sample_Pmax_W),format(m.raw_binned_median_W),format(m.raw_binned_min_W)+' – '+format(m.raw_binned_max_W),m.raw_unparsed_current_tokens]);
 el('r06ModuleNote').textContent=m.complete_sweeps+' complete technical sweeps; '+m.raw_decoder_excluded+' window records excluded; G='+m.G_W_m2+' W/m²; T='+m.T_C+' °C. Raw reconstruction is not calibrated instrument truth.';}
 el('r06Case').addEventListener('change',showCase);el('r06Module').addEventListener('change',showModule);
 el('r06Coverage').textContent=d.cases.filter(c=>c.status==='exact').length+' / '+d.cases.length+' scopes with exact endpoint optimum.';
 showCase();showModule();
}
if(typeof module!=='undefined')module.exports={rational,format,init};else init(root.R06_DATA,document);
})(typeof window!=='undefined'?window:globalThis);
