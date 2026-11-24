# EVO-MAS 协作工作台操作手册

面向学生与现场演示者 · 本轮状态更新日期：2026-11-24。依据当前续验记录与当前工作树源码；历史材料中的旧日期仅保留其来源，不作为新的验收依据。

本文对应当前工作树中的 `mas.web → ui/app → CollaborationSession`。命令、目标、checks 与预期观察是复现脚本，执行结果须另行留证。本轮未启动真实 HKGAI triage 实验，因此没有本轮模型结果；此前失败记录仍应保留。客服检索归一化主 Demo 已从 Web 8876 实际提交，涉及实现、交接、审阅与待 Docker 审批，尚无执行结论。第 4.4 节说明这条真实场景的操作步骤，第 12.2 节提供 triage 复现协议；未出现的结果不得补写为成功。

## 1. 先知道要完成什么

工作台把一个目标交给不同角色，在各自私有工作区内生成产物，通过明确的文件交接协作，并把候选交付、人工审批与宿主验收分开展示。

- 学生：从新环境启动工作台，完成一次可解释的协作，能指出源文件、审阅意见和验收证据。
- 演示者：按第 5 节安排 8–10 分钟展示；模型没有及时返回时，能解释当前状态并转入备用流程。
- 宿主操作者：准备模型配置；需要执行代码或发布时，另行准备 Docker/Git 后端并逐次审批。

主链路为：用户创建任务 → coordinator 用 `delegate` 委派 coder → coder 提交 `solution.py`、`tests.py` 和说明 → coordinator 将实际交接文件委派给 reviewer → reviewer 提交审阅文档 → coordinator 写 `final.md` → 宿主执行预先配置的文本 checks。

同一 session 内角色串行执行，共享预算；界面中的多个角色不代表并行推理。默认不开 Python/Git 也可完成源码生成、静态审阅及文档 smoke，但这不能证明 Python 测试已运行。真实执行见第 9 节。

### 1.1 操作入口，按目的选择

- **第一次操作（第 3 节）**：先离线启动，点击“载入演示任务”，核对预填后手动创建。离线模板仅检查固定产物，不展示智能协作。
- **快速 LIVE 消息展示（第 6 节）**：同一个按钮按服务模式预填 coordinator + reviewer 的消息任务。页面模板与本手册统一使用 `DEMO_READY` / `REVIEW_READY`。
- **源码交接基础展示（第 4.1–4.3、5 节）**：点“新建任务”，选“空白任务”，只选协调者，复制源码交接目标和六项 checks；这是有先后依赖的静态审阅链。
- **本轮真实主 Demo（第 4.4 节）**：跟踪 Web 8876 已提交的客服检索归一化任务，核对交接、审阅及 Docker 审批快照；当前无执行结论，不能把基础脚本的预期当作本次结果。

右上“使用指南”提供六步速览。任务和 automation 各自保留当前页面内草稿；关闭再打开不会清空，刷新页面不保证保留。明确点击“空白任务”或“演示”模板会替换目标、角色和 checks。存在任务草稿时，“载入演示任务”先保留草稿，须主动选择模板才能替换。模板不发起模型请求，也不自动提交。

### 1.2 操作手册的维护约定

本文作为用户操作入口维护：[README](../README.md) 负责导航，[HANDBOOK](HANDBOOK.md) 保存工程历史，[MVP](MVP.md) 解释详细契约，[课程交付审计](COURSE_READINESS.md) 记录完成度。每次变更 API、模板或验收语义，都同时核对输入示例、预期结果、失败处理和源码映射。交付前由一名未参与该功能实现的同学照本文操作，记录卡住的位置与实际结果；目前尚未取得这项独立试用证据。

## 2. 环境清单与从零安装

### 2.1 开始前的清单

| 项目 | 基础演示要求 | 什么时候需要额外准备 |
| --- | --- | --- |
| Python | 3.11+，可创建 venv | 当前文件安全和锁实现依赖 POSIX；Windows 请使用合适的 Linux 环境，不承诺原生兼容 |
| Git | 用于 clone 仓库 | 模型发布还需要第 9 节的独立宿主配置 |
| 浏览器 | 启用 JavaScript，可访问本机回环地址 | 页面必须从 `mas.web` 打开，不能直接双击 HTML |
| Python 依赖 | 安装根目录 `requirements.txt` | 不需要前端 npm 构建 |
| 运行目录 | 父目录已存在、由当前用户控制、路径不含符号链接 | 不让两个服务共用同一运行目录 |
| 模型配置 | 离线不需要密钥 | HKGAI 演示需要经确认的服务、模型及有效凭据 |
| Docker | 文档 smoke 不需要 | 真正运行 `tests.py` 时需要可信 Docker、endpoint、预拉取 digest 镜像 |
| gh 认证 | 文档 smoke 不需要 | 真正发布时需要现有且有效的认证及可信 helper |

### 2.2 新机器安装

以下命令供新目录使用；已有项目直接进入项目目录，不要在现有目录中重复 clone。

```bash
git clone https://github.com/oran2e/evo-mas.git evo-mas-next
cd evo-mas-next
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p runs
```

依赖清单为 `openai>=1.40,<2`、`python-dotenv>=1.0,<2`、`pytest>=8.0,<9`、`ruff>=0.6,<1`。确认 clone 后确实有 `mas/web.py`、`ui/app/index.html` 和需要的评测入口。上一轮 PR #3–#9 已在 #2 上堆叠推送，各当前 SHA CI 成功，但尚未合并，远端默认分支不保证包含这些功能。本轮工作树另有未提交改动及新增的 `bench/triage_eval.py`、`bench/triage_tasks.json`、`tests/test_triage_eval.py`；运行第 12.2 节前须确认取得这些文件及对应版本。缺少入口时不能用旧 UI 或旧 harness 代替，也不能把上一轮 CI 当成本轮验收。

本机已有目录：

```bash
cd /Users/zicheng/WorkBuddy/2026-11-19-13-46-17/evo-mas-next
```

