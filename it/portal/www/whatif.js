/* A7 조건별 손익 · 규칙 바꿔 보기 — 시험 실행만. window.hydWhatif.mount(el)
   판단 한 번을 읽기 전용으로 계산해 기준으로 삼고(POST /api/agent/whatif), 시험값 · 규칙 시험값은 그 기준의 사본에만 적용한다.
   업무 DB · 지식 그래프 · 순위 정책은 바뀌지 않는다("원래대로"는 시험값을 비우고 기준 결과로 돌아간다).
   짜임(디자인기준 5-2 「조건 + 결과」, 본: shadcn/ui playground): 왼쪽 조건 칸(시험 기준 → 바꿔 볼 것과 그 칸 · 계산 단추), 오른쪽 결과 칸(결론 한 줄과 숫자 넷 → 조치 후보별 순위와 손익(.opts) → 고른 보기의 내역(기준: 손익 내역 / 업무 값 · 규칙: 1순위가 바뀌는 값 / 주별: 주마다) → 원문 접기).
   「지난 것」 목록은 두지 않는다 — 시험값은 저장하지 않는 사본 계산이고, 비교할 기준은 늘 결과 표의 「기준 → 시험값」 칸에 함께 보인다.
   오른쪽 결과는 마지막으로 계산한 값(W.done)의 것이다. 칸에 적은 값이 그와 다르면 결과를 바꾼 값의 것으로 말하지 않고, 맨 위에 「아직 계산되지 않았습니다」를 보인다(pendingText).
   고장이 없어 판단이 보류되면(409) 오류가 아니라 다음에 할 일을 안내한다 — 규칙 판단과 같은 판(enterprise.js withheldPanel).
   부품은 키트의 것(panel · fieldset · field · seg · turn-facts · opts · table · fold)이고 격자는 portal-kit.css(.io)다. 색은 상태에만 쓴다 — 출처의 종류(데이터 · 문서 · 가정 · 시험값)와 순위의 종류는 글로 쓴다.
   B5: 「규칙」 보기의 "관점 중요도" — 성과 관점(이름은 지식 그래프에서)마다 비중을 주면 조치 점수의 성과 지표 득실이 그 비중으로 다시 계산된다. */
