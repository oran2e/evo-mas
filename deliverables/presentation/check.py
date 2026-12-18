from pathlib import Path
from xml.etree import ElementTree as E
import zipfile,json,re
P=Path(__file__).parent
z=zipfile.ZipFile(P/'EVO-MAS_期末项目汇报版.pptx')
ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
slides=sorted([n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',n)],key=lambda x:int(re.search(r'(\d+)\.xml',x).group(1)))
notes=sorted([n for n in z.namelist() if re.fullmatch(r'ppt/notesSlides/notesSlide\d+.xml',n)],key=lambda x:int(re.search(r'(\d+)\.xml',x).group(1)))
expected=json.loads((P/'notes.json').read_text())['notes']
out={'slides':len(slides),'notes':len(notes),'note_matches':0,'logos':0,'outside':[],'text_overlaps':[],'pages':[]}
note_texts=[''.join(e.text or '' for e in E.fromstring(z.read(n)).findall('.//a:t',ns)) for n in notes]
for text in expected:
    if any(text in actual for actual in note_texts): out['note_matches']+=1
for i,n in enumerate(slides):
    root=E.fromstring(z.read(n)); out['logos']+=len(root.findall('.//p:pic',ns)); texts=[]
    for s in root.findall('.//p:sp',ns):
        t=''.join(e.text or '' for e in s.findall('.//a:t',ns)); tr=s.find('.//a:xfrm',ns)
        if tr is None: continue
        o=tr.find('a:off',ns); e=tr.find('a:ext',ns)
        x,y,w,h=[float(v)/12700 for v in (o.get('x'),o.get('y'),e.get('cx'),e.get('cy'))]
        if x<-.1 or y<-.1 or x+w>960.1 or y+h>540.1: out['outside'].append([i+1,t[:50],x,y,w,h])
        if t: texts.append((t,x,y,w,h))
    for a,s in enumerate(texts):
        for b in texts[a+1:]:
            if min(s[1]+s[3],b[1]+b[3])-max(s[1],b[1])>.5 and min(s[2]+s[4],b[2]+b[4])-max(s[2],b[2])>.5: out['text_overlaps'].append([i+1,s[0][:45],b[0][:45]])
    out['pages'].append({'page':i+1,'text_count':len(texts),'texts':[t[0] for t in texts]})
(P/'validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!='pages'},ensure_ascii=False,indent=2))