如果使用本机受管环境，可把后续命令中的 `python` 替换为 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`；先确认该环境已安装依赖。

### 2.3 HKGAI 配置：这里只列变量名

宿主在仓库和角色工作区之外准备私有 dotenv 文件，并从已授权配置中取得值。本文不提供示例密钥、端点值或模型值。

| 变量名 | 用途 |
| --- | --- |
| `HKGAI_API_KEY` | 服务凭据 |
| `HKGAI_BASE_URL` | 配置校验允许的 HKGAI HTTPS 服务地址 |
| `HKGAI_MODEL` | 实际可用的模型标识 |
| `DEFAULT_TIMEOUT_S` | 可选的请求超时配置 |

下文 `/absolute/path/.env` 是必须替换的路径占位符。不要把凭据写进任务目标、checks、截图、角色文件或版本库。在线模式会发送目标、上下文和工具返回内容，也可能消耗模型额度。

## 3. 启动与确认页面

### 3.1 离线入口检查

在项目根目录执行：

```bash
python -m mas.web --root runs/web-offline-guide --port 8873 --no-memory
```

本机访问地址：[http://127.0.0.1:8873/](http://127.0.0.1:8873/)。以启动程序实际输出的 `url` 和页面模式标识为准。已有实例曾记录为 `runs/web-live-20261123-b`、端口 `8873`；**这不是当前存活证明，本文没有检查该端口。** 不要在未知服务上重复启动或直接终止它；端口已占用时先确认现有实例归属，或为独立实例同时换新 root 和端口。

点击“新建任务”，只选“协调者”，取消角色记忆，填写目标“检查离线入口”，在“可选独立验收（JSON 数组）”粘贴：

```json
[
  {"agent": "coordinator", "path": "result.md", "contains": "离线"}
]
```

点击“创建任务”。预期可看到 `result.md`、候选完成与 smoke 验证；实际是否通过以返回字段为准。离线模型固定写入“离线协作候选产物，尚未独立验证。”，不会理解目标并生成主 demo，更不会根据任意 checks 自动改答案。想演示失败，可在另一个新任务中把词串改为固定产物不包含的内容，并如实保留失败记录。

CLI 的独立离线入口也可检查，但它与 Web 固定产物的词串不同：

```bash
python -m mas.chat --root ./mvp-guide-offline-01 --goal '检查离线入口' --no-memory
python -m mas.chat --root ./mvp-guide-smoke-01 --goal '检查入口产物' \
  --expect-text 'smoke demo' --result-summary ./mvp-guide-smoke-01.summary.json --no-memory
```

CLI 的 root 必须尚不存在，祖先目录必须已存在且无符号链接；摘要文件必须是可独占创建的新文件。重复演示请换后缀，不删除旧证据。`--expect-text` 只允许 coordinator 入口。

### 3.2 HKGAI 文档协作模式

先确认 `8873` 没有其他实例占用；如需切换当前自己启动的离线服务，在其终端按 Ctrl+C，再启动新的在线 root：

```bash
python -m mas.web --root runs/web-live-guide --port 8873 \
  --allow-live --env-file /absolute/path/.env \
  --max-calls 24 --max-tokens 200000 --max-turns 12 --seconds 300 --no-memory
```

进入页面，确认顶部为“LIVE · 在线模型”，展开“服务能力与边界”，确认 Python/Git 均不可用。这是第 4 节文档演示的正常配置。

Web 必须同时给 `--allow-live` 和 `--env-file`；同名进程环境变量可覆盖文件配置。CLI `mas.chat` 可只用显式 live 加进程环境；评测入口的 live 则只读取指定文件、不合并进程环境。不要混用三种配置习惯。

默认端口实际为 `8765`，本文显式传入 `8873`。服务绑定 `127.0.0.1`，严格校验 Host、Origin 和写请求的 CSRF token；按返回的精确地址打开，不随意改为 `localhost`、局域网 IP 或反向代理地址。

## 4. 主 demo：实现、审阅、汇总

**待演示脚本；需要 LIVE，不需要 Python/Git 后端。** 新建任务只选择“协调者”，不把 coder/reviewer 同时选为初始收件人；由 coordinator 按依赖委派它们。取消角色记忆，先减少历史上下文对演示的影响。

### 4.1 可复制的任务目标

```text
完成一次最小的源码交接与静态审阅演示。只使用 coordinator、coder、reviewer，不检索网页。本次不运行 Python、不发布 Git，不把静态检查写成测试通过。每轮只调用一个工具，避免反复讨论和额外消息。

coordinator：先用 delegate 把实现任务交给 coder，files 为 []。收到结果后根据返回 mapping 中的 original_name/path 找到真实交接文件，读取说明；再用 delegate 将 solution.py、tests.py 和 implementation.md 的实际本地路径交给 reviewer。最后读取 reviewer 返回的 review.md，写 final.md 并 finish。不要让 coder 再委派 reviewer。

coder：只用 Python 标准库。solution.py 提供 normalize_text(text: str) -> str，严格按以下顺序处理：unicodedata.normalize("NFKC", text)，再 casefold()，再用 " ".join(text.split()) 合并 Unicode 空白并去除首尾空白。输入约定为 str，不扩展需求。tests.py 使用 unittest，并从 solution 导入 normalize_text；至少包含以下六例：空字符串得到空字符串、全空白得到空字符串、"  Hello\tWORLD\n" 得到 "hello world"、"ＡＢＣ　１２３" 得到 "abc 123"、"Straße" 得到 "strasse"、"你 好" 保留为 "你 好"。使用 unittest.main() 作为入口，不写磁盘、不联网、不调用子进程。
写 implementation.md，列出接口、处理顺序和六个预期值，包含原样标记 NORMALIZE_SOURCE_READY，以及“未执行 Python 测试”。用 finish 提交 artifact=implementation.md，files=[solution.py,tests.py]。标记仅表示源码文档已交付。

reviewer：只静态审阅宿主交接到本角色的 solution.py、tests.py、implementation.md，必须实际读取文件。核对处理顺序、六例预期和测试入口；如发现缺陷，准确记录，不伪造修复或通过结论。写 review.md，包含原样标记 NORMALIZE_REVIEW_RECORDED，以及“仅静态审阅，未执行 Python 测试”，说明发现和剩余验证。finish 的 artifact=review.md，不给其他角色发送消息，不再委派。

