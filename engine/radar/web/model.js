const $ = (q) => document.querySelector(q),
  main = $('#main'),
  modal = $('#modal');
const esc = (v) =>
  String(v ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const ic = (name, n = 18) =>
  `<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${
    ICONS[name] || ICONS.CircleDot
  }</svg>`;
const logo = `<svg width="36" height="36" viewBox="0 0 38 38" aria-hidden="true"><g stroke="#1749a4" stroke-width="2" fill="none"><circle cx="18" cy="20" r="15"/><circle cx="18" cy="20" r="10"/><circle cx="18" cy="20" r="5"/><path d="M18 20 31 7"/></g><circle cx="30" cy="8" r="5.1" fill="#f2683e" stroke="#fff" stroke-width="1.8"/></svg>`;
const sources = {
  dblp: 'DBLP',
  semantic_scholar: 'Semantic Scholar',
  crossref: 'Crossref',
  paperswithcode: 'Papers with Code',
  pubmed: 'PubMed',
  openalex: 'OpenAlex',
  arxiv: 'arXiv',
};
const source = (r) => (Object.hasOwn(sources, r.source) ? sources[r.source] : r.source);
const allTopics = DATA.topics;
const keys = 'trendr.reader.v1.';
let available = true;
function get(k, init) {
  try {
    return JSON.parse(localStorage.getItem(keys + k)) ?? init;
  } catch {
    available = false;
    return init;
  }
}
function put(k, v) {
  try {
    localStorage.setItem(keys + k, JSON.stringify(v));
    return true;
  } catch {
    available = false;
    return false;
  }
}
let timer;
function tip(t) {
  clearTimeout(timer);
  $('#toast').textContent = t;
  $('#toast').classList.add('show');
  timer = setTimeout(() => $('#toast').classList.remove('show'), 2600);
}
let topics = get(
    'topics',
    allTopics.map((t) => ({ ...t })),
  ),
  ti = get('topic', 0),
  marks = new Map(get('marks', [])),
  imported = get('snapshot', null);
if (!Array.isArray(topics) || !topics.length || !topics.every(validTopic))
  topics = allTopics.map((t) => ({ ...t }));
// Persist the topic order on first open, including the pre-upgrade defaults.
if (!topics[ti]) ti = 0;
if (!get('topics', null)) put('topics', topics);
if (imported && !validSnapshot(imported)) imported = null;
if (imported && imported.readerBuild && imported.readerBuild !== DATA.build) imported = null;
let round = DATA.frames.length - 1;
const frame = () => imported || DATA.frames[round];
function sourceRow(r) {
  const original = frame().source_rows?.[r.i];
  return Number.isSafeInteger(original) && original > 0 ? original : imported ? null : r.i + 1;
}
function readingList() {
  const pick = filtered();
  const checks = Object.fromEntries(
    pick
      .filter((p) => Array.isArray(frame().checks?.[p.paper_id]))
      .map((p) => [p.paper_id, frame().checks[p.paper_id]]),
  );
  return {
    export_kind: 'reading-list',
    current: frame().current,
    history: frame().history,
    meta: info(),
    checks,
    source_rows: pick.map(sourceRow),
    items: pick.map(({ i, ...r }) => r),
  };
}
const info = () => frame().meta || {};
const dateText = () => String(info().date || '日期待核').replaceAll('-', '.');
const sname = () =>
  esc(dateText()) + ' · ' + (imported ? '导入快照' : '第 ' + (round + 1) + ' 轮');
const coverageLabels = {
  fallback: '已使用备用检索',
  ok: '已记录来源响应',
  partial: '来源覆盖不全',
  blocked: '检索受阻',
  empty: '有效响应，候选为空',
  unknown: '来源覆盖待核',
};
const coverage = () =>
  Object.hasOwn(coverageLabels, info().coverage) ? info().coverage : 'unknown';
const blocked = () => coverage() === 'blocked';
const hintFor = (r) => (Object.hasOwn(DATA.hints, r.paper_id) ? DATA.hints[r.paper_id] : {});
let queue = [],
  topicHits = new Set();
function validTopic(t) {
  return (
    t &&
    ['name', 'question', 'include', 'exclude'].every((k) => typeof t[k] === 'string') &&
    t.name.trim() &&
    t.include.trim()
  );
}
function validSnapshot(d) {
  if (
    !d ||
    !Array.isArray(d.items) ||
    !Array.isArray(d.history) ||
    typeof d.current !== 'string' ||
    d.items.length > 1000
  )
    return false;
  if (d.meta != null && (typeof d.meta !== 'object' || Array.isArray(d.meta))) return false;
  if (
    d.source_rows != null &&
    (!Array.isArray(d.source_rows) || d.source_rows.length !== d.items.length)
  )
    return false;
  const fields = [
    'source',
    'year',
    'paper_id',
    'abstract_snippet',
    'authors',
    'title',
    'status',
    'relevance_score',
  ];
  const allowed = new Set(['候选差集', '已见', '首次基线', '同题异号待核', '版本待核']);
  return d.items.every(
    (r) =>
      r &&
      fields.every((k) => typeof r[k] === 'string') &&
      r.paper_id.trim() &&
      r.title.trim() &&
      allowed.has(r.status) &&
      +r.relevance_score >= 1 &&
      +r.relevance_score <= 5 &&
      /^[a-zA-Z0-9_-]+$/.test(r.source) &&
      !(r.status === '候选差集' && !d.history.length),
  );
}

// A paper can play different roles in different research questions.
const markKey = (r) => JSON.stringify([ti, r.paper_id]);
const readMark = (r) => marks.get(markKey(r)) || {};
const annotated = (r) => !!(readMark(r).decision || readMark(r).memo?.trim());
function setMark(r, obj) {
  marks.set(markKey(r), { ...readMark(r), ...obj, changed: new Date().toISOString() });
  return put('marks', [...marks]);
}
let papers = [],
  items = [],
  seen = [],
  fresh = [],
  focus = [],
  shortlist = [],
  others = [],
  selected = 0;
const group = (r) => r.status;
const nice = (r) =>
  ({ 候选差集: '本轮多出', 已见: '已见', 首次基线: '首次基线' })[r.status] || r.status;
const tokens = (t) =>
  t
    .toLowerCase()
    .split(/[,，\n]+/)
    .map((x) => x.trim())
    .filter(Boolean);
// Display and ranking share the exact same matching rule.
function examine(row, rule) {
  const text = (row.title + ' ' + row.abstract_snippet).toLowerCase();
  const matched = tokens(rule.include).filter((w) => w === '*' || text.includes(w));
  const excluded = tokens(rule.exclude).filter((w) => text.includes(w));
  return { matched, excluded, hit: matched.length > 0 && !excluded.length };
}
const matches = (r, t) => examine(r, t).hit;
const sortScore = (a, b) => +b.relevance_score - +a.relevance_score || a.i - b.i;
function refresh() {
  filter = 'all';
  query = '';
  src = '';
  chunk = 0;
  const data = frame();
  queue = [];
  papers = data.items.map((r, i) => ({ ...r, i }));
  items = [...papers].sort(sortScore);
  seen = items.filter((r) => r.status === '已见');
  fresh = items.filter((r) => r.status === '候选差集');
  focus = items.filter((r) => matches(r, topics[ti]));
  topicHits = new Set(focus);
  shortlist =
    blocked() || !data.history.length
      ? []
      : focus.filter((r) => r.status === '候选差集').slice(0, 3);
  others = focus.filter((r) => r.status === '已见');
}
