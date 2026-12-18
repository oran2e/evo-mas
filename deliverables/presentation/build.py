from pathlib import Path
import json, html
P=Path(__file__).parent
BLUE='#1A5AA9'; PALE='#EAF3FC'; DARK='#15283E'; WHITE='#FFFFFF'
notes=[]; titles=[]
def box(c='',**s): return '<Box style={'+json.dumps(s)+'}>'+c+'</Box>'
def txt(t,x,y,w,h,size=28,color=DARK,bold=False,align='left'):
    s=dict(position='absolute',left=x,top=y,width=w,height=h,fontFamily='PingFang SC',fontSize=size,color=color,fontWeight='bold' if bold else 'normal',lineHeight=1.25,textAlign=align)
    return '<Text style={'+json.dumps(s)+'}>'+html.escape(t).replace('\n','<br />')+'</Text>'
def rect(x,y,w,h,c): return box('',position='absolute',left=x,top=y,width=w,height=h,background=c)
def image(x,y,w,h): return '<Image src="assets/hkust.png" style={'+json.dumps(dict(position='absolute',left=x,top=y,width=w,height=h,objectFit='contain'))+'}/>'
def band(label,body,y,h=88):
    return rect(72,y,235,h,BLUE)+txt(label,91,y+20,200,h-26,27,WHITE,True)+rect(327,y,881,h,PALE)+txt(body,349,y+18,835,h-24,27)
def foot(t): return txt(t,72,676,1070,24,16,BLUE)
def node(t,x,y,w=240,h=70): return rect(x,y,w,h,PALE)+txt(t,x+10,y+18,w-20,h-22,25,BLUE,True,'center')
def arrow(x,y,w=45): return txt('→',x,y,w,48,34,BLUE,False,'center')
def save(i,title,body,note,source='EVO-MAS | Final Project'):
    titles.append(title); notes.append(note)
    if i==1:
        content=body
    else:
        content=rect(0,0,142,112,BLUE)+txt(f'{i-1:02}',20,24,102,64,44,WHITE,True,'center')+txt(title,178,31,932,65,36,BLUE,True)+rect(178,110,1025,3,BLUE)+rect(178,119,1025,1,BLUE)+image(1142,10,55,73)+body+rect(72,662,1136,1,PALE)+foot(source)+txt(f'{i:02} / 12',1140,677,75,24,16,BLUE,False,'right')
    out='<Slide style={{width:1280,height:720,padding:0,background:"#FFFFFF",position:"relative"}}>'+content+'</Slide>'
    (P/'slides'/f'{i:02}.slide').write_text(out)

save(1,'EVO-MAS',image(75,26,70,93)+txt('FINAL PROJECT PRESENTATION',174,55,960,45,29,BLUE,True)+rect(0,178,1280,292,BLUE)+txt('EVO-MAS',76,212,1100,100,68,WHITE,True)+txt('Evolutionary Multi-Agent\nCollaboration System',78,323,1120,115,38,WHITE)+txt('多 Agent 协作系统：设计、实现与评测',78,509,1120,52,32,BLUE,True)+txt('Zhang Zicheng  |  21320881',78,597,1100,40,25)+txt('The Hong Kong University of Science and Technology',78,649,1100,28,18,BLUE),'我们这次期末项目做的是 EVO-MAS，一个基于 HKGAI 的多 Agent 协作系统。我们会从课程要求出发，介绍整体架构、角色如何交接文件、工具与人工审批如何实现，再展示一个小型代码任务。最后汇报已有验证记录和仍然缺少的实验，不把原型机制等同于已经证明的性能收益。')

save(2,'项目目标与课程要求',band('协作', '角色通信、任务分解与委派',176)+band('行动', '文件操作、检索、代码执行与 Git 发布',282)+band('记忆', '独立记录经验，在后续任务中检索复用',388)+txt('研究问题：在相同预算下，协作与记忆是否改善任务完成率？',72,536,1136,76,29,BLUE,True),'课程要求我们构建能够通信、分工、使用工具并积累经验的多 Agent 平台。我们把工作分成协作、行动和记忆三个部分。HKGAI 是当前使用的模型后端。任务委派已实现，但当前 Web 流程中的自主角色协商仍缺少完整实证。我们希望用同预算实验回答协作与记忆是否带来收益，而不是预设角色越多效果越好。','依据：用户提供的 Final Project Specification')

