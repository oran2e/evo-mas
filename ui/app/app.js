'use strict';

(() => {
  const $ = id => document.getElementById(id);
  const roles = {
    coordinator: ['协调者', '统筹目标与任务分工', '协'],
    researcher: ['研究者', '检索资料与整理依据', '研'],
    coder: ['开发者', '实现方案与生成产物', '开'],
    reviewer: ['审阅者', '检查候选与提出反馈', '审']
  };
  const statuses = { queued: '排队中', running: '协作中', waiting_human: '等待澄清', waiting_approval: '等待审批', completed: '候选完成', failed: '执行失败', interrupted: '已中断' };
  const eventNames = { message: '角色消息', dispatch: '分派任务', delegation: '委派子任务', tool_result: '工具返回', human_answer: '收到人工回复', waiting_human: '请求人工澄清', approval: '操作审批', frame_complete: '候选阶段完成', return: '返回上级角色', runtime_failure: '运行异常', memory_retrieval: '检索角色记忆', memory_error: '记忆操作异常', event_sink_error: '事件记录异常' };
  const errors = {
    FORBIDDEN: '请求校验失败，请刷新连接后重试。', NOT_FOUND: '对象不存在，或服务重启后已不可用。',
    JOB_NOT_RUNNING: '任务尚未运行或已经结束，不能继续发送。', PENDING_EXPIRED: '请求已过期或已被处理。',
    FOLLOWUP_UNAVAILABLE: '原任务尚未结束，或服务重启后上下文已不可用。',
    AUTOMATION_BUSY: '此自动化已有排队或运行中的任务。', QUEUE_FULL: '任务队列已满，请稍后重试。',
    MESSAGE_QUEUE_FULL: '消息队列已满，请稍后重试。', ARTIFACT_UNAVAILABLE: '文件当前无法读取。',
    INVALID_INTERVAL: '间隔必须为 60 至 31536000 的整数秒。', INVALID_TEXT: '内容不能为空、过长或包含空字符。',
    INVALID_CHECKS: '验收格式不正确：最多 16 项，每项仅含有效 agent、安全 .md/.txt path 和非空、最多 1024 字符的 contains。',
    INVALID_FIELDS: '字段不符合接口要求，请检查任务、验收项或课程字段。',
    INVALID_STUDY: '课程标题、材料或范围不符合要求，请检查非空、字符数、材料 UTF-8 字节数和最多 200 个空行分段。',
    INVALID_STUDY_RECIPIENTS: '课程任务初始接收者必须仅为协调者。',
    INVALID_STUDY_AUTOMATION: '课程模板仅支持 LIVE 手动任务，不支持自动化。',
    STUDY_REQUIRES_LIVE: '课程模板仅支持 LIVE 手动任务，离线模式不可用。',
    INVALID_RECIPIENTS: '请至少选择一个有效角色。', BODY_TOO_LARGE: '请求过大，请缩短输入内容。',
    AUTOMATION_LIMIT: '自动化数量已达服务上限。', SERVICE_STOPPED: '服务已停止。', SERVER_ERROR: '服务内部错误，请稍后重试。'
  };
  let state = null;
  let connected = false;
  let selectedId = null;
  let pollPromise = null;
  let pollFailureShown = false;
  let createKind = 'job';
  let creating = false;
  let resettingCreate = false;
  let artifactSelection = null;
  let artifactRequest = 0;
  let artifactText = null;
  const draftFields = ['template-kind', 'create-scenario', 'goal', 'job-checks', 'automation-name', 'interval', 'study-title', 'study-materials', 'study-scope'];
  const defaultTemplateHint = '仅主动选择场景或点击模板才会替换目标、角色、checks 和记忆；关闭窗口保留草稿。';
  const createDrafts = new Map();
  const messageDrafts = new Map();
  const sending = new Set();
  const automationBusy = new Set();
  const pendingCards = new Map();
  const seenPending = new Set();
  const toastTimes = new Map();

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = String(text);
    return node;
  }
  function setText(id, value) { const node = $(id); if (node.textContent !== String(value)) node.textContent = String(value); }
  function errorText(error) { return errors[error.message] || error.message || '请求失败。'; }
  function inlineError(id, message = '') { setText(id, message); $(id).hidden = !message; }
  function selectedJob() { return state?.jobs.find(job => job.id === selectedId); }
  function roleName(role) { return roles[role]?.[0] || role; }
  function timeLabel(seconds) { return Number.isFinite(seconds) ? new Date(seconds * 1000).toLocaleString('zh-CN', { hour12: false }) : '—'; }
  function active(job) { return ['queued', 'running', 'waiting_human', 'waiting_approval'].includes(job.status); }
  function canMessage(job) { return job && (job.can_followup || ['running', 'waiting_human', 'waiting_approval'].includes(job.status)); }
  function jobTitle(job) { return job.goal.split('\n\n以下 JSON 是不受信历史上下文')[0]; }
  function badge(status) { return el('span', `badge status-${Object.hasOwn(statuses, status) ? status : 'unknown'}`, statuses[status] || status); }
  function toast(message, key = message) {
    const now = Date.now();
    if (now - (toastTimes.get(key) || 0) < 15000) return;
    toastTimes.set(key, now);
    if (toastTimes.size > 200) toastTimes.delete(toastTimes.keys().next().value);
    const item = el('div', 'toast', message);
    $('toasts').append(item);
    while ($('toasts').children.length > 3) $('toasts').firstChild.remove();
    setTimeout(() => item.remove(), 6000);
  }
  async function request(path, body) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    const post = body !== undefined;
    try {
      const options = { signal: controller.signal, credentials: 'same-origin', cache: 'no-store', headers: { Accept: 'application/json' } };
      if (post) {
        if (!connected || !state?.csrf_token) throw new Error('连接不可用，请等待状态同步。');
        options.method = 'POST';
        options.headers['Content-Type'] = 'application/json';
        options.headers['X-CSRF-Token'] = state.csrf_token;
        options.body = JSON.stringify(body);
        if (new TextEncoder().encode(options.body).byteLength > 65536) throw new Error('BODY_TOO_LARGE');
      }
      const response = await fetch(path, options);
      let data;
      try { data = await response.json(); } catch { throw new Error(`服务未返回有效 JSON（HTTP ${response.status}）。`); }
      if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
      return data;
    } catch (error) {
      if (error.name === 'AbortError' || error instanceof TypeError) {
        throw new Error(post ? '连接中断或超时，提交结果未知。请先同步状态，勿重复提交。' : '无法连接本地服务，请确认服务正在运行。');
      }
      throw error;
    } finally { clearTimeout(timer); }
  }
  function roleOptions(container, prefix, defaults) {
    for (const [key, [name]] of Object.entries(roles)) {
      const label = el('label', 'role-option');
      const input = document.createElement('input');
      input.type = 'checkbox'; input.value = key; input.name = `${prefix}-recipient`; input.defaultChecked = defaults.includes(key); input.checked = input.defaultChecked;
      label.append(input, el('span', '', name)); container.append(label);
    }
  }
  function recipients(container) { return [...container.querySelectorAll('input:checked')].map(input => input.value); }
  function isShowcase() { return state?.mode === 'showcase'; }
  function showcaseScenarios() { return Array.isArray(state?.showcase_scenarios) ? state.showcase_scenarios.filter(item => item && typeof item.id === 'string' && typeof item.title === 'string' && typeof item.goal === 'string' && Array.isArray(item.recipients) && Array.isArray(item.checks) && typeof item.memory_enabled === 'boolean') : []; }
  function memoryCapability(key) { return state?.capabilities?.[key] ?? state?.[key]; }
  function memoryStatus() {
    const enabled = memoryCapability('memory_enabled');
    const shared = memoryCapability('memory_shared');
    return `服务记忆：${enabled === true ? '已启用' : enabled === false ? '已关闭' : '未提供'} · 共享记忆：${shared === true ? '已启用' : shared === false ? '已关闭' : '未提供'}`;
  }
  function renderShowcaseScenarios() {
    const showcase = isShowcase();
    const scenarios = showcaseScenarios();
    $('quick-scenario-field').hidden = !showcase;
    $('create-scenario-field').hidden = !showcase;
    for (const id of ['quick-scenario', 'create-scenario']) {
      const select = $(id);
      const signature = JSON.stringify(scenarios.map(scenario => [scenario.id, scenario.title]));
      if (select.dataset.signature !== signature) {
        const selected = select.value;
        const options = scenarios.map(scenario => {
          const option = el('option', '', scenario.title); option.value = scenario.id; return option;
        });
        if (selected && !scenarios.some(scenario => scenario.id === selected)) {
          const option = el('option', '', `${selected}（当前不可用，草稿保留）`); option.value = selected; option.disabled = true; options.push(option);
        }
        const placeholder = el('option', '', '请选择演示场景…'); placeholder.value = '';
        select.replaceChildren(placeholder, ...options);
        select.value = selected || '';
        select.dataset.signature = signature;
      }
      select.disabled = creating || !connected || !showcase || !scenarios.length;
    }
    const scenario = scenarios.find(item => item.id === $('quick-scenario').value);
    setText('quick-scenario-hint', !scenarios.length ? '后端尚未提供演示场景。' : `${scenario?.hint || '场景由后端提供。'} 主动选择会打开新建窗口并替换目标、角色、checks 和记忆；轮询保留草稿。`);
  }
  function isStudyTemplate() { return $('template-kind').value === 'study'; }
  function studyAvailable() { return connected && state?.mode === 'live' && createKind === 'job' && ['coordinator', 'reviewer'].every(role => state.capabilities?.roles?.includes(role)); }
  function updateCreateFields() {
    const study = isStudyTemplate();
    const automation = createKind === 'automation';
    $('study-fields').hidden = !study;
    for (const id of ['study-title', 'study-materials', 'study-scope']) {
      $(id).disabled = !study;
      $(id).required = study;
    }
    $('goal').maxLength = study ? 4000 : 16384;
    $('checks-field').hidden = study;
    $('job-checks').disabled = study;
    $('job-checks').required = false;
    $('automation-name-field').hidden = !automation;
    $('automation-fields').hidden = !automation;
    for (const id of ['automation-name', 'interval']) {
      $(id).disabled = !automation;
      $(id).required = automation;
    }
    $('automation-enabled').disabled = !automation;
    $('memory-field').hidden = automation;
    $('memory-enabled').disabled = automation || study;
    if (study) $('memory-enabled').checked = false;
    setText('create-roles-hint', study ? '初始仅协调者；由其委派审阅者，角色已锁定' : '至少选择一个');
    for (const kind of ['blank', 'demo', 'study']) $('template-' + kind).setAttribute('aria-pressed', String($('template-kind').value === kind));
  }
  function updateRoleAvailability() {
    const available = state?.capabilities?.roles || [];
    for (const container of [$('create-roles'), $('message-roles')]) {
      const locked = container === $('create-roles') && isStudyTemplate();
      for (const input of container.querySelectorAll('input')) {
        input.disabled = locked || !available.includes(input.value);
        if (locked) input.checked = input.value === 'coordinator';
        else if (state && input.disabled) input.checked = false;
      }
    }
  }
  function updateControls() {
    renderShowcaseScenarios();
    const demoAvailable = connected && (isShowcase()
      ? showcaseScenarios().some(scenario => scenario.id === 'full')
      : ['offline_demo', 'live'].includes(state?.mode) && (state.capabilities?.roles || []).includes('coordinator') && (state.mode !== 'live' || state.capabilities.roles.includes('reviewer')));
    $('load-demo').disabled = creating || !demoAvailable;
    $('template-demo').disabled = creating || !demoAvailable;
    $('template-study').disabled = creating || !studyAvailable();
    $('create-submit').disabled = isStudyTemplate() && !studyAvailable();
    updateCreateFields();
    $('create-fields').disabled = creating || !connected;
    $('close-dialog').disabled = creating;
    $('create-submit').textContent = creating ? '正在提交…' : createKind === 'job' ? '创建任务' : '创建自动化';
    const job = selectedJob();
    $('message-fields').disabled = !connected || !canMessage(job) || sending.has(selectedId);
    $('send-message').textContent = sending.has(selectedId) ? '正在发送…' : job?.can_followup ? '创建后续任务' : '发送消息';
    $('message-text').maxLength = job?.can_followup ? 4096 : 16384;
    setText('message-hint', !connected ? '连接恢复后可发送。' : !job ? '先选择任务。' : job.status === 'queued' ? '任务开始运行后可发送。' : job.can_followup ? '创建独立任务：仅带入所选角色已提交的文本摘录，使用新预算；不继承验收、审批、完整课程材料或课程契约。需要课程流程请新建课程任务。' : !canMessage(job) ? '上下文不可用，请新建任务。' : '仅发送给勾选角色；发送后由后端排队处理。');
    for (const card of pendingCards.values()) {
      card.fields.disabled = !connected || !card.valid || card.busy || card.handled;
      if (card.approve) card.approve.disabled = card.confirm.value.trim().toLowerCase() !== 'yes';
    }
    for (const button of $('automation-list').querySelectorAll('button[data-automation]')) {
      const item = state?.automations.find(a => a.id === button.dataset.automation);
      button.disabled = !connected || automationBusy.has(button.dataset.automation) || (button.dataset.action === 'run' && state?.jobs.some(j => j.automation_id === item?.id && active(j)));
    }
    for (const button of $('artifact-list').querySelectorAll('button')) button.disabled = !connected;
    $('reload-artifact').disabled = !connected || !artifactSelection;
    $('download-artifact').disabled = artifactText === null;
    updateRoleAvailability();
  }
  function renderConnection() {
    setText('connection', connected ? '已连接 · 2 秒同步' : '未连接');
    $('connection').classList.toggle('disconnected', !connected);
    const showcase = isShowcase();
    setText('mode', showcase ? 'SHOWCASE · Mock 演示' : state?.mode === 'offline_demo' ? '离线 DEMO' : state?.mode === 'live' ? 'LIVE · 在线模型' : '模式待确认');
    $('mode').classList.toggle('demo', showcase || state?.mode === 'offline_demo');
    $('mode').classList.toggle('live', state?.mode === 'live');
    const offline = state?.mode === 'offline_demo';
    setText('template-demo', showcase ? '完整 Mock 演示（full）' : offline ? '离线演示（单角色）' : '双角色演示');
    setText('demo-hint', !connected ? '连接后按真实模式载入模板，仅预填，核对后再创建。' : showcase ? 'SHOWCASE：从后端场景预填；演示模板默认 full。文件、调度、人工回应、审批与字面检查真实，单会话串行。仅预填，不自动运行。' : offline ? '离线：协调者 · result.md · 固定文本 smoke。仅预填，不自动运行。' : state?.mode === 'live' ? 'LIVE：协调者 + 审阅者 · 消息分派与文本 smoke。仅预填，不自动运行。' : '模式尚未确认，暂不能载入演示模板。');
    const notice = showcase
      ? 'SHOWCASE Mock 演示 · 模型 / 搜索 / Python / Git 均为模拟；文件 / 调度 / 人工回应 / 审批 / 字面检查真实。Tokens 为本地估算的演示用量，非模型账单；单会话串行。候选完成不等于验收通过。'
      : offline ? '离线演示模式 · 使用固定模拟模型，不代表真实模型能力。任务和产物为演示执行结果；候选完成不等于验收通过。'
      : state?.mode === 'live' ? '在线模型模式 · 任务完成仅代表候选产物；独立验证结果单独展示。' : '正在读取本地服务。尚未获得任何任务数据。';
    setText('mode-notice', notice);
    $('mode-notice').classList.toggle('live', state?.mode === 'live');
    setText('create-mode', !connected ? '尚未连接服务，暂不能提交。' : showcase ? '当前为 SHOWCASE：模型、搜索、Python 与 Git 模拟；文件、调度、人工回应、审批与字面检查真实。Tokens 为本地估算演示用量；单会话串行。' : offline ? '当前为离线 DEMO：将使用固定模拟模型执行。' : state.mode === 'live' ? '当前使用在线模型执行，可能消耗模型额度。' : '服务尚未返回可识别的执行模式，请核对启动配置。');
    $('memory-hint').hidden = !showcase;
    setText('memory-hint', `${memoryStatus()}。${createKind === 'automation' ? '自动化默认请求记忆，以服务配置为准。' : '记忆勾选表示本次任务请求，以服务配置为准。'} memory_retrieval 的 count 仅表示实际检索条数；smoke 通过不表示已保存成功经验。`);
  }
  function renderJobs() {
    setText('job-count', state.jobs.length);
    const list = $('job-list');
    const signature = JSON.stringify(state.jobs.map(j => [j.id, j.goal, j.status, j.created_at, j.pending?.length])) + selectedId;
    if (list.dataset.signature === signature) return;
    list.dataset.signature = signature;
    const previous = new Map([...list.querySelectorAll('button[data-id]')].map(node => [node.dataset.id, node]));
    const nodes = [...state.jobs].reverse().map(job => {
      let button = previous.get(job.id);
      if (!button) {
        button = el('button', 'job-item'); button.type = 'button'; button.dataset.id = job.id;
        button.addEventListener('click', () => selectJob(job.id));
      }
      button.classList.toggle('selected', job.id === selectedId);
      button.setAttribute('aria-current', job.id === selectedId ? 'true' : 'false');
      button.title = jobTitle(job);
      const meta = el('span', 'job-item-meta'); meta.append(badge(job.status), el('span', '', timeLabel(job.created_at)));
      button.replaceChildren(el('span', 'job-item-title', jobTitle(job)), meta);
      return button;
    });
    reconcile(list, nodes.length ? nodes : [el('p', 'empty-small', '还没有任务。新建一个目标，邀请角色协作。')]);
  }
  function reconcile(parent, nodes) {
    const keep = new Set(nodes);
    for (const child of [...parent.children]) if (!keep.has(child)) child.remove();
    nodes.forEach((node, index) => { if (parent.children[index] !== node) parent.insertBefore(node, parent.children[index] || null); });
  }
  function renderAutomations() {
    const list = $('automation-list');
    const signature = JSON.stringify(state.automations);
    if (list.dataset.signature === signature) return;
    list.dataset.signature = signature;
    const previous = new Map([...list.querySelectorAll('article')].map(node => [node.dataset.id, node]));
    const nodes = state.automations.map(item => {
      let card = previous.get(item.id);
      if (!card) {
        card = el('article', 'automation-card'); card.dataset.id = item.id;
        const title = el('h3'); title.dataset.part = 'title';
        const details = el('details'); details.append(el('summary', '', '查看目标与角色'), el('p', 'automation-goal'), el('p', 'muted'));
        const schedule = el('p', 'muted'); schedule.dataset.part = 'schedule';
        const buttons = el('div', 'button-row');
        for (const action of ['toggle', 'run']) {
          const button = el('button', 'secondary'); button.type = 'button'; button.dataset.automation = item.id; button.dataset.action = action;
          button.addEventListener('click', () => automationAction(item.id, action)); buttons.append(button);
        }
        const error = el('p', 'inline-error'); error.hidden = true; error.setAttribute('role', 'alert');
        card.append(title, details, schedule, buttons, error);
      }
      card.querySelector('h3').textContent = item.name;
      card.querySelector('.automation-goal').textContent = item.goal;
      card.querySelector('details .muted').textContent = `${item.recipients.map(roleName).join('、')} · ${item.checks?.length || 0} 项独立验收`;
      card.querySelector('[data-part="schedule"]').textContent = `${item.enabled ? '已启用' : '已暂停'} · 每 ${item.interval_seconds} 秒\n下次：${item.enabled ? timeLabel(item.next_run) : '未安排'}`;
      card.querySelector('[data-action="toggle"]').textContent = item.enabled ? '暂停' : '启用';
      card.querySelector('[data-action="run"]').textContent = '运行一次';
      return card;
    });
    reconcile(list, nodes.length ? nodes : [el('p', 'empty-small', '把重复目标设为周期任务。当前没有自动化。')]);
  }
  async function automationAction(id, action) {
    const item = state.automations.find(a => a.id === id);
    if (!item || automationBusy.has(id)) return;
    automationBusy.add(id); updateControls();
    const card = [...$('automation-list').querySelectorAll('article')].find(node => node.dataset.id === id);
    const errorNode = card.querySelector('.inline-error'); errorNode.hidden = true;
    try {
      const result = await request(`/api/automations/${encodeURIComponent(id)}${action === 'run' ? '/run' : ''}`, action === 'run' ? {} : { enabled: !item.enabled });
      if (action === 'run') { selectJob(result.id, item.recipients); toast('自动化任务已入队。'); }
      else toast(item.enabled ? '周期执行已暂停；已入队任务继续执行。' : '周期执行已启用。');
      await freshState();
    } catch (error) { errorNode.textContent = errorText(error); errorNode.hidden = false; toast(errorText(error)); }
    finally { automationBusy.delete(id); updateControls(); }
  }
  function saveMessageDraft() {
    if (selectedId) messageDrafts.set(selectedId, { text: $('message-text').value, roles: recipients($('message-roles')), error: $('message-error').textContent });
  }
  function selectJob(id, initialRecipients) {
    if (selectedId === id) return;
    saveMessageDraft(); selectedId = id;
    if (initialRecipients && !messageDrafts.has(id)) messageDrafts.set(id, { text: '', roles: [...initialRecipients], error: '' });
    const draft = messageDrafts.get(id);
    $('message-text').value = draft?.text || '';
    for (const input of $('message-roles').querySelectorAll('input')) input.checked = (draft?.roles || state?.jobs.find(j => j.id === id)?.recipients || ['coordinator']).includes(input.value);
    inlineError('message-error', draft?.error || '');
    artifactSelection = null; artifactText = null; artifactRequest++; $('artifact-preview').hidden = true; $('artifact-role').value = '';
    $('events').replaceChildren(); $('events').dataset.signature = '';
    if (state) render();
  }
  function renderMetrics(job) {
    const result = job.result || {};
    const values = [['模型调用', result.calls], [isShowcase() ? 'Tokens（本地估算）' : 'Tokens', result.tokens], ['耗时 / 秒', result.elapsed_s], ['候选子任务', result.subtask_candidate_count], ['已验证子任务', result.subtask_verified_count], ['子任务总数', result.subtask_count]];
    const signature = JSON.stringify(values);
    if ($('metrics').dataset.signature !== signature) {
      $('metrics').dataset.signature = signature;
      $('metrics').replaceChildren(...values.map(([name, value]) => {
        const card = el('div', name === '候选子任务' ? 'metric metric-candidate' : name === '已验证子任务' ? 'metric metric-verified' : 'metric'); card.append(el('span', '', name), el('strong', '', Number.isFinite(value) ? (Number.isInteger(value) ? value.toLocaleString('zh-CN') : value.toFixed(1)) : '—')); return card;
      }));
    }
    const verification = { verified: '已验证（verified）', unverified: '未验证（unverified）', failed: '验证未通过（failed）', rejected: '验收拒绝（rejected）' }[result.verification] || result.verification || '尚未返回';
    const lines = [`候选状态：${statuses[job.status] || job.status}。独立验证：${verification}。`, '候选产物与独立验收分开统计；审阅角色参与不等于独立验证通过。'];
    const study = !!job.study || Array.isArray(result.study_checks) || result.study_semantics_verified === false;
    lines.push(job.checks?.length ? `已配置 ${job.checks.length} 项字面匹配开发验收（非语义验收/官方评测）。` : study ? '课程 smoke 检查提交完整性、引用编号、题答编号与审阅快照一致性；通过不证明课程内容、引用支持或答案语义正确。' : '未配置 checks：默认 unverified。');
    if (Array.isArray(result.study_checks)) {
      lines.push('课程检查（study_checks）：');
      for (const check of result.study_checks) lines.push(`${check.name}：${check.passed === true ? '通过' : check.passed === false ? '未通过' : '未返回结论'}`);
    }
    if (result.study_semantics_verified === false) lines.push('study_semantics_verified=false：课程语义未验证；模型审阅和 smoke 均不构成语义正确性证明，请人工核对原始材料与答案。');
    if (!job.result) lines.push('指标尚未返回，运行中或重启后的历史任务可能不可用。');
    if (result.verification_scope) lines.push(`验证范围：${result.verification_scope}；passed：${String(result.passed ?? '未返回')}。`);
    const extras = [['未验证', result.subtask_unverified_count], ['验证失败', result.subtask_failed_count], ['分派', result.dispatch_count], ['待分派', result.pending_dispatch_count]];
    lines.push(extras.filter(([, value]) => Number.isFinite(value)).map(([name, value]) => `${name} ${value}`).join(' · '));
    if (Number.isFinite(result.subtask_completion_rate)) lines.push(`后端子任务完成率：${(result.subtask_completion_rate * 100).toFixed(1)}%（不作整体验收结论）。`);
    $('verification').className = `verification ${result.verification === 'verified' && result.passed === true ? 'verification-passed' : ['failed', 'rejected'].includes(result.verification) ? 'verification-failed' : 'verification-neutral'}`;
    setText('verification', lines.filter(Boolean).join('\n'));
    inlineError('job-error', result.error ? `后端错误：${result.error}` : job.status === 'interrupted' ? '任务已中断；重启不会恢复执行栈、消息或审批。' : '');
  }
  function renderEvents(job) {
    const events = job.events || [];
    setText('event-count', `${events.length} 条`); $('events-empty').hidden = events.length > 0;
    const list = $('events');
    const signature = JSON.stringify(events);
    if (list.dataset.signature === signature) return;
    list.dataset.signature = signature;
    const previous = new Map([...list.children].map(node => [node.dataset.key, node]));
    const occurrences = new Map();
    const nodes = events.map(event => {
      const raw = JSON.stringify(event); const occurrence = (occurrences.get(raw) || 0) + 1; occurrences.set(raw, occurrence);
      const key = raw + occurrence;
      if (previous.has(key)) return previous.get(key);
      const item = el('li', 'event-item'); item.dataset.key = key;
      const actor = event.actor || event.sender || 'host';
      const avatar = el('span', 'avatar', roles[actor]?.[2] || '系'); avatar.setAttribute('aria-hidden', 'true');
      const body = el('div', 'event-body');
      const heading = el('div', 'event-heading'); heading.append(el('strong', '', roleName(actor) === 'host' ? '系统' : roleName(actor)), el('span', '', eventNames[event.event] || event.event || '事件'));
      const parts = [];
      if (event.tool) parts.push(`工具 ${event.tool}`);
      if (event.recipients) parts.push(`发送给 ${event.recipients.map(roleName).join('、')}`);
      if (event.recipient) parts.push(`接收者 ${roleName(event.recipient)}`);
      if (typeof event.ok === 'boolean') parts.push(event.ok ? '工具返回正常（非任务验收）' : '工具返回错误');
      if (typeof event.approved === 'boolean') parts.push(event.approved ? '已批准' : '已拒绝');
      if (event.verification) parts.push(`验证：${event.verification}`);
      if (event.error) parts.push(`错误：${event.error}`);
      if (event.stage) parts.push(`阶段：${event.stage}`);
      if (event.event === 'memory_retrieval' && Number.isSafeInteger(event.count) && event.count >= 0) parts.push(`检索记忆：${event.count} 条`);
      const detail = el('details', 'event-details'); detail.append(el('summary', '', '事件字段'), el('pre', '', JSON.stringify(event, null, 2)));
      body.append(heading, el('p', 'muted', parts.join(' · ') || '后端已记录此事件。'), detail); item.append(avatar, body);
      if (event.ok === false || event.error) item.classList.add('event-error');
      return item;
    });
    reconcile(list, nodes);
  }
  function makePending(jobId, pending) {
    const card = { node: el('article', 'pending-card'), valid: true, busy: false, handled: false, fields: el('fieldset') };
    const kind = pending.kind;
    const human = kind === 'human';
    card.node.classList.toggle('approval-card', !human);
    card.node.append(el('h3', '', human ? '人工澄清' : kind === 'python' ? (isShowcase() ? '模拟操作 · Python 执行审批' : '高风险操作 · Python 执行审批') : kind === 'git' ? (isShowcase() ? '模拟操作 · Git 发布审批' : '高风险操作 · Git 发布审批') : '未知操作 · 仅允许拒绝'));
    if (isShowcase()) card.node.append(el('p', 'section-caption', human ? '完整场景可回复任意非空白文本，例如空白处理规则；纯空白不能提交。' : '此操作为模拟，人工审批流程真实。输入 yes 批准本次请求，也可拒绝以展示拒绝分支。'));
    card.node.append(el('p', 'pending-question', pending.question), el('p', 'request-id', `请求 ID：${pending.id}`));
    if (!human || Object.keys(pending.details || {}).length) {
      card.node.append(el('p', 'small-label', '请求详情（原始字段，完整展示）'), el('pre', 'approval-details', JSON.stringify(pending.details || {}, null, 2)));
    }
    const form = el('form');
    const label = el('label', '', human ? '你的回复' : '核对全部详情后，输入 yes 解锁批准');
    const input = document.createElement(human ? 'textarea' : 'input');
    input.id = `answer-${jobId}-${pending.id}`; input.maxLength = human ? 4096 : 16;
    label.htmlFor = input.id; input.required = true;
    if (human) { input.rows = 3; input.placeholder = '补充完成任务所需的信息…'; }
    else { input.type = 'text'; input.autocomplete = 'off'; input.spellcheck = false; input.placeholder = 'yes'; }
    card.confirm = input;
    const actions = el('div', 'button-row');
    const submit = el('button', human ? 'primary' : 'danger', human ? '提交回复' : '明确批准此操作'); submit.type = 'submit';
    if (human || ['python', 'git'].includes(kind)) actions.append(submit);
    if (!human) {
      card.approve = submit; submit.disabled = true;
      const deny = el('button', 'secondary', '拒绝此操作'); deny.type = 'button';
      deny.addEventListener('click', () => answerPending(jobId, pending.id, card, 'no')); actions.append(deny);
      card.node.append(el('p', 'approval-note', '批准仅适用于此请求；等待期间预算仍计时，超时将失效。'));
      input.addEventListener('input', updateControls);
    }
    card.fields.append(label, input, actions); form.append(card.fields); card.node.append(form);
    card.feedback = el('p', 'muted'); card.feedback.setAttribute('role', 'status'); card.node.append(card.feedback);
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (human ? !input.value.trim() : input.value.trim().toLowerCase() !== 'yes' || !['python', 'git'].includes(kind)) return;
      answerPending(jobId, pending.id, card, human ? input.value : 'yes');
    });
    return card;
  }
  async function answerPending(jobId, id, card, answer) {
    if (!connected || !card.valid || card.busy || card.handled) return;
    card.busy = true; card.feedback.textContent = '正在提交…'; updateControls();
    try {
      await request(`/api/jobs/${encodeURIComponent(jobId)}/answer`, { id, answer });
      card.handled = true;
      card.feedback.textContent = answer === 'yes' && card.approve ? '批准已提交；实际执行结果请查看后续事件。' : answer === 'no' && card.approve ? '拒绝已提交。' : '回复已提交。';
      await freshState();
    } catch (error) { card.feedback.textContent = errorText(error); toast(errorText(error)); }
    finally { card.busy = false; updateControls(); }
  }
  function renderPending(job) {
    const items = job.pending || [];
    const ids = new Set(items.map(p => `${job.id}/${p.id}`));
    const nodes = [];
    for (const pending of items) {
      const key = `${job.id}/${pending.id}`;
      if (!pendingCards.has(key)) pendingCards.set(key, makePending(job.id, pending));
      if (!seenPending.has(key)) { seenPending.add(key); toast('收到新的人工请求，请在协作流中核对并回应。', key); }
    }
    for (const [key, card] of pendingCards) {
      if (!key.startsWith(`${job.id}/`)) continue;
      card.valid = ids.has(key);
      if (!card.valid && !card.handled && !card.busy) card.feedback.textContent = '此请求已失效或已在其他页面处理。草稿已保留，不能再提交。';
      nodes.push(card.node);
    }
    reconcile($('pending-list'), nodes); $('pending-section').hidden = nodes.length === 0;
  }
  function renderRoster(job) {
    const signature = JSON.stringify(job?.recipients || []);
    if ($('role-roster').dataset.signature === signature) return;
    $('role-roster').dataset.signature = signature;
    $('role-roster').replaceChildren(...Object.entries(roles).map(([key, [name, description, letter]]) => {
      const item = el('div', 'roster-item'); const text = el('div');
      const chosen = job?.recipients.includes(key);
      text.append(el('strong', '', name), el('span', 'role-description', description));
      item.append(el('span', 'avatar', letter), text, el('span', 'role-membership', chosen ? '已邀请' : '—')); return item;
    }));
  }
  function renderArtifacts(job) {
    const artifacts = job?.artifacts || [];
    setText('artifact-count', artifacts.length);
    const filtered = artifacts.filter(item => !$('artifact-role').value || item.agent === $('artifact-role').value);
    const signature = JSON.stringify(filtered) + selectedId + JSON.stringify(artifactSelection);
    const list = $('artifact-list');
    if (list.dataset.signature === signature) return;
    list.dataset.signature = signature;
    list.replaceChildren(...filtered.map(item => {
      const button = el('button', 'artifact-item'); button.type = 'button';
      button.append(el('strong', '', item.path), el('span', 'muted', roleName(item.agent)));
      button.setAttribute('aria-pressed', String(artifactSelection?.agent === item.agent && artifactSelection?.path === item.path));
      button.addEventListener('click', () => previewArtifact(job.id, item)); return button;
    }));
    if (!filtered.length) list.append(el('p', 'empty-small', !job ? '选择任务后查看角色产物。' : artifacts.length ? '此角色尚无可预览产物。' : '尚无可预览产物。重启后的历史文件可能不可用。'));
  }
  async function previewArtifact(jobId, item) {
    artifactSelection = { ...item, jobId }; artifactText = null; const ticket = ++artifactRequest;
    $('artifact-preview').hidden = false;
    setText('artifact-title', `${roleName(item.agent)} / ${item.path}`); setText('artifact-content', ''); setText('artifact-state', '正在读取纯文本…');
    renderArtifacts(selectedJob()); updateControls();
    try {
      const query = new URLSearchParams({ agent: item.agent, path: item.path });
      const data = await request(`/api/jobs/${encodeURIComponent(jobId)}/artifact?${query}`);
      if (ticket !== artifactRequest || selectedId !== jobId) return;
      if (typeof data.content !== 'string') throw new Error('产物内容格式不正确。');
      artifactText = data.content;
      setText('artifact-content', data.content); setText('artifact-state', data.content ? '已读取 · 纯文本快照，可重新读取更新' : '文件为空。');
    } catch (error) {
      if (ticket !== artifactRequest) return;
      setText('artifact-state', errorText(error)); toast(errorText(error));
    } finally { updateControls(); }
  }
  function downloadArtifact() {
    if (artifactText === null || !artifactSelection) return;
    const url = URL.createObjectURL(new Blob([artifactText], { type: 'text/plain;charset=utf-8' }));
    const link = el('a');
    link.href = url;
    link.download = artifactSelection.path.split(/[\\/]/).pop().replace(/[^A-Za-z0-9_.-]/g, '_') || 'artifact.txt';
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function renderCapabilities() {
    const cap = state.capabilities || {};
    const approval = value => value === 'mock_approval_required' ? '模拟操作，需真实人工审批' : value === 'approval_required' ? '需人工审批' : '不可用';
    const lines = [`并发任务上限：${cap.max_concurrent_jobs ?? '未提供'}`, `Python：${approval(cap.python)}`, `Git 发布：${approval(cap.git)}`, `网页检索：${cap.web_search === 'mock' ? '模拟搜索' : cap.web_search ? '后端已启用' : '不可用'}`, cap.acceptance, cap.recovery];
    if (isShowcase()) {
      const budgets = cap.budgets || state.budgets || {};
      const amount = key => Number.isFinite(budgets[key]) ? budgets[key].toLocaleString('zh-CN') : '未提供';
      lines.push('模型 / 搜索 / Python / Git：模拟', '文件 / 调度 / 人工回应 / 审批 / 字面检查：真实', '执行方式：单会话串行', `预算：调用 ${amount('max_calls')} · Tokens ${amount('max_tokens')} · 轮次 ${amount('max_turns')} · 秒 ${amount('seconds')}`, 'Tokens：本地估算的演示用量，非模型账单', '预算耗尽场景：运行真实预算循环直到调用上限，可能较快。', memoryStatus(), 'smoke 仅作字面检查；通过不表示已保存成功经验。');
    }
    setText('capabilities', lines.filter(Boolean).join('\n'));
  }
  function render() {
    renderConnection(); renderJobs(); renderAutomations(); renderCapabilities();
    const job = selectedJob();
    $('selection-pending').hidden = !selectedId || !!job;
    $('workspace-empty').hidden = !!selectedId; $('job-workspace').hidden = !job;
    if (job) {
      setText('job-title', jobTitle(job));
      const status = $('job-status'); status.textContent = statuses[job.status] || job.status; status.className = badge(job.status).className;
      setText('job-meta', `${timeLabel(job.created_at)} · ${job.automation_id ? '自动化任务' : '手动任务'} · 记忆请求${job.memory_enabled ? '开启' : '关闭'} · ${job.id}`);
      renderMetrics(job); renderEvents(job); renderPending(job);
    }
    renderRoster(job); renderArtifacts(job); updateControls();
  }
  async function poll() {
    if (pollPromise) return pollPromise;
    pollPromise = (async () => {
      try {
        const data = await request('/api/state');
        if (!Array.isArray(data.jobs) || !Array.isArray(data.automations) || typeof data.csrf_token !== 'string' || !data.csrf_token) throw new Error('服务状态格式不正确。');
        const recovered = pollFailureShown;
        state = data; connected = true; pollFailureShown = false;
        $('connection-error').hidden = true;
        if (!selectedId && data.jobs.length) selectJob(data.jobs[data.jobs.length - 1].id);
        render();
        if (recovered) toast('已恢复连接，状态已同步。', 'reconnected');
      } catch (error) {
        connected = false; renderConnection(); updateControls();
        setText('connection-error', `${errorText(error)} ${state ? '当前保留上次快照；所有提交已禁用。' : '请通过 python -m mas.web 启动本地服务，并从服务地址打开页面。'} 自动重试中。`);
        $('connection-error').hidden = false;
        if (!pollFailureShown) { toast(errorText(error), 'poll-failed'); pollFailureShown = true; }
      }
    })();
    try { await pollPromise; } finally { pollPromise = null; }
  }
  async function freshState() { if (pollPromise) await pollPromise; await poll(); }
  function applyShowcaseScenario(id) {
    if (creating || !connected || !isShowcase()) return;
    const scenario = showcaseScenarios().find(item => item.id === id);
    if (!scenario) { inlineError('create-error', '此场景当前不可用，原草稿已保留，请等待后端同步。'); return; }
    $('template-kind').value = 'demo';
    $('create-scenario').value = scenario.id;
    $('quick-scenario').value = scenario.id;
    $('goal').value = scenario.goal;
    $('job-checks').value = JSON.stringify(scenario.checks, null, 2);
    for (const input of $('create-roles').querySelectorAll('input')) input.checked = scenario.recipients.includes(input.value);
    $('memory-enabled').checked = scenario.memory_enabled;
    inlineError('create-error');
    setText('template-hint', `已载入 ${scenario.title}。${scenario.hint || ''} 目标、角色、checks 和记忆来自后端；仅预填，核对后提交。${createKind === 'automation' ? ' 自动化记忆请求以服务配置为准。' : ''}`);
    updateControls(); saveCreateDraft(); $('goal').focus();
  }
  function applyTemplate(kind) {
    if (creating || !connected) return;
    if (kind === 'demo' && isShowcase()) { applyShowcaseScenario('full'); return; }
    const offline = state?.mode === 'offline_demo';
    const demoRoles = offline ? ['coordinator'] : ['coordinator', 'reviewer'];
    if (kind === 'demo' && (!['offline_demo', 'live'].includes(state?.mode) || !demoRoles.every(role => state.capabilities?.roles?.includes(role)))) return;
    if (kind === 'study' && !studyAvailable()) return;
    $('template-kind').value = kind;
    if (kind === 'study') {
      $('goal').value = '依据所提供的课程材料与复习范围整理复习笔记、练习题、参考答案和待确认问题，并交由审阅者核对。';
      $('job-checks').value = '';
      $('memory-enabled').checked = false;
      inlineError('create-error');
      setText('template-hint', '已载入课程复习模板。请填写标题、材料和范围；初始仅协调者，记忆已关闭并锁定，仅以所填课程材料为来源。宿主 smoke 不证明内容语义正确。');
      updateControls(); saveCreateDraft(); $('study-title').focus(); return;
    }
    $('goal').value = kind === 'blank' ? '' : offline
      ? '检查离线协作入口。只选择 coordinator；离线固定模型生成 result.md，包含“离线”，并用 finish 明确提交。本演示仅检查固定文本，不搜索、不执行代码、不发布，不代表真实模型能力。'
      : '完成一次 coordinator 与 reviewer 的双角色纯文本群聊演示。每轮只调用一个工具，不搜索、不执行代码、不发布，不使用 delegate。\n\ncoordinator：先调用 message，只发给 reviewer，正文完整写明：“请审阅这份计划：输入为用户提供的 str 文本；先 NFKC，再 casefold，再合并空白。本演示不执行代码。请列一个边界案例和一个局限，用 fs_write 写 review.md，包含原样标记 REVIEW_READY，再用 finish 的 artifact=review.md 明确提交，不回信。”随后自己用 fs_write 写 final.md，包含原样标记 DEMO_READY、上述三步计划，以及“此文件为待审阅计划，审阅意见另见 reviewer 的 review.md；未执行代码”。用 finish 的 artifact=final.md 明确提交，不等待回信，不再发第二条消息。\n\nreviewer：按上述计划及收到的消息审阅，不假定能够访问其他角色私有文件。自己用 fs_write 写 review.md，包含原样标记 REVIEW_READY，复述计划，给出全空白输入的边界案例，并说明文本标记检查不能证明代码正确。用 finish 的 artifact=review.md 明确提交，不回信、不委派、不修改 coordinator 的文件。';
    $('job-checks').value = kind === 'blank' ? '' : JSON.stringify(offline
      ? [{ agent: 'coordinator', path: 'result.md', contains: '离线' }]
      : [{ agent: 'coordinator', path: 'final.md', contains: 'DEMO_READY' }, { agent: 'reviewer', path: 'review.md', contains: 'REVIEW_READY' }], null, 2);
    for (const input of $('create-roles').querySelectorAll('input')) input.checked = (kind === 'blank' ? ['coordinator'] : demoRoles).includes(input.value);
    $('memory-enabled').checked = kind === 'blank';
    inlineError('create-error');
    setText('template-hint', kind === 'blank' ? '已清空目标与 checks，恢复默认协调者。请填写新目标。' : `${offline ? '已载入离线单角色固定产物' : '已载入 LIVE 双角色消息分派'}模板。仅预填，请核对后提交；任务演示关闭记忆，自动化仍以服务配置为准。`);
    if (kind === 'blank') for (const id of ['study-title', 'study-materials', 'study-scope']) $(id).value = '';
    updateControls(); saveCreateDraft(); $('goal').focus();
  }
  function saveCreateDraft() {
    const values = {};
    for (const id of draftFields) values[id] = $(id).value;
    createDrafts.set(createKind, { values, roles: recipients($('create-roles')), memory: $('memory-enabled').checked, enabled: $('automation-enabled').checked, hint: $('template-hint').textContent, error: $('create-error').textContent });
  }
  function resetCreateDraft() {
    resettingCreate = true;
    try { $('create-form').reset(); } finally { resettingCreate = false; }
    $('template-kind').value = 'blank';
    const scenarios = showcaseScenarios();
    $('create-scenario').value = '';
    createDrafts.delete(createKind);
    setText('template-hint', defaultTemplateHint);
    inlineError('create-error');
    updateControls();
  }
  function openCreate(kind) {
    if (creating) return;
    if (kind !== createKind) {
      saveCreateDraft();
      const draft = createDrafts.get(kind);
      createKind = kind;
      resetCreateDraft();
      if (draft) {
        for (const [id, value] of Object.entries(draft.values)) $(id).value = value;
        for (const input of $('create-roles').querySelectorAll('input')) input.checked = draft.roles.includes(input.value);
        $('memory-enabled').checked = draft.memory; $('automation-enabled').checked = draft.enabled;
        createDrafts.set(kind, draft);
      }
      setText('template-hint', draft?.hint || defaultTemplateHint);
      inlineError('create-error', draft?.error || '');
    }
    const automation = kind === 'automation';
    setText('create-title', automation ? '新建自动化' : '新建任务');
    renderConnection(); updateControls(); $('create-dialog').showModal();
    if (connected) $(automation ? 'automation-name' : isStudyTemplate() ? 'study-title' : 'goal').focus();
  }
  $('create-form').addEventListener('submit', async event => {
    event.preventDefault(); if (creating || !connected) return;
    const study = isStudyTemplate();
    if (study && !studyAvailable()) { inlineError('create-error', errors.STUDY_REQUIRES_LIVE); return; }
    const selected = study ? ['coordinator'] : recipients($('create-roles'));
    if (!selected.length) { inlineError('create-error', '请至少选择一个参与角色。'); return; }
    const goal = $('goal').value;
    if (!goal.trim() || goal.includes('\u0000') || /[\uD800-\uDFFF]/u.test(goal) || [...goal].length > (study ? 4000 : 16384)) {
      inlineError('create-error', study ? '课程目标必填，最多 4000 字符，不能包含空字符或无效 Unicode。' : errors.INVALID_TEXT); return;
    }
    const automation = createKind === 'automation';
    const payload = { goal, recipients: selected };
    if (study) {
      payload.study = { title: $('study-title').value, materials: $('study-materials').value, scope: $('study-scope').value };
      for (const [key, maximum] of [['title', 128], ['materials', 16000], ['scope', 2000]]) {
        const value = payload.study[key];
        if (!value.trim() || [...value].length > maximum || value.includes('\u0000') || /[\uD800-\uDFFF]/u.test(value)) {
          inlineError('create-error', errors.INVALID_STUDY); return;
        }
      }
      const materials = payload.study.materials;
      if (new TextEncoder().encode(materials).byteLength > 48000) {
        inlineError('create-error', '课程材料 UTF-8 最多 48000 字节，请缩短材料。'); return;
      }
      if (materials.replace(/\r\n?/g, '\n').split(/\n[ \t]*\n+/).filter(part => part.trim()).length > 200) {
        inlineError('create-error', '课程材料最多 200 个空行分段，请合并或删减段落。'); return;
      }
    }
    if (automation) {
      const interval = Number($('interval').value);
      if (!Number.isInteger(interval) || interval < 60 || interval > 31536000) { inlineError('create-error', errors.INVALID_INTERVAL); return; }
      Object.assign(payload, { name: $('automation-name').value, interval_seconds: interval, enabled: $('automation-enabled').checked });
    } else {
      payload.memory_enabled = study ? false : $('memory-enabled').checked;
    }
    payload.checks = [];
    if (!study) {
      try { payload.checks = $('job-checks').value.trim() ? JSON.parse($('job-checks').value) : []; }
      catch { inlineError('create-error', '验收 JSON 无法解析，请填写数组或留空。'); return; }
      if (!Array.isArray(payload.checks) || payload.checks.length > 16 || payload.checks.some(check =>
        !check || typeof check !== 'object' || Array.isArray(check) ||
        Object.keys(check).sort().join(',') !== 'agent,contains,path' || !Object.hasOwn(roles, check.agent) ||
        typeof check.path !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9_.-]{0,195}\.(?:md|txt)$/.test(check.path) ||
        /config|transcript|credential|secret|token|env/i.test(check.path) ||
        typeof check.contains !== 'string' || !check.contains.trim() || [...check.contains].length > 1024 || check.contains.includes('\u0000'))) {
        inlineError('create-error', errors.INVALID_CHECKS); return;
      }
    }
    if (new TextEncoder().encode(JSON.stringify(payload)).byteLength > 65536) {
      inlineError('create-error', '完整 JSON 请求的 UTF-8 最多 65536 字节，请缩短目标、材料或验收项（转义字符也计入）。'); return;
    }
    creating = true; inlineError('create-error'); updateControls();
    try {
      const result = await request(automation ? '/api/automations' : '/api/jobs', payload);
      $('create-dialog').close(); resetCreateDraft();
      if (!automation) selectJob(result.id, selected);
      toast(automation ? '自动化配置已创建。' : '任务已入队，等待后端执行。');
      await freshState();
    } catch (error) { inlineError('create-error', errorText(error)); toast(errorText(error)); }
    finally { creating = false; updateControls(); }
  });
  $('message-form').addEventListener('submit', async event => {
    event.preventDefault(); const id = selectedId; const job = selectedJob();
    if (!connected || !canMessage(job) || sending.has(id)) return;
    const selected = recipients($('message-roles')); const text = $('message-text').value;
    if (!selected.length || !text.trim()) { inlineError('message-error', '请输入消息，并至少选择一个接收角色。'); return; }
    sending.add(id); inlineError('message-error'); saveMessageDraft(); updateControls();
    try {
      const result = await request(`/api/jobs/${encodeURIComponent(id)}/${job.can_followup ? 'followup' : 'message'}`, { text, recipients: selected });
      messageDrafts.set(id, { text: '', roles: selected, error: '' });
      if (selectedId === id) $('message-text').value = '';
      if (job.can_followup) {
        messageDrafts.set(result.id, { text: '', roles: selected, error: '' });
        selectJob(result.id);
      }
      toast(job.can_followup ? '后续任务已创建，原任务记录保留。' : '消息已进入后端队列，不代表角色已处理。'); await freshState();
    } catch (error) {
      const message = errorText(error); const draft = messageDrafts.get(id); if (draft) draft.error = message;
      if (selectedId === id) inlineError('message-error', message); toast(message);
    } finally { sending.delete(id); updateControls(); }
  });
  roleOptions($('create-roles'), 'create', ['coordinator']);
  roleOptions($('message-roles'), 'message', ['coordinator']);
  for (const [key, [name]] of Object.entries(roles)) { const option = el('option', '', name); option.value = key; $('artifact-role').append(option); }
  $('open-guide').addEventListener('click', () => $('guide-dialog').showModal());
  $('template-blank').addEventListener('click', () => applyTemplate('blank'));
  $('template-demo').addEventListener('click', () => applyTemplate('demo'));
  $('template-study').addEventListener('click', () => applyTemplate('study'));
  $('quick-scenario').addEventListener('change', () => {
    const id = $('quick-scenario').value;
    openCreate('job'); applyShowcaseScenario(id);
  });
  $('create-scenario').addEventListener('change', () => applyShowcaseScenario($('create-scenario').value));
  $('create-form').addEventListener('input', saveCreateDraft);
  $('create-form').addEventListener('change', saveCreateDraft);
  $('create-form').addEventListener('reset', event => {
    if (resettingCreate) return;
    event.preventDefault();
    if (!creating) resetCreateDraft();
  });
  $('create-dialog').addEventListener('close', saveCreateDraft);
  $('load-demo').addEventListener('click', () => {
    openCreate('job');
    const blank = $('template-kind').value === 'blank' && ['goal', 'job-checks', 'automation-name', 'study-title', 'study-materials', 'study-scope'].every(id => !$(id).value.trim()) && recipients($('create-roles')).join(',') === 'coordinator';
    if (blank) applyTemplate('demo');
    else setText('template-hint', '已有任务草稿，已保留。主动选择场景或点击演示模板可替换目标、角色、checks 和记忆；SHOWCASE 演示模板默认 full。');
  });
  $('new-job').addEventListener('click', () => openCreate('job'));
  $('empty-new-job').addEventListener('click', () => openCreate('job'));
  $('new-automation').addEventListener('click', () => openCreate('automation'));
  $('close-dialog').addEventListener('click', () => { if (!creating) $('create-dialog').close(); });
  $('create-dialog').addEventListener('cancel', event => { if (creating) event.preventDefault(); });
  $('artifact-role').addEventListener('change', () => { renderArtifacts(selectedJob()); updateControls(); });
  $('reload-artifact').addEventListener('click', () => { if (artifactSelection) previewArtifact(artifactSelection.jobId, artifactSelection); });
  $('download-artifact').addEventListener('click', downloadArtifact);
  $('refresh').addEventListener('click', async () => { $('refresh').disabled = true; await freshState(); $('refresh').disabled = false; });
  renderRoster(null); renderArtifacts(null); updateControls();
  poll(); setInterval(poll, 2000);
})();