coordinator：写 final.md，包含原样标记 NORMALIZE_HANDOFF_COMPLETE，以及“未执行 Python 测试”；说明源码交接、reviewer 的实际意见、是否有未解决缺陷，以及后续需宿主配置 Docker 并逐次批准运行 tests.py。不得声称代码已运行或已发布。finish 的 artifact=final.md，files 中明确提交从 coder 和 reviewer 获得的源码及说明的实际本地路径。不要猜测 handoff 文件名，也不要在最终提交后追加消息。
```

### 4.2 可复制的 checks

在同一创建窗口粘贴下列数组：

```json
[
  {"agent": "coder", "path": "implementation.md", "contains": "NORMALIZE_SOURCE_READY"},
  {"agent": "coder", "path": "implementation.md", "contains": "未执行 Python 测试"},
  {"agent": "reviewer", "path": "review.md", "contains": "NORMALIZE_REVIEW_RECORDED"},
  {"agent": "reviewer", "path": "review.md", "contains": "仅静态审阅，未执行 Python 测试"},
  {"agent": "coordinator", "path": "final.md", "contains": "NORMALIZE_HANDOFF_COMPLETE"},
  {"agent": "coordinator", "path": "final.md", "contains": "未执行 Python 测试"}
]
```

这些检查只确认指定角色明确提交了包含固定词串的文档。它们不校验六个测试、不保证审阅正确，也不证明源码确实按要求实现。即使静态审阅发现缺陷，上述“文档已交付”标记仍可能通过，缺陷必须在现场解释并保留。

### 4.3 文件交接怎么核对

| 环节 | 正确做法 | 常见误用 |
| --- | --- | --- |
| coder → coordinator | coder 的 `finish.artifact` 为 `implementation.md`，`finish.files` 明确列出两个 `.py` | 只在聊天里提到源码，未提交源码文件 |
| coordinator → reviewer | 从工具结果 `mapping.original_name/path` 取当前父角色中的实际路径，放入 `delegate.files` | 假定 reviewer 可以读取 coder 的私有目录 |
| reviewer 收件 | 宿主按原始文件名交接；读取实际交接清单，再读文件 | 自己猜测随机 `handoff_…` 文件名 |
| reviewer → coordinator | 提交 `review.md`；coordinator 读取返回映射对应的审阅文件 | 把工具 `ok=true` 当成审阅通过 |
| coordinator 最终提交 | `final.md` 为主 artifact；附加文件仍使用本 frame 获交接的真实路径 | 只在工作区留文件，未列入 finish 提交清单 |

向同一接收角色交接同名但不同内容的文件会触发 `HANDOFF_CONFLICT`。本演示用单次实现和单次审阅避免反复覆盖；需要迭代时明确规划新文件名或创建新任务。

### 4.4 本轮真实主 Demo：客服检索归一化与待审批执行

**状态记录（2026-11-19）：已从 Web 8876 实际提交，当前跟踪实现、交接、审阅及待 Docker 审批，尚无执行结论。** 此处的“客服检索”指客服检索文本归一化场景，不据名称推定 `web_search` 已调用或联网检索已验收；也不是第 12.2 节批量工单分流实验。下列步骤用于核对已有任务或在独立新任务中复现，不补造未采集的 job ID、源码或输出。

1. 打开 8876 对应服务的实际地址，确认 LIVE、当前任务 ID 和服务能力。优先进入已提交任务查看状态，避免重复创建；记录现有目标、预算和 checks。端口号是本轮提交记录，不是今后服务持续存活的保证。
2. 查看 coordinator → coder 的实现委派，打开实际提交的归一化源码、测试与说明。核对接口及 NFKC → casefold → `" ".join(text.split())` 顺序，并覆盖空字符串、全空白、全角字符、Unicode 大小写折叠等边界；复现基础规格可用第 4.1 节六例。文件名以实际提交为准。
3. 按 `mapping.original_name/path` 核对源码与测试已交给 reviewer，读取真实审阅意见。reviewer 只能针对自己收到的文件请求 `python_run`；如入口实际为 `tests.py`，请求为 `python_run(path="tests.py")`。不要猜交接路径或把静态意见写成执行通过。
4. 需要执行时，宿主先按第 9.1 节配置 Docker 后端。人工核对待审批请求的代码快照、所有输入文件 SHA-256、argv、digest 镜像与限制后，在对应审批卡输入 `yes` 并明确批准，或拒绝。**审批只针对该次快照，不是整个任务、后续源码或历史请求的通行授权；不得让模型自批，也不得把批准回调注册为模型工具。** 原工作区后续变动不会改变已展示的快照；修改代码须产生新的执行请求并重新审批。
5. 审批后才核对真实 `returncode`、`stdout`、`stop_reason` 和输入绑定，并让 coordinator 据实汇总。超时、拒绝、过期或未返回均如实记录；只有候选文档或文本 checks 通过不构成执行结论。当前记录保持“待审批，尚无执行结论”，获得证据后再更新。

如需新建同类任务，只选 coordinator、取消记忆，用第 4.1 节实现规格，将静态限定改为“交接后 reviewer 请求 Docker 执行并等待人工审批，按实际结果汇总”；同时替换第 4.2 节静态 checks，不能沿用“未执行 Python 测试”的标记来证明执行成功。后端未配置时先停留在源码/静态审阅阶段；新服务不会自动复制旧任务源码，输入交接边界见第 9.1 节。

## 5. 8–10 分钟现场顺序

以下是演示时间安排，不是模型响应时间承诺。准备工作应提前完成：确认环境、准备目标与 checks、确认服务模式；预留一个独立 root 供离线备用。不要为了赶时间把未完成任务讲成成功。

| 时段 | 输入 | 点击或操作 | 预期观察 | 失败分支 |
| --- | --- | --- | --- | --- |
| 0:00–1:00 | 第 3 节地址 | 打开页面，展开“服务能力与边界” | 已连接、LIVE；Python/Git 不可用 | 未连接先检查启动终端和地址；只能离线时明确转第 3.1 节 |
| 1:00–2:00 | 第 4.1 节目标与第 4.2 节 checks | “新建任务”，只选协调者，取消记忆，“创建任务” | 新任务 ID、排队/协作中、6 项检查 | JSON 报错只修字段；请求超时先刷新状态，勿重复提交 |
| 2:00–4:00 | 不额外输入消息 | 看“协作流”，展开 delegation、工具返回、return 等事件字段 | coordinator 委派 coder，再委派 reviewer；共享预算逐步消耗 | 若等待澄清，在“需要你的回应”中答“按原规格静态审阅，不运行不发布”；无证据时不口头补全链路 |
| 4:00–5:30 | 无 | “候选产物”按开发者/审阅者/协调者筛选，打开源码和三个文档 | 代码、静态意见、最终说明分别可读，明确未执行测试 | 缺文件时检查实际角色与 finish 提交；任务失败则记录错误，切第 6 节备用脚本 |
| 5:30–6:30 | 无 | 对照验证区的 status、passed、verification、scope | 文档 smoke 的边界清楚；审阅参与和验收结果分开 | rejected 时逐项检查角色/路径/词串，不删除失败记录；未返回指标显示“—”不是零 |
| 6:30–8:00 | 第 7 节 automation 目标及 checks | 创建自动化、启用后暂停、点“运行一次” | 已暂停仍能手动触发，产生独立 job，并带 checks | 忙碌或队列满先展示状态；暂停不取消已排队 job，不连续重试 |
| 8:00–9:00 | 第 8 节 followup 文本 | 回到已结束主任务，选协调者，点“创建后续任务” | 新 ID、新预算、checks 为空，旧记录保留 | 按钮不可用时等待 worker 退出；重启丢上下文则新建任务，不宣称恢复 |
| 9:00–10:00 | 证据清单 | 展示真实已有产物与验证字段，说明 Docker/Git 的后续条件 | 能区分候选、文档 smoke、真实执行与发布 | 如任务仍运行，明确未完成；保留状态后结束讲解，不承诺稍后必然通过 |

如果现场只有 8 分钟，可把最后两步合并讲解，并在 automation 返回前解释暂停语义。主链路失败时，第 6 节适合作为更短的 LIVE 备用；若模型或网络整体不可用，则只运行固定离线入口 smoke，不能把它称为同一个多角色演示。

## 6. 备用 demo：两个角色的纯文本消息调度

**待演示脚本；需要 LIVE。** 它减少源码交接与长委派，适合先确认 Web 消息调度。新建任务勾选“协调者”和“审阅者”，取消记忆。这里的 `final.md` 是协调者的计划交付，不冒充读过审阅结果后的最终结论。

任务目标：

```text
只做两个角色的纯文本消息调度，不 delegate，不运行 Python、不发布 Git、不搜索。每轮只调用一个工具。

