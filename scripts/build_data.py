"""Generate an offline snapshot from the single public research workbook."""
import argparse
import json
import os
import re
import shutil
import unicodedata
from pathlib import Path
from datetime import date, datetime
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"data"/"Research_Group.xlsx"
TARGET=ROOT/"site"/"data"/"records.js"
SCHEMA={
 "Profile":["Field","Value"],
 "Research Areas":["Area","Description"],
 "Publications":["Year","Title","Citation","Type","DOI","Indexing","Scope","Publish","Note","Source"],
 "Projects":["Year","Title","Status","Scope","Description","Link","Publish","Source"],
 "Achievements":["Year","Title","Scope","Description","Image","Publish","Source"],
 "Members":["Name","Role","Expertise","Image","Link","Publish","Ranking"],
 "Grants":["Year","Title","Funder","Status","Description","Link","Publish"],
 "Supervision":["Year","Student","Programme","Research Title","Status","Link","Publish"],
 "Collaborations":["Institution","Collaborator","Country","Description","Link","Publish"],
 "News":["Year","Headline","Description","Image","Link","Publish"],
 "Ranking Categories":["Order","Category","Category Type","Logo"]
}
REQUIRED={"Profile":"Field","Research Areas":"Area","Publications":"Title","Projects":"Title","Achievements":"Title","Members":"Name","Grants":"Title","Supervision":"Student","Collaborations":"Institution","News":"Headline","Ranking Categories":"Category"}
def value(v):
    if isinstance(v,(date,datetime)): return v.strftime("%Y-%m-%d")
    return v.strip() if isinstance(v,str) else v
def apu_affiliation(v):
    text=re.sub(r"[^a-z0-9]+"," ",str(v or "").lower()).strip()
    return bool(re.search(r"\bapu\b|\basia pacific university\b",text))
def published(item, default=False):
    value=item.get("Publish")
    if value in (None,""): return default
    return str(value).strip().lower() in ("yes","y","true","1","published")
def normalize(v):
    return " ".join(unicodedata.normalize("NFKC",str(v or "")).split()).casefold()
def transform(tables):
    result={}
    for sheet,columns in SCHEMA.items():
        if sheet not in tables: raise ValueError(f"Missing worksheet: {sheet}")
        raw=tables[sheet]; hdr=[str(value(x) or "").casefold() for x in raw[0]]
        for key in columns:
            if key.casefold() not in hdr: raise ValueError(f"Missing {key} column in {sheet}")
        if sheet=="Publications":
            columns=columns+[k for k in ("Authors","Affiliations","Venue","Publisher URL","Research Summary","Keywords","License") if k.casefold() in hdr and k not in columns]
        items=[]
        for rn,row in enumerate(raw[1:],2):
            item={k:value(row[hdr.index(k.casefold())]) if hdr.index(k.casefold())<len(row) else None for k in columns}
            if not any(v not in (None,"") for v in item.values()):continue
            if "Publish" in item and not published(item,sheet in ("Collaborations","Members")):continue
            if not item.get(REQUIRED[sheet]):
                print(f"Skipped incomplete row {rn} in {sheet}")
                continue
            if sheet=="Collaborations":
                if not item.get("Collaborator") or apu_affiliation(item["Institution"]): continue
            if "Year" in item and item["Year"] not in (None,""):
                try:item["Year"]=int(item["Year"])
                except (ValueError,TypeError):print(f"Non-numeric year in {sheet} row {rn}");item["Year"]=None
            items.append(item)
        result[sheet]=items
    result["Profile"]={x["Field"]:x["Value"] for x in result["Profile"]}
    known={normalize(c["Category"]):c["Category"] for c in result["Ranking Categories"]}
    for c in result["Ranking Categories"]:
        image=(ROOT/"site"/str(c["Logo"])).resolve()
        if not image.is_relative_to((ROOT/"site"/"assets"/"rankings").resolve()) or not image.is_file():raise ValueError(f"Ranking logo not found: {c['Logo']}")
        c["Order"]=int(c["Order"])
    result["Ranking Categories"].sort(key=lambda c:c["Order"])
    ranked=[];seen=set();unranked={};ranked_names=set()
    for x in result["Members"]:
        name=str(x["Name"]).strip();key=normalize(name)
        rank=known.get(normalize(x.get("Ranking")))
        if rank:
            pair=(key,rank.casefold())
            if pair not in seen:ranked.append({**x,"Name":name,"Ranking":rank});seen.add(pair)
            ranked_names.add(key)
        else:
            unranked[key]={**x,"Name":name}
    result["Ranked Members"]=ranked
    result["Unranked Members"]=[v for k,v in unranked.items() if k not in ranked_names]
    return result
# SEO: prerender the same public Excel records, and regenerate metadata every deploy.
from html import escape as _esc
from urllib.parse import quote, urlsplit
from collections import defaultdict
import hashlib
import subprocess

SITE_URL = "https://drmaythem.github.io/prof-mka-research-group/"
GOOGLE_VERIFICATION = "tSZBSVHb9WwxdAt0XkVOGc3eCb62yVtlh326M2GL5WY"
GROUP_NAME = "Prof. MKA Research Group"
# Official academic identity URLs supplied by the research leader. Workbook
# Profile values may override these defaults when the records are maintained.
ACADEMIC_PROFILES = (
    ("APU Staff Profile", "APU academic staff profile", "https://apspace.apu.edu.my/staffs/maythem.abbas"),
    ("Google Scholar", "Google Scholar", "https://scholar.google.com/citations?user=Z7IGZM8AAAAJ&hl=en"),
    ("ResearchGate", "ResearchGate", "https://www.researchgate.net/profile/Maythem-Abbas"),
    ("ORCID", "ORCID", "https://orcid.org/0000-0002-0095-3771"),
    ("Professional Profile", "LinkedIn", "https://www.linkedin.com/in/ts-dr-maythem-kamal-abbas-25850446/"),
    ("IEEE Profile", "IEEE Xplore author profile", "https://ieeexplore.ieee.org/author/38237005500"),
)
PAGE_SEO = {
 "index": ("Prof. MKA Research Group | AI & Computing in Malaysia",
  "Meet Prof. MKA Research Group, led by Dr. Maythem Kamal Abbas Al-Adilee at APU, Malaysia. Explore AI research, publications, awards and collaborations.",
  "Home", "WebPage"),
 "leader": ("Maythem Kamal Abbas Al-Adilee | Prof. MKA Research Group",
  "Academic profile of Dr. Maythem K. Abbas Al-Adilee: APU Assistant Professor, artificial intelligence, machine learning, IoT, research and supervision.",
  "Research leader", "ProfilePage"),
 "research": ("AI, Machine Learning & IoT | Prof. MKA Research Group",
  "Explore artificial intelligence, machine learning, IoT, data analytics, intelligent control, cybersecurity and interdisciplinary APU-related research projects.",
  "Research", "CollectionPage"),
 "publications": ("Publications | Maythem K. Abbas | Prof. MKA Research Group",
  "Browse publications by Dr. Maythem K. Abbas Al-Adilee and Prof. MKA Research Group, including AI, machine learning, IoT and intelligent systems research.",
  "Publications", "CollectionPage"),
 "achievements": ("Research Awards & Innovation | Prof. MKA Research Group",
  "Discover research awards, gold, silver and bronze medals, best project awards and innovation recognitions from Prof. MKA Research Group.",
  "Achievements", "CollectionPage"),
 "members": ("Researchers & Member Ranks | Prof. MKA Research Group",
  "Meet the researchers, student innovators and ranked members of Prof. MKA Research Group, supporting academic research and publication in Malaysia.",
  "Members", "CollectionPage"),
 "collaborations": ("Global Research Collaborations | Prof. MKA Research Group",
  "Discover Prof. MKA Research Group's international academic collaborators, institutions and research networks across countries.",
  "Collaborations", "CollectionPage"),
 "contact": ("Contact Prof. MKA Research Group | APU Research",
  "Connect with Dr. Maythem Kamal Abbas Al-Adilee and Prof. MKA Research Group for AI research, innovation, academic collaboration and postgraduate research.",
  "Contact", "ContactPage"),
}
def E(v): return _esc(str(v if v is not None else ""), quote=True)
def fmt(v): return str(v if v is not None else "").strip()
def valid_url(v):
    v=fmt(v)
    try:parsed=urlsplit(v)
    except ValueError:return ""
    return v if parsed.scheme in ("https","http") and parsed.netloc else ""
def academic_profile_urls(profile):
    # The public ORCID record is a stable identity URL, unlike the signed-in
    # /my-orcid account-management screen.
    for key,label,default in ACADEMIC_PROFILES:
        url=valid_url(profile.get(key)) or default
        if key=="ORCID":
            match=re.search(r"(?<![0-9])([0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X])(?![0-9])",url,re.I)
            if match:url="https://orcid.org/"+match.group(1).upper()
        yield key,label,url
def enrich_academic_profile(profile):
    for key,label,url in academic_profile_urls(profile):
        profile[key]=url
def safe_image(v):
    v=fmt(v).replace("\\","/").removeprefix("./").removeprefix("site/")
    if not v.startswith("assets/") or not re.search(r"\.(webp|png|jpe?g|gif|avif)$",v,re.I): return ""
    if any(x in ("",".","..") for x in v.split("/")) or re.search(r"[?#:%]",v):return ""
    p=ROOT/"site"/v
    if not p.is_file():return ""
    return quote(v,safe="/")
def link_html(label,url,cls=""):
    url=valid_url(url)
    return f'<a class="{E(cls)}" href="{E(url)}" target="_blank" rel="noopener noreferrer">{E(label)}</a>' if url else ""
def img_html(path,alt,cls=""):
    src=safe_image(path)
    return f'<img class="{E(cls)}" src="{E(src)}" alt="{E(alt)}" loading="lazy" decoding="async">' if src else ""
def meta_html(*items):
    out=[]
    for i,item in enumerate(items):
        if not fmt(item):continue
        css="tag status-"+str(item).lower() if item in ("Published","Ongoing","Completed") else "tag" if i==0 else ""
        out.append(f'<span class="{E(css)}">{E(item)}</span>')
    return '<div class="meta">'+''.join(out)+'</div>'
