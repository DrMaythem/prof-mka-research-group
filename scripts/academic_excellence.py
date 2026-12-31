"""Build Academic Excellence from the editable Labs/<module>/ tree."""
from pathlib import Path
import html
import json
import re
from PIL import Image, ImageSequence

BASE = "https://drmaythem.github.io/prof-mka-research-group/"
GROUP = "Prof. MKA Research Group"
ACADEMIC = "academic-excellence.html"
CCP = "concurrent-programming.html"
def e(value): return html.escape(str(value), quote=True)
def schema(path, title, desc, kind, crumbs, entities):
    org = {"@type":"Organization","@id":BASE+"#research-group","name":GROUP,"url":BASE,"logo":BASE+"assets/logo.webp"}
    website = {"@type":"WebSite","@id":BASE+"#website","url":BASE,"name":GROUP,"inLanguage":"en","publisher":{"@id":org["@id"]}}
    page = {"@type":kind,"@id":BASE+path+"#webpage","name":title,"description":desc,"url":BASE+path,"inLanguage":"en","isPartOf":{"@id":website["@id"]},"publisher":{"@id":org["@id"]},"breadcrumb":{"@id":BASE+path+"#breadcrumbs"}}
    breadcrumb = {"@type":"BreadcrumbList","@id":BASE+path+"#breadcrumbs","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":BASE+p} for i,(n,p) in enumerate(crumbs)]}
    if entities: page["mainEntity"]={"@id":entities[0]["@id"]}
    return json.dumps({"@context":"https://schema.org","@graph":[org,website,page,breadcrumb,*entities]},ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
def head_tags(path,title,desc,data,relative=""):
    url=BASE+path
    return f"""<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{GROUP}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}assets/logo.webp"><meta property="og:image:alt" content="Prof. MKA Research Group logo">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{BASE}assets/logo.webp"><meta name="twitter:image:alt" content="Prof. MKA Research Group logo">
<link rel="icon" type="image/x-icon" href="{relative}favicon.ico"><link rel="icon" type="image/png" sizes="48x48" href="{relative}assets/favicon-48.png"><link rel="apple-touch-icon" href="{relative}assets/apple-touch-icon.png">
<script type="application/ld+json">{data}</script>"""
NAV_CSS = """
/* Academic Excellence navigation */
.nav nav{gap:11px}.nav nav a{font-size:12px}
@media(max-width:1160px){.nav .menu{display:block;margin-left:auto}.nav nav{display:none;position:absolute;top:78px;left:0;right:0;background:var(--header);padding:12px 22px;border-bottom:1px solid var(--border);flex-direction:column;align-items:stretch;gap:5px;max-height:calc(100dvh - 78px);overflow:auto}.nav nav.open{display:flex}.nav nav a{font-size:15px}}
@media(max-width:850px){.nav nav{top:64px;max-height:calc(100dvh - 64px)}}
"""
PAGE_CSS = """
.ae-main{min-height:65vh}.ae-hero{padding:55px 0 46px;background:linear-gradient(125deg,#0c263f,#174b69);color:#fff}
.ae-hero h1{font-size:clamp(32px,5vw,56px);letter-spacing:-.035em;line-height:1.1;margin:14px 0 16px;color:#fff}
.ae-hero p{max-width:740px;color:#d8e9f4;line-height:1.7;font-size:17px;margin:0}
.ae-crumb{display:flex;flex-wrap:wrap;gap:8px;align-items:center;color:#c5e8f2;font-size:13px}.ae-crumb a{color:#d6f4ff;text-decoration:underline;text-underline-offset:3px}
.ae-section{padding:44px 0}.ae-section h2{font-size:clamp(24px,3vw,32px);margin:0 0 18px}
.ae-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.ae-card{min-width:0;display:flex;flex-direction:column;gap:12px;padding:24px;border:1px solid var(--border);border-radius:17px;background:var(--card,var(--panel,var(--bg)));box-shadow:0 10px 25px #0b29480a;text-decoration:none;color:inherit;transition:transform .18s,box-shadow .18s,border-color .18s}
.ae-card:hover{transform:translateY(-3px);border-color:var(--accent);box-shadow:0 12px 26px #0b29481c}.ae-card:focus-visible,.ae-material a:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.ae-card h3{font-size:20px;line-height:1.32;margin:0;color:inherit}.ae-card p{font-size:14px;line-height:1.65;margin:0;color:var(--muted)}
.ae-card .ae-action{font-weight:700;color:var(--accent);margin-top:auto;padding-top:8px;font-size:14px}
.ae-card .ae-label{font-size:12px;font-weight:680;text-transform:uppercase;letter-spacing:.07em;color:var(--accent)}
.ae-module-card{max-width:420px;border-top:4px solid #10a4b1;min-height:220px}.ae-materials{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.ae-material{border:1px solid var(--border);padding:23px;border-radius:15px;background:var(--card,var(--panel,var(--bg)))}.ae-material h3{font-size:18px;margin:0 0 12px}.ae-material li{margin:10px 0;color:var(--muted);line-height:1.6}.ae-material li strong{color:var(--text)}.ae-material ul{padding-left:20px;margin:0}.ae-material a{color:var(--accent);text-decoration:underline;text-underline-offset:3px}.ae-material code{overflow-wrap:anywhere}
@media(max-width:920px){.ae-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.ae-grid,.ae-materials{grid-template-columns:1fr}.ae-section{padding:30px 0}.ae-hero{padding:36px 0}.ae-card{padding:20px}.ae-module-card{max-width:none}}
@media(prefers-reduced-motion:reduce){.ae-card{transition:none}}
"""
LAB_CSS = """
.mka-lab-breadcrumb{position:relative;z-index:1;display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:7px 12px;margin:0 0 6px;font:600 12px/1.45 system-ui,sans-serif;color:inherit;border-bottom:1px solid currentColor}
.mka-lab-breadcrumb a{color:inherit;text-decoration:underline;text-underline-offset:3px}.mka-lab-breadcrumb a:focus-visible{outline:2px solid currentColor;outline-offset:3px}.mka-lab-breadcrumb span{opacity:.8}
@media(prefers-reduced-motion:reduce){.mka-lab-breadcrumb{scroll-behavior:auto}}
"""
PAGE_JS = """(()=>{const b=document.body,t=document.getElementById('theme'),n=document.getElementById('navigation'),m=document.getElementById('navToggle');function theme(d){b.classList.toggle('dark',d);t.setAttribute('aria-label',d?'Switch to light mode':'Switch to dark mode');try{localStorage.setItem('mka-theme',d?'dark':'light')}catch(e){}}let d=false;try{d=localStorage.getItem('mka-theme')==='dark'}catch(e){}theme(d);t.addEventListener('click',()=>theme(!b.classList.contains('dark')));m.addEventListener('click',()=>{const open=n.classList.toggle('open');m.setAttribute('aria-expanded',String(open));m.setAttribute('aria-label',open?'Close navigation':'Open navigation')});document.getElementById('currentYear').textContent=new Date().getFullYear()})();"""
def add_nav(content):
    def change(match):
        nav=match.group(0)
        if 'href="'+ACADEMIC+'"' in nav: return nav
        return nav.replace('<a href="contact.html"',f'<a href="{ACADEMIC}">Academic Excellence</a><a href="contact.html"',1)
    return re.sub(r'<nav\b[^>]*id="navigation"[^>]*>.*?</nav>',change,content,count=1,flags=re.S)
def add_style(content, name, css):
    content=re.sub(r'<style id="'+name+r'">.*?</style>','',content,flags=re.S)
    return re.sub(r'</head>',lambda _:f'<style id="{name}">{css}</style></head>',content,count=1,flags=re.I)
def render_page(path,title,desc,data,body,header,footer,css):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{head_tags(path,title,desc,data)}<style id="mka-shared-css">{css}</style><style id="mka-academic-nav-css">{NAV_CSS}</style><style>{PAGE_CSS}</style></head><body data-page="academic-excellence">{header}<main class="ae-main">{body}</main>{footer}<script>{PAGE_JS}</script></body></html>'
def create_logos(site):
    # Derive cropped, reusable branding from the optimized website artwork.
    assets=site/"assets"; still=assets/"logo-still.webp"; animated=assets/"animated-logo-seo.webp"
    if not still.exists() or not animated.exists(): return "logo.webp","logo.webp"
    targets=[assets/"lab-watermark.webp",assets/"lab-logo.webp"]
    for source,target in zip([still,animated],targets):
        if target.exists() and target.stat().st_mtime>=source.stat().st_mtime: continue
        with Image.open(source) as im:
            loop=im.info.get("loop",0); frames=[]; durations=[]; bounds=[]
            for frame in ImageSequence.Iterator(im):
                rgba=frame.convert("RGBA");frames.append(rgba);durations.append(frame.info.get("duration",100))
                box=rgba.getchannel("A").getbbox()
                if box: bounds.append(box)
            if bounds:
                box=(max(0,min(x[0] for x in bounds)-4),max(0,min(x[1] for x in bounds)-4),min(frames[0].width,max(x[2] for x in bounds)+4),min(frames[0].height,max(x[3] for x in bounds)+4))
                frames=[f.crop(box) for f in frames]
            frames[0].save(target,format="WEBP",save_all=len(frames)>1,append_images=frames[1:],duration=durations,loop=loop,quality=78,method=4)
    return "lab-watermark.webp","lab-logo.webp"
# Each child folder of Labs is a module. HTML files in that folder are labs;
# other files are copied alongside them so relative CSS, JS and images work.
# A module.json file may optionally provide a friendly title and description.
import shutil
from urllib.parse import quote, unquote
from xml.etree import ElementTree as ET

SOURCE_ROOT = "Labs"
MATERIAL_TYPES = {".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx",
                  ".txt", ".md", ".csv", ".ipynb", ".java", ".py", ".zip"}

def natural_key(value):
    return tuple((0,int(p)) if p.isdigit() else (1,p.casefold())
                 for p in re.split(r"(\d+)",str(value)))

def module_slug(value):
    return re.sub(r"[^a-z0-9]+","-",value.casefold()).strip("-")

def label_from_filename(value):
    return re.sub(r"[_-]+"," ",value).strip()

def plain(value):
    return " ".join(html.unescape(re.sub(r"<[^>]+>","",value)).split())

def find_meta(source, name):
    for tag in re.findall(r"<meta\b[^>]*>",source,re.I):
        attrs={key.casefold():value for key,_,value in re.findall(r"""([\w:-]+)\s*=\s*(["'])(.*?)\2""",tag,re.S)}
        if attrs.get("name","").casefold()==name:
            return plain(attrs.get("content",""))
    return ""

def lab_info(file):
    source=file.read_text(encoding="utf-8-sig")
    title=re.search(r"<title\b[^>]*>(.*?)</title>",source,re.I|re.S)
    heading=re.search(r"<h1\b[^>]*>(.*?)</h1>",source,re.I|re.S)
    name=plain(title.group(1)) if title else plain(heading.group(1)) if heading else ""
    name=name or label_from_filename(file.stem)
    desc=find_meta(source,"description")
    return {"filename":file.name,"name":name,"description":desc,"source":source}

def read_modules(source_root):
    modules=[]; used=set()
    if not source_root.is_dir(): return modules
    for folder in sorted(source_root.iterdir(),key=lambda p:natural_key(p.name)):
        if not folder.is_dir() or folder.is_symlink() or folder.name.startswith((".", "_")): continue
        slug=module_slug(folder.name)
        if not slug or slug in used:
            raise ValueError(f"Module folder names must have distinct URL slugs: {folder.name}")
        used.add(slug)
        config={}
        if (folder/"module.json").is_file():
            config=json.loads((folder/"module.json").read_text(encoding="utf-8-sig"))
            if not isinstance(config,dict): raise ValueError(f"{folder.name}/module.json must contain an object")
        code=folder.name
        title=str(config.get("title") or ("Concurrent Programming (CCP)" if slug=="ccp" else label_from_filename(code)))
        desc=str(config.get("description") or f"Explore interactive virtual labs and study materials for {title}.")
        path=CCP if slug=="ccp" else f"module-{slug}.html"
        labs=[]
        for f in sorted(folder.iterdir(),key=lambda p:natural_key(p.name)):
            if f.is_file() and not f.is_symlink() and not f.name.startswith(".") and f.suffix.casefold() in {".html",".htm"}:
                lab=lab_info(f)
                lab["url"]="labs/"+slug+"/"+quote(f.name,safe="")
                lab["description"]=lab["description"] or f"Explore {lab['name']} in this interactive virtual lab for {title}."
                labs.append(lab)
        # Optional module-specific display order preserves existing public filenames.
        order=config.get("lab_order",[])
        if isinstance(order,list):
            positions={name:i for i,name in enumerate(order) if isinstance(name,str)}
            labs.sort(key=lambda lab:(positions.get(lab["filename"],len(positions)),natural_key(lab["filename"])))
        materials=[]
        for f in sorted(folder.rglob("*"),key=lambda p:natural_key(p.relative_to(folder).as_posix())):
            if not f.is_file() or f.is_symlink(): continue
            rel=f.relative_to(folder)
            if any(p.startswith(".") for p in rel.parts):continue
            if f.name.casefold() in {"module.json","readme.md"}:continue
            if f.suffix.casefold() in MATERIAL_TYPES and (len(rel.parts)==1 or rel.parts[0].casefold()=="materials"):
                materials.append((label_from_filename(f.stem), "labs/"+slug+"/"+quote(rel.as_posix(),safe="/"), f.suffix.upper().lstrip(".")))
        modules.append({"folder":folder,"slug":slug,"code":code,"title":title,"description":desc,
                        "path":path,"labs":labs,"materials":materials})
    return modules

def publish_module_files(site,module):
    output=site/"labs"/module["slug"]; output.mkdir(parents=True,exist_ok=True)
    folder=module["folder"]
    for source in folder.rglob("*"):
        rel=source.relative_to(folder)
        if source.is_symlink() or not source.is_file() or any(x.startswith(".") for x in rel.parts): continue
        if rel.as_posix() in {"module.json","README.md","readme.md"}: continue
        target=output/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)

