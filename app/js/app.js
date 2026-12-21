/* 明武宗實錄 · 歷史事件數字化研究系統 —— 前端邏輯（無構建、無外部依賴，ECharts 本地內置） */
(function () {
  'use strict';

  // ───────────────────────── 狀態與常量 ─────────────────────────
  const S = {
    meta: {}, months: [], events: [], persons: [], places: [], entries: {},
    P: {}, L: {}, M: {}, idxP: new Map(), idxL: new Map(), idxJ: new Map(),
    range: [1, 197], types: new Set(), hideFlags: new Set(),
    q: '', person: null, place: null,
    view: 'chronicle', curMonth: null, curEvent: null, curPerson: null, curPlace: null,
    bioTab: 'all', charts: {}, playTimer: null, hiPlaces: []
  };
  const TYPE_COLOR = {
    '皇朝禮儀': '#8c6d1f', '詔令文書': '#5b4636', '人事任免': '#1f77b4', '政務奏議': '#17a2b8', '軍事': '#b22222',
    '司法刑獄': '#6a3d9a', '財政經濟': '#2ca02c', '工程營造': '#8c564b', '災異祥瑞': '#e377c2', '天文曆象': '#3949ab',
    '宗室勳戚': '#3f8f55', '宦官內臣': '#9467bd', '科舉教育': '#008080', '朝貢外交': '#ff7f0e', '官員卒附傳': '#555555',
    '社會民生': '#a0522d', '皇帝行止': '#c2185b', '其他': '#999999'
  };
  const PTYPE_COLOR = {
    '皇帝': '#c2185b', '宗室': '#3f8f55', '外戚': '#8bc34a', '勳臣': '#d4a017', '文官': '#1f77b4', '武官': '#b22222',
    '宦官': '#9467bd', '僧道': '#008080', '吏役': '#795548', '生員': '#29b6f6', '平民': '#607d8b', '軍餘': '#ef6c00',
    '盜賊': '#212121', '土官': '#00695c', '外族': '#5d4037', '外國': '#e91e63', '女性': '#f06292',
    '神祇': '#7b1fa2', '先賢': '#827717', '其他': '#999999'
  };
  const FLAG_LABEL = {
    retrospective: '追敘', flashforward: '預敘', document: '文書全文', biography: '附傳', commentary: '史臣評論',
    collation: '校勘記', no_person: '無具名人物', uncertain_text: '原文存疑'
  };
  const DF_LABEL = {
    ganzhi_inferred: '日期頭據上下文推定', day_order_anomaly: '原文日序倒置', ganzhi_invalid: '日期頭無法辨識',
    next_month_entry: '屬下月記事', ganzhi_ocr_fix: '干支形近訛字已校正'
  };
  const MONTH_CN = ['正', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二'];
  const DIG = '一二三四五六七八九十';
  const EMPEROR = '朱厚照';

  // ───────────────────────── 工具函數 ─────────────────────────
  const $ = (sel) => document.querySelector(sel);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const cnYear = (n) => (n === 1 ? '元' : n < 10 ? DIG[n - 1] : n === 10 ? '十' : '十' + DIG[n - 11]);
  const cnMonth = (n) => MONTH_CN[n - 1] || String(n);
  const dayCn = (n) => n == null ? '' : n <= 10 ? '初' + DIG[n - 1] : n < 20 ? '十' + DIG[n - 11] : n === 20 ? '二十' : n === 30 ? '三十' : '廿' + DIG[n - 21];
  const juanCn = (n) => '卷之' + intCn(n);
  function intCn(n) {
    const d = DIG; let s = '';
    const h = Math.floor(n / 100), t = Math.floor((n % 100) / 10), o = n % 10;
    if (h) s += d[h - 1] + '百';
    if (t === 1) s += (h ? '一' : '') + '十'; else if (t) s += d[t - 1] + '十';
    if (o) s += d[o - 1];
    return s;
  }
  const monthLabel = (m) => `${m.era}${cnYear(m.y)}年${m.leap ? '閏' : ''}${cnMonth(m.m)}月`;
  const monthLabelJ = (j) => (S.M[j] ? monthLabel(S.M[j]) : juanCn(j));
  const evDateLabel = (ev) => ev.dl[6] ? `${ev.dl[0]}${cnYear(ev.dl[1])}年${ev.dl[3] ? '閏' : ''}${cnMonth(ev.dl[2])}月${ev.dl[4]}${ev.dl[5] ? '（' + dayCn(ev.dl[5]) + '）' : ''}` : '日期不詳（卷首小傳）';
  const pname = (id) => (S.P[id] ? (S.P[id].display || S.P[id].name) : id);
  const lname = (id) => (S.L[id] ? S.L[id].name : id);
  const evQuote = (ev) => {
    const e = S.entries[ev.e]; if (!e) return '';
    const ends = e[5]; const a = ev.sn[0] - 1, b = ev.sn[ev.sn.length - 1] - 1;
    return e[4].slice(a ? ends[a - 1] : 0, ends[b]);
  };

  function passFilters(ev, ignoreRange) {
    if (!ignoreRange && (ev.j < S.range[0] || ev.j > S.range[1])) return false;
    if (S.types.size && !S.types.has(ev.t)) return false;
    for (const f of S.hideFlags) if (ev.f.indexOf(f) >= 0) return false;
    if (S.person && !ev.r[S.person]) return false;
    if (S.place && ev.p.indexOf(S.place) < 0) return false;
    if (S.q && (ev.s + (ev.st || '') + (ev.pn || []).join('')).indexOf(S.q) < 0) return false;
    return true;
  }
  const cmpEv = (a, b) => (a.d == null ? -1 : a.d) - (b.d == null ? -1 : b.d) || a.j - b.j || a.k - b.k;

  function chip(text, cls, attrs) { return `<span class="chip ${cls || ''}" ${attrs || ''}>${esc(text)}</span>`; }
  function personChips(ev, limit) {
    const out = []; let n = 0;
    for (const id of ev.m.concat(ev.o)) {
      if (n++ >= (limit || 6)) { out.push(chip('…', '')); break; }
      out.push(chip(pname(id), 'person', `data-p="${id}" title="${esc(ev.r[id][2] || '')} · ${esc(ev.r[id][0] === 'main' ? '主體' : '次要')}"`));
    }
    return out.join('');
  }
  function placeChips(ev) {
    return ev.p.map((id) => chip(lname(id), 'place', `data-l="${id}"`)).join('');
  }

  // ───────────────────────── 視圖切換與全局控件 ─────────────────────────
  function showView(name) {
    S.view = name;
    document.querySelectorAll('.view').forEach((v) => v.classList.toggle('on', v.id === 'view-' + name));
    document.querySelectorAll('#views button').forEach((b) => b.classList.toggle('on', b.dataset.view === name));
    if (name === 'network') drawNetwork();
    if (name === 'map') drawMap();
    if (name === 'stats') renderStats();
    if (name === 'front') renderFront();
    document.querySelector('.timerange').style.visibility = name === 'front' ? 'hidden' : '';   // 卷首文獻不按時間範圍篩選
    resizeAll();
  }

  function initRange() {
    const a = $('#rangeFrom'), b = $('#rangeTo');
    S.months.forEach((m) => {
      a.add(new Option(monthLabel(m), m.j)); b.add(new Option(monthLabel(m), m.j));
    });
    a.value = S.months[0].j; b.value = S.months[S.months.length - 1].j;
    const apply = () => {
      S.range = [Math.min(+a.value, +b.value), Math.max(+a.value, +b.value)];
      S.curMonth = null;
      renderChronicle(); if (S.curPerson) renderBiography(); if (S.curPlace) renderPlace();
      if (S.view === 'network') drawNetwork(); if (S.view === 'map') drawMap();
    };
    a.onchange = apply; b.onchange = apply;
    $('#rangeAll').onclick = () => { a.value = S.months[0].j; b.value = S.months[S.months.length - 1].j; apply(); };
  }

  function initGlobalSearch() {
    const inp = $('#globalSearch'), box = $('#searchResults');
    const run = () => {
      const q = inp.value.trim(); if (!q) { box.classList.remove('on'); return; }
      const hits = [];
      S.persons.forEach((p) => { if (p.name.indexOf(q) >= 0 || p.aliases.some((a) => a && a.indexOf(q) >= 0)) hits.push({ k: 'p', o: p, t: `${esc(p.name)} <span class="muted small">${esc(p.type)} · ${p.n_events} 件事</span>` }); });
      S.places.forEach((p) => { if (p.name.indexOf(q) >= 0) hits.push({ k: 'l', o: p, t: `${esc(p.name)} <span class="muted small">${esc(p.region || '地點')} · ${p.n} 件事</span>` }); });
      let ne = 0;
      S.events.forEach((e) => { if (ne < 12 && e.s.indexOf(q) >= 0) { ne++; hits.push({ k: 'e', o: e, t: `<span class="badge" style="background:${TYPE_COLOR[e.t]}">${e.t}</span>${esc(e.s.slice(0, 34))} <span class="muted small">${evDateLabel(e)}</span>` }); } });
      box.innerHTML = hits.slice(0, 40).map((h, i) => `<div class="hit" data-i="${i}">${h.t}</div>`).join('') || '<div class="hit">無結果</div>';
      box.classList.add('on');
      box.querySelectorAll('.hit[data-i]').forEach((el) => el.onclick = () => {
        const h = hits[+el.dataset.i]; box.classList.remove('on'); inp.value = '';
        if (h.k === 'p') { showView('biography'); selectPerson(h.o.id); }
        else if (h.k === 'l') { showView('place'); selectPlace(h.o.id); }
        else { showEvent(h.o.id); showView('chronicle'); S.curMonth = h.o.j; renderChronicle(); }
      });
    };
    inp.oninput = run;
    document.addEventListener('click', (ev) => { if (!box.contains(ev.target) && ev.target !== inp) box.classList.remove('on'); });
  }

  // ───────────────────────── 卷首文獻 ─────────────────────────
  function renderFront(sel) {
    const docs = S.front || [];
    const cur = sel || S.curFront || (docs[0] && docs[0].id);
    S.curFront = cur;
    $('#frontList').innerHTML = docs.map((d) => `<div class="list-item ${cur === d.id ? 'on' : ''}" data-id="${d.id}"><span>${esc(d.name)}</span><span class="muted small">${d.paras.join('').length} 字</span></div>`).join('');
    $('#frontList').querySelectorAll('.list-item').forEach((el) => { el.onclick = () => renderFront(el.dataset.id); });
    const d = docs.find((x) => x.id === cur);
    if (!d) { $('#frontBody').innerHTML = '<div class="empty">卷首文獻數據未生成。</div>'; return; }
    $('#frontBody').innerHTML = `<div class="detail-box" style="max-width:920px;margin:10px 14px">
      <h3>${esc(d.name)}</h3>
      <div class="small muted">原文逐字保留，未拆為事件 · 共 ${d.paras.join('').length} 字 · <a href="${d.url}" target="_blank">識典古籍原頁</a></div>
      ${d.paras.map((p) => `<p style="text-indent:2em;margin:10px 0;line-height:1.95">${esc(p)}</p>`).join('')}</div>`;
  }

  // ───────────────────────── 編年 ─────────────────────────
  function bindEv(el) {   // 點人物 → 紀傳；點地名 → 地點；其餘 → 事件詳情
    el.onclick = (ev) => { if (ev.target.dataset.p) { showView('biography'); selectPerson(ev.target.dataset.p); return; } if (ev.target.dataset.l) { showView('place'); selectPlace(ev.target.dataset.l); return; } showEvent(el.dataset.id); };
  }
  function renderChronicle() {
    const byYear = new Map();
    S.months.forEach((m) => { const k = m.era + m.y; if (!byYear.has(k)) byYear.set(k, { era: m.era, y: m.y, ms: [] }); byYear.get(k).ms.push(m); });
    $('#yearList').innerHTML = [...byYear.values()].map((y) => `
      <div class="year"><div class="yh" data-y="${y.era}${y.y}"><span>${y.era}${cnYear(y.y)}年</span><span class="muted small">${y.ms.reduce((s, m) => s + (S.idxJ.get(m.j) || []).length, 0)}</span></div>
      <div class="months">${y.ms.map((m) => `<span data-j="${m.j}" class="${m.done ? '' : 'todo'} ${S.curMonth === m.j ? 'on' : ''}" title="${juanCn(m.j)}${m.done ? '' : '（尚未數字化）'}">${m.leap ? '閏' : ''}${cnMonth(m.m)}月</span>`).join('')}</div></div>`).join('');
    $('#yearList').querySelectorAll('.months span').forEach((el) => el.onclick = () => { S.curMonth = +el.dataset.j; renderChronicle(); });
    $('#yearList').querySelectorAll('.yh').forEach((el) => el.onclick = () => { const y = byYear.get(el.dataset.y); S.range = [y.ms[0].j, y.ms[y.ms.length - 1].j]; $('#rangeFrom').value = S.range[0]; $('#rangeTo').value = S.range[1]; S.curMonth = y.ms[0].j; renderChronicle(); });
    renderChronToolbar();
    const body = $('#chronBody');
    if (!S.curMonth) {
      let grid = `<div class="monthgrid">${S.months.filter((m) => m.j >= S.range[0] && m.j <= S.range[1]).map((m) => {
        const idx = S.idxJ.get(m.j) || []; let n = 0; idx.forEach((i) => { if (passFilters(S.events[i], true)) n++; });
        return `<div class="cell" data-j="${m.j}" style="${m.done ? '' : 'opacity:.45'}"><b>${monthLabel(m)}</b><span class="small muted">${juanCn(m.j)} · ${m.n} 條</span><br><span>${n} 個事件</span></div>`;
      }).join('')}</div>`;
      if (S.q || S.types.size || S.person || S.place) {      // 有篩選條件時，月格之下直接列出符合條件的事件
        const all = [];
        S.months.forEach((m) => { if (m.j < S.range[0] || m.j > S.range[1]) return; (S.idxJ.get(m.j) || []).forEach((i) => { if (passFilters(S.events[i], true)) all.push(S.events[i]); }); });
        all.sort(cmpEv);
        grid += `<div class="dayhead" style="margin-top:12px"><b>符合條件的事件</b><span class="muted">${all.length} 事${all.length > 300 ? '（僅列前 300 條，可縮小時間範圍）' : ''}</span></div>`;
        all.slice(0, 300).forEach((e) => { grid += evCard(e); });
      }
      body.innerHTML = grid;
      body.querySelectorAll('.cell').forEach((el) => el.onclick = () => { S.curMonth = +el.dataset.j; renderChronicle(); });
      body.querySelectorAll('.ev').forEach(bindEv);
      return;
    }
    const idx = (S.idxJ.get(S.curMonth) || []).filter((i) => passFilters(S.events[i], true));
    const evs = idx.map((i) => S.events[i]).sort(cmpEv);
    const groups = new Map();
    evs.forEach((e) => { const k = e.d == null ? 'x' : e.d; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(e); });
    let html = '';
    [...groups.entries()].sort((a, b) => (a[0] === 'x' ? -1 : a[0]) - (b[0] === 'x' ? -1 : b[0])).forEach(([d, list]) => {
      const f = list[0];
      html += `<div class="dayhead"><b>${esc(evDateLabel(f))}</b><span>${f.dl[6] ? f.dl[6] + '（儒略曆）' : ''}</span><span class="muted">${list.length} 事</span></div>`;
      list.forEach((e) => html += evCard(e));
    });
    body.innerHTML = html || '<div class="empty">此月沒有符合條件的事件。</div>';
    body.scrollTop = 0;
    body.querySelectorAll('.ev').forEach(bindEv);
  }
  function evCard(e) {
    return `<div class="ev ${e.f.indexOf('document') >= 0 ? 'doc' : ''} ${S.curEvent === e.id ? 'sel' : ''}" data-id="${e.id}">
      <div class="sum"><span class="badge" style="background:${TYPE_COLOR[e.t]}">${e.t}</span>${esc(e.s)}</div>
      <div class="meta">${esc(e.st || '')}${e.f.filter((f) => f !== 'document' && f !== 'no_person').map((f) => ' <span class="flag">' + (FLAG_LABEL[f] || f) + '</span>').join('')}${personChips(e)}${placeChips(e)}</div></div>`;
  }
  function renderChronToolbar() {
    const tb = $('#chronToolbar');
    tb.innerHTML = `<b>${S.curMonth ? monthLabelJ(S.curMonth) + ' · ' + juanCn(S.curMonth) : '全部月份概覽'}</b>
      ${S.curMonth ? '<button class="ghost" id="backMonths">← 月份概覽</button>' : ''}
      <input id="chronQ" placeholder="事件關鍵詞" value="${esc(S.q)}">
      <span class="muted small">類型（不選＝全部）</span>${S.meta.types.map((t) => chip(t, S.types.has(t) ? 'on' : '', `data-t="${t}"`)).join('')}
      ${S.person ? `<span class="chip on" id="fPerson">人物：${esc(pname(S.person))} ×</span>` : ''}${S.place ? `<span class="chip on" id="fPlace">地點：${esc(lname(S.place))} ×</span>` : ''}
      <span class="muted small">隱藏</span>${['document', 'retrospective', 'biography', 'commentary'].map((f) => chip(FLAG_LABEL[f], S.hideFlags.has(f) ? 'on' : '', `data-h="${f}"`)).join('')}`;
    $('#chronQ').oninput = (ev) => { S.q = ev.target.value.trim(); renderChronicle(); document.getElementById('chronQ').focus(); };
    if ($('#backMonths')) $('#backMonths').onclick = () => { S.curMonth = null; renderChronicle(); };
    if ($('#fPerson')) $('#fPerson').onclick = () => { S.person = null; renderChronicle(); };
    if ($('#fPlace')) $('#fPlace').onclick = () => { S.place = null; renderChronicle(); };
    tb.querySelectorAll('[data-t]').forEach((el) => el.onclick = () => { const t = el.dataset.t; S.types.has(t) ? S.types.delete(t) : S.types.add(t); renderChronicle(); });
    tb.querySelectorAll('[data-h]').forEach((el) => el.onclick = () => { const f = el.dataset.h; S.hideFlags.has(f) ? S.hideFlags.delete(f) : S.hideFlags.add(f); renderChronicle(); });
  }

  // ───────────────────────── 事件詳情 ─────────────────────────
  function showEvent(id) {
    const ev = S.events.find((e) => e.id === id); if (!ev) return;
    S.curEvent = id; S.curMonth = S.curMonth || ev.j; openDetail();
    const ent = S.entries[ev.e];
    const roles = Object.entries(ev.r).sort((a, b) => (a[1][0] === 'main' ? 0 : 1) - (b[1][0] === 'main' ? 0 : 1));
    const roleRow = (rid, v) => `<span class="muted">${v[0] === 'main' ? '主體' : '次要'}</span><span><b class="lnk" data-p="${rid}">${esc(pname(rid))}</b>${v[1] && v[1] !== pname(rid) ? ` <span class="muted small">原文作「${esc(v[1])}」</span>` : ''}</span><span>${esc(v[2] || '')}${v[3] ? ' · ' + esc(v[3]) : ''}</span>`;
    const starts = []; ent[5].forEach((e, i) => starts.push(i ? ent[5][i - 1] : 0));
    let src = '', pos = 0;
    starts.forEach((st, i) => { const en = ent[5][i]; const mine = ev.sn.indexOf(i + 1) >= 0; src += mine ? `<mark>${esc(ent[4].slice(st, en))}</mark>` : `<span class="dim">${esc(ent[4].slice(st, en))}</span>`; pos = en; });
    const located = ev.p.map((l) => S.L[l]).filter((l) => l && l.lng != null);
    $('#detailInner').innerHTML = `<div class="detail-box">
      <div class="dtop"><div class="small muted">${evDateLabel(ev)}${ev.tn ? ' · ' + esc(ev.tn) : ''}</div><button class="dclose" id="detailClose" title="關閉詳情">✕</button></div>
      <h3><span class="badge" style="background:${TYPE_COLOR[ev.t]}">${ev.t}</span>${esc(ev.st || '')}</h3>
      <div>${esc(ev.s)}</div>
      <div class="small muted" style="margin-top:4px">${ev.dl[6] ? ev.dl[6] + '（儒略曆）· ' : ''}${juanCn(ev.j)} 第 ${ent[1]} 條 · ${ev.sn.length} 句${ev.df.length ? ' · ' + ev.df.map((f) => DF_LABEL[f] || f).join('、') : ''}</div>
      <div class="dsec"><div class="t">人物</div><div class="role">${roles.map(([rid, v]) => roleRow(rid, v)).join('') || '<span class="muted">無具名人物</span>'}</div></div>
      ${ev.ins.length ? `<div class="dsec"><div class="t">機構</div>${ev.ins.map((i) => chip(i)).join('')}</div>` : ''}
      <div class="dsec"><div class="t">地點</div>${ev.p.length ? ev.p.map((l) => { const q = S.L[l]; return chip(q.name + (q.lng != null ? '' : '（未定位）'), 'place', `data-l="${l}"`); }).join('') : '<span class="muted">原文未繫地</span>'}</div>
      ${ev.f.length ? `<div class="dsec small muted">標記：${ev.f.map((f) => FLAG_LABEL[f] || f).join('、')}</div>` : ''}
      <div class="dsec"><div class="t">發生地點</div><div class="minimap" id="miniMap"></div><div class="small muted" style="margin-top:4px">${located.length ? located.map((l) => `${esc(l.name)}＝${esc(l.modern || '')}（${l.prec === 'unlocated' ? '' : '精度：' + ({ exact: '精確', city: '城市', county: '縣級', town: '鄉鎮級', prefecture: '府級', region: '地區級', approx: '約略' }[l.prec] || l.prec)}）`).join('；') : '此地點尚未考訂坐標，或事件未繫地。'}</div></div>
      <div class="dsec"><div class="t">原文<small class="muted">（高亮為本事件所屬各句）</small></div><div class="src">${src}</div></div>
      <div class="dsec"><button class="primary" id="goMap">在地圖中查看</button> <a href="${S.M[ev.j] ? S.M[ev.j].url : '#'}" target="_blank"><button>識典古籍原文${juanCn(ev.j)}</button></a></div>
    </div>`;
    $('#detailInner').querySelectorAll('[data-p]').forEach((el) => el.onclick = () => { showView('biography'); selectPerson(el.dataset.p); });
    $('#detailInner').querySelectorAll('[data-l]').forEach((el) => el.onclick = () => { showView('place'); selectPlace(el.dataset.l); });
    $('#goMap').onclick = () => { S.hiPlaces = ev.p; showView('map'); };
    $('#detailClose').onclick = closeDetail;
    document.querySelectorAll('.ev.sel').forEach((el) => el.classList.remove('sel'));
    drawMiniMap(located);
    renderChronicle();
  }

  function openDetail() { document.body.classList.remove('nodetail'); resizeAll(); }
  function closeDetail() {
    document.body.classList.add('nodetail'); S.curEvent = null;
    document.querySelectorAll('.ev.sel').forEach((el) => el.classList.remove('sel')); resizeAll();
  }
  function resizeAll() { requestAnimationFrame(() => Object.values(S.charts).forEach((c) => c && !c.isDisposed() && c.resize())); }

  let miniChart = null;
  function drawMiniMap(located) {
    const el = document.getElementById('miniMap'); if (!el) return;
    if (miniChart && !miniChart.isDisposed()) miniChart.dispose();
    miniChart = echarts.init(el);
    miniChart.setOption({
      geo: { map: 'china', roam: false, zoom: 1.15, silent: true, label: { show: false }, itemStyle: { areaColor: '#f3edde', borderColor: '#c9bda6' }, emphasis: { itemStyle: { areaColor: '#f3edde' } } },
      tooltip: { show: false },
      series: [{ type: 'effectScatter', coordinateSystem: 'geo', symbolSize: 9, rippleEffect: { scale: 3 }, itemStyle: { color: '#c2185b' }, data: located.map((l) => ({ name: l.name, value: [l.lng, l.lat] })) }]
    }, true);
  }

  // ───────────────────────── 紀傳 ─────────────────────────
  function renderPersonList(filter) {
    const q = (filter || '').trim();
    const list = S.persons.filter((p) => !q || p.name.indexOf(q) >= 0 || p.aliases.some((a) => a && a.indexOf(q) >= 0)).sort((a, b) => b.n_events - a.n_events).slice(0, 400);
    $('#bioCount').textContent = `${S.persons.length} 人`;
    $('#personList').innerHTML = list.map((p) => `<div class="list-item ${S.curPerson === p.id ? 'on' : ''}" data-id="${p.id}"><span><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${PTYPE_COLOR[p.type] || '#999'};margin-right:6px"></i>${esc(p.name)} <span class="muted small">${esc(p.type)}</span></span><span class="muted small">${p.n_events}</span></div>`).join('');
    $('#personList').querySelectorAll('.list-item').forEach((el) => el.onclick = () => selectPerson(el.dataset.id));
  }
  function selectPerson(id) {
    S.curPerson = id; S.curPlace = null; renderPersonList($('#personSearch').value); renderBiography();
  }
  function renderBiography() {
    const p = S.P[S.curPerson]; if (!p) return;
    $('#bioBody').innerHTML = `
      <div class="person-head"><h2>${esc(p.name)} <small class="muted" style="font-size:13px">${esc(p.type)} · ${p.id}</small></h2>
        <div class="kv">${p.aliases.length ? `<span class="k">別稱</span><span>${p.aliases.map(esc).join('、')}</span>` : ''}${p.zi ? `<span class="k">字</span><span>${esc(p.zi)}</span>` : ''}${p.origin ? `<span class="k">籍貫</span><span>${esc(p.origin)}</span>` : ''}
        <span class="k">活動範圍</span><span>${juanCn(p.first_juan)} 至 ${juanCn(p.last_juan)}（${p.n_juans} 卷）</span>
        <span class="k">事件</span><span>${p.n_events} 件（主體 ${p.n_main}、次要 ${p.n_other}）</span>${p.note ? `<span class="k">備註</span><span>${esc(p.note)}</span>` : ''}</div>
        ${p.career.length ? `<div class="dsec"><div class="t">履歷（據實錄附傳）</div><ol style="margin:0;padding-left:1.4em">${p.career.map((c) => `<li>${esc(c)}</li>`).join('')}</ol></div>` : ''}</div>
      <div class="tabs"><button data-tab="all" class="${S.bioTab === 'all' ? 'on' : ''}">全部</button><button data-tab="main" class="${S.bioTab === 'main' ? 'on' : ''}">為主體 ${p.n_main}</button><button data-tab="other" class="${S.bioTab === 'other' ? 'on' : ''}">為次要 ${p.n_other}</button><span class="muted small" style="align-self:center">時間範圍：${monthLabelJ(S.range[0])} — ${monthLabelJ(S.range[1])}</span></div>
      <div id="bioEvs"></div><div id="bioRel" class="prof"></div>`;
    $('#bioBody').querySelectorAll('[data-tab]').forEach((b) => b.onclick = () => { S.bioTab = b.dataset.tab; renderBiography(); });
    const idx = (S.idxP.get(p.id) || []).filter((i) => passFilters(S.events[i])).map((i) => S.events[i]).sort(cmpEv);
    const shown = idx.filter((e) => S.bioTab === 'all' || e.r[p.id][0] === S.bioTab);
    S.curMonth = null;
    $('#bioEvs').innerHTML = shown.map((e) => evCard(e)).join('') || '<div class="empty">此範圍內沒有事件。</div>';
    $('#bioEvs').querySelectorAll('.ev').forEach((el) => el.onclick = (ev) => { if (ev.target.dataset.p) { selectPerson(ev.target.dataset.p); return; } if (ev.target.dataset.l) { showView('place'); selectPlace(ev.target.dataset.l); return; } showEvent(el.dataset.id); });
    // 共同活動者與相關地點
    const co = new Map(), pl = new Map();
    idx.forEach((e) => { Object.keys(e.r).forEach((q) => { if (q !== p.id) co.set(q, (co.get(q) || 0) + 1); }); e.p.forEach((l) => pl.set(l, (pl.get(l) || 0) + 1)); });
    $('#bioRel').innerHTML = `<div class="t" style="font-weight:700;color:var(--accent2);margin-bottom:4px">共同活動人物（前 30）</div>${[...co.entries()].sort((a, b) => b[1] - a[1]).slice(0, 30).map(([q, n]) => chip(`${pname(q)}（${n}）`, 'person', `data-p="${q}"`)).join('') || '<span class="muted">—</span>'}
      <div class="t" style="font-weight:700;color:var(--accent2);margin:10px 0 4px">相關地點</div>${[...pl.entries()].sort((a, b) => b[1] - a[1]).slice(0, 30).map(([l, n]) => chip(`${lname(l)}（${n}）`, 'place', `data-l="${l}"`)).join('') || '<span class="muted">—</span>'}`;
    $('#bioRel').querySelectorAll('[data-p]').forEach((el) => el.onclick = () => selectPerson(el.dataset.p));
    $('#bioRel').querySelectorAll('[data-l]').forEach((el) => el.onclick = () => { showView('place'); selectPlace(el.dataset.l); });
  }

  // ───────────────────────── 關係網絡 ─────────────────────────
  function drawNetwork() {
    const el = $('#netChart'); S.charts.net = S.charts.net && !S.charts.net.isDisposed() ? S.charts.net : echarts.init(el);
    const N = +$('#netN').value, minW = +$('#netMin').value, mode = $('#netMode').value, withEmp = $('#netEmperor').checked;
    $('#netNOut').textContent = N;
    const cnt = new Map(), evs = [];
    S.events.forEach((e, i) => { if (passFilters(e)) { evs.push(e); Object.keys(e.r).forEach((p) => cnt.set(p, (cnt.get(p) || 0) + 1)); } });
    let top = [...cnt.entries()].filter(([p]) => withEmp || pname(p) !== EMPEROR).sort((a, b) => b[1] - a[1]).slice(0, N);
    const inN = new Set(top.map(([p]) => p)); const w = new Map();
    evs.forEach((e) => { const ids = (mode === 'main' ? e.m : e.m.concat(e.o)).filter((p) => inN.has(p)); for (let a = 0; a < ids.length; a++) for (let b = a + 1; b < ids.length; b++) { const k = ids[a] < ids[b] ? ids[a] + '|' + ids[b] : ids[b] + '|' + ids[a]; w.set(k, (w.get(k) || 0) + 1); } });
    const edges = [...w.entries()].filter(([k, v]) => v >= minW).map(([k, v]) => { const [s, t] = k.split('|'); return { source: s, target: t, value: v }; });
    const deg = new Map(); edges.forEach((e) => { deg.set(e.source, (deg.get(e.source) || 0) + e.value); deg.set(e.target, (deg.get(e.target) || 0) + e.value); });
    top = top.filter(([p]) => deg.has(p));
    const maxV = Math.max(1, ...top.map(([p, v]) => v));
    const nodes = top.map(([p, v]) => ({ id: p, name: pname(p), value: v, category: S.P[p].type, symbolSize: 9 + 26 * Math.sqrt(v / maxV) }));
    const maxW = Math.max(1, ...edges.map((e) => e.value));
    S.charts.net.setOption({
      color: [...new Set(nodes.map((n) => n.category))].map((c) => PTYPE_COLOR[c] || '#999'),
      tooltip: { formatter: (p) => p.dataType === 'edge' ? `${esc(pname(p.data.source))} — ${esc(pname(p.data.target))}<br>共同事件 ${p.data.value} 件<br><span class="muted">點擊列出</span>` : `${esc(p.data.name)}<br><span class="muted">${esc(p.data.category)} · 事件 ${p.data.value} 件</span>` },
      legend: { data: [...new Set(nodes.map((n) => n.category))], bottom: 10, textStyle: { fontSize: 12 } },
      series: [{ type: 'graph', layout: 'force', roam: true, draggable: true, data: nodes, links: edges,
        categories: [...new Set(nodes.map((n) => n.category))].map((c) => ({ name: c })),
        label: { show: true, position: 'right', fontSize: 12, formatter: (p) => (p.data.value >= maxV * 0.08 ? p.data.name : '') },
        lineStyle: { color: '#b9ae9c', width: 1, curveness: 0.12, opacity: 0.5 },
        emphasis: { focus: 'adjacency', lineStyle: { width: 4, opacity: 1 } },
        force: { repulsion: 420, edgeLength: [40, 150], gravity: 0.08, friction: 0.6, layoutAnimation: true } }]
    }, true);
    S.charts.net.off('click');
    S.charts.net.on('click', (p) => {
      if (p.dataType === 'node') showNetNode(p.data.id);
      else if (p.dataType === 'edge') showNetEdge(p.data.source, p.data.target);
    });
    $('#netInfo').innerHTML = `<div class="muted small">範圍內共 ${evs.length} 個事件；圖中 ${nodes.length} 人、${edges.length} 條連線。</div>`;
  }
  function showNetNode(id) {
    const p = S.P[id];
    $('#netInfo').innerHTML = `<div><b>${esc(p.name)}</b> <span class="muted small">${esc(p.type)}</span></div>
      <div class="small muted">${esc((p.origin || '') + (p.zi ? ' 字' + p.zi : ''))}</div>
      <div class="small">事件 ${p.n_events} 件（主體 ${p.n_main}）</div><button class="primary" id="netGoBio">查看紀傳</button>`;
    $('#netGoBio').onclick = () => { showView('biography'); selectPerson(id); };
  }
  function showNetEdge(a, b) {
    const list = S.events.filter((e) => passFilters(e) && e.r[a] && e.r[b]).sort(cmpEv);
    $('#netInfo').innerHTML = `<div><b>${esc(pname(a))}</b> — <b>${esc(pname(b))}</b> <span class="muted small">共同事件 ${list.length} 件</span></div>` +
      list.slice(0, 60).map((e) => `<div class="list-item" data-id="${e.id}"><span><span class="badge" style="background:${TYPE_COLOR[e.t]}">${e.t}</span>${esc(e.s.slice(0, 30))}</span><span class="muted small">${esc(evDateLabel(e))}</span></div>`).join('');
    $('#netInfo').querySelectorAll('.list-item').forEach((el) => el.onclick = () => showEvent(el.dataset.id));
  }

  // ───────────────────────── 地點 ─────────────────────────
  function renderPlaceList(filter) {
    const q = (filter || '').trim();
    const list = S.places.filter((l) => !q || l.name.indexOf(q) >= 0 || (l.region || '').indexOf(q) >= 0 || (l.modern || '').indexOf(q) >= 0).sort((a, b) => b.n - a.n).slice(0, 400);
    $('#placeCount').textContent = `${S.places.length} 處`;
    $('#placeList').innerHTML = list.map((l) => `<div class="list-item ${S.curPlace === l.id ? 'on' : ''}" data-id="${l.id}"><span><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${l.lng != null ? '#3f8f55' : '#bbb'};margin-right:6px"></i>${esc(l.name)} <span class="muted small">${esc(l.region || l.type || '')}</span></span><span class="muted small">${l.n}</span></div>`).join('');
    $('#placeList').querySelectorAll('.list-item').forEach((el) => el.onclick = () => selectPlace(el.dataset.id));
  }
  function selectPlace(id) {
    S.curPlace = id; S.curPerson = null; renderPlaceList($('#placeSearch').value); renderPlace();
  }
  function renderPlace() {
    const l = S.L[S.curPlace]; if (!l) return;
    const idx = (S.idxL.get(l.id) || []).filter((i) => passFilters(S.events[i])).map((i) => S.events[i]).sort(cmpEv);
    const who = new Map(); idx.forEach((e) => Object.keys(e.r).forEach((p) => who.set(p, (who.get(p) || 0) + 1)));
    $('#placeBody').innerHTML = `<div class="prof"><h2>${esc(l.name)} <small class="muted" style="font-size:13px">${esc(l.type || '')} · ${l.id}</small></h2>
      <div class="kv">${l.region ? `<span class="k">明代政區</span><span>${esc(l.region)}${l.pref ? ' · ' + esc(l.pref) : ''}</span>` : ''}${l.modern ? `<span class="k">今地</span><span>${esc(l.modern)}</span>` : ''}
      <span class="k">坐標</span><span>${l.lng != null ? `${l.lat.toFixed(3)}, ${l.lng.toFixed(3)}（精度：${{ exact: '精確', city: '城市', county: '縣級', town: '鄉鎮級', prefecture: '府級', region: '地區級', approx: '約略' }[l.prec] || esc(l.prec)}${l.conf ? '，把握：' + ({ high: '高', medium: '中', low: '低' }[l.conf] || esc(l.conf)) : ''}）` : '<span class="muted">尚未考訂</span>'}</span>
      <span class="k">事件</span><span>${l.n} 件，${juanCn(l.fj)} 至 ${juanCn(l.lj)}</span></div>
      <div class="small" style="margin-top:6px"><b>相關人物：</b>${[...who.entries()].sort((a, b) => b[1] - a[1]).slice(0, 20).map(([p, n]) => chip(`${pname(p)}（${n}）`, 'person', `data-p="${p}"`)).join('') || '—'}</div>
      <div style="margin-top:8px"><button class="primary" id="plGoMap">在地圖中查看</button></div></div>
      <div class="tabs"><span class="muted small" style="align-self:center">時間範圍：${monthLabelJ(S.range[0])} — ${monthLabelJ(S.range[1])} · ${idx.length} 件</span></div>
      <div id="placeEvs">${idx.map((e) => evCard(e)).join('') || '<div class="empty">此範圍內沒有事件。</div>'}</div>`;
    $('#plGoMap').onclick = () => { S.hiPlaces = [l.id]; showView('map'); };
    $('#placeBody').querySelectorAll('[data-p]').forEach((el) => el.onclick = () => { showView('biography'); selectPerson(el.dataset.p); });
    $('#placeBody').querySelectorAll('.ev').forEach((el) => el.onclick = (ev) => { if (ev.target.dataset.p) { showView('biography'); selectPerson(ev.target.dataset.p); return; } showEvent(el.dataset.id); });
  }

  // ───────────────────────── 地圖 ─────────────────────────
  function mapData() {
    const cnt = new Map();
    S.events.forEach((e) => { if (passFilters(e)) e.p.forEach((l) => cnt.set(l, (cnt.get(l) || 0) + 1)); });
    return S.places.filter((l) => l.lng != null && cnt.has(l.id)).map((l) => ({ id: l.id, name: l.name, n: cnt.get(l.id), value: [l.lng, l.lat] }));
  }
  function drawMap() {
    const el = $('#mapChart'); S.charts.map = S.charts.map && !S.charts.map.isDisposed() ? S.charts.map : echarts.init(el);
    const data = mapData(); const maxN = Math.max(1, ...data.map((d) => d.n));
    const hiList = (S.hiPlaces || []).filter((id) => data.some((d) => d.id === id));
    const hi = new Set(hiList);
    // 聚焦：由事件「在地圖中查看」進來時，自動飛到事件地點
    let zoom = 1.25, center = [108.5, 36.2];
    if (hiList.length) {
      const pts = data.filter((d) => hi.has(d.id)).map((d) => d.value);
      center = [pts.reduce((s, p) => s + p[0], 0) / pts.length, pts.reduce((s, p) => s + p[1], 0) / pts.length];
      const spread = Math.max(...pts.map((p) => Math.max(Math.abs(p[0] - center[0]), Math.abs(p[1] - center[1]))));
      zoom = spread < 0.05 ? 9 : spread < 0.5 ? 6 : spread < 2 ? 4 : spread < 6 ? 2.2 : 1.6;
      const main = data.filter((d) => hi.has(d.id)).sort((a, b) => b.n - a.n)[0];
      if (main) showMapPlace(main.id);
    }
    $('#mapCaption').textContent = (hiList.length ? '聚焦事件地點 · ' : '') + `${monthLabelJ(S.range[0])} — ${monthLabelJ(S.range[1])}：${data.length} 處地點有事件`;
    const dotSize = (p) => 4 + 16 * Math.sqrt(p.data.n / maxN);      // 點的大小＝事件數（開方），繪圖時的基準；之後隨縮放倍數放大縮小
    let scale = 1;
    S.charts.map.setOption({
      geo: { map: 'china', roam: true, zoom, center, label: { show: false }, itemStyle: { areaColor: '#f1eadb', borderColor: '#c6b9a2' }, emphasis: { itemStyle: { areaColor: '#eadfc9' }, label: { show: false } } },
      tooltip: { formatter: (p) => p.data && p.data.n != null ? `<b>${esc(p.data.name)}</b><br>事件 ${p.data.n} 件<br><span class="muted">點擊列出事件</span>` : '' },
      series: [
        { id: 'pts', type: 'scatter', coordinateSystem: 'geo', data, symbolSize: (v, p) => dotSize(p), itemStyle: { color: 'rgba(178,34,34,.72)', borderColor: '#fff', borderWidth: 0.5 },
          label: { show: $('#mapLabel').checked, position: 'right', fontSize: 11, color: '#4a3f33', formatter: (p) => (p.data.n >= Math.max(2, maxN * 0.12) ? p.data.name : '') }, z: 3 },
        { id: 'hi', type: 'effectScatter', coordinateSystem: 'geo', symbolSize: 12, rippleEffect: { scale: 3.5 }, itemStyle: { color: '#0d47a1' }, data: data.filter((d) => hi.has(d.id)), z: 4 }
      ]
    }, true);
    // 紅點隨地圖縮放：滾輪、拖動之後，按當前縮放倍數（相對於這次繪圖時的倍數）放大縮小點的大小。
    // 取開方：底圖放大 4 倍時紅點放大 2 倍——看得出跟著變大，又不至於在密集處擠成一團蓋住底圖；
    // 另設上下限（縮得太小看不見、放得太大遮圖）。地名文字不隨之放大
    const rescale = () => {
      const ratio = S.charts.map.getOption().geo[0].zoom / zoom;
      if (Math.abs(ratio - scale) < 0.02) return;
      scale = ratio;
      const k = Math.min(Math.max(Math.sqrt(ratio), 0.5), 3);
      S.charts.map.setOption({ series: [{ id: 'pts', symbolSize: (v, p) => dotSize(p) * k }, { id: 'hi', symbolSize: 12 * k }] });
    };
    S.charts.map.off('georoam');
    S.charts.map.on('georoam', () => setTimeout(rescale, 0));
    S.charts.map.off('click');
    S.charts.map.on('click', (p) => { if (p.data && p.data.id) showMapPlace(p.data.id); });
  }
  function showMapPlace(id) {
    const l = S.L[id]; const idx = (S.idxL.get(id) || []).filter((i) => passFilters(S.events[i])).map((i) => S.events[i]).sort(cmpEv);
    const box = $('#mapInfo'); box.classList.add('on');
    box.innerHTML = `<div><b>${esc(l.name)}</b> <span class="muted small">${esc(l.region || '')}${l.modern ? ' · 今' + esc(l.modern) : ''}</span></div>
      <div class="small muted">${idx.length} 件事件，按時間先後</div>` + idx.slice(0, 80).map((e) => `<div class="list-item" data-id="${e.id}"><span><span class="badge" style="background:${TYPE_COLOR[e.t]}">${e.t}</span>${esc(e.s.slice(0, 28))}</span><span class="muted small">${esc(evDateLabel(e))}</span></div>`).join('');
    box.querySelectorAll('.list-item').forEach((el) => el.onclick = () => showEvent(el.dataset.id));
  }
  function initMapControls() {
    $('#mapPlay').onclick = () => {
      if (S.playTimer) return; let t = S.range[0];
      const step = () => {
        S.range = [t, t]; $('#rangeFrom').value = t; $('#rangeTo').value = t; drawMap();
        const es = S.events.filter((e) => e.j === t).length; $('#mapCaption').textContent = `${monthLabelJ(t)}：${es} 個事件`;
        t += 1; if (t > S.months[S.months.length - 1].j) { stopPlay(); return; }
        S.playTimer = setTimeout(step, +$('#mapSpeed').value);
      };
      step();
    };
    const stopPlay = () => { if (S.playTimer) clearTimeout(S.playTimer); S.playTimer = null; };
    $('#mapStop').onclick = stopPlay;
    $('#mapLabel').onchange = drawMap;
    $('#mapReset').onclick = () => { S.hiPlaces = []; drawMap(); };
  }

  // ───────────────────────── 統計 ─────────────────────────
  function renderStats() {
    const inR = S.events.filter((e) => e.j >= S.range[0] && e.j <= S.range[1]);
    const byT = new Map(), byM = new Map(), byP = new Map(), byL = new Map(), byF = new Map();
    inR.forEach((e) => { byT.set(e.t, (byT.get(e.t) || 0) + 1); byM.set(e.j, (byM.get(e.j) || 0) + 1); e.f.forEach((f) => byF.set(f, (byF.get(f) || 0) + 1)); Object.keys(e.r).forEach((p) => byP.set(p, (byP.get(p) || 0) + 1)); e.p.forEach((l) => byL.set(l, (byL.get(l) || 0) + 1)); });
    const located = S.places.filter((l) => l.lng != null).length;
    ['stA', 'stB', 'stC', 'stD'].forEach((id) => { if (S.charts[id] && !S.charts[id].isDisposed()) S.charts[id].dispose(); });
    $('#statsBody').innerHTML = `<div class="kpis">
        <div class="kpi"><b>${S.meta.n_events.toLocaleString()}</b>事件</div><div class="kpi"><b>${S.meta.n_persons.toLocaleString()}</b>人物（已編碼）</div>
        <div class="kpi"><b>${S.meta.n_places.toLocaleString()}</b>地點（已定位 ${located.toLocaleString()}）</div><div class="kpi"><b>${S.meta.n_juan_done}/197</b>已數字化卷數</div>
        <div class="kpi"><b>${(S.meta.n_chars / 1e4).toFixed(1)} 萬</b>原文總字數</div><div class="kpi"><b>${S.meta.n_entries.toLocaleString()}</b>記事條數</div></div>
      <div class="grid2"><div class="box" id="stA"></div><div class="box" id="stB"></div><div class="box" id="stC"></div><div class="box" id="stD"></div></div>
      <div class="box" style="margin:0 12px 12px;height:auto"><div style="padding:6px 10px;font-weight:700">數字化進度（197 卷 ＝ 197 個月；綠色為已完成事件抽取並通過句級校驗）</div><div class="cov" id="covGrid">${S.months.map((m) => `<i class="${m.done ? 'done' : ''}" title="${juanCn(m.j)} ${monthLabel(m)}：${m.done ? '已數字化' : '待數字化'}${m.flags.length ? '；解析標記：' + esc(m.flags.join('、')) : ''}"></i>`).join('')}</div></div>
      <div class="box" style="margin:0 12px 12px;height:auto"><div style="padding:6px 10px;font-weight:700">事件標記統計</div><div style="padding:4px 10px 10px" class="small">${S.meta.flags.map((f) => `${FLAG_LABEL[f] || f}：${byF.get(f) || 0}`).join('　｜　')}</div></div>`;
    const mk = (id) => { S.charts[id] = S.charts[id] && !S.charts[id].isDisposed() ? S.charts[id] : echarts.init(document.getElementById(id)); return S.charts[id]; };
    const ms = S.months.filter((m) => m.j >= S.range[0] && m.j <= S.range[1]);
    mk('stA').setOption({ title: { text: '逐月事件數', left: 10, textStyle: { fontSize: 14 } }, tooltip: { trigger: 'axis' }, grid: { left: 50, right: 16, top: 36, bottom: 46 },
      xAxis: { type: 'category', data: ms.map((m) => monthLabel(m)), axisLabel: { rotate: 60, fontSize: 10, interval: 3 } }, yAxis: { type: 'value' },
      dataZoom: [{ type: 'slider', height: 16, bottom: 6 }], series: [{ type: 'bar', data: ms.map((m) => byM.get(m.j) || 0), itemStyle: { color: '#8c2f1b' } }] });
    mk('stB').setOption({ title: { text: '事件類型分布', left: 10, textStyle: { fontSize: 14 } }, tooltip: {}, legend: { type: 'scroll', orient: 'vertical', right: 0, top: 30, textStyle: { fontSize: 11 } },
      series: [{ type: 'pie', radius: ['35%', '65%'], center: ['38%', '55%'], data: [...byT.entries()].map(([t, n]) => ({ name: t, value: n, itemStyle: { color: TYPE_COLOR[t] } })).sort((a, b) => b.value - a.value), label: { show: false } }] });
    const topP = [...byP.entries()].sort((a, b) => b[1] - a[1]).slice(0, 20).reverse();
    mk('stC').setOption({ title: { text: '最活躍人物（前 20）', left: 10, textStyle: { fontSize: 14 } }, tooltip: {}, grid: { left: 90, right: 30, top: 36, bottom: 10 },
      xAxis: { type: 'value' }, yAxis: { type: 'category', data: topP.map(([p]) => pname(p)), axisLabel: { fontSize: 11 } }, series: [{ type: 'bar', data: topP.map(([p, n]) => ({ value: n, itemStyle: { color: PTYPE_COLOR[S.P[p].type] || '#999' } })) }] });
    const topL = [...byL.entries()].sort((a, b) => b[1] - a[1]).slice(0, 20).reverse();
    mk('stD').setOption({ title: { text: '事件最多的地點（前 20）', left: 10, textStyle: { fontSize: 14 } }, tooltip: {}, grid: { left: 90, right: 30, top: 36, bottom: 10 },
      xAxis: { type: 'value' }, yAxis: { type: 'category', data: topL.map(([l]) => lname(l)), axisLabel: { fontSize: 11 } }, series: [{ type: 'bar', data: topL.map(([l, n]) => ({ value: n, itemStyle: { color: '#1f4e79' } })) }] });
  }

  // ───────────────────────── 初始化 ─────────────────────────
  function buildIndexes() {
    S.P = {}; S.L = {}; S.M = {};
    S.persons.forEach((p) => S.P[p.id] = p); S.places.forEach((l) => { S.L[l.id] = l; });
    S.months.forEach((m) => { S.M[m.j] = m; });
    S.events.forEach((e, i) => {
      Object.keys(e.r).forEach((p) => { if (!S.idxP.has(p)) S.idxP.set(p, []); S.idxP.get(p).push(i); });
      e.p.forEach((l) => { if (!S.idxL.has(l)) S.idxL.set(l, []); S.idxL.get(l).push(i); });
      if (!S.idxJ.has(e.j)) S.idxJ.set(e.j, []); S.idxJ.get(e.j).push(i);
    });
  }

  async function boot() {
    const get = async (f) => (await fetch('data/' + f)).json();
    const [meta, months, events, persons, places, entries, china, front] = await Promise.all([get('meta.json'), get('months.json'), get('events.json'), get('persons.json'), get('places.json'), get('entries.json'), fetch('assets/china.json').then((r) => r.json()), fetch('data/front.json').then((r) => r.ok ? r.json() : []).catch(() => [])]);
    Object.assign(S, { meta, months, events, persons, places, entries, front: front || [] });
    S.months.forEach((m) => { m.url = `https://www.shidianguji.com/book/LS0026/chapter/${m.cid || ''}`; });
    echarts.registerMap('china', china);
    buildIndexes();
    $('#rangeFrom') && initRange();
    initGlobalSearch(); initMapControls();
    document.querySelectorAll('#views button').forEach((b) => b.onclick = () => showView(b.dataset.view));
    $('#personSearch').oninput = (ev) => renderPersonList(ev.target.value);
    $('#placeSearch').oninput = (ev) => renderPlaceList(ev.target.value);
    $('#netN').oninput = () => { $('#netNOut').textContent = $('#netN').value; };
    $('#netRedraw').onclick = drawNetwork;
    renderPersonList(''); renderPlaceList(''); renderChronicle();
    window.addEventListener('resize', () => Object.values(S.charts).forEach((c) => c.resize()));
    document.title = `明武宗實錄 · ${meta.n_events.toLocaleString()} 個事件（${meta.n_juan_done}/197 卷）`;
  }
  boot().catch((err) => { document.body.insertAdjacentHTML('afterbegin', `<div style="padding:20px;color:#8c2f1b">加載失敗：${esc(err.message || err)}。請通過「啟動軟件.bat」啟動本地服務後再訪問。</div>`); });
})();
