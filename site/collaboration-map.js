/* Natural Earth 1:110m country geometry distributed by world-atlas (v2.0.2).
   No map API key; public-domain geometry is bundled, with an online fallback. */
window.MKA_DRAW_MAP=async()=>{
const canvas=document.getElementById('collabMap'),status=document.getElementById('mapStatus');
if(!canvas||!status)return;
const countries=window.MKA_COUNTRIES||[];
const key=window.MKA_COUNTRY_KEY||((x)=>String(x).toLowerCase());
const aliases={'united states of america':'united states of america','united states':'united states of america','bosnia and herzegovina':'bosnia and herz','central african republic':'central african rep','democratic republic of the congo':'dem rep congo','democratic republic of congo':'dem rep congo','dr congo':'dem rep congo','republic of the congo':'congo','equatorial guinea':'eq guinea','dominican republic':'dominican rep','south sudan':'s sudan','solomon islands':'solomon is','western sahara':'w sahara','falkland islands':'falkland is','cote d ivoire':'cote d ivoire','ivory coast':'cote d ivoire','eswatini':'eswatini','czechia':'czechia','north macedonia':'macedonia','east timor':'timor leste'};
const alias=v=>aliases[key(v)]||key(v);
const tiny={'singapore':[103.85,1.29],'hong kong':[114.17,22.32],'macao':[113.54,22.20],'macau':[113.54,22.20],'bahrain':[50.56,26.07],'malta':[14.47,35.89],'maldives':[73.5,4.2],'mauritius':[57.5,-20.2],'seychelles':[55.45,-4.62],'andorra':[1.6,42.5],'monaco':[7.42,43.73],'liechtenstein':[9.56,47.16],'san marino':[12.45,43.94],'vatican city':[12.45,41.9],'barbados':[-59.57,13.18],'grenada':[-61.68,12.12],'saint lucia':[-60.98,13.90],'saint kitts and nevis':[-62.78,17.35],'antigua and barbuda':[-61.8,17.06],'dominica':[-61.37,15.42],'cape verde':[-23.6,15.1],'comoros':[43.3,-11.7],'sao tome and principe':[6.6,0.34],'tonga':[-175.2,-21.14],'samoa':[-172,-13.76],'palau':[134.5,7.5],'micronesia':[158.2,6.9],'marshall islands':[171.2,7.15],'tuvalu':[179.2,-8.5],'nauru':[166.93,-0.52],'kiribati':[173,1.8]};
let topo=window.MKA_WORLD;
if(!topo)for(const url of ['data/countries-110m.json','https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-110m.json']){
 try{const res=await fetch(url);if(!res.ok)continue;const x=await res.json();if(x.type==='Topology'&&x.objects?.countries){topo=x;break}}catch{}
}
if(!topo){status.textContent='World map requires an internet connection on the first preview. Confirmed country tags remain available below.';return}
const W=1100,H=510;canvas.width=W*2;canvas.height=H*2;const ctx=canvas.getContext('2d');ctx.scale(2,2);
const project=([lon,lat])=>[16+(lon+180)*(W-32)/360,16+(84-lat)*(H-32)/144];
const transform=topo.transform;
const arcs=topo.arcs.map(arc=>{let x=0,y=0;return arc.map(co=>{if(!transform)return co;x+=co[0];y+=co[1];return [x*transform.scale[0]+transform.translate[0],y*transform.scale[1]+transform.translate[1]]})});
const stitch=indices=>{const ring=[];for(const i of indices){const a=i>=0?arcs[i]:arcs[~i].slice().reverse();ring.push(...(ring.length?a.slice(1):a))}return ring};
const unwrap=ring=>{let prev;return ring.map(([lon,lat])=>{if(prev!==undefined){while(lon-prev>180)lon-=360;while(lon-prev< -180)lon+=360}prev=lon;return [lon,lat]})};
const polys=g=>g.type==='Polygon'?[g.arcs.map(i=>unwrap(stitch(i)))]:g.type==='MultiPolygon'?g.arcs.map(p=>p.map(i=>unwrap(stitch(i)))):[];
const wrapLon=lon=>((lon+180)%360+360)%360-180;
const centroid=ring=>{let area=0,x=0,y=0;for(let i=0;i<ring.length;i++){const a=ring[i],b=ring[(i+1)%ring.length],cross=a[0]*b[1]-b[0]*a[1];area+=cross;x+=(a[0]+b[0])*cross;y+=(a[1]+b[1])*cross}return {area:Math.abs(area/2),point:Math.abs(area)>0.01?[x/(3*area),y/(3*area)]:ring[0]}};
const wanted=new Map(countries.map(c=>[alias(c.name),c])),locations=new Map();
ctx.fillStyle='#e4f0f6';ctx.fillRect(0,0,W,H);
ctx.strokeStyle='#cadae3';ctx.lineWidth=.6;
for(let lon=-150;lon<=150;lon+=30){const [x]=project([lon,0]);ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke()}
for(let lat=-30;lat<=60;lat+=30){const y=project([0,lat])[1];ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke()}
ctx.save();ctx.beginPath();ctx.rect(16,0,W-32,H);ctx.clip();
for(const g of topo.objects.countries.geometries){
 const name=g.properties?.name||'';if(name==='Antarctica')continue;
 const group=polys(g),id=alias(name);let largest={area:-1,point:null};ctx.beginPath();
 for(const polygon of group){
  if(polygon[0]?.length){const c=centroid(polygon[0]);if(c.area>largest.area)largest=c}
  for(const ring of polygon){for(const shift of [-360,0,360]){const lo=Math.min(...ring.map(p=>p[0]+shift)),hi=Math.max(...ring.map(p=>p[0]+shift));if(hi< -180||lo>180)continue;ring.forEach((p,i)=>{const [x,y]=project([p[0]+shift,p[1]]);i===0?ctx.moveTo(x,y):ctx.lineTo(x,y)});ctx.closePath()}}
 }
 ctx.fillStyle=wanted.has(id)?'#31b0a7':'#c3d6df';ctx.fill('evenodd');ctx.strokeStyle=wanted.has(id)?'#08756f':'#f4f9fb';ctx.lineWidth=wanted.has(id)?1.2:.55;ctx.stroke();
 if(largest.point)locations.set(id,[wrapLon(largest.point[0]),largest.point[1]])
}
ctx.restore();
const placed=[],missing=[];
for(const c of countries){
 const id=alias(c.name),coords=tiny[id]||locations.get(id);if(!coords){missing.push(c.name);continue}
 const [x,y]=project(coords);
 ctx.beginPath();ctx.arc(x,y,6,0,Math.PI*2);ctx.fillStyle='#086e6b';ctx.fill();ctx.lineWidth=2;ctx.strokeStyle='#fff';ctx.stroke();
 ctx.font='bold 13px Arial';const label=c.name+' · '+c.count,tw=ctx.measureText(label).width+16;
 let bx=x+10,by=y-25;
 if(bx+tw>W-5)bx=x-tw-10;
 if(bx<3)bx=3;if(by<3)by=y+12;
 for(let i=0;i<placed.length;i++){const r=placed[i];if(bx<r.x+r.w&&bx+tw>r.x&&by<r.y+24&&by+24>r.y){by=r.y+26;i=-1}}
 if(by+23>H-5)by=Math.max(4,y-27);placed.push({x:bx,y:by,w:tw});
 ctx.strokeStyle='#54798a';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(bx+tw/2,by+11);ctx.stroke();
 ctx.fillStyle='#fff';ctx.strokeStyle='#8cbab9';ctx.fillRect(bx,by,tw,23);ctx.strokeRect(bx,by,tw,23);ctx.fillStyle='#09615f';ctx.fillText(label,bx+8,by+16);
}
status.hidden=true;
if(missing.length){status.hidden=false;status.textContent='Country labels without matching map geometry: '+missing.join(', ')+'. See the country list.';status.style.top='6px'}
};