def clean_lab_head(source):
    # Replace search/share metadata, not scripts, CSS or simulation markup.
    source=re.sub(r"<title\b[^>]*>.*?</title>","",source,flags=re.I|re.S)
    def clean_meta(m):
        tag=m.group(0)
        if re.search(r"""\b(?:name|property)\s*=\s*["'](?:description|robots|og:[^"']+|twitter:[^"']+)["']""",tag,re.I):
            return ""
        return tag
    source=re.sub(r"<meta\b[^>]*>",clean_meta,source,flags=re.I)
    source=re.sub(r"""<link\b(?=[^>]*\brel\s*=\s*["'](?:canonical|icon|shortcut icon|apple-touch-icon|manifest)["'])[^>]*>""","",source,flags=re.I)
    source=re.sub(r"""<script\b(?=[^>]*\btype\s*=\s*["']application/ld\+json["'])[^>]*>.*?</script>""","",source,flags=re.I|re.S)
    source=re.sub(r'<nav\b[^>]*class="mka-lab-breadcrumb"[^>]*>.*?</nav>',"",source,flags=re.S)
    return source

def homepage_logo_styles(css):
    """Reuse only the homepage emblem rules, avoiding other site layout styles."""
    frame = "header .mka-lab-logo-frame"
    image = frame + " .nav-animated-logo"
    selectors = {
        ".nav .brand .nav-logo-frame": frame,
        ".nav .brand .nav-animated-logo": image,
        "body.dark .nav .brand .nav-animated-logo":
            'html:not(.day):not(.light):not([data-theme="light"]) body:not(.day):not(.light) ' + image,
        ".mka-logo-picture": frame + " .mka-logo-picture",
    }
    # The site's stylesheet uses simple rules, @media and @keyframes.
    # Preserve the surrounding responsive media queries and rule order.
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    blocks = re.compile(r"([^{}]+)\{((?:[^{}]|\{[^{}]*\})*)\}", re.S)
    def extract(text):
        result = []
        for match in blocks.finditer(text):
            selector, declarations = match.group(1).strip(), match.group(2)
            if selector in selectors:
                result.append(selectors[selector] + "{" + declarations + "}")
            elif selector.startswith("@media"):
                nested = extract(declarations)
                if nested:
                    result.append(selector + "{" + nested + "}")
            elif selector == "@keyframes mka-emblem-glow":
                result.append(match.group(0).strip())
        return "\n".join(result)
    scoped = extract(css)
    if frame + "{" not in scoped or image + "{" not in scoped:
        raise ValueError("Homepage animated logo styles could not be found")
    # Neutralize any old lab-specific image margin/object limits, but leave
    # all non-logo lab controls and header layout rules untouched.
    return scoped + "\n" + image + "{margin:0;display:block;max-height:none;}"


