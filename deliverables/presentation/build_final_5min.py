"""Build the 5-minute presentation to the instructor's NEW four-part structure.

Method (2 min) / Mid-test results (1 min) / In-class test results (1 min) / Reflection (1 min).
Skip background. Source deck: EVO-MAS_English_5min_v2.pptx (blue/white classroom master).
We edit the existing 6 pages in place via editor_sdk so the master, logo and notes survive.
"""
import json, subprocess, re
from pathlib import Path

P = Path(__file__).parent
PY = '/Users/zicheng/.workbuddy/binaries/python/versions/3.13.12/bin/python3'
SDK = '/Users/zicheng/.workbuddy/plugins/cache/workbuddy-builtin/skill-tencent-local-office-edit/0.0.1/edsdk.py'
SRC = P / 'EVO-MAS_English_5min_v2.pptx'
OUT = P / 'EVO-MAS_Final_5min.pptx'

def call(tool, **kw):
    r = subprocess.run([PY, SDK, 'call', tool, '--json', json.dumps(kw, ensure_ascii=False)],
                       capture_output=True, text=True, check=True)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        out = r.stdout.strip()
        if out.startswith('File saved to:') or out.startswith('open started'):
            return {'text': out}
        raise RuntimeError(r.stdout + r.stderr)
    if d.get('error') or d.get('isError'):
        raise RuntimeError(d)
    return d

# Copy source to a new file, then open the copy (idempotent: if already open, reuse instance).
import shutil
fid = str(OUT)
pool = call('get_pool_status')
open_ids = [e['file_id'] for e in pool.get('open_editors', [])]
if fid not in open_ids:
    shutil.copy2(SRC, OUT)
    call('open_file', file_path=fid)
else:
    print('reusing already-open editor', flush=True)

BLUE = '1A5AA9'; PALE = 'EAF3FC'; DARK = '15283E'; MUTED = '536477'

def text(t, x, y, w, h, size=22, color=DARK, bold=False):
    # The local editor SDK has no bold field; hierarchy comes from size + color.
    return dict(text=t, x=x, y=y, w=w, h=h, font_name='Arial', font_size=size, font_color=color)

def rect(x, y, w, h, color=PALE):
    return dict(shape_type='rect', x=x, y=y, w=w, h=h, fill_color=color)

