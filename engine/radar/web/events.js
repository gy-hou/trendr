function saveMemo() {
  const r = papers[selected];
  if (!r || !$('#memo')) return;
  const value = $('#memo').value;
  if (value !== (readMark(r).memo || '')) setMark(r, { memo: value });
}
function act(key) {
  const [a, b] = key.split(':'),
    k = Number(b);
  if (page === 'read') saveMemo();
  if (collectionAct(a, b) || digestAct(a, b)) return;
  if (a === 'home' || a === 'track' || a === 'read') {
    go(a);
    return;
  }
  if (a === 'paper') showPaper(k);
  if (a === 'library') showLibrary();
  if (a === 'returnList') go('library');
  if (a === 'filter') showLibrary(b);
  if (a === 'src') showLibrary('all', b);
  if (a === 'search' && $('#localQuery')) {
    $('#localQuery').focus();
    return;
  }
  if (a === 'search') {
    showLibrary();
    $('#q').focus();
  }
  if (a === 'save') save(k);
  if (a === 'tab') {
    filter = b;
    chunk = 0;
    updateRows();
  }
  if (a === 'prev' || a === 'next') {
    chunk += a === 'next' ? 1 : -1;
    updateRows();
    $('#tabs').scrollIntoView({ block: 'nearest' });
  }
  if (a === 'backpaper' || a === 'nextpaper') {
    const all = queue.includes(selected) ? queue : papers.map((p) => p.i);
    showPaper(all[all.indexOf(selected) + (a === 'nextpaper' ? 1 : -1)]);
  }
  if (a === 'decision') {
    const r = papers[selected];
    const next = readMark(r).decision === b ? '' : b;
    const ok = setMark(r, { decision: next });
    document.querySelectorAll('.choices button').forEach((el, i) => {
      const on = next === el.textContent;
      el.classList.toggle('chosen', on);
      el.lastElementChild.outerHTML = ic(on ? 'CircleCheck' : 'Circle', 17);
    });
    tip(ok ? (next ? '已记录 · ' + next : '已取消判断') : '仅在当前会话记录');
  }
  if (a === 'note') tip(available ? '笔记已保存在本机' : '笔记仅在本次会话内保留');
  if (a === 'log') log();
  if (a === 'options') options();
  if (a === 'close') modal.close();
  if (a === 'plan')
    openModal('实验计划', `<div class="prose">${$('#study').innerHTML}</div>`, 'plan');
  if (a === 'rounds') rounds();
  if (a === 'why') why();
  if (a === 'more')
    $('#hitlist').innerHTML = hitList(
      items.filter((r) => matches(r, activeRule())),
      k,
    );
  if (a === 'drill') {
    modal.close();
    showLibrary(b);
  }
  if (a === 'backup') exportJSON(backup(), 'TrendR-reading.json');
  if (a === 'export') exportJSON(readingList(), 'TrendR-reading-list.json');
  if (a === 'reset' || a === 'round') {
    round = a === 'round' ? k : DATA.frames.length - 1;
    imported = null;
    put('snapshot', null);
    refresh();
    selected = (shortlist[0] || focus[0] || items[0])?.i ?? 0;
    modal.close();
    go('home');
  }
  if (a === 'topic') {
    ti = k;
    put('topic', ti);
    refresh();
    selected = (shortlist[0] || focus[0] || items[0])?.i ?? 0;
    go('track');
  }
  if (a === 'revert') go('track');
  if (a === 'newtopic') {
    openModal(
      '新建追踪主题',
      `<label class="notelabel">主题名称<input id="newname" placeholder="例如，城市树荫" maxlength="30"></label><label class="notelabel">匹配任一关键词<input id="newwords" placeholder="树荫, 遮阴, shade" maxlength="350"></label>${action(
        'add',
        '添加主题',
        'primary wide',
      )}<div id="err"></div>`,
    );
    $('#newname').focus();
  }
  if (a === 'add') {
    const name = $('#newname').value.trim(),
      include = $('#newwords').value.trim();
    if (!name || !tokens(include).length || topics.some((t) => t.name === name)) {
      $('#err').textContent = '请填写未使用的名称及至少一个关键词。';
      return;
    }
    topics.push({ name, include, question: '', exclude: '' });
    put('topics', topics);
    modal.close();
    act('topic:' + (topics.length - 1));
  }
  if (a === 'savetopic') {
    const t = activeRule();
    if (
      !tokens(t.include).length ||
      !$('#topicName').value.trim() ||
      topics.some((r, i) => r.name === t.name && i !== ti)
    ) {
      tip('请检查主题名称和匹配词');
      return;
    }
    topics[ti] = t;
    put('topics', topics);
    refresh();
    selected = (shortlist[0] || focus[0] || items[0])?.i ?? 0;
    go('home');
    tip(available ? '追踪条件已更新' : '本次会话有效');
  }
}
document.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-act]');
  if (btn) act(btn.dataset.act);
  if (e.target === modal && e.clientX < modal.getBoundingClientRect().left) modal.close();
});
document.addEventListener('keydown', (e) => {
  if ((e.key === 'k' || e.key === 'K') && (e.ctrlKey || e.metaKey) && !modal.open) {
    e.preventDefault();
    act('search');
  }
  if (e.key === 'Enter' && e.target.dataset.dot) act(e.target.dataset.act);
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'q') {
    query = e.target.value;
    chunk = 0;
    updateRows();
  }
  if (e.target.id === 'memo') saveMemo();
  if (['include', 'exclude'].includes(e.target.id)) {
    const rule = activeRule(),
      hits = items.filter((r) => matches(r, rule));
    $('#chart').innerHTML = chart(rule);
    $('#hits').textContent = hits.length;
    $('#hitlist').innerHTML = hitList(hits);
  }
});
document.addEventListener('change', (e) => {
  if (e.target.id === 'src') {
    src = e.target.value;
    chunk = 0;
    updateRows();
  }
  if (e.target.id === 'ord') {
    order = e.target.value;
    chunk = 0;
    updateRows();
  }
  if (e.target.id === 'load') loadFile(e.target.files[0]);
  if (e.target.id === 'restore') restore(e.target.files[0]);
  if (e.target.type === 'file') e.target.value = '';
});
function dotHover(e) {
  const d = e.target.closest('[data-dot]');
  if (d && $('#point')) $('#point').innerHTML = dotInfo(papers[+d.dataset.dot]);
}
document.addEventListener('mouseover', dotHover);
document.addEventListener('focusin', dotHover);
refresh();
selected = (shortlist[0] || focus[0] || papers[0])?.i ?? 0;
function openAnchor() {
  const dest = location.hash.slice(1);
  if (['institutions', 'world', 'north'].includes(dest) && DATA.digest) {
    Object.assign(digestState, {
      directory: dest === 'institutions',
      org: '',
      country: '',
      region: '',
      kind: 'all',
      q: '',
      stamp: latestIssue.stamp,
    });
    go('north');
  } else {
    go(dest !== 'news' && nav.some((n) => n[0] === dest) ? dest : 'home');
  }
  if (dest) history.replaceState(null, '', location.href.split('#')[0]);
}
window.addEventListener('hashchange', openAnchor);
openAnchor();
