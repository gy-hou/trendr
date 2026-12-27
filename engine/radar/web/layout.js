const nav = [
  ['home', 'Radar', '雷达总览'],
  ['library', 'LibraryBig', '候选库'],
  ...(DATA.holdings ? [['shelf', 'BookMarked', '本地文献']] : []),
  ...(DATA.digest ? [['north', 'Focus', '全球观察']] : []),
  ['read', 'BookOpen', '证据阅读'],
  ['track', 'Telescope', '追踪主题'],
];
let page = 'home',
  filter = 'all',
  query = '',
  src = '',
  order = 'score',
  chunk = 0;
const label = (r) => (r.status === '已见' ? '已见' : nice(r));
const meta = (r) => `<span>${esc(source(r))}</span><b>·</b>${esc(r.year)}`;
const action = (op, text, style = 'simple', extra = '') =>
  `<button type="button" data-act="${op}" class="${style}" ${extra}>${text}</button>`;
const star = (r, cls = 'star') =>
  action(
    'save:' + r.i,
    ic(readMark(r).save ? 'BookmarkCheck' : 'Bookmark', 19),
    cls + (readMark(r).save ? ' on' : ''),
    `title="${readMark(r).save ? '取消收藏' : '加入收藏'}" aria-label="${
      readMark(r).save ? '取消收藏' : '加入收藏'
    }"`,
  );
const statusOf = (r) =>
  `<span class="state ${group(r) === '候选差集' ? 'plus' : ''}">${esc(label(r))}</span>`;
