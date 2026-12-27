/* FFLS spreadsheet contract import. CC0. No network or external dependencies. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory(require('./engineer_logic.js'));else root.FFLSImport=factory(root.FFLSEngineer)})(typeof window==='object'?window:this,function(L){
'use strict';
const HEAD=['group','input_1','input_2','target_lower','target_upper','center_1','center_2','halfwidth_1','halfwidth_2','tolerance','unit'];
function csv(text){
 const rows=[];let row=[],field='',quoted=false,closed=false;
 text=text.replace(/^\uFEFF/,'');
 for(let i=0;i<text.length;i++){
  const ch=text[i];
  if(quoted){if(ch==='"'){if(text[i+1]==='"'){field+='"';i++}else{quoted=false;closed=true}}else field+=ch;continue}
  if(ch==='"'&&!field&&!closed){quoted=true;continue}
  if(ch===','||ch==='\n'||ch==='\r'){row.push(field);field='';closed=false;if(ch!==','){if(ch==='\r'&&text[i+1]==='\n')i++;rows.push(row);row=[]}continue}
  if(closed||ch==='"')throw Error('Malformed CSV quoting.');
  field+=ch;
 }
 if(quoted)throw Error('Unclosed CSV quote.');if(field||row.length){row.push(field);rows.push(row)}
 return rows;
}
function decimal(v){
 const s=String(v).trim(),m=s.match(/^([+-]?)(\d+)(?:\.(\d+))?[eE]([+-]?\d+)$/);
 if(!m)return s;
 const exp=Number(m[4]);if(!Number.isInteger(exp)||Math.abs(exp)>30)throw Error('Numeric exponent too large.');
 const digits=m[2]+(m[3]||''),p=m[2].length+exp;
 return m[1]+(p<=0?'0.'+'0'.repeat(-p)+digits:p>=digits.length?digits+'0'.repeat(p-digits.length):digits.slice(0,p)+'.'+digits.slice(p));
}
function parse(rows){
 rows=rows.map(r=>Array.from(r,v=>String(v??'').trim())).filter(r=>r.some(Boolean));
 const at=rows.findIndex(r=>r.includes('group')&&r.includes('target_lower'));
 if(at<0||at>12)throw Error('Header row missing. Use the provided template.');
 const h=rows[at];if(h.length!==HEAD.length||HEAD.some((v,i)=>h[i]!==v))throw Error('Use the template column order and names.');
 const data=rows.slice(at+1);if(!data.length||data.length>9)throw Error('Enter 1–9 observed input rows.');
 if(data.some(r=>r.length>HEAD.length&&r.slice(HEAD.length).some(Boolean)))throw Error('Unexpected extra columns.');
 const metadata=[5,6,7,8,9,10].map(j=>{const a=data.map(r=>r[j]||'').filter(Boolean);if(!a.length)return '';if(j===10){if(a.some(x=>x!==a[0]))throw Error('Unit must be consistent.');return a[0]}const q=a.map(x=>L.number(decimal(x),HEAD[j],j===7||j===8||j===9));if(q.some(x=>x!==q[0]))throw Error(HEAD[j]+' must be consistent.');return q[0]});
 const [c1,c2,h1,h2,tau,unit]=metadata;
 if(!c1||!h1||!tau||!unit||unit.length>60)throw Error('Center 1, half-width 1, tolerance and unit are required.');
 const two=Boolean(c2||h2||data.some(r=>r[2]));if(two&&(!c2||!h2||data.some(r=>!r[2])))throw Error('Two coefficients require all input_2, center_2 and halfwidth_2 values.');
 const groups=new Map();
 for(const row of data){
  const id=row[0];if(!id||id.length>50)throw Error('Each data row needs a group label.');
  const target=[L.number(decimal(row[3]||''),'Lower target'),L.number(decimal(row[4]||''),'Upper target')];
  const support=[L.number(decimal(row[1]||''),'Input 1'),...(two?[L.number(decimal(row[2]),'Input 2')]:[])];
  if(!groups.has(id))groups.set(id,{target,support:[]});
  const g=groups.get(id);if(g.target.some((v,i)=>v!==target[i]))throw Error('Group '+id+' has inconsistent targets.');
  g.support.push(support);
 }
 const state={mode:two?[c1,c2]:[c1],halfwidth:two?[h1,h2]:[h1],groups:[...groups.values()]};
 L.contract(state);return {state,tau,unit};
}
async function xlsx(buffer){
 const u=new Uint8Array(buffer),v=new DataView(u.buffer,u.byteOffset,u.byteLength);
 if(u.length>2e6||u.length<22)throw Error('XLSX must be under 2 MB.');
 const read16=i=>v.getUint16(i,true),read32=i=>v.getUint32(i,true);
 let end=u.length-22;while(end>=Math.max(0,u.length-65557)&&read32(end)!==0x06054b50)end--;
 if(end<0||read32(end)!==0x06054b50)throw Error('Invalid XLSX ZIP directory.');
 if(read16(end+4)||read16(end+6)||read16(end+8)!==read16(end+10))throw Error('Multi-disk ZIP is unsupported.');
 const n=read16(end+10);if(n>250)throw Error('Workbook contains too many entries.');
 let pos=read32(end+16);const entries=new Map(),dec=new TextDecoder('utf-8',{fatal:true});
 for(let i=0;i<n;i++){
  if(pos+46>u.length||read32(pos)!==0x02014b50)throw Error('Invalid ZIP entry.');
  const method=read16(pos+10),flags=read16(pos+8),compressed=read32(pos+20),size=read32(pos+24),nl=read16(pos+28),ex=read16(pos+30),co=read16(pos+32),offset=read32(pos+42);
  const name=dec.decode(u.slice(pos+46,pos+46+nl));if(entries.has(name))throw Error('Duplicate ZIP entry.');
  entries.set(name,{method,flags,compressed,size,offset});pos+=46+nl+ex+co;
 }
 async function xml(name,optional=false){
  const a=entries.get(name);if(!a){if(optional)return null;throw Error('Workbook missing '+name)}
  if(a.flags&1||a.size>1e6||a.offset+30>u.length||read32(a.offset)!==0x04034b50)throw Error('Unsupported or oversized workbook part.');
  const p=a.offset+30+read16(a.offset+26)+read16(a.offset+28);if(p+a.compressed>u.length)throw Error('Truncated ZIP part.');
  let bytes=u.slice(p,p+a.compressed);
  if(a.method===8){
   if(typeof DecompressionStream!=='function')throw Error('This browser cannot open XLSX. Save as CSV instead.');
   const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();let parts=[],total=0;
   for(;;){const {value,done}=await stream.read();if(done)break;total+=value.length;if(total>a.size||total>1e6){await stream.cancel();throw Error('Oversized inflated workbook part.')}parts.push(value)}
   bytes=new Uint8Array(total);let at=0;for(const part of parts){bytes.set(part,at);at+=part.length}
  }else if(a.method!==0)throw Error('Unsupported ZIP compression. Save as CSV.');
  if(bytes.length!==a.size)throw Error('ZIP entry length mismatch.');
  const s=dec.decode(bytes);if(/<!DOCTYPE|<!ENTITY/i.test(s))throw Error('XML entity declarations are not supported.');
  const d=new DOMParser().parseFromString(s,'application/xml');if(d.getElementsByTagName('parsererror').length)throw Error('Invalid workbook XML.');
  return d;
 }
 const els=(d,tag)=>Array.from(d.getElementsByTagNameNS('*',tag));
 const wb=await xml('xl/workbook.xml'),rels=await xml('xl/_rels/workbook.xml.rels');
 const sheet=els(wb,'sheet')[0];if(!sheet)throw Error('Workbook has no sheet.');
 const rid=sheet.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships','id')||sheet.getAttribute('r:id');
 const rel=els(rels,'Relationship').find(x=>x.getAttribute('Id')===rid);
 if(!rel||rel.getAttribute('TargetMode')==='External')throw Error('First worksheet is not local.');
 const target=rel.getAttribute('Target'),name=target.startsWith('/')?target.slice(1):'xl/'+target;
 if(!/^xl\/worksheets\/[\w.-]+\.xml$/.test(name))throw Error('Unsupported first worksheet path.');
 const ws=await xml(name),ss=await xml('xl/sharedStrings.xml',true),strings=ss?els(ss,'si').map(x=>els(x,'t').map(y=>y.textContent).join('')):[];
 const rows=[];
 for(const r of els(ws,'row')){
  const values=[];
  for(const cell of els(r,'c')){
   const address=cell.getAttribute('r')||'',m=address.match(/^([A-Z]+)\d+$/);if(!m)throw Error('Invalid sheet cell address.');
   let col=0;for(const ch of m[1])col=col*26+ch.charCodeAt(0)-64;col--;
   if(els(cell,'f').length)throw Error('Formula cells are not imported. Paste values into the template.');
   const type=cell.getAttribute('t'),raw=els(cell,'v')[0]?.textContent??'';
   if(type==='e'||type==='b')throw Error('Excel error/Boolean cells are unsupported.');
   const val=type==='s'?strings[Number(raw)]:type==='inlineStr'?els(cell,'t').map(y=>y.textContent).join(''):raw;
   if(type==='s'&&val===undefined)throw Error('Invalid shared-string index.');
   if(col>30&&val)throw Error('Unexpected columns. Use the template.');
   if(col<=30)values[col]=val||'';
  }
  rows.push(values);
  if(rows.length>40)throw Error('First worksheet contains too many rows.');
 }
 return parse(rows);
}
return {HEAD,csv,parse,xlsx,decimal};
});
