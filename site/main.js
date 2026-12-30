'use strict';
const $=id=>document.getElementById(id);
const e=(tag,cls,text)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(text!==undefined&&text!==null)x.textContent=text;return x};

// Prefer the repository's genuine GIF. Fall back only if the asset is absent or unreadable.
for(const logo of document.querySelectorAll('.nav-animated-logo')){
 const fallbackSources=['assets/animated-logo.png','assets/logo.webp'];let next=0;
 const fallback=()=>{if(next<fallbackSources.length)logo.src=fallbackSources[next++]};
 logo.addEventListener('error',fallback);
 if(logo.complete&&!logo.naturalWidth)fallback();
}

const mainTemplate=document.querySelector("main").cloneNode(true);
const theme=$('theme');
try{if(localStorage.getItem('mka-theme')==='dark')document.body.classList.add('dark')}catch{}
function themeLabel(){theme.setAttribute('aria-label','Switch to '+(document.body.classList.contains('dark')?'light':'dark')+' mode')}
themeLabel();
theme.addEventListener('click',()=>{document.body.classList.toggle('dark');themeLabel();try{localStorage.setItem('mka-theme',document.body.classList.contains('dark')?'dark':'light')}catch{}});
$('navToggle').addEventListener('click',()=>{const on=$('navigation').classList.toggle('open');$('navToggle').setAttribute('aria-expanded',String(on))});
for(const a of document.querySelectorAll('#navigation a'))a.addEventListener('click',()=>{$('navigation').classList.remove('open');$('navToggle').setAttribute('aria-expanded','false')});


