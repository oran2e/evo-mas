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
    INVALID_FIELDS: '字段不符合接口要求，请检查验收项仅含 agent、path、contains。',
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
  let artifactSelection = null;
  let artifactRequest = 0;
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
  function updateRoleAvailability() {
    const available = state?.capabilities?.roles || [];
    for (const container of [$('create-roles'), $('message-roles')]) {
      for (const input of container.querySelectorAll('input')) {
        input.disabled = !available.includes(input.value);
        if (state && input.disabled) input.checked = false;
      }
    }
  }
  function updateControls() {
    const demoAvailable = connected && ['offline_demo', 'live'].includes(state?.mode) && (state.capabilities?.roles || []).includes('coordinator') && (state.mode !== 'live' || state.capabilities.roles.includes('reviewer'));
    $('load-demo').disabled = creating || !demoAvailable;
    $('template-demo').disabled = !demoAvailable;
    $('create-fields').disabled = creating || !connected;
    $('close-dialog').disabled = creating;
    $('create-submit').textContent = creating ? '正在提交…' : createKind === 'job' ? '创建任务' : '创建自动化';
    const job = selectedJob();
    $('message-fields').disabled = !connected || !canMessage(job) || sending.has(selectedId);
    $('send-message').textContent = sending.has(selectedId) ? '正在发送…' : job?.can_followup ? '创建后续任务' : '发送消息';
    $('message-text').maxLength = job?.can_followup ? 4096 : 16384;
    setText('message-hint', !connected ? '连接恢复后可发送。' : !job ? '先选择任务。' : job.status === 'queued' ? '任务开始运行后可发送。' : job.can_followup ? '创建独立任务：带入所选角色已提交的文本摘录，使用新预算；验收和审批不继承。' : !canMessage(job) ? '上下文不可用，请新建任务。' : '仅发送给勾选角色；发送后由后端排队处理。');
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
    updateRoleAvailability();
  }
  function renderConnection() {
    setText('connection', connected ? '已连接 · 2 秒同步' : '未连接');
    $('connection').classList.toggle('disconnected', !connected);
    setText('mode', state?.mode === 'offline_demo' ? '离线 DEMO' : state?.mode === 'live' ? 'LIVE · 在线模型' : '模式待确认');
    $('mode').classList.toggle('demo', state?.mode === 'offline_demo');
    $('mode').classList.toggle('live', state?.mode === 'live');
    const offline = state?.mode === 'offline_demo';
    setText('template-demo', offline ? '离线演示（单角色）' : '双角色演示');
    setText('demo-hint', !connected ? '连接后按真实模式载入模板，仅预填，核对后再创建。' : offline ? '离线：协调者 · result.md · 固定文本 smoke。仅预填，不自动运行。' : state?.mode === 'live' ? 'LIVE：协调者 + 审阅者 · 消息分派与文本 smoke。仅预填，不自动运行。' : '模式尚未确认，暂不能载入演示模板。');
    const notice = state?.mode === 'offline_demo'
      ? '离线演示模式 · 使用固定模拟模型，不代表真实模型能力。任务和产物为演示执行结果；候选完成不等于验收通过。'
      : state?.mode === 'live' ? '在线模型模式 · 任务完成仅代表候选产物；独立验证结果单独展示。' : '正在读取本地服务。尚未获得任何任务数据。';
    setText('mode-notice', notice);
    $('mode-notice').classList.toggle('live', state?.mode === 'live');
    setText('create-mode', !connected ? '尚未连接服务，暂不能提交。' : state.mode === 'offline_demo' ? '当前为离线 DEMO：将使用固定模拟模型执行。' : state.mode === 'live' ? '当前使用在线模型执行，可能消耗模型额度。' : '服务尚未返回可识别的执行模式，请核对启动配置。');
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
    artifactSelection = null; artifactRequest++; $('artifact-preview').hidden = true; $('artifact-role').value = '';
    $('events').replaceChildren(); $('events').dataset.signature = '';
    if (state) render();
  }
  function renderMetrics(job) {
    const result = job.result || {};
    const values = [['模型调用', result.calls], ['Tokens', result.tokens], ['耗时 / 秒', result.elapsed_s], ['候选子任务', result.subtask_candidate_count], ['已验证子任务', result.subtask_verified_count], ['子任务总数', result.subtask_count]];
    const signature = JSON.stringify(values);
    if ($('metrics').dataset.signature !== signature) {
      $('metrics').dataset.signature = signature;
      $('metrics').replaceChildren(...values.map(([name, value]) => {
        const card = el('div', name === '候选子任务' ? 'metric metric-candidate' : name === '已验证子任务' ? 'metric metric-verified' : 'metric'); card.append(el('span', '', name), el('strong', '', Number.isFinite(value) ? (Number.isInteger(value) ? value.toLocaleString('zh-CN') : value.toFixed(1)) : '—')); return card;
      }));
    }
    const verification = { verified: '已验证（verified）', unverified: '未验证（unverified）', failed: '验证未通过（failed）', rejected: '验收拒绝（rejected）' }[result.verification] || result.verification || '尚未返回';
    const lines = [`候选状态：${statuses[job.status] || job.status}。独立验证：${verification}。`, '候选产物与独立验收分开统计；审阅角色参与不等于独立验证通过。'];
    lines.push(job.checks?.length ? `已配置 ${job.checks.length} 项字面匹配开发验收（非语义验收/官方评测）。` : '未配置 checks：默认 unverified。');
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
    card.node.append(el('h3', '', human ? '人工澄清' : kind === 'python' ? '高风险操作 · Python 执行审批' : kind === 'git' ? '高风险操作 · Git 发布审批' : '未知操作 · 仅允许拒绝'));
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
    artifactSelection = { ...item, jobId }; const ticket = ++artifactRequest;
    $('artifact-preview').hidden = false;
    setText('artifact-title', `${roleName(item.agent)} / ${item.path}`); setText('artifact-content', ''); setText('artifact-state', '正在读取纯文本…');
    renderArtifacts(selectedJob()); updateControls();
    try {
      const query = new URLSearchParams({ agent: item.agent, path: item.path });
      const data = await request(`/api/jobs/${encodeURIComponent(jobId)}/artifact?${query}`);
      if (ticket !== artifactRequest || selectedId !== jobId) return;
      if (typeof data.content !== 'string') throw new Error('产物内容格式不正确。');
      setText('artifact-content', data.content); setText('artifact-state', data.content ? '已读取 · 纯文本快照，可重新读取更新' : '文件为空。');
    } catch (error) {
      if (ticket !== artifactRequest) return;
      setText('artifact-state', errorText(error)); toast(errorText(error));
    }
  }
  function renderCapabilities() {
    const cap = state.capabilities || {};
    const text = [`并发任务上限：${cap.max_concurrent_jobs ?? '未提供'}`, `Python：${cap.python === 'approval_required' ? '需人工审批' : '不可用'}`, `Git 发布：${cap.git === 'approval_required' ? '需人工审批' : '不可用'}`, `网页检索：${cap.web_search ? '后端已启用' : '不可用'}`, cap.acceptance, cap.recovery].filter(Boolean).join('\n');
    setText('capabilities', text);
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
  function applyTemplate(kind) {
    if (creating || !connected) return;
    const offline = state?.mode === 'offline_demo';
    const demoRoles = offline ? ['coordinator'] : ['coordinator', 'reviewer'];
    if (kind === 'demo' && (!['offline_demo', 'live'].includes(state?.mode) || !demoRoles.every(role => state.capabilities?.roles.includes(role)))) return;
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
    updateControls(); $('goal').focus();
  }
  function openCreate(kind) {
    if (creating) return;
    if (kind !== createKind) {
      const values = {};
      for (const id of ['goal', 'job-checks', 'automation-name', 'interval']) values[id] = $(id).value;
      createDrafts.set(createKind, { values, roles: recipients($('create-roles')), memory: $('memory-enabled').checked, enabled: $('automation-enabled').checked, hint: $('template-hint').textContent, error: $('create-error').textContent });
      $('create-form').reset();
      const draft = createDrafts.get(kind);
      if (draft) {
        for (const [id, value] of Object.entries(draft.values)) $(id).value = value;
        for (const input of $('create-roles').querySelectorAll('input')) input.checked = draft.roles.includes(input.value);
        $('memory-enabled').checked = draft.memory; $('automation-enabled').checked = draft.enabled;
      }
      setText('template-hint', draft?.hint || '仅点击模板才会替换目标、角色和 checks；关闭窗口保留草稿。');
      inlineError('create-error', draft?.error || '');
    }
    createKind = kind;
    const automation = kind === 'automation';
    $('automation-name-field').hidden = !automation; $('automation-fields').hidden = !automation; $('memory-field').hidden = automation;
    $('checks-field').hidden = false; $('job-checks').disabled = false;
    $('automation-name').required = automation; $('interval').required = automation;
    $('automation-name').disabled = !automation; $('interval').disabled = !automation;
    setText('create-title', automation ? '新建自动化' : '新建任务');
    renderConnection(); updateControls(); $('create-dialog').showModal();
    if (connected) $(automation ? 'automation-name' : 'goal').focus();
  }
  $('create-form').addEventListener('submit', async event => {
    event.preventDefault(); if (creating || !connected) return;
    const selected = recipients($('create-roles'));
    if (!selected.length) { inlineError('create-error', '请至少选择一个参与角色。'); return; }
    if (!$('goal').value.trim()) { inlineError('create-error', '请填写明确的任务目标。'); return; }
    const automation = createKind === 'automation';
    const payload = { goal: $('goal').value, recipients: selected };
    if (automation) {
      const interval = Number($('interval').value);
      if (!Number.isInteger(interval) || interval < 60 || interval > 31536000) { inlineError('create-error', errors.INVALID_INTERVAL); return; }
      Object.assign(payload, { name: $('automation-name').value, interval_seconds: interval, enabled: $('automation-enabled').checked });
    } else {
      payload.memory_enabled = $('memory-enabled').checked;
    }
    {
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
    creating = true; inlineError('create-error'); updateControls();
    try {
      const result = await request(automation ? '/api/automations' : '/api/jobs', payload);
      $('create-dialog').close(); $('create-form').reset(); createDrafts.delete(createKind);
      setText('template-hint', '仅点击模板才会替换目标、角色和 checks；关闭窗口保留草稿。');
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
  $('load-demo').addEventListener('click', () => {
    openCreate('job');
    const blank = !$('goal').value.trim() && !$('job-checks').value.trim() && !$('automation-name').value.trim() && recipients($('create-roles')).join(',') === 'coordinator';
    if (blank) applyTemplate('demo');
    else setText('template-hint', '已有任务草稿，已保留。主动点击演示模板可替换目标、角色和 checks。');
  });
  $('new-job').addEventListener('click', () => openCreate('job'));
  $('empty-new-job').addEventListener('click', () => openCreate('job'));
  $('new-automation').addEventListener('click', () => openCreate('automation'));
  $('close-dialog').addEventListener('click', () => { if (!creating) $('create-dialog').close(); });
  $('create-dialog').addEventListener('cancel', event => { if (creating) event.preventDefault(); });
  $('artifact-role').addEventListener('change', () => { renderArtifacts(selectedJob()); updateControls(); });
  $('reload-artifact').addEventListener('click', () => { if (artifactSelection) previewArtifact(artifactSelection.jobId, artifactSelection); });
  $('refresh').addEventListener('click', async () => { $('refresh').disabled = true; await freshState(); $('refresh').disabled = false; });
  renderRoster(null); renderArtifacts(null); updateControls();
  poll(); setInterval(poll, 2000);
})();
