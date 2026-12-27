const activeRule = () => ({
  name: $('#topicName')?.value.trim() || topics[ti].name,
  question: $('#topicQuestion')?.value.trim() || '',
  include: $('#include')?.value || '',
  exclude: $('#exclude')?.value || '',
});
function chart(rule) {
  const points = items.filter((r) => matches(r, rule)),
    years = [...new Set(papers.map((r) => r.year))].sort();
  const low = items.some((r) => Number(r.relevance_score) < 3) ? 1 : 3;
  const ticks = Array.from({ length: 5 }, (_, i) => 5 - (i * (5 - low)) / 4);
  const band = 580 / Math.max(years.length - 1, 1);
  const dims = years.map((y, i) => ({ year: y, x: years.length === 1 ? 367 : 88 + i * band }));
  const dots = [],
    selectedSet = new Set(points);
  for (const { year, x } of dims) {
    const placed = [],
      grouped = papers.filter((r) => r.year === year);
    const step = Math.min(20, band * 0.21),
      limit = Math.min(42, band * 0.46);
    for (const r of grouped) {
      const y = 50 + ((5 - Number(r.relevance_score)) * 220) / (5 - low),
        active = selectedSet.has(r);
      let xx = x;
      for (let j = 0; j < 5; j++) {
        xx = x + (j % 2 ? -1 : 1) * Math.ceil(j / 2) * step;
        if (!placed.some((p) => Math.hypot(xx - p.x, y - p.y) < step * 1.05)) break;
        if (j === 4) xx = x + limit * (((placed.length * 0.618) % 1) * 2 - 1);
      }
      placed.push({ x: xx, y });
      dots.push(
        `<g tabindex="0" data-act="paper:${r.i}" data-dot="${
          r.i
        }" role="button" aria-label="${esc(
          r.title,
        )}" transform="translate(${xx} ${y})"><circle r="${active ? 11 : 8.4}" fill="${
          active ? '#2754b2' : '#d0dbef'
        }" stroke="#fff" stroke-width="1.5"/>${active ? '<circle r="3" fill="white"/>' : ''}</g>`,
      );
    }
  }
  const lead = points.find((r) => r.status === '候选差集') || points[0] || items[0];
  return `<div class="panehead"><h3>候选论文分布</h3><div class="chartlegend"><i></i>命中 ${
    points.length
  }<i></i>其他 ${papers.length - points.length}</div></div>
 <svg id="plot" viewBox="0 0 734 320" role="group" aria-label="按原评分和年份分组的论文分布">
 <text x="12" y="17">原评分</text>
 ${ticks
   .map(
     (s, j) =>
       `<text x="14" y="${54 + 55 * j}">${s.toFixed(1)}</text><path d="M43 ${
         50 + 55 * j
       } H718" fill="none" stroke="#dce2ed" stroke-dasharray="3 4"/>`,
   )
   .join('')}
 ${dims
   .filter((_, i) => i % Math.ceil(dims.length / 10) === 0)
   .map(({ year, x }) => `<text x="${x}" text-anchor="middle" y="305">${esc(year)}</text>`)
   .join('')}
 ${dots.join('')}</svg>
 <div class="hint">${ic('Focus', 15)} 按年份分组，相邻点略作横移。悬停查看标题，点击阅读。</div>
 <div class="point" id="point">${lead ? dotInfo(lead) : '空快照'}</div>`;
}
function dotInfo(r) {
  return `<span class="metric">${Number(r.relevance_score).toFixed(
    1,
  )}</span><button data-act="paper:${r.i}">${esc(r.title)}</button>${ic('ArrowUpRight', 18)}`;
}
function track() {
  const t = topics[ti];
  return (
    heading(
      'TRACKING　 /　 ' + sname(),
      '追踪主题',
      '修改研究问题与筛选词，预览它们如何影响这批候选。所有调整仅保存在本机。',
      action('newtopic', ic('Plus', 17) + '新建主题', 'primary'),
    ) +
    `<div class="topics">${topics
      .map((a, i) =>
        action('topic:' + i, ic('Telescope', 17) + esc(a.name), ti === i ? 'live' : ''),
      )
      .join('')}</div><div class="two tracking">
 <section><div id="chart" class="panel">${chart(
   t,
 )}</div><div class="sectionTitle previous"><h2>主题命中 <em id="hits">${
   focus.length
 }</em></h2><small>按原评分排列</small></div><div id="hitlist" class="panel old">${hitList(
   focus,
 )}</div></section>
 <aside class="panel topicCard"><div class="panehead"><h3>${ic(
   'SlidersHorizontal',
   18,
 )} 追踪条件</h3>${action('revert', '还原修改', 'simple blue')}</div>
 <label>主题名称<input maxlength="30" id="topicName" value="${esc(t.name)}"></label>
 <label>我想解决的问题<textarea id="topicQuestion" rows="2" maxlength="200">${esc(
   t.question,
 )}</textarea></label>
 <label>匹配任一关键词<textarea id="include" rows="3" maxlength="350">${esc(
   t.include,
 )}</textarea></label>
 <label>排除任一关键词<textarea id="exclude" rows="3" maxlength="350">${esc(
   t.exclude,
 )}</textarea></label>
 <small>英文或中文逗号分隔。只匹配标题和简介，排除词优先。用 * 匹配全部。问题仅供阅读参考。</small>
 ${action('savetopic', '保存并查看雷达 ' + ic('ArrowRight', 16), 'primary wide')}</aside></div>`
  );
}
function hitList(h, limit = 24) {
  const more =
    limit < h.length
      ? action(
          'more:' + (limit + 24),
          '再看 ' + Math.min(24, h.length - limit) + ' 篇',
          'soft more',
        )
      : '';
  return h.length
    ? h.slice(0, limit).map(compact).join('') + more
    : '<div class="empty">没有匹配结果</div>';
}