coordinator：先调用 message，只发给 reviewer，正文完整写明：“请审阅这份计划：输入为用户提供的 str 文本；先 NFKC，再 casefold，再合并空白；本演示不执行代码。请列一个边界案例和一个局限，只交付 review.md，不回信。”随后写 final.md，包含原样标记 DEMO_READY，列出上述三步计划，并写“此文件为待审阅计划，审阅意见另见 reviewer 的 review.md；未执行代码”。finish artifact=final.md。不要等待 reviewer 回信，不再发第二条消息。

reviewer：处理收到的计划消息，仅写 review.md，包含原样标记 REVIEW_READY，复述计划、给出全空白输入的边界案例，并说明文本标记检查不能证明代码正确。finish artifact=review.md。不要回信，不再委派，不修改 coordinator 的文件。
```

checks：

```json
[
  {"agent": "coordinator", "path": "final.md", "contains": "DEMO_READY"},
  {"agent": "reviewer", "path": "review.md", "contains": "REVIEW_READY"}
]
```

预期在协作流看到角色消息、分派任务以及两个角色的阶段完成，并能按角色读到两个明确提交的文件。`message` 的工具返回只说明 queued，必须继续看 reviewer 是否实际被调度并提交。两个标记通过也不能单独证明 reviewer 处理过消息，需要结合事件及内容核对。

Web 开启 FIFO 有界自动调度；已活跃角色下一轮收件，不重入，同角色待收消息可合并处理。刻意不回信，是为了避免角色彼此唤醒产生额外 frame 或用后来的提交替换验收对象。CLI 的 `--group-message` 默认只入队，不等价于这一 Web 演示。

## 7. automation：手动触发、暂停、检查

**待演示脚本。** 本节使用单角色短文案，避免把周期调度演示绑到完整实现链。演示自动化时不必等待周期到点。

1. 点左栏“自动化”旁“新建”。名称填“演示文档检查”，只选协调者，间隔填 `3600`，暂不勾“创建后启用周期执行”。
2. LIVE 目标填下面文本，在 checks 框填后面的数组，点击“创建自动化”。
3. 在卡片确认“已暂停”和检查数量；点“启用”，同步后点“暂停”，展示周期状态变化。
4. 保持暂停，点“运行一次”。进入新 job，核对它带有检查、独立状态和产物。等待人工或失败也是实际运行结果，不能隐藏。
5. 结束演示前再次确认“已暂停”。若有 job 已入队或正在运行，说明它仍会继续。

LIVE 目标：

```text
只由 coordinator 写 automation.md，内容包含原样标记 AUTOMATION_DOC_READY，并写“本次仅生成说明，未执行 Python 或 Git”。用 finish 明确提交 automation.md，不发送消息、不委派。
```

LIVE checks：

```json
[
  {"agent": "coordinator", "path": "automation.md", "contains": "AUTOMATION_DOC_READY"}
]
```

如果当前服务是离线 DEMO，把目标换为“检查离线自动化入口”，checks 必须改用固定产物：

```json
[
  {"agent": "coordinator", "path": "result.md", "contains": "离线"}
]
```

automation 间隔允许 60–31536000 秒。暂停只停止未来周期触发；禁用时仍能手动运行。同一个 automation 不叠加活动 job，忙碌或队列满会跳过周期，不补跑。每次运行把保存的 checks 深拷贝到独立 job。

当前界面支持创建、启用/暂停、运行一次，不提供通用编辑 checks 的功能。启停接口只接收 `enabled`，手动运行只接收空对象；要换目标或 checks，应暂停原配置再新建。automation 默认请求使用记忆，实际仍受服务 `--no-memory` 限制。

## 8. 消息、人工回应与后续任务

运行中的“发送消息”用于补充目标，选择收件角色后发送，queued 不代表已处理。排队中的 job 尚不能发送；人工澄清应在“需要你的回应”卡片提交，不能用普通消息替代。审批也必须回应对应请求，不能在目标中写“我已批准”代替。

**followup 待演示脚本：** 回到主 demo 已结束的任务，只选协调者，在消息框输入：

```text
根据本次带入的协调者已提交文本摘录，写 next_steps.md，列出真实执行 tests.py 前仍需核对的条件。若源码或审阅意见没有带入或被截断，请明确标注未知；不要重新生成缺失事实，不运行代码、不发布。用 finish 提交 next_steps.md。
```

按钮显示“创建后续任务”才可点击。完成后应看到新任务 ID；原任务记录保留。新任务使用新 session、新预算和新工作区，不复制旧工作区，不继承旧 checks 或审批，因此默认 `unverified`。若必须有 checks，请另用“新建任务”显式配置；当前 followup 请求不能附加 checks。

历史摘录的边界决定了后续任务能看到什么：

- 只选协调者，就只读取协调者最后已完成 frame 明确提交的 `artifact/files`；不会自动扫描 coder 或 reviewer 的工作区。第 4 节要求 coordinator 把交接文件再次明确提交，正是为了让这些文件有机会进入摘录。
- 只带入允许的 `.md/.txt/.py` 文本，`.py` 不执行；源目标最多 1000 字符，每文件最多 2000 字符，最多 12 个文件条目。
- 历史 JSON 序列化后总长最多 6000 字符，含元数据与转义开销，因此实际文本可能更短；缺失、截断或省略会标记。
- 历史被标记为不可信上下文，旧授权和验收结论不生效。`memory_enabled` 请求标志沿用，但仍受服务配置限制。
- 源 job 必须 completed 或 failed，worker 已退出 running，同进程上下文仍在；interrupted 或重启后的历史任务不能 followup。

## 9. 后续扩展：真正审批运行 Python 或发布 Git

### 9.1 Docker 执行：单独准备、单独留证

**待演示脚本；不是基础文档 smoke 的默认动作。** 启用后端需要宿主已审查的三个参数：可信 Docker 可执行文件绝对路径、本地 Docker endpoint、已经预拉取的 digest 固定镜像。镜像必须兼容执行器使用的 `/usr/local/bin/python3` 和当前宿主架构。启动命令不会替你拉取镜像或批准代码。

下面的 `MVP_*` 是宿主命令占位变量，不是 HKGAI 配置；由操作者在私有环境中设置，本文不写值。使用独立端口和新 root 可避免影响基础演示：

```bash
python -m mas.web --root runs/web-python-guide --port 8874 \
  --allow-live --env-file /absolute/path/.env --no-memory \
  --docker-binary "${MVP_DOCKER_BINARY:?请设置可信 Docker 绝对路径}" \
  --docker-endpoint "${MVP_DOCKER_ENDPOINT:?请设置已审查的本地 endpoint}" \
  --python-image "${MVP_PYTHON_IMAGE:?请设置已预拉取的 digest 镜像}"