def standardize_lab_logo(source, home, shared_css):
    """Use the homepage's exact animated emblem on every branded lab header."""
    found = re.search(r'<span class="nav-logo-frame">.*?</span>', home, re.S)
    if not found:
        raise ValueError("Homepage animated logo markup could not be found")
    frame = found.group(0).replace('class="nav-logo-frame"', 'class="mka-lab-logo-frame"', 1)
    # All generated lab pages live at labs/<module>/<filename>.
    frame = re.sub(r'((?:src|srcset)=")assets/', r'\1../../assets/', frame)
    # Replace a single branded image/picture (and any old glow container).
    # Do not touch liquid backgrounds, watermarks, or simulation assets.
    candidates = re.compile(
        r'<div\b[^>]*class=["\']logo-glow["\'][^>]*>\s*<picture\b[^>]*>.*?</picture>\s*</div>'
        r'|<picture\b[^>]*>.*?</picture>|<img\b[^>]*>', re.I | re.S)
    changed = False
    def replace_header(match):
        nonlocal changed
        header = match.group(0)
        for candidate in candidates.finditer(header):
            chunk = candidate.group(0)
            if not re.search(
                r'(?:assets/(?:lab-logo|animated-logo[^"\']*)\.webp|alt=["\'][^"\']*(?:Prof\. MKA Research Group|Research group)\s+(?:animated\s+)?logo)',
                chunk, re.I):
                continue
            if "watermark" in chunk.lower() and not re.search(r'<img\b[^>]*\balt=["\'][^"\']*logo', chunk, re.I):
                continue
            changed = True
            return header[:candidate.start()] + frame + header[candidate.end():]
        return header
    source = re.sub(r'<header\b[^>]*>.*?</header>', replace_header, source, count=1, flags=re.I | re.S)
    if changed:
        source = add_style(source, "mka-unified-lab-logo", homepage_logo_styles(shared_css))
    return source