save(3,'系统架构',node('Web / CLI',88,176,280)+arrow(384,186)+node('Queue / Worker',444,176,320)+arrow(783,186)+node('Session',848,176,340)+txt('编排层',88,291,160,40,25,BLUE,True)+rect(280,279,908,92,BLUE)+txt('Coordinator  →  Coder / Reviewer / Researcher',300,306,868,54,30,WHITE,True,'center')+txt('资源层',88,434,160,40,25,BLUE,True)+node('受限工具',280,418,278,88)+node('角色工作区',594,418,278,88)+node('独立记忆',908,418,280,88)+txt('共享 HKGAI 后端；宿主统一控制权限、预算与任务状态。',88,562,1100,59,28,BLUE),'入口是 Web 或 CLI。Web 把任务加入队列，由 worker 创建独立会话。会话内的 coordinator 负责委派与汇总，各角色通过受限工具读写文件、查询记忆或请求执行。角色可以共享同一个 HKGAI 模型，差异主要来自提示、上下文和工具权限。宿主维护状态与预算；同一 session 内串行，不把多个角色解释成并行推理。','依据：项目课程审计；CollaborationSession 与 Web/worker 设计')

save(4,'多 Agent 如何协作',node('Coordinator\n分解任务',72,185,250,110)+arrow(327,212)+node('Coder\n实现与测试',377,185,250,110)+arrow(632,212)+node('Reviewer\n源码审阅',682,185,250,110)+arrow(937,212)+node('Coordinator\n汇总结果',987,185,221,110)+band('Researcher','需要资料时，按工具权限执行检索',353)+band('运行约束','同一 session 串行；不同 job 可并发',459)+txt('角色差异：提示、上下文、权限；不是四个不同模型。',72,586,1136,48,26,BLUE),'主 Demo 选择 coordinator、coder、reviewer 再回到 coordinator 的顺序。coder 提交实现和测试文件后，reviewer 才检查交接的源码；coordinator 负责汇总交付。researcher 在需要外部资料时参与，当前检索范围受工具实现限制。各角色拥有自己的上下文、工作区与权限。这里展示的是委派流程，不能仅凭按指令分工就宣称已经完成自主协商验证。')

save(5,'文件交接与工具集成',txt('交接依据：宿主返回的真实文件映射',72,164,1136,47,30,BLUE,True)+node('solution.py\ntests.py',72,239,285,118)+arrow(369,267)+node('mapping.path',432,239,344,118)+arrow(788,267)+node('Reviewer',851,239,357,118)+band('文件与检索','受限文件 CRUD；固定百科检索',409)+band('执行与发布','Python / Git 工具已实现，完整验收仍需补齐',515),'文件交接不是让 reviewer 猜测 coder 的私有目录。coder 通过交付字段提交文件，宿主返回 original_name 与 path 的真实映射，再把这些文件传给下一角色。文件 CRUD 只覆盖受限文本文件。联网工具当前是固定百科检索，并不是任意网页浏览。Python 与 Git 发布入口已经实现，但当前主任务的完整执行和真实远端发布证据还没有全部闭环。','依据：finish.artifact/files、delegate.files；项目课程审计')

save(6,'Human-in-the-Loop 与受控执行',node('输入快照',72,179,250,76)+arrow(327,194)+node('人工审批',377,179,250,76)+arrow(632,194)+node('受控执行',682,179,250,76)+arrow(937,194)+node('结果记录',987,179,221,76)+band('静态审阅','对源码提出意见',312,78)+band('文本 checks','检查交付文本是否包含指定内容',407,78)+band('真实执行','保存输出与退出码；授权绑定当前输入哈希',502,90),'关键操作由模型发起请求，宿主固定实际输入和权限，再等待人工审批。授权与当前输入快照及哈希绑定，只使用一次；输入变化不能沿用旧授权。我们分开记录静态审阅、文本 checks 和真实执行，因为它们能证明的事情不同。文本 checks 通过不等于代码正确，退出码为零也不证明测试覆盖充分。拒绝、超时或后端不可用都要保留为实际结果。')

save(7,'独立记忆与经验复用',node('任务记录\n成功 / 失败',72,191,320,116)+arrow(410,224,65)+node('每角色 JSON\n独立存储',493,191,320,116)+arrow(831,224,65)+node('关键词检索\n后续任务引用',914,191,294,116)+band('当前实现','经验记录与检索；不是模型参数训练',380)+band('验证问题','是否改善未见任务？收益是否覆盖额外成本？',491),'每个 Agent 有独立 JSON 记忆，可以保存任务经验，并通过关键词检索在后续上下文中使用。这是一种外部记忆机制，不会训练模型参数。我们需要观察检索出的经验是否真的被使用，以及是否帮助未见任务。当前部分验收仍是文本包含检查，不能把这类通过记录当成代码正确经验。正式实验必须把训练成本单列，并使用独立评测记忆副本，避免状态污染。','依据：mas/memory/store.py；记忆效果尚待受控实验')