function renderPage(data){
 document.querySelector('main').replaceWith(mainTemplate.cloneNode(true));
const profile=data?.Profile||{};
const set=(id,text)=>{if($(id)) $(id).textContent=text??''};
const rows=key=>data?.[key]||[];
const safeLink=url=>{try{const x=new URL(String(url));return ['https:','http:','mailto:'].includes(x.protocol)?x.href:null}catch{return null}};
const safeImg=path=>{
 if(typeof path!=='string')return null;
 const value=path.trim().replace(/\\/g,'/').replace(/^\.\//,'').replace(/^site\//i,'');
 if(!/^assets\//i.test(value)||! /\.(webp|png|jpe?g|gif|avif)$/i.test(value)||value.split('/').some(x=>x==='..'||x==='.'||!x)||/[?#:%]/.test(value))return null;
 return value.split('/').map(encodeURIComponent).join('/');
};
function link(text,url,cls=''){const dest=safeLink(url);if(!dest)return null;const a=e('a',cls,text);a.href=dest;if(!dest.startsWith('mailto:')){a.target='_blank';a.rel='noopener noreferrer'}return a}
function addLink(parent,text,url,cls){const a=link(text,url,cls);if(a)parent.append(a)}
function meta(parent,items){const div=e('div','meta');items.filter(x=>x!==''&&x!==null&&x!==undefined).forEach((item,i)=>{const status=['Published','Completed','Ongoing'].includes(item);div.append(e('span',status?'tag status-'+item.toLowerCase():(i===0?'tag':''),item))});parent.append(div)}
function img(parent,path,alt){const url=safeImg(path);if(!url)return;const x=e('img');x.src=url;x.alt=alt;x.loading='lazy';parent.append(x)}
function listOrEmpty(parent,entries,fn){parent.replaceChildren();if(!entries.length){parent.append(e('p','empty','No matching records.'));return}for(const item of entries)parent.append(fn(item))}
const scopeLabel=s=>s==='Group'?'Research group':'Research leader';
const byYear=(a,b)=>(Number(b.Year)||0)-(Number(a.Year)||0);
set('currentYear',new Date().getFullYear());
if(!data){document.querySelector('main').prepend(e('p','error','Research records could not be loaded. Please rebuild the site from the Excel workbook.'));throw Error('Missing records.js')}
const rankedMembers=rows('Ranked Members');
const uniqueMembers=new Set(rankedMembers.map(x=>x.Name.trim().toLowerCase())).size;
if($('pubCount'))for(const [id,key] of [['pubCount','Publications'],['projectCount','Projects'],['awardCount','Achievements']])set(id,String(rows(key).length));
set('memberCount',String(uniqueMembers));
if($('leaderName')){
 set('leaderName',profile.Name);set('position',[profile.Position,profile.Institution].filter(Boolean).join(' · '));set('biography',profile.Biography);
 if(safeImg(profile.Portrait))$('leaderPortrait').src=profile.Portrait;
 for(const [id,key] of [['education','Education'],['memberships','Memberships']])for(const v of String(profile[key]||'').split(';').map(x=>x.trim()).filter(Boolean))$(id).append(e('li','',v));
}
for(const id of ['profileLinks','contactLinks']){
 if(!$(id))continue;
 addLink($(id),'LinkedIn profile ↗',profile['Professional Profile']);addLink($(id),'Google Scholar ↗',profile['Google Scholar']);addLink($(id),'ORCID ↗',profile.ORCID);
 if(profile['Academic Email'])addLink($(id),'Email','mailto:'+profile['Academic Email']);
}
set('contactName',profile.Name);set('contactPosition',[profile.Position,profile.Institution].filter(Boolean).join(' · '));
if($('areaList')){
listOrEmpty($('areaList'),rows('Research Areas'),x=>{const c=e('article','area');c.append(e('h3','',x.Area),e('p','',x.Description));return c});
let projectLimit=6;
function projectCard(x){const c=e('article','project');meta(c,[x.Status,x.Year,scopeLabel(x.Scope)]);c.append(e('h4','',x.Title));if(x.Description)c.append(e('p','',x.Description));addLink(c,'Project details ↗',x.Link,'doi');return c}
function renderProjects(){const list=rows('Projects').filter(x=>(!$('projectScope').value||x.Scope===$('projectScope').value)&&(!$('projectStatus').value||x.Status===$('projectStatus').value)).sort((a,b)=>(b.Status==='Ongoing')-(a.Status==='Ongoing')||byYear(a,b));listOrEmpty($('projectList'),list.slice(0,projectLimit),projectCard);$('moreProjects').hidden=list.length<=projectLimit}
for(const id of ['projectScope','projectStatus'])$(id).addEventListener('change',()=>{projectLimit=6;renderProjects()});$('moreProjects').addEventListener('click',()=>{projectLimit=Infinity;renderProjects()});renderProjects();
}
function options(id,values){for(const v of values.filter(x=>x!==''&&x!==null&&x!==undefined)){let o=e('option','',v);o.value=v;$(id).append(o)}}
if($('pubList')){
options('pubYear',[...new Set(rows('Publications').map(x=>x.Year))].sort((a,b)=>b-a));options('pubType',[...new Set(rows('Publications').map(x=>x.Type))].sort());
let pubLimit=8;
function publication(x){const c=e('article','publication');c.append(e('div','pub-year',x.Year||'—'));const body=e('div');meta(body,['Published',x.Type,x.Indexing,scopeLabel(x.Scope)]);
body.append(e('h3','',x.Title),e('p','citation',x.Citation));if(x.DOI)addLink(body,'DOI / publisher ↗','https://doi.org/'+x.DOI,'doi');if(x.Note)body.append(e('p','note',x.Note));c.append(body);return c}
function renderPubs(){const q=$('pubSearch').value.toLowerCase().trim();const list=rows('Publications').filter(x=>(!q||[x.Title,x.Citation,x.Type,x.DOI,x.Indexing].join(' ').toLowerCase().includes(q))&&(!$('pubYear').value||String(x.Year)===$('pubYear').value)&&(!$('pubType').value||x.Type===$('pubType').value)&&(!$('pubScope').value||x.Scope===$('pubScope').value)).sort(byYear);set('pubResult',list.length+' publication'+(list.length===1?'':'s')+' · showing '+Math.min(pubLimit,list.length));listOrEmpty($('pubList'),list.slice(0,pubLimit),publication);$('morePubs').hidden=list.length<=pubLimit}
$('pubSearch').addEventListener('input',()=>{pubLimit=8;renderPubs()});for(const id of ['pubYear','pubType','pubScope'])$(id).addEventListener('change',()=>{pubLimit=8;renderPubs()});$('morePubs').addEventListener('click',()=>{pubLimit+=10;renderPubs()});renderPubs();
}
if($('awardList')){
let awardLimit=6;
function award(x){const c=e('article','award');img(c,x.Image,x.Title);meta(c,[x.Year,scopeLabel(x.Scope)]);c.append(e('h3','',x.Title));if(x.Description)c.append(e('p','',x.Description));return c}
function renderAwards(){const list=rows('Achievements').filter(x=>!$('awardScope').value||x.Scope===$('awardScope').value).sort(byYear);set('awardResult',list.length+' recorded recognition'+(list.length===1?'':'s'));listOrEmpty($('awardList'),list.slice(0,awardLimit),award);$('moreAwards').hidden=list.length<=awardLimit}
$('awardScope').addEventListener('change',()=>{awardLimit=6;renderAwards()});$('moreAwards').addEventListener('click',()=>{awardLimit=Infinity;renderAwards()});renderAwards();
}
/* Member profiles and rankings share the Members worksheet. */
if($('memberList'))listOrEmpty($('memberList'),rows('Members'),x=>{const c=e('article','member');if(safeImg(x.Image))img(c,x.Image,x.Name);else c.style.gridTemplateColumns='1fr';const body=e('div');body.append(e('h3','',x.Name),e('p','',x.Role));if(x.Expertise)body.append(e('p','',x.Expertise));addLink(body,'Profile ↗',x.Link);c.append(body);return c});
function secondary(key,sectionId,listId,fn){const items=rows(key);if(items.length&&$(sectionId)&&$(listId)){$(sectionId).hidden=false;listOrEmpty($(listId),items,fn)}}
secondary('Grants','grantsSection','grantList',x=>{const c=e('article');meta(c,[x.Status,x.Year,x.Funder]);c.append(e('h4','',x.Title),e('p','',x.Description));addLink(c,'Grant details ↗',x.Link,'doi');return c});
secondary('Supervision','supervisionSection','supervisionList',x=>{const c=e('article');meta(c,[x.Programme,x.Year,x.Status]);c.append(e('h4','',x.Student),e('p','',x['Research Title']));addLink(c,'Details ↗',x.Link,'doi');return c});
secondary('News','newsSection','newsList',x=>{const c=e('article','award light-award');img(c,x.Image,x.Headline);meta(c,[x.Year]);c.append(e('h3','',x.Headline),e('p','',x.Description));addLink(c,'Read more ↗',x.Link,'doi');return c});


// Member ranking directory, including member portraits and academic profiles.
if($('rankDirectory')){
 const all=rows('Members');
 const categories=rows('Ranking Categories');
 const normalize=v=>String(v??'').normalize('NFKC').trim().replace(/\s+/g,' ').toLowerCase();
 const known=new Map(categories.map(c=>[normalize(c.Category),c.Category]));
 const people=new Map();
 for(const m of all){
   const key=normalize(m.Name);if(!key)continue;
   if(!people.has(key))people.set(key,{...m,ranks:new Set(),unknownRanks:new Set()});
   const person=people.get(key);
   for(const field of ['Role','Expertise','Image','Link'])if(!person[field]&&m[field])person[field]=m[field];
   const rank=known.get(normalize(m.Ranking));
   if(rank)person.ranks.add(rank);else if(normalize(m.Ranking))person.unknownRanks.add(m.Ranking);
 }
 const members=[...people.values()].sort((a,b)=>a.Name.localeCompare(b.Name));
 set('rankMemberCount',String(members.length));
 function memberCard(m,category){
   const member=e('article','rank-member');
   const portrait=e('div','member-avatar');const initials=String(m.Name).trim().split(/\s+/).filter(Boolean).slice(0,2).map(x=>x[0]).join('').toUpperCase();
   const fallback=e('span','avatar-initials',initials);fallback.setAttribute('aria-hidden','true');portrait.append(fallback);
   const path=safeImg(m.Image);
   if(path){const photo=e('img','member-photo');photo.alt=m.Name;photo.loading='lazy';photo.addEventListener('error',()=>{photo.remove();portrait.classList.add('missing-photo');portrait.title='Member photo unavailable'});photo.src=path;portrait.append(photo)}
   const details=e('div','member-details');
   details.append(e('h4','',m.Name));
   if(m.Role)details.append(e('p','member-role',m.Role));
   if(m.Expertise)details.append(e('p','member-expertise',m.Expertise));
   addLink(details,'Academic profile ↗',m.Link,'member-profile');
   member.append(portrait,details);
   if(category&&safeImg(category.Logo)){
     const watermark=e('img','member-category-watermark');watermark.src=safeImg(category.Logo);
     watermark.alt='';watermark.setAttribute('aria-hidden','true');watermark.loading='lazy';
     watermark.addEventListener('error',()=>watermark.remove());
     member.classList.add('with-category-watermark');member.prepend(watermark);
   }
   return member;
 }
 function renderRanks(){
   const q=normalize($('rankSearch').value), directory=$('rankDirectory');directory.replaceChildren();
   const matches=m=>!q||[m.Name,m.Role,m.Expertise,...m.ranks].some(v=>normalize(v).includes(q));
   let count=0;
   for(const type of [...new Set(categories.map(c=>c['Category Type']))]){
     const group=e('section','rank-group');
     group.append(e('h2','',type==='Researcher Rank'?'Researcher ranks':type==='Special Recognition'?'Special recognition categories':type));
     const grid=e('div','rank-sections');
     // Populated ranks first; the remaining categories remain visible with their emblems.
     const cats=categories.filter(c=>c['Category Type']===type).map(c=>({c,list:members.filter(m=>m.ranks.has(c.Category))}));
     cats.sort((a,b)=>Number(b.list.length>0)-Number(a.list.length>0)||Number(a.c.Order)-Number(b.c.Order));
     for(const {c,list} of cats){
       const categoryMatches=normalize(c.Category).includes(q);
       const filtered=q&&!categoryMatches?list.filter(matches):list;
       if(q&&!categoryMatches&&!filtered.length)continue;
       const section=e('article','rank-section'+(filtered.length?' has-members':' empty-rank'));
       const header=e('div','rank-section-header');
       const badge=e('img','rank-section-badge');badge.src=safeImg(c.Logo)||'assets/logo.webp';badge.alt=c.Category+' badge';badge.loading='lazy';
       const caption=e('div','rank-section-caption');caption.append(e('h3','',c.Category),e('p','rank-count',filtered.length+' member'+(filtered.length===1?'':'s')));
       header.append(badge,caption);section.append(header);
       if(filtered.length){const cards=e('div','rank-member-list');for(const m of filtered)cards.append(memberCard(m,c));section.append(cards)}
       grid.append(section);count++;
     }
     if(grid.children.length){group.append(grid);directory.append(group)}
   }
   const pending=members.filter(m=>m.ranks.size===0&&matches(m));
   if(pending.length){
     const group=e('section','rank-group');group.append(e('h2','','Awaiting ranking'));
     const cards=e('div','rank-member-list pending-member-list');
     for(const m of pending){const card=memberCard(m);if(m.unknownRanks.size)card.append(e('p','rank-warning','Unrecognized category: '+[...m.unknownRanks].join(', ')));cards.append(card)}
     group.append(cards);directory.append(group);count++;
   }
   if(!count)directory.append(e('p','empty','No matching member or category.'));
 }
 $('rankSearch').addEventListener('input',renderRanks);renderRanks();
}

// Collaborations: names and countries come from explicit external affiliation rows.
const countryAlias={'usa':'United States of America','us':'United States of America','united states':'United States of America','u s a':'United States of America','uk':'United Kingdom','u k':'United Kingdom','great britain':'United Kingdom','south korea':'South Korea','republic of korea':'South Korea','korea republic of':'South Korea','north korea':'North Korea','russian federation':'Russia','viet nam':'Vietnam','czech republic':'Czechia','turkiye':'Turkey','türkiye':'Turkey','uae':'United Arab Emirates','iran islamic republic of':'Iran','brunei darussalam':'Brunei','united republic of tanzania':'Tanzania','lao pdr':'Laos','peoples republic of china':'China'};
const norm=v=>String(v||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
function countryName(v){
 const raw=String(v||'').trim();if(!raw)return '';
 if(countryAlias[norm(raw)])return countryAlias[norm(raw)];
 // When the country cell includes a city or province, use the final country portion.
 const last=raw.split(',').map(x=>x.trim()).filter(Boolean).pop()||raw;
 return countryAlias[norm(last)]||last;
}
window.MKA_COUNTRY_NAME=countryName;
window.MKA_COUNTRY_KEY=v=>norm(countryName(v));
if($('collaborationList')){
 const affiliations=rows('Collaborations').filter(x=>x.Collaborator&&x.Institution);
 const group=new Map();
 for(const r of affiliations){const name=countryName(r.Country),key=norm(name);if(!key)continue;if(!group.has(key))group.set(key,{name,people:new Set()});group.get(key).people.add(norm(r.Collaborator))}
 const people=new Set(affiliations.map(x=>norm(x.Collaborator))), institutions=new Set(affiliations.map(x=>norm(x.Institution)));
 set('collaboratorCount',String(people.size));set('institutionCount',String(institutions.size));set('countryCount',String(group.size));
 const groups=[...group.values()].sort((a,b)=>a.name.localeCompare(b.name));window.MKA_COUNTRIES=groups.map(x=>({name:x.name,count:x.people.size}));
 for(const c of groups){const o=e('option','',c.name);o.value=norm(c.name);$('collabCountry').append(o);
 const b=e('button','map-chip',c.name+' · '+c.people.size);b.type='button';b.addEventListener('click',()=>{$('collabCountry').value=norm(c.name);renderCollaborators();$('collaborationList').scrollIntoView({block:'start',behavior:'smooth'})});$('mapCountries').append(b)}
 function renderCollaborators(){
  const key=$('collabCountry').value;
  const filtered=affiliations.filter(x=>!key||norm(countryName(x.Country))===key).sort((a,b)=>a.Collaborator.localeCompare(b.Collaborator));
  const grid=$('collaborationList');grid.replaceChildren();
  if(!filtered.length){grid.append(e('p','empty',affiliations.length?'No collaborators in this country.':'No verified external affiliations have been listed yet.'));return}
  const seen=new Set();
  for(const r of filtered){const id=[r.Collaborator,r.Institution,countryName(r.Country)].map(norm).join('|');if(seen.has(id))continue;seen.add(id);
   const c=e('article','collaborator-card');
   const initials=String(r.Collaborator).trim().split(/\s+/).filter(Boolean).slice(0,2).map(x=>x[0]).join('').toUpperCase();
   const header=e('div','collaborator-card-head');
   const avatar=e('span','collaborator-avatar',initials);avatar.setAttribute('aria-hidden','true');
   const identity=e('div','collaborator-identity');identity.append(e('h3','',r.Collaborator),e('p','collaborator-institution',r.Institution));
   header.append(avatar,identity);c.append(header);
   const info=e('div','collaborator-info');
   const location=e('span','collaborator-country',countryName(r.Country)||'Country not specified');info.append(location);
   if(r.Country&&String(r.Country).trim()!==countryName(r.Country))info.append(e('span','collaborator-location',r.Country));
   c.append(info);
   if(r.Description)c.append(e('p','collaborator-description',r.Description));
   const ref=link('Reference ↗',r.Link,'collaborator-link');if(ref)c.append(ref);
   grid.append(c)
  }
 }
 $('collabCountry').addEventListener('change',renderCollaborators);renderCollaborators();
}

 if(window.MKA_DRAW_MAP)window.MKA_DRAW_MAP();
}
window.MKA_RENDER_PAGE=renderPage;
function notice(mode,error){
 let bar=document.getElementById('excelNotice');
 if(!bar){bar=e('aside','excel-notice');bar.id='excelNotice';bar.setAttribute('role','status');document.querySelector('main').before(bar)}
 bar.replaceChildren();
 bar.hidden=mode==='live'&&document.body.dataset.page!=='members';
 bar.classList.toggle('excel-live',mode==='live'||mode==='loaded');
 const message=mode==='live'?'Live workbook: Research_Group.xlsx — latest deployed data loaded.':mode==='loaded'?'Selected Excel workbook loaded for this page.':mode==='snapshot'?'Offline preview: showing the saved snapshot, NOT your latest Excel edits. Select your current workbook or use Start Local Preview.':'Live workbook could not be read. Showing the last saved snapshot. Select the latest Excel workbook or check your GitHub deployment.';
 const msg=e('span','notice-text',message);bar.append(msg);
 const label=e('label','excel-load','Load current Excel workbook');
 const input=e('input');input.type='file';input.accept='.xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';input.className='excel-file-input';label.append(input);bar.append(label);
 input.addEventListener('change',async()=>{
   const file=input.files?.[0];if(!file)return;
   msg.textContent='Reading '+file.name+'…';
   try{const d=await window.MKA_WORKBOOK.readWorkbook(await file.arrayBuffer());renderPage(d);notice('loaded')}
   catch(err){msg.textContent='Cannot read this workbook: '+err.message;input.value='';}
 });
 if(error)bar.title=error;
}
(async()=>{
 try{
   const r=await window.MKA_WORKBOOK.loadCurrent();
   if(!r.data)throw Error('No workbook data available.');
   renderPage(r.data);notice(r.mode,r.error);
 }catch(error){
   document.querySelector('main').prepend(e('p','empty','Unable to load research data: '+error.message));
   notice('fallback',String(error));
 }
})();
