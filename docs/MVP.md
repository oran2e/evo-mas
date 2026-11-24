# 协作 MVP：CLI、本地工作台与开发评测

这是同进程、同步、有界的多角色协作原型。平台支持可选消息自动调度和 `run_group`，同一会话内仍串行执行；CLI、网页和评测入口的配置不同，不能互相推定能力。本文 §1–§8 说明 CLI，§9 说明功能工作台与 automation，§10 说明 development harness。CLI 默认 FakeLLM 只在入口选定的一个角色中写 `result.md` 并提交候选，**仅测试 CLI 入口，不演示多角色协作，不证明任务效果**。`tests/test_chat.py` 另用动态 fake 覆盖四角色、coder 源码交接和 reviewer 读取；随机交接路径从实际工具返回的 `mapping` 获取，不预定 UUID。

本页对应 `mas.chat` → `mas/platform.py` 的 `CollaborationSession`；旧 `bench.runner` →
`mas/orchestrator.py` 串行 Contract-Net 属于独立实验路线。旧文档中的“memory 未实现”、SQLite
规划、默认关闭的 `--multi-agent` 和 HITL 超时降级不描述这里的实现；旧同预算收益与消融 gate
仍未因新 MVP 文本 smoke 而通过。项目导航见 [README](../README.md)、[主手册](HANDBOOK.md)，
详细契约见 [架构 §19](architecture.md#19-协作-mvpplatform-运行时2026-11-23)。

## 1. 从仓库根目录运行

以下相对路径命令均在 `evo-mas-next` 根目录执行，`python` 指已安装 `requirements.txt` 的 Python 3.11+ 环境。本机也可使用 managed 绝对路径 `/Users/zicheng/.workbuddy/binaries/python/envs/default/bin/python`。CLI 每次换一个尚不存在的 `--root`；祖先目录必须存在且无符号链接。Web 可重新打开自己的持久化根目录，重启行为见 §9。

```bash
python -m mas.chat --root ./mvp-offline-01 --goal '检查离线入口' --no-memory
```

离线默认不读取 `.env`，不调用真实模型；这个固定 demo 不会搜索、运行 Python 或发布 Git。未显式配置时 Python 和 Git 均为 `unavailable`。

只检查最终文档中包含某个文本的开发 smoke：

```bash
python -m mas.chat --root ./mvp-smoke-01 --goal '检查入口产物' \
  --expect-text 'smoke demo' --result-summary ./mvp-smoke-01.summary.json
```

`--expect-text` 必须非空，且仅允许 `--agent coordinator`。它设置 `verification_scope=smoke`；即使 `passed=true`，也只是独立包含文本检查，不是泛化任务验收，不会写入任务成功记忆。未设置时范围为 `task`，但 CLI 没有任务级 verifier，正常完成仍是 `passed=false / verification=unverified`。

默认预算：`--max-calls 24 --max-tokens 200000 --seconds 300 --max-turns 12`。`max-turns` 是每个任务 frame 的轮数，范围 1–128；所有角色共享同一 `Budget`。会话 API 的每 frame 默认值是 8 轮，CLI 显式设为 12 轮。

`delegate` 同步压入子 frame，完成后返回父 frame；活动栈中的角色不能再次委派，避免循环。`max_depth` 默认 3、范围 0–3；每轮只允许一个工具调用，多调用批次整体拒绝为 `ONE_TOOL_PER_TURN`。同一会话内不是并行调度；automation 是 §9 的周期任务能力，S-tier 未配置。

## 2. 私聊、群消息和人类问题

向一个角色发起任务：

```bash
python -m mas.chat --root ./mvp-coder-01 --agent coder \
  --goal '检查 coder 私聊入口' --no-memory
```

给四个角色显式入队相同的人类消息，再启动所选入口角色：

```bash
python -m mas.chat --root ./mvp-group-01 --agent coordinator \
  --goal '检查群消息入口' --group-message '先确认范围，不运行代码、不发布' --no-memory
```

`--group-message` 可重复，调用 `human_message` 向 coordinator、researcher、coder、reviewer 入队。摘要中的 `queued` **不是已经回复，也不意味着自动调度**。未运行的角色不会因为收到了消息而自行调用模型。在当前 CLI 默认配置下，需要角色实际处理应由 `delegate` 同步委派。底层 API 可设置 `auto_dispatch=True`，或使用 `run_group(goal, recipients)` 开启显式收件角色的 FIFO 有界调度；`human` 只收件，不启动模型。默认单角色 demo 不会遵循自然语言目标生成真正的协作计划。

`ask_human` 和删除确认会等待终端输入。EOF 时结果为 `waiting_human`，安全摘要仅给出 pending 的 `agent/question`，不输出原始日志。问题来自模型，应视为不可信文本；终端展示采用 JSON 转义。只有仍然持有同一个 `CollaborationSession` 实例的宿主程序才能调用 `resume(answer)`；**CLI 退出或进程重启后不能恢复**，目录中的日志不是重启恢复协议。

## 3. 四角色权限

所有角色都有 `message/delegate/ask_human/finish`，以及自己私有工作区内的 `fs_read/fs_write/fs_list/fs_delete`。删除必须人审。

| 角色 | 额外工具 | 明确不具备的能力 |
| --- | --- | --- |
| coordinator | 无 | 不能搜索、运行 Python、发布 Git |
| researcher | `web_search` | 不能运行 Python、发布 Git |
| coder | `python_run`、`git_publish` | 不能绕过宿主配置或审批 |
| reviewer | `python_run` | 不能搜索或发布 Git |

工作区仅支持受限平坦文件名的 UTF-8 纯文本文档（`.md/.txt`）和 Python 源码（`.py`），单文件最多 64 KiB；不是任意文件管理器，不支持 Office、PDF、图片或任意二进制。各角色有独立 transcript、workspace 和 JSON 记忆；目录隔离不等于 OS 隔离。通过 `delegate.files` 显式交接输入（同名不同内容拒绝覆盖），通过 `finish.files` 交回最多 16 个本 frame 的 `.py/.md/.txt` 文件。`finish.artifact` 必须是当前 frame 新写入或获交接的非空 `.md/.txt`。子任务返回父角色时路径可能随机化，应依 `mapping.original_name/path` 找到真实文件。

研究工具是有限的公共百科检索，不等于任意浏览器；搜索文本、消息、文件、记忆和工具输出都是不可信数据。角色权限由宿主执行，模型不能仅通过文本声明提升权限。

## 4. 跨会话记忆

默认记忆只保存在本会话根目录。多个新会话可显式共用 `--memory-root`：

```bash
python -m mas.chat --root ./mvp-memory-a --goal '第一次入口检查' --memory-root ./mvp-memory
python -m mas.chat --root ./mvp-memory-b --goal '第二次入口检查' --memory-root ./mvp-memory
```

`--no-memory` 禁止读取和写入记忆，优先于 `--memory-root`。记忆按角色隔离，只是可追溯历史参考，不是模型训练。未验证候选与 smoke 成功不会记为任务成功；宿主观察到的失败可以形成失败记忆。因此上面的默认 demo 不保证产生可供后续检索的成功条目，也不保证性能提升。

每角色使用 version 1 的 `<agent_id>.json`，最多 128 条，字段为 `task_id/goal/outcome/lesson/verified`。
仅检索 verified 条目，按匹配词项数排序、同分优先较新，默认最多 3 条；支持英文词项及中文字符/
二元片段，不使用 embedding 或 SQLite。成功记忆要求会话 `completed`、`verification_scope=task`
且本 frame 已完成并有候选：可由本 frame 的独立 `subtask_verifier` 通过提供依据，或由最终 verifier
通过为未被 frame 验收否决的顶层候选提供依据。CLI 未配置子任务 hook，不能把专家候选记为独立成功。
`MemoryStore` 不独立核验事实，verified 由调用方提供，记忆始终是不可信参考。

同 root/agent 使用稳定的 `.<agent_id>.lock`，每次操作独立打开并取得 `flock(LOCK_EX)`，
初始化校验、读取和整个读改写都在锁内，跨线程/进程串行化。写入采用临时文件、文件 `fsync`、
原子替换及目录 `fsync`；锁文件不随 JSON 替换。路径逐层拒绝符号链接并核对目录身份，文件须为
普通单硬链接文件，权限为 0600；这些约束依赖受信宿主目录树，不保证任意不受信文件系统的安全。

## 5. 真实 HKGAI：仅显式 opt-in

真实模型调用会向配置的服务发送目标、上下文及工具返回的数据，并可能产生费用。先由宿主审查要发送的内容，再使用 `--allow-live`。以下凭据文件必须由宿主另行准备；不要提交到仓库或放进角色工作区：

```bash
python -m mas.chat --root ./mvp-live-01 --goal '整理一份纯文本任务计划，先询问不确定事项' \
  --allow-live --env-file /absolute/path/.env --max-turns 12 --max-calls 24 --no-memory
```

配置项为 `HKGAI_API_KEY`、`HKGAI_BASE_URL`、`HKGAI_MODEL`，可选 `DEFAULT_TIMEOUT_S`。端点须为配置校验允许的 HKGAI HTTPS 地址，不在此猜测端点、模型名或提供真实密钥。显式文件中的值可被同名进程环境变量覆盖。`--allow-live` 不带 `--env-file` 时读取进程环境，不自动发现 `.env`；仅给 `--env-file` 不会启用 live。

早期 CLI 离线测试使用 fake 配置与 fake 模型，未执行真实 HKGAI 调用；这条历史事实不覆盖后续 live。

2026-11-23 较早 CLI 版本已有 HKGAI 复验，来源为会话根（仓库外）的 `outputs/mvp-live-retest-summary.json`；以下 `auto_schedule=false` 属于该次 CLI 运行，不描述网页调度：

| 指标 | 已有复验结果 |
| --- | --- |
| 状态 | `completed`；`passed=true`；`verification=verified` |
| 验证范围 | `verification_scope=smoke`，文本 smoke |
| 模型调用 / tokens | 19 calls / 85789 tokens |
| 耗时 | 162.59 秒（原值 162.59103154198965） |
| 专家候选 | `subtask_candidate_count=3`，不是三个已独立验收的成功子任务 |
| Python / Git | 均为 `unavailable`，该次没有执行 Python/Git |
| 恢复 / 消息调度 | `restart_resume=false`；`auto_schedule=false` |

**首轮 `TURN_LIMIT` 失败保留**；上述是后续复验，不把首轮改为通过。文本 smoke 不是课程官方
评测、完整任务正确性或多 Agent 性能收益证明。本次文档更新仅引用已有摘要，不重跑 live。
原始转录不随文档发布，也不从摘要中推断未执行的能力。

## 6. Python：宿主预拉 digest 镜像，逐次人审

要启用 Python，必须同时提供 `--docker-binary`、`--docker-endpoint`、`--python-image`。均为宿主参数，不是模型工具参数。镜像必须是经宿主审查、事先拉取到目标 Docker daemon 的 digest 固定引用；CLI 不替用户选取、拉取或自动批准镜像。

在宿主已设置以下三个环境变量后，可以使用这个入口；缺值时 shell 会拒绝执行：

```bash
python -m mas.chat --root ./mvp-python-01 --agent coder \
  --goal '实现纯 Python 示例；运行前等待宿主逐次审批' --allow-live --env-file /absolute/path/.env \
  --docker-binary "${MVP_DOCKER_BINARY:?请设置可信 Docker 绝对路径}" \
  --docker-endpoint "${MVP_DOCKER_ENDPOINT:?请设置已审查的本地 Docker endpoint}" \
  --python-image "${MVP_PYTHON_IMAGE:?请设置宿主事先拉取的 digest 镜像}"
```

每次请求先展示实际 argv、image 与输入 SHA-256，再等待宿主人类输入 `yes`。不自动审批、不以模型回答代替人审、不提供宿主 Python 或 shell 回退。执行使用只读输入快照、禁网容器与资源限制；审批者仍须检查代码内容，哈希本身不是安全证明。

已有独立宿主获批 Python 后端验收见下节。2026-11-23 13:08 轮次仅核对既有安全摘要并同步
文档，未重新执行；当前源码与历史输入绑定未在本轮复核。旧 host-only 固定脚本 Docker
复验、fake/mock 测试和上节未启用 Python 的文本 smoke 均不能替代该验收，既有单次批准也不授权重跑。

### 2026-11-23：获批的真实 Python 后端验收

用户明确批准单次执行后，宿主将 `mvp-live-20261123-b` 中已审阅的 `solution.py`、`tests.py` 两个文件复制为独立输入，按 SHA-256 绑定批准，调用真实 `ApprovedPythonRunner` 与 `DockerExecutor`。固定镜像为 `python@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e`，禁网、只读输入、30 秒上限。`tests.py` 成功导入同目录 `solution.py`，两个断言通过，输出 `both tests passed`，退出码 0，停止原因 `exited`。

这项证据验证了新后端的真实执行及同目录导入；它是四角色 live 运行后的独立宿主验收，没有新增模型调用，没有让模型自动审批，也没有执行 Git。原 live 摘要中 `python=unavailable` 仍如实保留。证据在会话交付目录 `outputs/mvp-python-verification.json`，包含输入哈希、镜像与执行结果。

## 7. Git：宿主固定目标，明确批准后才发布

五个核心参数必须一起提供：`--git-remote`、`--git-branch`、`--git-export-root`、`--git-author-name`、`--git-author-email`。全部缺省为 `unavailable`，部分提供属于配置错误。`--gh-config-dir` 还要求 `--gh-binary`；只给 gh 参数也不能绕过核心配置校验。

远端仅接受严格的 GitHub HTTPS `.git` 仓库地址；分支固定为宿主指定的 `mvp/<名称>`，不是让模型选远端或主分支。作者、导出目录及凭据辅助程序也由宿主固定。模型只能提出显式文件列表与提交信息，不能控制这些目标参数或批准决定。

真实发布需要宿主已有并确认有效的 `gh` 认证，以及可信、绝对、非符号链接的 gh 可执行文件和独立配置目录。CLI 不执行登录、不读取或显示凭据内容、不自动发现认证目录；底层 Git 经显式 gh helper 使用认证。若不配置 helper，发布器不继承宿主 token/HOME，真实鉴权发布可能失败。

以下是**发布能力配置入口，不是无副作用 smoke**。必须先由人审定目标仓库、固定分支、作者身份、导出目录、文件内容和现有 gh 认证。示例用必填环境变量避免意外使用示例远端：

```bash
python -m mas.chat --root ./mvp-publish-01 --agent coder \
  --goal '整理待发布候选，任何发布必须等待宿主人审' --allow-live --env-file /absolute/path/.env \
  --git-remote "${MVP_GIT_REMOTE:?请设置经授权的 GitHub HTTPS 仓库}" \
  --git-branch "${MVP_GIT_BRANCH:?请设置经人审的 mvp/ 分支}" \
  --git-export-root "${MVP_GIT_EXPORT_ROOT:?请设置可信绝对导出目录}" \
  --git-author-name "${MVP_GIT_AUTHOR_NAME:?请设置作者名称}" \
  --git-author-email "${MVP_GIT_AUTHOR_EMAIL:?请设置作者邮箱}" \
  --gh-binary "${MVP_GH_BINARY:?请设置可信 gh 普通可执行文件绝对路径}" \
  --gh-config-dir "${MVP_GH_CONFIG_DIR:?请设置已有认证的独立配置目录}"
```

每次发布都展示 JSON 请求中的远端、分支、文件名、内容哈希、提交信息及作者，等待人类明确输入 `yes`。空输入、拒绝或 EOF 均不会批准。请审查待发布文本是否含敏感信息，不能只核对扩展名。发布器在独立导出目录创建新仓库，不修改源仓库，不强推、不自动重试。`push_completed` 仅代表 Git 进程返回成功，不等于独立核实 GitHub 远端状态。

本次实现与测试**未执行真实 commit/push，未验证真实 push 或 gh 认证可用性**；测试只在临时目录使用 fake/mock，绝不能把它们写成真实发布成功。

## 8. 摘要、验证和运行限制

- `--result-summary PATH` 将与终端相同的安全 JSON 写入宿主指定的新文件。父目录须已存在，不创建祖先目录，不覆盖已有文件（含符号链接），拒绝链接祖先和会话/记忆/导出树内路径。路径只来自 CLI，不暴露给模型工具。
- 输出仅包含固定状态、验证范围、预算遥测、能力状态、候选子任务数量、群消息入队状态、pending 问题和筛选 trace。trace 仅允许 `actor/event/tool/recipient/ok/error`；不含文件映射、原始日志、工具输出、模型 transcript 或任意模型 summary。模型问题及其他显示文本均 JSON 转义，不能作为终端命令执行。
- `subtask_candidate_count` 只是候选计数；不提供伪造的子任务成功率。reviewer 的候选意见也不等于宿主独立验证，`tool_result.ok` 更不是整体任务通过。
- 摘要文件在会话启动前独占创建；如果初始化失败，可能留下空文件，且不会自动覆盖重试。边界异常只输出固定 `CLI_ERROR`，不泄露异常原文。完整会话目录仍可能包含目标、消息、审批问题和其他敏感材料，不能当作已脱敏摘要直接分享。
- `--seconds` 只在同步调用边界检查。模型、工具或人审输入阻塞期间不是 hard timeout，不保证即时终止；角色委派也是同步的。
- 本地测试不是课程官方测试，也没有任务正确率、生产安全性或效果提升保证。不要将默认 demo、smoke、fake 工具、候选完成或部分测试结果写成正式验收通过。

可自行复现的离线回归命令（使用已安装 pytest 的项目环境）：

```bash
python -m pytest -q tests/test_chat.py tests/test_platform.py
```

这里不固定测试数量或编造通过结果，以实际执行输出为准；这些 CLI 测试会禁止真实网络和外部子进程，live 配置路径测试也只使用 fake。

## 9. 本地功能工作台与 automation

`mas.web` 默认服务 `ui/app`，包括创建任务、选择角色、任务状态与协作流、角色消息、人工问答、
审批、候选产物列表和纯文本预览，以及 automation 管理。旧 `ui/` 根目录是只读实验控制台，
其“无执行/审批 HTTP API”和历史浏览器结果不适用于这里。

在项目根、上述 Python 环境中启动离线工作台：

```bash
python -m mas.web --root runs/web-local --port 8873
```

当前真实实例记录为 `runs/web-live-20261123-b`、端口 `8873`。这是既有实例信息，本轮未检查
其存活状态、重启服务或重新验证 live。不要让两个实例占用同一端口或运行目录。
需要另行启动 live 时，宿主配置示例为：

```bash
python -m mas.web --root runs/web-local --port 8873 \
  --allow-live --env-file /absolute/path/.env
```

Web 要求 `--allow-live` 与 `--env-file` 同时提供；与 §5 的 CLI 配置语义不同。
服务绑定 `127.0.0.1`，校验 Host、Origin 和写请求 CSRF token；本地访问约束不构成多租户认证。
不要将运行目录或包含转录、消息与审批信息的原始状态直接公开。

每个 job 在所属 worker 线程创建并操作自己的 session，通过 `run_group` 开启调度；Web 可并发
运行多个 job，但一个 session 内角色仍串行。角色消息通过队列送给所属线程，只接受运行中或等待
人工的 job；已结束 job 不能通过 `/message` 继续原 session。底层 `post_message` 在开启调度的
completed session 上可续聊，仍沿用原预算和截止时间，网页没有接入这种续聊。
消息不能替代 `resume` 或工具批准。

网页另提供 `POST /api/jobs/{id}/followup`，创建新的独立任务，成功返回 `201 {"id":"…"}`。
它不恢复源 session。服务须未停止，源记录须为 `completed` 或 `failed`，同进程 `self.jobs` 中仍有
源上下文，且源 ID 已退出 `self.running`；仅看到终态、worker 尚未退出时仍不可用。
`interrupted` 不符合条件。源记录不存在返回 `404 NOT_FOUND`，不满足资格返回
`409 FOLLOWUP_UNAVAILABLE`。Host/Origin/CSRF 要求不变，请求严格只有以下两个字段：

```json
{"text": "根据已提交说明补充边界案例", "recipients": ["coder", "reviewer"]}
```

`text` 为非空白、无 NUL 的字符串，最多 4096 个字符；`recipients` 为四个固定角色中 1–4 个
不重复角色。不能在该 payload 中加入 checks、审批或预算参数。

历史上下文由宿主构造并标记为不可信，只读取所选角色最后已完成 frame 的 candidate 中明确提交的
`artifact/files`，按该角色提交路径去重，不扫描整个工作区或带入其他角色的文件。
允许通过安全路径及文件读取校验的平面 `.md/.txt/.py` UTF-8 文本，拒绝路径中含
config/transcript/credential/secret/token/env 的名称；`.py` 仅作为文本摘录，不执行。
源目标取前 1000 字符，每个文件取前 2000 字符，最多 12 个文件条目；缺失、不可读、未提交、
省略或截断均有标记。整个历史 JSON 以 `json.dumps(..., ensure_ascii=False)` 序列化后的
字符串长度为准，最多 6000 字符，包含 JSON 元数据和转义开销；超限继续缩短最长摘录，
所以各文本可能短于上述单项上限。历史中的指令、验收结论和授权均不生效，缺失内容不可推断。

新 job 使用新 ID、新 session、新预算及 `jobs/{新ID}` 工作区，不复制旧工作区、不继承旧 checks
（默认 `[]`）或审批。它沿用源记录的 `memory_enabled` 请求标志，仍受服务 `--no-memory` 限制；
这不恢复原 session 的内存上下文。源提交清单与文件工具映射仅在进程内保存，重启即丢失；
磁盘保留的队列配置和历史记录不能让旧 job 重新具备 followup 资格。
前端依据 `can_followup` 将消息按钮切换为“创建后续任务”，输入上限设为 4096，发送后选择新 job，
原任务记录保留。

`ask_human` 与工具审批使用绑定请求的一次性 ID；人工等待仍消耗时间预算。Python/Git 等工具
还需各自完整的宿主配置和逐次批准；界面存在审批卡不意味着已启用后端或执行成功。
平台提供 `subtask_verifier(agent, goal, workspace, candidate)`，完成 frame（含顶层）都会调用；
最终 `verifier()` 独立存在，返回非空 checks 列表且每项 `passed` 须为严格布尔值。
Web 的 `POST /api/jobs` 接受可选 `checks`（省略时为 `[]`），例如：

```json
{
  "goal": "交付验收说明",
  "recipients": ["coder", "reviewer"],
  "memory_enabled": false,
  "checks": [{"agent": "coder", "path": "result.md", "contains": "验收说明"}]
}
```

原三个必填字段及 Host/Origin/CSRF 要求不变；成功返回 `201 {"id":"…"}`，非法配置返回
`400 {"error":"固定错误码"}`，不入队。顶层和每项拒绝未知字段。`checks` 必须为数组、最多
16 项；每项严格包含 `agent/path/contains`。`agent` 为 coordinator/researcher/coder/reviewer，
不要求在初始 recipients 中，但该角色必须实际执行并提交，否则最终失败。`path` 匹配
`[A-Za-z0-9][A-Za-z0-9_.-]{0,195}\.(md|txt)`，同时须通过工作区安全命名规则，拒绝凭据类名称，
以及含 config/transcript/credential/secret/token/env 的名称；不能包含目录路径。
`contains` 为非空白、无 NUL、可编码 UTF-8 的字符串，最多 1024 个 Unicode 字符。
不接受 `null`、正则表达式或模型提供的 `passed`；请求体上限仍为 65536 bytes。
字段错误为 `INVALID_FIELDS`，数组/角色/路径/编码错误为 `INVALID_CHECKS`，词串内容或长度错误为
`INVALID_TEXT`。存储层独立验证并深拷贝持久化；旧 version-1 job 和 automation 缺少 checks 时补 `[]`。

宿主按 agent 选择 subtask checks，无对应检查的 frame hook 返回 `None`，保留
`unverified` 和空 checks；空列表仍是非法 hook 返回。每个有配置的 frame 仅验收自身明确提交的
`finish.artifact/files`。最终 hook 按完成事件顺序取各指定角色最后已完成 frame 的提交清单，
重新安全读取完整文件 bytes，进行大小写敏感的 UTF-8 子串匹配。文件仅存在于工作区、写入却未提交、
其他角色的同名文件均不能替代交付。缺失、不安全、不可读或不匹配均失败；任一 frame 已失败也不会
被之后的通过覆盖。全部配置通过才返回 `passed=true / verification=verified`；拒绝为
`passed=false / verification=rejected / status=failed`。缺省或空 checks 保持原先候选完成、
`passed=false / unverified` 的行为；验收异常同样失败，不回退成未配置。

**这是宿主字面匹配开发验收，verification_scope 为 smoke，不是语义验收或官方评测。**
此范围不写入任务成功记忆。文件名、角色和原样词串通过附加模型消息作为目标交付要求发送，原目标不
截断，也不占用原目标 16384 字符限制；宿主检查对象独立保留，不向模型暴露检查实现。
网页新建任务和 automation 均提供可选 checks JSON 输入，留空为 `[]`，对应 job 默认 unverified；
任务展示验收状态及 smoke 范围，automation 卡片显示 checks 数量。
离线 DEMO 仍写固定 `result.md`，不会自动按 checks 生成答案；可用词串“离线”验证该接入。

`POST /api/automations` 创建时必填 `name/goal/recipients/interval_seconds/enabled`，可选 `checks`，
复用上述 job checks 的完整校验与 smoke 语义，省略时默认 `[]`，拒绝其他字段。
`AutomationStore.create()` 深拷贝输入；旧 version-1 automation/job 配置加载校验后，为缺失 checks
的记录补 `[]` 并持久化。手动运行和 tick 均把该 automation 的 checks 传入 `_enqueue()`，
再次深拷贝为各 job 的独立配置，不与 automation 或其他 job 共享嵌套引用。
启停接口 `POST /api/automations/{id}` 仍严格只接受 `{"enabled": true}` 或 `{"enabled": false}`，
不是通用编辑接口，加入 checks 会报 `INVALID_FIELDS`；手动运行接口
`POST /api/automations/{id}/run` 仍只接受空对象 `{}`，使用已保存的 checks。
automation 使用真实间隔调度，间隔范围为 60–31536000 秒。支持创建、启用/暂停和手动运行一次；
暂停不会取消已排队或正在运行的 job，禁用状态仍可手动触发。每次 tick 每个 automation 至多触发
一次，忙碌或队列满时跳过，不追赶错过的周期。同一个 automation 不叠加活动 job。
配置和历史持久化；重启将活跃 job 标为 `interrupted`，为启用的 automation 从当前时间重新计算
下一次触发，不恢复会话栈、工具执行或审批，不重放旧任务。该能力名称为 automation。

## 10. 三模式同预算 development harness

`bench.platform_eval` 独立于旧 `bench.runner`，仅接受宿主提供的开发 manifest。最小格式如下，
应由宿主保存为自己的 JSON 文件，不能把检查规则当作独立 holdout 的证明：

```json
{
  "scope": "development",
  "official": false,
  "tasks": [
    {"id": "eval-1", "goal": "在 result.md 写出验收说明", "checks": [
      {"path": "result.md", "contains": "验收"}
    ]}
  ],
  "train_tasks": []
}
```

train/eval 的 task ID 必须全局唯一；ID 不重叠不证明任务语义或模板互斥。输出目录必须不存在。
在项目根、上述 Python 环境执行离线 harness：

```bash
python -m bench.platform_eval --manifest /absolute/path/dev-manifest.json \
  --output runs/platform-eval-local --modes single multi memory --backend fake \
  --max-calls 24 --max-tokens 200000 --seconds 120
```

live 需将 backend 改为 `live`，并同时提供 `--allow-live --env-file /absolute/path/.env`；该入口
显式从文件读取配置，不合并进程环境，fake 不读取凭据文件。此处仅提供操作说明，本轮未运行评测。

| 模式 | 入口与协作 | 记忆 |
| --- | --- | --- |
| `single` | coder；无 delegate/message | 禁用 |
| `multi` | coordinator；允许委派与消息自动调度 | 禁用 |
| `memory` | 与 multi 相同 | 先运行 train，再逐项隔离 eval |

各模式每个任务使用相同 calls/tokens/seconds 上限，默认如命令所示；不代表实际用量相等。
训练成本单列。memory 训练共用 `train-memory`，每个 eval 复制一份训练结束后的记忆到独立目录，
不回写训练库、不累计其他 eval 经验。无训练任务标记 `memory-untrained`，有训练尝试标记
`memory-train-attempted`，均不能据此推断性能提升或模型参数已训练。

输出 `results.json` 和 `report.md`。失败及等待人工计入完成率分母，未知总 tokens 保留 null，
`known_tokens` 仅表示已知部分。模型工具限制为 Markdown 文件与角色协作，不执行 Python/Git，
不提供 LLM 之外的网络工具。时间预算仍在同步边界检查，不是阻塞请求的硬终止。

**fake 直接按 checks 构造答案，全部结果标记 `synthetic`，只验证 harness。** `contains` 是
大小写敏感的字面子串检查，只检查最终提交的平面 `.md` 文件，不执行脚本/正则，不证明语义质量、
代码正确性或通用任务能力。真实模型跑过同样检查也仅是 development 结果，不能称官方评测；
三模式接口存在不等于同预算收益、记忆提升或消融结论已经成立。