def publish_lab(site,module,lab,index):
    source=clean_lab_head(lab["source"])
    source=standardize_lab_logo(source, (site/"index.html").read_text(encoding="utf-8"), (site/"style.css").read_text(encoding="utf-8"))
    path=lab["url"]; name=lab["name"]; summary=lab["description"]
    desc=summary if len(summary)<=160 else summary[:157].rsplit(" ",1)[0]+"…"
    title=f"{name} | {module['code']} Virtual Lab | Prof. MKA"
    crumbs=[("Home",""),("Academic Excellence",ACADEMIC),(module["title"],module["path"]),(name,path)]
    resource={"@type":"LearningResource","@id":BASE+path+"#lab","name":name,"description":summary,
              "url":BASE+path,"learningResourceType":"Interactive virtual lab","educationalUse":"practice",
              "inLanguage":"en","isAccessibleForFree":True,"isPartOf":{"@id":BASE+module["path"]+"#course"},
              "provider":{"@id":BASE+"#research-group"}}
    tags=head_tags(path,title,desc,schema(path,title,desc,"WebPage",crumbs,[resource]),"../../")
    if re.search(r"</head>",source,re.I):
        source=re.sub(r"</head>",lambda _:tags+"\n</head>",source,count=1,flags=re.I)
    else:
        raise ValueError(f"Lab must contain a complete HTML document with a head: {lab['filename']}")
    sequence=[]
    if index>0:
        other=module["labs"][index-1]
        sequence.append(f'<a href="{e(quote(other["filename"],safe=""))}">Previous: {e(other["name"])}</a>')
    if index+1<len(module["labs"]):
        other=module["labs"][index+1]
        sequence.append(f'<a href="{e(quote(other["filename"],safe=""))}">Next: {e(other["name"])}</a>')
    nav=f'<nav class="mka-lab-breadcrumb" aria-label="Module navigation"><a href="../../{ACADEMIC}">Academic Excellence</a><span aria-hidden="true">/</span><a href="../../{module["path"]}">{e(module["title"])}</a><span aria-hidden="true">/</span><span>Lab {index+1}</span><span class="mka-lab-sequence">{"<span aria-hidden=\"true\"> · </span>".join(sequence)}</span></nav>'
    source=add_style(source,"mka-lab-navigation",LAB_CSS+
                     '.mka-lab-breadcrumb .mka-lab-sequence{margin-inline-start:auto;opacity:1;display:flex;flex-wrap:wrap;gap:8px;align-items:center}@media(max-width:650px){.mka-lab-breadcrumb .mka-lab-sequence{margin-inline-start:0;width:100%}}')
    source,count=re.subn(r"<body\b[^>]*>",lambda m:m.group(0)+nav,source,count=1,flags=re.I)
    if count!=1: raise ValueError(f"Lab must contain a body: {lab['filename']}")
    (site/Path(unquote(path))).write_text(source,encoding="utf-8")

