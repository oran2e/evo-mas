'use strict';

const byId = (id) => document.getElementById(id);
const numberFormat = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 });
const percentFormat = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 1 });
const failureLabels = new Map([
  ['predicate_miss', '判定未命中'],
  ['budget_exceeded', '超出预算'],
  ['turn_limit', '轮次上限']
]);
const gateLabels = new Map([['blocked', '已阻断'], ['pending', '待验收']]);
const viewLabels = new Map([['overview', '实验概览'], ['tasks', '任务明细'], ['gates', '验收门禁'], ['design', '设计说明']]);
const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
let report = null;
let selectedTask = null;
let selectedButton = null;

function text(id, value) {
  byId(id).textContent = value;
}

function element(tag, className, content) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (content !== undefined) node.textContent = String(content);
  return node;
}

function svgElement(tag, attributes, content) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, String(value));
  if (content !== undefined) node.textContent = String(content);
  return node;
}

function formatNumber(value) {
  return value === null ? '未知' : numberFormat.format(value);
}

function tokens(value) {
  return formatNumber(value);
}

function elapsed(value, unit) {
  return value === null ? '未知' : `${formatNumber(value)} ${unit}`;
}

function failureLabel(value) {
  return failureLabels.get(value) || value || '未记录';
}

function taskStatus(task) {
  if (task.crashed === true) return { key: 'crashed', label: '已崩溃' };
  const label = task.passed ? '已通过' : '未通过';
  return { key: task.passed ? 'passed' : 'failed', label: label + (task.crashed === null ? ' · 崩溃未知' : '') };
}

function matchesTaskStatus(task, status) {
  // passed is an independent known verdict; unknown crash status is not false and does not invalidate passed.
  return status === 'all' || (status === 'passed' && task.passed && task.crashed !== true)
    || (status === 'failed' && (!task.passed || task.crashed === true))
    || (status === 'crashed' && task.crashed === true)
    || (status === 'crash-unknown' && task.crashed === null);
}

function badge(label, type) {
  return element('span', `badge ${type}`, label);
}

function tokenSourceLabel(value) {
  const labels = new Map([
    ['provider_usage_or_conservative_reservation', '提供方计量或保守预留（非纯实测）'],
    ['synthetic_fixture', '合成用量（非真实模型计量）'],
    ['none', '无模型计量'],
    ['unknown', '来源未知']
  ]);
  return labels.get(value) || '来源未知';
}

