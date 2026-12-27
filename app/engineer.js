/* Engineer mode controller. All calculations and user-entered data are local. CC0. */
(() => {
'use strict';
const e=id=>document.getElementById(id), L=window.FFLSEngineer, D=window.FFLS_ENGINEER_CASES;
const labels={compatible:'Compatible',incompatible:'Incompatible',review:'Review required',neutral:'Not yet evaluated'};
function node(parent,tag,text,cls){
  const x=document.createElement(tag); if(text!==undefined)x.textContent=text;if(cls)x.className=cls;parent.appendChild(x);return x;
}
function chip(parent,state){return node(parent,'span',labels[state],'status '+state)}
function result(target,state,heading,detail){
  target.replaceChildren();const d=node(target,'div');chip(d,state);node(d,'strong',heading);node(d,'p',detail);return d;
}
function input(parent,id,label,value,change){
  const x=node(parent,'input');x.type='text';x.id=id;x.value=value;x.inputMode='decimal';x.setAttribute('aria-label',label);x.addEventListener('input',()=>{change(x.value);invalidate()});return x;
}
function button(parent,label,action,disabled=false){
  const x=node(parent,'button',label,'light small-btn');x.type='button';x.disabled=disabled;x.onclick=action;return x;
}
const realCase=e('real-case'),realTolerance=e('real-tolerance');
e('source').textContent=D.source;
e('metrics-link').href=D.metrics_url;e('proof-link').href=D.proof_url;e('source-link').href=D.source_url;
for(const c of D.cases){const o=node(realCase,'option',c.title);o.value=c.id}
function selected(){return D.cases.find(c=>c.id===realCase.value)||D.cases[0]}
function showReal(){
  const c=selected(),unit=c.unit||'W';e('source').textContent=c.source||D.source;e('metrics-link').href=c.metrics_url||D.metrics_url;e('proof-link').href=c.proof_url||D.proof_url;e('source-link').href=c.source_url||D.source_url;e('real-unit').textContent='('+unit+')';e('real-table-unit').textContent='('+unit+')';e('real-question').textContent=c.question;e('real-note').textContent=c.note;
  const rows=e('real-rows'),exact=e('real-exact');rows.replaceChildren();exact.replaceChildren();
  try{
    const r=L.compareFrozen(c.rows,realTolerance.value);
    for(const v of r.rows){const tr=node(rows,'tr');node(tr,'th',v.label).scope='row';node(tr,'td',v.display);chip(node(tr,'td'),v.decision);node(exact,'p',v.label+': '+v.exact+' '+unit+' ('+v.case_id+')','readout')}
    const msg=r.decision==='review'?['Review contract selection','The admissible contracts disagree at this tolerance. Check which fixed model or measurement definition is justified before acting.']:r.decision==='compatible'?['Both meet the tolerance','Both stored contracts have a witness satisfying the chosen endpoint tolerance.']:['Neither meets the tolerance','No permitted interval widening can satisfy the chosen tolerance for either stored contract.'];
    result(e('real-result'),r.decision,msg[0],msg[1]);
  }catch(err){
    for(const v of c.rows){const tr=node(rows,'tr');node(tr,'th',v.label).scope='row';node(tr,'td',v.display);node(tr,'td','—')}
    result(e('real-result'),'review','Enter a valid tolerance',err.message);
  }
}
realCase.onchange=()=>{realTolerance.value=selected().tau;showReal()};realTolerance.oninput=showReal;showReal();

let state,last=null,busy=false,importing=false;
function initial(){return {mode:['10'],halfwidth:['0'],groups:[{target:['9','11'],support:[['1']]},{target:['8.5','11.5'],support:[['1']]}]}}
state=initial();
function invalidate(){
  last=null;e('download').disabled=true;e('widths').replaceChildren();
  result(e('custom-result'),'neutral','Inputs changed','Click Check compatibility to assess the current table.');
}
function render(){
  e('dimension').value=String(state.mode.length);
  const coeff=e('coeffs');coeff.replaceChildren();
  state.mode.forEach((v,i)=>{
    const tr=node(coeff,'tr');node(tr,'th','Coefficient '+(i+1)).scope='row';
    input(node(tr,'td'),'mode-'+i,'Center '+(i+1),v,x=>state.mode[i]=x);
    input(node(tr,'td'),'half-'+i,'Half-width '+(i+1),state.halfwidth[i],x=>state.halfwidth[i]=x);
  });
  const groups=e('groups');groups.replaceChildren();
  state.groups.forEach((g,i)=>{
    const box=node(groups,'section',undefined,'group');const head=node(box,'div',undefined,'group-head');
    node(head,'h3','Group '+(i+1));button(head,'Remove group '+(i+1),()=>{state.groups.splice(i,1);invalidate();render()},state.groups.length===1);
    const t=node(box,'div',undefined,'control-row');
    g.target.forEach((v,j)=>{const d=node(t,'div');const id='target-'+i+'-'+j;const label=node(d,'label',j?'Upper target':'Lower target');label.htmlFor=id;input(d,id,'Group '+(i+1)+' '+(j?'upper':'lower')+' target',v,x=>g.target[j]=x)});
    node(box,'h3','Joint observed input rows');
    const wrap=node(box,'div',undefined,'scroll'),table=node(wrap,'table'),th=node(node(table,'thead'),'tr');
    node(th,'th','Row').scope='col';for(let j=0;j<state.mode.length;j++)node(th,'th','Input '+(j+1)).scope='col';node(th,'th','Action').scope='col';
    const body=node(table,'tbody');
    g.support.forEach((r,j)=>{
      const tr=node(body,'tr');node(tr,'th',String(j+1)).scope='row';
      r.forEach((v,k)=>input(node(tr,'td'),'support-'+i+'-'+j+'-'+k,'Group '+(i+1)+', row '+(j+1)+', input '+(k+1),v,x=>r[k]=x));
      button(node(tr,'td'),'Remove row '+(j+1),()=>{g.support.splice(j,1);invalidate();render()},g.support.length===1);
    });
    const actions=node(box,'div',undefined,'actions');button(actions,'+ Add input row to group '+(i+1),()=>{g.support.push(Array(state.mode.length).fill('0'));invalidate();render()},g.support.length>=3);
  });
  e('add-group').disabled=state.groups.length>=3;
}
e('dimension').onchange=()=>{
  const n=Number(e('dimension').value),resize=(a,v)=>Array.from({length:n},(_,i)=>a[i]??v);
  state.mode=resize(state.mode,'0');state.halfwidth=resize(state.halfwidth,'0');for(const g of state.groups)g.support=g.support.map(r=>resize(r,'0'));invalidate();render();
};
e('add-group').onclick=()=>{state.groups.push({target:['0','0'],support:[Array(state.mode.length).fill('0')]});invalidate();render()};
e('reset').onclick=()=>{e('import-status').textContent='Default synthetic example restored.';state=initial();e('unit').value='mm';e('custom-tolerance').value='0.25';invalidate();render()};
e('custom-tolerance').oninput=invalidate;e('unit').oninput=invalidate;
function loadImported(data,message){
 state=data.state;e('unit').value=data.unit;e('custom-tolerance').value=data.tau;invalidate();render();e('import-status').textContent=message;
}
function downloadTemplate(bytes,type,name){const url=URL.createObjectURL(new Blob([bytes],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
e('csv-template').onclick=()=>downloadTemplate(window.FFLS_CSV_TEMPLATE,'text/csv;charset=utf-8','FFLS_Engineer_Template.csv');
e('xlsx-template').onclick=()=>downloadTemplate(Uint8Array.from(atob(window.FFLS_XLSX_TEMPLATE),c=>c.charCodeAt(0)),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','FFLS_Engineer_Template.xlsx');
e('load-nist').onclick=async()=>{if(busy||importing)return;importing=true;e('solve').disabled=true;e('load-nist').disabled=true;e('sheet-file').disabled=true;try{const bytes=Uint8Array.from(atob(window.FFLS_XLSX_TEMPLATE),c=>c.charCodeAt(0));loadImported(await FFLSImport.xlsx(bytes.buffer),'Loaded Excel example: three NIST load levels. Review the imported table and check compatibility.')}catch(err){e('import-status').textContent='Excel example could not be opened: '+err.message+' Use the CSV template instead.'}finally{importing=false;e('solve').disabled=false;e('load-nist').disabled=false;e('sheet-file').disabled=false}};
e('sheet-file').onchange=async()=>{
 const file=e('sheet-file').files[0];if(!file||busy||importing)return;
 importing=true;e('sheet-file').disabled=true;e('solve').disabled=true;e('load-nist').disabled=true;
 try{
  if(file.size>2000000)throw Error('File exceeds 2 MB.');
  const name=file.name.toLowerCase();let data;
  if(name.endsWith('.csv'))data=FFLSImport.parse(FFLSImport.csv(await file.text()));
  else if(name.endsWith('.xlsx'))data=await FFLSImport.xlsx(await file.arrayBuffer());
  else throw Error('Choose CSV or XLSX.');
  loadImported(data,'Imported '+file.name+' successfully. Review the editable table before checking compatibility.');
 }catch(err){e('import-status').textContent='Import rejected: '+err.message+' Previous table unchanged.'}
 finally{importing=false;e('sheet-file').value='';e('sheet-file').disabled=false;e('solve').disabled=false;e('load-nist').disabled=false}
};
function lock(v){busy=v;for(const x of document.querySelectorAll('#coeffs input,#groups input,#groups button,#dimension,#unit,#custom-tolerance,#add-group,#reset,#solve,#sheet-file,#load-nist'))x.disabled=v;if(!v)render()}
function fmt(s){const [a,b]=s.split('/');if(!b)return s;const v=Number(a)/Number(b);return Number.isFinite(v)?Number(v.toPrecision(7))+' (exact '+s+')':s+' (exact)'}
e('solve').onclick=()=>{
  if(busy||importing)return;last=null;e('download').disabled=true;e('widths').replaceChildren();let C,tau,unit;
  try{C=L.contract(state);tau=L.number(e('custom-tolerance').value,'Tolerance',true,300);unit=e('unit').value.trim()||'response units'}
  catch(err){result(e('custom-result'),'review','Correct the table',err.message);return}
  lock(true);result(e('custom-result'),'neutral','Checking contract','Enumerating rational bases (bounded)…');
  setTimeout(()=>{
    try{
      const r=solve(C,10000),status=L.decide(r.lower,r.upper,tau);
      const heading=status==='compatible'?'A permitted widening meets the tolerance':status==='incompatible'?'The tolerance cannot be met':'Bounds straddle the tolerance';
      const detail=r.status==='exact'?'Exact minimum endpoint error: '+fmt(r.upper)+' '+unit+'.':'Certified bracket: ['+r.lower+', '+r.upper+'] '+unit+'. Enumeration cap reached.';
      result(e('custom-result'),status,heading,detail);
      const cols=e('widths');node(cols,'h3','Interval-widening witness');const w=node(cols,'table');const hr=node(node(w,'thead'),'tr');['Coefficient','Lower addition','Upper addition'].forEach(s=>node(hr,'th',s).scope='col');const wb=node(w,'tbody');for(let i=0;i<C.mode.length;i++){const row=node(wb,'tr');node(row,'th',String(i+1)).scope='row';node(row,'td',r.width[i]);node(row,'td',r.width[i+C.mode.length])}
      node(cols,'p','Enumeration: '+r.bases+' bases; status '+r.status+'.','subtle');
      last={contract:C,unit,tau,status,r};e('download').disabled=false;
    }catch(err){result(e('custom-result'),'review','Could not assess the contract',err.message)}
    finally{lock(false)}
  },0);
};
function csv(v){return '"'+String(v).replace(/"/g,'""')+'"'}
e('download').onclick=()=>{
  if(!last)return;const {unit,tau,status,r,contract:C}=last,lines=[['item','value'],['unit',unit],['tolerance',tau],['decision',status],['solve_status',r.status],['lower_bound',r.lower],['upper_bound',r.upper],['bases_checked',r.bases]];
  for(let i=0;i<C.mode.length;i++){lines.push(['center_'+(i+1),C.mode[i]],['existing_halfwidth_'+(i+1),C.halfwidth[i]],['lower_width_addition_'+(i+1),r.width[i]],['upper_width_addition_'+(i+1),r.width[i+C.mode.length]])}
  C.groups.forEach((g,i)=>{lines.push(['group_'+(i+1)+'_target_lower',g.target[0]],['group_'+(i+1)+'_target_upper',g.target[1]]);g.support.forEach((row,j)=>row.forEach((x,k)=>lines.push(['group_'+(i+1)+'_row_'+(j+1)+'_input_'+(k+1),x])))});
  // Do not allow a user-supplied unit label to create a spreadsheet formula on export.
  const safe=(v,i)=>i===1 && typeof v==='string' && /^[=+@-]/.test(v) && !/^-\d+(?:\/\d+|\.\d+)?$/.test(v)?"'"+v:v;
  const url=URL.createObjectURL(new Blob([lines.map(row=>row.map((v,i)=>csv(safe(v,i))).join(',')).join('\n')+'\n'],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download='ffls-engineer-result.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
render();
})();
