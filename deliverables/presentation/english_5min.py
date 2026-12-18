import json, subprocess, re
from pathlib import Path
P=Path(__file__).parent
PY='/Users/zicheng/.workbuddy/binaries/python/versions/3.13.12/bin/python3'
SDK='/Users/zicheng/.workbuddy/plugins/cache/workbuddy-builtin/skill-tencent-local-office-edit/0.0.1/edsdk.py'
SRC=str(P/'EVO-MAS_期末项目汇报版.pptx')
OUT=str(P/'EVO-MAS_English_5min_v2.pptx')
def call(tool, **kw):
    r=subprocess.run([PY,SDK,'call',tool,'--json',json.dumps(kw,ensure_ascii=False)],capture_output=True,text=True,check=True)
    try: d=json.loads(r.stdout)
    except ValueError:
        if r.stdout.strip().startswith('File saved to:'): return {'saved':r.stdout.strip()}
        raise RuntimeError(r.stdout+r.stderr)
    if d.get('error') or d.get('isError'): raise RuntimeError(d)
    return d
slides=[
 dict(title='EVO-MAS',seconds=20, subtitle='A Multi-Agent System for Collaborative Coding',
 script='Hello everyone. Our project is EVO-MAS, a multi-agent system for collaborative coding. It connects specialized agents through an explicit workflow, with shared files and human approval for sensitive actions. Today I will explain the architecture, walk through our demo, and summarize the evidence and remaining work.',source='Source: project implementation and course-readiness audit.'),
 dict(title='System Architecture',seconds=55,
 script='The system has three layers. First, users submit tasks through a web interface or the command line. A queue and worker manage execution and session state. Second, a coordinator delegates work to a coder, reviewer, or researcher. These roles can use the same HKGAI model; their differences come from prompts, context, and tool permissions. Third, the host provides controlled tools, role-specific workspaces, and separate memory. Within one session, actions run sequentially, while separate jobs can run concurrently. This makes the collaboration easier to trace: we can see who produced a file, who reviewed it, and what happens next.',source='Source: project audit; CollaborationSession and Web/worker design.'),
 dict(title='Key Implementation Features',seconds=50,
 script='Three implementation details are especially important. First, agents hand over actual files using explicit mappings. A reviewer receives the submitted artifact instead of guessing a path in another workspace. Second, human approval is tied to the exact input snapshot and is valid for one action. If the input changes, the previous approval does not apply. Third, each role has separate JSON memory with keyword retrieval. This is stored experience, not model training. We also distinguish review comments from real test execution. A convincing review is useful, but only an execution record can show that a program actually ran.',source='Source: project audit; artifact mapping, approval binding and role memory.'),
 dict(title='Demo Workflow',seconds=60,
 script='Our demo task is a small text-normalization function. It applies Unicode NFKC normalization, converts text using casefold, and collapses whitespace. For example, the full-width letters ABC and the German word shown here should become the lowercase output on the slide. This is expected behavior, not a new execution result. The coordinator gives the task to the coder. The coder returns the implementation and test files. The reviewer receives those files and checks both the behavior and edge cases, including empty input and mixed whitespace. The coordinator then summarizes the outcome. During a demonstration, we would inspect the handoff and approval record, and verify the exit code and output if execution is approved.',source='Source: planned normalization demo; example output is expected behavior.'),
 dict(title='Current Results',seconds=50,
 script='We currently have three kinds of evidence, and they should be interpreted separately. A historical web run recorded five model calls and two dispatches, taking about seventeen seconds. A separate Docker run returned exit code zero and reported that both tests passed. The project audit also recorded two thousand one hundred and ninety-four passing offline tests, with four skipped. These results support different parts of the implementation. They do not establish a task success rate, and they do not prove that the current demo has completed end to end. We still need a controlled comparison before claiming that multiple agents or memory improve performance.',source='Source: historical Web/Docker records; project audit dated 24 Nov 2026. Not rerun for this deck.'),
 dict(title='Limitations & Next Steps',seconds=35,
 script='Our main contribution is an implemented workflow for delegation, file handoff, human approval, and role-specific memory. The next step is to compare a single agent, multiple agents, and multiple agents with memory under the same budget. We will measure task completion, time, and token use, with repeated runs and a separate test set. End-to-end execution evidence and measurable memory benefits remain open. Thank you, and I welcome your questions.',source='Source: course requirements and project evaluation plan; comparison is not yet complete.')
]
BLUE='1A5AA9'; PALE='EAF3FC'; DARK='15283E'
def text(t,x,y,w,h,size=22,color=DARK):
    return dict(text=t,x=x,y=y,w=w,h=h,font_name='Arial',font_size=size,font_color=color)
def rect(x,y,w,h,color=PALE):
    return dict(shape_type='rect',x=x,y=y,w=w,h=h,fill_color=color)
