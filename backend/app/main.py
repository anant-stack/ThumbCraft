from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from PIL import Image, ImageDraw, ImageFont
import uuid, io
BASE=Path(__file__).resolve().parents[2]; DATA=BASE/"data"; DATA.mkdir(exist_ok=True)
app=FastAPI(title="THUMBCRAFT AI")
@app.get("/health")
def health(): return {"status":"ok","app":"thumbcraft"}
class Compose(BaseModel): headline:str="YOUR HEADLINE"; secondary:str=""; bg_color:str="#101418"
@app.post("/compose")
def compose(c:Compose):
    img=Image.new("RGB",(1280,720),c.bg_color); d=ImageDraw.Draw(img)
    try: f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",96)
    except: f=ImageFont.load_default()
    d.text((64,260),c.headline,font=f,fill="white",stroke_width=4,stroke_fill="black")
    if c.secondary: d.text((64,380),c.secondary,font=f,fill="#ffd23f",stroke_width=3,stroke_fill="black")
    out=DATA/f"{uuid.uuid4().hex}.jpg"; img.save(out,quality=92)
    return {"file":out.name,"width":1280,"height":720}
@app.post("/compose/logo")
async def compose_logo(headline:str="HEADLINE",logo:UploadFile=File(...)):
    img=Image.new("RGB",(1280,720),(16,20,24)); d=ImageDraw.Draw(img)
    try: f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",96)
    except: f=ImageFont.load_default()
    d.text((64,300),headline,font=f,fill="white",stroke_width=4,stroke_fill="black")
    raw=await logo.read(); lg=Image.open(io.BytesIO(raw)).convert("RGBA")
    lg.thumbnail((220,220)); img.paste(lg,(1280-lg.width-40,40),lg)  # exact original pixels, only resized/placed
    out=DATA/f"{uuid.uuid4().hex}.jpg"; img.save(out,quality=92)
    return {"file":out.name,"width":1280,"height":720,"logo_preserved":True}
@app.get("/files/{name}")
def get_file(name:str):
    p=DATA/Path(name).name
    if not p.exists(): raise HTTPException(404,"not found")
    return FileResponse(p)

# --- M2 Video ingestion & frame extraction ---
import subprocess, json
@app.post("/video/frames")
async def video_frames(video:UploadFile=File(...)):
    ext=Path(video.filename or "").suffix.lower()
    if ext not in {".mp4",".mov",".webm"}: raise HTTPException(400,"unsupported format")
    vid=uuid.uuid4().hex; src=DATA/f"{vid}{ext}"; src.write_bytes(await video.read())
    probe=subprocess.run(["ffprobe","-v","quiet","-print_format","json","-show_format","-show_streams",str(src)],capture_output=True,text=True)
    try: info=json.loads(probe.stdout); dur=float(info["format"]["duration"])
    except Exception: raise HTTPException(400,"invalid video")
    frames=[]
    import cv2
    cascade=None
    times=[dur*t/8 for t in range(8)]
    for i,t in enumerate(times):
        out=DATA/f"{vid}-f{i}.jpg"
        subprocess.run(["ffmpeg","-y","-v","error","-ss",str(t),"-i",str(src),"-frames:v","1",str(out)],check=False)
        if not out.exists(): continue
        img=cv2.imread(str(out)); gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        sharp=float(cv2.Laplacian(gray,cv2.CV_64F).var()); bright=float(gray.mean())
        faces=0  # face detection unavailable in this OpenCV build
        frames.append({"file":out.name,"timestamp":round(t,2),"sharpness":round(sharp,1),"brightness":round(bright,1),"faces":faces,"score":round(min(sharp/10,50)+faces*20+ (20 if 60<bright<200 else 5),1)})
    frames.sort(key=lambda x:-x["score"])
    return {"duration":dur,"frames":frames,"note":"Internal quality ranking, not CTR prediction."}
@app.post("/compose/frame")
async def compose_frame(headline:str="HEADLINE",frame:str="",logo:UploadFile=None):
    p=DATA/Path(frame).name
    if not p.exists(): raise HTTPException(404,"frame not found")
    img=Image.open(p).convert("RGB").resize((1280,720)); d=ImageDraw.Draw(img)
    try: f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",96)
    except: f=ImageFont.load_default()
    d.text((64,520),headline,font=f,fill="white",stroke_width=5,stroke_fill="black")
    out=DATA/f"{uuid.uuid4().hex}.jpg"; img.save(out,quality=92)
    return {"file":out.name,"width":1280,"height":720}