function validateReport(data) {
  const object = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
  const string = (value) => typeof value === 'string';
  const boolean = (value) => typeof value === 'boolean';
  const count = (value) => Number.isSafeInteger(value) && value >= 0;
  const duration = (value) => typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= Number.MAX_SAFE_INTEGER;
  const nullableCount = (value) => value === null || count(value);
  const nullableDuration = (value) => value === null || duration(value);
  const require = (condition, path) => {
    if (!condition) throw new Error(`报告契约不符：${path}`);
  };
  const checkFields = (value, fields, path) => {
    require(object(value), path);
    for (const [key, check] of Object.entries(fields)) require(check(value[key]), `${path}.${key}`);
  };
  require(object(data), '根对象');
  require(data.schema_version === 1, 'schema_version 必须为 1');
  checkFields(data.source, {
    commit: string,
    backend: (value) => ['live', 'fake', 'stub'].includes(value),
    // Older schema1 projections may omit this field; never infer provenance from backend.
    token_source: (value) => value === undefined || [
      'provider_usage_or_conservative_reservation', 'synthetic_fixture', 'none', 'unknown'
    ].includes(value),
    split: string,
    started_at: string
  }, 'source');
  // Older schema1 projections may omit budget entirely; a supplied object must contain all eight allowlisted fields.
  if (data.budget !== undefined && data.budget !== null) {
    checkFields(data.budget, {
      max_turns: nullableCount, max_calls: nullableCount, max_tokens: nullableCount,
      max_repairs: nullableCount, max_output_tokens: nullableCount, stall_limit: nullableCount,
      feedback_mode: (value) => value === null || ['plain', 'structured'].includes(value),
      multi_agent: (value) => value === null || boolean(value)
    }, 'budget');
  }
  // Older projections may omit the entire protocol; a supplied object must contain all eight fields, with none inferred from source.split.
  if (data.evaluation_protocol !== undefined && data.evaluation_protocol !== null) {
    checkFields(data.evaluation_protocol, {
      schema_version: (value) => value === null || value === 2,
      strategy: (value) => value === null || value === 'within_family_stratified',
      split: (value) => value === null || ['smoke', 'development', 'selection', 'heldout'].includes(value),
      split_task_count: nullableCount,
      task_disjoint: (value) => value === null || boolean(value),
      family_disjoint: (value) => value === null || boolean(value),
      template_disjoint: (value) => value === null || boolean(value),
      all_splits_nonempty: (value) => value === null || boolean(value)
    }, 'evaluation_protocol');
    require(data.evaluation_protocol.split === null || data.evaluation_protocol.split === data.source.split,
      'evaluation_protocol.split 与 source.split 不一致');
  }
  checkFields(data.summary, {
    total: count, passed: count, calls: nullableCount, tokens: nullableCount,
    known_tokens: nullableCount, usage_complete: boolean, elapsed_s: nullableDuration
  }, 'summary');
  require(data.summary.passed <= data.summary.total, 'summary.passed 不得大于 total');
  checkFields(data.summary.failures, {
    predicate_miss: count, budget_exceeded: count, turn_limit: count
  }, 'summary.failures');
  require(Array.isArray(data.tasks), 'tasks');
  data.tasks.forEach((task, index) => checkFields(task, {
    id: string, family: string, repetition: nullableCount, passed: boolean,
    crashed: (value) => value === null || boolean(value),
    calls: nullableCount, tokens: nullableCount, usage_complete: boolean,
    elapsed_s: nullableDuration, failure_class: string
  }, `tasks[${index}]`));
  require(data.summary.total === data.tasks.length, 'summary.total 与 tasks 数量不一致');
  require(data.summary.passed === data.tasks.filter((task) => task.passed).length,
    'summary.passed 与 tasks 通过数不一致');
  const failureKeys = ['predicate_miss', 'budget_exceeded', 'turn_limit'];
  for (const key of failureKeys) {
    const actual = data.tasks.filter((task) => !task.passed && task.failure_class === key).length;
    require(data.summary.failures[key] === actual, `summary.failures.${key} 与 tasks 明细不一致`);
  }
  // Static projections have no trusted acceptance channel; never display a passed gate even if the JSON claims passed.
  require(Array.isArray(data.gates), 'gates');
  // Each of the four gates must appear exactly once; reject omissions, duplicates, or unknown IDs that could hide blockers.
  const expectedGateIds = new Set(['baseline', 'docker', 'multi-agent', 'memory']);
  require(data.gates.length === expectedGateIds.size, 'gates 必须包含四项门禁');
  const seenGateIds = new Set();
  data.gates.forEach((gate, index) => {
    checkFields(gate, {
      id: (value) => expectedGateIds.has(value), title: string,
      status: (value) => gateLabels.has(value), detail: string
    }, `gates[${index}]`);
    require(!seenGateIds.has(gate.id), `gates[${index}].id 不得重复`);
    seenGateIds.add(gate.id);
  });
  require(string(data.notice), 'notice');
  return data;
}

function activateView(name, focusTab = false) {
  if (!viewLabels.has(name)) return;
  for (const tab of tabs) {
    const active = tab.dataset.view === name;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    byId(`view-${tab.dataset.view}`).hidden = !active;
    if (active && focusTab) tab.focus();
  }
  text('breadcrumb-current', viewLabels.get(name));
}

function navigationTarget(key, index, horizontal) {
  // Handle only arrow keys along the current layout axis; horizontal navigation preserves native scrolling for Up/Down.
  if (key === (horizontal ? 'ArrowRight' : 'ArrowDown')) return (index + 1) % tabs.length;
  if (key === (horizontal ? 'ArrowLeft' : 'ArrowUp')) return (index - 1 + tabs.length) % tabs.length;
  if (key === 'Home') return 0;
  if (key === 'End') return tabs.length - 1;
  return undefined;
}

tabs.forEach((tab, index) => {
  tab.addEventListener('click', () => activateView(tab.dataset.view));
  tab.addEventListener('keydown', (event) => {
    const next = navigationTarget(event.key, index, mobileNavigation.matches);
    if (next !== undefined) {
      event.preventDefault();
      activateView(tabs[next].dataset.view, true);
    }
  });
});

