// Local data lives outside the search pool, including during snapshot import and export.
const holdings = (DATA.holdings?.items || []).map((r, i) => ({
  ...r,
  i,
  paper_id: 'local:' + r.key,
}));
const localRecords = new Set(holdings);
function affiliation(r) {
  if (localRecords.has(r)) return r.byline;
  if (DATA.affiliations && Object.hasOwn(DATA.affiliations, r.paper_id))
    return DATA.affiliations[r.paper_id];
  return { institutions: [] };
}
const sourceLink = (url, text, cls = 'ref') =>
  /^https:\/\//.test(url || '')
    ? `<a target="_blank" rel="noopener noreferrer" class="${cls}" href="${esc(url)}">${esc(
        text,
      )} ${ic('ArrowUpRight', 14)}</a>`
    : '';
function byline(r, detail = false) {
  const a = affiliation(r);
  if (!DATA.affiliations && !localRecords.has(r)) return '';
  const names = a.institutions.join(' · ') || '署名机构待核';
  const line = `<span class="byline" title="${esc(names)}"><span>${esc(names)}</span></span>`;
  if (!detail) return line;
  return `<div class="verification"><strong>署名机构</strong>${line}
  <div>${a.source ? sourceLink(a.source, a.basis) : esc(a.basis || '暂无可核对的署名来源')}</div>
  ${a.note ? `<p>${esc(a.note)} ${sourceLink(a.latestSource, '后续版本')}</p>` : ''}</div>`;
}
const localSearch = (q, placeholder) =>
  `<label class="field search">${ic(
    'Search',
    17,
  )}<input id="localQuery" type="search" aria-label="${placeholder}" placeholder="${placeholder}" value="${esc(
    q,
  )}"></label>`;
const localPick = (id, title, values, current) =>
  `<label class="field"><select id="${id}" aria-label="${title}">${values
    .map(([k, v]) => option(k, v, current))
    .join('')}</select>${ic('ChevronDown', 15)}</label>`;
const localTabs = (choices, current, prefix) =>
  choices
    .map(([k, name, count]) =>
      action(
        prefix + ':' + k,
        esc(name) + ' <small>' + count + '</small>',
        current === k ? 'selected' : '',
        `aria-pressed="${current === k}"`,
      ),
    )
    .join('');
