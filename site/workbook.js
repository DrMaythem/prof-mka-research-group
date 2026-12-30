/* Read the single XLSX source directly in modern browsers (no external library,
   no database, no network service). The offline snapshot is a fallback only. */
(()=>{
'use strict';
const schema={
 "Profile":["Field","Value"],"Research Areas":["Area","Description"],
 "Publications":["Year","Title","Citation","Type","DOI","Indexing","Scope","Publish","Note","Source"],
 "Projects":["Year","Title","Status","Scope","Description","Link","Publish","Source"],
 "Achievements":["Year","Title","Scope","Description","Image","Publish","Source"],
 "Members":["Name","Role","Expertise","Image","Link","Publish","Ranking"],
 "Grants":["Year","Title","Funder","Status","Description","Link","Publish"],
 "Supervision":["Year","Student","Programme","Research Title","Status","Link","Publish"],
 "Collaborations":["Institution","Collaborator","Country","Description","Link","Publish"],
 "News":["Year","Headline","Description","Image","Link","Publish"],
 "Ranking Categories":["Order","Category","Category Type","Logo"]
};
const required={"Profile":"Field","Research Areas":"Area","Publications":"Title","Projects":"Title","Achievements":"Title","Members":"Name","Grants":"Title","Supervision":"Student","Collaborations":"Institution","News":"Headline","Ranking Categories":"Category"};
const clean=x=>typeof x==='string'?x.trim():x??null;
const lower=x=>String(x??'').normalize('NFKC').trim().replace(/\s+/g,' ').toLowerCase();
const apu=x=>/\bapu\b|\basia pacific university\b/.test(lower(x).replace(/[^a-z0-9]+/g,' '));
const allowed=(x,defaultValue=false)=>x==null||x===''?defaultValue:['yes','y','true','1','published'].includes(lower(x));
const nonempty=x=>x!==null&&x!=='';
function transform(tables){
 const result={};
 for(const [sheet,fields] of Object.entries(schema)){
  const all=tables[sheet];if(!all?.length)throw new Error('Missing worksheet: '+sheet);
  const head=all[0].map(lower),indexes=fields.map(f=>head.indexOf(lower(f)));
  if(indexes.some(i=>i<0))throw new Error('Missing column in '+sheet+': '+fields.filter((_,i)=>indexes[i]<0).join(', '));
  const items=[];
  for(const row of all.slice(1)){
   const item=Object.fromEntries(fields.map((f,i)=>[f,clean(row[indexes[i]])]));
   if(!Object.values(item).some(nonempty)||!item[required[sheet]])continue;
   if('Publish'in item&&!allowed(item.Publish,['Members','Collaborations'].includes(sheet)))continue;
   if(sheet==='Collaborations'&&(!item.Collaborator||apu(item.Institution)))continue;
   if('Year'in item&&nonempty(item.Year)){const year=Number(item.Year);item.Year=Number.isFinite(year)?Math.trunc(year):null}
   items.push(item);
  }
  result[sheet]=items;
 }
 result.Profile=Object.fromEntries(result.Profile.map(x=>[x.Field,x.Value]));
 const cats=result['Ranking Categories'].sort((a,b)=>Number(a.Order)-Number(b.Order)),known=new Map(cats.map(c=>[lower(c.Category),c.Category]));
 const ranked=[],seen=new Set(),unranked=new Map(),rankedNames=new Set();
 for(const m of result.Members){const name=String(m.Name).trim(),k=lower(name),rank=known.get(lower(m.Ranking));
   if(rank){const id=k+'|'+lower(rank);if(!seen.has(id)){seen.add(id);ranked.push({...m,Name:name,Ranking:rank})}rankedNames.add(k)}
   else unranked.set(k,{Name:name,Role:m.Role,Expertise:m.Expertise,Image:m.Image,Link:m.Link});
 }
 result['Ranked Members']=ranked;
 result['Unranked Members']=[...unranked].filter(([k])=>!rankedNames.has(k)).map(([,v])=>v);
 return result;
}
const decoder=new TextDecoder('utf-8');
async function readZip(buffer){
 const u=new Uint8Array(buffer),v=new DataView(buffer);
 if(u.length>40_000_000)throw new Error('Workbook is too large.');
 let e=-1;for(let i=u.length-22;i>=Math.max(0,u.length-65557);i--){if(v.getUint32(i,true)===0x06054b50){e=i;break}}
 if(e<0)throw new Error('Not a valid XLSX file.');
 const n=v.getUint16(e+10,true),entries=new Map();let p=v.getUint32(e+16,true);
 for(let i=0;i<n;i++){
  if(p+46>u.length||v.getUint32(p,true)!==0x02014b50)throw new Error('Invalid XLSX archive.');
  const method=v.getUint16(p+10,true),flags=v.getUint16(p+8,true),size=v.getUint32(p+20,true),expected=v.getUint32(p+24,true),nameLength=v.getUint16(p+28,true),extra=v.getUint16(p+30,true),comment=v.getUint16(p+32,true),off=v.getUint32(p+42,true);
  const name=decoder.decode(u.subarray(p+46,p+46+nameLength));entries.set(name,{method,flags,size,expected,off});p+=46+nameLength+extra+comment;
 }
 return {
  has:name=>entries.has(name),
  async text(name){
   const ent=entries.get(name);if(!ent)throw new Error('Missing XLSX part: '+name);
   if(ent.flags&1||ent.expected>60_000_000||ent.off+30>u.length||v.getUint32(ent.off,true)!==0x04034b50)throw new Error('Unsupported XLSX archive.');
   const start=ent.off+30+v.getUint16(ent.off+26,true)+v.getUint16(ent.off+28,true),c=u.subarray(start,start+ent.size);
   if(ent.method===0)return decoder.decode(c);
   if(ent.method!==8)throw new Error('Unsupported ZIP compression.');
   if(typeof DecompressionStream==='undefined')throw new Error('This browser cannot decompress Excel files.');
   const raw=await new Response(new Blob([c]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer();
   if(raw.byteLength!==ent.expected)throw new Error('Invalid XLSX entry size.');
   return decoder.decode(raw);
  }
 };
}
const xml=text=>{const doc=new DOMParser().parseFromString(text,'application/xml');if(doc.getElementsByTagName('parsererror').length)throw new Error('Invalid XLSX XML.');return doc};
const nodes=(x,name)=>[...x.getElementsByTagNameNS('*',name)];
const first=(x,name)=>nodes(x,name)[0];
const txt=(x,name)=>first(x,name)?.textContent??'';
function resolvePart(target){
 if(target.startsWith('/'))return target.slice(1);
 const parts=['xl'];for(const s of target.split('/')){if(s==='..')parts.pop();else if(s!=='.'&&s)parts.push(s)}return parts.join('/');
}
function column(ref){const s=/^[A-Z]+/i.exec(ref||'')?.[0].toUpperCase()||'A';let c=0;for(const x of s)c=c*26+x.charCodeAt(0)-64;return c-1}
async function readWorkbook(buffer){
 const zip=await readZip(buffer);
 const wb=xml(await zip.text('xl/workbook.xml'));
 const rel=xml(await zip.text('xl/_rels/workbook.xml.rels'));
 const lookup=new Map(nodes(rel,'Relationship').map(x=>[x.getAttribute('Id'),resolvePart(x.getAttribute('Target')||'')]));
 const shared=[];
 if(zip.has('xl/sharedStrings.xml')){
  const doc=xml(await zip.text('xl/sharedStrings.xml'));
  for(const si of nodes(doc,'si'))shared.push(nodes(si,'t').map(x=>x.textContent).join(''));
 }
 const tables={};
 for(const sh of nodes(wb,'sheet')){
  const name=sh.getAttribute('name');if(!(name in schema))continue;
  const rid=sh.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships','id')||sh.getAttribute('r:id');
  const part=lookup.get(rid);if(!part)throw new Error('Missing worksheet location for '+name);
  const sheet=xml(await zip.text(part)),rows=[];
  for(const r of nodes(sheet,'row')){
   const row=[];
   for(const cell of nodes(r,'c')){
    const ix=column(cell.getAttribute('r'));if(ix>200)continue;
    const type=cell.getAttribute('t'),v=txt(cell,'v');
    let value;
    if(type==='inlineStr')value=nodes(cell,'t').map(x=>x.textContent).join('');
    else if(type==='s')value=shared[Number(v)]??'';
    else if(type==='b')value=v==='1';
    else if(type==='e')value=null;
    else if(type==='str'||type==='d')value=v;
    else value=v===''?null:(Number.isFinite(Number(v))?Number(v):v);
    row[ix]=value;
   }
   if(row.some(x=>x!=null&&x!==''))rows.push(row);
  }
  tables[name]=rows;
 }
 return transform(tables);
}
async function loadCurrent(){
 if(location.protocol==='file:')return {data:window.MKA_DATA,mode:'snapshot'};
 const paths=location.pathname.includes('/site/')?['../data/Research_Group.xlsx','data/Research_Group.xlsx']:['data/Research_Group.xlsx','../data/Research_Group.xlsx'];
 let error;
 for(const path of paths){
  try{const r=await fetch(path+'?updated='+Date.now(),{cache:'no-store'});if(!r.ok)throw new Error('HTTP '+r.status);const buffer=await r.arrayBuffer();return {data:await readWorkbook(buffer),mode:'live'}}
  catch(err){error=err}
 }
 return {data:window.MKA_DATA,mode:'fallback',error:String(error||'Workbook unavailable')};
}
window.MKA_WORKBOOK={readWorkbook,loadCurrent,transform};
})();