save(8,'Demo 任务：Unicode 文本归一化',rect(72,171,1136,81,PALE)+txt('normalize_text(text: str) → str',95,192,1086,42,31,BLUE,True)+txt('NFKC   →   casefold   →   空白折叠',72,284,1136,61,34,BLUE,True)+band('预期例子','“  ＡＢＣ   Straße  ”  →  “abc strasse”',378)+txt('边界案例',72,500,240,39,28,BLUE,True)+txt('空字符串 / 全空白 / 混合空白\n全角字符 / Unicode 大小写 / 中文词间空格',327,497,881,103,28),'我们用一个足够小、又能暴露 Unicode 边界的代码任务做 Demo。接口接收字符串并返回字符串，处理顺序固定为 NFKC、casefold，最后用 split 和 join 折叠空白。例子中的全角 ABC 会被规范化，Straße 经 casefold 变成 strasse。我们检查六类边界。这些是任务契约与预期输出，不是本轮已经执行的测试结论，也不代表检索质量得到改善。','任务契约与预期输出；不作为已通过测试的证据')

save(9,'Demo 演示流程',band('01  创建任务','确认模式，提交目标与 checks',169,81)+band('02  查看协作','观察任务状态，打开交付文件与真实映射',270,81)+band('03  核对检查','查看审阅意见，解释文本 checks 的范围',371,81)+band('04  查看执行','获批后查看输出与退出码；无记录则标明待验证',472,92)+txt('离线模式演示工作流；历史运行记录单独展示。',72,593,1136,43,25,BLUE),'现场先确认模式。离线模式使用固定模型回复，但页面、队列、文件工具与文本检查流程是真实的。创建任务后，我们打开状态和交付文件，解释 reviewer 实际拿到哪份源码，再说明检查范围。真实执行需要配置后端并批准当前输入。如果现场只有离线演示，就单独展示历史 Web 和 Docker 记录，不把它们当作当前归一化任务的成功结果。遇到失败展示实际状态。')

save(10,'已有验证结果',band('历史 Web 任务','5 calls · 14,418 tokens · 约 17 秒\n2 次 dispatch；文本 smoke 通过',170,115)+band('另一历史运行','Docker returncode = 0\nstdout: both tests passed',305,115)+band('离线工程测试','2194 passed · 4 skipped\n2026-11-24 本地工作树记录',440,115)+txt('这些记录来自不同范围，不能合并为当前任务的完整通过证据。',72,589,1136,48,26,BLUE),'已有记录分成三类。历史 Web 任务产生五次调用、14418 tokens、约十七秒和两次 dispatch，文本 smoke 通过。另一份历史 Docker 记录的退出码为零，输出 both tests passed。项目审计还记录了本地离线工程测试2194通过、4跳过。这些是不同运行和不同层次的证据。工程回归测试不是课程任务完成率，单次时延也不能作为稳定性能结论。本轮仅整理记录，没有重跑。','来源：既有 Web/Docker 记录；2026-11-24 课程交付审计（未在本轮重跑）')

save(11,'评测设计与待完成实验',band('Single','单 Agent；固定任务、评分器与预算',169,78)+band('Multi','多 Agent；使用相同预算上限',266,78)+band('Multi + Memory','独立训练与评测；记忆训练成本另计',363,78)+txt('指标：任务完成率、总耗时、实际 tokens、失败与波动',72,492,1136,50,29,BLUE,True)+txt('每种模式计划至少重复 3 次；官方闭集结果仍待完成。',72,564,1136,52,27),'我们计划比较单 Agent、多 Agent 和带记忆多 Agent 三种模式。固定任务集、评分器、数据划分与预算上限，每个模式至少重复三次。任务完成率的分母必须包括失败与超时，并分别统计子任务和总体目标；总耗时从任务分配计算到最终输出。tokens、失败情况与波动作为辅助指标。记忆训练成本单列，评测使用独立副本。当前没有充分结果证明多 Agent 或记忆优于 single。','实验计划，不是已取得的性能结果；课程要求：完成率与执行时间')

save(12,'总结与当前不足',band('已实现','角色委派、文件交接、工具权限、人工审批与独立记忆',175,108)+band('待补证据','当前任务完整执行、真实 Git 发布、协商与隔离边界',309,108)+band('待完成实验','官方闭集评测、记忆收益与失败分析',443,97)+txt('Thank you  /  Q&A',72,580,1136,58,37,BLUE,True),'我们完成了一个以宿主编排为核心的多 Agent 原型，能够展示角色委派、明确的文件交接、受控工具以及独立记忆。当前主要缺口是同一主任务的完整执行和发布验收，以及正式评测和记忆收益。角色工作区隔离不等于每个角色有独立操作系统沙箱，Web 也不支持重启后的执行栈恢复。接下来我们会优先补齐这些证据，再讨论哪些设计真正改善了任务表现。谢谢。')
(P/'notes.json').write_text(json.dumps(dict(titles=titles,notes=notes),ensure_ascii=False,indent=2))
print('Created',len(titles),'slides')