function header() {
  $('#bar').innerHTML =
    `<div class="wrap top"><button class="word" data-act="home">${logo}TrendR</button><nav class="${
      DATA.holdings ? 'extended' : ''
    }">${nav
      .map(([a, b, c]) => action(a, ic(b, 18) + c, page === a ? 'here' : ''))
      .join('')}</nav><div class="tools">
 ${action('search', ic('Search', 18) + '<kbd>⌘ K</kbd>', 'finder', 'aria-label="查找论文"')}
 <i></i>${
   $('#study').innerHTML.trim()
     ? action(
         'plan',
         ic('NotebookText', 17) + '<span>实验计划</span>',
         'plain',
         'aria-label="实验计划"',
       )
     : ''
 }
 ${action(
   'options',
   ic('Database', 17),
   'avatar',
   'aria-label="本地阅读设置与数据" title="本地阅读设置与数据"',
 )}</div></div>`;
}
function foot() {
  return `<footer><span>${ic('Database', 14)} ${
    page === 'shelf' ? '本地文献' : page === 'north' ? '全球观察' : sname()
  }　/　${available ? '阅读记录保存在当前浏览器' : '当前仅支持会话内记录'}</span>${action(
    'options',
    '管理本地数据 ' + ic('ArrowUpRight', 15),
  )}</footer>`;
}
function go(p) {
  page = p;
  header();
  main.innerHTML = `<div class="wrap body">${{ home, library, shelf, north, read, track }[
    p
  ]()}${foot()}</div>`;
  window.scrollTo(0, 0);
  document.title = (nav.find((n) => n[0] === p) || nav[0])[2] + ' · TrendR';
}
function showLibrary(f = 'all', s = '', q = '') {
  filter = f;
  src = s;
  query = q;
  chunk = 0;
  go('library');
}
function showPaper(i) {
  if (!papers[i]) return;
  if (page !== 'read') queue = (page === 'library' ? filtered() : papers).map((row) => row.i);
  selected = i;
  go('read');
}
function save(i) {
  const r = papers[i],
    save = !readMark(r).save;
  const ok = setMark(r, { save });
  if (page === 'library') updateRows();
  document.querySelectorAll('[data-act="save:' + i + '"]').forEach((b) => {
    b.classList.toggle('on', save);
    b.setAttribute('title', save ? '取消收藏' : '加入收藏');
    b.setAttribute('aria-label', b.title);
    b.innerHTML =
      ic(save ? 'BookmarkCheck' : 'Bookmark', 19) +
      (b.classList.contains('long') ? (save ? '已收藏' : '收藏') : '');
  });
  tip((save ? '已加入收藏' : '已取消收藏') + (ok ? '' : '，本次会话有效'));
}
const covers = new Map();
function poster(r, large = false) {
  const n = ((sourceRow(r) ?? r.i + 1) - 1) % 5;
  if (!large && covers.has(n)) return covers.get(n);
  const bg = ['#163b91', '#0d6a60', '#bc522f', '#56418c', '#314d70'][n];
  let curves = '';
  for (let k = 0; k < 46; k++) {
    let q = k / 46;
    if (n === 0)
      curves += `<path d="M -8 ${66 + k * 2.1} C 38 ${18 + q * 210} 96 ${170 - q * 134} 159 ${
        46 + q * 77
      }"/>`;
    else if (n === 1)
      curves += `<ellipse cx="74" cy="97" rx="${11 + k * 1.4}" ry="62" transform="rotate(${
        k * 2.8
      } 74 97)"/>`;
    else if (n === 2)
      curves += `<path d="M ${k * 4 - 10} 193 Q ${26 + k * 0.8} ${5 + k * 2} 164 ${
        43 + k * 2.5
      }"/>`;
    else
      curves += `<ellipse cx="75" cy="92" rx="${15 + k * 1.63}" ry="${
        6 + k * 1.25
      }" transform="rotate(${k * (n === 3 ? 2 : 4.8)} 75 92)"/>`;
  }
  const cover = `<div class="poster ${
    large ? 'large' : ''
  }" style="background:${bg}" aria-hidden="true"><svg viewBox="0 0 148 188" preserveAspectRatio="xMidYMid slice"><g fill="none" stroke="white" stroke-opacity=".75" stroke-width=".64">${curves}</g><circle fill="${
    n === 2 ? '#ffda84' : '#ff865b'
  }" cx="105" cy="45" r="9"/>${
    large
      ? `<text x="13" y="20" fill="#fff" font-family="Georgia" font-style="italic" font-size="11">TrendR</text><path d="M13 160H135" stroke="#fff" opacity=".55" stroke-width=".7"/><text x="13" y="176" fill="#fff" font-size="8" letter-spacing="1.3" font-family="monospace">Nº ${String(
          sourceRow(r) ?? r.i + 1,
        ).padStart(
          2,
          '0',
        )}</text><text x="133" y="176" text-anchor="end" fill="white" font-size="8" font-family="monospace">${esc(
          r.year,
        )}</text>`
      : ''
  }</svg></div>`;
  if (!large) covers.set(n, cover);
  return cover;
}
function reason(r) {
  const h = hintFor(r),
    match = examine(r, topics[ti]).matched;
  if (h.reason) return esc(h.reason);
  return (
    (match.includes('*')
      ? '本轮首次出现在候选表。'
      : '标题或简介命中 “' + esc(match.slice(0, 3).join('、')) + '”。') +
    ' 先确认研究对象和对照是否能回答你的问题。'
  );
}
function feature(r) {
  return `<article class="feature panel">${poster(
    r,
    true,
  )}<div class="featcon"><div class="meta">${statusOf(r)} ${meta(r)}</div>
 <h2 class="ptitle"><button data-act="paper:${r.i}">${esc(r.title)}</button></h2>${byline(
   r,
 )}<p>${reason(r)}</p><div class="btns">${action(
   'paper:' + r.i,
   ic('BookOpen', 16) + '核对证据',
   'primary',
 )}${star(r)}</div></div></article>`;
}
function compact(r) {
  return `<article class="compact">${poster(r)}<div><button class="tt" data-act="paper:${
    r.i
  }">${esc(r.title)}</button><div class="meta">${meta(r)}<b>·</b>${esc(label(r))}</div>${byline(
    r,
  )}</div>${star(r)}</article>`;
}
const dataCount = () =>
  Object.entries(
    items.reduce((a, r) => {
      a[r.source] = (a[r.source] || 0) + 1;
      return a;
    }, Object.create(null)),
  ).sort((a, b) => b[1] - a[1]);
