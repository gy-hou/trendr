function openModal(title, body, cls = '') {
  modal.className = cls;
  modal.innerHTML = `<div class="mhead"><h2>${title}</h2>${action(
    'close',
    ic('X', 20),
    'mini',
    'aria-label="关闭"',
  )}</div><div class="minner">${body}</div>`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
function log() {
  const meta = info();
  const statuses = { ok: '有响应', empty: '有效空响应', failed: '失败', unknown: '待核' };
  const rows = (Array.isArray(meta.sources) ? meta.sources : []).filter(
    (x) => x && typeof x.source === 'string',
  );
  openModal(
    '快照来源',
    `<div class="eyebrow">${sname()}</div><h3>${
      meta.query ? '检索词 “' + esc(meta.query) + '”' : '当前快照'
    }</h3>
 <code>${esc(frame().current)}</code>
 <p>共 ${items.length} 条候选，已见 ${seen.length} 条，差集 ${
   fresh.length
 } 条。差集仅代表与所给历史记录比对的结果。发表时间需另行核实。</p>
 <h3>${
   ['partial', 'fallback'].includes(coverage()) ? '检索覆盖有限' : coverageLabels[coverage()]
 }</h3>
 <p>${esc(meta.detail || '旧格式快照没有附带来源状态。')}</p>
 ${rows
   .map(
     (r) =>
       `<div class="logrow"><span>${esc(source(r))}</span><strong>${esc(
         statuses[r.status] || '待核',
       )}${Number.isInteger(r.count) ? ' · ' + r.count + ' 条' : ''}</strong></div>`,
   )
   .join('')}
 <p>首页按候选表的来源字段统计。这里显示检索日志里的接口响应，两者可能不同。</p>
 <div class="caption">${esc(frame().current)} / search_log.md</div>`,
  );
}
function rounds() {
  const cards = DATA.frames.map((d, i) => {
    const selected = !imported && i === round;
    return action(
      'round:' + i,
      `<span>第 ${i + 1} 轮 <small>${esc(d.meta.date || '日期待核')}</small></span><span>${
        d.items.length
      } 条 · ${i === 0 ? '基线' : (d.counts['候选差集'] || 0) + ' 条差集'} ${ic(
        selected ? 'CircleCheck' : 'ChevronRight',
        17,
      )}</span>`,
      'round' + (selected ? ' chosen' : ''),
    );
  });
  openModal(
    '切换轮次',
    `<p>每轮只比对它之前的记录。切换轮次不会改变原始数据。</p>${cards.reverse().join('')}<p>${
      imported ? '当前显示手动导入的快照，选择上方任一轮次可返回内置数据。' : ''
    }可在本地数据中导入新的比对结果。</p>${action(
      'options',
      ic('Upload', 16) + '管理本地数据',
      'soft',
    )}`,
  );
}
function why() {
  const steps = [
    ['all', '本轮全部候选', items.length],
    ['候选差集', '与历史比对后的差集', fresh.length],
    ['newfocus', '差集中命中主题', fresh.filter((r) => matches(r, topics[ti])).length],
  ];
  openModal(
    '筛选依据',
    `<div class="eyebrow">${esc(topics[ti].name)}</div><p>${esc(topics[ti].question)}</p>
 ${steps
   .map(([k, label, n]) =>
     action(
       'drill:' + k,
       `<span>${label}</span><span>${n} 篇 ${ic('ChevronRight', 16)}</span>`,
       'round',
     ),
   )
   .join('')}
 <h3>优先核对 ${shortlist.length} 篇</h3>
 <p>在标题和简介中匹配关键词，排除词优先。命中后按原评分从高到低选取至多三篇，同分沿用原表顺序。首次基线和检索受阻时不推荐。</p>
 <small>该筛选供日常阅读使用。正式试验还需要核对首次公开日期、版本和原文证据。</small>`,
  );
}
function explainRow(r) {
  const { matched, excluded } = examine(r, topics[ti]);
  const words = excluded.length
    ? '触发排除词 “' + excluded.join('、') + '”'
    : !matched.length
      ? '未命中关键词'
      : matched.includes('*')
        ? '当前主题包含所有论文'
        : '命中 “' + matched.join('、') + '”';
  const status = blocked()
    ? '检索受阻'
    : r.status !== '候选差集'
      ? nice(r)
      : !matches(r, topics[ti])
        ? '未入选'
        : shortlist.includes(r)
          ? '优先核对'
          : '未进入前三';
  return esc(words + '。' + status + '。原评分 ' + Number(r.relevance_score).toFixed(1) + '。');
}
function checkSummary(r) {
  const checks = frame().checks?.[r.paper_id];
  if (!Array.isArray(checks) || !checks.length || checks.some((c) => !c || typeof c !== 'object'))
    return '';
  return `<h2>人工记录比对</h2><p>仅核对录入的字段，摘录及原文仍需独立检查。</p>${checks
    .map(
      (c) =>
        `<div class="evidence"><strong>${esc(
          { consistent: '字段一致', conflict: '记录冲突', insufficient: '材料不足' }[c.status],
        )}</strong>　${esc(c.reason)}<p>${esc(c.version)} · ${esc(c.locator)}</p>${esc(
          c.quote,
        )}</div>`,
    )
    .join('')}`;
}
function exportJSON(obj, file) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' }),
  );
  const a = document.createElement('a');
  a.href = url;
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}
function backup() {
  const records = [];
  for (const [key, value] of marks) {
    if (!value.save && !value.decision && !value.memo?.trim()) continue;
    const [topicIndex, id] = JSON.parse(key);
    records.push({ topicIndex, topic: topics[topicIndex].name, id, ...value });
  }
  return { topics, records };
}
function options() {
  openModal(
    '本地数据',
    `<div class="eyebrow">${ic('LockKeyhole', 14)} 离线阅读</div><h3>${
      imported ? '导入的候选快照' : '内置的历史快照'
    }</h3>
 <p>从 TrendR 导入比对结果。按主题和论文编号保留判断、笔记和收藏。</p>
 <div class="btns"><label class="primary" for="load">${ic(
   'Upload',
   16,
 )}选择 JSON 快照</label><input type="file" hidden id="load" accept=".json,application/json">${
   imported ? action('reset', '切回内置快照', 'soft') : ''
 }</div><div id="err" role="alert"></div>
 <div class="split"></div><h3>阅读记录</h3><p>当前浏览器有 ${
   backup().records.length
 } 条阅读记录，${
   topics.length
 } 个追踪主题。移动文件或清理浏览器可能导致记录无法读取。导出文件含个人笔记，请留在本机。</p>
 <div class="btns">${action('backup', ic('Download', 16) + '导出记录与主题', 'soft')}
 <label class="soft" for="restore">${ic(
   'RotateCcw',
   16,
 )}恢复备份</label><input type="file" hidden id="restore" accept=".json,application/json"></div>
 <p id="notice" role="status">恢复只补充缺失的记录，保留本机已有的判断和笔记。</p>
 <div class="split"></div><small>没有后台抓取或上传。打开论文原页时浏览器才会访问外部网站。</small>`,
  );
}
async function loadFile(file) {
  if (!file) return;
  try {
    if (file.size > 3000000) throw 0;
    const d = JSON.parse(await file.text());
    if (!validSnapshot(d)) throw 0;
    d.readerBuild = DATA.build;
    if (!put('snapshot', d)) {
      $('#err').textContent = '浏览器无法保存这个快照。当前数据保持不变。';
      return;
    }
    imported = d;
    refresh();
    selected = (shortlist[0] || items[0])?.i ?? 0;
    modal.close();
    go('home');
    tip('本地快照已载入');
  } catch {
    $('#err').textContent =
      '未导入。请选择雷达快照或阅读清单 JSON，最多 1,000 条、3 MB。';
  }
}
async function restore(file) {
  if (!file) return;
  try {
    if (file.size > 10000000) throw 0;
    const data = JSON.parse(await file.text());
    if (
      !Array.isArray(data.topics) ||
      !data.topics.every(validTopic) ||
      !Array.isArray(data.records)
    )
      throw 0;
    const next = topics.slice(),
      updated = new Map(marks);
    const indices = data.topics.map((t) => {
      const pos = next.findIndex((x) => x.name === t.name);
      if (pos < 0) return next.push(t) - 1;
      return ['include', 'exclude', 'question'].every((k) => t[k] === next[pos][k]) ? pos : -1;
    });
    let added = 0,
      skipped = 0;
    for (const r of data.records) {
      if (
        !Number.isInteger(r.topicIndex) ||
        r.topic !== data.topics[r.topicIndex]?.name ||
        typeof r.id !== 'string' ||
        !r.id ||
        (r.decision !== undefined &&
          !['', '优先精读', '待核实', '暂时排除'].includes(r.decision)) ||
        (r.memo !== undefined && typeof r.memo !== 'string') ||
        (r.save !== undefined && typeof r.save !== 'boolean')
      )
        throw 0;
      const idx = indices[r.topicIndex],
        key = JSON.stringify([idx, r.id]),
        prev = updated.get(key);
      if (!Number.isInteger(idx) || idx < 0 || prev?.save || prev?.decision || prev?.memo) {
        skipped++;
        continue;
      }
      updated.set(key, { save: r.save, decision: r.decision, memo: r.memo, changed: r.changed });
      added++;
    }
    if (!put('topics', next)) throw Error('quota');
    if (!put('marks', [...updated])) {
      put('topics', topics);
      throw Error('quota');
    }
    topics = next;
    marks = updated;
    modal.close();
    refresh();
    go('home');
    tip(`恢复 ${added} 条记录，跳过 ${skipped} 条重复或冲突记录`);
  } catch (e) {
    $('#notice').textContent =
      e?.message === 'quota'
        ? '存储空间不足，未恢复。'
        : '文件格式不匹配。请选择导出的阅读备份。';
  }
}
