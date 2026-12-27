function filtered() {
  const needle = query.trim().toLowerCase();
  const result = items.filter(
    (r) =>
      (!src || r.source === src) &&
      (!needle ||
        [
          r.title,
          r.paper_id,
          r.authors,
          source(r),
          r.abstract_snippet,
          ...affiliation(r).institutions,
        ]
          .join(' ')
          .toLowerCase()
          .includes(needle)) &&
      (filter === 'all' ||
        r.status === filter ||
        (filter === 'focus' && topicHits.has(r)) ||
        (filter === 'newfocus' && topicHits.has(r) && r.status === '候选差集') ||
        (filter === 'saved' && readMark(r).save) ||
        (filter === 'notes' && annotated(r)) ||
        (filter === 'other' && !['已见', '候选差集'].includes(r.status))),
  );
  if (order === 'year') result.sort((a, b) => +b.year - +a.year || sortScore(a, b));
  if (order === 'orig') result.sort((a, b) => a.i - b.i);
  if (order === 'first')
    result.sort(
      (a, b) =>
        Number(b.status === '候选差集') - Number(a.status === '候选差集') || sortScore(a, b),
    );
  return result;
}
const option = (v, t, s) =>
  `<option ${v === s ? 'selected' : ''} value="${esc(v)}">${esc(t)}</option>`;
function table() {
  const result = filtered(),
    pageSize = 8,
    pageCount = Math.max(1, Math.ceil(result.length / pageSize));
  chunk = Math.max(0, Math.min(chunk, pageCount - 1));
  return `<div class="tblhead linegrid"><span>论文标题　/　共 ${
    result.length
  } 篇</span><span>来源</span><span>年份</span><span>原评分</span><span>历史记录</span><span></span></div>${
    result
      .slice(chunk * pageSize, (chunk + 1) * pageSize)
      .map(
        (r) => `<div class="linegrid row">
 <button data-act="paper:${r.i}" class="rowpaper">${poster(r)}<span>${esc(r.title)}<small>${esc(
   r.authors.split(';').slice(0, 3).join(' · '),
 )}${r.authors.split(';').length > 3 ? ' 等' : ''}</small>${byline(r)}${
   annotated(r)
     ? '<small class="judged">' + esc(readMark(r).decision || '已记笔记') + '</small>'
     : ''
 }</span></button><span>${esc(source(r))}</span><span>${esc(r.year)}</span>
 <span class="score">${Number(r.relevance_score).toFixed(1)}<i><b style="width:${
   Number(r.relevance_score) * 20
 }%"></b></i></span><span>${statusOf(r)}</span>${star(r)}</div>`,
      )
      .join('') ||
    `<div class="empty">${ic(
      'SearchX',
      30,
    )}<h3>没有匹配的论文</h3><p>可换一个关键词，或重新查看全部候选。</p>${action(
      'library',
      '清除筛选',
      'soft',
    )}</div>`
  }
 <div class="pagination"><small>${
   result.length
     ? '第 ' +
       (chunk * pageSize + 1) +
       '–' +
       Math.min(result.length, (chunk + 1) * pageSize) +
       ' 条'
     : '0 条'
 }　/　共 ${result.length} 条</small><div class="btns">${action(
   'prev',
   ic('ChevronLeft', 16),
   'star',
   (chunk ? '' : 'disabled') + ' aria-label="上一页"',
 )}${chunk + 1} / ${pageCount}${action(
   'next',
   ic('ChevronRight', 16),
   'star',
   (chunk + 1 < pageCount ? '' : 'disabled') + ' aria-label="下一页"',
 )}</div></div>`;
}
function controls() {
  return [
    ['all', '全部', items.length],
    ['候选差集', '本轮多出', fresh.length],
    ['已见', '历史已见', seen.length],
    ['other', '其他记录', items.length - fresh.length - seen.length],
    ['focus', '命中主题', focus.length],
    ...(filter === 'newfocus'
      ? [['newfocus', '差集命中', focus.filter((r) => r.status === '候选差集').length]]
      : []),
    ['saved', '我的收藏', items.filter((r) => readMark(r).save).length],
    ['notes', '阅读记录', items.filter(annotated).length],
  ]
    .filter((t) => t[0] !== 'other' || t[2])
    .map(([k, n, c]) =>
      action('tab:' + k, n + ' <small>' + c + '</small>', k === filter ? 'selected' : ''),
    )
    .join('');
}
function library() {
  return (
    heading(
      'PAPER LIBRARY　 /　 ' + sname(),
      '候选库',
      '按主题、来源或标题查找。原评分沿用 TrendR 记录，本轮多出的论文可能早已发表。',
      action('options', ic('Upload', 16) + '导入快照', 'soft') +
        action('export', ic('Download', 16) + '导出列表', 'primary'),
    ) +
    `<div class="panel paperlist"><div id="tabs" class="tabs">${controls()}</div><div class="filters"><label class="field search">${ic(
      'Search',
      17,
    )}<input type="search" id="q" placeholder="搜索标题、作者、机构、编号或简介" aria-label="搜索候选" value="${esc(
      query,
    )}"></label>
 <label class="field">${ic('ListFilter', 16)}<select aria-label="选择来源" id="src">${option(
   '',
   '全部来源',
   src,
 )}${dataCount()
   .map(([s]) => option(s, source({ source: s }), src))
   .join('')}</select>${ic('ChevronDown', 15)}</label>
 <label class="field">${ic('ArrowDownUp', 16)}<select aria-label="排序" id="ord">${[
   ['score', '原评分优先'],
   ['year', '年份从近到远'],
   ['first', '本轮多出优先'],
   ['orig', '原始顺序'],
 ]
   .map(([k, v]) => option(k, v, order))
   .join('')}</select>${ic(
   'ChevronDown',
   15,
 )}</label></div><div id="results">${table()}</div></div>`
  );
}
function updateRows() {
  if (!$('#results')) return;
  $('#tabs').innerHTML = controls();
  $('#results').innerHTML = table();
}