const mobileNavigation = window.matchMedia('(max-width: 700px)');
function updateNavigationOrientation() {
  document.querySelector('[role="tablist"]').setAttribute('aria-orientation', mobileNavigation.matches ? 'horizontal' : 'vertical');
}
mobileNavigation.addEventListener('change', updateNavigationOrientation);
updateNavigationOrientation();

byId('go-tasks').addEventListener('click', () => {
  activateView('tasks');
  byId('task-search').focus();
});
byId('back-to-task').addEventListener('click', () => {
  activateView('tasks');
  if (selectedButton && selectedButton.isConnected) {
    selectedButton.focus();
  } else {
    byId('task-search').focus();
  }
});

function renderSummary() {
  const { summary, source } = report;
  const rate = summary.total === 0 ? null : summary.passed / summary.total * 100;
  const rateText = rate === null ? '不适用' : `${percentFormat.format(rate)}%`;
  text('metric-total', formatNumber(summary.total));
  text('metric-passed', `${formatNumber(summary.passed)} 项通过`);
  text('metric-rate', rateText);
  text('metric-calls', formatNumber(summary.calls));
  text('metric-tokens', tokens(summary.tokens));
  text('metric-usage', `已记录用量：${formatNumber(summary.known_tokens)} · 用量${summary.usage_complete ? '完整' : '不完整'} · ${tokenSourceLabel(source.token_source)}`);
  text('legend-passed', formatNumber(summary.passed));
  text('legend-failed', formatNumber(summary.total - summary.passed));
  text('ring-label', rateText);
  text('rate-chart-title', rate === null ? '任务总数为 0，成功比例不适用' : `成功比例 ${rateText}，通过 ${summary.passed} 项，未通过 ${summary.total - summary.passed} 项`);
  byId('rate-ring').setAttribute('stroke-dasharray', `${rate ?? 0} ${100 - (rate ?? 0)}`);
  text('source-commit', source.commit || '未记录');
  text('source-split', source.split || '未记录');
  text('source-started', source.started_at || '未记录');
  text('source-elapsed', elapsed(summary.elapsed_s, '秒'));
  text('backend-tag', source.backend === 'live' ? 'live · 后端报告快照' : `${source.backend} · 非真实后端`);
  byId('backend-tag').className = source.backend === 'live' ? 'tag' : 'badge warning';
  text('report-notice', report.notice || '报告未提供备注。');
  renderBudget();
  renderProtocol();
  renderFailureChart();
}

function renderBudget() {
  const budget = report.budget ?? {};
  const fields = byId('budget-fields');
  fields.replaceChildren();
  for (const [key, label] of [
    ['max_turns', '轮次上限'], ['max_calls', '调用上限'], ['max_tokens', 'Token 上限'],
    ['max_repairs', '修复上限'], ['max_output_tokens', '单次输出 Token 上限'],
    ['stall_limit', '停滞阈值（0 表示禁用）'], ['feedback_mode', '反馈模式'],
    ['multi_agent', '多 Agent 配置']
  ]) {
    const value = budget[key] ?? null;
    const displayed = value === null ? '未知' : key === 'multi_agent'
      ? (value ? '启用（不代表已获审批）' : '关闭') : key === 'feedback_mode'
        ? (value === 'plain' ? '普通（plain）' : '结构化（structured）') : formatNumber(value);
    const row = element('div');
    row.append(element('dt', '', label), element('dd', '', displayed));
    fields.append(row);
  }
}

function renderProtocol() {
  const protocol = report.evaluation_protocol ?? {};
  const fields = byId('protocol-fields');
  fields.replaceChildren();
  for (const [key, label] of [
    ['schema_version', '协议版本'], ['strategy', '划分策略'], ['split', '协议 Split'],
    ['split_task_count', 'Split 任务数（非重复运行数）'], ['task_disjoint', '任务 ID 互斥'],
    ['family_disjoint', 'Family 互斥'], ['template_disjoint', 'Template 互斥'],
    ['all_splits_nonempty', '各 Split 均非空']
  ]) {
    const value = protocol[key] ?? null;
    const displayed = value === null ? '未知' : typeof value === 'boolean'
      ? (value ? '是（报告声明）' : '否（报告声明）') : key === 'strategy'
        ? '族内分层（within_family_stratified）' : typeof value === 'number' ? formatNumber(value) : value;
    const row = element('div');
    row.append(element('dt', '', label), element('dd', '', displayed));
    fields.append(row);
  }
}