def materials_html(module):
    # Preserve the existing CCP study materials and list uploaded material files.
    blocks=[]
    if module["slug"]=="ccp":
        java="https://docs.oracle.com/en/java/javase/25/docs/api/java.base/"
        blocks.append(f"""<article class="ae-material"><h3>Quick revision guide</h3><ul><li><strong>Threads:</strong> <code>start()</code> starts a new thread; directly calling <code>run()</code> does not.</li><li><strong>Join:</strong> <code>join()</code> waits for the target thread to terminate.</li><li><strong>Synchronization:</strong> protect shared mutable state; acquire multiple locks in a consistent order to reduce deadlock risk.</li><li><strong>Wait and notify:</strong> use the same monitor; recheck the condition in a <code>while</code> loop after waiting.</li><li><strong>Read-write locks:</strong> allow concurrent readers when no writer is active; release acquired locks in <code>finally</code>.</li><li><strong>Semaphores:</strong> acquire a permit before access and release it in <code>finally</code> after successful acquisition.</li></ul></article>
<article class="ae-material"><h3>Official Java API references</h3><ul><li><a href="{java}java/lang/Thread.html">Thread — start, join and states</a></li><li><a href="{java}java/lang/Object.html">Object — wait, notify and notifyAll</a></li><li><a href="{java}java/util/concurrent/locks/ReentrantReadWriteLock.html">ReentrantReadWriteLock</a></li><li><a href="{java}java/util/concurrent/Semaphore.html">Semaphore</a></li><li><a href="{java}java/util/concurrent/package-summary.html">Java concurrency package</a></li></ul></article>""")
    if module["materials"]:
        links="".join(f'<li><a href="{e(url)}">{e(label)}</a> <span>({e(ext)})</span></li>' for label,url,ext in module["materials"])
        blocks.append(f'<article class="ae-material"><h3>Module materials</h3><ul>{links}</ul></article>')
    if not blocks: return ""
    return '<section class="ae-section shell" aria-labelledby="useful-materials"><h2 id="useful-materials">Useful materials</h2><div class="ae-materials">'+''.join(blocks)+'</div></section>'

