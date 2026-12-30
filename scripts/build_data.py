"""Generate an offline snapshot from the single public research workbook."""
import argparse
import json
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
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--deploy',action='store_true');args=ap.parse_args()
    book=load_workbook(SOURCE,read_only=True,data_only=True)
    result=transform({sheet:[list(r) for r in book[sheet].values] for sheet in book.sheetnames});book.close()
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(result,ensure_ascii=False,indent=2).replace("\u2028","\\u2028").replace("\u2029","\\u2029")
    TARGET.write_text("window.MKA_DATA = "+payload+";\n",encoding="utf-8")
    if args.deploy:shutil.copyfile(SOURCE,TARGET.parent/"Research_Group.xlsx")
    print("Generated:",{k:len(v) for k,v in result.items()})
if __name__=="__main__":main()