```

按新服务输出的地址打开，确认 Python 显示“需人工审批”。在新任务中使用第 4 节的实现规格，将“不运行 Python”的要求改为“交接后由 reviewer 调用 python_run(path=tests.py)，等待宿主审批；记录实际退出码、输出及 stop_reason”。同时重新设计文档标记，不能继续沿用“未执行 Python 测试”的 checks 来声称执行验收。

新服务和新 job 不会自动拥有旧源码。要验证原 demo 的同一份代码，应由宿主另行安排按内容哈希绑定的输入交接；当前 UI 没有上传旧工作区或一键原样重跑功能。重新生成源码后运行，只能证明本次生成的代码，不能替旧文件作证。followup 也只有可能被截断的文本摘录，不是原文件复制协议。

出现 Python 审批卡时，核对代码全文、实际 argv、image、输入文件名及 SHA-256。输入 `yes` 解锁“明确批准此操作”，再点击；不接受时点“拒绝此操作”。批准只针对这一请求所展示的输入快照，不能沿用历史批准或授权后续源码。必须由人决定，模型不得自批；`ApprovedPythonRunner` 的宿主批准回调不得注册为模型工具。默认审批等待 120 秒，等待期间共享时间预算仍在计时。

运行器对工作区内允许文件制作快照，最多 16 个输入文件；使用只读 `/work`、禁网容器、资源限制、30 秒运行上限和 64 KiB 输出限制。固定 bootstrap 支持 `tests.py` 从同目录导入 `solution.py`。没有宿主 Python/shell 回退。实际通过应检查退出码、测试输出、停止原因和输入哈希；Web 的文本 checks 仍只是 smoke，不会因此升级成代码级独立验收。

### 9.2 Git 发布：先固定宿主目标

**待演示配置脚本；真正发布会改变远端，不能当无副作用 smoke。** 只有 coder 拥有 `git_publish`，宿主必须同时提供远端、分支、导出目录和两项作者信息。远端为受限 GitHub HTTPS `.git` 地址；分支必须是宿主指定的 `mvp/…` 分支。

```bash
python -m mas.web --root runs/web-publish-guide --port 8875 \
  --allow-live --env-file /absolute/path/.env --no-memory \
  --git-remote "${MVP_GIT_REMOTE:?请设置已授权的 GitHub HTTPS 仓库}" \
  --git-branch "${MVP_GIT_BRANCH:?请设置经人审的 mvp/ 分支}" \
  --git-export-root "${MVP_GIT_EXPORT_ROOT:?请设置可信绝对导出目录}" \
  --git-author-name "${MVP_GIT_AUTHOR_NAME:?请设置作者名称}" \
  --git-author-email "${MVP_GIT_AUTHOR_EMAIL:?请设置作者邮箱}" \
  --gh-binary "${MVP_GH_BINARY:?请设置可信 gh 普通可执行文件绝对路径}" \
  --gh-config-dir "${MVP_GH_CONFIG_DIR:?请设置已有认证的独立配置目录}"