function renderFailureChart() {
  const chart = byId('failure-chart');
  chart.replaceChildren();
  if (!report) {
    chart.append(svgElement('title', { id: 'failure-chart-title' }, '尚无失败类型数据'));
    chart.append(svgElement('text', { x: 180, y: 100, 'text-anchor': 'middle', class: 'bar-empty' }, '等待报告快照'));
    return;
  }
  const entries = Array.from(failureLabels, ([key, label]) => ({ key, label, count: report.summary.failures[key] }));
  const max = Math.max(1, ...entries.map((entry) => entry.count));
  chart.append(svgElement('title', { id: 'failure-chart-title' }, entries.map((entry) => `${entry.label} ${entry.count} 项`).join('；')));
  entries.forEach((entry, index) => {
    const y = 22 + index * 62;
    chart.append(svgElement('text', { x: 0, y, class: 'bar-label' }, entry.label));
    chart.append(svgElement('text', { x: 354, y, 'text-anchor': 'end', class: 'bar-count' }, formatNumber(entry.count)));
    chart.append(svgElement('rect', { x: 0, y: y + 12, width: 354, height: 10, rx: 5, class: 'bar-track' }));
    chart.append(svgElement('rect', { x: 0, y: y + 12, width: entry.count / max * 354, height: 10, rx: 5, class: 'bar-value' }));
  });
  text('failure-caption', '条长按最大类别归一化；三类计数不强制合计为未通过数。');
}

function fillFailureFilter() {
  const values = Array.from(new Set(report.tasks.map((task) => task.failure_class))).sort();
  const select = byId('failure-filter');
  values.forEach((value, index) => {
    const option = element('option', '', failureLabel(value));
    // Use indices as filter values so "all" in the report cannot collide with the reserved option.
    option.value = String(index);
    option.dataset.failure = value;
    select.append(option);
  });
}

function renderTasks() {
  const body = byId('task-body');
  body.replaceChildren();
  selectedButton = null;
  if (!report) return;
  const query = byId('task-search').value.trim().toLocaleLowerCase();
  const status = byId('status-filter').value;
  const failureSelect = byId('failure-filter');
  const failure = failureSelect.selectedOptions[0].dataset.failure;
  const filtered = report.tasks.filter((task) => {
    const state = taskStatus(task);
    const searchable = [task.id, task.family, task.repetition, task.failure_class, failureLabel(task.failure_class), state.key, state.label].join(' ').toLocaleLowerCase();
    const matchesStatus = matchesTaskStatus(task, status);
    return searchable.includes(query) && matchesStatus && (failureSelect.value === 'all' || task.failure_class === failure);
  });
  const fragment = document.createDocumentFragment();
  filtered.forEach((task) => {
    const row = element('tr', task === selectedTask ? 'selected' : '');
    const identity = element('td');
    const button = element('button', 'task-link mono', task.id || '未命名任务');
    button.type = 'button';
    button.setAttribute('aria-controls', 'detail-content');
    button.setAttribute('aria-label', `查看任务 ${task.id || '未命名任务'}，重复 ${formatNumber(task.repetition)} 的详情`);
    if (task === selectedTask) {
      button.setAttribute('aria-current', 'true');
      selectedButton = button;
    }
    button.addEventListener('click', () => selectTask(task));
    identity.append(button, element('div', 'task-family', `${task.family || '未记录任务族'} · #${formatNumber(task.repetition)}`));
    const state = taskStatus(task);
    const stateCell = element('td');
    stateCell.append(badge(state.label, state.key));
    const usageCell = element('td', '', tokens(task.tokens));
    if (!task.usage_complete) usageCell.append(element('small', 'usage-label', '用量不完整'));
    row.append(identity, stateCell, element('td', '', formatNumber(task.calls)), usageCell,
      element('td', '', elapsed(task.elapsed_s, 's')), element('td', '', failureLabel(task.failure_class)));
    fragment.append(row);
  });
  body.append(fragment);
  text('task-count', `显示 ${formatNumber(filtered.length)} / ${formatNumber(report.tasks.length)} 项任务记录${report.tasks.length !== report.summary.total ? ` · 注意：任务记录数与汇总总数 ${formatNumber(report.summary.total)} 不一致` : ''}`);
  byId('task-empty').hidden = filtered.length > 0;
  if (filtered.length === 0) {
    const empty = byId('task-empty');
    empty.replaceChildren(element('span', 'empty-symbol', '—'), element('h3', '', report.tasks.length ? '没有匹配的任务' : '报告没有任务记录'), element('p', '', report.tasks.length ? '请调整搜索词、状态或失败类型筛选。' : 'tasks 为空，不从汇总数据推断任务明细。'));
  }
}