(function () {
  const NO_TRIAL = () => ({ values: {}, policy: { weights: {}, penalties: {}, perspectives: {} } });
  const W = { el: null, asset: '', assets: null, assetsError: '', pattern: '', patterns: null, base: null, view: null, bounds: null, boundsMsg: '', tab: 'money',
    busy: false, msg: '', held: null, card: '', ...NO_TRIAL(), done: NO_TRIAL(), perspForm: {}, weeks: null, weeksForm: { card: '', variable: 'load_pct', value: '', weeks: 4 }, weeksDone: '',
    ruleForm: { target: '', value: '' } };
  const won = v => v == null ? '미확인' : `${v < 0 ? '−' : v > 0 ? '+' : ''}${Math.abs(v).toLocaleString('ko-KR')}원`;
  const man = v => v == null ? '미확인' : `${v < 0 ? '−' : ''}${Math.round(Math.abs(v) / 10000).toLocaleString('ko-KR')}`;      // 몇 주치 금액은 만 원으로(원 단위까지 맞는 예측이 아니다)
  // 계산식 · 단위 글의 영문 약자를 화면 말로(시간 · 개). 서버가 글로 만들어 주는 식과 단위라 단위 낱말만 바꾼다
  const plainUnits = text => String(text || '').replace(/ea\/h\b/g, '개/시간').replace(/\/h\b/g, '/시간').replace(/(\d)\s?h\b/g, '$1시간').replace(/(\d)\s?ea\b/g, '$1개').replace(/^h$/, '시간').replace(/^ea$/, '개').replace(/만원/g, '만 원');
  // 숫자와 단위: 한글 단위(시간 · 개 · 만 원)는 붙이고, 기호 단위(% · ℃ · kW)는 한 칸 띄운다 — 포털의 다른 화면과 같은 꼴
  const SYSTEM = { MES: '생산 관리', ERP: '구매 · 재고 관리', CMMS: '정비 관리', EMS: '전력 관리', SCM: '공급망 관리' };      // 업무 시스템의 화면 이름(업무 시스템 기록 화면과 같은 말)
  const num = (v, unit) => { const u = plainUnits(unit); return v == null ? '–' : `${Number(v).toLocaleString('ko-KR', { maximumFractionDigits: 3 })}${u ? (/^[가-힣]/.test(u) ? '' : ' ') + u : ''}`; };
  const nb = text => String(text || '').replace(/(\d) %/g, '$1\u00a0%');      // 이름 속 「80 %」가 줄 끝에서 갈라지지 않게
  const sec = (title, side, body) => body ? `<div class="panel-sec"><h3>${title}${side ? `<span class="muted">${side}</span>` : ''}</h3>${body}</div>` : '';
  const fact = (label, value) => `<div><dt>${esc(label)}</dt><dd>${value}</dd></div>`;
  const note = (text, attrs = '') => text ? `<p class="muted"${attrs}>${text}</p>` : '';
  // 출처 한 줄: 종류 · 어디서. 원천 위치(표 · 열 경로)는 그 줄에 마우스를 올리면 보인다
  const sourceLines = list => (list || []).map(s => `<div${s.ref ? ` title="${esc(s.ref)}"` : ''}>${esc(s.kind)} · ${esc(plainUnits(s.where))}</div>`).join('') || '<span class="muted">출처 없음</span>';
  const kindLabel = { decision: '판단 순위', money: '손익 순위' };
  // 결과에 적용된 시험값의 수 — 칸에 적은 것이 아니라 마지막 계산(W.done)에 든 것만 센다
  const ruleCount = () => Object.keys(W.done.policy.weights).length + Object.keys(W.done.policy.penalties).length + Object.keys(W.done.policy.perspectives || {}).length;
  const trialCount = () => Object.keys(W.done.values).length + ruleCount();
  const same = (a, b) => { const key = o => JSON.stringify(Object.entries(o || {}).sort()); return key(a) === key(b); };
  const weeksKey = () => JSON.stringify([W.weeksForm.card, W.weeksForm.value === '' ? '' : W.weeksForm.variable, String(W.weeksForm.value), String(W.weeksForm.weeks)]);
  // 적기만 하고 계산하지 않은 것이 있는가: null | { title, say, act(누를 단추의 id), label }. 결과 맨 위의 한 판이 이것을 말하고, 그 자리에서 바로 계산할 수 있다
  function pendingText() {
    if (!W.view || W.busy) return null;
    const old = `아래는 앞서 ${W.loaded.asset} · ${UI.patternName(W.loaded.pattern)}${window.hydWords.josa(UI.patternName(W.loaded.pattern), '으로/로')} 계산한 결과입니다.`;
    if (W.loaded.asset !== W.asset || W.loaded.pattern !== W.pattern) return { title: '설비나 이상 패턴을 바꿨습니다', say: old, act: 'wiLoad', label: '기준 다시 계산' };
    const title = '바꾼 값이 아직 계산되지 않았습니다', say = trialCount() ? '아래는 앞서 계산한 값의 결과입니다.' : '아래는 값을 바꾸기 전의 결과입니다.';
    if (W.tab === 'weeks') return W.weeks && W.weeksDone !== weeksKey() ? { title: '바꾼 조건이 아직 계산되지 않았습니다', say: '아래는 앞서 계산한 조건의 결과입니다.', act: 'wiWeeks', label: '주별 계산' } : null;
    if (!same(W.values, W.done.values)) return { title, say, act: 'wiTry', label: '다시 계산' };
    const r = W.ruleForm, applied = r.target && { ...W.done.policy.weights, ...W.done.policy.penalties }[r.target.slice(2)];
    if (r.value !== '' && applied !== Number(r.value)) return { title, say, act: 'wiRule', label: '다시 계산' };
    if (!same(W.perspForm, W.done.policy.perspectives)) return { title, say, act: 'wiPersp', label: '다시 계산' };
    return null;
  }
  // 그 판의 자리는 결과 맨 위에 늘 있고(숨은 채), 칸에 적는 동안에는 화면을 다시 그리지 않고 이 판만 맞춘다(치던 칸의 커서가 튀지 않게)
  function paintPending() {
    const box = W.el && W.el.querySelector('[data-wi-pending]'); if (!box) return;
    // 같은 말이면 다시 그리지 않는다 — 칸을 떠나며(change) 다시 그리면, 누르던 알림의 단추가 바뀌어 첫 누름이 사라진다
    const p = pendingText(), key = JSON.stringify(p); if (box._key === key) return; box._key = key;
    box.hidden = !p; box.innerHTML = p ? `${UI.icon('triangle-alert')}<h2>${esc(p.title)}</h2><section>${esc(p.say)}</section><footer><button type="button" class="btn" data-variant="outline" data-size="sm" data-wi-calc="${p.act}">${esc(p.label)}</button></footer>` : '';
  }
  // 옆 판의 단추로도 계산한다: 고른 보기에 그 단추가 없으면(다른 보기에서 적은 값) 그 일을 바로 한다
  const calcBy = act => ({ wiLoad: load, wiTry: retry, wiRule: runRule, wiPersp: runPersp, wiWeeks: runWeeks })[act]();
  const cardOf = id => ((W.view || W.base)?.cards || []).find(c => c.id === id);
  const cardName = id => { const c = cardOf(id); return c ? UI.idText(c.name) : '없음'; };

  // 시험 계산은 바꾸는 것이 없는 긴 계산이고 화면이 계산 중 · 지난 시간을 따로 보인다 — 공용 요청 함수의 쓰기 한도(30초) 없이 기다린다
  // (app.js requestJ: 0 = 제한 없음, 채점 evaluation.js longJ 와 같은 길). 1순위가 바뀌는 값은 이 PC가 한가할 때 5초쯤인데, 영상 굽기로
  // CPU가 꽉 찬 3회차 녹화(2026-12-17)에서 30초를 넘겨 「응답 시간 초과. 처리 결과를 새로 확인한 뒤 다시 시도하세요」가 떴다
  async function call(path, body) { return postJ(API.agent + '/api/agent/whatif' + path, body || {}, 'POST', { timeout: 0 }); }

  function mount(el) {
    W.el = el;
    render();
    // 설비 목록은 서버가 준다(plant /api/state 의 units — 유압 설비 화면이 읽는 그 응답). 화면에 설비 이름을 적어 두지 않는다
    if (!W.assets) getJ(API.plant + '/api/state').then(p => { W.assets = Object.keys((p && p.units) || {}); W.assetsError = W.assets.length ? '' : '설비 상태 응답에 설비가 없습니다'; if (!W.asset) W.asset = W.assets[0] || ''; render(); })
      .catch(e => { W.assets = null; W.assetsError = e.message; render(); });
    if (!W.patterns) getJ(API.agent + '/api/ontology/patterns').then(p => { W.patterns = p || []; W.patternsError = ''; if (!W.pattern && W.patterns[0]) W.pattern = W.patterns[0].code; render(); })
      .catch(e => { W.patterns = null; W.patternsError = e.message; render(); });
  }
  // 패턴 목록을 못 읽었으면 셸이 메뉴를 다시 열 때 새로 읽는다
  const failed = () => (!W.patterns && !!W.patternsError) || (!W.assets && !!W.assetsError);
  // 화면을 다시 열 때마다 이상 패턴 목록을 새로 읽는다 — 문서를 적재해 원인이 생긴 패턴이 「원인 진단 대상이 아님」으로 남지 않게(판단할 수 있는지는 서버가 그때의 지식으로 정한다)
  function show() { getJ(API.agent + '/api/ontology/patterns').then(p => { if (JSON.stringify(p) !== JSON.stringify(W.patterns)) { W.patterns = p || []; render(); } }).catch(e => UI.toast('이상 패턴 목록을 다시 읽지 못해 앞서 읽은 목록을 보입니다: ' + e.message, { tone: 'neg' })); }

  async function load() {
    if (W.busy) return;
    W.busy = true; W.busySince = new Date().toISOString(); W.msg = W.msgTitle = ''; W.held = W.base = W.view = W.bounds = W.weeks = null; Object.assign(W, NO_TRIAL(), { done: NO_TRIAL(), perspForm: {} }); W.ruleForm.value = ''; render();
    const asked = { asset: W.asset, pattern: W.pattern };
    try {
      W.base = W.view = await call('', asked);
      W.loaded = asked;      // 아래 결과가 어느 설비 · 이상 패턴의 것인지(고르기 칸을 바꾸면 render 가 어긋남을 알린다)
      const first = W.base.cards.find(c => c.feasible);
      W.weeksForm.card = first ? first.id : '';
      W.card = W.base.top.decision || (first ? first.id : '');
      W.boundsMsg = ''; W.boundsSince = new Date().toISOString();
      call(`/${W.base.id}/boundaries`, {}).then(r => { if (W.base && r.id === W.base.id) { W.bounds = r.boundaries; W.boundsSince = null; render(); } })
        .catch(e => { W.boundsSince = null; W.boundsMsg = '1순위가 바뀌는 값을 계산하지 못했습니다: ' + e.message; render(); });
    } catch (e) {
      // 판단 보류(409 — 지금 값에서 그 이상이 보이지 않음)는 고장이 아니라 「비교할 것이 아직 없음」이다. 판단할 수 없는 이상 패턴(404)도 다시 눌러 풀리지 않는다 — 둘 다 까닭과 다음에 할 일을 말한다
      const held = e.status === 409 && e.detail && typeof e.detail === 'object';
      if (held && state.biz === undefined) await refreshBiz();      // 결함을 일으킬 수 있는 범위(서버의 fault)를 아직 읽지 않았으면 읽는다
      if (held) W.held = { detail: e.detail, asked };
      else { W.msg = e.message; W.msgTitle = e.status === 404 ? '이 설비와 이상 패턴으로는 계산할 수 없습니다' : '기준을 계산하지 못했습니다'; }
    }
    finally { W.busy = false; render(); }
  }

  async function retry() {
    if (!W.base || W.busy) return;
    const sent = JSON.parse(JSON.stringify({ values: W.values, policy: W.policy }));      // 계산에 보낸 값 — 결과가 오면 그 결과의 값(W.done)이 된다
    W.busy = true; W.busySince = new Date().toISOString(); W.msg = W.msgTitle = ''; render();
    try { W.view = await call(`/${W.base.id}/try`, sent); W.done = sent; }
    catch (e) { W.msg = e.message; W.msgTitle = '다시 계산하지 못했습니다'; }
    finally { W.busy = false; render(); }
  }
  // 규칙 하나를 바꿔 계산한다(앞서 바꾼 다른 규칙 · 관점 비중은 비운다 — 한 번에 하나를 바꿔야 무엇 때문에 순위가 달라졌는지 보인다)
  function runRule() {
    const t = W.ruleForm.target, val = W.ruleForm.value;
    W.policy = NO_TRIAL().policy; W.perspForm = {};
    if (val !== '' && t) (t.startsWith('w:') ? W.policy.weights : W.policy.penalties)[t.slice(2)] = Number(val);
    return retry();
  }
  function runPersp() { W.ruleForm.value = ''; W.policy = { ...NO_TRIAL().policy, perspectives: { ...W.perspForm } }; return retry(); }

  // 시험값 한도는 서버(agentsvc whatif 시작 응답 limits)가 정한다 — 화면에 숫자 사본을 두지 않는다(W3-26)
  function lim(key) {
    const v = W.base && W.base.limits && W.base.limits[key];
    if (!Array.isArray(v) || v.length !== 2) throw new Error(`판단 서비스가 시험값의 한도(${key})를 주지 않았습니다. 포털과 판단 서비스의 판본이 다를 수 있습니다`);
    return v;
  }
  function reset() { Object.assign(W, NO_TRIAL(), { done: NO_TRIAL(), perspForm: {}, view: W.base, weeks: null, msg: '', msgTitle: '' }); W.ruleForm.value = ''; render(); }

  async function runWeeks() {
    if (!W.base || W.busy) return;
    const f = W.weeksForm;
    if (!f.card) { W.msg = ''; W.msgTitle = '주별 예측을 볼 조치를 고르세요'; render(); return; }
    const asked = weeksKey();
    W.busy = true; W.busySince = new Date().toISOString(); W.msg = W.msgTitle = ''; render();
    try {
      const change = f.value === '' ? {} : { [f.variable]: Number(f.value) };
      W.weeks = await call(`/${W.base.id}/weeks`, { card: f.card, weeks: Number(f.weeks) || 4, change, policy: W.done.policy }); W.weeksDone = asked;
    } catch (e) { W.msg = e.message; W.msgTitle = '주별 예측을 계산하지 못했습니다'; }
    finally { W.busy = false; render(); }
  }

  function applyBoundary(i) {
    const b = (W.bounds || [])[i]; if (!b) return;
    W.values = { ...(b.trial || {}) };
    W.policy = { weights: { ...((b.policy || {}).weights || {}) }, penalties: { ...((b.policy || {}).penalties || {}) }, perspectives: { ...((b.policy || {}).perspectives || {}) } };
    W.perspForm = { ...W.policy.perspectives };
    const [rule] = Object.entries({ ...Object.fromEntries(Object.entries(W.policy.weights).map(([k, x]) => ['w:' + k, x])), ...Object.fromEntries(Object.entries(W.policy.penalties).map(([k, x]) => ['p:' + k, x])) });
    W.ruleForm = rule ? { target: rule[0], value: String(rule[1]) } : { ...W.ruleForm, value: '' };      // 왼쪽 칸에도 계산에 쓴 그 값이 보이게
    W.tab = b.variable.startsWith('w:') || b.variable.startsWith('p:') || b.variable.startsWith('v:') ? 'rules' : 'values';
    retry();
  }

  /* ---------------------------------------------------------------- 그리기 */
  const TABS = [['money', '기준'], ['values', '업무 값'], ['rules', '규칙'], ['weeks', '주별']];
  const TAB_SAYS = { money: '아무 값도 바꾸지 않은 판단의 순위와 손익입니다.', values: '업무 값을 바꾸면 순위와 손익이 어떻게 달라지는지 봅니다.',
    rules: '점수를 매기는 규칙이나 성과 관점의 비중을 바꿔 봅니다.', weeks: '조치 하나를 몇 주 동안 이어 갈 때의 생산량과 이익을 봅니다.' };
  const foot = (button, msg = '') => `${msg}<footer class="form-foot">${button}</footer>`;
  function render() {
    if (!W.el) return;
    const pats = UI.patternOptions(W.patterns, W.pattern), patWhy = UI.patternWhy(W.patterns, W.pattern);      // 원인 진단 대상이 아닌 패턴은 서버가 준 까닭을 칸 아래에 보이고 불러오지 않는다
    const v = W.view;
    const count = { values: Object.keys(W.done.values).length || null, rules: ruleCount() || null };
    // 왼쪽: 조건 판. 주 단추는 하나 — 기준을 계산하기 전에는 [기준 계산], 계산한 뒤에는 고른 보기의 계산 단추(기준 보기에서는 [기준 다시 계산]이 주 단추다). 이 단추는 저장된 것을 불러오지 않고 서버가 판단을 새로 계산한다(POST /api/agent/whatif) — 단추 이름이 그 일을 말한다
    const loadMain = !v || W.tab === 'money';
    let left = `<div class="panel-head"><div><h2>시험 조건</h2></div></div><div class="panel-sec">` +
      UI.section('시험 기준',
        UI.field({ label: '설비', input: `<select id="wiAsset" ${W.assets && W.assets.length ? '' : 'disabled'}>${(W.assets || []).map(a => `<option ${a === W.asset ? 'selected' : ''}>${esc(a)}</option>`).join('')}</select>` }) +
        UI.field({ label: '이상 패턴', input: `<select id="wiPattern">${pats}</select>`, hint: patWhy || '이 설비의 지금 값으로 판단을 한 번 계산해 기준으로 삼습니다. 바꾸는 값은 저장되지 않습니다.' })) +
      foot(`<button type="button" class="btn"${loadMain ? '' : ' data-variant="outline"'} id="wiLoad" ${W.busy || !W.pattern || !W.asset || patWhy ? 'disabled' : ''}>${UI.icon(v ? 'refresh-cw' : 'play')}${v ? '기준 다시 계산' : '기준 계산'}</button>`) + `</div>`;
    if (v) left += `<div class="panel-sec"><fieldset class="fieldset"><legend>바꿔 볼 것</legend><div role="group">` +
      UI.viewTabs(TABS.map(([k, l]) => [k, l, count[k] || null]), W.tab, 'data-wi-tab', { label: '바꿔 볼 것', small: true }) +
      note(esc(TAB_SAYS[W.tab])) + `</div></fieldset>` + inputsPane(v) + `</div>`;
    // 오른쪽: 결과
    let right = W.patternsError && !W.patterns ? UI.errorBlock('이상 패턴 목록을 읽지 못했습니다', W.patternsError, { retry: true })
      : W.assetsError && !(W.assets && W.assets.length) ? UI.errorBlock('설비 목록을 읽지 못했습니다', W.assetsError, { retry: true }) : '';
    if (W.msg || W.msgTitle) right += UI.errorBlock(W.msgTitle, W.msg);
    if (v) right += '<div class="alert" role="status" data-wi-pending hidden></div>';
    right += v ? resultPane(v) : W.busy ? hydLive.waitHtml('기준을 계산하는 중', { since: W.busySince, hint: '원인 진단, 조치 후보, 손익 차례로 한 번 계산합니다.' })
      : W.held ? hydEnt.withheldPanel(W.held.detail, W.held.asked, { again: '[기준 계산]' })
      : right ? '' : UI.empty('아직 계산한 기준이 없습니다', '왼쪽에서 설비와 이상 패턴을 고르고 [기준 계산]을 누르면 조치 후보의 순위와 손익이 여기에 나옵니다.');
    const html = `<div class="io"><form class="panel io-in" id="wiForm" aria-label="시험 조건">${left}</form><div class="io-out" aria-live="polite">${right}</div></div>`;
    // 다시 그리기(1순위가 바뀌는 값 도착 · 다시 계산 결과)가 치던 칸의 포커스 · 커서와 펼친 접기를 지우지 않게(값은 input 이벤트로 이미 상태에 있다)
    const a = document.activeElement, key = a && W.el.contains(a) ? focusKey(a) : null, typed = key && /^(INPUT|TEXTAREA)$/.test(a.tagName) ? a.value : null;
    let caret = null; try { caret = a && typeof a.selectionStart === 'number' ? [a.selectionStart, a.selectionEnd] : null; } catch (_) { caret = null; }
    const open = new Set([...W.el.querySelectorAll('details[open] > summary')].map(x => x.textContent.trim()));
    W.el.innerHTML = html;
    W.el.querySelectorAll('details > summary').forEach(x => { if (open.has(x.textContent.trim())) x.parentElement.open = true; });
    wire(); paintPending();
    const next = key && W.el.querySelector(key);
    if (next && !next.disabled) { if (typed != null && next.value !== typed) next.value = typed; next.focus({ preventScroll: true }); if (caret && next.setSelectionRange) { try { next.setSelectionRange(...caret); } catch (_) { /* 커서 없는 칸 */ } } }
  }
  function focusKey(x) {
    if (x.id) return '#' + CSS.escape(x.id);
    const attrs = [...x.attributes].filter(a => a.name.startsWith('data-')).map(a => `[${a.name}="${CSS.escape(a.value)}"]`).join('');
    return attrs ? x.tagName.toLowerCase() + attrs : null;
  }

  /* ---------- 왼쪽: 고른 보기의 입력 칸과 계산 단추 ---------- */
  const calc = (id, label) => foot(`<button type="button" class="btn" id="${id}" ${W.busy ? 'disabled' : ''}>${UI.icon('calculator')}${esc(label)}</button>`);
  function inputsPane(v) {
    if (W.tab === 'values') {
      const vars = v.variables.filter(x => x.kinds.includes('decision') || x.kinds.includes('money'));
      // 고온 로트의 값은 품질 기록에 이미 적혀 있는 것이다 — 지금 유온을 재어 정한 값으로 읽히지 않게 그 사실을 붙인다
      const from = x => x.id === 'claim' ? `지난 근무 때 기록된 고온 로트의 값 ${num(x.base, x.unit)}. 지금 유온으로 정해지는 값이 아닙니다.` : `지금 값 ${num(x.base, x.unit)} (업무 DB · ${SYSTEM[x.source.where.split(' · ')[0].replace(/^업무 DB /, '')] || x.source.where.split(' · ')[0]})`;
      return UI.section('업무 값', vars.map(x => UI.field({ label: `${x.label} (${plainUnits(x.unit)})`, hint: x.source.kind === '데이터' ? from(x) : `${x.source.kind} · ${x.source.where}`,
        input: `<input type="number" step="any" data-wi-var="${esc(x.id)}" value="${W.values[x.id] ?? ''}" placeholder="${esc(x.base ?? '')}">` })).join('')) +
        note('비운 칸은 지금 값 그대로 계산합니다.') + calc('wiTry', '다시 계산');
    }
    if (W.tab === 'rules') {
      const p = v.policy || { components: [], penalties: [] }, ids = new Set(v.cards.map(c => c.id));
      // 감점 규칙은 이 판단의 조치 후보에 걸리는 것만 고르게 한다 — 다른 업무(정기 정비 등)의 규칙은 바꿔도 순위가 그대로라 고장으로 읽힌다
      const opts = p.components.map(c => [`w:${c.key}`, `순위 항목 '${c.label}' 가중치 (기준 1배)`])
        .concat(p.penalties.filter(r => !r.applies || r.applies.some(id => ids.has(id))).map(r => [`p:${r.rule}`, `감점 규칙 '${ruleShort(r)}' 감점 (기준 ${r.penalty})`]));      // 고르기 줄에는 규칙 주석의 첫 문장만(주석 전문은 규칙 판단의 「적용한 규칙」에 있다)
      if (!W.ruleForm.target && opts[0]) W.ruleForm.target = opts[0][0];
      const pv = v.perspectives || { available: false, reason: '관점 정보가 없습니다', perspectives: [] };
      // B5 관점 중요도: 이름 · 지표 소속은 지식 그래프(Perspective ← Objective ← Measure)에서. 기준은 모두 1배
      const persp = !pv.available ? note(esc(pv.reason || ''), ' role="status"')
        : UI.section('관점 중요도', pv.perspectives.map(x => UI.field({ label: `${x.name} (배)`,
            hint: x.inUse ? '이 판단에 쓰인 지표: ' + x.measures.join(', ') : '이 판단에는 쓰이지 않는 관점입니다. 바꿔도 순위가 그대로입니다.',
            input: `<input type="number" step="any" min="${lim('perspectives')[0]}" max="${lim('perspectives')[1]}" data-wi-persp="${esc(x.id)}" value="${esc(W.perspForm[x.id] ?? '')}" placeholder="1">` })).join('')) +
          note('비우면 1배입니다. 0을 넣으면 그 관점의 점수를 세지 않습니다.') +
          foot(`<button type="button" class="btn" data-variant="outline" id="wiPersp" ${W.busy ? 'disabled' : ''}>관점 비중으로 다시 계산</button>`);
      return UI.section('규칙 하나',
        UI.field({ label: '바꿀 규칙', input: `<select id="wiRuleTarget">${opts.map(([k, l]) => `<option value="${esc(k)}" ${k === W.ruleForm.target ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select>` }) +
        UI.field({ label: '시험값', hint: `가중치는 ${lim('weights')[0]} ~ ${lim('weights')[1]}배, 감점은 ${lim('penalties')[0]} ~ ${lim('penalties')[1].toLocaleString('ko-KR')} 사이로 적습니다.`, input: `<input type="number" step="any" id="wiRuleValue" value="${esc(W.ruleForm.value)}">` })) +
        calc('wiRule', '다시 계산') + persp;
    }
    if (W.tab === 'weeks') {
      const f = W.weeksForm;
      const cardOpts = v.cards.filter(c => c.feasible).map(c => `<option value="${esc(c.id)}" ${c.id === f.card ? 'selected' : ''}>${esc(UI.idText(c.name))}</option>`).join('');
      const vars = [{ id: 'load_pct', label: '조치 부하 설정', unit: '%' }].concat(v.variables.filter(x => x.kinds.includes('weeks')));
      return UI.section('주별 예측',
        UI.field({ label: '조치', input: `<select id="wiWCard">${cardOpts}</select>` }) +
        UI.field({ label: '바꿀 값', input: `<select id="wiWVar">${vars.map(x => `<option value="${esc(x.id)}" ${x.id === f.variable ? 'selected' : ''}>${esc(x.label)} (${esc(plainUnits(x.unit))})</option>`).join('')}</select>` }) +
        UI.field({ label: '새 값', hint: '비우면 기준만 계산합니다.', input: `<input type="number" step="any" id="wiWValue" value="${esc(f.value)}">` }) +
        UI.field({ label: '기간 (주)', input: `<input type="number" min="${lim('weeks')[0]}" max="${lim('weeks')[1]}" id="wiWWeeks" value="${esc(f.weeks)}">`, hint: '조치가 정한 부하와 팬 속도에서 가동률 · 생산량 · 비용 · 이익을 한 주씩 계산합니다.' })) +
        calc('wiWeeks', '주별 계산');
    }
    return '';
  }

  /* ---------- 오른쪽: 결론과 숫자 넷 → 조치 후보별 순위와 손익 → 내역 · 1순위가 바뀌는 값 → 원문 접기 ---------- */
  function resultPane(v) {
    if (W.tab === 'weeks') return weeksResult(v);
    const n = trialCount(), topD = cardOf(v.top.decision), topM = cardOf(v.top.money);
    const cause = [UI.idText(v.cause && v.cause.name || ''), v.cause && v.cause.failureMode ? UI.idText(v.cause.failureMode) : '', v.asset, UI.dateTime(v.created)].filter(Boolean).join(' · ');
    // 결론 문장은 응답의 칸(판단 1순위 · 손익 1순위)으로 짓는다 — 두 순위가 같은 조치를 고르는지가 이 화면의 결론이다
    const nameD = cardName(v.top.decision), nameM = cardName(v.top.money), josa = (w, pair) => window.hydWords.josa(w, pair);
    const known = topM && topM.money && topM.money.total_won != null;      // 납기가 지났거나 업무 DB에 값이 없으면 손익을 계산하지 않는다(서버가 까닭을 준다 — v.notice · 후보의 money.missing)
    const says = !topD && !topM ? '실행할 수 있는 조치 후보가 없습니다.' : !known ? `판단 1순위는 「${nameD}」입니다. 손익은 계산하지 못했습니다.` : topD && topM && topD.id === topM.id ? `판단 순위와 손익 순위 모두 「${nameD}」${josa(nameD, '이/가')} 1순위입니다.`
      : `판단 1순위는 「${nameD}」, 손익 1순위는 「${nameM}」입니다.`;
    let html = `<section class="panel"><div class="panel-head"><div><div class="result-label">${UI.icon('sparkles')}결론</div><h2>${esc(nb(says))}</h2>${known && topD && topD.id !== topM.id ? '<p>정책 점수가 가장 높은 조치와 예상 손해가 가장 적은 조치가 다릅니다.</p>' : ''}<p>${esc(cause)}</p></div></div>` +
      `<dl class="turn-facts">${fact('판단 1순위', esc(nb(cardName(v.top.decision))))}${fact('손익 1순위', known ? esc(nb(cardName(v.top.money))) : '계산하지 못함')}` +
      `${fact('판단 1순위의 예상 손익', `<span class="num">${esc(won(topD && topD.money ? topD.money.total_won : null))}</span>${known && topD && topM.id !== topD.id ? `<small class="fact-note">손익 1순위는 ${esc(won(topM.money.total_won))}</small>` : ''}`)}` +
      `${fact('시험값', n ? `<span class="num">${n}</span><small>개 적용 중</small>` : '없음<small>기준 그대로</small>')}</dl>`;
    // 원본이 바뀌었으면 서버(agentsvc main)가 500 으로 거절해 이 응답이 오지 않는다(W3-25)
    const head = (n ? `<footer class="form-foot"><span class="muted" role="status">시험값 ${n}개를 적용한 결과입니다. 업무 DB와 지식의 값은 그대로입니다.</span><button type="button" class="btn" data-variant="outline" data-size="sm" id="wiReset">${UI.icon('rotate-ccw')}원래대로</button></footer>` : '') +
      (W.busy ? hydLive.waitHtml('다시 계산하는 중', { since: W.busySince, hint: '바꾼 시험값으로 순위와 손익을 다시 계산합니다.' }) : '');
    if (v.notice || head) html += `<div class="panel-sec">${v.notice ? hydEnt.saidAlert(v.notice, ' data-wi-notice') : ''}${head}</div>`;
    html += sec('조치 후보별 순위와 손익', n ? '위는 기준, 아래 굵은 글은 시험값' : `${v.cards.length}개`, compareTable(v));
    if (W.tab === 'money') html += cardDetail(v);
    if (W.tab === 'values') {
      const near = (W.bounds || []).filter(b => !b.variable.includes(':')).reduce((acc, b) => {
        const k = b.variable + b.kind; if (!acc[k] || Math.abs(b.value - b.base) < Math.abs(acc[k].value - acc[k].base)) acc[k] = b; return acc; }, {});
      html += sec('1순위가 바뀌는 값', '업무 값마다 가장 가까운 값', boundaryTable(Object.values(near)));
    }
    if (W.tab === 'rules') {
      const p = v.policy || { components: [], penalties: [] };
      html += sec('1순위가 바뀌는 값', '규칙마다', boundaryTable((W.bounds || []).filter(b => b.variable.includes(':')))) + perspectiveTable(v) +
        `<div class="panel-sec">${UI.fold('순위 점수의 계산식', `<dl class="kv">${p.components.map(c => `<dt>${esc(c.label)}</dt><dd><code>${esc(c.expr)}</code></dd>`).join('')}</dl>`)}</div>`;
    }
    return html + trialFoot(v) + '</section>';
  }
  // 결과 맨 아래 한 줄: 계산만 한 결과라는 것(승인 · 실행하지 않음). 서버의 까닭 문장(original.note)은 업무 DB와 지식을 바꾸지 않았다는 사실이다
  const trialFoot = v => `<div class="trial-foot">${UI.evaluationHtml(v, undefined, { raw: false })}${v.original && v.original.note ? note(esc(v.original.note.replace(/[.\s]*$/, '.'))) : ''}</div>`;

  // 규칙 주석의 첫 문장(마침표나 줄표 앞까지), 길면 줄인다
  const ruleShort = r => { const t = UI.ruleText(r), cut = t.split(/(?<=[.。])\s|\s—\s/)[0]; return cut.length > 60 ? cut.slice(0, 58) + '…' : cut; };
  // 손익 내역: 첫 화면에는 합계와 항목별 금액만 둔다(결론 먼저). 항목마다의 계산식과 출처는 그 아래 접기 안이다
  function moneyTable(m) {
    const value = i => i.value_won == null ? `<span class="muted">미확인${i.missing ? ' — ' + esc(plainUnits(i.missing)) : ''}</span>` : esc(won(i.value_won));
    return `<div class="table-container"><table class="table"><thead><tr><th>항목</th><th class="num">손익</th></tr></thead><tbody>${m.items.map(i => `<tr>
      <td>${esc(i.label)}</td><td class="num">${value(i)}</td></tr>`).join('')}` +
      `<tr><td><b>합계</b></td><td class="num"><b>${m.total_won == null ? '미확인' : esc(won(m.total_won))}</b></td></tr></tbody></table></div>` +
      note([esc(plainUnits(m.basis || '')), m.hours != null ? `기간 ${num(m.hours, '시간')}` : ''].filter(Boolean).join(' · ')) +
      UI.fold(`항목별 계산식과 출처<span class="muted">${m.items.length}개</span>`, `<div class="table-container"><table class="table"><thead><tr><th>항목</th><th>계산</th><th>출처</th></tr></thead><tbody>${m.items.map(i => `<tr>
      <td>${esc(i.label)}</td><td>${esc(plainUnits(i.formula || i.missing || ''))}</td><td class="muted">${sourceLines(i.sources)}</td></tr>`).join('')}</tbody></table></div>`);
  }

  // 1순위가 바뀌는 값: 무엇을 얼마로 바꾸면 1순위가 무엇이 되는지 한 줄씩, 줄 끝의 단추가 그 값으로 다시 계산한다
  function boundaryTable(list) {
    if (!W.bounds && W.boundsSince) return hydLive.waitHtml('1순위가 바뀌는 값을 찾는 중', { since: W.boundsSince, hint: '값을 하나씩 바꿔 가며 다시 계산해, 1순위가 바뀌는 값을 찾습니다.' });
    if (!W.bounds) return note(esc(W.boundsMsg || '1순위가 바뀌는 값이 아직 없습니다.'), ' role="status"');
    if (!list.length) return note('어느 값을 바꿔도 1순위가 그대로입니다.');
    // 글자까지 같은 줄(같은 값 · 같은 방향 · 같은 결과)은 한 번만 보인다 — 조치 후보마다 같은 경계가 따로 계산돼 온다
    const label = b => { const r = b.variable.startsWith('p:') && ((W.view || W.base).policy?.penalties || []).find(x => 'p:' + x.rule === b.variable); return r ? `감점 규칙 '${ruleShort(r)}' 감점` : b.label; };      // 감점 규칙은 왼쪽 고르기 칸과 같은 이름으로(서버 글은 규칙 주석 전문이다)
    const seen = new Set(); list = list.filter(b => { const k = [b.kind, b.label, b.base, b.value, b.direction, b.topAfterName].join('|'); if (seen.has(k)) return false; seen.add(k); return true; });
    return `<div class="table-container"><table class="table wi-bounds"><thead><tr><th>순위</th><th>바꾸는 값</th><th class="num">지금</th><th class="num">바뀌는 값</th><th>바뀐 1순위</th><th></th></tr></thead><tbody>${list.map(b => `<tr>
      <td>${esc(kindLabel[b.kind])}</td><td>${esc(label(b))}</td><td class="num" data-l="지금">${esc(num(b.base, b.unit))}</td><td class="num" data-l="바뀌는 값"><b>${esc(num(b.value, b.unit))} ${esc(b.direction)}</b></td><td data-l="바뀐 1순위">${esc(nb(b.topAfterName || '없음'))}</td>
      <td class="num"><button type="button" class="btn" data-variant="outline" data-size="sm" data-wi-bound="${W.bounds.indexOf(b)}">이 값으로 계산</button></td></tr>`).join('')}</tbody></table></div>`;
  }

  // 조치 하나의 손익 내역: 조치를 고르면 항목별 손익이 보이고, 계산식과 출처는 그 아래 접기에 있다
  function cardDetail(v) {
    const list = v.cards.slice().sort((a, b) => (a.decisionRank || 99) - (b.decisionRank || 99));
    const c = list.find(x => x.id === W.card) || list[0];
    if (!c) return '';
    const picks = `<div class="seg" role="group" aria-label="내역을 볼 조치">${list.map(x => `<button type="button" aria-pressed="${x.id === c.id}" data-wi-card="${esc(x.id)}">${esc(nb(UI.idText(x.name)))}</button>`).join('')}</div>`;
    const why = c.feasible ? (c.money.complete ? '' : '계산하지 못한 항목: ' + c.money.missing.join(', ')) : '규정에서 제외된 조치입니다. ' + c.excluded.map(x => UI.idText(x)).join(' · ');
    return sec('손익 내역', '조치를 골라 항목별로 봅니다', picks + note(esc(why)) + moneyTable(c.money));      // 1순위가 바뀌는 값은 「업무 값」 · 「규칙」 보기에 있다(그 값으로 바로 계산하는 자리)
  }

  function compareTable(v) {
    const base = Object.fromEntries((W.base.cards || []).map(c => [c.id, c]));
    // 바뀐 값은 기준 값 아래에 굵게 쌓는다(주별 표와 같은 꼴). 「기준 → 시험값」을 한 줄로 늘어놓으면 폭 1366에서 금액의 끝자리가 판 밖으로 잘려 −2,955,589원이 −295만이 아니라 −29만으로 읽혔다
    const arrow = (a, b, f) => a === b ? esc(f(b)) : `<span class="muted">${esc(f(a))}</span><b>${esc(f(b))}</b>`;
    const rank = r => r ? r + '순위' : '–';
    const list = v.cards.slice().sort((a, b) => (a.decisionRank || 99) - (b.decisionRank || 99));      // 1순위가 맨 위
    return UI.optionsTable(list.map(c => { const b = base[c.id] || {};
      return { rank: c.feasible && c.decisionRank ? c.decisionRank : '–', name: nb(UI.idText(c.name)), code: c.sopId, pick: c.id === v.top.decision, out: !c.feasible,
        note: b.decisionRank !== c.decisionRank ? `판단 순위 ${rank(b.decisionRank)}\u00a0→\u00a0${rank(c.decisionRank)}` : '',
        score: c.score, scoreHtml: !c.feasible ? esc(UI.t('chip.excluded')) : b.score !== c.score ? arrow(b.score, c.score, x => x == null ? '–' : Number(x).toFixed(2)) : null,
        extra: [arrow(b.moneyRank, c.moneyRank, rank), arrow(b.money && b.money.total_won, c.money.total_won, won)] }; }),
      { cls: 'wi-cards', scoreLabel: '정책 점수', extra: [{ label: '손익 순위', num: true }, { label: '예상 손익', num: true }] });
  }

  function perspectiveTable(v) {
    const pv = v.perspectives || { available: false, perspectives: [] };
    if (!pv.available) return '';
    const names = Object.fromEntries(pv.perspectives.map(p => [p.id, p.name]));
    const base = Object.fromEntries((W.base.cards || []).map(c => [c.id, c]));
    const cell = (c, pid) => { const x = (c.bscByPerspective || []).find(y => y.perspective === pid); return x ? `이득 ${num(x.gain)} · 손실 ${num(x.loss)}` : '–'; };
    const used = pv.perspectives.filter(p => p.inUse);
    const applied = Object.keys(W.policy.perspectives || {}).length ? Object.entries(W.policy.perspectives).map(([k, x]) => `${esc(names[k] || '관점')} ${num(x)}배`).join(' · ') : '';
    return sec('조치 후보별 관점 득실', applied ? '적용 중: ' + applied : '', `<div class="table-container"><table class="table"><thead><tr><th>조치</th>${used.map(p => `<th>${esc(p.name)}</th>`).join('')}<th class="num">성과 지표 점수</th></tr></thead><tbody>${v.cards.map(c => {
      const b = base[c.id] || {}, b0 = (b.scoreParts || {}).bsc, b1 = (c.scoreParts || {}).bsc;
      return `<tr><td>${esc(nb(UI.idText(c.name)))}</td>${used.map(p => `<td>${cell(c, p.id)}</td>`).join('')}<td class="num">${b0 === b1 ? esc(num(b1)) : `<span class="muted">${esc(num(b0))}</span> → <b>${esc(num(b1))}</b>`}</td></tr>`;
    }).join('')}</tbody></table></div>`);
  }

  // 주별: 이 보기의 결론은 「몇 주 뒤 얼마」다(판단 · 손익 1순위의 결론은 앞의 세 보기에 있다). 바꾼 값이 있으면 칸마다 기준 값 아래에 바꾼 값을 굵게 둔다 — 옆으로 늘어놓으면 이익 칸이 화면 밖으로 밀렸다
  function weeksResult(v) {
    const w = W.weeks;
    if (!w) return UI.empty('아직 주별로 계산한 결과가 없습니다', '왼쪽에서 조치와 바꿀 값을 고르고 [주별 계산]을 누릅니다.');
    const last = rows => rows && rows[rows.length - 1], josa = window.hydWords.josa;
    const b = last(w.base), c = last(w.changed), ch = w.change, name = nb(UI.idText(w.cardName));
    const diff = c && c.cum_profit_won != null && b.cum_profit_won != null ? c.cum_profit_won - b.cum_profit_won : null, money = x => x == null ? '미확인' : `${man(x)}만 원`;
    const to = ch && num(ch.value, ch.unit), of = ch && num(ch.base, ch.unit);
    const says = !c ? `「${name}」${josa(name, '을/를')} ${w.weeks}주 이어 가면 누적 이익이 ${money(b.cum_profit_won)}으로 예상됩니다.`
      : diff == null ? `${ch.label}${josa(ch.label, '을/를')} ${to}${josa(to, '으로/로')} 바꾼 ${w.weeks}주 누적 이익은 계산하지 못했습니다.`
      : diff === 0 ? `${ch.label}${josa(ch.label, '을/를')} ${to}${josa(to, '으로/로')} 바꿔도 ${w.weeks}주 누적 이익은 그대로입니다.`
      : `${ch.label}${josa(ch.label, '을/를')} ${to}${josa(to, '으로/로')} 바꾸면 ${w.weeks}주 누적 이익이 ${money(Math.abs(diff))} ${diff > 0 ? '늘어납니다' : '줄어듭니다'}.`;
    // 완화 조치는 원인이 남아 있어(고장 위험이 줄지 않음 — failure_p) 정한 설정이 끝까지 이어진다고 보고 계산한다. 그 설정이 문서 규칙의 한계를 넘는 가정인지는 서버가 가린다(w.beyond — whatif.py beyond_manual)
    const beyond = (w.beyond || []).map(x => hydEnt.saidAlert(plainUnits(x.text), ' data-wi-assume')).join('');
    const assume = beyond || !(b.failure_p > 0) ? beyond : note(`이 조치의 설정을 ${esc(w.weeks)}주 내내 유지한다고 보고 계산했습니다.`, ' data-wi-assume');
    let html = `<section class="panel"><div class="panel-head"><div><div class="result-label">${UI.icon('sparkles')}결론</div><h2>${esc(says)}</h2><p>${esc([v.asset, name, `${w.weeks}주`].join(' · '))}</p></div></div>` +
      `<dl class="turn-facts">${fact('기준 누적 이익', `<span class="num">${esc(money(b.cum_profit_won))}</span>`)}${fact('바꾼 값의 누적 이익', c ? `<span class="num">${esc(money(c.cum_profit_won))}</span>` : '없음<small>기준만 계산</small>')}` +
      `${fact('차이', c ? `<span class="num">${esc(diff > 0 ? '+' : '')}${esc(money(diff))}</span>` : '–')}${fact('바꾼 값', ch ? `${esc(to)}<small class="fact-note">${esc(ch.label)} · 기준 ${esc(of)}</small>` : '없음')}</dl>` +
      (assume || (w.missing && w.missing.length) ? `<div class="panel-sec">${assume}${w.missing && w.missing.length ? note(`값을 읽지 못한 항목: ${esc(w.missing.join(', '))}`, ' data-tone="danger" role="status"') : ''}</div>` : '');
    const cell = (r0, r1, k, f) => !r1 || r1[k] === r0[k] ? esc(f(r0[k])) : `<span class="muted">${esc(f(r0[k]))}</span><b>${esc(f(r1[k]))}</b>`;
    html += sec('주마다', `${c ? '위는 기준, 아래 굵은 글은 바꾼 값 · ' : ''}금액은 만 원`, `<div class="table-container"><table class="table wi-weeks"><thead><tr><th>주</th><th class="num">가동률</th><th class="num">생산량</th><th class="num">매출</th><th class="num">비용</th><th class="num">이익</th><th class="num">누적 이익</th></tr></thead><tbody>${w.base.map((r0, i) => {
      const r1 = w.changed && w.changed[i];
      return `<tr><td>${r0.week}주</td><td class="num">${cell(r0, r1, 'availability', x => num(x, '%'))}</td><td class="num">${cell(r0, r1, 'output', x => x == null ? '미확인' : num(Math.round(x), '개'))}</td>` +
        ['revenue_won', 'cost_won', 'profit_won', 'cum_profit_won'].map(k => `<td class="num">${cell(r0, r1, k, man)}</td>`).join('') + '</tr>';
    }).join('')}</tbody></table></div>`);
    const paths = (w.paths || []).map(p => `<li>${UI.icon('route')}<span>${esc(UI.idText(p.join(' → ')))}</span></li>`).join('');
    html += `<div class="panel-sec">` +
      UI.fold(`조치가 지표에 영향을 주는 경로<span class="muted">${(w.paths || []).length}개</span>`, paths ? `<ul class="evid">${paths}</ul>` : note('지식 지도에 이 조치의 영향 경로가 없습니다.')) +
      UI.fold(`계산에 쓴 값과 출처<span class="muted">${w.coefficients.length}개</span>`, `<div class="table-container"><table class="table"><thead><tr><th>이름</th><th class="num">값</th><th>출처</th></tr></thead><tbody>${w.coefficients.map(k => `<tr><td>${esc(k.label)}</td><td class="num">${k.value == null ? '규칙' : esc(num(k.value, k.unit))}</td>
        <td class="muted">${esc(k.kind)} · ${esc(plainUnits(k.source))}</td></tr>`).join('')}</tbody></table></div>`) + `</div>`;
    return html + trialFoot(v) + '</section>';
  }

  function wire() {
    const el = W.el, q = s => el.querySelector(s);
    q('#wiForm')?.addEventListener('submit', e => e.preventDefault());      // 칸에서 Enter 를 눌러도 화면이 새로 열리지 않게
    // 결과가 떠 있는 동안 설비 · 이상 패턴을 바꾸면 다시 그려, 오른쪽 결과가 앞서 계산한 것임을 알린다. 이상 패턴은 진단 대상인지에 따라 까닭과 단추가 바뀌므로 늘 다시 그린다
    q('#wiAsset')?.addEventListener('change', e => { W.asset = e.target.value; render(); });
    q('#wiPattern')?.addEventListener('change', e => { W.pattern = e.target.value; render(); });
    el.querySelector('[data-wi-pending]')?.addEventListener('click', e => { const b = e.target.closest('[data-wi-calc]'); if (b) calcBy(b.dataset.wiCalc); });
    q('#wiLoad')?.addEventListener('click', load);
    q('[data-retry]')?.addEventListener('click', () => { W.patternsError = W.assetsError = ''; if (W.assets && !W.assets.length) W.assets = null; mount(W.el); });      // 설비 · 이상 패턴 목록을 다시 읽는다
    el.querySelectorAll('[data-wi-card]').forEach(b => b.addEventListener('click', () => { W.card = b.dataset.wiCard; render(); }));
    q('#wiReset')?.addEventListener('click', reset);
    el.querySelectorAll('[data-wi-tab]').forEach(b => b.addEventListener('click', () => { W.tab = b.dataset.wiTab; W.msg = W.msgTitle = ''; render(); }));
    el.querySelectorAll('[data-wi-bound]').forEach(b => b.addEventListener('click', () => applyBoundary(Number(b.dataset.wiBound))));
    // 값은 칠 때마다(input) 상태에 담는다 — change(포커스를 뺄 때)만 쓰면 그 사이 다시 그리기가 친 값을 지웠다
    const both = (node, fn) => { node?.addEventListener('input', fn); node?.addEventListener('change', fn); };
    el.querySelectorAll('[data-wi-var]').forEach(i => both(i, () => {
      if (i.value === '') delete W.values[i.dataset.wiVar]; else W.values[i.dataset.wiVar] = Number(i.value);
      paintPending();
    }));
    q('#wiTry')?.addEventListener('click', retry);
    q('#wiRuleTarget')?.addEventListener('change', e => { W.ruleForm.target = e.target.value; paintPending(); });
    both(q('#wiRuleValue'), e => { W.ruleForm.value = e.target.value; paintPending(); });
    q('#wiRule')?.addEventListener('click', runRule);
    el.querySelectorAll('[data-wi-persp]').forEach(i => both(i, () => {
      if (i.value === '') delete W.perspForm[i.dataset.wiPersp]; else W.perspForm[i.dataset.wiPersp] = Number(i.value);
      paintPending();
    }));
    q('#wiPersp')?.addEventListener('click', runPersp);
    q('#wiWCard')?.addEventListener('change', e => { W.weeksForm.card = e.target.value; paintPending(); });
    q('#wiWVar')?.addEventListener('change', e => { W.weeksForm.variable = e.target.value; paintPending(); });
    both(q('#wiWValue'), e => { W.weeksForm.value = e.target.value; paintPending(); });
    both(q('#wiWWeeks'), e => { W.weeksForm.weeks = e.target.value; paintPending(); });
    q('#wiWeeks')?.addEventListener('click', runWeeks);
  }

  // 조치 후보의 근거(enterprise.js optionDetail)에 붙는 손익 표 — 접지 않는다. 합계가 머리에 있다
  function moneyHtml(m) {
    const rows = m.items.map(i => `<tr><td>${esc(i.label)}<p class="muted">${esc(plainUnits(i.formula || i.missing || ''))}</p></td>` +
      `<td class="num">${i.value_won == null ? '<span class="muted">미확인</span>' : esc(won(i.value_won))}</td><td class="muted">${sourceLines(i.sources)}</td></tr>`).join('');
    return `<h4 class="opt-money">예상 손익 <b class="num">${esc(won(m.total_won))}</b>${m.complete || m.total_won == null ? '' : ' <span class="muted">일부 미확인</span>'}</h4>` +
      `<div class="table-container"><table class="table"><thead><tr><th>항목 · 계산</th><th class="num">손익</th><th>출처</th></tr></thead><tbody>${rows}</tbody></table></div>` +
      `<p class="muted">${esc(plainUnits(m.basis || ''))} <a href="#/whatif">조건별 손익에서 값 바꿔 보기 →</a></p>`;
  }

  window.hydWhatif = { mount, show, failed, moneyHtml };
  // 셸(shell.js MOUNTS.whatif)이 #/whatif 를 처음 열 때 mount(#whatifView)를 부른다.
})();