# Every page uses the same origin-scoped theme choice. The adapter preserves
# each lab's native light/dark CSS and existing theme button implementation.
SHARED_THEME_JS = r"""(function(mode){
  "use strict";
  const KEY="mka-theme", root=document.documentElement, body=document.body;
  let memory="light";
  function valid(v){return v==="dark"||v==="light"}
  function save(v){
    if(!valid(v))return;
    memory=v;
    try{localStorage.setItem(KEY,v)}catch(e){}
    try{sessionStorage.setItem(KEY,v)}catch(e){}
  }
  function read(){
    try{
      const v=localStorage.getItem(KEY);
      if(valid(v))return v;
      // Migrate an older explicitly selected lab theme only if no site choice exists.
      const legacy=localStorage.getItem("vlab-theme");
      if(valid(legacy)){save(legacy);return legacy}
    }catch(e){}
    try{const v=sessionStorage.getItem(KEY);if(valid(v))return v}catch(e){}
    return memory;
  }
  function darkNow(){
    if(mode==="site-dark")return body.classList.contains("dark");
    if(mode==="html-day")return !root.classList.contains("day");
    if(mode==="body-light")return !body.classList.contains("light");
    if(mode==="body-day")return !body.classList.contains("day");
    return root.getAttribute("data-theme")!=="light";
  }
  function updateButton(dark){
    const button=document.getElementById(mode==="html-attribute"?"themeToggle":"theme");
    if(!button)return;
    if(mode==="site-dark"){
      button.setAttribute("aria-label",dark?"Switch to light mode":"Switch to dark mode");
      return;
    }
    if(mode==="html-attribute"){
      const icon=document.getElementById("themeIcon"), label=document.getElementById("themeLabel");
      button.setAttribute("aria-checked",String(!dark));
      if(icon)icon.textContent=dark?"🌙":"☀️";
      if(label)label.textContent=dark?"Dark":"Light";
      return;
    }
    if(mode==="html-day")button.setAttribute("aria-checked",String(!dark));
    button.textContent=dark?"☀ Day mode":"☾ Dark mode";
  }
  function apply(v){
    const dark=v==="dark";
    if(mode==="site-dark")body.classList.toggle("dark",dark);
    else if(mode==="html-day")root.classList.toggle("day",!dark);
    else if(mode==="body-light")body.classList.toggle("light",!dark);
    else if(mode==="body-day")body.classList.toggle("day",!dark);
    else root.setAttribute("data-theme",dark?"dark":"light");
    root.setAttribute("data-mka-theme",dark?"dark":"light");
    updateButton(dark);
  }
  // Executed immediately after the opening body tag, before visible content.
  apply(read());
  document.addEventListener("DOMContentLoaded",()=>apply(read()));
  window.addEventListener("pageshow",()=>apply(read()));
  window.addEventListener("storage",e=>{if(e.key===KEY||e.key===null)apply(read())});
  // Existing theme click handlers change the local CSS state first; the
  // bubbled click then persists that choice for every other page.
  document.addEventListener("click",e=>{
    const toggle=e.target instanceof Element&&e.target.closest("#theme,#themeToggle");
    if(!toggle)return;
    const choice=darkNow()?"dark":"light";
    save(choice);
    apply(choice);
  });
})(MODE);"""


