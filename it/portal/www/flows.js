/* 흐름 — bpmn.io 에서 그린 .bpmn → 단계 하나씩 정하기 → 판본 등록 → 배포 → 시작.
   화면은 목록 + 상세다(index.html view-flows, 디자인기준 5-1). 왼쪽은 이 시스템의 흐름 전부(내가 가져온 것 · 기본 제공), 오른쪽은 고른 흐름 하나:
     머리(이름 · 상태 알약 · 보조 줄, 오른쪽 끝에 다음 할 일 하나와 「…」) → 단계 줄(가져오기 → 단계 정하기 → 판본 등록 → 배포 → 시작, 시작만 남으면 없다)
     → 흐름 그림(차례표 — 정한 단계는 초록, 지금 정할 단계는 주황) → 「정할 것」 목록(그림의 차례, 줄마다 정한 것이나 고칠 까닭) — 이 파일이 #flowsView 에,
     판본 · 배포(접기)와 배포 창 — definitionDeploy.js 가 그린다.
   그림의 상자나 목록의 줄을 누르면 옆 판(#flowStep)이 열려 그 단계만 묻는다. 고친 것은 저절로 저장된다(PUT …/mapping — 아래 「저절로 저장」).
   무엇을 정해야 하는지 · 무엇이 틀렸는지 · 어떤 값이 있는지 · 어떤 종류를 먼저 보일지는 서버가 정한다(flows_api.py — check · state · catalog.choices). 화면은 그 답을 그 줄과 그 칸에 붙인다.
   흐름 그림은 학생이 bpmn.io 에서 그린 배치 그대로 보여 주기만 한다(flow.js hydFlow.show). 포털에서 그리지 않는다.
   window.hydFlows.mount(el) 이 그린다(셸 MOUNTS.flows).
   API: procsvc/flows_api.py (/api/flows · catalog · import · {id} · {id}/mapping · {id}/register · {id}/withdraw), 직접 시작은 POST /api/instances/start. */
