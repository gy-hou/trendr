const digestData = DATA.digest;
const institutions = digestData?.orgs || [];
const institutionById = new Map(institutions.map((o) => [o.id, o]));
// Match only explicitly listed bylines. A similarly named university is not a match.
const shelfOrgs = new Map(
  institutions.map((o) => {
    const names = new Set([o.name, ...(o.bylineNames || [])].map((n) => n.toLowerCase()));
    return [
      o.id,
      holdings.filter((p) => p.byline.institutions.some((name) => names.has(name.toLowerCase()))),
    ];
  }),
);
const latestIssue = digestData?.issues.at(-1);
const regions = [...new Set(institutions.map((o) => o.region).filter(Boolean))];
const digestState = {
  region: '',
  country: '',
  directory: false,
  kind: 'all',
  org: '',
  q: '',
  stamp: latestIssue?.stamp,
};
const kLabel = { school: '高校与研究所', lab: 'Frontier Labs' };
function orgCode(o) {
  return o.label || o.name || o.id.toUpperCase();
}
function selectedIssues() {
  return digestData.issues.filter((i) => !digestState.stamp || i.stamp === digestState.stamp);
}
function coverageLog() {
  const issue = selectedIssues().at(-1);
  const label = { ok: '已查', partial: '部分可读', failed: '未能核实' };
  openModal(
    '采集记录　/　' + esc(issue.stamp),
    issue.checks.length
      ? issue.checks
          .map(
            (c) =>
              `<div class="checkLine"><b>${sourceLink(
                c.url,
                orgCode(institutionById.get(c.org)),
              )}</b>　${label[c.status]}<p>${esc(c.note)}</p></div>`,
          )
          .join('')
      : `<p>首期展示导入的初始条目。后续各期单独记录各机构的检查结果和访问缺口。</p><p>${esc(
          digestData.description,
        )}</p>`,
  );
}
function digestCard(item) {
  const o = institutionById.get(item.org);
  return `<article class="panel dispatch ${o.kind}">
 <div class="dispatchBar">${action(
   'org:' + o.id,
   esc(orgCode(o)),
   'brandTag',
   'title="' + esc(o.name) + '"',
 )}<span class="itemOrigin">${esc(o.country)}</span><span>${esc(item.topic)}</span><time>${esc(
   item.date || '日期待核',
 )}</time></div>
 <h2><a href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${esc(
   item.title,
 )}</a></h2>
 <p>${esc(item.summary)}</p>
 <div class="challenge">${ic('Lightbulb', 16)}<span>${esc(item.question)}</span></div>
 <div class="btns">${sourceLink(item.url, item.source)}${sourceLink(
   item.evidence_url,
   '论文或项目',
 )}</div></article>`;
}
function directoryCard(o) {
  const localCount = shelfOrgs.get(o.id).filter((p) => p.category !== 'R').length;
  const count = digestData.issues.reduce(
    (sum, i) => sum + i.items.filter((d) => d.org === o.id).length,
    0,
  );
  return `<article class="panel dispatch orgCard ${
    o.kind
  }"><div class="dispatchBar"><b class="brandTag">${esc(orgCode(o))}</b><span>${esc(
    o.country,
  )}</span></div>
 <h3>${esc(o.name)}</h3>${o.zh ? `<div class="localName">${esc(o.zh)}</div>` : ''}<p>${esc(
   o.group,
 )}</p><div class="orgFocus">${esc(o.focus)}</div>
 ${
   o.feeds?.length
     ? `<details class="feedLinks"><summary>监测来源 · ${o.feeds.length}</summary>${o.feeds
         .map((u) => sourceLink(u, new URL(u).host + new URL(u).pathname))
         .join('')}</details>`
     : ''
 }
 <div class="btns">${sourceLink(o.url, '研究主页')}${sourceLink(o.location_url, '地区说明')}${
   localCount ? action('orgPapers:' + o.id, '在馆论文 ' + localCount, 'simple blue') : ''
 }${action(
   'org:' + o.id,
   '动态 ' + count + ' ' + ic('ArrowRight', 14),
   'simple blue',
 )}</div></article>`;
}
function digestResults() {
  const { directory, kind, org, q, region, country } = digestState;
  const needle = q.trim().toLowerCase();
  const included = (o, item) =>
    (kind === 'all' || o.kind === kind) &&
    (!org || o.id === org) &&
    (!region || o.region === region) &&
    (!country || o.country === country) &&
    [
      o.name,
      o.group,
      o.region,
      o.country,
      o.zh,
      ...(o.bylineNames || []),
      o.focus,
      orgCode(o),
      item?.title,
      item?.summary,
      item?.question,
      item?.topic,
    ]
      .join(' ')
      .toLowerCase()
      .includes(needle);
  const list = directory
    ? directoryOrder().filter((o) => included(o))
    : selectedIssues()
        .flatMap((i) => i.items)
        .filter((d) => included(institutionById.get(d.org), d))
        .sort((a, b) => (b.date || '').localeCompare(a.date || ''));
  const issues = selectedIssues(),
    issue = issues.at(-1),
    checks = issue.checks;
  const status = !checks.length
    ? '初始收录'
    : `完整核查 ${checks.filter((c) => c.status === 'ok').length} 家 · 部分可读 ${
        checks.filter((c) => c.status === 'partial').length
      } 家 · 未能核实 ${checks.filter((c) => c.status === 'failed').length} 家`;
  const empty =
    !directory && issues.length === 1 && !issue.items.length
      ? '本期没有可核实的新增。请查看采集记录了解覆盖范围。'
      : '没有匹配项。可切换日期、机构或关键词。';
  return `<div class="digestSummary"><span>${
    directory
      ? '名单 · ' + list.length + ' 家'
      : list.length + ' 条　/　' + (issues.length > 1 ? '全部期次' : status)
  }</span>${
    directory
      ? ''
      : action(
          'coverageLog',
          (issues.length > 1 ? '最新一期' : '') + '采集记录 ' + ic('Info', 15),
          'simple',
        )
  }</div>
 <div class="dispatchGrid ${directory ? 'directory' : ''}">${
   list.map(directory ? directoryCard : digestCard).join('') ||
   `<div class="empty panel"><p>${empty}</p>${action(
     'digestReset',
     '显示全部期次',
     'soft',
   )}</div>`
 }</div>`;
}
// Interleave regions for the directory view.
function directoryOrder() {
  const groups = regions.map((r) => institutions.filter((o) => o.region === r));
  if (!groups.length) return institutions;
  return Array.from({ length: Math.max(...groups.map((g) => g.length)) }, (_, i) =>
    groups.map((g) => g[i]).filter(Boolean),
  ).flat();
}
function geoButtons(region) {
  return [['', '全球'], ...regions.map((v) => [v, v])]
    .map(([key, label], index) => {
      const count = institutions.filter((o) => !key || o.region === key).length;
      return action(
        'scope:' + index,
        esc(label) + ' <small>' + count + '</small>',
        region === key ? 'active' : '',
        'aria-pressed="' + (region === key) + '"',
      );
    })
    .join('');
}
function north() {
  const { directory, kind, org, q, stamp, region, country } = digestState;
  const schools = institutions.filter((o) => o.kind === 'school').length,
    labs = institutions.length - schools;
  const dates = [
    ['', '全部期次'],
    ...digestData.issues
      .slice()
      .reverse()
      .map((i) => [
        i.stamp,
        i.stamp + (i.stamp === digestData.baseline ? ' · 初始收录' : ' · 周报'),
      ]),
  ];
  const pool = institutions.filter((o) => !region || o.region === region);
  const countries = (
    digestData.allowedCountries ?? [...new Set(institutions.map((o) => o.country))]
  ).filter((name) => pool.some((o) => o.country === name));
  const area = pool.filter((o) => !country || o.country === country);
  const orgs = area.filter((o) => kind === 'all' || o.kind === kind);
  const counts = directory
    ? area
    : selectedIssues()
        .flatMap((i) => i.items.map((d) => institutionById.get(d.org)))
        .filter((o) => area.includes(o));
  return `<div class="north">${heading(
    'GLOBAL RESEARCH　 /　 ' + esc(directory ? latestIssue.stamp : stamp || '全部期次'),
    directory ? '机构名单' : '全球观察',
    directory
      ? esc(digestData.description)
      : `跟踪 ${
          new Set(institutions.map((o) => o.country)).size
        } 个国家的 ${schools} 家高校与研究所、${labs} 家前沿实验室。${esc(
          digestData.schedule,
        )} 更新。`,
    action(
      'digestMode',
      ic(directory ? 'NotebookText' : 'ListChecks', 17) +
        (directory ? '返回全球观察' : '机构名单 · ' + institutions.length),
      'primary',
    ),
  )}
 <section class="panel digestFilters">
 <div class="geoButtons" aria-label="按大洲筛选，数字为机构数"><span>观察范围</span>${geoButtons(
   region,
 )}</div>
 <div class="tabs">${localTabs(
   [
     ['all', directory ? '全部机构' : '全部动态', counts.length],
     ...Object.entries(kLabel).map(([k, t]) => [k, t, counts.filter((o) => o.kind === k).length]),
   ],
   kind,
   'digestType',
 )}</div>
 <div class="filters localFilters">${localSearch(
   q,
   directory ? '搜索机构、团队或研究方向' : '搜索机构、研究方向或论文标题',
 )}${localPick(
   'digestCountry',
   '选择国家或地区',
   [['', '全部国家和地区'], ...countries.map((c) => [c, c])],
   country,
 )}
 ${
   directory
     ? ''
     : localPick(
         'digestOrg',
         '选择机构',
         [['', '全部机构'], ...orgs.map((o) => [o.id, orgCode(o)])],
         org,
       ) + localPick('digestStamp', '采集期次', dates, stamp)
 }</div></section>
 <div id="digestResults">${digestResults()}</div></div>`;
}
function digestAct(a, b) {
  if (!digestData) return false;
  const s = digestState;
  if (a === 'north')
    Object.assign(s, {
      directory: false,
      region: '',
      country: '',
      kind: 'all',
      org: '',
      q: '',
      stamp: latestIssue.stamp,
    });
  else if (a === 'scope')
    Object.assign(s, { region: regions[+b - 1] || '', country: '', kind: 'all', org: '', q: '' });
  else if (a === 'digestMode')
    Object.assign(s, { directory: !s.directory, q: '', kind: 'all', org: '' });
  else if (a === 'digestType') Object.assign(s, { kind: b, org: '' });
  else if (a === 'org')
    Object.assign(s, { org: b, directory: false, kind: 'all', q: '', stamp: '' });
  else if (a === 'digestReset')
    Object.assign(s, { region: '', country: '', org: '', kind: 'all', q: '', stamp: '' });
  else if (a === 'coverageLog') {
    coverageLog();
    return true;
  } else return false;
  go('north');
  return true;
}
document.addEventListener('input', ({ target: t }) => {
  if (t.id === 'localQuery' && page === 'north') {
    digestState.q = t.value;
    $('#digestResults').innerHTML = digestResults();
  }
});
document.addEventListener('change', ({ target: t }) => {
  if (t.id === 'digestCountry') {
    Object.assign(digestState, { country: t.value, org: '', kind: 'all' });
    go('north');
  }
  if (t.id === 'digestOrg' || t.id === 'digestStamp') {
    digestState[t.id === 'digestOrg' ? 'org' : 'stamp'] = t.value;
    go('north');
  }
});