def scope_label(x): return "Research group" if x.get("Scope")=="Group" else "Research leader"
def year_order(x):return int(x.get("Year") or 0)
def canonical(page):return SITE_URL if page=="index" else SITE_URL+page+".html"
def person_schema(profile):
    name="Maythem Kamal Abbas Al-Adilee"
    person={"@type":"Person","@id":SITE_URL+"leader.html#person","name":name,
      "alternateName":["Maythem K. Abbas","Maythem K. Abbas Al-Adilee",fmt(profile.get("Name"))],
      "url":SITE_URL+"leader.html","jobTitle":fmt(profile.get("Position")),"description":fmt(profile.get("Biography")),
      "affiliation":{"@type":"CollegeOrUniversity","name":"Asia Pacific University of Technology and Innovation (APU)","url":"https://www.apu.edu.my/"}}
    if safe_image(profile.get("Portrait")):person["image"]=SITE_URL+safe_image(profile["Portrait"])
    person["sameAs"]=list(dict.fromkeys(url for _,_,url in academic_profile_urls(profile)))
    orcid=next((url for key,_,url in academic_profile_urls(profile) if key=="ORCID"),"")
    if orcid:person["identifier"]={"@type":"PropertyValue","propertyID":"ORCID","value":orcid.removeprefix("https://orcid.org/"),"url":orcid}
    return person
def group_schema(d):
    return {"@type":"Organization","@id":SITE_URL+"#research-group","name":GROUP_NAME,
      "alternateName":["Prof. MKA","MKA Research Group"],"url":SITE_URL,"logo":SITE_URL+"assets/logo.webp",
      "description":fmt(d["Profile"].get("Group Introduction")),
      "member":{"@id":SITE_URL+"leader.html#person"},
      "knowsAbout":[x["Area"] for x in d["Research Areas"] if x.get("Area")]}