# --- M3 Four design styles ---
from PIL import ImageEnhance, ImageFilter
@app.post("/compose/styles")
def compose_styles(headline:str="HEADLINE",frame:str=""):
    p=DATA/Path(frame).name
    if not p.exists(): raise HTTPException(404,"frame not found")
    base=Image.open(p).convert("RGB").resize((1280,720))
    try: big=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",110)
    except: big=ImageFont.load_default()
    styles={}
    # A cinematic: darker, contrast, bottom-left serif-like placement
    a=ImageEnhance.Contrast(ImageEnhance.Brightness(base).enhance(0.75)).enhance(1.3); d=ImageDraw.Draw(a); d.text((64,540),headline,font=big,fill="white",stroke_width=3,stroke_fill="black"); styles["cinematic"]=a
    # B high-energy: saturated, huge top text yellow
    b=ImageEnhance.Color(base).enhance(1.6); d=ImageDraw.Draw(b); d.text((64,40),headline,font=big,fill="#ffd23f",stroke_width=6,stroke_fill="black"); styles["high_energy"]=b
    # C minimalist: desaturated, small clean text bottom
    cimg=ImageEnhance.Color(base).enhance(0.4); d=ImageDraw.Draw(cimg)
    try: small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",54)
    except: small=big
    d.rectangle([0,620,1280,720],fill="white"); d.text((64,645),headline,font=small,fill="black"); styles["minimalist"]=cimg
    # D storytelling: vignette-ish dark edges, center text
    dd=base.filter(ImageFilter.GaussianBlur(0)); d=ImageDraw.Draw(dd); d.rectangle([0,280,1280,440],fill=(0,0,0)); d.text((64,320),headline,font=big,fill="white",stroke_width=4,stroke_fill="black"); styles["storytelling"]=dd
    out={}
    for name,im in styles.items():
        fn=f"{uuid.uuid4().hex}-{name}.jpg"; im.save(DATA/fn,quality=92); out[name]=fn
    return {"styles":out,"width":1280,"height":720,"note":"Design variations, no CTR guarantee."}

# --- M4 Editor & Brand Kit ---
import sqlite3
def _db():
    c=sqlite3.connect(DATA/"thumbcraft.db"); c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS brandkit(id INTEGER PRIMARY KEY,name TEXT,colors TEXT,font TEXT,logo_file TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,settings TEXT)")
    return c
class Brand(BaseModel): name:str="My Brand"; colors:str="#ffd23f,#ffffff"; font:str="DejaVuSans-Bold"
@app.post("/brandkit")
def save_brand(b:Brand):
    c=_db(); c.execute("INSERT OR REPLACE INTO brandkit(id,name,colors,font) VALUES(1,?,?,?)",(b.name,b.colors,b.font)); c.commit(); return b.dict()
@app.get("/brandkit")
def get_brand():
    r=_db().execute("SELECT * FROM brandkit WHERE id=1").fetchone(); return dict(r) if r else {"name":None}
class Edit(BaseModel): headline:str; secondary:str=""; text_color:str="#ffffff"; font_size:int=110; x:int=64; y:int=520; brightness:float=1.0; contrast:float=1.0; saturation:float=1.0
@app.post("/compose/edit")
def compose_edit(frame:str,e:Edit,fmt:str="jpg"):
    p=DATA/Path(frame).name
    if not p.exists(): raise HTTPException(404,"frame not found")
    img=Image.open(p).convert("RGB").resize((1280,720))
    img=ImageEnhance.Brightness(img).enhance(e.brightness); img=ImageEnhance.Contrast(img).enhance(e.contrast); img=ImageEnhance.Color(img).enhance(e.saturation)
    d=ImageDraw.Draw(img)
    try: f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",e.font_size)
    except: f=ImageFont.load_default()
    d.text((e.x,e.y),e.headline,font=f,fill=e.text_color,stroke_width=5,stroke_fill="black")
    if e.secondary: d.text((e.x,e.y+e.font_size+10),e.secondary,font=f,fill="#ffd23f",stroke_width=4,stroke_fill="black")
    ext="png" if fmt=="png" else "jpg"; out=DATA/f"{uuid.uuid4().hex}.{ext}"; img.save(out)
    pid=uuid.uuid4().hex; c=_db(); c.execute("INSERT INTO projects VALUES(?,?)",(pid,e.json())); c.commit()
    return {"file":out.name,"project_id":pid,"width":1280,"height":720}
@app.get("/projects/{pid}")
def get_project(pid:str):
    r=_db().execute("SELECT settings FROM projects WHERE id=?",(pid,)).fetchone()
    if not r: raise HTTPException(404,"project not found")
    return json.loads(r["settings"])

# --- M4 fix: layers actually applied in export ---
class LayerEdit(BaseModel):
    headline:str; text_color:str="#ffffff"; font_size:int=110; x:int=64; y:int=520
    show_headline:bool=True; show_background:bool=True; logo_file:str=""; logo_x:int=1020; logo_y:int=40; logo_size:int=220
