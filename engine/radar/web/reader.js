function urlFor(r) {
  let id = r.paper_id.trim().replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)/i, '');
  const arxiv = id.match(
    /^(?:10\.48550\/arxiv\.|arxiv:\s*|https?:\/\/(?:www\.)?arxiv\.org\/(?:abs|pdf)\/)?((?:\d{4}\.\d{4,5}|[a-z.-]+\/\d{7})(?:v\d+)?)(?:\.pdf)?\/?$/i,
  );
  if (arxiv) return 'https://arxiv.org/abs/' + arxiv[1];
  if (/^10\.\d{4,9}\/\S+/.test(id))
    return 'https://doi.org/' + id.split('/').map(encodeURIComponent).join('/');
  if (/^[a-f0-9]{40}$/i.test(id)) return 'https://www.semanticscholar.org/paper/' + id;
  return '';
}
function read() {
  const r = papers[selected] || shortlist[0] || items[0];
  if (!r)
    return `<div class="panel empty">没有候选，无法打开证据。${action(
      'options',
      '导入快照',
      'soft',
    )}</div>`;
  selected = r.i;
  const rel = readMark(r),
    ext = urlFor(r),
    hint = hintFor(r),
    snip = esc(r.abstract_snippet || '该条目未附简介。');
  const all = queue.includes(r.i) ? queue : papers.map((p) => p.i),
    pos = all.indexOf(r.i);
  const side = `<aside class="readingSide"><section class="panel notes"><div class="panehead"><h3>${ic(
    'NotebookPen',
    19,
  )} 我的判断</h3><small>本地记录</small></div>
 <p>这篇论文值得花时间读正文吗？</p>
 <div class="choices">${['优先精读', '待核实', '暂时排除']
   .map((k, i) =>
     action(
       'decision:' + k,
       ic(['BookMarked', 'CircleDashed', 'Archive'][i], 17) +
         k +
         ic(rel.decision === k ? 'CircleCheck' : 'Circle', 17),
       rel.decision === k ? 'chosen' : '',
     ),
   )
   .join('')}</div>
 <label class="notelabel" for="memo">阅读笔记</label><textarea id="memo" placeholder="哪条证据会改变你的判断？">${esc(
   rel.memo || '',
 )}</textarea>
 ${action(
   'note',
   '保存笔记',
   'primary wide',
 )}</section><section class="panel facts"><h3>来源与定位</h3><dl><dt>记录来源</dt><dd>${esc(
   source(r),
 )}</dd><dt>条目年份</dt><dd>${esc(r.year)}</dd><dt>历史状态</dt><dd>${esc(nice(r))}</dd><dt>${
   sourceRow(r) ? '候选表' : '快照条目'
 }</dt><dd>记录 #${sourceRow(r) ?? r.i + 1}</dd></dl><code>${esc(
   r.paper_id,
 )}</code></section></aside>`;
  return `<div class="crumb">${action(
    'returnList',
    ic('ChevronLeft', 17) + '候选库',
  )}<i>/</i>证据阅读<i>/</i><b>${String(pos + 1).padStart(2, '0')}　/　${
    all.length
  }</b><div class="spacer"></div>${action(
    'backpaper',
    ic('ChevronLeft', 15) + '上一篇',
    'simple',
    pos ? '' : 'disabled',
  )}${action(
    'nextpaper',
    '下一篇' + ic('ChevronRight', 15),
    'simple',
    pos < all.length - 1 ? '' : 'disabled',
  )}</div>
 <div class="two reading"><article class="panel article">
 <div class="readhead">${poster(r, true)}<div><div class="meta">${statusOf(r)} ${meta(
   r,
 )}</div><h1>${esc(r.title)}</h1><p class="author">${esc(
   r.authors.replaceAll(';', ', '),
 )}</p></div></div>
 ${byline(r, true)}
 <div class="btns">${
   ext
     ? `<a class="primary" href="${esc(ext)}" target="_blank" rel="noopener noreferrer">${ic(
         'ExternalLink',
         16,
       )}打开论文原页</a>`
     : ''
 }${action(
   'save:' + r.i,
   ic(rel.save ? 'BookmarkCheck' : 'Bookmark', 17) + (rel.save ? '已收藏' : '收藏'),
   'soft long' + (rel.save ? ' on' : ''),
 )}${action('log', ic('History', 16) + '快照来源', 'simple')}</div>
 <div class="split"></div><div class="panehead"><h2>候选表里的证据</h2><span class="amber">${ic(
   'CircleDashed',
   14,
 )} 全文未核验</span></div>
 <blockquote>${
   hint.highlight
     ? snip.replace(esc(hint.highlight), () => '<mark>' + esc(hint.highlight) + '</mark>')
     : snip
 }</blockquote>
 <div class="caption">${ic('Quote', 14)} TrendR · ${
   sourceRow(r) ? 'candidates.csv' : '导入快照'
 } · 第 ${sourceRow(r) ?? r.i + 1} 条记录的 abstract_snippet，可能经过转述。</div>
 ${checkSummary(r)}
 <h2>读正文时要查什么？</h2><div class="checklist">
 <p><span>01</span><span><b>${esc(hint.first || '研究对象')}</b>${esc(
   hint.firstCheck || topics[ti].question || '确认研究对象与当前问题相符。',
 )}</span></p>
 <p><span>02</span><span><b>${esc(hint.second || '证据位置')}</b>${esc(
   hint.secondCheck || '定位正文中的方法、基线与结果。只有题名或简介时，暂缓作出效果判断。',
 )}</span></p></div>
 <div class="callout">${ic('Lightbulb', 18)}<span>${esc(
   hint.action || '回原文核实关键条件，再决定是否调整当前工作。',
 )}</span></div>
 <details class="explain"><summary>这篇论文为什么入选或被排除？</summary><p>${explainRow(
   r,
 )}</p></details></article>${side}</div>`;
}
