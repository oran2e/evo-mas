import json,subprocess
from pathlib import Path
P=Path(__file__).parent
PY='/Users/zicheng/.workbuddy/binaries/python/versions/3.13.12/bin/python3'
SDK='/Users/zicheng/.workbuddy/plugins/cache/workbuddy-builtin/skill-tencent-local-office-edit/0.0.1/edsdk.py'
fid=str(P/'EVO-MAS_期末项目汇报版.pptx')
def call(tool,**kw):
 r=subprocess.run([PY,SDK,'call',tool,'--json',json.dumps(dict(file_id=fid,**kw),ensure_ascii=False)],capture_output=True,text=True,check=True)
 if 'error' in r.stdout.lower(): raise RuntimeError(r.stdout)
 return r.stdout
print(call('slide_get_info'))
for i in range(12):
 d=json.loads(call('slide_get_page_info',page_index=i))
 pics=[s for s in d['shapes'] if s['type']=='picture']
 if len(pics)==2: call('slide_remove_shapes',page_index=i,shape_ids=[pics[0]['id']])
 if i:
  footer=[s for s in d['shapes'] if s.get('text','').strip() and s.get('x',0)==54 and s.get('y',0)>500]
  if len(footer)!=1: raise RuntimeError(footer)
  call('slide_set_shape_properties',page_index=i,shape_id=footer[0]['id'],w=780)
 print('Checked',i+1,flush=True)
print(call('save_file'))