(function () {
  // ---------------------------------------------------------------- 상태 · 도우미
  // D(고른 흐름의 초안) = { id, view(GET /api/flows/{id}), mapping(지금 단계 설정), raw(쓰다 만 묶음 글), aside(다른 종류로 바꾸기 전 설정), rev · sent(고친 횟수 · 서버에 저장된 횟수), saving, timer, error, savedAt }
  // 초안은 흐름마다 하나씩 S.drafts 에 남는다 — 다른 줄을 눌러도, 다른 화면에 다녀와도 쓰던 것이 그대로 있다
  const S = { el: null, cat: null, catError: '', list: null, defs: [], listError: '', sel: null, kind: 'all', importing: false, drafts: new Map(), viewError: '',
    starts: {}, drawn: null, defCache: new Map(), deleting: false, step: null, tried: new Set(), whoOpen: false, moreOpen: false, kindsOpen: false, byPointer: false, press: 0, note: '', starting: {} };
  const cur = () => S.drafts.get(S.sel) || null;
  const $ = id => document.getElementById(id);
  const api = p => API.process + p;
  const h = s => esc(s);
  const icon = (name, cls) => UI.icon(name, cls);
  const josa = (w, p) => window.hydWords.josa(w, p);
  const tag = (label, tone) => `<span class="tag"${tone ? ` data-tone="${tone}"` : ''}>${h(label)}</span>`;
  const box = (name, title, body = '', tone = '') => `<div class="alert"${tone ? ` data-variant="${tone}" role="alert"` : ' role="status"'}>${icon(name)}<h2>${h(title)}</h2>${body ? `<section>${body}</section>` : ''}</div>`;
  const okBox = (title, body) => box('circle-check', title, body), infoBox = (title, body) => box('info', title, body), failBox = (title, why) => UI.errorBlock(title, why);
  const clone = x => JSON.parse(JSON.stringify(x));
  async function call(method, path, body) {
    try {
      return await requestJ(api(path), { ...(method === 'GET' ? {} : { method }), ...(body ? { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {}) });
    } catch (e) { e.problems = (e.detail && e.detail.problems) || null; throw e; }
  }
  // 두 번 누름 방지: 요청이 끝날 때까지 그 단추를 잠그고 같은 동작을 다시 보내지 않는다. 누른 단추는 「…중 · 걸린 시간」으로 바뀐다
  const locks = new Set();
  async function once(name, button, fn) {
    if (locks.has(name)) return;
    locks.add(name); const end = button ? hydLive.busy(button, button.textContent.trim() + ' 중') : null;
    try { return await fn(); } finally { locks.delete(name); if (end && button.isConnected) end(); }
  }
  // 누가 했는지: 판본 등록 · 지우기 · 배포는 이 PC의 담당자로 기록한다(서버가 by 를 요구한다) — 없으면 그 자리에서 안내하고 보내지 않는다
  const meId = () => window.hydInbox?.me?.()?.id || '';
  const NEED_ME = '담당자 정보를 읽지 못했습니다. 화면을 새로 고친 뒤 다시 해 주세요.';
  const parts = () => (S.cat && S.cat.parts) || [];
  const partOf = key => parts().find(p => p.key === key) || null;
  const taskMap = (D, id) => D.mapping.tasks[id] || {};
  const NODE_KINDS = ['tasks', 'starts', 'ends', 'boundaries', 'gateways'];
  const nodeOf = (D, id) => { for (const k of NODE_KINDS) { const n = D.view.parsed[k].find(x => x.id === id); if (n) return n; } return null; };
  const nameOf = (D, id) => { const n = nodeOf(D, id); return n ? UI.flowName(n.name) || (n.kind === 'end' ? '끝' : n.kind === 'start' ? '시작' : '이름 없는 상자') : id; };
  const outsOf = (D, id) => D.view.parsed.flows.filter(f => f.source === id);
  const quote = s => `「${s}」`;

  // 시간: PT10M · PT2H · P6D ↔ 수와 단위
  const UNITS = [['m', '분', 60], ['h', '시간', 3600], ['d', '일', 86400]];
  const secondsOf = iso => { const m = /^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$/.exec(String(iso || '')); return m ? (+(m[1] || 0)) * 86400 + (+(m[2] || 0)) * 3600 + (+(m[3] || 0)) * 60 + (+(m[4] || 0)) : null; };
  function spanOf(iso) { const s = secondsOf(iso); if (!s) return { n: '', unit: 'm' }; const u = [...UNITS].reverse().find(x => s % x[2] === 0) || UNITS[0]; return { n: +(s / u[2]).toFixed(2), unit: u[0] }; }
  function isoOf(n, unit) { const v = Number(n); if (String(n).trim() === '' || !isFinite(v) || v <= 0) return ''; const s = Math.round(v * UNITS.find(x => x[0] === unit)[2]); return unit === 'd' && Number.isInteger(v) ? `P${v}D` : unit === 'h' && Number.isInteger(v) ? `PT${v}H` : s % 60 === 0 ? `PT${s / 60}M` : `PT${s}S`; }
  const spanText = iso => { const x = spanOf(iso); return x.n === '' ? '' : `${x.n}${UNITS.find(u => u[0] === x.unit)[1]}`; };

  // ---------------------------------------------------------------- 저절로 저장
  // 고친 순간 이 창의 저장 칸(sessionStorage)에 적고, 잠깐 쉬면 서버에 보낸다. 한 번에 하나만 보내고, 보내는 사이 또 고치면 이어서 보낸다.
  // 서버에 닿기 전에 새로 고치거나 연결이 끊겨도, 다시 열면 적어 둔 것을 되살려 이어서 저장한다. 저장은 초안일 뿐이라 운영 판본에 영향이 없다
  const KEEP = 'hyd.flow.';
  const keep = D => { try { sessionStorage.setItem(KEEP + D.id, JSON.stringify({ mapping: D.mapping, raw: D.raw, aside: D.aside })); } catch (e) { console.error('고친 단계 설정을 이 창에 적어 두지 못했습니다:', e.message); } };
  const kept = id => { try { return JSON.parse(sessionStorage.getItem(KEEP + id) || 'null'); } catch (e) { return null; } };
  const unkeep = id => sessionStorage.removeItem(KEEP + id);
  function edited(D, wait = 0) {
    D.rev += 1; D.error = ''; keep(D);
    clearTimeout(D.timer); D.timer = setTimeout(() => save(D), wait);
    paintSaved(D);
  }
  const RETRY_S = [3, 10, 30];      // 저장하지 못했으면 이만큼 쉬고 저절로 다시 보낸다. 다 쓰면 [다시 시도]만 남는다
  async function save(D) {
    clearTimeout(D.timer);
    if (D.saving || D.rev === D.sent) return D.saving;
    const rev = D.rev;
    D.saving = (async () => {
      try {
        const v = await call('PUT', `/api/flows/${encodeURIComponent(D.id)}/mapping`, { mapping: D.mapping });
        D.view = Object.assign({}, D.view, v, { bpmn: D.view.bpmn }); D.savedAt = v.saved_at; D.sent = rev; D.error = '';
        if (D.rev === rev) { if (Object.keys(D.raw).length) keep(D); else unkeep(D.id); }      // 아직 읽을 수 없는 글(쓰다 만 묶음)이 있으면 그 글은 이 창에 남긴다
        D.tries = 0;
      } catch (e) { D.error = e.message; if ((D.tries = (D.tries || 0) + 1) <= RETRY_S.length) D.timer = setTimeout(() => save(D), RETRY_S[D.tries - 1] * 1000); }
      D.saving = null;
    })();
    paintSaved(D);
    await D.saving;
    if (!D.error && D.rev !== D.sent) return save(D);
    if (cur() === D && !S.importing) painted(D);
    return null;
  }
  // 저장이 끝났거나 못 했다: 머리 · 단계 줄 · 그림 색 · 목록 · 열린 옆 판의 까닭만 고친다(쓰고 있는 칸은 다시 그리지 않는다)
  function painted(D) { if (S.note && D.rev > 1) { S.note = ''; drawNote(); } drawHead(); drawSteps(); drawPicture(); drawPlan(); refreshStep(); paintSaved(D); renderList(); }
  const savedText = D => (D.error ? '저장하지 못했습니다' : D.rev !== D.sent ? '저장하는 중' : D.savedAt ? `저장됨 ${UI.time(D.savedAt).slice(0, 5)}` : '');
  function paintSaved(D) {
    if (cur() !== D) return;
    document.querySelectorAll('[data-flow-saved]').forEach(n => { const t = savedText(D); if (n.textContent !== t) n.textContent = t; if (D.error) n.dataset.tone = 'danger'; else delete n.dataset.tone; });
    const err = $('flowSaveError'); if (err) err.innerHTML = D.error ? `<div class="flow-note-box">${UI.errorBlock('고친 것을 저장하지 못했습니다', `${D.error} 고친 것은 이 창에 남아 있습니다.`, { retry: true })}</div>` : '';
  }
  window.addEventListener('pagehide', () => S.drafts.forEach(D => { if (D.rev !== D.sent) { try { fetch(api(`/api/flows/${encodeURIComponent(D.id)}/mapping`), { method: 'PUT', keepalive: true, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mapping: D.mapping }) }); } catch (e) { /* 창이 닫히는 중 — 적어 둔 것(sessionStorage)이 새로 고침 뒤에 이어 저장된다 */ } } }));

  // ---------------------------------------------------------------- 흐름 목록
  // 한 줄 = 흐름 하나: 가져온 초안(drafts) · 가져와 등록한 판본(versions) · 정의로 등록된 흐름(defs)을 흐름 id 로 묶는다. 경보를 실제로 받는지는 서버의 deployed 가 말한다
  function items() {
    const L = S.list || { drafts: [], versions: [], deployed: [] };
    const ids = [...new Set([...L.drafts.map(d => d.proc_def_id), ...L.versions.map(v => v.id), ...S.defs.map(r => r.id)])];
    return ids.map(id => {
      const draft = L.drafts.find(x => x.proc_def_id === id) || null, files = L.versions.filter(v => v.id === id), rows = S.defs.filter(r => r.id === id);
      const mine = (!!draft || files.length > 0) && !(draft?.class_flow || files.some(v => v.class_flow));
      const D = S.drafts.get(id);
      const given = (D && D.view && !D.view.class_flow ? D.mapping.name || D.view.name : '') || (draft && draft.name) || (files[files.length - 1] || {}).name || (rows[rows.length - 1] || {}).name;
      const versions = [...new Set([...files.map(v => String(v.version)), ...rows.map(r => String(r.version))])];
      return { id, name: hydDefinitions.name(id, given), draft, files, mine, versions, deployed: (rows.find(r => r.deployed_version) || {}).deployed_version || null, alerts: (L.deployed || []).find(x => x.definition === id) || null };
    }).sort((a, b) => rank(a) - rank(b));      // 내가 가져온 것 → 그림과 함께 들어 있는 기본 제공 흐름 → 정의로만 등록된 기본 흐름
  }
  const rank = x => (x.mine ? 0 : x.draft || x.files.length ? 1 : 2);
  const itemOf = id => items().find(x => x.id === id) || null;
  // 시작 방식: 고치는 중인 초안이면 그 시작 조건, 아니면 등록된 정의에서 읽은 것(alertPolicy). 흐름 이름으로 가르지 않는다. 아직 읽지 못했으면 null
  const startKind = x => { const D = S.drafts.get(x.id), k = D && D.view && !D.view.class_flow && D.mapping.start && D.mapping.start.kind; return k ? (k === 'alert' ? 'alert' : 'direct') : S.starts[x.id] || null; };
  // 다른 화면이 안에서 여는 흐름(서버 procsvc 의 ask.py · manual_extraction.py · manual_golden.py · legacy_meaning.py 가 그 화면의 요청으로 시작한다): 흐름 화면에서 시작해도 뜻이 없다 —
  // 목록의 알약과 머리가 「어느 화면이 쓰는지」를 말하고, 시작 단추 대신 그 화면으로 가는 링크를 둔다
  const USED_BY = { ask_agent: 'ask', manual_source_extraction: 'knowledge', manual_golden_check: 'knowledge', legacy_column_meaning: 'knowledge' };
  // 「받는 흐름이 없는 경보 검토」(alert_triage)는 받는 흐름이 배포돼 있지 않은 경보가 나면 서버가 여는 사람 검토 대기열이다. 사람이 직접 시작하는 흐름이 아니다
  function usedBy(x) {
    if (x.mine) return null;
    if (x.id === 'alert_triage') return { tab: 'oil', tag: '경보로 열림', sub: '받는 흐름이 없는 경보가 나면 열립니다', link: '오일 분석 입력에서 경보 내기' };
    const tab = USED_BY[x.id], name = tab && UI.t('nav.' + tab);
    return tab ? { tab, tag: `${name} 화면이 씀`, sub: `${name} 화면이 시작합니다`, link: `${name}에서 시작` } : null;
  }
  // 상태 알약: 경보로 시작하는 흐름은 배포해야 쓰인다. 배포했어도 그 경보를 다른 흐름이 받고 있으면 「운영 중」이라 하지 않는다. 직접 시작하는 흐름은 등록돼 있으면 쓸 수 있다
  function stateTag(x) {
    const by = usedBy(x); if (by) return tag(by.tag);
    if (x.deployed && x.alerts) return x.alerts.state === 'none' ? tag(x.alerts.taken[0]?.by?.mine ? '내 흐름이 대신 받는 중' : '다른 흐름이 받는 중') : x.alerts.state === 'part' ? tag('일부 경보만 받음', 'ok') : tag('운영 중', 'ok');
    if (x.deployed) return tag('운영 중', 'ok');
    if (!x.versions.length) return tag('등록 전');
    const kind = startKind(x);
    return kind === 'direct' ? tag('시작 가능', 'ok') : kind === 'alert' ? (((S.list || {}).withdrawn || []).includes(x.id) ? tag('경보에서 내림') : tag('배포 전', 'warn')) : tag('등록됨');
  }
  async function loadStarts() {
    const todo = items().filter(x => x.versions.length && !S.starts[x.id]);
    await Promise.all(todo.map(async x => { try { const d = await defOf(x.id, x.deployed || x.versions[x.versions.length - 1]); S.starts[x.id] = d.alertPolicy ? 'alert' : 'direct'; } catch (e) { console.error('흐름의 시작 방식을 읽지 못했습니다:', x.id, e.message); } }));      // 못 읽은 흐름은 「등록됨」으로 남고, 고르면 그 까닭이 상세에 보인다
    if (todo.length && S.el) { renderList(); if (!S.importing) { drawHead(); drawSteps(); } }
  }
  function renderList() {
    const all = items(), shown = all.filter(x => S.kind === 'all' || (S.kind === 'mine') === x.mine);
    $('flowKind').innerHTML = [['all', '전체', all.length], ['base', '기본 제공', all.filter(x => !x.mine).length], ['mine', '내 흐름', all.filter(x => x.mine).length]]
      .map(([k, label, n]) => `<button type="button" aria-pressed="${k === S.kind}" data-flow-kind="${k}">${h(label)}${S.list ? `<span class="num">${n}</span>` : ''}</button>`).join('');      // 목록을 못 읽었으면 「0」을 적지 않는다
    const list = $('flowList');
    if (S.listError) { list.innerHTML = `<div class="pane-list-note">${UI.errorBlock('흐름 목록을 불러오지 못했습니다', S.listError, { retry: true })}</div>`; return; }
    if (!S.list) { list.innerHTML = Array.from({ length: 4 }, () => `<div class="sk-row"><div class="skeleton sk-line" style="width:55%"></div><div class="skeleton sk-line" style="width:35%"></div></div>`).join(''); return; }
    if (!shown.length) {
      list.innerHTML = `<div class="pane-list-note">${UI.empty(S.kind === 'mine' ? '아직 내 흐름이 없습니다' : '등록된 흐름이 없습니다', '위의 [흐름 가져오기]로 bpmn.io에서 그린 .bpmn 파일을 가져오면 여기에 나옵니다.')}</div>`; return;
    }
    const same = n => shown.filter(x => x.name === n).length > 1;      // 이름이 같은 흐름이 둘이면 흐름 구분 이름을 함께 보인다
    const html = shown.map(x => {
      const last = x.versions[x.versions.length - 1];
      const meta = [x.mine ? '내 흐름' : '기본 제공', last ? `판본 ${last}` : '', same(x.name) ? x.id : ''].filter(Boolean).join(' · ');
      return `<button type="button" class="row" data-open="${h(x.id)}"${x.id === S.sel && !S.importing ? ' aria-current="true"' : ''}><span class="row-title">${h(x.name)}</span>${stateTag(x)}<span class="row-meta">${h(meta)}</span></button>`;
    }).join('');
    if (list._html !== html || !list.querySelector('.row')) { const at = document.activeElement?.closest?.('#flowList [data-open]')?.dataset.open; list._html = html; list.innerHTML = html; if (at) list.querySelector(`[data-open="${CSS.escape(at)}"]`)?.focus(); }
  }

  async function loadCatalog() { try { S.cat = await call('GET', '/api/flows/catalog'); S.catError = ''; } catch (e) { S.catError = e.message; } }
  async function readList() {
    try { const [list, defs] = await Promise.all([call('GET', '/api/flows'), call('GET', '/api/process/definitions')]); S.list = list; S.defs = defs; S.listError = ''; }
    catch (e) { S.listError = e.message; }
  }
  async function loadList() {
    await readList();
    if (S.listError) { renderList(); if (!S.list) drawDetail(); return; }
    const all = items();
    loadStarts();
    // 다른 화면(에이전트의 맡은 단계)이 열어 달라고 한 흐름이 있으면 그 흐름을 고른다
    if (S.wanted) { const id = S.wanted; S.wanted = null; if (all.some(x => x.id === id)) { S.importing = false; S.kind = 'all'; return select(id); } }
    if (S.sel && !all.some(x => x.id === S.sel)) S.sel = null;
    if (!S.sel && all.length && !S.importing) return select(all[0].id);
    renderList();
    if (!S.importing && S.sel) return open(S.sel);
    if (!all.length && !S.importing) drawDetail();
  }

  // ---------------------------------------------------------------- 고르기 · 읽기
  async function select(id, reveal) {
    if (S.sel !== id) { S.note = ''; S.tried.clear(); }
    S.sel = id; S.importing = false; S.viewError = '';
    renderList(); drawDetail();
    if (reveal) UI.revealDetail($('flowPanel'));
    window.hydDefinitionDeploy.select(id);
    return open(id);
  }
  // 고른 흐름의 초안을 읽는다. 이 창에서 고치던 것이 있으면(아직 저장되지 않았으면) 그것이 앞선다
  async function open(id) {
    const item = itemOf(id); if (!item || !item.draft) return;
    try {
      const view = await call('GET', '/api/flows/' + encodeURIComponent(id));
      let D = S.drafts.get(id);
      if (D && (D.rev !== D.sent || D.saving)) D.view = view;
      else {
        const left = view.class_flow ? null : kept(id);
        D = { id, view, mapping: left ? left.mapping : view.mapping, raw: left ? left.raw || {} : {}, aside: (left && left.aside) || (D && D.aside) || {}, rev: 0, sent: 0, saving: null, timer: null, error: '', savedAt: view.saved_at };
        S.drafts.set(id, D);
        if (left && JSON.stringify(left.mapping) !== JSON.stringify(view.mapping)) edited(D);
      }
      S.viewError = '';
    } catch (e) { if (S.sel === id) S.viewError = e.message; }
    if (S.sel === id && !S.importing) { drawDetail(); renderList(); }
  }

  function drawDetail() {
    if (S.importing) return;
    const item = itemOf(S.sel);
    if (!item) {
      markImport(false); S.drawn = null; $('definitionDeployPanel').hidden = true;
      S.el.innerHTML = S.listError ? '' : `<div class="pane-none">${S.list ? UI.empty({ title: '아직 흐름이 없습니다', sub: '위의 [흐름 가져오기]로 bpmn.io에서 그린 .bpmn 파일을 가져오면 여기에 그림과 정할 것이 나옵니다.' }) : UI.loading('')}</div>`;
      return;
    }
    if (S.drawn !== item.id) {
      S.drawn = item.id;
      S.el.innerHTML = `<div class="panel-head pane-head" id="flowHead"></div>
        <div class="stream-phases flow-phases" id="flowSteps" role="list" aria-label="이 흐름이 어디까지 왔는지" hidden></div>
        <div id="flowNote" aria-live="polite"></div><div id="flowSaveError"></div><div id="flowFix"></div>
        <div class="flow-picture" id="flowPicture"></div>
        <section class="flow-plan" id="flowPlan" aria-label="정할 것"></section>`;
    }
    drawNote(); drawHead(); drawSteps(); drawPicture(); drawPlan();
  }
  function drawNote() { const n = $('flowNote'); if (n) n.innerHTML = S.note ? `<div class="flow-note-box">${S.note}</div>` : ''; }
  const say = html => { S.note = html; drawNote(); };

  // ---------------------------------------------------------------- 「정할 것」 — 서버의 답(check · state)을 줄로
  // 그림을 고쳐야 풀리는 것(끊긴 선 · 갈림 없이 나뉨 · 실행할 수 없는 상자)은 그 단계에서 고를 것이 없으니 줄에 붙이지 않고 그림 위에 따로 보인다
  const DRAWN = new Set(['id', 'xml', 'element', 'event', 'attached', 'flow', 'loop', 'end']);
  const isDrawn = p => DRAWN.has(p.field) || !(p.where || {}).at;
  const problemsAt = (D, id) => (D.view.check.problems || []).filter(p => !isDrawn(p) && p.where.at === id);
  const noticesAt = (D, id) => [...(D.view.check.notices || []), ...(((D.view.check.dependencies || {}).items || []).filter(x => x.node_id === id).map(x => ({ reason: x.reason })))].filter(p => !p.where || p.where.at === id);
  const brokenAt = (D, id) => Object.keys(D.raw).filter(k => k.startsWith(id + '|'));      // 이 창에서만 아는 틀린 글(읽을 수 없는 묶음)
  // 아직 비어 있는가(고를 것) — 채웠는데 서버가 짚으면 「고칠 것」이다
  function emptyAt(D, id) {
    const n = nodeOf(D, id), m = D.mapping;
    if (n.kind === 'start') return m.start.kind !== 'alert' ? !m.start.kind : !(m.start.patterns || []).length && !(m.start.declared || []).length;
    if (n.kind === 'boundary') return !m.timers[id];
    if (n.kind === 'gateway') return !((D.view.check.branches || {})[id] || {}).complete;
    const t = taskMap(D, id), p = partOf(t.part); if (!p) return true;
    const who = (D.view.check.steps || {})[id] || {};
    if (p.kind === 'human') return !(t.role || who.role);
    if (p.kind === 'agent') return !t.agent;
    return (p.config_fields || []).some(f => f.required && ((t.config || {})[f.key] == null || (t.config || {})[f.key] === ''));
  }
  const ROW_ICON = { human: 'user', agent: 'bot', service: 'settings' };
  const shapeKind = (D, id) => ((S.cat || {}).choices?.shapes || {})[nodeOf(D, id).bpmn_type] || null;
  function whoText(D, id) {
    const t = taskMap(D, id), p = partOf(t.part), who = (D.view.check.steps || {})[id] || {};
    return !p ? '' : p.kind === 'human' ? t.role || who.role || '' : p.kind === 'agent' ? who.agent_name || agentName(t.agent) : '시스템';
  }
  const agentName = id => { const a = (S.cat.agents || []).find(x => x.id === id); return a ? a.name : id ? UI.who(id) : ''; };
  const patternName = p => ((S.cat.patterns_info || []).find(x => x.pattern === p) || {}).name || UI.patternName(p);
  function startText(m) {
    const st = m.start || {};
    if (st.kind === 'alert') { const names = [...(st.patterns || []).map(patternName), ...(st.declared || []).map(d => d.name || d.pattern)].filter(Boolean); return names.length ? `${names.join(' · ')} 경보가 나면 시작합니다` : ''; }
    if (st.kind === 'human') { const n = (st.fields || []).length; return `사람이 직접 시작합니다${n ? ` · 시작할 때 적을 칸 ${n}개` : ''}`; }
    return '';
  }
  // 값 하나의 화면 이름과 고를 값: 서버가 준 available(이름 · 종류 · 고를 값)에서 찾는다
  const availAt = (D, id) => (D.view.check.available || {})[id] || [];
  function valueText(v, value) { const it = ((v && v.items) || []).find(x => x.value === value); return it ? it.label : value === true ? '예' : value === false ? '아니요' : typeof value === 'number' && v && v.unit ? value + v.unit : String(value); }
  const OPS = [['==', '일 때'], ['!=', '아닐 때'], ['>', '보다 클 때'], ['>=', '이상일 때'], ['<', '보다 작을 때'], ['<=', '이하일 때']];
  function condText(D, gid, f) { const c = D.mapping.flows[f.id] || {}; return c.default ? '그 밖의 경우' : condWords(availAt(D, gid).find(x => x.value === c.var), c); }
  function condWords(v, c) {
    if (!c.var || c.value === undefined || c.value === '') return '';
    const text = valueText(v, c.value), op = c.op || '==';      // 「승인」 · 「예」 · 「300보다 클 때」 · 「300 이상일 때」
    return op === '==' ? text : op === '!=' ? `${text}${josa(text, '이/가')} 아닐 때` : `${text}${op.length === 2 ? ' ' : ''}${OPS.find(o => o[0] === op)[1]}`;
  }
  // 알리는 조건은 서버가 한 줄 글로 둔다(「approved_amount > 300」 · 「approval == '반려'」) — 화면은 갈림처럼 값 · 비교 · 기준으로 나눠 고르게 한다. 이 꼴이 아닌 글(여러 조건을 이은 것)은 null 이고 글 그대로 보인다
  const WHEN = /^([A-Za-z_]\w*)\s*(==|!=|>=|<=|>|<)\s*('[^']*'|"[^"]*"|True|False|-?\d+(?:\.\d+)?)?$/;
  function readWhen(s) { const t = String(s || '').trim(); if (!t) return { var: '', op: '==' }; const m = WHEN.exec(t), x = m && m[3]; return m && { var: m[1], op: m[2], value: x === undefined ? undefined : x === 'True' ? true : x === 'False' ? false : /^['"]/.test(x) ? x.slice(1, -1) : Number(x) }; }
  function writeWhen(c) { const x = c.value; return !c.var ? ' ' : `${c.var} ${c.op} ${x === undefined || x === '' ? '' : x === true ? 'True' : x === false ? 'False' : typeof x === 'number' ? x : `'${String(x).replace(/'/g, '')}'`}`.trim(); }
  function rowOf(D, id) {
    const n = nodeOf(D, id), base = D.view.class_flow, problems = base ? [] : problemsAt(D, id), broken = base ? [] : brokenAt(D, id);
    const r = { id, kind: n.kind, problems, notices: base ? [] : noticesAt(D, id) };
    if (n.kind === 'start') Object.assign(r, { icon: 'bell', title: '언제 시작하나', short: '언제 시작하나', sub: startText(D.mapping) });
    else if (n.kind === 'boundary') { const host = nameOf(D, n.attached_to), iso = D.mapping.timers[id] || n.timer, to = outsOf(D, id)[0];
      Object.assign(r, { icon: 'clock', title: `${quote(host)}${josa(host, '이/가')} 늦으면`, short: `${host} 기한`, sub: iso && to ? `${spanText(iso)}이 지나면 ${quote(nameOf(D, to.target))}${josa(nameOf(D, to.target), '으로/로')} 갑니다 · ${n.interrupting ? `${quote(host)}${josa(host, '은/는')} 거기서 끝냅니다` : `${quote(host)}${josa(host, '은/는')} 계속 기다립니다`}` : '' }); }
    else if (n.kind === 'gateway') { const outs = outsOf(D, id), told = outs.map(f => [condText(D, id, f), nameOf(D, f.target)]);
      const twins = D.view.parsed.gateways.filter(g => (g.name || '') === (n.name || '')).length > 1, before = D.view.parsed.flows.filter(f => f.target === id).map(f => nameOf(D, f.source))[0];
      Object.assign(r, { icon: 'git-branch', title: (n.name || '이름 없는 갈림') + (before && (twins || !n.name) ? ` — ${quote(before)} 다음` : ''), short: n.name || '갈림', sub: told.every(x => x[0]) ? told.map(x => `${x[0]} → ${x[1]}`).join(' · ') : '' }); }
    else { const t = taskMap(D, id), p = partOf(t.part), kind = p ? p.kind : shapeKind(D, id), title = nameOf(D, id);
      const what = p ? p.title + (p.key === 'svc:report' && (t.config || {}).outcome ? `: ${t.config.outcome}` : '') : '';
      Object.assign(r, { icon: ROW_ICON[kind] || 'square', title, short: title, part: p, sub: p ? [whoText(D, id), what].filter(Boolean).join(' · ') : '' }); }
    const bad = problems.length + broken.length;
    r.state = base ? 'base' : !bad ? 'done' : emptyAt(D, id) ? 'todo' : 'fix';
    if (bad) r.sub = problems.length ? problems[0].reason : D.raw[broken[0]].why;
    r.more = Math.max(0, bad - 1);
    return r;
  }
  const rowsOf = D => (D.view.parsed.order || []).filter(id => nodeOf(D, id)).map(id => rowOf(D, id));
  // 줄에 붙지 않는 고칠 곳: 그림의 선 · 상자 · 끝, 흐름 이름
  const floating = D => (D.view.class_flow ? [] : (D.view.check.problems || []).filter(isDrawn));
  const isNameProblem = p => p.field === 'name';

  // ---------------------------------------------------------------- 다음 할 일 · 머리 · 단계 줄
  // 다음 할 일(서버 state): 고칠 곳이 있으면 정하기 → 마지막 등록 판본과 다르면 등록 → 경보로 시작하는데 운영 판본이 아니면 배포 → 시작
  function stepNow(item) {
    const D = S.drafts.get(item.id);
    if (item.draft && !(D && D.view)) return null;      // 단계 설정을 읽는 중 — 무엇을 할 차례인지 아직 모른다
    if (!D || D.view.class_flow) return item.versions.length ? 'start' : 'register';
    if (!D.view.check.ok || Object.keys(D.raw).length) return 'plan';
    const st = D.view.state || {};
    if (!st.same_as_latest) return 'register';
    if (startKind(item) === 'alert' && st.latest_version !== st.deployed_version) return 'deploy';
    return 'start';
  }
  const alertTab = ps => ((ps || []).includes('OIL_ANALYSIS') ? 'oil' : 'scenario');
  function primaryOf(item) {
    const at = stepNow(item), D = S.drafts.get(item.id), st = window.hydDefinitionDeploy.status();
    if (!at) return { html: '' };
    if (at === 'plan') {
      const next = rowsOf(D).find(r => r.state !== 'done');
      if (next) return { html: `<button type="button" class="btn" id="flowNext" data-step="${h(next.id)}"><span>다음: ${h(next.kind === 'start' ? '언제 시작할지' : next.short)} ${next.state === 'fix' ? '고치기' : '정하기'}</span></button>` };
      if (floating(D).some(isNameProblem)) return { html: `<button type="button" class="btn" id="flowNext" data-step="@name"><span>다음: 흐름 이름 고치기</span></button>` };
      return { html: `<button type="button" class="btn" id="flowRedraw">${icon('file-up')}고친 그림 가져오기</button>` };
    }
    if (at === 'register') {
      if (!D) return { html: '' };
      const reg = D.view.register || {}, busy = D.rev !== D.sent;
      if (reg.allowed === false) return { html: '', why: reg.reason };
      return { html: `<button type="button" class="btn" id="flowRegister"${busy ? ' disabled' : ''}>${icon('upload')}판본 ${h(D.view.next_version)} 등록</button>` };
    }
    if (at === 'deploy') return { html: `<button type="button" class="btn" id="flowDeployGo" data-version="${h(D.view.state.latest_version)}">${icon('upload')}판본 ${h(D.view.state.latest_version)} 배포</button>` };
    if (usedBy(item)) return { html: '' };                  // 다른 화면이 여는 흐름 — 머리에 그 화면으로 가는 링크가 있다
    const kind = startKind(item);
    if (kind === 'alert') { const tab = alertTab(st && st.alert_patterns); return { html: `<button type="button" class="btn" data-go-tab="${tab}">${h(tab === 'oil' ? '오일 분석 입력에서 경보 내기' : '결함 시뮬레이션에서 경보 내기')}${icon('arrow-right')}</button>` }; }
    if (kind !== 'direct') return { html: '' };
    const blocked = hydCourseAccess.startBlocked(item.id);
    return { html: `<button type="button" class="btn" id="flowStartOpen"${blocked ? ' disabled' : ''}>${icon('play')}처리 건 시작</button>`, why: blocked };
  }
  function subText(item, D) {
    const by = usedBy(item), st = window.hydDefinitionDeploy.status(), names = ps => ps.map(patternName).join(' · ');
    const version = item.deployed ? `운영 판본 ${item.deployed}` : item.versions.length ? `등록한 판본 ${item.versions[item.versions.length - 1]}` : '';
    const at = stepNow(item), V = D && !D.view.class_flow ? D.view.state || {} : {};
    // 배포했다가 내린 흐름은 어느 판본을 언제 내렸는지 말한다. 그 뒤에 새로 등록한 판본이 있으면 그 판본만 「아직 배포하지 않았습니다」다
    const off = item.deployed ? null : window.hydDefinitionDeploy.withdrawn(), taken = off ? `판본 ${off.version}${josa(off.version, '을/를')} ${UI.dateTime(off.at)}에 경보에서 내렸습니다` : '';
    const wait = !V.latest_version ? '' : !V.same_as_latest ? '고친 것은 아직 등록하지 않았습니다' : at === 'deploy' && !(off && off.version === String(V.latest_version)) ? `판본 ${V.latest_version}${josa(String(V.latest_version), '은/는')} 아직 배포하지 않았습니다` : '';
    let start = '';
    if (by) start = by.sub;
    else if (item.alerts && !wait) { const a = item.alerts, who = a.taken[0] && a.taken[0].by;
      start = a.state === 'none' ? `${names(a.taken.map(x => x.pattern))} 경보는 지금 ${quote(who.name)}${josa(who.name, '이/가')} 받습니다`
        : `${names(a.opens)} 경보가 나면 처리 건이 열립니다${a.state === 'part' ? ` · ${names(a.taken.map(x => x.pattern))}${josa(names(a.taken.map(x => x.pattern)), '은/는')} 다른 흐름이 받습니다` : ''}`; }
    else if (at === 'start' && startKind(item) === 'direct') start = '사람이 직접 시작합니다';
    else if (!item.mine && st && st.alert_entry && !item.alerts) start = '받는 흐름이 따로 없는 경보가 나면 처리 건이 열립니다';
    return [item.mine ? '내 흐름' : '기본 제공', (wait || taken) && !item.deployed ? '' : version, taken, wait, start].filter(Boolean).join(' · ');
  }
  function drawHead() {
    const item = itemOf(S.sel), head = $('flowHead'); if (!item || !head) return;
    const D = S.drafts.get(item.id), by = usedBy(item), main = primaryOf(item), last = item.files[item.files.length - 1], mine = D && !D.view.class_flow;
    const pic = mine ? { icon: 'download', label: '내 그림 받기 (.bpmn)', attrs: 'data-flow-mine' } : last ? { icon: 'download', label: `그림 받기 (.bpmn · 판본 ${last.version})`, attrs: `data-flow-download="${h(api(`/api/flows/${encodeURIComponent(item.id)}/versions/${encodeURIComponent(last.version)}/bpmn`))}"` } : null;
    const more = UI.moreMenu('flowMore', [
      mine ? { icon: 'file-up', label: '고친 그림 가져오기', attrs: 'data-flow-redraw' } : null,
      pic,
      item.mine && item.deployed ? { icon: 'arrow-down', label: '경보에서 내리기', attrs: 'data-flow-withdraw' } : null,
      item.mine ? { act: 'remove', label: '이 흐름 지우기', attrs: `data-flow-delete="${h(item.id)}"` } : null]);
    const html = `<div class="pane-title"><h2>${h(item.name)}${mine ? `<button type="button" class="btn flow-rename" data-variant="ghost" data-size="icon-sm" data-step="@name" aria-label="흐름 이름 바꾸기" data-tooltip="이름 바꾸기" data-side="bottom">${icon('pencil')}</button>` : ''}${stateTag(item)}</h2>` +
      `<p>${h(subText(item, D))}${mine ? '<span class="flow-saved" data-flow-saved role="status"></span>' : ''}</p>${main.why ? `<p class="flow-why" data-flow-why>${h(main.why)}</p>` : ''}${by ? `<p class="pane-next">${UI.goLink(by.tab, by.link)}</p>` : ''}</div>` +
      (main.html || more ? `<div class="pane-acts">${main.html || ''}${more}</div>` : '');
    if (head._html !== html) {      // 같은 머리를 다시 그려 열린 메뉴 · 누르는 중인 단추를 지우지 않는다. 바뀌었으면 초점이 있던 단추 자리로 초점을 돌려준다
      const had = head.contains(document.activeElement) ? document.activeElement.closest('.pane-acts > .btn') : null;
      head._html = html; head.innerHTML = html;
      if (had) head.querySelector('.pane-acts > .btn')?.focus();
    }
    if (D) paintSaved(D);
    markImport(!!main.html);
  }
  // 주 단추는 화면에 하나: 고른 흐름에 지금 누를 주 단추가 있으면 화면 머리의 [흐름 가져오기]는 보통 단추가 된다
  function markImport(taken) { const b = $('flowImportOpen'); if (!b) return; if (taken || S.importing) b.setAttribute('data-variant', 'outline'); else b.removeAttribute('data-variant'); }
  // 단계 줄: 내가 가져온 흐름에서, 시작 말고 할 일이 남았을 때만. 끝낸 단계는 초록 체크, 다음에 할 단계 하나가 지금이다(사람이 할 차례라 도는 고리는 쓰지 않는다 — data-idle)
  function drawSteps() {
    const item = itemOf(S.sel), bar = $('flowSteps'), D = cur(); if (!item || !bar) return;
    const at = stepNow(item);
    bar.hidden = !D || D.view.class_flow || !at || at === 'start';
    if (bar.hidden) { bar.innerHTML = ''; return; }
    const rows = rowsOf(D), done = rows.filter(r => r.state === 'done').length, v = D.view.state.latest_version && D.view.state.same_as_latest ? D.view.state.latest_version : D.view.next_version;
    const steps = [['import', '가져오기'], ['plan', `단계 정하기 ${done} / ${rows.length}`], ['register', `판본 ${v} 등록`], ...(startKind(item) === 'alert' ? [['deploy', '배포']] : []), ['start', '시작']];
    const now = steps.findIndex(s => s[0] === at);
    bar.innerHTML = steps.map(([, name], i) => `<span class="phase" role="listitem" data-state="${i < now ? 'done' : i === now ? 'now' : 'todo'}"${i === now ? ' data-idle aria-current="step"' : ''}><i></i>${h(name)}</span>`).join('');
  }

  // ---------------------------------------------------------------- 흐름 그림 — 차례표
  const defOf = (id, version) => {
    const key = id + '@' + version;
    if (!S.defCache.has(key)) { const job = call('GET', `/api/process/definitions/${encodeURIComponent(id)}?version=${encodeURIComponent(version)}`); S.defCache.set(key, job); job.catch(() => S.defCache.delete(key)); }
    return S.defCache.get(key);
  };
  const forget = id => { [...S.defCache.keys()].forEach(k => { if (!id || k.startsWith(id + '@')) S.defCache.delete(k); }); window.hydFlow.forget(id); if (id) { S.drafts.delete(id); delete S.starts[id]; unkeep(id); } else { S.drafts.forEach((_, k) => unkeep(k)); S.drafts.clear(); S.starts = {}; } S.drawn = null; };
  const hash = s => { let n = 0; for (let i = 0; i < s.length; i++) n = (n * 31 + s.charCodeAt(i)) >>> 0; return n.toString(36); };
  function drawPicture() {
    const item = itemOf(S.sel), host = $('flowPicture'), D = cur(); if (!item || !host) return;
    if (item.draft && !D) {
      if (S.viewError) host.innerHTML = UI.errorBlock('이 흐름을 읽지 못했습니다', S.viewError, { retry: true });
      else if (!host._flow) host.innerHTML = `<div class="canvas flow-canvas"><div class="flow-wait">${UI.loading('', 'compact')}</div></div>`;
      return;
    }
    const version = item.deployed || item.versions[item.versions.length - 1] || null, base = !D || D.view.class_flow;
    const rows = D ? rowsOf(D) : [], next = rows.find(r => r.state === 'todo' || r.state === 'fix'), open = S.step && rows.some(r => r.id === S.step) ? S.step : next && next.id;
    const marks = base ? null : Object.fromEntries([...rows.filter(r => r.state === 'done').map(r => [r.id, 'done']), ...floating(D).filter(p => p.where && nodeOf(D, p.where.id)).map(p => [p.where.id, 'bad']), ...(open ? [[open, 'now']] : [])]);
    window.hydFlow.show(host, {
      key: `${item.id}|${D && D.view.bpmn ? hash(D.view.bpmn) : 'v' + version}`, title: `${item.name} 흐름 그림`, mine: item.mine, marks, at: open,
      cap: rows.length ? (base ? '상자를 누르면 그 단계의 설정을 봅니다' : '상자를 누르면 그 단계를 정합니다') : '', pickHint: base ? '눌러서 이 단계의 설정 보기' : '눌러서 이 단계 정하기',
      load: async () => (D && D.view.bpmn ? { xml: D.view.bpmn, source: 'file' } : window.hydFlow.xmlOf(await defOf(item.id, version))),
      canPick: rows.length ? id => rows.some(r => r.id === id) : null, onPick: rows.length ? id => openStep(id) : null,
    });
  }

  // ---------------------------------------------------------------- 「정할 것」 목록
  const STATE_TAG = { done: ['정함', 'ok'], todo: ['고를 것', 'mine'], fix: ['고칠 것', 'mine'] };
  function drawPlan() {
    const plan = $('flowPlan'), D = cur(); if (!plan) return;
    if (!D) { plan.innerHTML = ''; $('flowFix').innerHTML = ''; return; }
    const rows = rowsOf(D), base = D.view.class_flow, done = rows.filter(r => r.state === 'done').length;
    drawFix(D);
    const html = `<h3>${base ? '단계' : '정할 것'}<span class="muted num">${base ? rows.length : `${done} / ${rows.length}`}</span></h3><div class="rows flow-rows-plan">${rows.map(r => {
      const st = STATE_TAG[r.state], note = r.notices.length && r.state === 'done' ? `<span class="flow-row-note">${icon('info', 'ic-sm')}${h(r.notices[0].reason)}</span>` : '';
      return `<button type="button" class="row" data-step="${h(r.id)}" data-state="${r.state}" aria-haspopup="dialog"><span class="row-ic">${icon(r.icon)}</span><span class="row-title">${h(r.title)}</span>${st ? tag(st[0], st[1]) : ''}` +
        `<span class="row-meta">${h(r.sub || (base ? '' : '아직 정하지 않았습니다'))}${r.more ? h(` 외 ${r.more}건`) : ''}${note}</span></button>`; }).join('')}</div>` +
      (base ? `<p class="muted flow-base-note">기본 제공 흐름은 읽기만 합니다. 고쳐 쓰려면 「…」에서 그림을 받아 bpmn.io에서 고친 뒤 새 흐름으로 가져옵니다.</p>` : '');
    if (plan._html !== html) { const at = document.activeElement?.closest?.('#flowPlan [data-step]')?.dataset.step; plan._html = html; plan.innerHTML = html; if (at) plan.querySelector(`[data-step="${CSS.escape(at)}"]`)?.focus(); }
  }
  // 줄이 없는 고칠 곳: 그림을 고쳐야 하는 것(끊긴 선 · 끝이 없음)과 흐름 이름. 그림 위에 따로 보인다
  function drawFix(D) {
    const list = floating(D), name = list.filter(isNameProblem), rest = list.filter(p => !isNameProblem(p)), all = (D.view.check.notices || []).filter(p => !(p.where || {}).at);
    const li = p => { const w = p.where || {}, n = w.id && nodeOf(D, w.id); return `<li>${w.name || n ? `<b>${h(UI.flowName(w.name || '') || nameOf(D, w.id))}</b> ` : ''}${h(p.reason)}</li>`; };
    $('flowFix').innerHTML = (rest.length ? `<div class="flow-note-box"><div class="alert" data-variant="destructive" role="alert">${icon('circle-alert')}<h2>그림에서 고칠 곳 ${rest.length}건</h2><section><ul class="flow-issues">${rest.map(li).join('')}</ul><p>bpmn.io에서 그림을 고친 뒤 「…」의 [고친 그림 가져오기]로 다시 가져오세요. 정해 둔 단계는 그대로 남습니다.</p></section></div></div>` : '') +
      (name.length ? `<div class="flow-note-box"><div class="alert" data-variant="destructive" role="alert">${icon('circle-alert')}<h2>흐름 이름을 바꾸세요</h2><section>${h(name[0].reason)}</section><footer><button type="button" class="btn" data-variant="outline" data-size="sm" data-step="@name">이름 바꾸기</button></footer></div></div>` : '') +
      (all.length ? `<div class="flow-note-box">${infoBox('미리 알아 둘 것', `<ul class="flow-issues">${all.map(li).join('')}</ul>`)}</div>` : '');
  }

  // ---------------------------------------------------------------- 옆 판 — 한 단계만 묻는다
  function sheet() {
    let dlg = $('flowStep'); if (dlg) return dlg;
    dlg = document.createElement('dialog'); dlg.className = 'sheet flow-sheet'; dlg.id = 'flowStep'; dlg.setAttribute('aria-labelledby', 'flowStepTitle');
    dlg.innerHTML = `<header class="sheet-head"><div><h2 id="flowStepTitle" tabindex="-1"></h2><p class="muted" id="flowStepSub"></p></div><button type="button" class="btn" data-variant="ghost" data-size="icon" data-step-close aria-label="닫기" data-tooltip="닫기" data-side="left">${icon('x')}</button></header>
      <div class="sheet-body" id="flowStepBody"></div><footer class="sheet-foot" id="flowStepFoot"></footer>`;
    $('view-flows').append(dlg);
    let down = false;
    dlg.addEventListener('pointerdown', e => { down = e.target === dlg; S.byPointer = true; S.press = Date.now(); }, true); ['pointerup', 'pointercancel'].forEach(k => window.addEventListener(k, () => { S.press = 0; }, true)); dlg.addEventListener('keydown', () => { S.byPointer = false; }, true);      // 글을 끌어 고르다 판 밖에서 손을 떼도 닫히지 않게, 누르기 시작한 자리까지 본다
    dlg.addEventListener('click', e => { if ((e.target === dlg && down) || e.target.closest('[data-step-close]')) dlg.close(); });
    dlg.addEventListener('close', () => { const D = cur(), id = S.step; S.step = null; if (D) { if (id) S.tried.add(id); if (D.rev !== D.sent) save(D); drawPlan(); drawPicture(); } if (id) ($('flowPlan')?.querySelector(`[data-step="${CSS.escape(id)}"]`) || $('flowHead')?.querySelector(`[data-step="${CSS.escape(id)}"]`))?.focus(); });
    dlg.addEventListener('input', onInput); dlg.addEventListener('change', onChange); dlg.addEventListener('click', onStepClick);
    return dlg;
  }
  function openStep(id, keepOpen) {
    const D = cur(); if (!D) return;
    const dlg = sheet();
    if (S.step && S.step !== id) S.tried.add(S.step);
    S.step = id; S.whoOpen = false; S.moreOpen = false; S.kindsOpen = false; S.whoKind = null; dlg._form = '';
    drawStep(); drawPicture();
    if (!dlg.open) dlg.showModal();
    $('flowStepBody').scrollTop = 0; $('flowStepTitle').focus({ preventScroll: true });
    if (keepOpen) drawPlan();
  }
  // 옆 판을 통째로 다시 그린다(고른 것에 따라 물을 것이 달라질 때). 초점 · 쓰던 자리 · 굴린 자리 · 펴고 접은 것은 그대로
  const foldsIn = body => [...body.querySelectorAll('details.fold:not(.flow-more)')].map(d => [d.querySelector('summary').firstChild.textContent, d]);      // 「다른 종류 보기」는 S.moreOpen 이 정한다
  function drawStep() {
    const D = cur(), dlg = $('flowStep'), id = S.step; if (!D || !id || !dlg) return;
    const body = $('flowStepBody'), base = D.view.class_flow, at = document.activeElement && dlg.contains(document.activeElement) ? document.activeElement : null;
    const key = at && at.dataset.f, pos = at && 'selectionStart' in at ? (() => { try { return [at.selectionStart, at.selectionEnd]; } catch (e) { return null; } })() : null, top = body.scrollTop;
    const rows = rowsOf(D), i = rows.findIndex(r => r.id === id), r = rows[i], form = `${id}|${taskMap(D, id).part || ''}`, folds = new Map(dlg._form === form ? foldsIn(body).map(([name, d]) => [name, d.open]) : []);
    if (id === '@name') {
      $('flowStepTitle').textContent = '흐름 이름'; $('flowStepSub').textContent = '처리 건과 목록에 이 이름으로 보입니다';
      body.innerHTML = field({ label: '이름', input: `<input data-f="name" maxlength="60" value="${h(D.mapping.name || D.view.name || '')}">`, err: 'name' });
    } else {
      const n = nodeOf(D, id), lane = (D.view.parsed.lanes.find(l => l.id === n.lane) || {}).name;
      $('flowStepTitle').textContent = r.title;
      $('flowStepSub').textContent = r.kind === 'task' ? [({ human: '사람이 하는 단계', agent: 'AI가 하는 단계', service: '시스템이 하는 단계' })[r.part ? r.part.kind : shapeKind(D, id)] || '누가 하는지 정하지 않은 단계', lane ? `레인 ${quote(lane)}` : ''].filter(Boolean).join(' · ')
        : r.kind === 'start' ? (n.name ? `그림의 시작 원 ${quote(n.name)}` : '그림의 시작 원') : r.kind === 'boundary' ? `${quote(nameOf(D, n.attached_to))}에 붙은 시계${n.name ? ` ${quote(n.name)}` : ''}` : `그림의 갈림${n.name ? ` ${quote(n.name)}` : ''}`;
      body.innerHTML = '<div data-step-alert></div>' + (base ? readOnly(D, r) : r.kind === 'start' ? startForm(D) : r.kind === 'boundary' ? timerForm(D, r) : r.kind === 'gateway' ? forkForm(D, r) : taskForm(D, r));
    }
    const next = rows[i + 1];
    $('flowStepFoot').innerHTML = id === '@name' ? `<span class="flow-saved" data-flow-saved role="status"></span><button type="button" class="btn" data-step-close>닫기</button>`
      : `<button type="button" class="btn" data-variant="outline" data-step-go="${i > 0 ? h(rows[i - 1].id) : ''}"${i > 0 ? '' : ' disabled'}>이전</button>${base ? '' : '<span class="flow-saved" data-flow-saved role="status"></span>'}${next ? `<button type="button" class="btn" data-step-go="${h(next.id)}"><span>다음: ${h(next.short)}</span></button>` : '<button type="button" class="btn" data-step-close>닫기</button>'}`;
    foldsIn(body).forEach(([name, d]) => { if (folds.has(name)) d.open = folds.get(name); });
    dlg._form = form; dlg._sig = answerFor(D, id); paintAnswer(D);
    if (key) { const to = body.querySelector(`[data-f="${CSS.escape(key)}"]`); if (to) { to.focus({ preventScroll: true }); if (pos && pos[0] != null) try { to.setSelectionRange(pos[0], pos[1]); } catch (e) { /* 자리가 없는 칸(고르기 · 수) */ } } }
    body.scrollTop = top; paintSaved(D); paintErrors(D);
  }
  // 서버의 답이 왔다: 고를 수 있는 종류 · 값이 달라졌으면 다시 그리고, 아니면 까닭 · 넣을 값 · 주고받는 값만 그 자리에서 고친다. 글을 치는 중(한글 조합 포함)이면 다시 그리지 않고 다음 답에 미룬다.
  // 견주는 상대는 지금 보이는 판을 그린 답(dlg._sig — drawStep 이 적는다)이다. 앞 단계를 그린 답과 견주면, 받는 값이 같은 두 단계를 이어 정할 때 새로 온 것을 놓치고
  // 달라진 것이 없는데도 처음 한 번은 다시 그린다(2026-12-26 10회차: 발주의 「넣을 값」에 「승인한 수량」이 없었다)
  const answerFor = (D, id) => { const c = D.view.check; return JSON.stringify([c.available, c.steps, c.reports].map(x => (x || {})[id])); };
  function refreshStep() {
    const D = cur(), dlg = $('flowStep'); if (!D || !S.step || !dlg || !dlg.open) return;
    const at = document.activeElement, typing = at && dlg.contains(at) && at.matches('input:not([type="radio"]):not([type="checkbox"]), textarea');
    clearTimeout(dlg._later); if (Date.now() - S.press < 2000) { dlg._later = setTimeout(refreshStep, 50); return; }      // 누르고 있는 동안에는 건드리지 않는다 — 단추가 바뀌거나 까닭 줄이 사라지며 밀려나면 그 누름이 먹지 않는다. 고르기 목록은 손을 뗀 것을 알려 주지 않을 수 있어 2초까지만 기다린다
    if (dlg._sig !== answerFor(D, S.step) && !typing) drawStep(); else { paintErrors(D); paintAnswer(D); }
  }
  // 까닭처럼 답이 올 때마다 그 자리만 채우는 것: 메일 · 보고에 넣을 값, 주고받는 값의 이름. 판을 다시 그리지 않으니 답이 늦게 와도 쓰던 칸과 편 접기가 그대로다
  function paintAnswer(D) {
    const body = $('flowStepBody'), id = S.step, fill = (n, html) => { if (n._html !== html) { n._html = html; n.innerHTML = html; } };
    body.querySelectorAll('[data-inserts]').forEach(n => fill(n, insertChips(D, id, n.dataset.inserts)));
    const values = body.querySelector('.flow-values'); if (values) { const html = valuesHtml(D, id); values.hidden = !html; fill(values.lastElementChild, html); }
  }
  // 까닭은 그 칸 바로 아래에. 처음 여는 단계에서는 아직 손대지 않은 칸을 붉게 하지 않는다 — 한 번 나갔다 온 단계(S.tried)와 채웠는데 틀린 것만
  function paintErrors(D) {
    const body = $('flowStepBody'), id = S.step; if (!body || !id || D.view.class_flow) return;
    const r = id === '@name' ? { state: 'fix', problems: floating(D).filter(isNameProblem), notices: [] } : rowOf(D, id), show = S.tried.has(id) || r.state === 'fix', left = [];
    body.querySelectorAll('[data-err]').forEach(n => { n.textContent = ''; n.hidden = true; n.closest('.field, .flow-ask')?.removeAttribute('data-invalid'); });
    const put = (slot, text) => { const n = body.querySelector(`[data-err="${CSS.escape(slot)}"]`); if (!n) return false; n.textContent = n.textContent ? n.textContent + ' ' + text : text; n.hidden = false; n.closest('.field, .flow-ask')?.setAttribute('data-invalid', ''); return true; };
    Object.entries(D.raw).forEach(([k, x]) => { if (k.startsWith(id + '|')) put('cfg.' + k.split('|')[1], x.why); });
    if (show) r.problems.forEach(p => { const w = p.where || {}, slot = w.kind === 'flow' ? 'flow.' + w.id : p.field === 'config' ? 'cfg.' + (p.key || '') : p.row != null ? `${p.field}.${p.row}` : p.field; if (!put(slot, p.reason) && !put(p.field, p.reason)) left.push(p.reason); });
    const top = body.querySelector('[data-step-alert]');
    if (top) top.innerHTML = (left.length ? box('circle-alert', '고칠 것', left.length > 1 ? `<ul class="flow-issues">${left.map(x => `<li>${h(x)}</li>`).join('')}</ul>` : h(left[0]), 'destructive') : '') + r.notices.map(n => box('info', '미리 알아 둘 것', h(n.reason))).join('');
  }

  // ---- 옆 판의 칸들. data-f = 그 칸의 자리(다시 그려도 초점을 되찾는 열쇠이자 onInput · onChange 가 읽는 길), data-err = 그 칸의 까닭 자리
  const errSlot = key => `<p class="field-error" role="alert" data-err="${h(key)}" hidden></p>`;
  function field({ label, input, hint = '', err = '', error = '', required = false, cls = '' }) {
    const html = UI.field({ label, input, hint, required, cls, error }); if (!err) return html;
    return html.replace(/<\/div>$/, errSlot(err) + '</div>');
  }
  const ask = (title, body, { err = '', hint = '' } = {}) => `<section class="flow-ask"><h3>${h(title)}</h3>${hint ? `<p class="muted flow-ask-hint">${h(hint)}</p>` : ''}${body}${err ? errSlot(err) : ''}</section>`;
  const option = (value, label, on) => `<option value="${h(value)}"${on ? ' selected' : ''}>${h(label)}</option>`;
  const card = ({ name, value, f, title, desc, on, off = '' }) => `<label class="flow-opt"${on ? ' data-on' : ''}${off ? ' data-off' : ''}><input type="radio" name="${name}" value="${h(value)}" data-f="${h(f)}"${on ? ' checked' : ''}${off ? ' disabled' : ''}><span><b>${h(title)}</b>${desc || off ? `<span>${h(off || desc)}</span>` : ''}</span></label>`;
  // 얼마나: 수와 단위. 수가 아직 없으면 저장할 시간이 없으니 고른 단위만 이 창이 들고 있는다(D.aside) — 전에는 단위부터 고르면 「분」으로 돌아가, 「일」을 고르고 1을 적은 것이 1분으로 저장됐다
  const unitAt = f => `unit|${S.step}|${f}`;
  const readSpan = (D, f, el) => { const g = q => el.closest('.flow-span').querySelector(q).value; D.aside[unitAt(f)] = g('select'); return isoOf(g('input'), g('select')); };
  const span = (D, f, iso) => { const x = spanOf(iso), unit = (x.n === '' && D.aside[unitAt(f)]) || x.unit; return `<div class="flow-span"><input class="input num" type="number" min="0" step="any" inputmode="decimal" data-f="${h(f)}.n" value="${h(x.n)}" aria-label="시간"><select class="select" data-f="${h(f)}.u" aria-label="단위">${UNITS.map(([k, l]) => option(k, l, k === unit)).join('')}</select></div>`; };

  function startForm(D) {
    const st = D.mapping.start || {}, info = S.cat.patterns_info || [];
    const now = x => { const n = x.now; return !n ? '지금은 받는 흐름이 없습니다' : n.definition === D.id ? '지금 이 흐름이 받습니다' : `지금 ${quote(n.name)}${josa(n.name, '이/가')} 받습니다`; };
    return ask('언제 시작하나요?', '<div role="radiogroup" aria-label="언제 시작하나요?">' + card({ name: 'startKind', value: 'alert', f: 'start.kind.alert', title: '경보가 나면', desc: '고른 경보가 나면 처리 건이 저절로 열립니다.', on: st.kind === 'alert' }) +
        card({ name: 'startKind', value: 'human', f: 'start.kind.human', title: '사람이 직접 시작하면', desc: '이 화면의 [처리 건 시작]으로 엽니다.', on: st.kind === 'human' }) + '</div>', { err: 'start' }) +
      (st.kind === 'alert' ? ask('어떤 경보인가요?', `<div class="flow-checks">${info.map(x => `<label class="pane-opt"><input type="checkbox" class="input" data-f="pattern.${h(x.pattern)}"${(st.patterns || []).includes(x.pattern) ? ' checked' : ''}><span>${h(x.name)}<small>${h(now(x))}</small></span></label>`).join('')}</div>`, { err: 'start.patterns', hint: '여럿 고를 수 있습니다. 배포하면 고른 경보를 이 흐름이 받습니다.' }) +
          UI.fold(`내 경보 종류${(st.declared || []).length ? `<span class="muted num">${st.declared.length}</span>` : ''}`, `<p class="muted">내 설비나 업무 시스템이 보내는 경보를 적습니다. 코드는 그 시스템이 경보의 pattern 칸에 보내는 값과 같아야 합니다.</p>${listRows(D, 'declared')}${errSlot('start.declared')}`, { open: (st.declared || []).length > 0 })
        : st.kind === 'human' ? ask('시작할 때 무엇을 적나요?', listRows(D, 'start') + errSlot('start.fields'), { hint: '적은 값은 뒤의 단계가 이름으로 읽습니다. 없어도 됩니다.' }) : '');
  }
  function timerForm(D, r) {
    const n = nodeOf(D, r.id), host = nameOf(D, n.attached_to), to = outsOf(D, r.id)[0], target = to ? nameOf(D, to.target) : '';
    return ask('얼마나 기다릴까요?', span(D, 'timer', D.mapping.timers[r.id] || n.timer), { err: 'timer', hint: `${quote(host)}${josa(host, '이/가')} 열린 때부터 잽니다.` }) +
      (to ? ask('시간이 지나면', `<ul class="flow-then"><li>${icon('arrow-right', 'ic-sm')}<span>${quote(h(target))}${josa(target, '으로/로')} 갑니다</span></li><li>${icon(n.interrupting ? 'x' : 'clock', 'ic-sm')}<span>${n.interrupting ? `${quote(h(host))}${josa(host, '은/는')} 거기서 끝냅니다` : `${quote(h(host))}${josa(host, '은/는')} 계속 기다립니다`}</span></li></ul><p class="muted">${n.interrupting ? '그림의 시계 테두리가 실선이면 기다리던 단계를 끝냅니다. 계속 기다리게 하려면 bpmn.io에서 점선 시계(non-interrupting)로 바꿉니다.' : '그림의 시계 테두리가 점선이라 기다리던 단계는 그대로 둡니다.'}</p>`) : '');
  }
  // 갈림: 값 하나를 고르고, 길마다 「이 값이 이러면」을 고른다. 길마다 다른 값으로 나뉜 흐름은 길마다 값을 고른다
  const forkVars = (D, gid) => [...new Set(outsOf(D, gid).map(f => (D.mapping.flows[f.id] || {}).var).filter(Boolean))];
  function varSelect(D, gid, f, value, label) {
    const vals = availAt(D, gid).filter(v => v.pick_branch || (v.branch && v.value === value)), near = vals.filter(v => v.near && v.main), rest = vals.filter(v => !near.includes(v)), opt = v => option(v.value, `${v.label} — ${v.from_name || '시작'}`, v.value === value);
    const lost = value && !vals.some(v => v.value === value) ? option(value, `${value} (앞 단계에 없는 값)`, true) : '';
    return `<select class="select" data-f="${h(f)}" aria-label="${h(label)}"><option value="">고르세요</option>${lost}${near.length ? `<optgroup label="바로 앞 단계의 결과">${near.map(opt).join('')}</optgroup>` : ''}${rest.length ? `<optgroup label="${near.length ? '그 밖의 값' : '앞 단계의 값'}">${rest.map(opt).join('')}</optgroup>` : ''}</select>`;
  }
  function condControl(D, gid, f) {
    const c = D.mapping.flows[f.id] || {}, v = availAt(D, gid).find(x => x.value === c.var), key = 'flow.' + f.id, other = option('else', '그 밖의 경우', !!c.default);
    const pick = list => `<select class="select" data-f="${h(key)}.when" aria-label="이 길로 가는 때">${list}${other}</select>`;
    if (c.default) return pick(whenOptions(D, gid, f.id));
    if (!c.var) return pick(option('', '고르세요', true));
    const type = v ? v.type : typeof c.value === 'boolean' ? 'boolean' : typeof c.value === 'number' ? 'number' : 'text';
    if (type === 'number' || (type === 'text' && !(v && v.items)))
      return `<div class="flow-cond"><input class="input${type === 'number' ? ' num' : ''}"${type === 'number' ? ' type="number" step="any" inputmode="decimal"' : ''} data-f="${h(key)}.val" value="${h(c.value ?? '')}" aria-label="기준 값" placeholder="${type === 'number' ? '숫자' : '글'}">${v && v.unit ? `<span>${h(v.unit)}</span>` : ''}<select class="select" data-f="${h(key)}.op" aria-label="비교 방법">${(type === 'number' ? OPS : OPS.slice(0, 2)).map(([o, l]) => option(o, l.trim(), o === (c.op || '=='))).join('')}${other}</select></div>`;
    return pick((c.value === undefined ? option('', '고르세요', true) : '') + whenOptions(D, gid, f.id));
  }
  // 고르기 · 예/아니요 값의 「…일 때」. 값은 서버가 준 꼴 그대로 JSON 글로 싣는다(참/거짓을 글로 바꾸지 않는다)
  function whenOptions(D, gid, fid) {
    const c = D.mapping.flows[fid] || {}, v = availAt(D, gid).find(x => x.value === (c.var || forkVars(D, gid)[0])), kept = c.value !== undefined ? option('keep', `${condText(D, gid, { id: fid })}일 때`, true) : '';
    if (!v) return kept;
    if (v.type === 'number' || (v.type === 'text' && !v.items)) return option('cond', '값으로 정하기', false);
    const choices = v.type === 'boolean' ? [{ value: true, label: '예' }, { value: false, label: '아니요' }] : v.items || [], on = x => !c.default && c.value === x.value && (c.op || '==') === '==';
    return (choices.some(on) ? '' : kept) + choices.map(x => option(JSON.stringify(x.value), `${quote(x.label)}일 때`, on(x))).join('');
  }
  function forkForm(D, r) {
    const outs = outsOf(D, r.id), vars = forkVars(D, r.id), split = vars.length > 1 || D.aside['split|' + r.id], drawn = nodeOf(D, r.id).default;
    const roads = outs.map(f => { const c = D.mapping.flows[f.id] || {}, own = f.name && !/[=<>!'"]/.test(f.name) ? f.name : '';
      return `<div class="flow-road field" data-road="${h(f.id)}"><div class="flow-road-when">${split && !c.default ? varSelect(D, r.id, `flow.${f.id}.var`, c.var, '무엇에 따라') : ''}${condControl(D, r.id, f)}</div>${icon('arrow-right', 'ic-sm')}<div class="flow-road-to"><b>${h(nameOf(D, f.target))}</b>${own || drawn === f.id ? `<small>${h([own ? `그림의 글 ${quote(own)}` : '', drawn === f.id ? '그림에서 빗금 그은 길' : ''].filter(Boolean).join(' · '))}</small>` : ''}</div>${errSlot('flow.' + f.id)}</div>`; }).join('');
    return (split ? '' : ask('무엇에 따라 갈리나요?', varSelect(D, r.id, 'fork.var', vars[0], '무엇에 따라 갈리나요?'), { hint: availAt(D, r.id).some(v => v.pick_branch) ? '' : '앞 단계를 먼저 정하면 고를 값이 나옵니다.' })) +
      ask('어디로 가나요?', `<div class="flow-roads">${roads}</div>`, { err: 'condition', hint: vars.length || split ? '길마다 언제 그리로 가는지 고릅니다.' : '위에서 값을 고르면 길마다 언제 갈지 정합니다.' }) +
      (outs.length > 2 || split ? `<p><button type="button" class="btn" data-variant="link" data-fork-split>${split ? '값 하나로 갈리게 하기' : '길마다 다른 값으로 정하기'}</button></p>` : '');
  }

  // 앞 단계가 먼저 내야 하는 값이 아직 없으면 고를 수 없다. 앞에 아직 정하지 않은 단계가 있으면 그 단계가 낼 수도 있으니 막지 않고 알리기만 한다
  function beforeOf(D, id) {
    const p = D.view.parsed, seen = new Set(), todo = [id];
    while (todo.length) { const x = todo.pop(); p.flows.filter(f => f.target === x).forEach(f => { if (!seen.has(f.source)) { seen.add(f.source); todo.push(f.source); } }); const b = p.boundaries.find(y => y.id === x); if (b && !seen.has(b.attached_to)) { seen.add(b.attached_to); todo.push(b.attached_to); } }
    return seen;
  }
  function kindCard(D, id, p, chosen) {
    const have = new Set(availAt(D, id).map(v => v.value)), lacks = p.needs && !p.needs.values.every(v => have.has(v)), open = lacks && D.view.parsed.tasks.some(t => t.id !== id && beforeOf(D, id).has(t.id) && !taskMap(D, t.id).part);
    return card({ name: 'flowPart', value: p.key, f: 'part.' + p.key, title: p.title, desc: lacks && open ? `${p.desc} ${p.needs.text}.` : p.desc, on: p.key === chosen, off: lacks && !open && p.key !== chosen ? `${p.needs.text}.` : '' });
  }
  function taskForm(D, r) {
    const id = r.id, t = taskMap(D, id), p = partOf(t.part), shape = shapeKind(D, id), who = S.whoKind && S.whoKind.id === id ? S.whoKind.kind : p ? p.kind : shape;
    const side = (S.cat.choices.who.find(w => w.kind === who) || {})[(D.mapping.start || {}).kind === 'human' ? 'human' : 'alert'] || { first: [], more: [] };
    // 정한 단계는 고른 종류 하나만 보이고 그 아래 물음이 바로 이어진다. [다른 것으로 바꾸기]를 누르면 종류를 다시 고른다
    if (p && !S.kindsOpen) return ask('이 단계에서 무엇을 하나요?', kindCard(D, id, p, t.part) + '<p><button type="button" class="btn" data-variant="link" data-kinds-open>다른 것으로 바꾸기</button></p>', { err: 'part' }) + partForm(D, id, t, p);
    const askWho = !shape || S.whoOpen || (p && p.kind !== shape) ? ask('누가 하나요?', `<div class="seg flow-who-seg" role="radiogroup" aria-label="누가 하나요?">${S.cat.choices.who.map(w => `<button type="button" role="radio" aria-checked="${w.kind === who}" aria-pressed="${w.kind === who}" data-f="who.${w.kind}" data-who="${w.kind}">${h(w.label)}</button>`).join('')}</div>`) : '';
    if (!who) return askWho;
    const first = side.first.map(partOf).filter(Boolean), more = side.more.map(partOf).filter(Boolean), picked = p && p.kind === who && more.includes(p) ? [p] : [], rest = more.filter(x => !picked.includes(x));
    const kinds = ask('이 단계에서 무엇을 하나요?', `<div role="radiogroup" aria-label="이 단계에서 무엇을 하나요?">${[...picked, ...first].map(x => kindCard(D, id, x, t.part)).join('')}</div>` +
      `<details class="fold flow-more" data-plain${S.moreOpen ? ' open' : ''}><summary>다른 종류 보기<span class="muted num">${rest.length}</span></summary><div class="fold-body">${rest.map(x => kindCard(D, id, x, t.part)).join('')}${!askWho ? '<p><button type="button" class="btn" data-variant="link" data-who-open>누가 하는지 바꾸기</button></p>' : ''}</div></details>`, { err: 'part' });
    return askWho + kinds + (p && p.kind === who ? partForm(D, id, t, p) : '');
  }
  function partForm(D, id, t, p) {
    let out = '';
    if (p.kind === 'human') out += roleAsk(D, id, t, p);
    if (p.kind === 'agent') out += ask('누가 맡나요?', `<select class="select" data-f="agent" aria-label="맡을 AI 에이전트"><option value="">고르세요</option>${S.cat.agents.map(a => option(a.id, a.name, a.id === t.agent)).join('')}</select>${agentGoal(t.agent)}`, { err: 'agent' });
    if (p.key === 'human') out += ask('무엇을 적게 하나요?', listRows(D, 'fields', id) + errSlot('fields'), { hint: '칸마다 화면에 보일 이름과 종류를 정합니다.' }) + seesAsk(D, id, t, '담당자에게 무엇을 보여 주나요?');
    if (p.key === 'agent') out += ask('무엇을 시키나요?', `<textarea class="textarea" rows="4" data-f="instruction" aria-label="지시문" placeholder="예: 점검 결과를 보고 이상이 있는지 판단하고, 까닭을 두 문장으로 쓴다">${h(t.instruction || '')}</textarea>`, { err: 'instruction', hint: '무엇을 조회해 무엇을 낼지 적습니다.' }) +
      ask('무엇을 내나요?', listRows(D, 'outputs', id) + errSlot('outputs'), { hint: '여기 적은 이름으로 뒤의 단계와 갈림이 결과를 읽습니다.' }) + seesAsk(D, id, t, '무엇을 받아서 하나요?');
    if ((p.config_fields || []).length) out += `<section class="flow-ask flow-config">${p.config_fields.map(f => configField(D, id, t, f)).join('')}</section>`;
    if (p.key === 'task:decide') { const own = t.instruction, basic = (p.contract || {}).instruction || '';
      out += UI.fold(`지시문 고치기<span class="muted">${own ? '고침' : ''}</span>`, field({ label: '지시문', input: `<textarea rows="5" data-f="instruction">${h(own ?? basic)}</textarea>`, hint: '비우면 처음 지시문으로 돌아갑니다.', err: 'instruction' }), { open: !!own }); }
    return out + valuesFold();
  }
  const agentGoal = id => { const a = S.cat.agents.find(x => x.id === id); return a && a.goal ? `<p class="muted">${h(UI.words(a.goal))}</p>` : ''; };
  function roleAsk(D, id, t, p) {
    const got = (D.view.check.steps || {})[id] || {}, lane = D.view.parsed.lanes.find(l => l.id === nodeOf(D, id).lane), laneRole = lane && D.mapping.lanes[lane.id];
    const rest = t.role ? '' : laneRole ? `${laneRole} — 레인 ${quote(lane.name)}` : got.role && got.role_from === 'part' ? `${got.role} — 이 종류의 기본 역할` : '고르세요', roles = S.cat.roles.filter(r => r.human);
    const mates = lane ? D.view.parsed.tasks.filter(x => x.id !== id && x.lane === lane.id && (partOf(taskMap(D, x.id).part) || { kind: shapeKind(D, x.id) }).kind === 'human') : [];
    return ask('누가 맡나요?', `<select class="select" data-f="role" aria-label="맡을 역할"><option value="">${h(rest || (laneRole ? `${laneRole} — 레인 ${quote(lane.name)}` : '고르지 않음'))}</option>${roles.map(r => option(r.name, r.name, r.name === t.role)).join('')}</select>` +
      (t.role && mates.length ? `<p><button type="button" class="btn" data-variant="link" data-lane-all="${h(lane.id)}">레인 ${quote(h(lane.name))}의 사람 단계 ${mates.length + 1}개를 모두 ${h(t.role)}${josa(t.role, '으로/로')}</button></p>` : ''), { err: 'role' });
  }
  // 받을 값: 앞 단계가 낸 값에서 고른다(이름을 쉼표로 적지 않는다)
  function seesAsk(D, id, t, title) {
    const vals = availAt(D, id), picked = t.inputs || [], lost = picked.filter(x => !vals.some(v => v.value === x));
    if (!vals.length && !lost.length) return '';
    return ask(title, `<div class="flow-checks">${vals.map(v => `<label class="pane-opt"><input type="checkbox" class="input" data-f="see.${h(v.value)}"${picked.includes(v.value) ? ' checked' : ''}><span>${h(v.label)}<small>${h(v.from_name || '시작')}에서</small></span></label>`).join('')}${lost.map(x => `<label class="pane-opt"><input type="checkbox" class="input" data-f="see.${h(x)}" checked><span>${h(x)}<small>앞 단계가 내지 않는 값입니다. 빼세요</small></span></label>`).join('')}</div>`, { err: 'inputs' });
  }
  const outText = outs => outs.map(v => `${h(v.label)} <code class="inline">${h(v.value)}</code>`).join('<br>');
  const valuesFold = () => UI.fold('주고받는 값', '', { cls: 'flow-values' });      // 속은 paintAnswer 가 채운다 — 막 고른 종류가 내는 값의 이름은 답이 와야 안다
  function valuesHtml(D, id) {
    const p = partOf(taskMap(D, id).part); if (!p) return '';
    const label = v => { for (const list of Object.values(D.view.check.available || {})) { const x = list.find(y => y.value === v && y.label); if (x) return x.label; } return hydWords.fieldName(v) || v; };
    const own = p.key === 'human' ? (taskMap(D, id).fields || []) : p.key === 'agent' ? (taskMap(D, id).outputs || []) : null;
    const outs = (own ? own.filter(f => f.key).map(f => ({ value: f.key, label: f.text || f.key })) : (p.outputs || []).map(v => ({ value: v, label: label(v) })));
    const ins = (own ? taskMap(D, id).inputs || [] : p.inputs || []).map(v => ({ value: v, label: label(v) }));
    return ins.length || outs.length ? `<dl class="kv"><dt>받는 값</dt><dd>${ins.length ? outText(ins) : '없음'}</dd><dt>내는 값</dt><dd>${outs.length ? outText(outs) : '없음'}</dd></dl>` : '';
  }

  // ---- 칸 목록(시작할 때 적을 칸 · 담당자가 적을 칸 · AI가 낼 값 · 내 시스템의 경보)
  const TYPES = [['text', '글'], ['textarea', '긴 글'], ['number', '숫자'], ['integer', '정수'], ['boolean', '예 / 아니요'], ['select', '고르기'], ['object', '묶음(JSON)'], ['array', '목록(JSON)']];
  function listOf(D, kind, id) {
    if (kind === 'start') return D.mapping.start.fields = D.mapping.start.fields || [];
    if (kind === 'declared') return D.mapping.start.declared = D.mapping.start.declared || [];
    const t = D.mapping.tasks[id]; return t[kind] = t[kind] || [];
  }
  function listRows(D, kind, id) {
    const rows = kind === 'start' ? D.mapping.start.fields || [] : kind === 'declared' ? D.mapping.start.declared || [] : taskMap(D, id)[kind] || [], at = `${kind}.`;
    const slot = kind === 'start' ? 'start.fields' : kind === 'declared' ? 'start.declared' : kind;
    const del = i => `<button type="button" class="btn" data-variant="ghost" data-size="icon-sm" data-list-del="${kind}.${i}" aria-label="이 줄 빼기" data-tooltip="빼기" data-side="left">${icon('x')}</button>`;
    const html = kind === 'declared' ? rows.map((r, i) => `<div class="flow-item field"><div class="flow-item-line"><input class="input" data-f="${at}${i}.name" value="${h(r.name)}" placeholder="경보 이름 (예: 공기 누설 의심)" aria-label="경보 이름"><input class="input mono" data-f="${at}${i}.pattern" value="${h(r.pattern)}" placeholder="코드 (예: APU_AIR_LEAK)" aria-label="경보 코드" spellcheck="false">${del(i)}</div>${errSlot(`${slot}.${i}`)}</div>`).join('')
      : rows.map((r, i) => `<div class="flow-item field"><div class="flow-item-line"><input class="input" data-f="${at}${i}.text" value="${h(r.text && r.text !== r.key ? r.text : '')}" placeholder="칸 이름 (예: 점검 결과)" aria-label="칸 이름"><select class="select" data-f="${at}${i}.type" aria-label="칸 종류">${TYPES.map(([k, l]) => option(k, l, k === (r.type || 'text'))).join('')}</select>${del(i)}</div>` +
          `<div class="flow-item-line" data-sub>${r.type === 'select' ? `<input class="input" data-f="${at}${i}.items" value="${h((r.items || []).join(', '))}" placeholder="고를 값 (쉼표로 나눕니다. 예: 이상 있음, 이상 없음)" aria-label="고를 값">` : ''}<input class="input mono" data-f="${at}${i}.key" value="${h(r.key || '')}" placeholder="값 이름 (영문)" aria-label="값 이름(영문)" spellcheck="false"></div>${errSlot(`${slot}.${i}`)}</div>`).join('');
    return `<div class="flow-items">${html}<button type="button" class="btn" data-variant="outline" data-size="sm" data-list-add="${kind}">${icon('plus')}${kind === 'declared' ? '경보 더하기' : '칸 더하기'}</button></div>`;
  }

  // ---- 시스템 단계의 설정 칸(서버 catalog 의 config_fields)
  function configField(D, id, t, f) {
    const cfg = t.config || {}, v = cfg[f.key], at = 'cfg.' + f.key, broken = D.raw[`${id}|${f.key}`], usable = insertChips(D, id, at) && availAt(D, id).find(x => !['object', 'array'].includes(x.type));
    // 비워 두면 무엇이 가는가: 시계가 울려 가는 보고는 서버가 누가 무엇을 얼마나 기다리는지로 만든 글(check.reports)을, 그 밖에는 그 칸의 설명(f.empty)을 보인다
    const auto = ((D.view.check.reports || {})[id] || {})[f.key], sent = auto ? auto.replace('{asset}', 'HYD-01') : '';
    const empty = sent ? `비워 두면 「${sent}」${josa(sent, '으로/로')} 보냅니다.` : f.empty, ghost = sent ? '' : f.placeholder;
    // 도움말의 보기 {값}은 이 단계에서 정말 쓸 수 있는 값으로 보인다
    const wrap = (input, more = '') => field({ label: f.label, input, hint: [more && usable ? (f.hint || '').replace(/\{\w+\}/, `{${usable.value}}`) : f.hint, empty].filter(Boolean).join(' '), err: at, required: f.required }) + more;
    if (f.kind === 'outcome') { const o = (S.cat.outcomes || []).find(x => x.value === v); return field({ label: f.label, input: `<select data-f="${h(at)}"><option value="">고르세요</option>${(S.cat.outcomes || []).map(x => option(x.value, x.value, x.value === v)).join('')}</select>`, hint: o ? o.desc : f.hint, err: at, required: true }); }
    if (f.kind === 'yesno') return wrap(`<select data-f="${h(at)}"><option value="">고르세요</option>${(f.choices || [{ value: true, label: '예' }, { value: false, label: '아니요' }]).map(x => option(String(x.value), x.label, v === x.value)).join('')}</select>`);
    if (f.kind === 'duration') return `<div role="group" class="field"><label>${h(f.label)}${f.required ? ' <span aria-hidden="true">*</span>' : ''}</label>${span(D, at, v)}${f.hint ? `<p class="field-hint">${h(f.hint)}</p>` : ''}${errSlot(at)}</div>`;
    if (f.kind === 'long') return wrap(`<textarea rows="3" data-f="${h(at)}"${ghost ? ` placeholder="${h(ghost)}"` : ''}>${h(v ?? '')}</textarea>`, f.key === 'summary' ? insertHelp(at) : '');
    if (f.kind === 'json') return wrap(`<textarea rows="4" spellcheck="false" class="textarea mono" data-f="${h(at)}">${h(broken ? broken.text : v === undefined ? '' : JSON.stringify(v, null, 2))}</textarea>`);
    if (f.kind === 'value') { const list = `dl-${id}-${f.key}`.replace(/[^\w-]/g, '_'); return wrap(`<input data-f="${h(at)}" list="${list}" value="${h(v ?? '')}" placeholder="${h(f.placeholder || '값 이름')}" spellcheck="false">`, `<datalist id="${list}">${availAt(D, id).map(x => `<option value="${h(x.value)}">${h(x.label)}</option>`).join('')}</datalist>`); }
    if (f.kind === 'notify') return notifyField(D, f, v || [], at, id);
    if (f.kind === 'mail') return mailField(D, f, v || {}, at, id);
    if (f.kind === 'criteria') return criteriaField(f, v || {}, at);
    return wrap(`<input data-f="${h(at)}" value="${h(v ?? '')}"${ghost ? ` placeholder="${h(ghost)}"` : ''}>`);
  }
  // 보고 · 메일의 내용에 앞 단계의 값을 넣는 길: 값 이름을 외워 적지 않게, 누르면 {값 이름}이 커서 자리에 들어간다. 그 단계의 글에 먼저 들어갈 것(texts — 승인한 부품 번호 · 수량, 정비 요청의 {work_order.said.plan})이 맨 앞이다
  const insertHelp = at => `<div class="flow-insert" data-inserts="${h(at)}"></div>`;
  function insertChips(D, id, at) {
    const first = (D.view.check.texts || {})[id] || [], vals = [...first, ...availAt(D, id).filter(v => v.pick_text && !first.some(x => x.value === v.value))]; if (!vals.length) return '';      // 받는 사람이 읽는 글이라 시스템끼리 쓰는 ID(cause:…)는 권하지 않는다(서버 flow_words.ID_VALUES)
    return `<span class="muted">넣을 값</span>${vals.slice(0, 8).map(v => `<button type="button" class="chip" data-insert="${h(v.value)}" data-into="${h(at)}">${h(v.label)}</button>`).join('')}`;
  }
  function noticeWhen(D, id, at, when) {
    const c = readWhen(when); if (!c) return `<input class="input mono" data-f="${h(at)}.when" value="${h(when.trim())}" aria-label="조건" spellcheck="false">`;
    const v = availAt(D, id).find(x => x.value === c.var), type = v ? v.type : typeof c.value === 'number' ? 'number' : 'text', choices = type === 'boolean' ? [{ value: true, label: '예' }, { value: false, label: '아니요' }] : (v && v.items) || null;
    const ops = type === 'number' ? OPS : OPS.slice(0, 2);
    return `<div class="flow-notice-when">${varSelect(D, id, at + '.var', c.var, '무엇에 따라 알리나')}${!c.var ? '' : choices ? `<select class="select" data-f="${h(at)}.pick" aria-label="기준 값">${option('', '고르세요', c.value === undefined)}${choices.map(x => option(JSON.stringify(x.value), x.label, c.value === x.value)).join('')}</select>`
      : `<span class="flow-notice-val"><input class="input${type === 'number' ? ' num' : ''}"${type === 'number' ? ' type="number" step="any" inputmode="decimal"' : ''} data-f="${h(at)}.val" value="${h(c.value ?? '')}" aria-label="기준 값" placeholder="${type === 'number' ? '숫자' : '글'}">${v && v.unit ? `<span>${h(v.unit)}</span>` : ''}</span>`}${!c.var ? '' : `<select class="select" data-f="${h(at)}.op" aria-label="비교 방법">${ops.map(([k, t]) => option(k, t, k === c.op)).join('')}</select>`}</div>`;
  }
  function notifyField(D, f, rows, at, id) {
    return `<div role="group" class="field"><label>${h(f.label)}</label><div class="flow-items">${rows.map((r, i) => { const always = !r.when || r.when === 'True';
      return `<div class="flow-item"><div class="flow-item-line"><select class="select" data-f="${h(at)}.${i}.role" aria-label="알릴 역할"><option value="">역할을 고르세요</option>${S.cat.notify_roles.map(x => option(x.id, x.name, x.id === r.role)).join('')}</select><select class="select" data-f="${h(at)}.${i}.mode" aria-label="언제 알리나">${option('always', '늘 알림', always)}${option('when', '조건이 맞으면', !always)}</select><button type="button" class="btn" data-variant="ghost" data-size="icon-sm" data-cfg-del="${h(f.key)}.${i}" aria-label="이 줄 빼기">${icon('x')}</button></div>${always ? '' : `<div class="flow-item-line" data-sub>${noticeWhen(D, id, `${at}.${i}`, r.when)}</div>`}</div>`; }).join('')}
      <button type="button" class="btn" data-variant="outline" data-size="sm" data-cfg-add="${h(f.key)}">${icon('plus')}역할 더하기</button></div>${f.hint ? `<p class="field-hint">${h(f.hint)}</p>` : ''}${errSlot(at)}</div>`;
  }
  const mailSaid = v => (Object.keys(v).length ? v.to || '받는 사람을 적으세요' : '보내지 않음');      // 접은 줄의 말 — 칸에 적는 대로 바뀐다(setConfig)
  function mailField(D, f, v, at, id) {
    if (v.arguments || v.server || v.tool) return field({ label: f.label, input: `<textarea rows="4" class="textarea mono" data-f="${h(at)}" spellcheck="false">${h(JSON.stringify(v, null, 2))}</textarea>`, hint: f.hint, err: at });
    const on = Object.keys(v).length > 0;
    return UI.fold(`${h(f.label)}<span class="muted">${h(mailSaid(v))}</span>`, `${f.hint ? `<p class="muted">${h(f.hint)}</p>` : ''}${[['to', '받는 사람', 'input'], ['cc', '참조', 'input'], ['subject', '제목', 'input'], ['body', '내용', 'textarea']].map(([k, label, el]) => field({ label, input: el === 'input' ? `<input data-f="${h(at)}.${k}" value="${h(v[k] ?? '')}">` : `<textarea rows="3" data-f="${h(at)}.${k}">${h(v[k] ?? '')}</textarea>` })).join('')}${insertHelp(`${at}.body`)}${errSlot(at)}`, { open: on, cls: 'flow-mail' });
  }
  const CMP = [['<', '보다 작아야 함'], ['<=', '이하여야 함'], ['>', '보다 커야 함'], ['>=', '이상이어야 함']];
  function criteriaField(f, v, at) {
    const rows = Object.entries(v), tags = f.choices || [], label = k => tags.find(x => x.value === k) || { label: k, unit: '' };
    return `<div role="group" class="field"><label>${h(f.label)}${f.required ? ' <span aria-hidden="true">*</span>' : ''}</label><div class="flow-items">${rows.map(([k, c]) => `<div class="flow-item-line"><select class="select" data-f="${h(at)}.${h(k)}.tag" aria-label="잴 값">${[...tags.filter(x => x.value === k || !v[x.value]), ...(tags.some(x => x.value === k) ? [] : [{ value: k, label: k }])].map(x => option(x.value, x.label, x.value === k)).join('')}</select><span class="flow-unit"><input class="input num" type="number" step="any" data-f="${h(at)}.${h(k)}.n" value="${h((c || [])[1] ?? '')}" aria-label="${h(label(k).label)} 기준">${h(label(k).unit || '')}</span><select class="select" data-f="${h(at)}.${h(k)}.op" aria-label="비교">${CMP.map(([o, l]) => option(o, l, o === (c || [])[0])).join('')}</select><button type="button" class="btn" data-variant="ghost" data-size="icon-sm" data-cfg-del="${h(f.key)}.${h(k)}" aria-label="이 줄 빼기">${icon('x')}</button></div>`).join('')}
      ${tags.some(x => !v[x.value]) ? `<button type="button" class="btn" data-variant="outline" data-size="sm" data-cfg-add="${h(f.key)}">${icon('plus')}기준 더하기</button>` : ''}</div>${f.hint ? `<p class="field-hint">${h(f.hint)}</p>` : ''}${errSlot(at)}</div>`;
  }

  // ---- 읽기만 하는 단계(기본 제공 흐름)
  // 알리는 조건 한 줄을 사람의 말로: 「승인한 금액 300만 원보다 클 때」
  function noticeText(D, id, when) { if (!when || when === 'True') return ''; const c = readWhen(when), v = c && availAt(D, id).find(x => x.value === c.var), t = v ? condWords(v, c) : ''; return ` <span class="muted">${h(t ? `${v.label} ${t}${c.op === '==' ? '일 때' : ''}` : when)}</span>`; }
  function readOnly(D, r) {
    const kv = rows => { const x = rows.filter(([, v]) => v); return x.length ? `<dl class="kv">${x.map(([k, v]) => `<dt>${h(k)}</dt><dd>${v}</dd>`).join('')}</dl>` : ''; }, m = D.mapping;
    if (r.kind === 'start') { const st = m.start || {}; return kv([['시작', st.kind === 'alert' ? '경보가 나면' : '사람이 직접'], ['경보', (st.patterns || []).map(patternName).map(h).join('<br>')], ['적을 칸', (st.fields || []).map(f => h(f.text || f.key)).join('<br>')]]); }
    if (r.kind === 'boundary') return kv([['기다리는 시간', h(spanText(m.timers[r.id] || nodeOf(D, r.id).timer))], ['시간이 지나면', h(outsOf(D, r.id)[0] ? nameOf(D, outsOf(D, r.id)[0].target) : '')], ['기다리던 단계', nodeOf(D, r.id).interrupting ? '거기서 끝냅니다' : '계속 기다립니다']]);
    if (r.kind === 'gateway') { const v = availAt(D, r.id).find(x => x.value === forkVars(D, r.id)[0]); return kv([['갈리는 값', v ? h(`${v.label} — ${v.from_name || '시작'}`) : '']]) + `<div class="table-container"><table class="table"><thead><tr><th>언제</th><th>어디로</th></tr></thead><tbody>${outsOf(D, r.id).map(f => `<tr><td>${h(condText(D, r.id, f))}</td><td>${h(nameOf(D, f.target))}</td></tr>`).join('')}</tbody></table></div>`; }
    const t = taskMap(D, r.id), p = r.part, cfg = t.config || {};
    const show = f => { const v = cfg[f.key]; if (v == null || v === '') return ''; if (f.kind === 'duration') return h(spanText(v)); if (f.kind === 'yesno') return h(((f.choices || []).find(x => x.value === v) || {}).label || (v ? '예' : '아니요'));
      if (f.kind === 'notify') return v.map(x => h((S.cat.notify_roles.find(y => y.id === x.role) || {}).name || x.role) + noticeText(D, r.id, x.when)).join('<br>');
      if (f.kind === 'mail') return [v.to && `받는 사람 ${h(v.to)}`, v.subject && `제목 ${h(v.subject)}`, v.body && `내용 ${h(v.body)}`].filter(Boolean).join('<br>'); return typeof v === 'object' ? `<code class="inline">${h(JSON.stringify(v))}</code>` : h(v); };
    if (!p) return UI.empty('이 단계의 종류를 읽지 못했습니다', '', 'compact');
    return kv([['맡는 쪽', h(whoText(D, r.id))], ['하는 일', `${h(p.title)}<p class="muted">${h(p.desc)}</p>`], ...(p.config_fields || []).map(f => [f.label, show(f)])]) +
      (p.kind === 'agent' ? UI.fold('지시문', `<p>${h(t.instruction || (p.contract || {}).instruction || '')}</p>`) : '') + valuesFold();
  }

  // ---------------------------------------------------------------- 고친 것을 단계 설정에 담는다
  // 칸의 자리(data-f)가 어디를 고치는지 말한다. 돌려주는 값이 true 면 물을 것이 달라진 것이라 옆 판을 다시 그린다
  const usedKeys = D => new Set([...((D.mapping.start || {}).fields || []), ...Object.values(D.mapping.tasks).flatMap(t => [...(t.fields || []), ...(t.outputs || [])])].map(f => f.key).filter(Boolean));
  function newKey(D, kind) { const used = usedKeys(D), stem = { start: 'start', fields: 'answer', outputs: 'result' }[kind]; let n = 1; while (used.has(`${stem}_${n}`)) n += 1; return `${stem}_${n}`; }
  function setKind(D, kind) {
    const st = D.mapping.start || {}; if (st.kind === kind) return false;
    D.aside.start = Object.assign({}, D.aside.start, st.kind ? { [st.kind]: st } : {});
    D.mapping.start = D.aside.start[kind] || (kind === 'alert' ? { kind, patterns: [] } : { kind, fields: [] }); return true;
  }
  function setPart(D, id, key) {
    const old = D.mapping.tasks[id]; if (old && old.part === key) return false;
    const was = D.aside[id] = Object.assign({}, D.aside[id]); if (old && old.part) was[old.part] = old;      // 다른 종류로 바꿔도 앞서 정한 것을 들고 있다가 돌아오면 되살린다
    D.mapping.tasks[id] = was[key] || { part: key }; S.whoKind = null; S.tried.delete(id);
    const need = (partOf(key) || {}).start_fields, st = D.mapping.start || {};
    if (need && st.kind === 'human') {
      const lack = need.filter(f => !(st.fields || []).some(x => x.key === f.key));
      if (lack.length) { st.fields = [...(st.fields || []), ...lack.map(({ key, text, type }) => ({ key, text, type }))]; UI.toast(`이 단계가 읽을 칸 ${lack.length}개를 「언제 시작하나」에 더했습니다: ${lack.map(f => f.text.replace(/ \(.*\)$/, '')).join(' · ')}`, { tone: 'ok', timeout: 8000 }); }
    }
    return true;
  }
  function setRoad(D, gid, fid, act, el) {
    const F = D.mapping.flows, c = F[fid] || {}, other = Object.keys(F).find(k => k !== fid && F[k].default && outsOf(D, gid).some(f => f.id === k)), name = c.var || forkVars(D, gid)[0];
    if (act === 'var') { F[fid] = el.value ? { var: el.value, op: '==' } : undefined; if (!el.value) delete F[fid]; return true; }
    if (act === 'val') { const v = availAt(D, gid).find(x => x.value === c.var), num = v && v.type === 'number', raw = el.value.trim(); if (raw === '' || (num && !isFinite(Number(raw)))) delete c.value; else c.value = num ? Number(raw) : raw; F[fid] = c; return false; }
    const when = el.value;
    if (when === 'else') { if (other) { if (name) F[other] = { var: name, op: '==' }; else delete F[other]; } F[fid] = { default: true }; return true; }
    if (act === 'op') { c.op = when; F[fid] = c; return false; }
    if (when === 'cond') { const v = availAt(D, gid).find(x => x.value === name); F[fid] = { var: name, op: v && v.type === 'number' ? '>' : '==' }; return true; }
    if (when === '' || when === 'keep') return false;
    F[fid] = { var: name, op: '==', value: JSON.parse(when) }; return true;
  }
  function setConfig(D, id, path, el) {
    const t = D.mapping.tasks[id], f = (partOf(t.part).config_fields || []).find(x => path === x.key || path.startsWith(x.key + '.')), rest = path.slice(f.key.length + 1), cfg = t.config = t.config || {}, rawKey = `${id}|${f.key}`;
    const put = v => { if (v === undefined || v === '' || v === null) delete cfg[f.key]; else cfg[f.key] = v; if (!Object.keys(cfg).length) delete t.config; };
    if (f.kind === 'notify') { const [i, k] = rest.split('.'), rows = cfg[f.key] = cfg[f.key] || [], row = rows[+i]; if (!row) return false; if (k === 'mode') { row.when = el.value === 'always' ? 'True' : ' '; return true; } 
      if (k === 'when') { row.when = el.value.trim() || ' '; return false; }
      if (k === 'role') { row.role = el.value; return false; }
      const c = readWhen(row.when), v = availAt(D, id).find(x => x.value === (k === 'var' ? el.value : c.var));      // 조건 한 줄: 값을 바꾸면 기준은 다시 정한다
      if (k === 'var') { row.when = writeWhen({ var: el.value, op: '==' }); return true; }
      if (k === 'op') c.op = el.value; else if (k === 'pick') c.value = el.value === '' ? undefined : JSON.parse(el.value); else c.value = el.value.trim() === '' ? undefined : v && v.type === 'number' ? Number(el.value) : el.value.trim();
      row.when = writeWhen(c); return false; }
    if (f.kind === 'criteria') { const at = rest.lastIndexOf('.'), key = rest.slice(0, at), k = rest.slice(at + 1), now = cfg[f.key] = cfg[f.key] || {}, c = now[key] || ['<', null]; if (k === 'tag') { cfg[f.key] = Object.fromEntries(Object.entries(now).map(([a, b]) => [a === key ? el.value : a, b])); return true; } if (k === 'op') c[0] = el.value; else c[1] = el.value.trim() === '' ? null : Number(el.value); now[key] = c; return false; }
    if (f.kind === 'mail' && rest) { const m = cfg[f.key] = cfg[f.key] || {}; if (el.value.trim()) m[rest] = el.value; else delete m[rest]; if (!Object.keys(m).length) put(undefined); el.closest('.flow-mail').querySelector('summary > .muted').textContent = mailSaid(m); return false; }
    if (f.kind === 'duration') { put(readSpan(D, 'cfg.' + f.key, el)); return false; }
    if (f.kind === 'yesno') { put(el.value === '' ? undefined : el.value === 'true'); return false; }
    if (f.kind === 'json' || (f.kind === 'mail' && !rest)) {      // 쓰다 만 묶음은 그 글을 이 창에 두고 까닭을 그 칸에서 말한다 — 다른 단계의 설정은 그대로 저장된다
      delete D.raw[rawKey]; if (el.value.trim() === '') { put(undefined); return false; }
      try { put(hydDefinitions.readObject(el.value, f.label)); } catch (e) { D.raw[rawKey] = { text: el.value, why: e.message }; }
      return false;
    }
    put(f.kind === 'text' || f.kind === 'long' ? el.value : el.value.trim()); return f.kind === 'outcome';
  }
  function apply(D, el, done) {
    const f = el.dataset.f, id = S.step, m = D.mapping;      // 갈림의 길은 data-road(선 id)에서 읽는다 — 선 id 에 점이 들어 있을 수 있다
    if (f === 'name') { m.name = el.value.trim(); return false; }
    let x;
    if ((x = /^start\.kind\.(\w+)$/.exec(f))) return setKind(D, x[1]);
    if (f.startsWith('pattern.')) { const p = f.slice(8), st = m.start; st.patterns = (st.patterns || []).filter(y => y !== p); if (el.checked) st.patterns.push(p); return false; }
    if ((x = /^(start|declared|fields|outputs)\.(\d+)\.(\w+)$/.exec(f))) {
      const row = listOf(D, x[1], id)[+x[2]], k = x[3]; if (!row) return false;
      if (k === 'items') row.items = el.value.split(',').map(s => s.trim()).filter(Boolean);
      else if (k === 'type') { row.type = el.value; if (el.value !== 'select') delete row.items; if (row.text && !row.key) row.key = newKey(D, x[1]); return true; }
      else if (k === 'text' && x[1] !== 'declared') { row.text = el.value.trim(); if (done && row.text && !row.key) el.closest('.flow-item').querySelector('[data-f$=".key"]').value = row.key = newKey(D, x[1]); }      // 판을 다시 그리지 않는다 — 이름을 적고 바로 누른 단추([칸 더하기] · [다음])가 바뀌면 그 누름이 먹지 않는다
      else row[k] = el.value.trim();
      return false;
    }
    if (f === 'timer.n' || f === 'timer.u') { const iso = readSpan(D, 'timer', el); if (iso) m.timers[id] = iso; else delete m.timers[id]; return false; }
    if (f === 'fork.var') { outsOf(D, id).forEach(o => { const c = m.flows[o.id] || {}; if (c.default) return; if (el.value) m.flows[o.id] = { var: el.value, op: '==' }; else delete m.flows[o.id]; }); return true; }
    if (f.startsWith('flow.')) return setRoad(D, id, el.closest('[data-road]').dataset.road, f.slice(f.lastIndexOf('.') + 1), el);
    if (f.startsWith('part.')) { S.kindsOpen = !S.byPointer; return setPart(D, id, f.slice(5)); }      // 누르면 고른 것만 남고, 화살표 키로 고르는 중이면 목록을 둔다
    const t = m.tasks[id]; if (!t) return false;
    if (f === 'role') { if (el.value) t.role = el.value; else delete t.role; return true; }
    if (f === 'agent') { if (el.value) t.agent = el.value; else delete t.agent; return true; }
    if (f === 'instruction') { const basic = ((partOf(t.part) || {}).contract || {}).instruction || ''; if (!el.value.trim() || (t.part === 'task:decide' && el.value.trim() === basic.trim())) delete t.instruction; else t.instruction = el.value; const said = el.closest('.fold')?.querySelector('summary > .muted'); if (said) said.textContent = t.instruction ? '고침' : ''; return false; }
    if (f.startsWith('see.')) { const v = f.slice(4); t.inputs = (t.inputs || []).filter(y => y !== v); if (el.checked) t.inputs.push(v); return false; }
    if (f.startsWith('cfg.')) return setConfig(D, id, f.slice(4), el);
    return false;
  }
  const typed = el => el.matches('textarea, input:not([type="radio"]):not([type="checkbox"])');
  function onInput(e) {      // 글을 치는 동안: 담아 두고, 손을 멈추면 저장한다. 옆 판은 다시 그리지 않는다
    const el = e.target, D = cur(); if (!D || !el.dataset.f || !typed(el)) return;
    apply(D, el, false); edited(D, 700);
  }
  function onChange(e) {      // 고르거나 칸을 떠났을 때: 바로 저장한다
    const el = e.target, D = cur(); if (!D || !el.dataset.f) return;
    if (!typed(el)) S.press = 0;      // 고르기는 고른 순간 누름이 끝났다
    const redraw = apply(D, el, true);
    if (el.dataset.f === 'name') { drawHead(); renderList(); }
    edited(D, 0);
    if (redraw) { const next = e.relatedTarget; drawStep(); if (next && next.dataset && next.dataset.f) $('flowStepBody').querySelector(`[data-f="${CSS.escape(next.dataset.f)}"]`)?.focus(); }
    drawPicture(); drawPlan();
  }
  function onStepClick(e) {
    const D = cur(), b = e.target.closest('button, summary'); if (!D || !b) return;
    const id = S.step, changed = focus => { edited(D, 0); drawStep(); if (focus) $('flowStepBody').querySelector(`[data-f="${CSS.escape(focus)}"]`)?.focus(); };
    if (b.dataset.stepGo) return openStep(b.dataset.stepGo, true);
    if (b.matches('.flow-more > summary')) { S.moreOpen = !b.parentElement.open; return; }
    if (b.dataset.who) { S.whoKind = { id, kind: b.dataset.who }; S.whoOpen = true; return drawStep(); }
    if (b.hasAttribute('data-kinds-open')) { S.kindsOpen = true; drawStep(); $('flowStepBody').querySelector('[data-f^="part."]:checked')?.focus(); return; }
    if (b.hasAttribute('data-who-open')) { S.whoOpen = true; S.moreOpen = false; drawStep(); $('flowStepBody').querySelector('[data-who][aria-checked="true"]')?.focus(); return; }
    if (b.dataset.listAdd) { const k = b.dataset.listAdd, rows = listOf(D, k, id); rows.push(k === 'declared' ? { pattern: '', name: '' } : { key: '', text: '', type: 'text' }); return changed(`${k}.${rows.length - 1}.${k === 'declared' ? 'name' : 'text'}`); }
    if (b.dataset.listDel) { const [k, i] = b.dataset.listDel.split('.'), rows = listOf(D, k, id); rows.splice(+i, 1); if (k === 'declared' && !rows.length) delete D.mapping.start.declared; return changed(); }
    if (b.dataset.cfgAdd) { const t = D.mapping.tasks[id], key = b.dataset.cfgAdd, f = partOf(t.part).config_fields.find(x => x.key === key), cfg = t.config = t.config || {};
      if (f.kind === 'notify') { (cfg[key] = cfg[key] || []).push({ role: '', when: 'True' }); return changed(`cfg.${key}.${cfg[key].length - 1}.role`); }
      const now = cfg[key] = cfg[key] || {}, next = f.choices.find(x => !now[x.value]); now[next.value] = ['<', null]; return changed(`cfg.${key}.${next.value}.n`); }
    if (b.dataset.cfgDel) { const t = D.mapping.tasks[id], at = b.dataset.cfgDel.indexOf('.'), key = b.dataset.cfgDel.slice(0, at), i = b.dataset.cfgDel.slice(at + 1), v = t.config[key]; if (Array.isArray(v)) v.splice(+i, 1); else delete v[i]; if (!Object.keys(v).length) delete t.config[key]; if (!Object.keys(t.config).length) delete t.config; return changed(); }
    if (b.dataset.insert) { const el = $('flowStepBody').querySelector(`textarea[data-f="${CSS.escape(b.dataset.into)}"]`); el.setRangeText(`{${b.dataset.insert}}`, el.selectionStart, el.selectionEnd, 'end'); el.focus(); apply(D, el, true); return edited(D, 0); }
    if (b.dataset.laneAll) { const role = D.mapping.tasks[id].role; D.mapping.lanes[b.dataset.laneAll] = role; D.view.parsed.tasks.filter(x => x.lane === b.dataset.laneAll).forEach(x => { const t = D.mapping.tasks[x.id]; if (t && (partOf(t.part) || {}).kind === 'human') delete t.role; }); return changed('role'); }
    if (b.hasAttribute('data-fork-split')) { const on = forkVars(D, id).length > 1 || D.aside['split|' + id]; if (on) { delete D.aside['split|' + id]; const v = forkVars(D, id)[0]; outsOf(D, id).forEach(o => { const c = D.mapping.flows[o.id]; if (c && !c.default && c.var !== v) D.mapping.flows[o.id] = { var: v, op: '==' }; }); } else D.aside['split|' + id] = true; return changed(); }
  }

  // ---------------------------------------------------------------- 판본 등록 · 배포 뒤 다시 읽기
  // 등록 · 배포 · 내리기 뒤: 목록 · 단계 종류(어느 흐름이 어느 경보를 받는지) · 이 흐름의 상태를 새로 읽는다
  async function reread(id) {
    await Promise.all([readList(), loadCatalog()]); renderList();
    if (S.sel === id) await open(id);
    loadStarts();
  }
  async function doRegister() {
    if (!meId()) { say(failBox('판본을 등록하지 못했습니다', NEED_ME)); return; }
    const D = cur(); if (!D) return;
    try {
      await save(D); if (D.error) throw new Error(D.error);
      const r = await call('POST', `/api/flows/${encodeURIComponent(D.id)}/register`, { mapping: D.mapping, by: meId() });
      const direct = startKind(itemOf(D.id)) === 'direct';
      forgetVersion(D.id);
      await reread(D.id);      // 새 화면을 읽은 뒤에 알린다 — 먼저 알리면 「[판본 배포]를 눌러야」라고 하는데 그 단추가 아직 없다
      say(okBox(`판본 ${r.version}${josa(String(r.version), '을/를')} 등록했습니다`, h(direct ? '사람이 직접 시작하는 흐름이라 배포 없이 바로 쓸 수 있습니다. [처리 건 시작]을 누르세요.' : `아직 경보를 받지 않습니다. [판본 ${r.version} 배포]를 눌러야 다음 경보부터 이 판본으로 처리 건이 열립니다.`)));
      await window.hydDefinitionDeploy.reload(D.id);
    } catch (e) { say(failBox('판본을 등록하지 못했습니다', e.message)); if (D && !D.error) await open(D.id); }
  }
  const forgetVersion = id => { [...S.defCache.keys()].forEach(k => { if (k.startsWith(id + '@')) S.defCache.delete(k); }); };
  // 배포 창(definitionDeploy.js)이 배포 · 되돌리기 · 내리기를 끝냈다: 목록 · 머리 · 판본 접기(refresh)를 새로 읽고, 그 말은 새 화면과 함께 보인다
  async function deployed(id, title, body, refresh) { await Promise.all([reread(id), refresh()]); if (id === S.sel) say(okBox(title, h(body || ''))); }
  window.addEventListener('hyd:deploy-status', () => { if (!S.el || S.importing || !S.list) return; const st = window.hydDefinitionDeploy.status(); if (st) S.starts[st.id] = st.alert_entry ? 'alert' : 'direct'; renderList(); drawHead(); drawSteps(); });

  // ---------------------------------------------------------------- 가져오기
  // S.imp = { redraw(고친 그림을 가져올 흐름 id), file(고른 파일), id(적은 흐름 구분 이름), ask(같은 이름의 다른 그림일 때 서버가 묻는 것), html(알림) } — 다른 줄을 보고 돌아와도 고른 파일이 남는다
  function openImport(redraw) {
    if (!S.imp || S.imp.redraw !== (redraw || null)) S.imp = { redraw: redraw || null, file: null, id: '', ask: null, html: '' };
    S.importing = true; S.drawn = null; markImport(true); window.hydDefinitionDeploy.select(''); renderList(); drawImport(); UI.revealDetail($('flowPanel'));
  }
  function drawImport() {
    const I = S.imp, to = I.redraw && itemOf(I.redraw);
    S.el.innerHTML = `<div class="panel-head"><div><h2>${to ? `${quote(h(to.name))}의 고친 그림 가져오기` : '흐름 가져오기'}</h2><p>${to ? '정해 둔 단계는 그대로 두고 그림만 바꿉니다. 새로 그린 단계만 정하면 됩니다.' : 'bpmn.io에서 그린 그림을 가져옵니다. 단계와 갈림, 시작과 끝을 읽어 정할 것을 차례대로 보여 줍니다.'}</p></div></div>
      <div class="panel-sec flow-import">
        <ol class="flow-how"><li><a href="https://demo.bpmn.io" target="_blank" rel="noopener">demo.bpmn.io</a>에서 흐름을 그리거나, 받아 둔 .bpmn 파일을 열어 고칩니다.</li><li>왼쪽 아래 <b>Download BPMN diagram</b>으로 .bpmn 파일을 받습니다.</li><li>아래에서 그 파일을 고르고 [가져오기]를 누릅니다.</li></ol>
        ${UI.field({ label: '.bpmn 파일', input: '<input type="file" id="flowFile" accept=".bpmn,.xml,application/xml,text/xml">', required: true })}
        ${to ? '' : UI.fold('흐름 구분 이름 직접 정하기', UI.field({ label: '흐름 구분 이름(영문)', input: `<input id="flowId" value="${h(I.id)}" placeholder="예: my_cooling" autocomplete="off" spellcheck="false">`, hint: '비우면 그림 파일에 적힌 이름을 씁니다. 화면에는 거의 보이지 않고, 두 흐름을 서로 다른 흐름으로 구별하는 데만 씁니다.' }), { open: !!I.id, cls: 'flow-idfold' })}
        <div id="flowImportMsg" aria-live="polite">${I.html}</div>
        ${UI.formFoot(`<button type="button" class="btn" id="flowImport">${icon('file-up')}가져오기</button>`, { cancelAttrs: 'id="flowImportCancel"' })}
      </div>`;
    const file = $('flowFile'); if (I.file) { const d = new DataTransfer(); d.items.add(I.file); file.files = d.files; }
    file.addEventListener('change', () => { I.file = file.files[0] || null; I.ask = null; I.html = ''; $('flowImportMsg').innerHTML = ''; });
    $('flowId')?.addEventListener('input', e => { I.id = e.target.value.trim(); });
    $('flowImport').addEventListener('click', e => once('import', e.currentTarget, () => doImport({ definition_id: I.redraw || I.id || null })));
    $('flowImportCancel').addEventListener('click', () => { S.imp = null; S.importing = false; const all = items(); if (S.sel && all.some(x => x.id === S.sel)) select(S.sel); else if (all.length) select(all[0].id); else { renderList(); drawDetail(); } });
  }
  async function doImport(extra) {
    const I = S.imp, msg = html => { I.html = html; const m = $('flowImportMsg'); if (m) m.innerHTML = html; };
    if (!I.file) { msg(failBox('파일을 고르지 않았습니다', 'bpmn.io에서 받은 .bpmn 파일을 고른 뒤 [가져오기]를 누르세요.')); return; }
    msg('');
    try {
      const xml = await I.file.text(), view = await call('POST', '/api/flows/import', { xml, file_name: I.file.name, ...extra }), r = view.reimport || {}, id = view.definition_id;
      forget(id); S.imp = null; S.importing = false; S.sel = id; S.tried.clear();
      S.drafts.set(id, { id, view, mapping: view.mapping, raw: {}, aside: {}, rev: 0, sent: 0, saving: null, timer: null, error: '', savedAt: view.saved_at });
      const n = view.parsed.tasks.length, g = view.parsed.gateways.length;
      S.note = okBox(r.previous ? '고친 그림을 가져왔습니다' : '그림을 가져왔습니다', h(r.previous ? [`단계 ${r.kept.length}개는 앞서 정한 그대로입니다.`, r.new.length ? `새 단계 ${r.new.length}개를 정하세요.` : '', r.dropped.length ? `그림에서 없어진 단계 ${r.dropped.length}개의 설정은 뺐습니다.` : ''].filter(Boolean).join(' ')
        : `단계 ${n}개${g ? `와 갈림 ${g}개` : ''}를 읽었습니다. 아래 줄이나 그림의 상자를 눌러 하나씩 정하세요.`));
      await readList(); renderList(); drawDetail(); window.hydDefinitionDeploy.select(id); UI.revealDetail($('flowPanel'));
    } catch (e) {
      const c = e.detail && e.detail.confirm;
      if (c) {      // 흐름 구분 이름이 같은데 단계가 거의 다르거나 그림에 적은 이름이 다르다(drawn): 덮기 전에 묻는다
        const why = c.drawn ? `이 그림에 적은 이름은 ${quote(h(c.drawn))}입니다. 그런데 파일 안의 흐름 구분 이름이 이미 있는 ${quote(h(c.name))}${josa(c.name, '과/와')} 같습니다. 앞 그림 파일을 고쳐 새로 그리면 이렇게 됩니다.`
          : `이 그림의 흐름 구분 이름이 이미 있는 ${quote(h(c.name))}${josa(c.name, '과/와')} 같은데, ${c.kept ? `같은 단계는 ${c.kept}개뿐입니다` : '같은 단계가 하나도 없습니다'}.`;
        msg(`<div class="alert" role="alert">${icon('message-circle-question')}<h2>새 흐름인가요, 고친 그림인가요?</h2><section><p>${why}</p></section><footer>
          <button type="button" class="btn" data-variant="outline" data-size="sm" id="flowAsNew">새 흐름으로 가져오기</button><button type="button" class="btn" data-variant="outline" data-size="sm" id="flowAsSame">${quote(h(c.name))}의 그림 바꾸기</button></footer></div>
          ${c.dropped ? `<p class="muted">그림을 바꾸면 사라진 단계 ${c.dropped}개의 설정이 없어집니다.</p>` : ''}`);
        $('flowAsNew').addEventListener('click', ev => once('import', ev.currentTarget, () => doImport({ definition_id: c.suggest })));
        $('flowAsSame').addEventListener('click', ev => once('import', ev.currentTarget, () => doImport({ definition_id: c.definition_id, same_flow: true })));
        return;
      }
      msg(failBox('그림을 가져오지 못했습니다', e.message) + (e.problems && e.problems.some(p => p.reason !== e.message) ? `<ul class="flow-issues">${e.problems.map(p => `<li>${(p.where || {}).name ? `<b>${h(p.where.name)}</b> ` : ''}${h(p.reason)}</li>`).join('')}</ul>` : ''));
    }
  }

  // ---------------------------------------------------------------- 지우기 · 그림 받기
  async function deleteFlow(id) {
    const item = itemOf(id), by = meId(); if (!item || S.deleting) return;
    if (!by) { say(failBox('흐름을 지우지 못했습니다', NEED_ME)); return; }
    if (!await UI.confirm({ title: `${quote(item.name)} 흐름을 지울까요?`, body: '이 흐름의 그림 · 단계 설정 · 등록한 판본을 모두 지웁니다. 끝난 처리 건은 목록에서 숨깁니다. 되살릴 수 없으니, 다시 쓸 그림이면 먼저 받아 두세요.', ok: '지우기', danger: true })) return;
    S.deleting = true;
    try {
      const D = S.drafts.get(id); if (D) { clearTimeout(D.timer); D.sent = D.rev; }
      const result = await call('DELETE', '/api/flows/' + encodeURIComponent(id) + '?by=' + encodeURIComponent(by));
      forget(id); S.sel = null;
      UI.toast(`${quote(item.name)} 흐름을 지웠습니다.${result.projection_pending ? ` 지식 지도의 기록 ${result.projection_pending}건은 잠시 뒤 다시 정리합니다.` : ''}`, { tone: 'ok' });
      await loadCatalog(); await loadList(); window.hydDefinitionDeploy.reload();
    } catch (e) {
      say(failBox('흐름을 지우지 못했습니다', e.message) + (e.detail && e.detail.withdraw ? `<p class="flow-after"><button type="button" class="btn" data-variant="outline" data-size="sm" data-flow-withdraw>경보에서 내리기</button></p>` : ''));
    } finally { S.deleting = false; }
  }
  function download(href, name) { const a = document.createElement('a'); a.href = href; a.download = name || ''; document.body.append(a); a.click(); a.remove(); }
  function downloadMine() {
    const D = cur(); if (!D) return; const url = URL.createObjectURL(new Blob([D.view.bpmn], { type: 'application/xml' }));
    download(url, D.view.file_name || D.id + '.bpmn'); setTimeout(() => URL.revokeObjectURL(url), 5000);
  }

  // ---------------------------------------------------------------- 처리 건 시작(대화상자 #flowsStart)
  // 시작할 판본(여럿일 때) → 시작할 때 적을 것 → [시작]. 적던 것은 흐름마다 S.starting 에 남아, 판본을 바꾸거나 창을 닫았다 열어도 그대로다. 시작하면 비운다
  // 설비 고르기 · 시각 칸: 정의가 교대 인계안 폼을 쓰면(그 계약이 시작 칸의 꼴을 정한다) 단계 종류 목록의 start_fields 에서 같은 칸의 꼴을 찾는다
  const DRAFT = 'shift-handover-draft-v1';
  const startFields = def => { const own = Object.values(def.forms || {}).some(f => f.contract === DRAFT) ? parts().flatMap(p => p.start_fields || []) : []; return ((def.startForm || {}).fields_json || []).map(f => { const k = own.find(x => x.key === f.key) || {}; return { ...f, input: k.input, choices: k.choices }; }); };
  const localNow = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16); };
  const withZone = v => { const o = -new Date(v).getTimezoneOffset(), p = n => String(Math.floor(Math.abs(n))).padStart(2, '0'); return `${v}:00${o < 0 ? '-' : '+'}${p(o / 60)}:${p(o % 60)}`; };
  function openStart() {
    const item = itemOf(S.sel), dlg = $('flowsStart'); if (!item || !item.versions.length) return;
    S.start = { id: item.id, version: item.deployed || item.versions[item.versions.length - 1], def: null };
    drawStart(); dlg.showModal();
  }
  function startInput(f, saved) {
    const [, label, note = ''] = /^(.*?)(?: \((.+)\))?$/.exec(f.text || f.key), at = `data-sv="${h(f.key)}"`, names = f.choices || (f.items || []).map(i => (typeof i === 'string' ? i : Object.keys(i)[0]));
    const value = saved !== undefined ? saved : f.input === 'datetime' ? localNow() : '', opt = x => option(x, x, x === value);
    const input = f.type === 'select' || f.choices ? `<select ${at}><option value="">고르세요</option>${names.map(opt).join('')}</select>`
      : f.input === 'datetime' ? `<input type="datetime-local" ${at} data-kind="datetime" value="${h(value)}">`
      : f.type === 'boolean' ? `<select ${at} data-kind="boolean"><option value="">고르세요</option>${option('true', '예', value === 'true')}${option('false', '아니요', value === 'false')}</select>`
      : f.type === 'textarea' ? `<textarea ${at} rows="4">${h(value)}</textarea>` : ['object', 'array'].includes(f.type) ? `<textarea class="textarea mono" ${at} data-kind="${f.type}" rows="3" spellcheck="false" placeholder="${f.type === 'array' ? '[ ]' : '{ }'}">${h(value)}</textarea>`
      : `<input ${at} data-kind="${h(f.type)}"${['number', 'integer'].includes(f.type) ? ' type="number" step="any"' : ''} value="${h(value)}">`;
    return field({ label, input, required: f.required !== false, hint: f.input === 'datetime' ? '' : note, err: 'sv.' + f.key });
  }
  async function drawStart() {
    const T = S.start, item = T && itemOf(T.id), body = $('flowsStartBody'), go = $('flowsStart').querySelector('[data-go]'); if (!item) return;
    $('flowsStartTitle').textContent = `${quote(item.name)} 처리 건 시작`;
    $('flowsStartSub').textContent = `판본 ${T.version}${josa(String(T.version), '으로/로')} 처리 건 하나를 엽니다.`;
    go.disabled = true;
    const pick = item.versions.length > 1 ? field({ label: '시작할 판본', input: `<select data-start-version>${[...item.versions].reverse().map(v => option(v, `판본 ${v}${v === item.deployed ? ' (운영)' : ''}`, v === T.version)).join('')}</select>` }) : '';
    body.innerHTML = `${pick}<div data-start-body>${UI.loading('')}</div><div data-start-msg aria-live="polite"></div>`;
    body.querySelector('[data-start-version]')?.addEventListener('change', e => { T.version = e.target.value; drawStart(); });
    const slot = body.querySelector('[data-start-body]'), version = T.version;
    try {
      const d = await defOf(item.id, version);
      if (S.start !== T || T.version !== version || !slot.isConnected) return;
      T.def = d;
      const fields = T.fields = startFields(d), had = S.starting[T.id] || {};
      slot.innerHTML = fields.length ? `<div class="flow-start-fields">${fields.map(f => startInput(f, had[f.key])).join('')}</div>` : '<p class="muted">적을 것 없이 바로 시작합니다.</p>';
      slot.addEventListener('input', e => { if (e.target.dataset.sv) (S.starting[T.id] = S.starting[T.id] || {})[e.target.dataset.sv] = e.target.value; });
      go.disabled = false;
    } catch (e) { if (slot.isConnected) slot.innerHTML = UI.errorBlock('시작할 때 적을 칸을 읽지 못했습니다', e.message); }
  }
  function startValues(body, fields) {
    const out = {}; let bad = null;
    fields.forEach(f => {
      const x = body.querySelector(`[data-sv="${CSS.escape(f.key)}"]`), slot = body.querySelector(`[data-err="${CSS.escape('sv.' + f.key)}"]`), raw = x.value, kind = x.dataset.kind; let why = '';
      if (raw.trim() === '') { if (f.required === false) out[f.key] = kind === 'number' || kind === 'integer' ? null : ''; else why = x.matches('select') ? '고르세요.' : '적으세요.'; }
      else if (kind === 'datetime') out[f.key] = withZone(raw);
      else if (kind === 'boolean') out[f.key] = raw === 'true';
      else if (kind === 'number' || kind === 'integer') { out[f.key] = Number(raw); if (kind === 'integer' && !Number.isInteger(out[f.key])) why = '소수점 없는 수를 적으세요.'; }
      else if (kind === 'object') { try { out[f.key] = hydDefinitions.readObject(raw, f.text || f.key); } catch (e) { why = e.message; } }
      else if (kind === 'array') { try { const l = JSON.parse(raw); if (!Array.isArray(l)) throw 0; out[f.key] = l; } catch (e) { why = '대괄호 [ ]로 묶은 목록을 적으세요. 쉼표와 따옴표의 짝도 확인하세요.'; } }
      else out[f.key] = raw;
      slot.textContent = why; slot.hidden = !why; slot.closest('.field').toggleAttribute('data-invalid', !!why); if (why && !bad) bad = x;
    });
    if (bad) bad.focus();
    return bad ? null : out;
  }
  function startNow(go) {
    const T = S.start, item = T && itemOf(T.id); if (!item || !T.def) return;
    const body = $('flowsStartBody'), id = T.id, version = T.version, variables = startValues(body, T.fields); if (!variables) return;
    // 시작 이벤트 id 는 적은 값마다 하나다 — 답을 잃고 그대로 다시 누르면 서버가 그때 연 처리 건을 돌려주고, 값을 고쳐 누르면 새 처리 건이 열린다
    const asked = JSON.stringify([version, variables]); if (T.asked !== asked) Object.assign(T, { asked, eventId: `flow-${id}-${UI.uuid()}` });
    return once('start:' + id + '@' + version, go, async () => {
      try {
        const inst = await call('POST', '/api/instances/start', { definition_id: id, version, event_id: T.eventId, variables, name: T.def.processDefinitionName });
        delete S.starting[id]; $('flowsStart').close(); S.start = null;
        S.note = `<div data-flow-started="${h(inst.proc_inst_id)}">${okBox('처리 건을 시작했습니다', `<a class="go" href="#/instances/${encodeURIComponent(inst.proc_inst_id)}">처리 건에서 보기</a>`)}</div>`;
        if (S.sel === id) { drawNote(); $('flowNote').scrollIntoView({ block: 'nearest' }); }
      } catch (e) {      // 답이 늦은 동안에도 서버는 처리 건을 연다 — 「시작하지 못했습니다」라고 하면 학생은 열린 줄 모르고 이 창에 갇힌다(2026-12-24 바쁜 PC)
        body.querySelector('[data-start-msg]').innerHTML = e.timeout ? infoBox('답이 늦어 시작됐는지 아직 모릅니다', '<p>[시작]을 한 번 더 누르세요. 이미 열렸으면 그 처리 건으로 이어지고, 두 건이 열리지 않습니다.</p>') : failBox('처리 건을 시작하지 못했습니다', e.message);
      }
    });
  }

  // ---------------------------------------------------------------- 올리기
  function onClick(e) {
    const t = q => e.target.closest(q), step = t('[data-step]');
    if (step) return openStep(step.dataset.step);
    if (t('#flowRegister')) return once('register', t('#flowRegister'), doRegister);
    if (t('#flowDeployGo')) return window.hydDefinitionDeploy.ask('deploy', S.sel, t('#flowDeployGo').dataset.version);
    if (t('[data-flow-withdraw]')) return window.hydDefinitionDeploy.ask('withdraw', S.sel, (itemOf(S.sel) || {}).deployed);
    if (t('#flowRedraw') || t('[data-flow-redraw]')) return openImport(S.sel);
    if (t('[data-flow-mine]')) return downloadMine();
    if (t('[data-flow-download]')) return download(t('[data-flow-download]').dataset.flowDownload);
    if (t('[data-flow-delete]')) return deleteFlow(t('[data-flow-delete]').dataset.flowDelete);
    if (t('#flowStartOpen')) return openStart();
    if (t('#flowSaveError [data-retry]')) return save(cur());
    if (t('#flowPicture [data-retry]') && S.viewError) return open(S.sel);
  }
  function mount(el) {
    S.el = el;
    el.addEventListener('click', onClick);
    $('flowImportOpen').addEventListener('click', () => openImport());
    $('flowReload').addEventListener('click', () => once('reload', null, async () => { S.defCache.clear(); window.hydFlow.forget(); await loadCatalog(); await loadList(); await window.hydDefinitionDeploy.reload(); }));
    // 「경보마다 받는 흐름」: 화면 머리의 더 보기 메뉴가 여는 옆 판(표는 definitionDeploy.js 가 그린다)
    const routes = $('deployRoutesBox');
    $('flowsHeadMore-menu').insertAdjacentHTML('afterbegin', `<div role="menuitem" tabindex="-1" id="flowRoutesOpen">${icon('route')}경보별 운영 흐름</div>`);
    $('flowRoutesOpen').addEventListener('click', () => { if (!routes.open) routes.showModal(); });
    routes.addEventListener('click', e => { if (e.target === routes || e.target.closest('[data-routes-close]')) routes.close(); });
    const start = $('flowsStart'); let down = false;
    start.addEventListener('pointerdown', e => { down = e.target === start; });
    start.addEventListener('click', e => { if ((e.target === start && down) || e.target.closest('[data-start-close]')) start.close(); else { const go = e.target.closest('[data-go]'); if (go) startNow(go); } });
    start.addEventListener('close', () => { S.start = null; });
    $('flowKind').addEventListener('click', e => { const b = e.target.closest('[data-flow-kind]'); if (b) { S.kind = b.dataset.flowKind; renderList(); } });
    $('flowList').addEventListener('click', e => { const row = e.target.closest('[data-open]'); if (row) select(row.dataset.open, true); else if (e.target.closest('[data-retry]')) loadList(); });
    renderList(); drawDetail();
    return loadCatalog().then(loadList);
  }
  // 다시 열 때(셸 show): 종류 · 역할 · 에이전트와 목록을 새로 읽는다 — 다른 화면에서 만든 에이전트가 단계의 고르기에 나온다. 고치던 것은 그대로다
  async function show() { await loadCatalog(); await loadList(); }

  // 관리 › 내 설정에서 되돌렸으면(이 화면이 그려져 있을 때) 고른 흐름 · 초안 · 기억한 그림을 비우고 새로 읽는다
  window.addEventListener('hyd-config-reset', async e => {
    if (!S.el || !['all', 'flows', 'deploy'].includes(e.detail.scope)) return;
    if (e.detail.scope !== 'deploy') { forget(); S.sel = null; S.importing = false; S.imp = null; S.note = ''; }
    await loadCatalog(); await loadList(); window.hydDefinitionDeploy.reload();
  });
  // deployed: 배포 창이 끝난 것을 알릴 때 부른다. pick(흐름 id): 다른 화면이 이 화면을 그 흐름을 고른 채 열 때 부른다(화면을 여는 것은 셸 — 열릴 때 목록을 읽고 고른다). itemName: 배포 창이 쓰는 흐름 이름
  window.hydFlows = { mount, show, deployed, pick: id => { S.wanted = id; }, itemName: id => (itemOf(id) || {}).name || '' };
})();