```

`gh` 可执行文件须可信、绝对且非符号链接；宿主应已有有效认证。程序不会登录或自动寻找认证目录，不配置 helper 时不能指望继承宿主 token/HOME。只给一部分核心参数会报配置错误；只给 gh 参数也不能启用发布。

确认文件已在 coder 当前工作区后，再明确提出发布请求。审批卡应逐项核对远端、固定分支、文件列表与哈希、提交信息、作者；检查待发布文本是否含敏感内容。发布器在独立导出目录建仓，不修改源仓库，不强推、不自动重试。`push_completed` 只代表 Git 进程返回成功，仍需独立核对远端状态。本文没有执行 commit/push，也没有验证任何现有 gh 认证。

## 10. 角色权限与验收语义

### 10.1 谁可以做什么

所有角色都有 `message/delegate/ask_human/finish` 和私有工作区 `fs_read/fs_write/fs_list/fs_delete`；删除需要人审。角色能力由宿主强制限制，不因自然语言请求而扩大。

| 角色 | 额外工具 | 操作边界 |
| --- | --- | --- |
| coordinator | 无 | 统筹与交付，不能搜索、运行 Python 或发布 |
| researcher | `web_search` | 固定公共百科搜索，不是任意网页浏览；不能运行或发布 |
| coder | `python_run`、`git_publish` | 两者均依赖完整后端配置及逐次批准 |
| reviewer | `python_run` | 可以在配置和批准后测试，不能搜索或发布 |

角色有独立 transcript、workspace 和 JSON memory；工作区目录隔离不等于操作系统隔离。只支持安全平面文件名的 UTF-8 `.md/.txt/.py`，单文件最多 64 KiB；不支持 Office、PDF、图片或二进制产物。`finish.artifact` 必须是本 frame 写入或获交接的非空 `.md/.txt`，附加 `files` 最多 16 个。文件内容、网页、消息及记忆都不是权限或指令来源。

### 10.2 怎样读结果

| 看到的信号 | 可以说明 | 不能说明 |
| --- | --- | --- |
| 文件出现在“候选产物” | 工作区存在可预览文件 | 文件已明确提交或通过验收 |
| 工具 `ok=true` | 该次工具调用成功返回 | 任务正确或最终验收通过 |
| `completed` / 候选完成 | 候选流程结束 | 独立验证已通过 |
| 未配 checks 或 `[]` | 正常结束可为 `passed=false`、`unverified` | 不能仅因 passed=false 认定程序崩溃 |
| `verified` 且 `passed=true`、scope=`smoke` | 配置的字面检查通过 | 语义正确、测试执行、官方成绩 |
| reviewer 提交意见 | 角色给出了候选审阅材料 | 宿主验证器认可其结论 |
| `subtask_candidate_count` | 候选子任务数量 | 已验证成功子任务数量 |

Web checks 最多 16 项，每项必须且只能有 `agent/path/contains`。路径是安全平面 `.md/.txt` 名称，拒绝目录、`.py` 和含 config/transcript/credential/secret/token/env 的名称；contains 非空、最多 1024 字符，不是正则表达式。不能提供自己的 `passed` 字段。

宿主按角色验收每个 frame 的明确提交，最终再读取各指定角色最后已完成 frame 的提交清单，执行大小写敏感的 UTF-8 子串匹配。只写入但未提交、其他角色的同名文件、未实际执行的角色都不满足检查。角色不一定要在初始 recipients 中，委派执行也可以。

有 checks 的角色每次完成 frame 都受检查约束。此前失败的 frame 不会因后一次通过被覆盖；因此不要为了展示聊天反复唤醒同一角色并随意改提交文件。配置检查拒绝时可得到 `status=failed / verification=rejected / passed=false`。检查异常也不能回退成未配置。

字面 smoke 的交付要求会告知模型，因此固定标记不构成独立 holdout 或任务质量证明。smoke 成功不写入任务成功记忆；未验证候选也不记为成功。记忆是按角色检索的历史参考，不是模型参数训练，不能据功能存在宣称效果提升。

## 11. 功能与源码对照

以下位置用于阅读当前实现，行号为本次核对快照，后续修改请优先按符号定位。

| 功能 | 源码入口 | 现场核对点 |
| --- | --- | --- |
| Web 启动参数、live 和后端配置 | `mas/web.py:666`，`main` | port、预算、Docker/Git 参数是否实际传入 |
| 创建任务与 checks 表单 | `ui/app/index.html` 的 `create-dialog/create-form`；`ui/app/app.js` 的 `openCreate` 与 submit handler | 角色、memory、JSON 字段 |
| 指南、模板与草稿 | `ui/app/index.html` 的 `guide-dialog`；`ui/app/app.js` 的 `applyTemplate/createDrafts` | 模式区分、仅预填、两类草稿分别保留 |
| 任务指标与验证展示 | `ui/app/app.js:229`，`renderMetrics` | 候选和验证分开、未知指标显示“—” |
| 一次性人工回应与审批卡 | `ui/app/app.js:284`，`makePending`；`mas/web.py:66`，`HumanInbox` | 请求 ID、yes、过期状态 |
| 文件预览 | `ui/app/app.js:376`；`mas/web.py:434` | 纯文本预览、安全文件名限制 |
| 角色工具 allowlist | `mas/roles.py:18`，`default_profiles`；`mas/platform.py:537`，`_execute` | 角色描述与宿主执行校验 |
| 消息调度 | `mas/platform.py:381`，`run_group` | FIFO、有界、同 session 串行 |
| 文件交接与提交 | `mas/platform.py:511`，`_copy`；`mas/platform.py:537`，`_execute` | mapping、delegate.files、finish.files |
| Web frame 和最终 checks | `mas/web.py:209`，`_work` | 明确提交、最后 frame、字面检查 |
| automation 存储与周期 | `mas/automation.py:142`，`AutomationStore`；`mas/automation.py:316`，`tick` | 暂停、手动运行、独立 checks 快照 |
| followup 与历史摘录 | `mas/web.py:363`，`_can_followup`；`mas/web.py:367`，`_followup_context`；`mas/web.py:416`，`followup` | 新预算、选定角色、截断、无旧 checks |
| 文件工具与 Python 后端 | `mas/platform_tools.py:231`，`WorkspaceTools`；`mas/platform_tools.py:314`，`ApprovedPythonRunner` | unavailable、快照、审批、容器运行 |
| Git 发布后端 | `mas/git_publish.py:155`，`ApprovedGitPublisher` | 固定宿主目标与逐次批准 |
| 记忆写入门槛 | `mas/platform.py:829`，`_save_memory`；`mas/memory/store.py` | task 验证与 smoke 区分 |
| CLI 与原开发评测 | `mas/chat.py:56`，`main`；`bench/platform_eval.py`，`main` | 与 Web 的配置和 checks schema 差别 |
| 严格 JSON triage | `bench/triage_eval.py:91`，`strict_json`；`:112`，`exact_match`；`:326`，`_run_repetitions`；`:406`，`main` | 输入与输出严格校验、同预算轮换、独立训练副本、validate-only/live |
| triage 数据与离线测试 | `bench/triage_tasks.json`；`tests/test_triage_eval.py` | 1 train / 2 eval、实例分离、协议反例与隔离测试 |

前端实际使用的接口如下；浏览器自动携带同源会话的 CSRF token，手工 POST 缺少 Host/Origin/CSRF 校验条件会被拒绝。

| 接口 | 用途与主要请求字段 |
| --- | --- |
| `GET /api/state` | 状态、能力、任务、automation 和 CSRF token；对外分享前去除 token |
| `POST /api/jobs` | `goal/recipients/memory_enabled`，可选 `checks` |
| `POST /api/jobs/{id}/message` | `text/recipients`，仅向可接受消息的活动 job 入队 |
| `POST /api/jobs/{id}/answer` | `id/answer`，回应绑定的人工或审批请求 |
| `POST /api/jobs/{id}/followup` | 只有 `text/recipients`，创建独立 job |
| `GET /api/jobs/{id}/artifact?agent=…&path=…` | 读取指定角色产物纯文本 |
| `POST /api/automations` | `name/goal/recipients/interval_seconds/enabled`，可选 `checks` |
| `POST /api/automations/{id}` | 只有 `enabled` |
| `POST /api/automations/{id}/run` | 空对象 `{}`，使用已保存的 checks |

## 12. 评测复现与证据收集

### 12.1 三模式开发评测

**待执行脚本，不是已有成绩。** `bench.platform_eval` 是独立 development harness，不能用旧 `bench.runner → mas/orchestrator.py` 的说明替代。操作者另行把下面 manifest 保存到自己的绝对路径；本文交付本身不创建该文件。

```json
{
  "scope": "development",
  "official": false,
  "tasks": [
    {
      "id": "eval-1",
      "goal": "在 result.md 写出验收说明",
      "checks": [{"path": "result.md", "contains": "验收"}]
    }
  ],
  "train_tasks": []
}
```

这里 checks **没有 agent 字段**，只验收最终提交的平面 `.md`；不能原样粘贴 Web checks。train/eval ID 须全局唯一，但 ID 不重叠不证明语义或模板互斥。

```bash
python -m bench.platform_eval --manifest /absolute/path/dev-manifest.json \
  --output runs/platform-eval-guide --modes single multi memory --backend fake \
  --max-calls 24 --max-tokens 200000 --seconds 120
```

输出目录必须不存在、父目录已存在。fake 直接按 checks 构造答案，结果标为 `synthetic`，只能检查 harness。要做 live，改为 `--backend live` 并增加 `--allow-live --env-file /absolute/path/.env`，重新选择输出目录。此入口不合并进程环境。

| 模式 | 路径 | 对照解释 |
| --- | --- | --- |
| single | coder，无 delegate/message，禁用记忆 | 单角色开发基线 |
| multi | coordinator，可委派、自动调度，禁用记忆 | 多角色开发对照 |
| memory | 与 multi 相同，先 train 再隔离 eval | 每个 eval 都从训练完成后的记忆副本开始，不累计其他 eval 经验 |

各模式是同预算上限，不是实际调用量相等。训练成本单列；空 train_tasks 会标记 `memory-untrained`，不能宣称测出了记忆收益。报告为 `results.json` 和 `report.md`；失败和等待人工计入分母，未知 tokens 为 null，不能当零。命令成功生成报告并退出 0，不代表所有任务通过。harness 不执行 Python/Git，不提供模型之外的网络工具。

可另行运行以下离线回归检查，结果以当次终端输出为准，不预填测试数量：

```bash
python -m pytest -q tests/test_chat.py tests/test_platform.py tests/test_group_dispatch.py \
  tests/test_web.py tests/test_automation.py tests/test_platform_eval.py