def attach_shared_theme(source):
    """Add the site-wide theme bridge to a known website or lab theme control."""
    source=re.sub(r'<script id="mka-shared-theme">.*?</script>',"",source,flags=re.S)
    if 'id="navigation"' in source and re.search(r'id=["\']theme["\']',source):
        mode="site-dark"
    elif re.search(r'id=["\']?themeToggle\b',source) and "data-theme" in source:
        mode="html-attribute"
        # Both the head initializer and existing click handler use the same key.
        source=source.replace("localStorage.getItem('vlab-theme')","localStorage.getItem('mka-theme')")
        source=source.replace("localStorage.setItem('vlab-theme',","localStorage.setItem('mka-theme',")
        source=source.replace("var t='dark';try{t=localStorage.getItem('mka-theme')||'dark'",
                              "var t='light';try{t=localStorage.getItem('mka-theme')||'light'")
    elif re.search(r'document\.documentElement\.classList\.toggle\([\'"]day[\'"]',source):
        mode="html-day"
    elif re.search(r'document\.body\.classList\.toggle\([\'"]light[\'"]',source):
        mode="body-light"
    elif re.search(r'document\.body\.classList\.toggle\([\'"]day[\'"]',source):
        mode="body-day"
    else:
        return source
    script='<script id="mka-shared-theme">'+SHARED_THEME_JS.replace("})(MODE);","})("+json.dumps(mode)+");")+"</script>"
    return re.sub(r'<body\b[^>]*>',lambda m:m.group(0)+script,source,count=1,flags=re.I)


def apply_shared_theme(site, urls):
    # Only modify generated public HTML, never the editable Labs sources.
    pages=set(site.glob("*.html"))
    pages.update(site/Path(unquote(url)) for url in urls)
    count=0
    for page in sorted(p for p in pages if p.is_file()):
        content=page.read_text(encoding="utf-8")
        themed=attach_shared_theme(content)
        if 'id="mka-shared-theme"' in themed:
            page.write_text(themed,encoding="utf-8")
            count+=1
    print(f"Shared light/dark preference applied to {count} website and lab pages.")


