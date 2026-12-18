from pathlib import Path
from xml.etree import ElementTree as E
import zipfile,json,re,posixpath
P=Path(__file__).parent
z=zipfile.ZipFile(P/'EVO-MAS_English_5min_v2.pptx')
ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
data=json.loads((P/'english_content.json').read_text())
slides=sorted([n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',n)],key=lambda x:int(re.search(r'(\d+)\.xml',x).group(1)))
out={'slides':len(slides),'notes_matched':0,'logos':0,'outside':[],'text_overlaps':[],'chinese_text':[],'script_words':sum(len(re.findall(r"\b[\w'-]+\b",s['script'])) for s in data)}
for i,n in enumerate(slides):
 root=E.fromstring(z.read(n)); out['logos']+=len(root.findall('.//p:pic',ns)); texts=[]
 rel=E.fromstring(z.read(posixpath.join(posixpath.dirname(n),'_rels',posixpath.basename(n)+'.rels')))
 target=next(e.get('Target') for e in rel if e.get('Type','').endswith('/notesSlide'))
 actual=''.join(e.text or '' for e in E.fromstring(z.read(posixpath.normpath(posixpath.join('ppt/slides',target)))).findall('.//a:t',ns))
 assert data[i]['script'] in actual,(i,actual)
 out['notes_matched']+=1
 for s in root.findall('.//p:sp',ns):
  t=''.join(e.text or '' for e in s.findall('.//a:t',ns)); tr=s.find('.//a:xfrm',ns)
  if re.search('[\u4e00-\u9fff]',t):out['chinese_text'].append([i+1,t])
  if tr is None:continue
  o=tr.find('a:off',ns); e=tr.find('a:ext',ns)
  x,y,w,h=[float(v)/12700 for v in (o.get('x'),o.get('y'),e.get('cx'),e.get('cy'))]
  if x<-.1 or y<-.1 or x+w>960.1 or y+h>540.1:out['outside'].append([i+1,t,x,y,w,h])
  if t:texts.append((t,x,y,w,h))
 for a,s in enumerate(texts):
  for b in texts[a+1:]:
   if min(s[1]+s[3],b[1]+b[3])-max(s[1],b[1])>.5 and min(s[2]+s[4],b[2]+b[4])-max(s[2],b[2])>.5:out['text_overlaps'].append([i+1,s[0],b[0]])
assert len(slides)==6
assert out['notes_matched']==6 and out['logos']==6
assert not out['outside'] and not out['text_overlaps'] and not out['chinese_text'],out
(P/'english_validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False,indent=2))