function selectTask(task) {
  selectedTask = task;
  renderTasks();
  const state = taskStatus(task);
  byId('detail-empty').hidden = true;
  byId('detail-content').hidden = false;
  byId('detail-badges').replaceChildren(badge(state.label, state.key), badge(task.usage_complete ? '用量完整' : '用量不完整', task.usage_complete ? 'neutral' : 'warning'));
  text('detail-id', task.id || '未命名任务');
  const fields = [
    ['任务族', task.family || '未记录'], ['重复编号', formatNumber(task.repetition)],
    ['通过 passed', task.passed ? '是' : '否'], ['崩溃 crashed', task.crashed === null ? '未知' : (task.crashed ? '是' : '否')],
    ['调用次数', formatNumber(task.calls)], ['Token 用量', tokens(task.tokens)],
    ['用量完整', task.usage_complete ? '是' : '否'], ['耗时', elapsed(task.elapsed_s, '秒')],
    ['失败类型', failureLabel(task.failure_class)], ['原始分类', task.failure_class || '空字符串']
  ];
  const details = byId('detail-fields');
  details.replaceChildren();
  for (const [label, value] of fields) {
    const group = element('div');
    group.append(element('dt', '', label), element('dd', '', value));
    details.append(group);
  }
  const title = byId('detail-title');
  title.focus();
  // Include the focus outline's scroll margin, even when the text is already visible.
  title.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' });
}

function renderGates() {
  const list = byId('gates-list');
  list.replaceChildren();
  if (report.gates.length === 0) {
    const empty = element('div', 'panel empty-state');
    empty.append(element('h3', '', '报告没有门禁记录'), element('p', '', '空门禁列表不代表验收通过。'));
    list.append(empty);
    return;
  }
  for (const gate of report.gates) {
    const card = element('article', 'panel gate-card');
    const heading = element('div', 'gate-heading');
    const title = element('div');
    title.append(element('div', 'gate-id mono', gate.id || '未记录 ID'), element('h3', '', gate.title || '未命名门禁'));
    heading.append(title, badge(gateLabels.get(gate.status), gate.status));
    card.append(heading, element('p', '', gate.detail || '报告未提供详情。'));
    list.append(card);
  }
}

byId('task-search').addEventListener('input', renderTasks);
byId('status-filter').addEventListener('change', renderTasks);
byId('failure-filter').addEventListener('change', renderTasks);
renderFailureChart();

async function loadReport() {
  let imported;
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch('./report.json', { cache: 'no-store', credentials: 'omit', redirect: 'error', signal: controller.signal });
    if (!response.ok) throw new Error(`report.json 读取失败（HTTP ${response.status}）`);
    let data;
    try {
      data = await response.json();
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw new Error('report.json 不是有效的 JSON');
    }
    imported = validateReport(data);
  } catch (error) {
    byId('load-state').classList.add('error');
    text('load-title', '未能导入报告 · 当前无可展示数据');
    const message = error.name === 'AbortError' ? '读取超时' : error.message;
    text('load-detail', `${message}。请确认同目录存在符合契约的 report.json，并通过 HTTP 静态服务访问后刷新页面。不会回退到模拟数据，也不会将读取失败视为成功。`);
    text('snapshot-status', '报告未导入');
    text('task-count', '报告读取失败 · 无任务数据');
    return;
  } finally {
    window.clearTimeout(timeout);
  }
  report = imported;
  renderSummary();
  fillFailureFilter();
  renderTasks();
  renderGates();
  document.body.dataset.loaded = 'true';
  text('snapshot-status', '已导入报告快照');
  text('load-title', '已导入报告快照');
  text('load-detail', '数据来自同目录 report.json；仅在页面加载时读取，不自动刷新，不代表后端当前状态。');
}

loadReport();