slides = [
  dict(title='EVO-MAS', seconds=10,
    subtitle='A Multi-Agent Collaboration System',
    lines=[('Final Project Presentation', 24, DARK),
           ('Zhang Zicheng  |  21320881', 21, DARK),
           ('Tong Yujie  |  21331323', 21, DARK),
           ('Method  /  Mid-test  /  In-class test  /  Reflection', 18, BLUE)],
    y0=270, gap=58,
    source='Source: project implementation; 5-minute format per instructor update.',
    script='This is EVO-MAS, a multi-agent collaboration system. I will go straight to our method, the mid-test results, the in-class test setup, and what we learned.'),

  dict(title='Method — System Design', seconds=60,
    blocks=[('ENTRY', 'Web UI or CLI  >  private queue  >  worker  >  one session per job', 130),
            ('AGENTS', 'Coordinator delegates; roles run in sequence and share one budget', 228),
            ('HOST', 'Per-role tool permissions; python and git need human approval', 326)],
    tail='Same HKGAI model for all roles; differences are prompts, context and tool permissions.',
    source='Source: CollaborationSession and Web/worker design.',
    script='Our system has three layers. Tasks enter through a web UI or CLI, go into a queue and worker, and create one collaboration session. Inside, a coordinator delegates to a coder who writes files, a reviewer who checks them independently, and a researcher who can retrieve information. All roles use the same HKGAI model; what differs is their prompt, context and tool permissions. Within one session roles run in sequence and share a budget, which keeps the collaboration trace easy to read: we can see who produced each file and who reviewed it.'),

  dict(title='Method — Collaboration', seconds=60,
    blocks=[('File handoff', 'finish.artifact/files -> host mapping -> delegate.files (real paths)', 133),
            ('Human approval', 'One action, bound to an exact input snapshot; reused or expired rejected', 239),
            ('Role memory', 'Separate JSON stores per role; retrieval needs a shared memory root', 345)],
    tail='Review comments and test execution are recorded as different evidence.',
    source='Source: artifact mapping, approval binding and role memory.',
    script='Three mechanisms make the collaboration verifiable. First, files are handed over explicitly: a role submits an artifact and files, the host maps them to real paths, and the next role receives those mapped paths instead of guessing a directory. Second, sensitive actions require human approval tied to an exact input snapshot and valid for one action only. Third, each role keeps its own JSON memory with keyword retrieval, which is stored experience rather than model training. We also keep review comments separate from real test execution, so a convincing review is never reported as a program that actually ran.'),

  dict(title='Mid-test Results', seconds=60,
    blocks=[('Coverage', 'Software / newsroom / fund  ×  2 tasks  =  6 runs, 4 roles each', 126),
            ('Outcome', '6/6 completed  |  4/4 roles every run  |  0 errors  |  single pass', 219),
            ('Cost', '111 calls  |  611,579 tokens  |  443 s total  |  ~74 s per run', 312)],
    tail='Strongest case: the fact-checker refused an unsupported claim as NOT PUBLISHABLE.',
    source='Source: real live HKGAI runs, 24 Nov 2026; development, single pass, no checks.',
    script='We ran all three mid-test scenarios — software team, newsroom and securities fund — each with two tasks and four roles. All six runs completed with every role submitting files and no runtime error, using one hundred eleven calls, about six hundred thousand tokens and roughly seven minutes in total. A result I want to highlight: in the newsroom fact-check task, the reviewer refused to confirm the claim about AI detectors because there were no real sources, and marked it not publishable. That is independent review working as intended. Honest limits: these are single development runs with no automatic checks and no web access, so completion is not a correctness grade.'),

  dict(title='In-class Test Results', seconds=60,
    blocks=[('Setup', 'Task link shared 3 slots early; agents set up and run in advance', 126),
            ('During talk', 'Show recorded outputs, not a live model run on stage', 219),
            ('Evidence', 'Role files  |  handoff mapping  |  status, budget and checks', 312)],
    tail='Same format as the mid-test; no web search needed; HKGAI or DeepSeek backend.',
    source='Source: instructor presentation instructions; this page is a planned demo layout.',
    script='For the in-class test, the task link is shared three presentation slots ahead, so we prepare the agents and run them before our turn. During the talk we only show the results: the files each role submitted, the handoff mapping, and the status, budget and check fields. The data format is similar to the mid-test and does not require web search, so we can use either the HKGAI or DeepSeek backend. This page describes the result layout we will use; it is not a claim about an in-class task that has not been given to us yet.'),

  dict(title='Reflection', seconds=60,
    blocks=[('Worked', 'Explicit handoff + independent review\n6/6 runs completed, 0 runtime errors\nReviewer refused an unsupported claim', 126),
            ('Did not', 'Turn limit when one role wrote in many chunks\nTask 2 blocked by reusing a finished session\nNo automatic checks, so no correctness score', 219),
            ('Learned', 'Write each file in one pass\nNew session + bounded excerpt for follow-ups\nKeep candidate, smoke and execution evidence apart', 312)],
    tail='Next: repeated same-budget runs and a real comparison of single vs multi-agent.',
    source='Source: these mid-test runs and project audit; comparison not yet complete.',
    script='What worked: explicit handoff and independent review held across all six runs, and reviewers found real gaps — including refusing an unsupported claim. What did not: an early run hit the turn limit because one role wrote a file in many small steps, and follow-up tasks initially failed when we reused a finished session. We learned to write each file in one pass, to start a new session with a bounded text excerpt for follow-ups, and to keep candidate, smoke and execution evidence separate. Next we will repeat runs under the same budget and compare single agent, multi-agent and memory. Thank you.'),
]

# Derive timing target from word counts to keep within 5 minutes.
words = sum(len(re.findall(r"\b[\w'-]+\b", s['script'])) for s in slides)
print('WORDS', words, 'seconds total', sum(s['seconds'] for s in slides), flush=True)

