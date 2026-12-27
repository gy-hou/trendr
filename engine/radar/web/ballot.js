'use strict';
const el = (id) => document.getElementById(id);
const { round, question, cards } = JSON.parse(el('packet').textContent);
const key = 'trendr.ballot.' + round;
let pos = 0,
  stored = {};
try {
  stored = JSON.parse(localStorage.getItem(key)) || {};
} catch {}
const labels = Object.fromEntries(
  cards.map(({ id }) => [
    id,
    stored[id] || { choice: '', read_before: null, reason: '', target: '', decision: '' },
  ]),
);
const meaningful = (s) =>
  !!s.trim() &&
  !['-', '?', '待核', '待核实', '未知', 'unknown', 'n/a'].includes(s.trim().toLowerCase());
const valid = (a) =>
  a.choice === '缺失' ||
  (a.choice &&
    a.read_before !== null &&
    meaningful(a.reason) &&
    (a.choice !== '优先精读' || (meaningful(a.target) && meaningful(a.decision))));
el('question').textContent = question;
const pages = cards.map((card, i) => {
  const button = document.createElement('button');
  button.onclick = () => show(i);
  el('pages').append(button);
  return button;
});
function progress() {
  let n = 0;
  cards.forEach(({ id }, i) => {
    const ready = valid(labels[id]);
    if (ready) n++;
    pages[i].textContent = (ready ? '✓ ' : '') + id;
    pages[i].setAttribute('aria-current', String(pos === i));
  });
  el('progress').textContent = '已填 ' + n + ' / ' + cards.length;
  el('extra').hidden = el('choice').value !== '优先精读';
  el('details').hidden = el('choice').value === '缺失';
}
function show(i) {
  pos = i;
  const c = cards[i];
  el('prev').disabled = !i;
  el('next').disabled = i >= cards.length - 1;
  el('message').textContent = '';
  if (!c) {
    el('title').textContent = '本轮没有评判条目';
    el('form').hidden = true;
    progress();
    return;
  }
  el('title').textContent = c.title;
  el('version').textContent = [c.id, c.version_at, c.version].filter(Boolean).join('　/　');
  el('abstract').textContent = c.abstract || '原始摘要缺失。请在可用材料范围内判断。';
  const a = el('link');
  a.hidden = true;
  a.removeAttribute('href');
  try {
    const url = new URL(c.link);
    if (['https:', 'http:'].includes(url.protocol)) {
      a.href = url.href;
      a.hidden = false;
    }
  } catch {}
  for (const k of ['choice', 'read_before', 'reason', 'target', 'decision'])
    el(k).value = labels[c.id][k] ?? '';
  progress();
  window.scrollTo(0, 0);
}
el('form').oninput = () => {
  const a = labels[cards[pos].id];
  for (const k of ['choice', 'reason', 'target', 'decision']) a[k] = el(k).value;
  const before = el('read_before').value;
  a.read_before = before === '' ? null : before === 'true';
  try {
    localStorage.setItem(key, JSON.stringify(labels));
    el('message').textContent = '已保存本机草稿';
  } catch {
    el('message').textContent = '无法暂存，请在离开前导出';
  }
  progress();
};
el('prev').onclick = () => show(pos - 1);
el('next').onclick = () => show(pos + 1);
el('export').onclick = () => {
  const missing = cards.findIndex((c) => !valid(labels[c.id]));
  if (missing !== -1) {
    show(missing);
    el('message').textContent = '请补全这张卡片，或明确选择缺失。';
    return;
  }
  const copy = JSON.parse(JSON.stringify(labels));
  for (const a of Object.values(copy)) {
    if (a.choice !== '优先精读') a.target = a.decision = '';
    if (a.choice === '缺失') {
      a.read_before = null;
      a.reason = '';
    }
  }
  const url = URL.createObjectURL(
    new Blob([JSON.stringify({ round, labels: copy }, null, 2)], { type: 'application/json' }),
  );
  const link = document.createElement('a');
  link.href = url;
  link.download = 'answers-' + round + '.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
  el('message').textContent = '已生成判断文件，请保留下载的 JSON。';
};
show(0);
