import os

os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import uuid, subprocess, shutil, re
from faster_whisper import WhisperModel
app=FastAPI()
root=Path(__file__).parent
media=root/'media'; media.mkdir(exist_ok=True)
model=None
app.mount('/media',StaticFiles(directory=media),name='media')
@app.get('/')
def home(): return FileResponse(root/'index.html')
@app.post('/upload')
def upload(file:UploadFile=File(...)):
    key=uuid.uuid4().hex
    p=media/(key+'.mp4')
    with p.open('wb') as f: shutil.copyfileobj(file.file,f)
    return {'id':key,'url':'/media/'+p.name}
def source(key):
    if not re.fullmatch('[a-f0-9]{32}',key): raise HTTPException(400,'Invalid ID')
    p=media/(key+'.mp4')
    if not p.exists(): raise HTTPException(404,'Video missing')
    return p
@app.post('/transcribe/{key}')
def transcribe(key:str):
    global model
    p=source(key)
    if model is None: model=WhisperModel('base',device='cpu',compute_type='int8')
    segments,_=model.transcribe(str(p),word_timestamps=True,vad_filter=True)
    return [{'text':w.word.strip(),'start':w.start,'end':w.end} for s in segments for w in (s.words or [])]
def stamp(t):
    n=max(0,round(float(t)*100)); return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'
def col(s):
    if not re.fullmatch('#[0-9a-fA-F]{6}',s): return '&H00FFFFFF'
    return '&H00'+s[5:7]+s[3:5]+s[1:3]
@app.post('/export/{key}')
def export(key:str,data:dict):
    p=source(key); s=data['style']; words=data['words']; font=s['font'] if s['font'] in ['Arial','Impact','Arial Black','Georgia'] else 'Arial'
    size=max(10,min(150,int(s['size']))); y=max(0,min(100,int(s['position']))); outline=max(0,min(10,int(s['outline']))); shadow=2 if s['shadow'] else 0
    header=f'''[Script Info]\nScriptType: v4.00+\nPlayResX: 384\nPlayResY: 384\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Default,{font},{size},{col(s['color'])},&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},{shadow},5,10,10,10,1\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'''
    lines=[]
    for w in words:
        start=float(w['start']); end=float(w['end'])
        if end<=start: continue
        text=str(w['text']).replace('\\','').replace('{','').replace('}','').replace('\n',' ')
        if s['upper']: text=text.upper()
        pos=r'\pos(192,'+str(round(y*3.84))+')'
        effects={'Pop':r'\fscx40\fscy40\t(0,90,\fscx115\fscy115)\t(90,150,\fscx100\fscy100)','Bounce':r'\fscx70\fscy70\t(0,100,\fscx130\fscy130)\t(100,200,\fscx100\fscy100)','Fade':r'\fad(100,60)','None':''}
        if s['animation']=='Slide': pos=r'\move(192,'+str(round(y*3.84)+20)+',192,'+str(round(y*3.84))+',0,150)'
        lines.append(f'Dialogue: 0,{stamp(start)},{stamp(end)},Default,,0,0,0,,{{{pos}{effects.get(s["animation"],"")}}}{text}')
    ass=media/(key+'.ass'); ass.write_text(header+'\n'.join(lines),encoding='utf-8-sig'); out=media/(key+'-captioned.mp4')
    try: subprocess.run(['ffmpeg','-y','-i',p.name,'-vf','ass='+ass.name,'-c:v','libx264','-crf','20','-preset','fast','-c:a','aac','-movflags','+faststart',out.name],cwd=media,check=True,capture_output=True)
    except subprocess.CalledProcessError as e: raise HTTPException(500,e.stderr.decode(errors='replace')[-1500:])
    return {'url':'/media/'+out.name}