function mix() {
  const counts = dataCount();
  let list = [
      ['候选差集', '本轮多出', fresh.length, '#234daf'],
      ['已见', '历史已见', seen.length, '#b9cbee'],
      ['other', '其他记录', items.length - fresh.length - seen.length, '#dd9065'],
    ].filter((x) => x[2] > 0),
    acc = 0;
  const slices = list
    .map(([k, title, n, c]) => {
      let s = acc;
      acc += (100 * n) / items.length;
      return `${c} ${s}% ${acc - 0.5}%, white ${acc - 0.5}% ${acc}%`;
    })
    .join(',');
  return `<div class="panel stats"><div class="panehead"><h3>候选构成</h3>${action(
    'log',
    ic('Info', 17),
    'mini',
    'aria-label="查看检索日志"',
  )}</div>
 <div class="ringrow"><button data-act="library" class="ring" aria-label="查看全部候选" style="background:conic-gradient(${
   slices || '#e1e6ed 0% 100%'
 })"><span><strong>${items.length}</strong>篇候选</span></button>
 <div class="legend">${list
   .map(([k, t, n, c]) =>
     action('filter:' + k, `<i style="background:${c}"></i>${t}<strong>${n}</strong>`, 'slice'),
   )
   .join('')}</div></div>
 <div class="split"></div><div class="panehead"><h3>来源分布</h3><small>${
   counts.length
 } 个来源</small></div>
 <div class="barchart">${counts
   .map(([s, n]) =>
     action(
       'src:' + s,
       `<span>${esc(source({ source: s }))}</span><i><b style="width:${
         (100 * n) / counts[0][1]
       }%"></b></i><strong>${n}</strong>`,
       'barline',
     ),
   )
   .join('')}</div>
 ${action(
   'log',
   ic(coverage() === 'ok' ? 'FileText' : 'CircleAlert', 16) +
     coverageLabels[coverage()] +
     '<span>查看记录 ' +
     ic('ChevronRight', 14) +
     '</span>',
   'note',
 )}
 </div>`;
}
function home() {
  const already = others.slice(0, 3);
  const isBaseline = !frame().history.length;
  const note = blocked()
    ? '检索受阻，暂不推荐。请检查来源记录。'
    : isBaseline
      ? '首次快照共 <b>' + items.length + '</b> 篇，仅建立基线。'
      : (frame().export_kind === 'reading-list' ? '清单中有 <b>' : '与历史比对，多出 <b>') +
        fresh.length +
        '</b> 篇候选，' +
        (shortlist.length
          ? '筛出 <b>' + shortlist.length + '</b> 篇优先核对。'
          : '暂无优先核对项。');
  return `<section class="hero"><div class="eyebrow">${ic('History', 15)} ${
    imported ? (frame().export_kind === 'reading-list' ? '已筛选清单' : '本地导入') : '历史回放'
  } <i></i> ${sname()}</div>
 <h1>${esc(topics[ti].name)}</h1><p>${note}</p>
 <div class="btns">${action(
   'track',
   ic('SlidersHorizontal', 15) + '调整追踪主题',
   'soft',
 )}${action('rounds', ic('History', 15) + '切换轮次', 'soft')}</div></section>
 <div class="two"><section class="feed"><div class="sectionTitle"><h2>优先阅读 <em>${
   shortlist.length
 }</em></h2><div class="btns">${action('why', '筛选依据', 'simple')}${action(
   'library',
   '全部候选 ' + ic('ArrowRight', 16),
   'simple blue',
 )}</div></div>
 ${
   shortlist.map(feature).join('') ||
   `<div class="empty panel">${ic('ScanSearch', 35)}<h3>${
     blocked() ? '所列来源均未成功响应' : '这轮没有新的阅读建议'
   }</h3><p>${
     blocked()
       ? '无法据此判断是否有相关论文。'
       : !items.length
         ? '快照为空。' + esc(info().detail || '请检查检索日志。')
         : items.some((r) => r.status === '首次基线')
           ? '首次快照只建立基线。下次比对时再筛选差集。'
           : '本轮多出的论文里，没有符合当前主题的候选。'
   }</p>${action('library', '检查全部候选', 'soft')}</div>`
 }
 ${
   already.length
     ? `<div class="sectionTitle previous"><h2>回看相关论文</h2>${action(
         'filter:已见',
         '已见条目 ' + ic('ArrowRight', 15),
         'simple',
       )}</div><div class="panel old">${already.map(compact).join('')}</div>`
     : ''
 }
 </section><aside>${mix()}</aside></div>`;
}
function heading(eyebrow, title, text, buttons = '') {
  return `<div class="heading"><div><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><p>${text}</p></div><div class="btns">${buttons}</div></div>`;
}