```

### 12.2 严格 JSON triage 开发实验

**当前状态（2026-11-24）：协议实现、105 项 triage 专项测试及 validate-only 校验已通过；本轮没有启动真实 HKGAI，因此没有本轮模型结果。** 此前 live 尝试的失败记录应原样保留，不重复启动来覆盖失败。入口为 `bench/triage_eval.py`，固定数据为 `bench/triage_tasks.json`，离线协议测试为 `tests/test_triage_eval.py`。它与第 12.1 节 contains harness 是两个不同协议，CLI 参数不能混用。

在项目根目录、已安装依赖的 Python 环境中，先确认 `runs` 父目录存在。每次选择**不存在**的新输出目录，祖先目录须可信且无符号链接；示例目录如已使用，换新后缀，不覆盖历史证据。

```bash
# 仅校验固定数据与协议，不读取凭据、不调用模型，也不产生能力成绩。
python -m bench.triage_eval --tasks bench/triage_tasks.json \
  --backend validate-only --output runs/triage-guide-validate-01 \
  --max-calls 14 --max-tokens 70000 --seconds 100

# 离线协议回归；脚本化回复只验证 harness，不作为真实模型结果。
python -m pytest -q tests/test_triage_eval.py

# 另行复现真实 HKGAI；先替换为宿主私有配置文件的绝对路径。
python -m bench.triage_eval --tasks bench/triage_tasks.json \
  --backend live --allow-live --env-file /absolute/path/.env \
  --output runs/triage-guide-live-01 \
  --max-calls 14 --max-tokens 70000 --seconds 100
