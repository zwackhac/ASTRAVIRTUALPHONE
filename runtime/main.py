import os, re, secrets, subprocess, tempfile
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, File, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

app = FastAPI(title="AstraVirtualPhone Android Runtime", version="0.1.0")
TOKEN = os.environ.get("RUNTIME_TOKEN", "")
ADB_SOCKET = os.environ.get("ADB_SERVER_SOCKET", "").strip()
UPLOADS = Path("/tmp/astra-apks")
UPLOADS.mkdir(parents=True, exist_ok=True)
UI = Path(__file__).with_name("ui.html")
MAX_APK = 300 * 1024 * 1024

class Tap(BaseModel):
    x: int = Field(ge=0, le=10000)
    y: int = Field(ge=0, le=10000)
class Swipe(BaseModel):
    x1: int = Field(ge=0, le=10000); y1: int = Field(ge=0, le=10000)
    x2: int = Field(ge=0, le=10000); y2: int = Field(ge=0, le=10000)
    duration_ms: int = Field(default=300, ge=50, le=5000)
class Key(BaseModel):
    key: Literal["HOME","BACK","ENTER","MENU","POWER","VOLUME_UP","VOLUME_DOWN"]
class Text(BaseModel):
    text: str = Field(min_length=1, max_length=256)
class Package(BaseModel):
    package_name: str = Field(min_length=3, max_length=255)

def auth(value):
    if not TOKEN or TOKEN == "replace-with-a-long-random-token":
        raise HTTPException(503, "Set a strong RUNTIME_TOKEN")
    if not value or not secrets.compare_digest(value, TOKEN):
        raise HTTPException(401, "Invalid runtime token")
def run_adb(*args, timeout=30):
    env=os.environ.copy()
    if ADB_SOCKET: env["ADB_SERVER_SOCKET"]=ADB_SOCKET
    try: p=subprocess.run(["adb",*args],capture_output=True,timeout=timeout,env=env)
    except FileNotFoundError: raise HTTPException(503,"ADB platform-tools unavailable")
    except subprocess.TimeoutExpired: raise HTTPException(504,"ADB command timed out")
    if p.returncode: raise HTTPException(502,p.stderr.decode(errors="replace")[-1200:])
    return p
def devices():
    lines=run_adb("devices").stdout.decode(errors="replace").splitlines()[1:]
    return [x.split()[0] for x in lines if len(x.split())>1 and x.split()[1]=="device"]
def device_id(requested):
    found=devices()
    if requested:
        if requested not in found: raise HTTPException(404,"Device is not connected/authorized")
        return requested
    if not found: raise HTTPException(503,"No authorized Android emulator connected")
    if len(found)>1: raise HTTPException(409,"Select a device_id; multiple devices are connected")
    return found[0]
def adb_for(d,*args,timeout=30): return run_adb("-s",d,*args,timeout=timeout)

@app.get("/")
def dashboard():
    if not UI.is_file(): raise HTTPException(503,"Dashboard file missing")
    return FileResponse(UI,media_type="text/html")
@app.get("/health")
def health(): return {"ok":True,"service":"astra-android-runtime","version":"0.1.0"}
@app.get("/devices")
def list_devices(x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); return {"devices":devices()}
@app.get("/apps")
def list_apps(device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); d=device_id_fn=device_id
    d=device_id_fn if d and d in devices() else (device_id(None) if not d else device_id_fn)
    if d not in devices(): raise HTTPException(404,"Device not connected")
    raw=adb_for(d,"shell","pm","list","packages","-3").stdout.decode(errors="replace")
    names=sorted({line.removeprefix("package:").strip() for line in raw.splitlines() if line.startswith("package:")})
    return {"device":d,"packages":names,"count":len(names)}
@app.post("/install")
async def install(file:UploadFile=File(...),device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token)
    if not file.filename or not file.filename.lower().endswith(".apk"): raise HTTPException(400,"Upload an .apk file")
    d=device_id_fn(device_id); fd,name=tempfile.mkstemp(suffix=".apk",dir=UPLOADS); size=0
    try:
        with os.fdopen(fd,"wb") as out:
            while chunk:=await file.read(1024*1024):
                size+=len(chunk)
                if size>MAX_APK: raise HTTPException(413,"APK exceeds 300 MB")
                out.write(chunk)
        result=adb_for(d,"install","-r",name,timeout=240)
        return {"device":d,"result":result.stdout.decode(errors="replace").strip() or "Install complete"}
    finally:
        Path(name).unlink(missing_ok=True); await file.close()
@app.get("/screenshot")
def screenshot(device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); d=device_id_fn(device_id); data=adb_for(d,"exec-out","screencap","-p").stdout
    if not data.startswith(b"\x89PNG\r\n\x1a\n"): raise HTTPException(502,"Invalid screenshot data")
    return Response(data,media_type="image/png",headers={"Cache-Control":"no-store"})
@app.post("/control/tap")
def tap(req:Tap,device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); d=device_id_fn(device_id); adb_for(d,"shell","input","tap",str(req.x),str(req.y)); return {"ok":True,"action":"tap"}
@app.post("/control/swipe")
def swipe(req:Swipe,device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); d=device_id_fn(device_id); adb_for(d,"shell","input","swipe",str(req.x1),str(req.y1),str(req.x2),str(req.y2),str(req.duration_ms)); return {"ok":True,"action":"swipe"}
@app.post("/control/key")
def key(req:Key,device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); d=device_id_fn(device_id); adb_for(d,"shell","input","keyevent","KEYCODE_"+req.key if req.key not in ("VOLUME_UP","VOLUME_DOWN") else "KEYCODE_"+req.key); return {"ok":True,"action":"key","key":req.key}
@app.post("/control/text")
def type_text(req:Text,device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token)
    if not re.fullmatch(r"[A-Za-z0-9 .,!?@#_+\-]+",req.text): raise HTTPException(422,"Unsupported characters")
    d=device_id_fn(device_id); adb_for(d,"shell","input","text",req.text.replace(" ","%s")); return {"ok":True,"action":"text"}
@app.post("/apps/launch")
def launch(req:Package,device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); d=device_id_fn(device_id)
    if not re.fullmatch(r"[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)+",req.package_name): raise HTTPException(422,"Invalid package name")
    result=adb_for(d,"shell","monkey","-p",req.package_name,"-c","android.intent.category.LAUNCHER","1")
    return {"ok":True,"device":d,"package_name":req.package_name,"output":result.stdout.decode(errors="replace")[-500:]}
@app.post("/apps/stop")
def stop(req:Package,device_id:str|None=Query(default=None),x_runtime_token:str|None=Header(default=None)):
    auth(x_runtime_token); d=device_id_fn(device_id)
    if not re.fullmatch(r"[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)+",req.package_name): raise HTTPException(422,"Invalid package name")
    adb_for(d,"shell","am","force-stop",req.package_name); return {"ok":True,"action":"force-stop","package_name":req.package_name}