def structured(page,d):
    title,desc,label,kind=PAGE_SEO[page];url=canonical(page)
    web={"@type":"WebSite","@id":SITE_URL+"#website","url":SITE_URL,"name":GROUP_NAME,"alternateName":"Prof. MKA","inLanguage":"en","publisher":{"@id":SITE_URL+"#research-group"}}
    doc={"@type":kind,"@id":url+"#webpage","name":title,"description":desc,"url":url,"inLanguage":"en","isPartOf":{"@id":SITE_URL+"#website"},"about":{"@id":SITE_URL+"#research-group"}}
    graph=[web,group_schema(d),person_schema(d["Profile"]),doc]
    if page=="leader":doc["mainEntity"]={"@id":SITE_URL+"leader.html#person"}
    if page!="index":
        doc["breadcrumb"]={"@id":url+"#breadcrumb"}
        graph.append({"@type":"BreadcrumbList","@id":url+"#breadcrumb","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":SITE_URL},{"@type":"ListItem","position":2,"name":label,"item":url}]})
    if page=="publications":
        items=[]
        for i,x in enumerate(sorted(d["Publications"],key=year_order,reverse=True),1):
            item={"@type":"ScholarlyArticle","name":fmt(x.get("Title"))}
            doi=fmt(x.get("DOI"))
            if x.get("ProfileURL"):item["mainEntityOfPage"]={"@type":"WebPage","@id":SITE_URL+x["ProfileURL"]}
            if doi and re.match(r"^10\.\d{4,9}/\S+$",doi):item["url"]="https://doi.org/"+doi
            items.append({"@type":"ListItem","position":i,"item":item})
        doc["mainEntity"]={"@type":"ItemList","itemListElement":items,"numberOfItems":len(items)}
    return json.dumps({"@context":"https://schema.org","@graph":graph},ensure_ascii=False,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
def set_inner(src, id_, body):
    # The archive has empty element placeholders. Mark generated fragments so an
    # already-built local copy can be rebuilt safely without duplicates.
    start=f"<!-- seo-data:{id_} -->";end=f"<!-- /seo-data:{id_} -->";wrapped=start+body+end
    pattern=re.escape(start)+r".*?"+re.escape(end)
    if re.search(pattern,src,re.S):return re.sub(pattern,lambda m:wrapped,src,count=1,flags=re.S)
    pattern=r'(<([a-zA-Z][\w-]*)\b[^>]*\bid="'+re.escape(id_)+r'"[^>]*>)([^<]*)(</\2>)'
    return re.sub(pattern,lambda m:m.group(1)+wrapped+m.group(4),src,count=1,flags=re.S)
def remove_hidden(src,id_):
    return re.sub(r'(<[^>]*\bid="'+re.escape(id_)+r'"[^>]*?)\s+hidden(?=\s|>)',r'\1',src,count=1)
def add_hidden(src,id_):
    return re.sub(r'(<[^>]*\bid="'+re.escape(id_)+r'"[^>]*)(>)',lambda m:m.group(0) if re.search(r"\bhidden\b",m.group(1)) else m.group(1)+" hidden"+m.group(2),src,count=1)
def list_html(rows,fn):return "".join(fn(x) for x in rows) if rows else '<p class="empty">No recorded entries.</p>'
def profile_links(p):
    links=[link_html(label+" ↗",url,"doi") for _,label,url in academic_profile_urls(p)]
    email=fmt(p.get("Academic Email"))
    if re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+",email):links.append(f'<a href="mailto:{E(email)}">Academic email</a>')
    return "".join(links)
def award_finish(x):
    t=(fmt(x.get("Title"))+" "+fmt(x.get("Description"))).casefold()
    for color in ("gold","silver","bronze"):
        if re.search(r"\b"+color+r"\s+(?:medal|award|prize)",t):return color
    for pat,color in [(r"\b(?:2nd|second)[\s-]+runner[\s-]*up\b","bronze"),(r"\brunner[\s-]*up\b","silver"),(r"\b(?:1st|first)[\s-]+(?:prize|place|position)\b","gold"),(r"\b(?:2nd|second)[\s-]+(?:prize|place|position)\b","silver"),(r"\b(?:3rd|third)[\s-]+(?:prize|place|position)\b","bronze")]:
        if re.search(pat,t):return color
    return "diamond" if re.search(r"\b(?:best|special|champion|excellence|outstanding|distinguished|inspiring speaker|diamond|platinum|pearl award)\b",t) else "pearl"
def card_award(x):
    return f'<article class="award" data-award-finish="{award_finish(x)}">'+img_html(x.get("Image"),x["Title"])+meta_html(x.get("Year"),scope_label(x))+f'<h2>{E(x["Title"])}</h2>'+ (f'<p>{E(x["Description"])}</p>' if x.get("Description") else "")+'</article>'
def card_pub(x):
    doi=fmt(x.get("DOI"));lnk=link_html("DOI / publisher ↗","https://doi.org/"+doi,"doi") if re.match(r"^10\.\d{4,9}/\S+$",doi) else ""
    profile=fmt(x.get("ProfileURL"))
    title=f'<a class="publication-title-link" href="{E(profile)}">{E(x["Title"])}</a>' if profile else E(x["Title"])
    visit=f'<a class="publication-profile-link" href="{E(profile)}" aria-label="View publication profile: {E(x["Title"])}">View publication profile →</a>' if profile else ""
    return f'<article class="publication"><div class="pub-year">{E(x.get("Year") or "—")}</div><div>'+meta_html("Published",x.get("Type"),x.get("Indexing"),scope_label(x))+f'<h2>{title}</h2><p class="citation">{E(x.get("Citation"))}</p>'+visit+lnk+(f'<p class="note">{E(x["Note"])}</p>' if x.get("Note") else "")+'</div></article>' 
def card_project(x):
    return '<article class="project">'+meta_html(x.get("Status"),x.get("Year"),scope_label(x))+f'<h3>{E(x["Title"])}</h3><p>{E(x.get("Description"))}</p>'+link_html("Project details ↗",x.get("Link"),"doi")+'</article>'
def initials(name):return "".join(x[0].upper() for x in fmt(name).split()[:2])
def rankings_html(d):
    people={}
    ranked=defaultdict(set)
    for x in d["Members"]:
        key=normalize(x["Name"])
        if key not in people:people[key]=x.copy()
        else:
            for f in ("Expertise","Role","Image","Link"):
                if not people[key].get(f) and x.get(f):people[key][f]=x[f]
    for x in d["Ranked Members"]:ranked[normalize(x["Name"])].add(x["Ranking"])
    members=sorted(people.values(),key=lambda x:normalize(x["Name"]))
    def card(x,c=None):
        name=x["Name"];wm=img_html(c.get("Logo"),"","member-category-watermark") if c else ""
        return '<article class="rank-member'+(' with-category-watermark' if wm else '')+'">'+wm+'<div class="member-avatar"><span class="avatar-initials" aria-hidden="true">'+E(initials(name))+'</span>'+img_html(x.get("Image"),name+" — Prof. MKA Research Group member","member-photo")+'</div><div class="member-details"><h4>'+E(name)+'</h4>'+(''.join(f'<p class="member-{key.lower()}">{E(x[key])}</p>' for key in ("Role","Expertise") if x.get(key)))+link_html("Academic profile ↗",x.get("Link"),"member-profile")+'</div></article>'
    result=[]
    for kind in dict.fromkeys(c["Category Type"] for c in d["Ranking Categories"]):
        cats=[(c,[x for x in members if c["Category"] in ranked[normalize(x["Name"])]]) for c in d["Ranking Categories"] if c["Category Type"]==kind]
        cats.sort(key=lambda t:(not bool(t[1]),t[0]["Order"]))
        label={"Researcher Rank":"Researcher ranks","Special Recognition":"Special recognition categories"}.get(kind,kind)
        sections=[]
        for c,people_list in cats:
            img=img_html(c.get("Logo"),c["Category"]+" badge","rank-section-badge")
            head=f'<div class="rank-section-header">{img}<div class="rank-section-caption"><h3>{E(c["Category"])}</h3><p class="rank-count">{len(people_list)} member'+('s' if len(people_list)!=1 else '')+'</p></div></div>'
            sections.append('<article class="rank-section '+('has-members' if people_list else 'empty-rank')+'">'+head+('<div class="rank-member-list">'+''.join(card(x,c) for x in people_list)+'</div>' if people_list else '')+'</article>')
        result.append('<section class="rank-group"><h2>'+E(label)+'</h2><div class="rank-sections">'+''.join(sections)+'</div></section>')
    pending=[x for x in members if not ranked[normalize(x["Name"])]]
    if pending:result.append('<section class="rank-group"><h2>Awaiting ranking</h2><div class="rank-member-list pending-member-list">'+''.join(card(x) for x in pending)+'</div></section>')
    return "".join(result),len(members)
def country_name(v):return fmt(v).split(",")[-1].strip()
def collaborator_html(x):
    name=x["Collaborator"];inst=x["Institution"];country=country_name(x.get("Country")) or "Country not specified"
    return '<article class="collaborator-card"><div class="collaborator-card-head"><span class="collaborator-avatar" aria-hidden="true">'+E(initials(name))+'</span><div class="collaborator-identity"><h3>'+E(name)+'</h3><p class="collaborator-institution">'+E(inst)+'</p></div></div><div class="collaborator-info"><span class="collaborator-country">'+E(country)+'</span></div>'+ (f'<p class="collaborator-description">{E(x["Description"])}</p>' if x.get("Description") else "")+link_html("Reference ↗",x.get("Link"),"collaborator-link")+'</article>'
def optimize_animated_logo(site, size=384, filename="animated-logo-seo.webp"):
    """Keep the uploaded GIF untouched; create a much smaller animated derivative."""
    original=site/"assets"/"animated-logo.gif"
    target=site/"assets"/filename
    if not original.is_file():return False
    # Reject the larger legacy versions even if they are newer than the GIF.
    budget=950_000 if size>=384 else 350_000
    if target.is_file() and target.stat().st_mtime>=original.stat().st_mtime and target.stat().st_size<budget:return True
    temp=target.with_name(target.stem+".tmp.webp")
    try:
        try:
            from PIL import Image, ImageSequence
            with Image.open(original) as source:
                frames=[];durations=[]
                for i,frame in enumerate(ImageSequence.Iterator(source)):
                    delay=max(10,frame.info.get("duration",50))
                    # Retain the whole loop's duration, sampling alternate frames.
                    if i%2 and durations:
                        durations[-1]+=delay
                        continue
                    rgba=frame.convert("RGBA");rgba.thumbnail((size,size),Image.Resampling.LANCZOS)
                    frames.append(rgba);durations.append(delay)
                if len(frames)<2:return False
                frames[0].save(temp,format="WEBP",save_all=True,append_images=frames[1:],duration=durations,loop=source.info.get("loop",0),quality=68,method=4)
        except ImportError:
            ffmpeg=shutil.which("ffmpeg")
            if not ffmpeg:return False
            subprocess.run([ffmpeg,"-v","error","-y","-i",str(original),"-vf",f"fps=10,scale={size}:-1:flags=lanczos","-c:v","libwebp_anim","-quality","68","-compression_level","4","-loop","0",str(temp)],check=True,timeout=180)
        if temp.is_file() and 0<temp.stat().st_size<original.stat().st_size:
            temp.replace(target);print("Optimized animation:",original.stat().st_size,"->",target.stat().st_size,"bytes");return True
    except Exception as ex:print("Optional logo optimization skipped:",str(ex))
    finally:
        if temp.exists():temp.unlink()
    return False

def optimize_static_assets(site):
    """Create appropriately sized derivatives; preserve all uploaded artwork."""
    from PIL import Image
    assets=site/"assets"
    with Image.open(assets/"logo.webp") as img:
        for size,name in [(48,"favicon-48.png"),(180,"apple-touch-icon.png"),(192,"icon-192.png"),(512,"icon-512.png"),(96,"logo-footer.webp")]:
            out=img.convert("RGBA")
            out.thumbnail((size,size),Image.Resampling.LANCZOS)
            if name.endswith(".webp"):out.save(assets/name,quality=88,method=4)
            else:out.save(assets/name,optimize=True)
        ico=img.convert("RGBA")
        ico.thumbnail((64,64),Image.Resampling.LANCZOS)
        ico.save(site/"favicon.ico",format="ICO",sizes=[(16,16),(32,32),(48,48),(64,64)])
    # Stable icon paths for crawlers; this is an ordinary website, not an offline app.
    manifest={"id":"./","name":"Prof. MKA Research Group","short_name":"Prof. MKA","start_url":"./","scope":"./","display":"browser","background_color":"#ffffff","theme_color":"#092341","icons":[{"src":"assets/icon-192.png","sizes":"192x192","type":"image/png","purpose":"any"},{"src":"assets/icon-512.png","sizes":"512x512","type":"image/png","purpose":"any"}]}
    (site/"site.webmanifest").write_text(json.dumps(manifest,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    # Keep the actual animated logo for everyone else, but provide a transparent
    # still to visitors who have enabled reduced motion.
    animation=assets/"animated-logo-seo.webp"
    if animation.is_file():
        with Image.open(animation) as anim:
            anim.seek(anim.n_frames//2)
            anim.convert("RGBA").save(assets/"logo-still.webp",quality=82,method=4)
    with Image.open(assets/"We Publish Never Perish.webp") as img:
        out=img.convert("RGB");out.thumbnail((850,850),Image.Resampling.LANCZOS)
        out.save(assets/"motto-850.webp",quality=85,method=4)
    print("Favicon, web manifest, reduced-motion logo, footer logo and responsive motto generated.")

def minify_deploy_scripts(site):
    """Use the pinned JS parser/minifier on CI, retaining originals if unavailable."""
    terser=shutil.which("terser")
    npx=shutil.which("npx")
    if not terser and (not npx or os.environ.get("GITHUB_ACTIONS")!="true"):return
    command=[terser] if terser else [npx,"--yes","--package=terser@5.31.6","--","terser"]
    for name in ("main.js","workbook.js","collaboration-map.js","data/countries-110m.js","data/records.js"):
        path=site/name
        if not path.is_file():continue
        tmp=path.with_suffix(".tmp.js")
        try:
            subprocess.run(command+[str(path),"--compress","--mangle","--format","comments=false","--output",str(tmp)],check=True,timeout=90)
            subprocess.run(["node","--check",str(tmp)],check=True,timeout=20)
            if 0<tmp.stat().st_size<path.stat().st_size:
                print("Minified",name,path.stat().st_size,"->",tmp.stat().st_size)
                tmp.replace(path)
        except (OSError,subprocess.SubprocessError) as ex:
            print("Optional JS minification skipped:",ex)
            break
        finally:
            if tmp.exists():tmp.unlink()

def add_section_body(s,id_,body):
    s=set_inner(s,id_,body)
    # Remove pre-rendered text only from the cloned JS template before browsers
    # replace a listing; the HTML still has accessible content if JS fails.
    if f"<!-- seo-data:{id_} -->" in s:
        s=re.sub(r'(<[\w-]+\b[^>]*\bid="'+re.escape(id_)+r'"[^>]*)(>)',lambda m:m.group(0) if "data-seo-static" in m.group(1) else m.group(1)+' data-seo-static=""'+m.group(2),s,count=1)
    return s
def section_heading(s, anchor, heading):
    marker=f'<!-- seo-heading:{anchor} -->'
    pattern=re.escape(marker)+r".*?"+re.escape(f'<!-- /seo-heading:{anchor} -->')
    block=marker+f'<h2 class="seo-section-heading">{E(heading)}</h2>'+f'<!-- /seo-heading:{anchor} -->'
    if re.search(pattern,s,re.S):return re.sub(pattern,lambda _:block,s,count=1,flags=re.S)
    return re.sub(r'(<[\w-]+\b[^>]*\bid="'+re.escape(anchor)+r'"[^>]*>)',lambda m:block+m.group(1),s,count=1)
def seo_related(page):
    pairs={
      "index":[("leader","Dr. Maythem Kamal Abbas Al-Adilee’s academic profile"),("research","Artificial intelligence and computing research")],
      "leader":[("publications","Research publications by Maythem K. Abbas and collaborators"),("research","Research expertise and projects"),("contact","Contact the research leader")],
      "research":[("publications","Explore AI and computing research publications"),("collaborations","International research collaborators"),("contact","Discuss research collaboration")],
      "publications":[("research","Research areas and current projects"),("leader","Research leader profile"),("collaborations","International co-authors and collaborators")],
      "achievements":[("research","Explore the research projects"),("members","Meet the researchers behind the work"),("publications","Academic publications")],
      "members":[("leader","Research leadership and mentorship"),("research","Current research projects"),("achievements","Awards and innovation achievements")],
      "collaborations":[("publications","Research publications and co-authorship"),("research","Areas for academic collaboration"),("contact","Contact the research group")],
      "contact":[("leader","Research leader's academic profile"),("research","Artificial intelligence research areas"),("collaborations","International research collaborators")]
    }
    return '<nav class="shell seo-related" aria-label="Related research pages"><h2>Explore more</h2><ul>'+''.join(f'<li><a href="{url}.html">{E(label)}</a></li>' for url,label in pairs[page])+'</ul></nav>'
def render_static(page,s,d,animated,nav_animation):
    p=d["Profile"]
    def fill(key,value):
        nonlocal s
        s=add_section_body(s,key,str(value))
    if page=="index":
        s=re.sub(r'<h1>Shaping Future<br\s*/?><span>Researchers\.</span></h1>', '<h1>Prof. MKA<br><span>Research Group</span></h1><p class="seo-vision">Shaping Future Researchers.</p>',s,count=1)
        old="Prof. MKA Research Group is an academic research and publication group dedicated to developing capable researchers through research mentorship, scholarly publishing, innovation and collaboration."
        intro="Prof. MKA Research Group is an academic research and publication group led by Dr. Maythem Kamal Abbas Al-Adilee, an Assistant Professor at Asia Pacific University of Technology and Innovation (APU), Malaysia. We develop future researchers through artificial intelligence (AI), machine learning, computing, research mentorship, scholarly publishing and collaboration."
        s=s.replace(old,E(intro),1)
        fill("pubCount",len(d["Publications"]));fill("projectCount",len(d["Projects"]));fill("awardCount",len(d["Achievements"]))
        fill("memberCount",len({normalize(x["Name"]) for x in d["Ranked Members"]}))
    if page in ("leader","contact"):
        pos=", ".join(fmt(p.get(k)) for k in ("Position","Institution") if fmt(p.get(k)))
        if page=="leader":
            s=re.sub(r'<h1>Meet the research leader\.</h1>','<h1>Dr. Maythem Kamal Abbas Al-Adilee</h1>',s,count=1)
            s=s.replace('<h3 id="leaderName">','<h2 id="leaderName">').replace('</h3><p class="role" id="position">','</h2><p class="role" id="position">')
            s=s.replace("<h4>Education</h4>","<h3>Education</h3>").replace("<h4>Professional memberships</h4>","<h3>Professional memberships</h3>")
            fill("leaderName",E(p.get("Name")));fill("position",E(pos));fill("biography",E(p.get("Biography")))
            for id_,key in [("education","Education"),("memberships","Memberships")]:
                fill(id_,''.join(f'<li>{E(v.strip())}</li>' for v in fmt(p.get(key)).split(";") if v.strip()))
            fill("profileLinks",profile_links(p))
            s=s.replace('alt="Research leader portrait"','alt="Portrait of Dr. Maythem Kamal Abbas Al-Adilee, research leader at APU"')
        else:
            s=s.replace("<h1>Let's discuss research.</h1>","<h1>Contact Prof. MKA Research Group</h1>")
            fill("contactName",E(p.get("Name")));fill("contactPosition",E(pos));fill("contactLinks",profile_links(p))
            s=s.replace('alt="Research leader"','alt="Dr. Maythem Kamal Abbas Al-Adilee, research group leader"')
    if page=="research":
        s=s.replace("<h1>Research areas &amp; projects.</h1>","<h1>AI, computing &amp; interdisciplinary research</h1>")
        s=s.replace("Research areas and interdisciplinary projects drawn from the academic record.","Explore artificial intelligence (AI), machine learning, data analytics, IoT, cybersecurity, automation and applied computing research at Prof. MKA Research Group.")
        s=section_heading(s,"areaList","Research areas")
        s=s.replace("<h3>Research projects</h3>","<h2>Research projects</h2>").replace("<h3>Research grants</h3>","<h2>Research grants</h2>")
        fill("areaList",list_html(d["Research Areas"],lambda x:'<article class="area"><h3>'+E(x["Area"])+'</h3><p>'+E(x.get("Description"))+'</p></article>'))
        projects=sorted(d["Projects"],key=lambda x:(x.get("Status")=="Ongoing",year_order(x)),reverse=True)
        fill("projectList",list_html(projects,card_project));s=add_hidden(s,"moreProjects")
        if d["Grants"]:
            s=remove_hidden(s,"grantsSection")
            fill("grantList",list_html(d["Grants"],lambda x:'<article>'+meta_html(x.get("Status"),x.get("Year"),x.get("Funder"))+'<h3>'+E(x["Title"])+'</h3><p>'+E(x.get("Description"))+'</p>'+link_html("Grant details ↗",x.get("Link"),"doi")+'</article>'))
    if page=="publications":
        s=s.replace("<h1>Selected publications.</h1>","<h1>Research publications</h1>")
        s=s.replace("Explore the leader's publication record and research group contributions. Indexing information is reported as recorded in the workbook.","Explore research publications by Maythem K. Abbas Al-Adilee and Prof. MKA Research Group in artificial intelligence, machine learning, healthcare IoT, data analytics and intelligent systems. Publication indexing is reported as recorded in the workbook.")
        s=section_heading(s,"pubList","Publication bibliography")
        pubs=sorted(d["Publications"],key=year_order,reverse=True)
        fill("pubList",list_html(pubs,lambda x:card_pub(x).replace("<h2>","<h3>").replace("</h2>","</h3>")))
        fill("pubResult",str(len(pubs))+" publications");s=add_hidden(s,"morePubs")
    if page=="achievements":
        s=s.replace("<h1>Research achievements.</h1>","<h1>Research awards &amp; innovation achievements</h1>")
        s=section_heading(s,"awardList","Awards and recognitions")
        awards=sorted(d["Achievements"],key=year_order,reverse=True)
        fill("awardList",list_html(awards,lambda x:card_award(x).replace("<h2>","<h3>").replace("</h2>","</h3>")))
        fill("awardResult",str(len(awards))+" recorded recognitions");s=add_hidden(s,"moreAwards")
        if d["News"]:
            s=remove_hidden(s,"newsSection")
            fill("newsList",list_html(d["News"],lambda x:'<article class="award light-award">'+img_html(x.get("Image"),x["Headline"])+meta_html(x.get("Year"))+'<h3>'+E(x["Headline"])+'</h3><p>'+E(x.get("Description"))+'</p>'+link_html("Read more ↗",x.get("Link"),"doi")+'</article>'))
    if page=="members":
        s=s.replace("<h1>Group members &amp; ranks.</h1>","<h1>Research group members &amp; ranks</h1>")
        cards,count=rankings_html(d)
        fill("rankDirectory",cards);fill("rankMemberCount",count)
        if d["Supervision"]:
            s=remove_hidden(s,"supervisionSection")
            fill("supervisionList",list_html(d["Supervision"],lambda x:'<article>'+meta_html(x.get("Programme"),x.get("Year"),x.get("Status"))+'<h3>'+E(x["Student"])+'</h3><p>'+E(x.get("Research Title"))+'</p>'+link_html("Details ↗",x.get("Link"),"doi")+'</article>'))
    if page=="collaborations":
        s=s.replace("<h1>Global collaborations.</h1>","<h1>International research collaborations</h1>")
        affiliations=d["Collaborations"];countries=defaultdict(set);seen=set();rows=[]
        for x in sorted(affiliations,key=lambda x:normalize(x["Collaborator"])):
            name=country_name(x.get("Country"));key=(normalize(x["Collaborator"]),normalize(x["Institution"]),normalize(name))
            if name:countries[name].add(key[0])
            if key not in seen:seen.add(key);rows.append(x)
        fill("collaboratorCount",len({normalize(x["Collaborator"]) for x in affiliations}))
        fill("institutionCount",len({normalize(x["Institution"]) for x in affiliations}))
        fill("countryCount",len(countries));fill("collaborationList",list_html(rows,collaborator_html))
        fill("mapCountries",''.join(f'<span class="map-chip">{E(c)} · {len(n)}</span>' for c,n in sorted(countries.items())))
        s=s.replace("Loading world map…","World map loads when JavaScript is enabled. Country affiliations are listed below.")
    s=re.sub(r'(<img\b[^>]*\bclass="[^"]*nav-animated-logo[^"]*"[^>]*\bsrc=")assets/animated-logo(?:-seo|-nav)?\.(?:gif|webp)(?:\?[^"]*)?(")',lambda m:m.group(1)+("assets/animated-logo-nav.webp" if nav_animation else "assets/animated-logo-seo.webp" if animated else "assets/animated-logo.gif")+m.group(2),s)
    s=re.sub(r'(<img\b[^>]*\bclass="[^"]*home-animated-logo[^"]*"[^>]*\bsrc=")assets/animated-logo(?:-seo|-nav)?\.(?:gif|webp)(?:\?[^"]*)?(")',lambda m:m.group(1)+("assets/animated-logo-seo.webp" if animated else "assets/animated-logo.gif")+m.group(2),s)
    # Member-card category watermarks remain decorative; meaningful photographs
    # and award images have specific ALT. Brand logo ALT is set below.
    s=s.replace('alt="Animated Prof. MKA Research Group logo"','alt="Animated logo of the Prof. MKA Research Group"')
    s=s.replace('<noscript><p class="error">Please enable JavaScript to display the research records.</p></noscript>','<noscript><p class="seo-noscript">The published research records are available above. Enable JavaScript to use search, filters, theme switching and interactive maps.</p></noscript>')
    s=re.sub(r'<!-- seo-related -->.*?<!-- /seo-related -->','',s,flags=re.S)
    s=s.replace("</main>",'<!-- seo-related -->'+seo_related(page)+'<!-- /seo-related --></main>',1)
    return s
def apply_seo(d,deploy=False):
    site=ROOT/"site";animated=optimize_animated_logo(site);nav_animation=optimize_animated_logo(site,180,"animated-logo-nav.webp")
    optimize_static_assets(site)
    for page,(title,desc,label,kind) in PAGE_SEO.items():
        path=site/(page+".html");s=path.read_text(encoding="utf-8")
        s=re.sub(r'<!-- mka-seo-head -->.*?<!-- /mka-seo-head -->\s*','',s,flags=re.S)
        s=re.sub(r'<meta\s+name="description"\s+content="[^"]*"\s*/?>\s*','',s,flags=re.I)
        s=re.sub(r'<title>[^<]*</title>',f'<title>{E(title)}</title>',s,count=1)
        url=canonical(page);image=SITE_URL+("assets/portrait.webp" if page=="leader" else "assets/logo.webp")
        head=[f'<meta name="description" content="{E(desc)}">',f'<link rel="canonical" href="{E(url)}">',
              '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">',
              f'<meta property="og:type" content="{"profile" if page=="leader" else "website"}">',
              f'<meta property="og:site_name" content="{E(GROUP_NAME)}">',
              '<meta property="og:locale" content="en_MY">',
              f'<meta property="og:title" content="{E(title)}">',f'<meta property="og:description" content="{E(desc)}">',
              f'<meta property="og:url" content="{E(url)}">',f'<meta property="og:image" content="{E(image)}">',
              f'<meta property="og:image:alt" content="{E("Dr. Maythem Kamal Abbas Al-Adilee" if page=="leader" else GROUP_NAME+" logo")}">',
              '<meta name="twitter:card" content="summary_large_image">',f'<meta name="twitter:title" content="{E(title)}">',
              f'<meta name="twitter:description" content="{E(desc)}">',f'<meta name="twitter:image" content="{E(image)}">',
              f'<meta name="twitter:image:alt" content="{E("Dr. Maythem Kamal Abbas Al-Adilee" if page=="leader" else GROUP_NAME+" logo")}">',
              '<script type="application/ld+json">'+structured(page,d)+'</script>']
        if page=="index":head.append(f'<meta name="google-site-verification" content="{E(GOOGLE_VERIFICATION)}">')
        s=s.replace("</head>","\n<!-- mka-seo-head -->\n"+"\n".join(head)+"\n<!-- /mka-seo-head -->\n</head>",1)
        s=render_static(page,s,d,animated,nav_animation)
        # Declare stable project-relative icon URLs, including legacy browser fallback.
        s=re.sub(r'<link\b(?=[^>]*\brel="(?:icon|shortcut icon|apple-touch-icon|manifest)")[^>]*>\s*','',s,flags=re.I)
        icons='<link rel="icon" type="image/x-icon" href="favicon.ico">\n<link rel="icon" type="image/png" sizes="48x48" href="assets/favicon-48.png">\n<link rel="apple-touch-icon" sizes="180x180" href="assets/apple-touch-icon.png">\n<link rel="manifest" href="site.webmanifest">\n'
        s=s.replace("</head>",icons+"</head>",1)
        s=s.replace('<img src="assets/logo.webp" alt="">','<img src="assets/logo-footer.webp" alt="" width="96" height="96">')
        # Both logos have meaningful ALT as requested. An explicitly named home
        # link and aria-hidden footer image avoid repeated screen-reader branding.
        s=re.sub(r'(<img\b[^>]*\bclass="[^"]*nav-animated-logo[^"]*"[^>]*\balt=")[^"]*(")',lambda m:m.group(1)+"Animated Prof. MKA Research Group logo"+m.group(2),s)
        s=re.sub(r'(<a\b[^>]*\bclass="brand"[^>]*)(>)',lambda m:m.group(0) if 'aria-label=' in m.group(1) else m.group(1)+' aria-label="Prof. MKA Research Group home"'+m.group(2),s,count=1)
        s=re.sub(r'(<img\b[^>]*\bsrc="assets/logo-footer\.webp(?:\?[^"]*)?"[^>]*\balt=")[^"]*(")',lambda m:m.group(1)+"Prof. MKA Research Group logo"+m.group(2),s)
        s=re.sub(r'(<img\b[^>]*\bsrc="assets/logo-footer\.webp(?:\?[^"]*)?"[^>]*)(>)',lambda m:m.group(0) if 'aria-hidden=' in m.group(1) else m.group(1)+' aria-hidden="true"'+m.group(2),s)
        s=s.replace('src="assets/We Publish Never Perish.webp"','src="assets/motto-850.webp" loading="lazy" decoding="async"').replace('width="1600" height="533"','width="850" height="283"')
        s=re.sub(r'(<img\b[^>]*\bclass="[^"]*home-animated-logo[^"]*"[^>]*)(>)',lambda m:m.group(0) if 'width=' in m.group(1) else m.group(1)+' width="384" height="384" fetchpriority="high"'+m.group(2),s)
        if (site/"assets/logo-still.webp").is_file():
            # Use the same layout and normal animation, only selecting the still
            # image on devices explicitly requesting less motion.
            s=re.sub(r'<picture class="mka-logo-picture">\s*<source[^>]*>\s*(<img[^>]*>)\s*</picture>',r'\1',s)
            s=re.sub(r'<img\b[^>]*\bclass="[^"]*(?:nav|home)-animated-logo[^"]*"[^>]*>',lambda m:'<picture class="mka-logo-picture"><source media="(prefers-reduced-motion: reduce)" srcset="assets/logo-still.webp">'+m.group(0)+'</picture>',s)
        if deploy:s=s.replace('href="index.html"','href="./"')
        s=re.sub(r'(<(?:script|link)\b[^>]*(?:src|href)="(?:style\.css|main\.js|workbook\.js|data/records\.js))\?[^"]*(")',r'\1?v=seo-20261231\2',s)
        # Google verification is from this specific URL-prefix property's owner.
        path.write_text(s,encoding="utf-8")
    js_path=site/"main.js";js=js_path.read_text(encoding="utf-8")
    anchor='const mainTemplate=document.querySelector("main").cloneNode(true);'
    if 'mainTemplate.querySelectorAll("[data-seo-static]")' not in js and anchor in js:
        js=js.replace(anchor,anchor+'\n// Leave the crawlable HTML intact until data is ready, but clear generated placeholders from the clone.\nmainTemplate.querySelectorAll("[data-seo-static]").forEach(node=>node.replaceChildren());',1)
    # All records are initially accessible to readers and crawlers; the existing
    # search, year/scope/status filters remain fully functional for long lists.
    for limit in ("projectLimit","pubLimit","awardLimit"):
        js=re.sub(r'\b'+limit+r'=(?:6|8)(?!\d)',limit+'=Infinity',js)
    js=js.replace("e('h4','',x.Title);if(x.Description)", "e('h3','',x.Title);if(x.Description)")
    js=js.replace("c.append(e('h4','',x.Title));if(x.Description)", "c.append(e('h3','',x.Title));if(x.Description)")
    js=js.replace("c.append(e('h4','',x.Title),e('p','',x.Description))","c.append(e('h3','',x.Title),e('p','',x.Description))")
    js=js.replace("c.append(e('h4','',x.Student),e('p','',x['Research Title']))","c.append(e('h3','',x.Student),e('p','',x['Research Title']))")
    js=js.replace("photo.alt=m.Name;photo.loading='lazy';","photo.alt=m.Name+' — Prof. MKA Research Group member';photo.loading='lazy';photo.decoding='async';")
    js=js.replace("x.loading='lazy';parent.append(x)","x.loading='lazy';x.decoding='async';parent.append(x)")
    js=js.replace("const fallbackSources=['assets/animated-logo.png','assets/logo.webp'];","const fallbackSources=['assets/animated-logo.gif','assets/animated-logo.png','assets/logo.webp'].filter(path=>!logo.src.endsWith('/'+path));")
    js=js.replace("bar=e('aside','excel-notice')","bar=e('div','excel-notice')")
    if "bar.setAttribute('data-nosnippet','')" not in js:js=js.replace("bar.setAttribute('role','status');","bar.setAttribute('role','status');bar.setAttribute('data-nosnippet','');")
    js=js.replace("bar.hidden=mode==='live'&&document.body.dataset.page!=='members';","bar.hidden=(mode==='live'||mode==='published')&&document.body.dataset.page!=='members';")
    if "mode==='live'||mode==='loaded'||mode==='published'" not in js:js=js.replace("mode==='live'||mode==='loaded'","mode==='live'||mode==='loaded'||mode==='published'")
    js=js.replace("const message=mode==='live'?", "const message=mode==='published'?'Latest published Research_Group.xlsx snapshot — regenerated on each GitHub deployment.':mode==='live'?")
    # Keep all profile links in JavaScript-rendered pages, including local
    # preview and manually imported workbooks that predate the new fields.
    old_links=" addLink($(id),'LinkedIn profile ↗',profile['Professional Profile']);addLink($(id),'Google Scholar ↗',profile['Google Scholar']);addLink($(id),'ORCID ↗',profile.ORCID);"
    profile_config=json.dumps(ACADEMIC_PROFILES,ensure_ascii=False,separators=(",",":"))
    new_links=" for(const [key,label,url] of "+profile_config+")addLink($(id),label+' ↗',profile[key]||window.MKA_DATA?.Profile?.[key]||url);"
    if old_links in js:js=js.replace(old_links,new_links,1)
    else:js=re.sub(r" for\(const \[key,label,url\] of \[.*?\]\)addLink\(\$\(id\),label\+' ↗',profile\[key\]\|\|window\.MKA_DATA\?\.Profile\?\.\[key\]\|\|url\);",lambda m:new_links,js,count=1)
    if "publicationTitleLink" not in js:
        anchor="body.append(e('h3','',x.Title),e('p','citation',x.Citation));"
        replacement="""const publicationTitleLink=e('h3');const profilePath=x.ProfileURL||window.MKA_DATA?.Publications?.find(r=>String(r.Title||'').trim().toLowerCase()===String(x.Title||'').trim().toLowerCase()&&String(r.Year||'')===String(x.Year||''))?.ProfileURL;
if(typeof profilePath==='string'&&/^publication-[a-f0-9]{20}\\.html$/.test(profilePath)){const a=e('a','publication-title-link',x.Title);a.href=profilePath;publicationTitleLink.append(a);body.append(publicationTitleLink,e('p','citation',x.Citation));const view=e('a','publication-profile-link','View publication profile →');view.href=profilePath;view.setAttribute('aria-label','View publication profile: '+x.Title);body.append(view)}else{publicationTitleLink.textContent=x.Title;body.append(publicationTitleLink,e('p','citation',x.Citation));}"""
        if anchor not in js:raise ValueError("Publication renderer changed; cannot safely add profile links")
        js=js.replace(anchor,replacement,1)
    js_path.write_text(js,encoding="utf-8")
    wb=site/"workbook.js";w=wb.read_text(encoding="utf-8")
    if "mode:'published'" not in w:
        w=w.replace("async function loadCurrent(){","async function loadCurrent(){\n // GitHub Actions generates this public snapshot from the same Excel workbook at deployment.\n if(location.hostname==='drmaythem.github.io' && location.pathname.startsWith('/prof-mka-research-group/') && window.MKA_DATA)return {data:window.MKA_DATA,mode:'published'};",1)
    wb.write_text(w,encoding="utf-8")
    css=site/"style.css";c=css.read_text(encoding="utf-8")
    c=re.sub(r'/\* mka-seo-css \*/.*?/\* /mka-seo-css \*/\s*','',c,flags=re.S)
    c+='''\n/* mka-seo-css */
.seo-related{padding:20px 0 30px;border-top:1px solid var(--border);margin-top:20px}
.seo-related h2,.seo-section-heading{font-size:clamp(20px,2.1vw,26px);margin:0 0 12px}
.seo-related ul{display:flex;flex-wrap:wrap;gap:8px 22px;padding:0;list-style:none;margin:0}
.seo-related a{color:var(--accent);font-weight:700;text-decoration:underline;text-underline-offset:3px}
.seo-vision{color:#a9edf2!important;font-weight:750;font-size:clamp(18px,2.7vw,27px)!important;line-height:1.3;margin:12px 0 9px!important}
.seo-noscript{padding:10px 20px;color:var(--muted)}
.leader-body h2#leaderName{font-size:28px;line-height:1.25;margin:0 0 8px}
.project h3{margin:3px 0;font-size:16px;line-height:1.42}
.seo-section-heading{margin-top:18px;margin-bottom:12px}
.publication-title-link{color:var(--ink);text-decoration:none}
.publication-title-link:hover,.publication-title-link:focus-visible{color:var(--accent);text-decoration:underline;text-underline-offset:3px}
.publication-profile-link{display:inline-flex;align-items:center;gap:5px;color:var(--accent);font-size:13px;font-weight:750;text-decoration:underline;text-underline-offset:3px;margin-right:14px}
/* Improve small-text contrast without changing the theme or the logo art. */
body:not(.dark){--accent:#006b88}
.nav .brand .nav-animated-logo{animation:none;will-change:auto}
.home-visual{display:flex;align-items:center;justify-content:center;min-height:250px;padding:10px 22px}
.home-visual .home-animated-logo{width:min(100%,230px);height:auto;aspect-ratio:1;padding:0}
.footer-inner .brand img{width:40px;height:40px;margin-inline:9.5px}
@media(max-width:950px){.home-visual{min-height:210px}.home-visual .home-animated-logo{width:min(100%,190px)}}
@media(max-width:600px){.home-visual{min-height:190px}.home-visual .home-animated-logo{width:min(100%,170px)}}
.mka-logo-picture{display:contents}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
/* /mka-seo-css */\n'''
    css.write_text(c,encoding="utf-8")
    if deploy:minify_deploy_scripts(site)
    # Cache keys depend on the exact built files, including each new workbook.
    files=["style.css","main.js","workbook.js","collaboration-map.js","data/countries-110m.js","data/records.js","assets/animated-logo-seo.webp","assets/animated-logo-nav.webp","assets/logo-footer.webp","assets/motto-850.webp","assets/logo-still.webp"]
    cache={name:hashlib.sha256((site/name).read_bytes()).hexdigest()[:12] for name in files if (site/name).is_file()}
    for page in PAGE_SEO:
        path=site/(page+".html");content=path.read_text(encoding="utf-8")
        for name,version in cache.items():
            content=re.sub(r'((?:src|srcset|href)="'+re.escape(name)+r')(?:\?[^"]*)?(")',lambda m:m.group(1)+"?v="+version+m.group(2),content)
        if deploy:
            # Inline the modest shared CSS at its original cascade position:
            # no extra render-blocking network request or flash of unstyled content.
            style='<style id="mka-shared-css">'+c+'</style>'
            if 'id="mka-shared-css"' in content:
                content=re.sub(r'<style id="mka-shared-css">.*?</style>',lambda m:style,content,count=1,flags=re.S)
            else:
                content=re.sub(r'<link\b(?=[^>]*\brel="stylesheet")(?=[^>]*\bhref="style\.css(?:\?[^"]*)?")[^>]*>',lambda m:style,content,count=1,flags=re.I)
        path.write_text(content,encoding="utf-8")
    sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f"  <url><loc>{E(canonical(p))}</loc></url>\n" for p in PAGE_SEO)+'</urlset>\n'
    (site/"sitemap.xml").write_text(sitemap,encoding="utf-8")
    # GitHub project pages cannot set the github.io host-level robots.txt.
    # This file is still useful if the project is served at a custom-domain root.
    (site/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+SITE_URL+"sitemap.xml\n",encoding="utf-8")
    (site/".nojekyll").touch()
    print("SEO generated: 8 canonical pages, static content, structured data, sitemap and verification tag.")


def apply_discoverability(site):
    """Keep the public teaching section discoverable, shareable and navigable."""
    from html import escape, unescape
    from urllib.parse import unquote
    from xml.etree import ElementTree as ET
    from PIL import Image

    site = Path(site)
    sitemap = ET.parse(site / "sitemap.xml")
    namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    pages = [unquote(node.text.removeprefix(SITE_URL)) or "index.html"
             for node in sitemap.findall("s:url/s:loc", namespace)]
    related = {
        "index.html": [
            ("academic-excellence.html", "Academic Excellence: virtual labs and student learning materials"),
            ("concurrent-programming.html", "Java concurrent programming and multithreading virtual labs"),
            ("sitemap.xml", "XML sitemap of all public pages"),
        ],
        "leader.html": [
            ("academic-excellence.html", "Academic Excellence: teaching and learning resources"),
        ],
        "research.html": [
            ("concurrent-programming.html", "Interactive concurrent programming virtual labs"),
        ],
    }
    cache = {}
    for name in pages:
        path = site / name
        content = path.read_text(encoding="utf-8")
        additions = []
        prefix = "../" * (len(Path(name).parts) - 1)
        if 'property="og:locale"' not in content:
            additions.append('<meta property="og:locale" content="en_MY">')
        match = re.search(r'<meta property="og:image" content="([^"]+)">', content)
        if match:
            url = unescape(match.group(1))
            if url.startswith(SITE_URL):
                image = site / url.removeprefix(SITE_URL).split("?")[0]
                if image.is_file():
                    if image not in cache:
                        with Image.open(image) as im:
                            cache[image] = (im.width, im.height, Image.MIME.get(im.format))
                    width, height, mime = cache[image]
                    for prop, value in (("width", width), ("height", height), ("type", mime)):
                        if value and f'property="og:image:{prop}"' not in content:
                            additions.append(f'<meta property="og:image:{prop}" content="{value}">')
        if 'rel="manifest"' not in content:
            additions.append(f'<link rel="manifest" href="{prefix}site.webmanifest">')
        content = re.sub(r'<link rel="apple-touch-icon"(?![^>]*\bsizes=)([^>]*?)>',
                         r'<link rel="apple-touch-icon" sizes="180x180"\1>', content)
        if additions:
            content = content.replace("</head>", "\n" + "\n".join(additions) + "\n</head>", 1)
        if name in related:
            def update_related(match):
                nav = match.group(0)
                links = "".join(
                    f'<li><a href="{escape(href)}">{escape(label)}</a></li>'
                    for href, label in related[name] if (href in pages or href == "sitemap.xml") and f'href="{href}"' not in nav
                )
                return nav.replace("</ul>", links + "</ul>", 1)
            content = re.sub(r'<nav\b[^>]*aria-label="Related research pages"[^>]*>.*?</nav>',
                             update_related, content, count=1, flags=re.S)
        if 'data-page="academic-excellence"' in content:
            content = content.replace('<main class="ae-main">', '<main class="ae-main" id="main">', 1)
            if 'class="skip" href="#main"' not in content:
                content = re.sub(r'(<body\b[^>]*>)', r'\1<a class="skip" href="#main">Skip to content</a>',
                                 content, count=1)
        path.write_text(content, encoding="utf-8")
    print(f"Discoverability improved: {len(pages)} canonical pages, contextual and sequential links, social metadata and icons.")


# Topic-specific metadata for canonical public pages. Titles are written for
# readers, not as a list of keywords. All editable workbook and lab files remain
# authoritative; this pass only enhances the generated website.
KEYWORD_PAGES = {
    "index.html": (
        "Prof. MKA Research Group | AI Research in Malaysia",
        "Explore Prof. MKA Research Group, led by Dr. Maythem Kamal Abbas Al-Adilee at APU, Malaysia: AI research, publications, student mentorship and virtual labs.",
    ),
    "leader.html": (
        "Maythem Kamal Abbas Al-Adilee | APU | Prof. MKA",
        "Meet Dr. Maythem Kamal Abbas Al-Adilee (Maythem K. Abbas), Assistant Professor at Asia Pacific University (APU). Explore his research, publications and profiles.",
    ),
    "research.html": (
        "Artificial Intelligence & Machine Learning Research | Prof. MKA",
        "Explore AI, machine learning, data analytics, IoT and applied computing research projects and grants from Prof. MKA Research Group in Malaysia.",
    ),
    "publications.html": (
        "Maythem K. Abbas Publications | Prof. MKA Research Group",
        "Browse the academic publications of Dr. Maythem K. Abbas Al-Adilee and Prof. MKA Research Group, including AI, machine learning, IoT and computing research.",
    ),
    "achievements.html": (
        "Research Awards & Innovation | Prof. MKA Research Group",
        "Explore academic research awards, innovation competition medals, special awards and student achievements recorded by Prof. MKA Research Group.",
    ),
    "members.html": (
        "Research Group Members & Ranks | Prof. MKA Research Group",
        "Meet the researchers and student innovators of Prof. MKA Research Group. Explore member profiles, research interests and recognition categories.",
    ),
    "collaborations.html": (
        "International Research Collaborations | Prof. MKA Research Group",
        "Discover the international academic collaborators of Prof. MKA Research Group. Explore partner institutions, researcher profiles and the world map.",
    ),
    "contact.html": (
        "Contact Dr. Maythem Abbas | Prof. MKA Research Group",
        "Contact Dr. Maythem Kamal Abbas Al-Adilee at APU, Malaysia, to discuss academic research collaboration, student research and innovation.",
    ),
    "academic-excellence.html": (
        "Computer Science Virtual Labs | Prof. MKA Academic Excellence",
        "Explore free interactive computer science virtual labs and study materials by Prof. MKA Research Group, including Java concurrent programming.",
    ),
    "concurrent-programming.html": (
        "Java Concurrent Programming Virtual Labs | Prof. MKA",
        "Practice Java concurrency with interactive simulations of multithreading, thread join, thread states, synchronization, wait and notify, locks and semaphores.",
    ),
}
# Known CCP learning objectives, also displayed as accessible module card text.
KEYWORD_LABS = {
    "01-multithreading.html": (
        "Java Multithreading Virtual Lab",
        "Explore Java multithreading with an interactive simulation of worker threads, shared task queues and CPU cores.",
    ),
    "02-thread-join.html": (
        "Java Thread Join Virtual Lab",
        "Practice Java Thread.join() in an interactive simulation and discover how a main thread waits for worker threads to finish.",
    ),
    "03-java-thread-states.html": (
        "Java Thread States & Lifecycle Virtual Lab",
        "Explore the Java thread lifecycle through interactive experiments: NEW, RUNNABLE, RUNNING, WAITING, TIMED_WAITING, BLOCKED and TERMINATED.",
    ),
    "03-synchronization-race-condition-deadlock.html": (
        "Java Synchronization, Race Conditions & Deadlock Lab",
        "Investigate Java race conditions, thread synchronization and deadlock in four interactive scenarios using shared data and locks.",
    ),
    "04-wait-notify.html": (
        "Java Wait and Notify Virtual Lab",
        "Learn Java wait() and notify() through four interactive robot scenarios demonstrating thread coordination and monitor-based communication.",
    ),
    "05-read-write-locks.html": (
        "Java Read-Write Lock Virtual Lab",
        "Experiment with Java read-write locks in four interactive scenarios and learn when readers can share access and writers require exclusive access.",
    ),
    "06-semaphore.html": (
        "Java Semaphore Virtual Lab",
        "Learn Java semaphores in four interactive scenarios: acquire and release permits to coordinate threads and manage limited shared resources.",
    ),
}

def apply_keyword_targeting(site):
    """Give every canonical page a clear search topic without editing its assets or controls."""
    from html import unescape
    from urllib.parse import unquote
    from xml.etree import ElementTree as ET
    site = Path(site)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [n.text for n in ET.parse(site / "sitemap.xml").findall("s:url/s:loc", ns)]
    for url in urls:
        name = unquote(url.removeprefix(SITE_URL)) or "index.html"
        path = site / name
        source = path.read_text(encoding="utf-8")
        head, sep, body = source.partition("</head>")
        if not sep:
            raise ValueError(f"Missing HTML head in {name}")
        old_title = re.search(r"<title>(.*?)</title>", head, re.S)
        old_desc = re.search(r'<meta name="description" content="([^"]*)">', head)
        title, desc = KEYWORD_PAGES.get(name, (
            unescape(old_title.group(1)) if old_title else "",
            unescape(old_desc.group(1)) if old_desc else "",
        ))
        resource_name = None
        if name.startswith("labs/ccp/") and path.name in KEYWORD_LABS:
            resource_name, desc = KEYWORD_LABS[path.name]
            title = resource_name + " | Prof. MKA"
        elif name.startswith("labs/"):
            # For newly uploaded labs use their own accurate title and description.
            # Avoid duplicated "virtual lab" wording when the source already has it.
            topic = title.split(" | ", 1)[0].strip()
            resource_name = topic if re.search(r"\b(lab|simulator|simulation|studio)\b", topic, re.I) else topic + " Virtual Lab"
            title = resource_name + " | Prof. MKA"
        elif name.startswith("module-"):
            topic = title.split(" | ", 1)[0].strip()
            title = topic + " | Virtual Labs | Prof. MKA"
        head = re.sub(r"<title>.*?</title>", lambda _: f"<title>{E(title)}</title>", head, count=1, flags=re.S)
        for attr, value in (("name=\"description\"", desc), ("property=\"og:title\"", title),
                            ("property=\"og:description\"", desc), ("name=\"twitter:title\"", title),
                            ("name=\"twitter:description\"", desc)):
            head = re.sub(r'(<meta ' + attr + r' content=")[^"]*(")', lambda m: m[1] + E(value) + m[2], head, count=1)
        def refresh_schema(match):
            graph = json.loads(match[2])
            for node in graph.get("@graph", []):
                identity = node.get("@id")
                if identity == url + "#webpage":
                    node.update(name=title, description=desc)
                elif identity == url + "#lab" and resource_name:
                    node.update(name=resource_name, description=desc)
                elif identity == url + "#course":
                    node["description"] = desc
                elif identity == SITE_URL + "concurrent-programming.html#course":
                    node["description"] = KEYWORD_PAGES["concurrent-programming.html"][1]
                if node.get("@type") == "Course":
                    for part in node.get("hasPart", []):
                        target = unquote(part.get("url", "").removeprefix(SITE_URL))
                        if target.startswith("labs/ccp/") and Path(target).name in KEYWORD_LABS:
                            part["name"] = KEYWORD_LABS[Path(target).name][0]
            serialized = json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            return match[1] + serialized + match[3]
        head = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', refresh_schema, head, flags=re.S)
        if name == "index.html":
            body = body.replace("<h1>Prof. MKA<br><span>Research Group</span></h1>", "<h1>Prof. MKA <br><span>Research Group</span></h1>", 1)
        elif name == "research.html":
            body = body.replace("<h1>AI, computing &amp; interdisciplinary research</h1>", "<h1>Artificial intelligence &amp; computing research</h1>", 1)
        elif name == "publications.html":
            body = body.replace("<h1>Research publications</h1>", "<h1>Maythem K. Abbas &amp; group publications</h1>", 1)
        elif name == "leader.html":
            # Use the known alternate publication name and institutional context
            # in visible copy and retain the original CV-derived biography.
            body = body.replace("<h1>Dr. Maythem Kamal Abbas Al-Adilee</h1>",
                "<h1>Dr. Maythem Kamal Abbas Al-Adilee</h1><p>Also published as Maythem K. Abbas · Asia Pacific University of Technology and Innovation (APU)</p>", 1)
        elif name == "academic-excellence.html":
            body = body.replace("<h1>Academic Excellence</h1>", "<h1>Academic Excellence: Virtual Labs</h1>", 1)
            body = body.replace("Explore interactive virtual labs and useful study materials from Prof. MKA Research Group. Build practical skills, strengthen your understanding and excel in your modules.",
                "Explore free interactive computer science virtual labs and study materials from Prof. MKA Research Group. Practice Java concurrent programming and build practical skills.", 1)
        elif name == "concurrent-programming.html":
            body = body.replace("<h1>Concurrent Programming (CCP)</h1>", "<h1>Concurrent Programming (CCP): Java Virtual Labs</h1>", 1)
            body = re.sub(r'(<h1>Concurrent Programming \(CCP\): Java Virtual Labs</h1><p>).*?(</p>)',
                lambda m: m[1] + E(desc) + m[2], body, count=1, flags=re.S)
            def update_card(m):
                item = KEYWORD_LABS.get(Path(unquote(m[1])).name)
                if not item:
                    return m[0]
                return re.sub(r"<h3>.*?</h3><p>.*?</p>", lambda _: "<h3>" + E(item[0]) + "</h3><p>" + E(item[1]) + "</p>", m[0], count=1, flags=re.S)
            body = re.sub(r'<a class="ae-card" href="(labs/ccp/[^"]+)">.*?</a>', update_card, body, flags=re.S)
        elif name == "labs/ccp/01-multithreading.html":
            body = body.replace("<h1>Multithreading Virtual Lab</h1>", "<h1>Java Multithreading Virtual Lab</h1>", 1)
        elif name == "labs/ccp/02-thread-join.html":
            body = body.replace("<h1>Thread JOIN — Virtual Lab</h1>", "<h1>Java Thread Join — Virtual Lab</h1>", 1)
        path.write_text(head + sep + body, encoding="utf-8")
    print(f"Search topic targeting: {len(urls)} canonical pages with aligned titles, descriptions and structured data.")


# Google Analytics 4 is enabled only on the published project, with advertising
# features disabled. The same installer is applied to every page in the sitemap,
# including automatically discovered future modules and lab files.
ANALYTICS_ID = "G-GRYSCB3205"
ANALYTICS_CODE = r"""<script id="mka-google-analytics">
(function(){
  "use strict";
  const id="__MKA_MEASUREMENT_ID__", project="/prof-mka-research-group/";
  if(location.protocol!=="https:" || location.hostname!=="drmaythem.github.io" || !location.pathname.startsWith(project))return;
  window.dataLayer=window.dataLayer||[];
  function gtag(){window.dataLayer.push(arguments);}
  window.gtag=window.gtag||gtag;
  window.gtag("consent","default",{ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"});
  window.gtag("js",new Date());
  window.gtag("config",id,{
    allow_google_signals:false,
    allow_ad_personalization_signals:false,
    cookie_prefix:"mka",
    cookie_path:project,
    cookie_domain:"none",
    cookie_flags:"SameSite=Lax;Secure"
  });
  const script=document.createElement("script");
  script.async=true;
  script.src="https://www.googletagmanager.com/gtag/js?id="+encodeURIComponent(id);
  document.head.appendChild(script);
})();
</script>"""

def apply_google_analytics(site):
    """Install the Analytics tag in every canonical generated HTML document."""
    from urllib.parse import unquote
    from xml.etree import ElementTree as ET
    site=Path(site)
    ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls=[n.text for n in ET.parse(site/"sitemap.xml").findall("s:url/s:loc",ns)]
    code=ANALYTICS_CODE.replace("__MKA_MEASUREMENT_ID__",ANALYTICS_ID)
    for url in urls:
        name=unquote(url.removeprefix(SITE_URL)) or "index.html"
        path=site/name
        source=path.read_text(encoding="utf-8")
        source=re.sub(r"<!-- mka-analytics -->.*?<!-- /mka-analytics -->\s*","",source,flags=re.S)
        source,count=re.subn(r"<head\b[^>]*>",lambda m:m[0]+"\n<!-- mka-analytics -->\n"+code+"\n<!-- /mka-analytics -->\n",source,count=1,flags=re.I)
        if count!=1:raise ValueError(f"Missing head for analytics: {name}")
        path.write_text(source,encoding="utf-8")
    print(f"Google Analytics installed on {len(urls)} canonical pages.")


# Research publication profiles. One shared renderer produces crawlable pages
# from the public Publications worksheet; no publisher abstracts or PDFs are fetched.
def profile_doi(record):
    doi = fmt(record.get("DOI"))
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.I)
    return doi if re.fullmatch(r"10\.\d{4,9}/\S+", doi, re.I) else ""


def assign_publication_profiles(records):
    # Prefer DOI identity (stable when title/citation/year formatting changes).
    # For records without a valid DOI use bibliographic identity, not row index.
    doi_titles = defaultdict(set)
    for x in records:
        doi = profile_doi(x).casefold()
        if doi:
            doi_titles[doi].add(normalize(x.get("Title")))
    for x in records:
        doi = profile_doi(x).casefold()
        ambiguous = bool(doi and len(doi_titles[doi]) > 1)
        if doi and not ambiguous:
            identity = "doi:" + doi
        else:
            identity = "record:" + "|".join(normalize(x.get(k)) for k in ("Title", "Year", "Type"))
        x["ProfileURL"] = "publication-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20] + ".html"
        if ambiguous:
            x["ProfileDOIAmbiguous"] = True


def citation_parts(record):
    """Display citation excerpts, without inventing author or venue fields."""
    citation, title = fmt(record.get("Citation")), fmt(record.get("Title"))
    authors, venue = fmt(record.get("Authors")), fmt(record.get("Venue"))
    position = re.search(re.escape(title), citation, flags=re.I) if title else None
    if position:
        prefix = citation[:position.start()].strip(' \t,;"“”‘’')
        prefix = re.sub(r"\s*(?:\(\s*(?:19|20)\d{2}[^)]*\)|(?:19|20)\d{2})[.,]?\s*$", "", prefix).strip(' \t,;"“”‘’')
        suffix = citation[position.end():].strip(' \t,;."“”‘’')
        if not authors:
            authors = prefix
        if not venue:
            venue = suffix
    return authors, venue


def profile_summary(record):
    # Only an explicitly supplied public, original research summary is shown.
    # Do not infer a summary from title, fetch abstracts, or host full text.
    return fmt(record.get("Research Summary"))


def publication_profile_description(record):
    title, year = fmt(record.get("Title")), fmt(record.get("Year"))
    lead = "Publication profile" + (" (" + year + ")" if year else "") + ": "
    tail = " — Prof. MKA Research Group."
    text = lead + title + tail
    if len(text) > 160:
        text = lead + title[:max(24, 160-len(lead)-len(tail)-1)].rstrip() + "…" + tail
    return text


def profile_schema(record, d, title, desc, url):
    website = {"@type":"WebSite", "@id":SITE_URL+"#website", "url":SITE_URL, "name":GROUP_NAME, "inLanguage":"en", "publisher":{"@id":SITE_URL+"#research-group"}}
    page = {"@type":"WebPage", "@id":url+"#webpage", "url":url, "name":title, "description":desc, "inLanguage":"en", "isPartOf":{"@id":website["@id"]}, "about":{"@id":url+"#publication"}, "breadcrumb":{"@id":url+"#breadcrumb"}}
    article = {"@type":"ScholarlyArticle", "@id":url+"#publication", "name":fmt(record["Title"]), "headline":fmt(record["Title"])}
    for schema_prop, field in (("citation", "Citation"), ("genre", "Type")):
        if fmt(record.get(field)):
            article[schema_prop] = fmt(record[field])
    if record.get("Year"):
        article["datePublished"] = str(record["Year"])
    if profile_summary(record):
        article["description"] = profile_summary(record)
    doi = "" if record.get("ProfileDOIAmbiguous") else profile_doi(record)
    if doi:
        article["identifier"] = {"@type":"PropertyValue", "propertyID":"DOI", "value":doi}
        article["url"] = "https://doi.org/" + quote(doi, safe="/():;._-")
    elif valid_url(record.get("Publisher URL")):
        article["url"] = valid_url(record["Publisher URL"])
    crumb = {"@type":"BreadcrumbList", "@id":url+"#breadcrumb", "itemListElement":[
        {"@type":"ListItem", "position":i, "name":name, "item":href}
        for i,(name,href) in enumerate((("Home",SITE_URL),("Publications",SITE_URL+"publications.html"),(fmt(record["Title"]),url)),1)]}
    return json.dumps({"@context":"https://schema.org", "@graph":[website,group_schema(d),person_schema(d["Profile"]),page,article,crumb]}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


PUBLICATION_PROFILE_CSS = r"""
/* Publication profile: inherits the exact site theme and shared navigation. */
.publication-crumb{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:13px;color:var(--muted);margin:0 0 25px}
.publication-crumb a,.publication-back{color:var(--accent);font-weight:700;text-decoration:underline;text-underline-offset:3px}
.publication-profile .heading h1{font-size:clamp(28px,4.3vw,49px);line-height:1.17;overflow-wrap:anywhere;max-width:24ch}
.publication-profile .heading{margin-bottom:22px}
.publication-profile .meta{flex-wrap:wrap;gap:7px 12px}
.publication-profile-grid{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(235px,.9fr);gap:18px;align-items:start}
.publication-profile-card{background:var(--panel);border:1px solid var(--border);border-radius:16px;padding:clamp(18px,3vw,28px);min-width:0;overflow-wrap:anywhere}
.publication-profile-card h2{font-size:clamp(18px,2.1vw,23px);margin:0 0 16px;line-height:1.25}
.publication-profile-card dl{margin:0;display:grid;gap:0}
.publication-profile-card dl>div{padding:12px 0;border-top:1px solid var(--border)}
.publication-profile-card dt{font-size:12px;color:var(--muted);font-weight:750;margin-bottom:5px;text-transform:uppercase;letter-spacing:.04em}
.publication-profile-card dd{margin:0;font-size:15px;line-height:1.55}
.publication-profile-card p{line-height:1.6;margin:8px 0 0;color:var(--ink)}
.publication-profile-card .muted{color:var(--muted);font-size:13px}
.publication-profile-card .button{display:inline-flex;max-width:100%;white-space:normal;align-items:center;margin:8px 0 4px}
.publication-profile-card.wide{grid-column:1/-1}
.publication-profile-card .citation{color:var(--ink);font-size:15px;line-height:1.65;white-space:pre-wrap}
.publication-profile-actions{display:flex;flex-wrap:wrap;align-items:center;gap:14px;margin-top:25px}
.publication-profile .note{margin-top:18px;font-size:13px;color:var(--muted)}
@media(max-width:780px){.publication-profile-grid{grid-template-columns:1fr}.publication-profile .heading h1{max-width:none}}
"""


def publication_profile_body(record):
    authors, venue = citation_parts(record)
    rows = (("Authors (as cited)", authors), ("Publication year", record.get("Year")),
            ("Publication type", record.get("Type")), ("Venue and bibliographic details", venue),
            ("Indexing (recorded)", record.get("Indexing")), ("Research role / scope", record.get("Scope")),
            ("Affiliations", record.get("Affiliations")), ("License", record.get("License")), ("Keywords", record.get("Keywords")))
    details = "".join(f'<div><dt>{E(label)}</dt><dd>{E(value)}</dd></div>' for label,value in rows if fmt(value))
    doi = "" if record.get("ProfileDOIAmbiguous") else profile_doi(record)
    official = ("https://doi.org/"+quote(doi, safe="/():;._-")) if doi else valid_url(record.get("Publisher URL"))
    action = link_html("View official publication ↗", official, "button primary") if official else '<p class="muted">No verified DOI or publisher link is recorded for this publication.</p>'
    if doi:
        action += '<p class="muted">DOI: '+E(doi)+'</p>'
    if record.get("ProfileDOIAmbiguous"):
        action += '<p class="muted">The recorded DOI is shared by different titles; verify the DOI before linking.</p>'
    summary = profile_summary(record)
    summary_html = '<article class="publication-profile-card wide"><h2>Research overview</h2><p>'+E(summary)+'</p></article>' if summary else ""
    cite_html = '<article class="publication-profile-card wide"><h2>Full bibliographic citation</h2><p class="citation">'+E(record.get("Citation"))+'</p></article>' if fmt(record.get("Citation")) else ""
    note_html = '<p class="note">'+E(record.get("Note"))+'</p>' if fmt(record.get("Note")) else ""
    return ('<main id="main"><section class="section shell publication-profile">'
        '<nav class="publication-crumb" aria-label="Breadcrumb"><a href="./">Home</a><span aria-hidden="true">/</span><a href="publications.html">Publications</a><span aria-hidden="true">/</span><span aria-current="page">Publication profile</span></nav>'
        '<div class="heading"><p class="kicker">Research publication</p><h1>'+E(record["Title"])+'</h1>'+meta_html("Published",record.get("Type"),record.get("Year"),record.get("Indexing"))+'</div>'
        '<div class="publication-profile-grid"><article class="publication-profile-card"><h2>Publication details</h2><dl>'+details+'</dl>'+note_html+'</article>'
        '<aside class="publication-profile-card"><h2>Official publication</h2>'+action+'<p class="muted">Full text remains on the official publisher’s website, subject to its access and copyright terms.</p></aside>'
        +summary_html+cite_html+'</div>'
        '<div class="publication-profile-actions"><a class="publication-back" href="publications.html">← Back to all publications</a><a class="publication-back" href="research.html">Explore research areas</a></div>'
        '</section></main>')


PROFILE_NAV_SCRIPT = r"""<script id="mka-publication-navigation">
(function(){
  const theme=document.getElementById('theme');
  if(theme)theme.addEventListener('click',()=>{
    const dark=document.body.classList.toggle('dark');
    theme.setAttribute('aria-label',dark?'Switch to light mode':'Switch to dark mode');
    try{localStorage.setItem('mka-theme',dark?'dark':'light')}catch(e){}
  });
  const toggle=document.getElementById('navToggle'), nav=document.getElementById('navigation');
  if(toggle&&nav){toggle.addEventListener('click',()=>toggle.setAttribute('aria-expanded',String(nav.classList.toggle('open'))));
    for(const a of nav.querySelectorAll('a'))a.addEventListener('click',()=>{nav.classList.remove('open');toggle.setAttribute('aria-expanded','false')});}
  for(const logo of document.querySelectorAll('.nav-animated-logo')){
    const sources=['assets/animated-logo.gif','assets/animated-logo.png','assets/logo.webp'];let i=0;
    const fallback=()=>{if(i<sources.length)logo.src=sources[i++]};logo.addEventListener('error',fallback);if(logo.complete&&!logo.naturalWidth)fallback();
  }
  const year=document.getElementById('currentYear');if(year)year.textContent=new Date().getFullYear();
})();
</script>"""


def apply_publication_profiles(site, d):
    """Generate from the built Publications shell, preserving nav, theme and logo."""
    site=Path(site)
    # Only remove files previously generated by this feature, never arbitrary pages.
    for old in site.glob("publication-*.html"):
        if re.fullmatch(r"publication-[a-f0-9]{20}\.html",old.name) and '<!-- mka-generated-publication-profile -->' in old.read_text(encoding="utf-8"):
            old.unlink()
    base=(site/"publications.html").read_text(encoding="utf-8")
    # The shared shell has the live stylesheet, navigation and early shared-theme
    # hook. Each static profile needs no workbook reader or full record snapshot.
    base=re.sub(r'<script\b[^>]*\bsrc="(?:data/records\.js|workbook\.js|main\.js)(?:\?[^"\n]*)?"[^>]*>\s*</script>',"",base,flags=re.I)
    base=base.replace('<body data-page="publications">','<body data-page="publication-profile"><!-- mka-generated-publication-profile -->',1)
    base=base.replace('href="publications.html" class="active" aria-current="page"','href="publications.html" class="active"',1)
    base=re.sub(r'<noscript>.*?</noscript>', '<noscript><p class="seo-noscript">Publication information and links remain available without JavaScript.</p></noscript>',base,flags=re.S)
    base=base.replace('</body>',PROFILE_NAV_SCRIPT+'</body>',1)
    base=base.replace('</head>','<style id="mka-publication-profile">'+PUBLICATION_PROFILE_CSS+'</style>\n</head>',1)
    # A duplicate citation for the same actual publication links to the same profile.
    # Distinct records with duplicate DOI are separated by their own title identity.
    paths=[]
    for record in d["Publications"]:
        path=record["ProfileURL"]
        if path in paths:
            continue
        url=SITE_URL+path
        title=fmt(record["Title"])+(f" ({record['Year']})" if record.get("Year") else "")+" | Prof. MKA Research Group"
        desc=publication_profile_description(record)
        s=re.sub(r'<title>.*?</title>',lambda _: '<title>'+E(title)+'</title>',base,count=1,flags=re.S)
        for attr,value in (("name=\"description\"",desc),("property=\"og:type\"","website"),("property=\"og:title\"",title),("property=\"og:description\"",desc),("property=\"og:url\"",url),("name=\"twitter:title\"",title),("name=\"twitter:description\"",desc)):
            s=re.sub(r'(<meta '+attr+r' content=")[^"]*(")',lambda m:m[1]+E(value)+m[2],s,count=1)
        s=re.sub(r'(<link rel="canonical" href=")[^"]*(")',lambda m:m[1]+E(url)+m[2],s,count=1)
        s=re.sub(r'(<script type="application/ld\+json">).*?(</script>)',lambda m:m[1]+profile_schema(record,d,title,desc,url)+m[2],s,count=1,flags=re.S)
        s, count = re.subn(r'<main\b[^>]*>.*?</main>',lambda _:publication_profile_body(record),s,count=1,flags=re.S)
        if count!=1:raise ValueError("Publication template missing main section")
        (site/path).write_text(s,encoding="utf-8")
        paths.append(path)
    sitemap=site/"sitemap.xml"
    existing=sitemap.read_text(encoding="utf-8")
    entries="".join(f"  <url><loc>{E(SITE_URL+path)}</loc></url>\n" for path in paths if "<loc>"+E(SITE_URL+path)+"</loc>" not in existing)
    sitemap.write_text(existing.replace("</urlset>",entries+"</urlset>"),encoding="utf-8")
    print(f"Publication profiles: {len(paths)} public records generated from Publications worksheet.")



def main():
    ap=argparse.ArgumentParser();ap.add_argument('--deploy',action='store_true');args=ap.parse_args()
    # Keep editable site/Labs and generated site/labs separate on every OS.
    # The Pages workflow runs the same builder inside its isolated staging root.
    if ROOT.name != ".pages-build" and (ROOT / "site" / "Labs").is_dir():
        import subprocess
        import sys
        stage = ROOT / ".pages-build"
        if stage.exists():
            shutil.rmtree(stage)
        stage.mkdir()
        shutil.copytree(ROOT / "scripts", stage / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "data", stage / "data")
        shutil.copytree(
            ROOT / "site", stage / "site",
            ignore=lambda directory, names: set(names) & {"Labs", "labs"}
            if Path(directory) == ROOT / "site" else set(),
        )
        shutil.copytree(ROOT / "site" / "Labs", stage / "Labs")
        subprocess.run(
            [sys.executable, str(stage / "scripts" / "build_data.py")]
            + (["--deploy"] if args.deploy else []),
            check=True,
        )
        print("Website built in", stage / "site")
        return
    book=load_workbook(SOURCE,read_only=True,data_only=True)
    result=transform({sheet:[list(r) for r in book[sheet].values] for sheet in book.sheetnames});book.close()
    enrich_academic_profile(result["Profile"])
    assign_publication_profiles(result["Publications"])
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(result,ensure_ascii=False,**({"separators":(",",":")} if args.deploy else {"indent":2})).replace("\u2028","\\u2028").replace("\u2029","\\u2029")
    TARGET.write_text("window.MKA_DATA = "+payload+";\n",encoding="utf-8")
    if args.deploy:
        shutil.copyfile(SOURCE,TARGET.parent/"Research_Group.xlsx")
    apply_seo(result,args.deploy)
    from academic_excellence import apply_academic_excellence
    apply_academic_excellence(ROOT/"site", deploy=args.deploy)
    apply_publication_profiles(ROOT/"site", result)
    apply_discoverability(ROOT/"site")
    apply_keyword_targeting(ROOT/"site")
    apply_google_analytics(ROOT/"site")
    print("Generated:",{k:len(v) for k,v in result.items()})
if __name__=="__main__":main()