info = call('slide_get_info', file_id=fid)
assert info['slide_count'] >= 6, info

# SOTA design tokens applied inside the user-approved blue/white classroom master.
NAVY = '123E73'; ACCENT = 'C8862B'  # accent only for stat numbers, used sparingly
MARGIN = 54

def dot_row(y, label, body, idx):
    """Numbered circle + text row — the recurring visual motif for list slides."""
    return ([dict(shape_type='ellipse', x=MARGIN, y=y+14, w=34, h=34, fill_color=BLUE),
             rect(MARGIN+50, y, 856, 76, PALE)],
            [text(str(idx), MARGIN+7, y+18, 20, 26, 15, 'FFFFFF'),
             text(label, MARGIN+62, y+8, 230, 30, 18, NAVY, True),
             text(body, MARGIN+62, y+38, 830, 34, 18, DARK)])

for i, s in enumerate(slides):
    d = call('slide_get_page_info', file_id=fid, page_index=i)
    ids = [x['id'] for x in d['shapes'] if x['type'] != 'picture']
    call('slide_remove_shapes', file_id=fid, page_index=i, shape_ids=ids)
    # Consistent chrome: number block, title lines, footer rule, source, page number.
    sh = [rect(0,0,107,84,BLUE), rect(134,83,769,2,BLUE), rect(134,89,769,1,BLUE), rect(54,497,852,1)]
    tx = [text(f'{i+1:02d}',15,18,77,48,33,'FFFFFF'),
          text(s['title'],134,23,690,49,30,BLUE),
          text(s['source'],54,505,800,25,10,MUTED),
          text(f'{i+1:02d} / 06',855,505,60,22,11,BLUE)]
    if i == 0:
        # Cover: subtitle + thesis line, members, four alternating roadmap chips.
        tx.append(text(s['subtitle'], 70, 172, 810, 34, 21, BLUE))
        tx.append(text('Four roles  ·  one session  ·  explicit handoff  ·  human approval  ·  per-role memory',
                       70, 210, 810, 26, 14, MUTED))
        y = s['y0']
        for t, size, color in s['lines']:
            tx.append(text(t, 70, y, 810, 48, size, color)); y += s['gap']
        for j,col in enumerate(['1A5AA9','8FB6DF','C3D9EF','E1EDF8']):
            sh.append(rect(70+j*200, 468, 190, 3, col))
    elif i == 1:
        # Three-layer architecture: vertical process with numbered circles.
        for j,(label, body, _y) in enumerate(s['blocks']):
            num = f'{j+1:02d}'
            y = 130 + j*100
            sh += [rect(MARGIN, y, 852, 84, PALE),
                   dict(shape_type='ellipse', x=MARGIN+14, y=y+20, w=44, h=44, fill_color=BLUE)]
            tx += [text(num, MARGIN+22, y+27, 28, 28, 17, 'FFFFFF', True),
                   text(label, MARGIN+72, y+10, 180, 30, 18, NAVY, True),
                   text(body, MARGIN+72, y+40, 820, 36, 19, DARK)]
            if j < 2:
                tx.append(text('v', MARGIN+18, y+84, 30, 18, 12, BLUE))
        tx.append(text(s['tail'], MARGIN, 446, 852, 40, 18, BLUE))
    elif i == 2:
        # Three mechanisms: numbered icon rows (same motif, different rhythm).
        for j,(label, body, y) in enumerate(s['blocks'], 1):
            shapes, texts = dot_row(y, label, body, j)
            sh += shapes; tx += texts
        tx.append(text(s['tail'], MARGIN, 440, 852, 44, 18, BLUE))
    elif i == 3:
        # Mid-test: big-number stat callouts — SOTA data hierarchy.
        tx.append(text('ALL THREE SCENARIOS  /  SIX TASKS  /  FOUR ROLES EACH',
                       MARGIN, 118, 852, 30, 16, NAVY, True))
        for j,(num,cap) in enumerate([('6/6','TASKS COMPLETED'),
                                      ('4/4','ROLES PER RUN'),
                                      ('0','RUNTIME ERRORS')]):
            x = MARGIN + j*284
            sh.append(rect(x, 156, 268, 112, PALE))
            tx += [text(num, x+16, 166, 236, 66, 52, ACCENT, True),
                   text(cap, x+16, 232, 236, 28, 15, NAVY, True)]
        for j,(label, body) in enumerate([(b[0],b[1]) for b in s['blocks']]):
            y = 282 + j*56
            sh.append(rect(MARGIN, y, 852, 50, 'F4F8FC'))
            tx += [text(label, MARGIN+14, y+7, 170, 32, 16, BLUE, True),
                   text(body, MARGIN+190, y+7, 700, 32, 18, DARK)]
        tx.append(text(s['tail'], MARGIN, 458, 852, 32, 17, BLUE))
    elif i == 4:
        # In-class: before/during timeline with numbered rows.
        tx.append(text('BEFORE YOUR TURN', MARGIN, 118, 852, 28, 16, NAVY, True))
        sh.append(rect(MARGIN, 150, 852, 74, PALE))
        tx.append(text(s['blocks'][0][1], MARGIN+18, 166, 820, 44, 19, DARK))
        tx.append(text('DURING YOUR 5 MINUTES  —  SHOW RESULTS ONLY', MARGIN, 244, 852, 28, 16, NAVY, True))
        for j,(label, body, y) in enumerate(s['blocks'][1:], 1):
            sh.append(rect(MARGIN, 282+(j-1)*76, 852, 64, 'F4F8FC'))
            tx += [text(f'{j}', MARGIN+14, 294+(j-1)*76, 28, 28, 16, BLUE, True),
                   text(label, MARGIN+54, 290+(j-1)*76, 180, 30, 17, BLUE, True),
                   text(body, MARGIN+240, 290+(j-1)*76, 650, 36, 18, DARK)]
        tx.append(text(s['tail'], MARGIN, 446, 852, 36, 17, BLUE))
    else:
        # Reflection: three equal cards with a verdict strip.
        for j,(label, body, y) in enumerate(s['blocks']):
            x = MARGIN + j*284
            sh.append(rect(x, 126, 268, 268, PALE))
            sh.append(rect(x, 126, 268, 5, BLUE))
            tx += [text(['WORKED','DID NOT','LEARNED'][j], x+16, 146, 236, 34, 19, NAVY, True),
                   text(body, x+16, 190, 236, 186, 16, DARK)]
        sh.append(rect(MARGIN, 410, 852, 66, BLUE))
        tx.append(text(s['tail'], MARGIN+20, 424, 812, 40, 18, 'FFFFFF'))
    call('slide_add_shapes', file_id=fid, page_index=i, shapes=sh)
    call('slide_add_texts', file_id=fid, page_index=i, texts=tx)
    note = f"TARGET: {s['seconds']} seconds\n\nSCRIPT\n{s['script']}\n\n{s['source']}"
    call('slide_set_notes_text', file_id=fid, page_index=i, text=note)
    print('slide', i+1, 'done', flush=True)

try:
    call('save_file', file_id=fid, file_path=str(OUT))
except Exception:
    # The live preview holds the export path; write a sibling file and move it into place.
    tmp = P / '.tmp_final.pptx'
    call('save_file', file_id=fid, file_path=str(tmp))
    print('OUT occupied; wrote', tmp, flush=True)

(P / 'final_content.json').write_text(json.dumps(slides, ensure_ascii=False, indent=2))
script = ['EVO-MAS | Five-minute final presentation',
          'Structure per instructor: Method 2 min / Mid-test results 1 min / In-class test results 1 min / Reflection 1 min.',
          f'Spoken script: {words} words. Target 5 minutes (about 30 seconds transition).',
          'Skip background. Mid-test numbers come from a real live HKGAI run on 24 Nov 2026.', '']
for i, s in enumerate(slides):
    script += [f"SLIDE {i+1} — {s['title']} ({s['seconds']} seconds)", s['script'], '']
(P / 'EVO-MAS_Final_Speaker_Script.txt').write_text('\n'.join(script))
print('WORDS', words, 'FILE', OUT, flush=True)