@app.post("/compose/layers")
def compose_layers(frame:str,e:LayerEdit,fmt:str="jpg"):
    if e.show_background:
        p=DATA/Path(frame).name
        if not p.exists(): raise HTTPException(404,"frame not found")
        img=Image.open(p).convert("RGB").resize((1280,720))
    else:
        img=Image.new("RGB",(1280,720),(16,20,24))
    if e.logo_file:
        lp=DATA/Path(e.logo_file).name
        if lp.exists():
            lg=Image.open(lp).convert("RGBA"); lg.thumbnail((e.logo_size,e.logo_size)); img.paste(lg,(e.logo_x,e.logo_y),lg)
    if e.show_headline:
        d=ImageDraw.Draw(img)
        try: f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",e.font_size)
        except: f=ImageFont.load_default()
        d.text((e.x,e.y),e.headline,font=f,fill=e.text_color,stroke_width=5,stroke_fill="black")
    ext="png" if fmt=="png" else "jpg"; out=DATA/f"{uuid.uuid4().hex}.{ext}"; img.save(out)
    pid=uuid.uuid4().hex; c=_db(); c.execute("INSERT INTO projects VALUES(?,?)",(pid,e.json())); c.commit()
    return {"file":out.name,"project_id":pid,"width":1280,"height":720}
@app.post("/logo/upload")
async def logo_upload(logo:UploadFile=File(...)):
    raw=await logo.read(); name=f"logo-{uuid.uuid4().hex}.png"; (DATA/name).write_bytes(raw); return {"logo_file":name}

# --- M5 Quality analysis (heuristic, transparent) ---
@app.get("/analyse/{name}")
def analyse_thumb(name:str):
    p=DATA/Path(name).name
    if not p.exists(): raise HTTPException(404,"image not found")
    import cv2, numpy as np
    img=cv2.imread(str(p))
    if img is None: raise HTTPException(400,"invalid image")
    h,w=img.shape[:2]; gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    contrast=float(gray.std()); bright=float(gray.mean()); sharp=float(cv2.Laplacian(gray,cv2.CV_64F).var())
    edges=float(cv2.Canny(gray,50,150).mean())
    def clamp(v): return max(0,min(100,round(v)))
    scores={"readability":clamp(contrast*1.2),"contrast":clamp(contrast*1.5),"composition":clamp(100-abs(bright-128)/2),"hierarchy":clamp(sharp/5),"subject_visibility":clamp(100-edges*2),"brand_consistency":50}
    total=round(sum(scores.values())/len(scores))
    sugg=[]
    if contrast<40: sugg.append("Increase headline contrast — image contrast is low.")
    if bright<60: sugg.append("Image is dark — increase brightness.")
    if bright>200: sugg.append("Image is very bright — reduce brightness.")
    if edges>30: sugg.append("High visual clutter detected — simplify background.")
    if (w,h)!=(1280,720): sugg.append(f"Resolution is {w}x{h}, expected 1280x720.")
    return {"width":w,"height":h,"scores":scores,"total":total,"suggestions":sugg,"note":"Heuristic design score, not CTR prediction."}

# --- M6 URL import (direct video URLs only, no platform bypass) ---
import urllib.request
class UrlIn(BaseModel): url:str
@app.post("/video/url")
def video_url(u:UrlIn):
    from urllib.parse import urlparse
    p=urlparse(u.url); ext=Path(p.path).suffix.lower()
    if p.scheme not in ("http","https") or ext not in {".mp4",".mov",".webm"}:
        raise HTTPException(400,"Only direct MP4/MOV/WEBM URLs supported. YouTube/Instagram pages cannot be downloaded — upload the file instead.")
    vid=uuid.uuid4().hex; dest=DATA/f"{vid}{ext}"
    try:
        req=urllib.request.Request(u.url,headers={"User-Agent":"ThumbCraft/1.0"})
        with urllib.request.urlopen(req,timeout=30) as r, dest.open("wb") as out:
            size=0
            while chunk:=r.read(1024*1024):
                size+=len(chunk)
                if size>500*1024**2: dest.unlink(missing_ok=True); raise HTTPException(413,"file too large (500MB limit)")
                out.write(chunk)
    except HTTPException: raise
    except Exception as e: raise HTTPException(400,f"download failed: {e}")
    probe=subprocess.run(["ffprobe","-v","quiet","-print_format","json","-show_format",str(dest)],capture_output=True,text=True)
    try: dur=float(json.loads(probe.stdout)["format"]["duration"])
    except Exception: dest.unlink(missing_ok=True); raise HTTPException(400,"invalid media at URL")
    return {"file":dest.name,"duration":dur,"size":dest.stat().st_size}