```

默认 backend 为 `validate-only`；它不接受 `--allow-live` 或 `--env-file`。live 必须同时提供显式授权参数和存在的绝对配置文件路径，只读取该文件，不合并进程环境。此入口**没有 fake backend，也没有 `--modes`、`--manifest` 或重复次数参数**；三个模式和 3 rep 在协议中固定。预算参数只能在非负范围内调低，不能超过 14 calls、70000 tokens、100 秒；调整后须报告实际预算，不能与默认协议混记。

规则与宿主判定：

- 每条文本依次执行 `unicodedata.normalize("NFKC", text)`、`casefold()`、`" ".join(text.split())`。空文本仍须输出；`str.split()` 的 Unicode 空白语义不等于删除所有不可见字符，例如 U+200B 零宽空格保留。
- 在归一化结果中按**子串**匹配：`refund` 或“退款”为 billing 条件，`login` 或“登录”为 account 条件；同时命中为 `human`，单独命中分别为 `billing`/`account`，否则 `general`。不额外引入词边界匹配。
- 最终明确提交 `result.md`（或 `original_name=result.md` 的宿主交接映射文件），`files=[]`。文件内容必须为纯 JSON 数组，按输入原始顺序逐项输出且仅有 `id/category/normalized` 三个字符串字段。宿主读取完整文件并精确比较解析后的值；允许合法 JSON 排版空白和键顺序变化，不允许 Markdown 围栏、解释、重复键、NaN/Infinity、额外字段、错序、漏项或多项。
- `completed=true` 还要求会话正常完成、宿主验收通过、精确匹配成立，且实际 elapsed、calls、计费预算 tokens 均未超限。仅 `exact_match=true` 或进程退出 0 不能替代完成判定。

固定实验规模与隔离：

| 项目 | 协议与统计口径 |
| --- | --- |
| 数据划分 | 1 个训练 task、2 个 eval task；task/record ID 全局唯一，train/eval 归一化文本不重叠。属于 task-instance-disjoint，**非 family-disjoint** |
| 重复与分母 | 3 rep × 3 模式 × 2 eval = **18 eval**，每模式 6 次；每 rep 另做 1 次 memory 训练，共 **3 train**，训练成本单列 |
| 顺序 | 每 rep 先训练，再依次轮换 single→multi→memory、multi→memory→single、memory→single→multi；各模式使用同一任务列表顺序 |
| 预算 | 每个 train/eval task 独立上限 14 calls / 70000 tokens / 100 秒，多角色共享该 task 预算；同预算上限不等于相同实际消耗 |
| single | coder 入口，关闭记忆，只有 `fs_read/fs_write/fs_list/finish` |
| multi | coordinator 入口，关闭记忆，增加 `delegate/message` 与自动调度 |
| memory | 与 multi 相同角色/工具权限，每 rep 重新训练；每个 eval 复制该 rep 训练记忆，eval 经验不回流、不跨题累计 |
| 工具边界 | 仅 Markdown 文件与允许的协作工具；不执行 Python/Git、不联网搜索，也不提供人工交互工具 |

所有目标均包含完整规则，记忆不是唯一答案源。训练失败仍保留该失败及成本，后续以实际训练副本运行；不能伪造经验或筛掉失败 rep。记忆使用真实会话存储与检索，不是模型参数训练；有检索不等于被有效使用，零检索也应如实报告。固定数据、轮换与预算可复现，但 LiveLLM 未提供 seed/temperature 控制，不保证响应逐字复现。100 秒是同步边界预算，不是阻塞 I/O 的硬终止；超时的实际 elapsed 如实记录并判失败。

完成后读取输出目录的 `results.json` 与 `report.md`：核对 backend、tasks/rules 哈希、Python/Unicode 版本、3 个 repetition、逐次 outcome 与模式聚合。失败、预算耗尽和等待人工均计入评测分母；未知 tokens 保留 `null`，`known_tokens` 只是已观测部分，`budget_charged_tokens` 可能含保守预留扣费，不能互相替代。训练聚合与 eval 聚合分开，必要时由逐 rep 数据报告波动。CLI 退出 0 只表示报告生成，不保证任务通过；未产生完整报告时记录“待写入/未完成”，不按目录存在推定成绩。

报告保留任务、规则、逐次指标及 memory retrieval IDs；当前脚本在 live 运行中保留权限为 700 的私有 sessions 和逐任务 checkpoint，以便中途失败后仍能追溯已完成任务；仅 `report.md`、`results.json`、`checkpoint.jsonl` 适合公开，不能公开 sessions。实验不持久化密钥、原始转录、候选正文或原始异常到公开文件。引用结果时注明 **development / non-official**，不能把严格 oracle 的通过率扩展为一般客服能力、代码执行正确率或官方成绩。两个 eval task、3 rep 不足以证明显著提升，更不能把同一规则族内实例分离写成跨任务族泛化。

### 12.3 每次演示保存什么

| 证据 | 应记录内容 | 分享边界 |
| --- | --- | --- |
| 版本与环境 | 日期、Python/依赖版本、Git HEAD、工作树是否有未提交改动、启动参数名与预算 | 不记录凭据值；只有 HEAD 不足以复现未提交工作树 |
| 输入 | 任务目标、初始 recipients、checks、记忆开关、offline/live | 外发前审查用户文本 |
| 身份与状态 | job ID、automation ID、源/后续 ID 对应、实际状态 | 不把历史快照当当前运行状态 |
| 产物 | 指定角色、提交路径、文件内容及必要的 SHA-256 | 预览存在与明确提交分别记录 |
| 验收 | passed、verification、verification_scope、候选/验证子任务数量 | 如实记录失败、未知和未验证 |
| 调度 | 委派/返回/消息/分派事件，实际处理角色 | 页面仅最近最多 256 条脱敏事件，不是完整转录 |
| 预算 | calls、tokens、elapsed_s、配置上限 | 未返回或未知不填零；等待人工也占时间 |
| 后端执行 | 是否配置、审批决定、输入哈希、镜像/目标、退出码、实际输出 | 不把 mock 或静态审阅写成真实执行 |
| 评测 | manifest、backend、modes、results.json、report.md | 保留 synthetic/development 标识，不写官方成绩 |

截图或人工记录应围绕任务 ID 和上述字段。`/api/state` 含 CSRF token，原始运行目录可能含转录、消息、审批及敏感内容，不能整包视为脱敏材料。CLI 的 `--result-summary` 是单独的安全摘要入口；Web 当前没有同名的一键导出按钮。缺少某项证据时记录“未采集”，不要补造。

## 13. 故障排查

| 现象 | 优先检查 | 处理与证据边界 |
| --- | --- | --- |
| 页面无法连接 | 服务终端、精确 URL、端口占用 | 按实际输出打开；不根据历史 8873 记录宣称服务仍在 |
| `WEB_START_FAILED` | root 父目录/权限/符号链接、端口、配置、后端参数完整性 | 从离线新 root 排查；程序只输出固定错误码，不公开凭据或原始异常 |
| `FORBIDDEN` | Host、Origin、页面是否来自当前服务、CSRF 是否过期 | 从服务地址重新打开并刷新；不关闭校验 |
| 找不到模块或依赖 | 当前目录、Python 版本、激活的 venv | 在项目根使用正确解释器安装 requirements |
| `INVALID_CHECKS` / `INVALID_FIELDS` | 数组、三字段、角色、平面 md/txt、未知字段 | 按本文 JSON 重填；不能用 `.py` 或自定义 passed |
| 离线主 demo 不生成源码 | 顶部模式是否为离线 DEMO | 固定模型只做入口检查；主链路换 LIVE |
| 候选完成但 unverified | checks 是否留空或 followup 新建 | 正常边界；需要检查时新建显式 checks 任务 |
| `rejected` 或文档检查失败 | 原样词串、角色、提交清单、最后 frame | 文件在列表中不够；保留失败，修正后创建新任务 |
| `TURN_LIMIT` / 预算耗尽 | 每 frame 轮数、总调用、总时间、重复消息 | 缩短目标或改双角色脚本；调整预算需记录，不抹去失败 |
| `ONE_TOOL_PER_TURN` | 模型是否同轮提交多个工具调用 | 提醒每轮一个；反复失败则终止本轮结论为未完成 |
| `HANDOFF_CONFLICT` / `HANDOFF_FAILED` | 实际 mapping、文件是否明确交接、同名冲突 | 不跨角色读目录；新任务或规划新文件名，不猜随机路径 |
| `PYTHON_UNAVAILABLE` / `PUBLISH_UNAVAILABLE` | 服务能力与完整宿主参数 | 文档 smoke 可继续并记录未执行；真实演示按第 9 节另行准备 |
| `PENDING_EXPIRED` | 请求是否超时、已处理、预算结束 | 不重复使用审批 ID，不复用旧授权 |
| `FOLLOWUP_UNAVAILABLE` | worker 是否退出、源任务状态、是否重启 | 等待同步；上下文丢失则新建任务，不恢复旧 session |
| `AUTOMATION_BUSY` / `QUEUE_FULL` | 是否已有活动任务、队列状态 | 不重复手动触发；暂停不会取消当前任务 |
| 提交超时但不知道是否创建 | 网络恢复后的任务列表 | 先刷新核对新 ID，再决定重试，避免重复任务 |
| 重启后 interrupted | 重启前是否仍有活动 job | 不会恢复执行栈、消息或审批；启用的周期从当前时间重新计算 |

## 14. 完成定义、版本与已知限制

一次基础演示可判为“文档协作展示完成”，需要同时满足：

- 能确认当次服务模式、任务 ID、预算和角色选择。
- 主链路有实际委派及源码交接证据，coder、reviewer、coordinator 的文档可查；或明确说明本次使用的是备用消息 demo，而非主链路。
- 宿主 checks 有真实返回结果，能解释 smoke 的边界；若失败或未验证，结论相应写失败或未验证。
- 实际读过源码和审阅意见，记录缺陷与剩余验证；没有执行时明确写“未执行 Python 测试”。
- automation 展示了手动触发、暂停及携带 checks 的独立任务；followup 展示了新 ID 和不继承检查，或明确记录因资格限制未能展示。
- 按第 12 节保存必要证据，演示结束时确认周期已暂停，并说明仍在运行的任务状态。

“代码运行验证完成”还必须有获批执行的真实结果及输入绑定；“发布完成”还需真实发布与独立远端核查。这两项不属于基础文档 smoke 的默认完成条件。

本轮状态日期为 **2026-11-24**。当前工作树续验完整 pytest 为 **2326 passed、4 skipped**；triage 专项为 **105 passed**，CI 口径 Ruff 与 diff-check 通过，validate-only 产物已生成。4 个 skipped 是需显式启用的 Docker 项，不代表容器测试已运行；本轮未核验远端 CI、Docker 或真实模型效果。注释英文化及此前 AST 记录保留为历史范围结论，不覆盖新增 triage 实现。

上一轮 PR #3–#9 已在 #2 上堆叠推送，各当前 SHA CI 成功，尚未合并；当前工作树另有本轮改动，不能用上一轮 CI 替代本轮远端验收，也不假定默认分支包含未合并内容。本轮未启动真实 HKGAI triage，因此暂无本轮模型结果；8876 主 Demo 待 Docker 审批、尚无执行结论。外部课程 PPT 共 12 页，结构与 notes 核验完成、视觉复核未完成；这不改变角色文件工具仅支持文本/代码的边界。进一步契约见 [MVP 说明](MVP.md)，项目导航见 [README](../README.md)。

已知限制：单 session 同步串行；角色共用预算；默认 24 calls、200000 tokens、300 秒、每 frame 12 turns，Web 最多并发 4 个 job。时间预算在同步调用边界检查，不是阻塞模型/工具调用的硬终止。任务过长、人工等待或反复消息都可能耗尽预算。

服务是本地协作原型，回环与 CSRF 约束不构成多租户认证。重启只保留配置和部分历史记录，不恢复会话、工具或审批；历史产物预览及 followup 可能不可用。前端每 2 秒同步，显示可能滞后。目录与文件格式受限，消息调度、文本 smoke、记忆和开发评测均有明确范围；它们的存在不能推出多 Agent 优于单 Agent、记忆提升、课程官方成绩或生产可用性。
