import json, subprocess
from pathlib import Path
P=Path(__file__).parent
PY='/Users/zicheng/.workbuddy/binaries/python/versions/3.13.12/bin/python3'
SDK='/Users/zicheng/.workbuddy/plugins/cache/workbuddy-builtin/skill-tencent-local-office-edit/0.0.1/edsdk.py'
fid=str(P/'EVO-MAS_期末项目汇报版.pptx')
def call(tool, **kw):
    r=subprocess.run([PY,SDK,'call',tool,'--json',json.dumps(dict(file_id=fid,**kw),ensure_ascii=False)],capture_output=True,text=True,check=True)
    if 'error' in r.stdout.lower() or 'exception' in r.stdout.lower():
        raise RuntimeError(r.stdout)
    return r.stdout
notes=json.loads((P/'notes.json').read_text())
for i,n in enumerate(notes['notes']):
    call('slide_add_notes',page_index=i,text=n)
    x,y,w,h=(75,26,70,93) if i==0 else (1142,10,55,73)
    call('slide_add_image',page_index=i,x=x*.75,y=y*.75,w=w*.75,h=h*.75,image=str(P/'assets/hkust.png'))
    print('Completed notes and logo',i+1,flush=True)
print(call('save_file'))
