"""Server-only OMSI scenery generator. Never accepts photo URLs from clients."""
import hashlib, io, json, math, os, re, zipfile, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from PIL import Image
from geometry import clean, pairs, roof, mesh, encode, dist

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA", BASE / "data"))
CAT = json.loads((BASE / "buildings.json").read_text("utf8"))
PREFIX = "Sceneryobjects/Studio58_C11/Domy/"
Image.MAX_IMAGE_PIXELS = 24000000

def shape(row):
    x,y = [(min(a)+max(a))/2 for a in zip(*row["ring"])]
    mx = 111320*math.cos(math.radians(y))
    ring = [((a-x)*mx,(b-y)*111230) for a,b in row["ring"]]
    bounds = tuple(max(map(abs,a))+1 for a in zip(*ring))
    return clean(ring),bounds,[x,y]

def fetch(url, digest):
    if not digest:
        return None
    for delay in (0, 3, 10):
        time.sleep(delay)
        try:
            return fetch_once(url,digest)
        except OSError:
            if delay==10:
                print("Unavailable",digest[:12],flush=True)
    return None

def fetch_once(url, digest):
    if not digest or urlsplit(url).scheme != "https" or urlsplit(url).hostname not in ("upload.wikimedia.org","ags.cuzk.gov.cz"):
        return None
    local = DATA / (digest+".jpg")
    try:
        if local.is_file():
            data = local.read_bytes()
        else:
            req = Request(url,headers={"User-Agent":"SilniceStudio/11 (https://github.com/objektydoomsi/omsi-objekty)"})
            with urlopen(req, timeout=15) as response:
                data = response.read(16000001)
            time.sleep(.4)
        if len(data)>16000000 or hashlib.sha256(data).hexdigest()!=digest:
            return None
        with Image.open(io.BytesIO(data)) as im:
            if im.format!="JPEG" or im.width*im.height>24000000:
                return None
            im.verify()
        return data
    except (ValueError,Image.DecompressionBombError):
        return None

def number(s):
    m=re.fullmatch(r'(\d+(?:[.,]\d+)?)\s*m?',str(s).strip())
    return float(m[1].replace(',','.')) if m else 0

def geometry(r,wall_photo,roof_photo):
    p,bounds,center=shape(r)
    triangles=roof(p)
    if not triangles or len(p)<3 or not 0<=r["wall"]<len(p):
        raise ValueError("Chybná vazba na půdorys "+str(r["id"]))
    tags=dict(r["tags"])
    measured=number(tags.get("height"))
    levels=number(tags.get("building:levels"))
    total=measured or r["estimate"] or levels*3 or 8
    kind=tags.get("roof:shape") or r.get("observed") or ("gabled" if total<11 else "flat")
    rise=0 if kind=="flat" else min(number(tags.get("roof:height")) or 2.5, total*.32)
    h=total-rise
    tags.update({"roof:shape":kind,"roof:height":rise})
    name="B"+str(r["id"])
    v=[]; t=[]
    for i,(a,b) in enumerate(pairs(p)):
        n=len(v); length=dist(a,b)
        normal=((a[1]-b[1])/length,0,(b[0]-a[0])/length)
        use=bool(wall_photo) and i==r["wall"]
        for (pt,z),j in zip([(a,0),(b,0),(b,h),(a,h)],[2,3,0,1]):
            u,w=r["uv"][j] if use else (0,0)
            v.append((pt[0],z,pt[1],*normal,u,w))
        m=2 if use else 0
        t.extend([(n,n+1,n+2,m),(n,n+2,n+3,m)])
    n=len(v)
    v.extend((x,h,y,0,1,0,0,0) for x,y in p)
    t.extend((n+a,n+b,n+c,1) for a,b,c in triangles)
    raw=encode(v,t,["","",name+".jpg"])
    data,kind,count=mesh(raw,str(r["id"]),tags,"",name+"R.jpg" if roof_photo else "",bounds if roof_photo else False)
    return data,dict(osm=r["id"],lon_lat=center,description=r["tags"],roof=kind,
        shape_source="OSM" if r["tags"].get("roof:shape") else "ortofoto" if r.get("observed") else "odhad",
        height_source="OSM" if measured else "odhad",eaves_m=h,roof_rise_m=rise,
        facade=r["page"] if count else None,roof_image=r["ortho"] if roof_photo else None)

def selected(source,custom):
    if not custom:
        return CAT
    with zipfile.ZipFile(source) as z:
        info=z.getinfo("vyber.json")
        if info.file_size>64000: raise ValueError("Příliš velký výběr")
        ids=json.loads(z.read(info))
    if not isinstance(ids,list) or not ids or not all(type(i)==int for i in ids):
        raise ValueError("vyber.json musí obsahovat seznam OSM ID.")
    rows=[r for r in CAT if r["id"] in ids]
    if len(rows)!=len(set(ids)): raise ValueError("Neznámé OSM ID. Vyberte pouze ověřené domy.")
    return rows

def run(source,target,preview,progress,custom=False):
    items=selected(source,custom)
    report=[]; seen={}; credits=["Půdorysy © OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright",
        "Ortofoto ČR © ČÚZK, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ – výřezy, projekce UV.",
        "Fotografie fasád – výřezy pomocí UV, licence každého snímku zůstává zachována."]
    with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as out:
        for i,r in enumerate(items,1):
            name="B"+str(r["id"])
            if not r["sha256"]: seen[""]=None
            elif r["sha256"] not in seen:
                seen[r["sha256"]]=fetch(r["url"],r["sha256"])
            wall=seen[r["sha256"]]
            top=fetch(r["ortho"],r.get("roof_hash"))
            model,entry=geometry(r,wall,top)
            entry["outline"]=shape(r)[0]
            report.append(entry)
            out.writestr(PREFIX+"model/"+name+".o3d",model)
            out.writestr(PREFIX+name+".sco",f"[friendlyname]\r\n{name}\r\n\r\n[groups]\r\n1\r\nSilnice CZ\r\n\r\n[fixed]\r\n\r\n[mesh]\r\n{name}.o3d\r\n")
            if wall:
                out.writestr(PREFIX+"texture/"+name+".jpg",wall)
                credits.append(" | ".join([name,r["author"],r["license"],r["terms"],r["page"]]))
            if top: out.writestr(PREFIX+"texture/"+name+"R.jpg",top)
            progress(i,len(items))
        out.writestr(PREFIX+"Puvod.json",json.dumps(report,ensure_ascii=False,indent=2))
        out.writestr(PREFIX+"Licence.txt",'\n'.join(credits))
        out.writestr("Instalace-C11.txt","Zkopírujte Sceneryobjects do OMSI 2. V editoru vyberte Silnice CZ. Jde o objekty, nikoli celou mapu. Souřadnice a chybějící fotografie viz Domy/Puvod.json. Zachovejte Licence.txt.")
    print("Domy",len(report),"Fasády",sum(bool(i["facade"]) for i in report),"Střechy s fotkou",sum(bool(i["roof_image"]) for i in report),flush=True)
    return report