def apply_academic_excellence(site, deploy=False):
    site=Path(site)
    modules=read_modules(site.parent/SOURCE_ROOT)
    # Only generated outputs are removed, never the root Labs source folder.
    if (site/"labs").exists(): shutil.rmtree(site/"labs")
    for path in [site/CCP,*site.glob("module-*.html")]:
        if path.is_file() and 'data-page="academic-excellence"' in path.read_text(encoding="utf-8"):path.unlink()
    for path in site.glob("*.html"):
        if path.name==ACADEMIC: continue
        content=path.read_text(encoding="utf-8")
        if 'id="navigation"' not in content: continue
        path.write_text(add_style(add_nav(content),"mka-academic-nav-css",NAV_CSS),encoding="utf-8")
    home=(site/"index.html").read_text(encoding="utf-8")
    header=re.search(r"<header\b.*?</header>",home,re.S).group(0)
    header=header.replace(' class="active" aria-current="page"','',1)
    header=header.replace(f'href="{ACADEMIC}"',f'href="{ACADEMIC}" class="active" aria-current="page"',1)
    footer=re.search(r"<footer\b.*?</footer>",home,re.S).group(0)
    css=(site/"style.css").read_text(encoding="utf-8")
    dir_title="Academic Excellence | Prof. MKA Research Group"
    dir_desc="Explore academic learning resources, interactive virtual labs and study materials across modules from Prof. MKA Research Group."
    item={"@type":"ItemList","@id":BASE+ACADEMIC+"#modules","name":"Academic modules",
          "itemListElement":[{"@type":"ListItem","position":i,"name":m["title"],"url":BASE+m["path"]} for i,m in enumerate(modules,1)]}
    cards=[]
    for m in modules:
        n=len(m["labs"]); count=f"{n} virtual lab{'s' if n!=1 else ''}"
        cards.append(f'<a class="ae-card ae-module-card" href="{m["path"]}"><span class="ae-label">{e(m["code"])}</span><h3>{e(m["title"])}</h3><p>{e(m["description"])}</p><span class="ae-action">{count} &amp; study materials →</span></a>')
    directory='<div class="ae-grid">'+''.join(cards)+'</div>' if cards else '<p>No modules have been added yet.</p>'
    dir_body=f"""<section class="ae-hero"><div class="shell"><nav class="ae-crumb" aria-label="Breadcrumb"><a href="./">Home</a><span aria-hidden="true">/</span><span aria-current="page">Academic Excellence</span></nav><h1>Academic Excellence</h1><p>Explore interactive virtual labs and useful study materials from Prof. MKA Research Group. Build practical skills, strengthen your understanding and excel in your modules.</p></div></section>
<section class="ae-section shell" aria-labelledby="modules"><h2 id="modules">Explore modules</h2>{directory}</section>"""
    (site/ACADEMIC).write_text(render_page(ACADEMIC,dir_title,dir_desc,schema(ACADEMIC,dir_title,dir_desc,"CollectionPage",[("Home",""),("Academic Excellence",ACADEMIC)],[item]),dir_body,header,footer,css),encoding="utf-8")
    create_logos(site)
    urls=[ACADEMIC]
    for m in modules:
        publish_module_files(site,m)
        path=m["path"]; title=m["title"]+" | Prof. MKA Research Group"; desc=m["description"]
        cards="".join(f'<a class="ae-card" href="{e(lab["url"])}"><span class="ae-label">Lab {i:02d}</span><h3>{e(lab["name"])}</h3><p>{e(lab["description"])}</p><span class="ae-action">Open virtual lab →</span></a>' for i,lab in enumerate(m["labs"],1))
        grid='<div class="ae-grid">'+cards+'</div>' if cards else '<p>No virtual labs have been added to this module yet.</p>'
        course={"@type":"Course","@id":BASE+path+"#course","name":m["title"],"description":desc,"url":BASE+path,"courseCode":m["code"],"provider":{"@id":BASE+"#research-group"},"inLanguage":"en","hasPart":[{"@type":"LearningResource","@id":BASE+lab["url"]+"#lab","name":lab["name"],"url":BASE+lab["url"]} for lab in m["labs"]]}
        body=f"""<section class="ae-hero"><div class="shell"><nav class="ae-crumb" aria-label="Breadcrumb"><a href="./">Home</a><span aria-hidden="true">/</span><a href="{ACADEMIC}">Academic Excellence</a><span aria-hidden="true">/</span><span aria-current="page">{e(m["code"])}</span></nav><h1>{e(m["title"])}</h1><p>{e(desc)}</p></div></section><section class="ae-section shell" aria-labelledby="virtual-labs"><h2 id="virtual-labs">Virtual Labs</h2>{grid}</section>{materials_html(m)}"""
        (site/path).write_text(render_page(path,title,desc,schema(path,title,desc,"CollectionPage",[("Home",""),("Academic Excellence",ACADEMIC),(m["title"],path)],[course]),body,header.replace('aria-current="page"','aria-current="location"',1),footer,css),encoding="utf-8")
        urls.append(path)
        for i,lab in enumerate(m["labs"]):
            publish_lab(site,m,lab,i);urls.append(lab["url"])
    sitemap=site/"sitemap.xml"; existing=sitemap.read_text(encoding="utf-8")
    entries="".join(f"  <url><loc>{e(BASE+path)}</loc></url>\n" for path in urls if "<loc>"+e(BASE+path)+"</loc>" not in existing)
    sitemap.write_text(existing.replace("</urlset>",entries+"</urlset>"),encoding="utf-8")
    apply_shared_theme(site, urls)
    print(f"Academic Excellence: {len(modules)} module folders, {sum(len(m['labs']) for m in modules)} virtual labs; {len(urls)} learning pages generated from Labs/.")