# Reuse the actual file_id returned by the successful open_file call.
fid='/Users/zicheng/WorkBuddy/2026-11-19-13-46-17/outputs/EVO-MAS_期末项目汇报版/EVO-MAS_English_5min_v2.pptx'
info=call('slide_get_info',file_id=fid)
assert info['slide_count']==12,info
for i in range(11,5,-1): call('slide_remove_slide',file_id=fid,page_index=i)
for i,s in enumerate(slides):
    d=call('slide_get_page_info',file_id=fid,page_index=i)
    call('slide_get_notes_text',file_id=fid,page_index=i)
    ids=[x['id'] for x in d['shapes'] if x['type']!='picture']
    call('slide_remove_shapes',file_id=fid,page_index=i,shape_ids=ids)
    sh=[rect(0,0,107,84,BLUE),rect(134,83,769,2,BLUE),rect(134,89,769,1,BLUE),rect(54,497,852,1)]
    tx=[text(f'{i+1:02d}',15,18,77,48,33,'FFFFFF'),text(s['title'],134,23,690,49,27,BLUE),text(s['source'],54,505,780,25,9,'536477'),text(f'{i+1:02d} / 06',855,505,60,22,11,BLUE)]
    if i==0:
        tx += [text(s['subtitle'],70,157,810,88,34,BLUE),text('Final Project Presentation',70,277,810,40,24),text('Zhang Zicheng  |  21320881',70,337,810,34,21),text('Architecture  /  Demo  /  Results',70,408,810,30,19,BLUE)]
    elif i==1:
        for y,label,body in [(130,'ENTRY','Web / CLI  >  Queue & Worker  >  Session'),(228,'AGENTS','Coordinator  >  Coder / Reviewer / Researcher'),(326,'RESOURCES','Controlled tools  |  Workspaces  |  Role memory')]:
            sh += [rect(54,y,852,75)]
            tx += [text(label,68,y+13,133,42,16,BLUE),text(body,213,y+12,680,48,22)]
        tx += [text('Shared HKGAI backend; host-managed permissions and budgets.',66,433,828,40,20,BLUE)]
    elif i==2:
        for y,label,body in [(133,'File handoff','Explicit artifact mappings between agents'),(239,'Human approval','One action, bound to an exact input snapshot'),(345,'Role memory','Separate JSON stores with keyword retrieval')]:
            sh += [rect(54,y,852,82)]
            tx += [text(label,68,y+20,205,40,22,BLUE),text(body,294,y+20,595,46,22)]
        tx += [text('Review comments and test execution are different evidence.',66,448,828,32,19,BLUE)]
    elif i==3:
        tx += [text('Task: implement normalize_text(text: str)',65,121,830,40,25,BLUE),text('NFKC  >  casefold  >  collapse whitespace',65,170,830,36,22)]
        sh += [rect(54,224,852,84)]
        tx += [text('Expected example',68,231,220,28,16,BLUE),text('"  ＡＢＣ   Straße  "   >   "abc strasse"',68,264,810,36,23)]
        tx += [text('Coordinator  >  Coder  >  Reviewer  >  Coordinator',65,337,830,44,23,BLUE),text('Inspect: files handed over, review feedback, approval record',65,397,830,36,20),text('If executed: verify the exit code and captured output',65,444,830,31,20)]
    elif i==4:
        for y,label,body in [(130,'Historical Web run','5 calls  |  2 dispatches  |  ~17 seconds'),(229,'Separate Docker run','Exit code 0  |  "both tests passed"'),(328,'Offline engineering tests','2,194 passed  |  4 skipped')]:
            sh += [rect(54,y,852,78)]
            tx += [text(label,68,y+11,810,28,17,BLUE),text(body,68,y+39,810,34,24)]
        tx += [text('These are separate records, not a benchmark success rate.',66,443,828,40,20,BLUE)]
    else:
        tx += [text('Implemented',65,128,820,32,22,BLUE),text('Delegation, file handoff, approval and role memory',65,170,830,44,23)]
        sh += [rect(54,239,852,102)]
        tx += [text('Planned comparison',68,247,810,28,18,BLUE),text('Single agent  /  Multi-agent  /  Multi-agent + memory',68,284,810,43,22)]
        tx += [text('Measure completion, time and tokens under the same budget.',65,366,830,36,20),text('Still needed: end-to-end evidence and measured memory gains.',65,409,830,36,20),text('Thank you  /  Q&A',65,457,830,31,21,BLUE)]
    call('slide_add_shapes',file_id=fid,page_index=i,shapes=sh)
    call('slide_add_texts',file_id=fid,page_index=i,texts=tx)
    note=f"TARGET: {s['seconds']} seconds\n\nSCRIPT\n{s['script']}\n\n{s['source']}"
    call('slide_set_notes_text',file_id=fid,page_index=i,text=note)
    print('Completed slide',i+1,flush=True)
call('save_file',file_id=fid)
(P/'english_content.json').write_text(json.dumps(slides,ensure_ascii=False,indent=2))
words=sum(len(re.findall(r"\b[\w'-]+\b",s['script'])) for s in slides)
script=['EVO-MAS | Five-minute presentation script','Six slides. Target speaking time: 4 min 30 sec. Allow 30 sec for pauses and transitions.',f'Spoken script: {words} words. Timing is an estimate; rehearse aloud.','The five-minute version is a narrated walkthrough, not a live model run.','']
for i,s in enumerate(slides): script += [f"SLIDE {i+1} — {s['title']} ({s['seconds']} seconds)",s['script'],'']
(P/'EVO-MAS_English_Speaker_Script.txt').write_text('\n'.join(script))
print('WORDS',words,'FILE',OUT,flush=True)
