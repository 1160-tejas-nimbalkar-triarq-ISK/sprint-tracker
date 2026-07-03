const API = '';
const STATUS_OPTS = ['', 'Done', 'In Progress', 'Blocked', 'NA'];
const STORY_STATUS_COLS = ['Backward', 'Mobile', 'Timezone', 'Audit Log', 'PHI Masking', 'Cross Browser', 'Cross Story Testing', 'Performace report'];
const STORY_COLS = ['Story', 'Story Description', 'QA Name', ...STORY_STATUS_COLS];
const CP_COLS = ['Module', 'Checkpoint', 'QA Name', 'Manual', 'Automation'];

const STORY_DEFAULT_WIDTHS = [108, 340, 96, 118, 118, 118, 118, 118, 118, 118, 118, 36];
const CP_DEFAULT_WIDTHS = [130, 400, 96, 118, 118, 36];
const WIDTHS_KEY = 'sprint-tracker-col-widths';

let sprints = [], current = null, data = null, dirty = false, version = '';
let resizeState = null;

const $ = id => document.getElementById(id);
const toast = (msg) => {
  const t = $('toast');
  t.textContent = msg; t.classList.remove('hidden');
  setTimeout(() => t.classList.add('hidden'), 2500);
};

async function api(path, opts = {}) {
  const r = await fetch(API + path, { headers: { 'Content-Type': 'application/json' }, ...opts });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

function statusSelect(val, cls = 'col-status') {
  const s = document.createElement('select');
  s.className = cls;
  STATUS_OPTS.forEach(o => {
    const opt = document.createElement('option');
    opt.value = o; opt.textContent = o || '—';
    if (o === val) opt.selected = true;
    s.appendChild(opt);
  });
  return s;
}

function textInput(val, cls = '') {
  const i = document.createElement('input');
  i.type = 'text'; i.value = val || ''; i.className = cls;
  return i;
}

function autoResize(ta) {
  ta.style.height = '0';
  ta.style.height = Math.max(40, ta.scrollHeight + 2) + 'px';
}

function descInput(val, kind = 'desc') {
  const t = document.createElement('textarea');
  t.className = 'auto-text ' + (kind === 'checkpoint' ? 'checkpoint-text' : 'desc-text');
  t.value = val || '';
  t.rows = 1;
  t.spellcheck = false;
  t.addEventListener('input', () => autoResize(t));
  requestAnimationFrame(() => autoResize(t));
  return t;
}

function autoResizeAll() {
  document.querySelectorAll('textarea.auto-text').forEach(autoResize);
}

function renderTabs() {
  const el = $('sprintTabs');
  el.innerHTML = '';
  sprints.forEach(s => {
    const b = document.createElement('button');
    b.className = 'tab' + (s === current ? ' active' : '');
    b.textContent = s.replace('Sprint ', '');
    b.onclick = () => switchSprint(s);
    el.appendChild(b);
  });
  const sel = $('copyFromSelect');
  sel.innerHTML = sprints.map(s => `<option value="${s}">${s}</option>`).join('');
}

function renderHead() {
  const storyCls = { 'Story': '', 'Story Description': 'col-desc', 'QA Name': '' };
  $('storiesHead').innerHTML = [...STORY_COLS, ''].map(c =>
    `<th class="${storyCls[c] || (STORY_STATUS_COLS.includes(c) ? 'col-status' : '')}"><span class="th-label">${c}</span></th>`
  ).join('');
  const cpCls = { 'Module': 'col-module', 'Checkpoint': 'col-checkpoint' };
  $('checkpointsHead').innerHTML = [...CP_COLS, ''].map(c =>
    `<th class="${cpCls[c] || ''}"><span class="th-label">${c}</span></th>`
  ).join('');
  initResizableTable('storiesTable', 'stories', STORY_DEFAULT_WIDTHS);
  initResizableTable('checkpointsTable', 'checkpoints', CP_DEFAULT_WIDTHS);
}

function loadColWidths() {
  try { return JSON.parse(localStorage.getItem(WIDTHS_KEY) || '{}'); } catch { return {}; }
}

function saveColWidths(all) {
  localStorage.setItem(WIDTHS_KEY, JSON.stringify(all));
}

function setColWidth(table, colIdx, px) {
  const w = Math.max(48, Math.round(px));
  const th = table.querySelectorAll('thead th')[colIdx];
  if (th) th.style.width = w + 'px';
  table.querySelectorAll('tbody tr').forEach(tr => {
    const td = tr.children[colIdx];
    if (td) td.style.width = w + 'px';
  });
  return w;
}

function applyTableWidths(tableId, key, defaults) {
  const table = $(tableId);
  if (!table) return;
  table.classList.add('resizable-table');
  const saved = loadColWidths()[key] || defaults;
  saved.forEach((w, i) => setColWidth(table, i, w));
}

function initResizableTable(tableId, key, defaults) {
  const table = $(tableId);
  if (!table) return;
  table.classList.add('resizable-table');

  table.querySelectorAll('thead th').forEach((th, colIdx) => {
    if (th.querySelector('.col-resizer')) return;
    const grip = document.createElement('div');
    grip.className = 'col-resizer';
    grip.title = 'Drag to resize column';
    grip.addEventListener('mousedown', (e) => {
      e.preventDefault();
      e.stopPropagation();
      const startX = e.clientX;
      const startW = th.getBoundingClientRect().width;
      grip.classList.add('active');
      document.body.classList.add('col-resizing');
      resizeState = { table, key, colIdx, startX, startW, grip };

      const onMove = (ev) => {
        if (!resizeState) return;
        const w = setColWidth(resizeState.table, resizeState.colIdx, resizeState.startW + ev.clientX - resizeState.startX);
        const all = loadColWidths();
        const arr = all[resizeState.key] || [...defaults];
        arr[resizeState.colIdx] = w;
        all[resizeState.key] = arr;
        saveColWidths(all);
      };
      const onUp = () => {
        if (resizeState?.grip) resizeState.grip.classList.remove('active');
        resizeState = null;
        document.body.classList.remove('col-resizing');
        document.removeEventListener('mousemove', onMove);
        document.removeEventListener('mouseup', onUp);
        autoResizeAll();
      };
      document.addEventListener('mousemove', onMove);
      document.addEventListener('mouseup', onUp);
    });
    th.appendChild(grip);
  });

  applyTableWidths(tableId, key, defaults);
}

function matchFilter(row, type) {
  const qa = $('filterQA').value;
  const st = $('filterStatus').value;
  const mod = $('filterModule').value;
  const q = $('filterSearch').value.toLowerCase();

  if (qa && row['QA Name'] !== qa) return false;
  if (mod && type === 'cp' && row.Module !== mod) return false;
  if (st) {
    const cols = type === 'story' ? STORY_STATUS_COLS : ['Manual', 'Automation'];
    const vals = cols.map(c => row[c] || '');
    if (st === 'empty') { if (vals.some(v => v)) return false; }
    else if (!vals.includes(st)) return false;
  }
  if (q) {
    const hay = Object.values(row).join(' ').toLowerCase();
    if (!hay.includes(q)) return false;
  }
  return true;
}

function buildStoryRow(row, idx) {
  const tr = document.createElement('tr');
  if (!matchFilter(row, 'story')) tr.classList.add('hidden');

  STORY_COLS.forEach(col => {
    const td = document.createElement('td');
    if (col === 'Story') { td.className = 'cell-story'; td.appendChild(textInput(row[col], 'col-story')); }
    else if (col === 'Story Description') { td.className = 'cell-desc'; td.appendChild(descInput(row[col], 'desc')); }
    else if (col === 'QA Name') { td.className = 'cell-qa'; td.appendChild(textInput(row[col], 'col-qa')); }
    else { td.className = 'cell-status'; td.appendChild(statusSelect(row[col])); }
    tr.appendChild(td);
  });
  const tdDel = document.createElement('td');
  tdDel.className = 'cell-actions';
  const btn = document.createElement('button');
  btn.className = 'row-del'; btn.textContent = '×';
  btn.onclick = () => { tr.remove(); markDirty(); };
  tdDel.appendChild(btn);
  tr.appendChild(tdDel);
  tr.dataset.idx = idx;
  return tr;
}

function buildCpRow(row, idx) {
  const tr = document.createElement('tr');
  if (!matchFilter(row, 'cp')) tr.classList.add('hidden');

  CP_COLS.forEach(col => {
    const td = document.createElement('td');
    if (col === 'Module') { td.className = 'cell-module'; td.appendChild(textInput(row[col], 'col-module')); }
    else if (col === 'Checkpoint') { td.className = 'cell-checkpoint'; td.appendChild(descInput(row[col], 'checkpoint')); }
    else if (col === 'QA Name') { td.className = 'cell-qa'; td.appendChild(textInput(row[col], 'col-qa')); }
    else { td.className = 'cell-status'; td.appendChild(statusSelect(row[col])); }
    tr.appendChild(td);
  });
  const tdDel = document.createElement('td');
  tdDel.className = 'cell-actions';
  const btn = document.createElement('button');
  btn.className = 'row-del'; btn.textContent = '×';
  btn.onclick = () => { tr.remove(); markDirty(); };
  tdDel.appendChild(btn);
  tr.appendChild(tdDel);
  return tr;
}

function readTable(tbody, cols) {
  return [...tbody.querySelectorAll('tr')].map(tr => {
    const cells = tr.querySelectorAll('td');
    const obj = {};
    cols.forEach((col, i) => {
      const el = cells[i]?.querySelector('input, select, textarea');
      obj[col] = el ? el.value.trim() : '';
    });
    return obj;
  }).filter(r => Object.values(r).some(v => v));
}

function renderTables() {
  if (!data) return;
  const sb = $('storiesBody');
  sb.innerHTML = '';
  (data.stories || []).forEach((r, i) => sb.appendChild(buildStoryRow(r, i)));

  const cb = $('checkpointsBody');
  cb.innerHTML = '';
  (data.checkpoints || []).forEach((r, i) => cb.appendChild(buildCpRow(r, i)));

  updateFilterOptions();
  applyFilters();
  applyTableWidths('storiesTable', 'stories', STORY_DEFAULT_WIDTHS);
  applyTableWidths('checkpointsTable', 'checkpoints', CP_DEFAULT_WIDTHS);
  requestAnimationFrame(autoResizeAll);
}

function updateFilterOptions() {
  const qas = new Set(), mods = new Set();
  (data?.stories || []).forEach(r => r['QA Name'] && qas.add(r['QA Name']));
  (data?.checkpoints || []).forEach(r => { r['QA Name'] && qas.add(r['QA Name']); r.Module && mods.add(r.Module); });
  const qaSel = $('filterQA');
  const curQa = qaSel.value;
  qaSel.innerHTML = '<option value="">All QA</option>' + [...qas].sort().map(q => `<option>${q}</option>`).join('');
  qaSel.value = curQa;
  const modSel = $('filterModule');
  const curMod = modSel.value;
  modSel.innerHTML = '<option value="">All Modules</option>' + [...mods].sort().map(m => `<option>${m}</option>`).join('');
  modSel.value = curMod;
}

function applyFilters() {
  $('storiesBody').querySelectorAll('tr').forEach((tr, i) => {
    const row = data.stories[i] || {};
    const inputs = tr.querySelectorAll('input, select, textarea');
    STORY_COLS.forEach((c, j) => { if (inputs[j]) row[c] = inputs[j].value; });
    tr.classList.toggle('hidden', !matchFilter(row, 'story'));
  });
  $('checkpointsBody').querySelectorAll('tr').forEach((tr, i) => {
    const row = data.checkpoints[i] || {};
    const inputs = tr.querySelectorAll('input, select, textarea');
    CP_COLS.forEach((c, j) => { if (inputs[j]) row[c] = inputs[j].value; });
    tr.classList.toggle('hidden', !matchFilter(row, 'cp'));
  });
}

function markDirty() { dirty = true; $('btnSave').textContent = 'Save *'; }

async function loadSprints() {
  const r = await api('/api/sprints');
  sprints = r.sprints;
  version = r.version;
  if (!current && sprints.length) current = sprints[sprints.length - 1];
  renderTabs();
}

async function loadSheet(sprint) {
  data = await api(`/api/sheet/${encodeURIComponent(sprint)}`);
  dirty = false;
  $('btnSave').textContent = 'Save';
  renderTables();
}

async function switchSprint(s) {
  if (dirty && !confirm('Unsaved changes. Switch anyway?')) return;
  current = s;
  renderTabs();
  await loadSheet(s);
}

async function save() {
  if (!current) return;
  const body = {
    stories: readTable($('storiesBody'), STORY_COLS),
    checkpoints: readTable($('checkpointsBody'), CP_COLS),
    environment: data?.environment || 'QA',
  };
  data = await api(`/api/sheet/${encodeURIComponent(current)}`, { method: 'POST', body: JSON.stringify(body) });
  dirty = false;
  $('btnSave').textContent = 'Save';
  toast('Saved to Excel ✓');
}

function connectSSE() {
  const es = new EventSource(API + '/api/events');
  es.onopen = () => { $('liveBadge').className = 'badge live'; $('liveBadge').textContent = '● Live'; };
  es.onerror = () => { $('liveBadge').className = 'badge offline'; $('liveBadge').textContent = '○ Offline'; };
  es.onmessage = async (e) => {
    const msg = JSON.parse(e.data);
    if (msg.version && msg.version !== version) {
      version = msg.version;
      if (!dirty && current) {
        await loadSheet(current);
        toast('Updated by teammate');
      }
      if (msg.event === 'created' || msg.event === 'deleted') await loadSprints();
    }
  };
}

function addStory() {
  const tr = buildStoryRow({ Story: '', 'Story Description': '', 'QA Name': '' }, -1);
  $('storiesBody').appendChild(tr);
  autoResizeAll();
  markDirty();
}

function addCheckpoint() {
  const tr = buildCpRow({ Module: '', Checkpoint: '', 'QA Name': '' }, -1);
  $('checkpointsBody').appendChild(tr);
  autoResizeAll();
  markDirty();
}

// Events
$('btnSave').onclick = save;
$('btnDownload').onclick = () => window.location.href = API + '/api/download';
$('btnAddStory').onclick = addStory;
$('btnAddCheckpoint').onclick = addCheckpoint;
$('btnNewSprint').onclick = () => $('newSprintDlg').showModal();
$('dlgCancel').onclick = () => $('newSprintDlg').close();
$('newSprintForm').onsubmit = async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const name = fd.get('name');
  try {
    data = await api('/api/sprint', { method: 'POST', body: JSON.stringify({ name, copy_from: fd.get('copy_from') }) });
    current = name;
    await loadSprints();
    dirty = false;
    renderTables();
    $('newSprintDlg').close();
    toast(`Created ${name}`);
  } catch (err) { toast(err.message); }
};
['filterQA', 'filterStatus', 'filterModule'].forEach(id => $(id).onchange = applyFilters);
$('filterSearch').oninput = applyFilters;
document.body.addEventListener('input', e => {
  if (e.target.matches('textarea.auto-text')) autoResize(e.target);
  if (e.target.matches('input, select, textarea')) markDirty();
});

// Init
renderHead();
loadSprints().then(() => current && loadSheet(current));
connectSSE();