const shelfState = { org: '', type: 'papers', q: '', flag: '', index: 0 };
const localTypes = {
  papers: '全部论文',
  A: '直接相关',
  B: '相邻研究',
  C: '其他领域',
  R: '研究报告',
};
const inType = (p, t) => (t === 'papers' ? p.category !== 'R' : p.category === t);
function localPDF(p, n = 0, cls = 'soft') {
  const f = p.files[n];
  return `<a class="${cls}" target="_blank" rel="noopener noreferrer" href="馆藏原文/${
    f.sha256
  }.pdf" aria-label="打开 ${esc(p.id)} 第 ${n + 1} 份 PDF">${ic('FileText', 15)}${
    p.files.length > 1 && cls === 'primary' ? esc(n + 1 + ' · ' + (f.version || 'PDF')) : 'PDF'
  } · ${Number(f.pages)} 页</a>`;
}
function localDetail(p) {
  openModal(
    '本地文献　/　' + esc(p.id),
    `<div class="eyebrow">${esc(localTypes[p.category])}　 /　 ${esc(p.topic)}　 ${esc(
      p.year,
    )}</div>
 <h3>${esc(p.title)}</h3>${byline(p, true)}
 ${p.note ? `<p class="${p.mismatch ? 'caution' : ''}">${esc(p.note)}</p>` : ''}
 <p>盘点记录有 ${Number(p.paths)} 个原始路径，保留 ${p.files.length} 份不同的 PDF。${
   p.cache ? '原始文件仅在缓存中，本地副本已独立保存。' : ''
 }</p>
 <div class="btns">${p.files.map((_, n) => localPDF(p, n, 'primary')).join('')}${
   p.arxiv ? sourceLink('https://arxiv.org/abs/' + encodeURIComponent(p.arxiv), 'arXiv') : ''
 }${p.doi ? sourceLink('https://doi.org/' + p.doi, 'DOI') : ''}</div>
 <label class="notelabel" for="localMemo">阅读笔记 · ${esc(topics[ti].name)}</label>
 <textarea id="localMemo" data-paper="${p.i}" placeholder="记录可复查的页码与证据">${esc(
   readMark(p).memo || '',
 )}</textarea>
 <div class="btns">${action('close', '完成', 'soft')}<small>${
   available ? '自动保存在当前浏览器' : '仅保留在当前会话'
 }</small></div>`,
    'localDialog',
  );
}
function shelfRows() {
  const s = shelfState,
    q = s.q.toLowerCase().trim();
  const result = holdings.filter(
    (p) =>
      inType(p, s.type) &&
      (!s.org || shelfOrgs.get(s.org)?.includes(p)) &&
      (!s.flag ||
        {
          save: readMark(p).save,
          cache: p.cache,
          review: p.mismatch,
          unknown: !p.byline.institutions.length,
          notes: annotated(p),
        }[s.flag]) &&
      [p.title, p.year, p.id, p.topic, p.doi, p.arxiv, ...p.byline.institutions]
        .join(' ')
        .toLowerCase()
        .includes(q),
  );
  const size = 10,
    pages = Math.max(1, Math.ceil(result.length / size));
  s.index = Math.min(Math.max(0, s.index), pages - 1);
  return (
    `<div class="shelfLabel"><span>共 ${result.length} 条　 /　 点击标题查看署名依据和各个版本</span><span>本地副本</span></div>` +
    (result
      .slice(s.index * size, (s.index + 1) * size)
      .map(
        (p) => `<article class="shelfRow">
 <span class="catalogId">${esc(p.id)}</span>
 <button class="localTitle" data-act="detail:${p.i}"><span class="meta">${esc(p.topic)} · ${esc(
   p.year || '年份待核',
 )} ${p.mismatch ? '<em class="caution">题录有误</em>' : ''}${
   p.cache ? '<em>仅见于缓存 · 已备份</em>' : ''
 }${p.files.length > 1 ? '<em>多版本</em>' : ''}${annotated(p) ? '<em>有笔记</em>' : ''}</span>
 <strong>${esc(p.title)}</strong>${byline(p)}</button>
 ${localPDF(p)}${action(
   'localSave:' + p.i,
   ic(readMark(p).save ? 'BookmarkCheck' : 'Bookmark', 18),
   'star' + (readMark(p).save ? ' on' : ''),
   'aria-label="收藏本地文献" aria-pressed="' + !!readMark(p).save + '"',
 )}</article>`,
      )
      .join('') ||
      `<div class="empty"><p>当前分类下没有匹配项。</p>${action(
        'shelfReset',
        '重置筛选',
        'soft',
      )}</div>`) +
    `<div class="pagination"><small>每页 ${size} 条</small><div class="btns">${action(
      'shelfPrev',
      ic('ChevronLeft'),
      'star',
      (s.index ? '' : 'disabled') + ' aria-label="上一页"',
    )}${s.index + 1} / ${pages}${action(
      'shelfNext',
      ic('ChevronRight'),
      'star',
      (s.index + 1 < pages ? '' : 'disabled') + ' aria-label="下一页"',
    )}</div></div>`
  );
}
function shelf() {
  const s = shelfState,
    counts = Object.entries(localTypes).map(([k, t]) => [
      k,
      t,
      holdings.filter((p) => inType(p, k)).length,
    ]);
  return (
    heading(
      'LOCAL LIBRARY　 /　 ' + esc(DATA.holdings.date),
      '本地文献',
      `已收录 ${counts[0][2]} 篇论文和 ${counts.at(-1)[2]} 份研究报告。${
        holdings.filter((p) => p.category !== 'R' && p.byline.institutions.length).length
      } 篇论文可按署名机构检索。`,
    ) +
    `<section class="panel paperlist"><div class="tabs">${localTabs(
      counts,
      s.type,
      'shelfType',
    )}</div>
 <div class="filters localFilters">${localSearch(
   s.q,
   '搜索论文、机构、编号或研究方向',
 )}${localPick(
   'shelfOrg',
   '按全球观察名单筛选署名机构',
   [
     ['', '全球观察 · 不限'],
     ...institutions.filter((o) => shelfOrgs.get(o.id).length).map((o) => [o.id, orgCode(o)]),
   ],
   s.org,
 )}${localPick(
   'shelfFlag',
   '文献标记',
   [
     ['', '全部标记'],
     ['save', '我的收藏'],
     ['notes', '有笔记'],
     ['cache', '仅见于缓存'],
     ['review', '题录有误'],
     ['unknown', '机构待核'],
   ],
   s.flag,
 )}</div>
 <div id="shelfRows">${shelfRows()}</div></section>`
  );
}
function updateShelf(reset = true) {
  if (reset) shelfState.index = 0;
  $('#shelfRows').innerHTML = shelfRows();
}
function collectionAct(a, b) {
  if (!DATA.holdings) return false;
  if (a === 'shelf') go('shelf');
  else if (a === 'shelfReset' || a === 'orgPapers') {
    Object.assign(shelfState, { org: a === 'orgPapers' ? b : '', flag: '', q: '', index: 0 });
    if (a === 'orgPapers') shelfState.type = 'papers';
    go('shelf');
  } else if (a === 'shelfType') {
    Object.assign(shelfState, { type: b, index: 0 });
    go('shelf');
  } else if (a === 'detail') localDetail(holdings[+b]);
  else if (a === 'localSave') {
    const p = holdings[+b],
      save = !readMark(p).save;
    const ok = setMark(p, { save });
    updateShelf(false);
    tip((save ? '已加入当前主题收藏' : '已取消收藏') + (ok ? '' : '，仅本次会话有效'));
  } else if (a === 'shelfPrev' || a === 'shelfNext') {
    shelfState.index += a === 'shelfPrev' ? -1 : 1;
    updateShelf(false);
    $('.paperlist').scrollIntoView();
  } else return false;
  return true;
}
document.addEventListener('input', ({ target: t }) => {
  if (t.id === 'localQuery' && page === 'shelf') {
    shelfState.q = t.value;
    updateShelf();
  }
  if (t.id === 'localMemo') {
    setMark(holdings[+t.dataset.paper], { memo: t.value });
    updateShelf(false);
  }
});
document.addEventListener('change', ({ target: t }) => {
  if (t.id === 'shelfOrg') {
    shelfState.org = t.value;
    updateShelf();
  }
  if (t.id === 'shelfFlag') {
    shelfState.flag = t.value;
    updateShelf();
  }
});
