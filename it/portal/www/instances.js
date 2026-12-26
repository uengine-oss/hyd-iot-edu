/* 처리 건 — 목록 + 한 건. loaded after hitl.js · instanceSteps.js · flow.js · caseRecord.js · resultReport.js.
   사건 한 건의 경과 · AI 판단 · 내 승인 · 실행 · 결과를 이 화면 한 곳에서 본다(디자인기준 5-1, 본: process-gpt-lite 인스턴스 화면 — ProjectList · InstanceHeader · StepTimeline).
   process 서비스를 읽는다(주소는 layers.js API — 같은 출처):
     GET  /api/process/mode · /api/process/definitions/{id} · /api/instances?page=true(묶음마다 한 쪽씩) · /api/instances/{id}(+/graph) · /api/graph-projections · /api/todolist… · /api/decisions/{id}
     POST /api/todolist/{id}/select · reject-card · decision-preview (조치 후보 승인) · approve (사람 승인) · submit (폼) · human-response (질문 답) · 승인 재전달 · 폐기 · 단계 다시 하기 · 단계 닫기 · 실행 취소
   상태 의미는 ProcessGPT 와 같다: TODO 예정 → IN_PROGRESS 진행 중(내가 할 일) → SUBMITTED 제출됨(엔진 차례) → DONE · CANCELLED · PENDING.
   화면: 왼쪽 목록(.rows) — 묶음 셋(내가 할 일 → 진행 중 → 처리 완료 3건 + 「처리 완료 N건 더 보기」)과 맨 아래 접힌 「시스템 작업」 묶음 | 오른쪽 한 건:
     머리(이름 · 상태 알약 하나 · 보조 줄 「사건 · 시작 · n/m 단계 · 걸린 시간」 · 진행 막대 · 「…」) → 내가 할 일(.turn — 내가 할 일이 있을 때만) → 결과 카드(끝난 건) 또는 멈춘 단계 알림 →
     진행 상황 카드(세그먼트 「목록 / 흐름 그림」 — 목록은 caseRecord.js 의 단계 타임라인, 그림은 flow.js 의 bpmn-js) → 「…」 › 「자세한 기록」 접기(단계 표 원문 · 처리 건 값 · 복구 · 지식 지도 반영).
   단계 한 줄을 누르면 옆 판(caseRecord.js)에 그 단계의 판단 근거 · 실행 기록 · 받은 값과 넘긴 값 · 원문이 열린다.
   복구용 기능(단계 닫기 · 실행 취소 · 승인 재전달과 폐기 · 다시 수행 · 이전 조치의 영향 · 다시 평가)은 평소에는 「자세한 기록」의 「다시 수행 · 복구」에 있고,
   멈춘 단계가 있을 때(서버 attention)만 그 단계 아래로 올라온다. 쓰는 사람은 늘 담당자 한 명이고 모든 역할을 맡는다(inbox.js 머리말). */
(function () {
  const freshForm = () => ({ option: null, role: null, by: '', reason: '', fan: null, load: null, mode: null, review: null, needPreview: false, refused: false, cardFor: null });
  const page0 = () => ({ rows: [], more: false, before: null, extra: false });
  const I = { defNames: {}, defTimers: {}, defAgents: {}, defRoles: {}, timers: [], mode: null, taskSel: null, taskView: null, fieldValues: {}, fieldTask: null,
              instances: [], running: page0(), ended: page0(), jobs: page0(), found: page0(), counts: null, q: '', foundFor: null, sel: null, view: null, todo: [], dec: null, decId: null, asked: [],
              form: freshForm(), answer: { job: null, text: '' }, msg: '', busy: false, run: null, sig: null, listSig: null, pview: 'list', doneOpen: false, more: 'log', closing: null, eventsShown: 20,
              retryForm: {}, discardPreview: {}, gone: null,
              pmsg: {} };   // 복구 패널(단계 닫기 'close' · 승인 재전달 · 폐기 · 단계 다시 하기 = 그 작업 id)마다 따로 두는 오류 글 — 「내가 할 일」의 I.msg 와 섞이지 않는다
  const who = id => UI.roleName(id, I.view?.definition);
  // 복구 패널(다시 수행 · 실행 효과 · 보류 · 재전달 · 단계 닫기)의 담당자 기본값: 이 PC의 담당자 — 못 읽었으면 빈 칸(지어낸 기본 이름을 넣지 않는다)
  const actor = () => window.hydInbox?.me?.()?.id || '';
  // 사람이 처리할 단계인가 — 판정은 ui.js(hydCases.isHumanTask) 한 곳이다(목록의 「내가 할 일」 묶음 · 메뉴의 건수 점 · 홈 카드가 같은 식으로 센다)
  // 멈춘 단계(칸 stuck)는 할 일이지만 승인 · 입력 판을 여는 단계가 아니다 — 고른 건 맨 위의 「멈춤」 알림이 까닭과 할 수 있는 일을 말한다
  const isHuman = t => !t.stuck && hydCases.isHumanTask(t);
  const josa = (word, pair) => window.hydWords ? hydWords.josa(word, pair) : '';
  // 사건이 아닌 시스템 작업(질문 · 문서 추출 흐름): 목록의 줄은 서버가 준 kind, 처리 건 한 건은 ui.js(hydCases.isSystemJob)의 흐름 정의 id 로 가른다.
  // 목록은 맨 아래 접힌 「시스템 작업」 묶음에 두고, 묶음 셋과 홈 · 메뉴의 수에는 세지 않는다
  const isSystemJob = hydCases.isSystemJob;
  // 끝난 처리 건의 결과(정상 · 미달 · 반려 · 지연 · 입고 완료)를 상태 낱말 하나로 — 미달(ESCALATED) 종결도 「완료」로만 보이지 않게.
  // 결과 보고가 없는 건은 끝 이벤트의 이름이 결과다(「사람이 닫음」 · 「조치 전 해소」 — 결과 카드가 말하는 것과 같은 말. 그런 건을 「완료」라고 하지 않는다).
  // 끝 이벤트의 이름이 「끝」 · 「처리 완료」처럼 뜻 없는 말일 때만 상태 이름(완료 · 취소)으로 말한다
  function outcomeOf(inst) {
    if (!inst || inst.status === 'RUNNING') return null;
    const rep = inst.status === 'COMPLETED' && window.hydResultReport ? hydResultReport.fromValues(UI.valuesOf(inst)) : null;
    const end = String(inst.end_label || '').trim();
    if (!rep || !rep.verdict) return { label: inst.status === 'COMPLETED' && !UI.plainEnd(end) ? end : UI.status(inst.status), tone: 'neutral' };
    return { label: rep.label || (rep.verdict === 'ok' ? '정상' : rep.verdict === 'fail' ? '미달' : rep.verdict === 'rejected' ? '반려' : UI.status(inst.status)),
             tone: rep.verdict === 'ok' ? 'success' : rep.verdict === 'fail' ? 'danger' : 'neutral', verdict: rep.verdict };      // 반려는 실패가 아니라 사람이 내린 결정이다 — 무채색
  }
  // 이 처리 건에서 내가 할 일(질문 답 먼저, 그다음 승인 · 입력)
  const mineOf = pid => I.asked.find(t => t.proc_inst_id === pid) || I.todo.find(t => t.proc_inst_id === pid) || null;
  // 내가 할 일이 있는 처리 건의 상태 이름은 하나다 — 「내가 할 일」(질문 · 승인 · 입력을 「승인 대기」 · 「질문」으로 갈라 부르지 않는다. 무엇을 할지는 그 건의 「내가 할 일」 카드가 말한다).
  // 같은 것을 「내 차례」와 「내가 할 일」 두 이름으로 부르지 않는다(사용자 2026-11-20 「내 차례..? 이런표현도 체크해야하나?」)
  const turnWord = () => '내가 할 일';
  /* 처리 건 한 건의 상태 이름과 색 — 정본은 여기 하나다(window.hydInstances.stateOf). 다른 화면이 같은 사건의 상태를 보일 때 이 함수를 쓴다(다른 이름 · 다른 색의 사본을 만들지 않는다).
     x: 처리 건 행(GET /api/instances 의 한 줄 또는 GET /api/instances/{id} 의 instance — status · attention · variables_data · current_activity_ids · proc_def_id · proc_def_version)
     돌려주는 값: { label, tone } — tone 은 UI.chipText 의 것(danger 멈춤 · 미달 / mine 내가 할 일 / accent 진행 중 / success 정상 / neutral 반려 · 그 밖). 그리기: UI.chipText(s.label, s.tone)
     차례: 멈춤 > 내가 할 일(질문 · 승인 · 입력) > 진행 중(지금 단계가 AI 면 「AI 판단 중」) > 끝난 결과(결과 보고의 낱말 — 정상 · 미달 · 반려 …).
     turn=false 는 「내가 할 일」을 건너뛴 상태다 — 고른 건의 머리: 바로 아래 「내가 할 일」 카드가 그 말을 하므로 머리 알약은 그 건이 어디까지 왔는지를 말한다 */
  function stateOf(x, turn = true) {
    if (x.attention) return { label: String(x.attention.label || '멈춤').split(' — ')[0], tone: 'danger' };
    const t = turn && x.status === 'RUNNING' ? mineOf(x.proc_inst_id) : null;
    if (t) return { label: turnWord(t), tone: 'mine' };
    if (x.status === 'RUNNING' && I.asked.some(q => q.proc_inst_id === x.proc_inst_id)) return { label: '답을 기다림', tone: 'accent' };      // AI 가 물어 놓고 멈춰 있다 — 판단하는 중이 아니다
    if (x.status === 'RUNNING') return { label: aiNow(x) ? 'AI 판단 중' : UI.status(x.status), tone: 'accent' };
    const o = outcomeOf(x);
    return { label: o.label, tone: o.tone };
  }
  const stateChip = (x, turn = true) => { const s = stateOf(x, turn); return UI.chipText(s.label, s.tone); };
  // 끝난 건의 보조 줄에 덧붙일 말: 알약이 상태 이름(취소)인 건만 끝 이벤트의 이름 — 「끝」 같은 뜻 없는 이름은 적지 않는다.
  // 「처리 완료」는 묶음 머리가, 결과는 줄의 알약이 말한다(결과 보고가 없는 건의 알약은 끝 이벤트의 이름이다 — outcomeOf) — 알약과 같은 말을 또 적지 않는다
  function endText(x) {
    const o = outcomeOf(x); if (!o) return '';
    const end = String(x.end_label || '').trim();
    return !o.verdict && !UI.plainEnd(end) && end !== o.label ? end : '';
  }
  // 지금 단계가 AI 에이전트의 단계인가(그 흐름 정의에서 읽은 것 — 이름으로 짐작하지 않는다)
  const aiNow = x => { const ag = I.defAgents[`${x.proc_def_id}@${x.proc_def_version}`]; return !!ag && (x.current_activity_ids || []).some(id => ag.has(String(id).replace(/^task:/, ''))); };
  const typingIn = node => { const a = document.activeElement; return !!a && !!node && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && node.contains(a); };
  const moreOpen = () => !!document.getElementById('caseMore')?.open;

  /* ------------------------------------------------ load
     목록은 묶음마다 서버가 걸러 준 한 쪽씩 읽는다(GET /api/instances?page=true — kind=case|job · status=RUNNING|ENDED · q=찾는 말 → {instances, has_more, before, counts}).
     질문 · 문서 추출이 아무리 많아도 사건 처리 건이 밀려나지 않고, 오래된 건도 「더 보기」(before)로 끝까지 이어 읽는다. 묶음의 수는 서버가 센 것(counts)이다. */
  const WINDOW = 50;                                    // 한 쪽에 읽는 건수
  async function readPage(query) {
    const x = await getJ(API.process + '/api/instances?page=true&limit=' + (query.limit || WINDOW) + Object.entries(query).filter(([k, v]) => k !== 'limit' && v).map(([k, v]) => `&${k}=${encodeURIComponent(v)}`).join(''));
    if (!x || !Array.isArray(x.instances) || typeof x.has_more !== 'boolean') throw new Error('처리 건 목록의 응답 형식이 올바르지 않습니다. 흐름 엔진과 포털의 버전이 서로 다를 수 있습니다.');
    if (x.counts && !query.q) I.counts = x.counts;
    return x;
  }
  // 첫 쪽을 다시 읽었을 때: 첫 쪽이 덮는 줄은 새것으로 바꾸고, 그보다 오래된 줄(「더 보기」로 받아 둔 것)은 그대로 둔다
  function refill(b, x) {
    const fresh = new Set(x.instances.map(r => r.proc_inst_id)), last = x.instances.at(-1);
    const older = b.extra && x.has_more && last ? b.rows.filter(r => !fresh.has(r.proc_inst_id) && String(r.start_date || '') <= String(last.start_date || '')) : [];
    b.rows = x.instances.concat(older);
    if (!older.length) { b.more = x.has_more; b.before = x.before || null; b.extra = false; }
  }
  // 「더 보기」: 지금 가진 마지막 줄 뒤의 한 쪽을 이어 붙인다
  async function readMore(b, query) {
    if (b.busy || !b.more) return; b.busy = true; renderList();
    try { const x = await readPage({ ...query, before: b.before }), have = new Set(b.rows.map(r => r.proc_inst_id)); b.rows = b.rows.concat(x.instances.filter(r => !have.has(r.proc_inst_id))); b.more = x.has_more; b.before = x.before || null; b.extra = true; }
    catch (e) { UI.toast(`이전 처리 건을 읽지 못했습니다: ${e.message}`, { tone: 'neg' }); }
    finally { b.busy = false; I.listSig = null; await load(); }
  }
  async function readLists() {
    const q = I.q, jobs = I.jobsOpen || (I.view && I.view.instance.proc_inst_id === I.sel && isSystemJob(I.view.instance));
    const [running, ended, job, found] = await Promise.all([readPage({ kind: 'case', status: 'RUNNING' }), readPage({ kind: 'case', status: 'ENDED' }), jobs ? readPage({ kind: 'job' }) : null, q ? readPage({ q }) : null]);
    refill(I.running, running); refill(I.ended, ended); if (job) refill(I.jobs, job);
    if (found && q === I.q) { refill(I.found, found); I.foundFor = q; I.foundCount = Object.values(found.counts || {}).flatMap(x => Object.values(x)).reduce((n, x) => n + Number(x || 0), 0); }
  }
  async function load(force) {
    if (state.tab !== 'instances') return;
    // 읽는 중에 다시 읽기를 부르면 그 다음 읽기가 끝날 때 끝나는 약속을 돌려준다(누른 쪽이 새 화면을 기다릴 수 있게)
    if (I.loading) { I.reload = I.reload || force; return I.reloadDone || (I.reloadDone = new Promise(r => { I.reloadResolve = r; })); }
    I.loading = true;
    if (!I.loaded) { renderList(); renderDetail(); }      // 처음 읽는 동안: 빈 화면이 아니라 목록과 한 건의 뼈대(스켈레톤)
    const prevTask = I.taskView ? I.taskView.id : null;
    let loadErr = '';
    try {
    if (window.hydToolNames) await hydToolNames.load();
    try { I.mode = await getJ(API.process + '/api/process/mode'); } catch (e) { I.mode = { error: e.message }; }
    if (!I.mode || I.mode.error) {
      // 엔진이 답하지 않으면 마지막으로 읽은 목록과 처리 건은 그대로 두고 그 사실만 위에 말한다. 서명을 비워, 다시 이어진 첫 읽기에서 바뀐 것이 없어도 그린다
      I.sig = I.listSig = null; renderBanner();
      if (!I.loaded) { I.loaded = true; renderList(); renderDetail(); I.loaded = false; }
      return;
    }
    try { await readLists(); I.listError = ''; } catch (e) { I.listError = e.message; }
    { const seen = new Set(); I.instances = [I.running, I.ended, I.jobs, I.found].flatMap(b => b.rows).filter(x => !seen.has(x.proc_inst_id) && seen.add(x.proc_inst_id)); }
    // 목록 줄의 단계 · 역할 이름은 그 줄의 흐름 정의에서 읽는다(고른 건의 정의가 아니다). 정의 판본마다 한 번만 읽고, 못 읽으면 숨기지 않고 말한다
    const defKey = x => `${x.proc_def_id}@${x.proc_def_version}`;
    await Promise.all([...new Set(I.instances.filter(x => !(defKey(x) in I.defNames)).map(defKey))].map(async k => {
      const [id, version] = k.split('@');
      try {
        const d = await getJ(API.process + `/api/process/definitions/${encodeURIComponent(id)}?version=${encodeURIComponent(version)}`);
        I.defNames[k] = Object.fromEntries([...(d.activities || []), ...(d.events || [])].filter(a => a.name).map(a => [a.id, a.name]));
        const eps = Object.fromEntries((d.roles || []).map(r => [r.name, r.endpoint]));
        I.defRoles[k] = Object.fromEntries((d.roles || []).filter(r => r.endpoint && r.name).map(r => [r.endpoint, r.name]));
        I.defAgents[k] = new Set((d.activities || []).filter(a => { const ep = a.agent || eps[a.role] || ''; return ep === 'sys:agent' || /^agent:/.test(ep) || a.orchestration === 'cliagents'; }).map(a => a.id));
        // 기한 타이머(경계 이벤트) → 그 타이머가 붙은 단계와, 기한이 지나면 단계를 끝내는지(ends) 알리기만 하는지
        const host = new Map((d.activities || []).flatMap(a => (a.attachedEvents || []).map(e => [e, a.id])));
        I.defTimers[k] = Object.fromEntries((d.events || []).filter(e => e.attachedTo || host.has(e.id)).map(e => [e.id, { step: e.attachedTo || host.get(e.id), ends: e.cancelActivity !== false, span: e.timer }]));
      }
      catch (e) { loadErr = `흐름 정의 ${id} ${version}${window.hydWords.josa(String(version), '을/를')} 읽지 못했습니다: ${e.message}`; }
    }));
    // 담당 작업 목록을 못 읽으면 「지금 할 일이 없습니다」가 아니다 — 사유를 I.todoError 에 두고 지난 목록은 그대로 보인다
    let todoRows = [], todoError = '';
    try { todoRows = requireList(await getJ(API.process + '/api/todolist?status=IN_PROGRESS&people=true'), '담당 작업 목록'); } catch (e) { todoError = e.message; }
    // 처음 열면: 내가 할 일이 있는 건이 먼저 보인다. 없으면 목록의 첫 건
    if (!I.sel) {
      const first = todoError ? null : hydCases.mine(todoRows)[0];
      if (first) { I.sel = first.proc_inst_id; I.taskSel = first.id; }
      else { const x = I.running.rows[0] || I.ended.rows[0]; if (x) I.sel = x.proc_inst_id; }
    }
    // 고른 처리 건의 진행 중 작업은 전체 목록 한도와 상관없이 빠짐없이 읽는다(GET /api/todolist?proc_inst_id=…&status=IN_PROGRESS)
    if (I.sel && !todoError) {
      try {
        const mine = requireList(await getJ(API.process + '/api/todolist?proc_inst_id=' + encodeURIComponent(I.sel) + '&status=IN_PROGRESS'), '처리 건 작업 목록');
        const seen = new Set(todoRows.map(t => t.id));
        todoRows = todoRows.concat(mine.filter(t => t.proc_inst_id === I.sel && !seen.has(t.id)));
      } catch (e) { todoError = e.message; }
    }
    I.todoError = todoError;
    if (!todoError) { I.todoRows = todoRows; I.todo = todoRows.filter(isHuman); I.asked = todoRows.filter(t => t.draft_status === 'HUMAN_ASKED'); I.timers = todoRows.filter(t => t.due_date && !isHuman(t)); }
    // Polling must not erase the snapshot used by an already visible action.
    // A click can render synchronously while any of these requests is waiting.
    let nextView = null, nextViewErr = null;
    if (I.sel) {
      try { nextView = await getJ(API.process + '/api/instances/' + encodeURIComponent(I.sel)); }
      catch (e) {
        nextViewErr = e.message;
        // 없는 건(4xx)이 아니라 잠깐 못 읽은 것이면 마지막으로 읽은 내용을 남기고 그 사실을 위에 말한다
        if (!(e.status >= 400 && e.status < 500) && I.view && I.view.instance.proc_inst_id === I.sel) nextView = I.view;
      }
    }
    I.view = nextView; I.viewErr = nextViewErr;
    // 지식 지도 반영(그래프 질의 · 반영 대기)은 「자세한 기록」의 그 보기를 열어 둔 때만 읽는다(2초마다 Neo4j 질의를 하지 않게, W1-20)
    if (I.more === 'graph' && moreOpen() && I.sel) {
      const [graph, projection] = await Promise.all([
        getJ(API.process + '/api/instances/' + encodeURIComponent(I.sel) + '/graph').catch(e => ({ error: e.message })),
        getJ(API.process + '/api/graph-projections').catch(e => ({ error: e.message }))]);
      I.graph = graph; I.caseProjection = projection;
    } else { I.graph = null; I.caseProjection = null; }
    const task = I.todo.find(t => t.id === I.taskSel && t.proc_inst_id === I.sel) || I.todo.find(t => t.proc_inst_id === I.sel);
    let nextTaskView = null, taskViewError = '';
    if (task) { try { nextTaskView = await getJ(API.process + '/api/todolist/' + encodeURIComponent(task.id)); } catch (e) { taskViewError = e.message; } }
    I.taskView = nextTaskView; I.taskViewError = taskViewError;
    const nextTask = I.taskView ? I.taskView.id : null;
    // 단계가 바뀌면 폼을 비운다: 앞사람이 고른 안 · 적은 사유가 다음 사람의 칸에 남지 않게(두 사람이 차례로 승인하는 흐름은 판단이 같다)
    if (nextTask !== prevTask) { I.msg = ''; I.form = freshForm(); }
    if (nextTask) I.gone = null;
    if (loadErr) I.msg = loadErr;
    const selectTask = I.taskView && I.taskView.tool === 'formHandler:select_card' ? I.taskView : null;
    let decId = null, decIdError = '';
    if (selectTask) { try { decId = await decisionIdOf(selectTask); } catch (e) { decIdError = '이 단계의 조치 후보를 찾지 못했습니다: ' + e.message; } }
    if (decId !== I.decId) { I.decId = decId; I.dec = null; I.form = freshForm(); }
    // 조치 후보를 못 읽으면 「불러오는 중」으로 남지 않는다 — 사유를 I.decError 에 둔다(다음 다시 읽기에서 또 시도)
    if (I.decId && !I.dec) { try { I.dec = await getJ(API.process + '/api/decisions/' + encodeURIComponent(I.decId)); I.decError = ''; } catch (e) { I.dec = null; I.decError = e.message; } }
    else if (!I.decId) I.decError = decIdError;
    I.loaded = true;
    settle();                                      // 보낸 요청의 답이 아직이어도, 읽은 처리 건에서 그 단계가 끝나 있으면 여기서 끝난 것으로 말한다
    // 변경 서명은 화면에 쓰는 값만 담는다. 목록(탭 · 목록)과 고른 처리 건(내가 할 일 · 한 건)을 나눠, 다른 처리 건만 바뀌면 목록만 다시 그린다 —
    // 지금 쓰고 있는 폼은 그대로 둔다(결함: 15초마다 · 다른 처리 건 이벤트마다 폼이 지워짐).
    const row = x => [x.proc_inst_id, x.status, x.current_activity_ids, x.proc_inst_name, x.attention, x.end_label, x.repeats && x.repeats.count];
    const listSig = JSON.stringify([I.doneOpen, I.jobsOpen, I.q, I.foundFor, I.counts, [I.running, I.ended, I.jobs, I.found].map(b => [b.more, b.rows.map(row)]), I.todo.map(t => [t.id, t.proc_inst_id, t.status, t.user_id, dueOf(t), lateOf(t)]),
      I.asked.map(t => [t.id, t.draft_status]), (I.todoRows || []).filter(hydCases.isStuckTask).map(t => [t.id, t.stuck]), I.sel, I.taskSel, I.todoError, I.listError, UI.namesVersion]);
    const sig = JSON.stringify([I.sel, I.taskSel, I.taskView, I.asked.filter(t => t.proc_inst_id === I.sel).map(t => [t.id, t.draft_status]),
      I.view && I.view.workitems.map(w => [w.id, w.status, w.draft_status, w.log, w.retry, w.due_date]), I.view && [I.view.approval_turn, I.view.repeats, I.view.taken_over],
      I.view && (I.view.approvals || []).map(a => [a.todo_id, a.status, a.attempts, a.error]), I.view && I.view.attention, I.dec && I.dec.state, I.decError, I.taskViewError, I.msg, I.pmsg, I.gone, plantSig(),
      I.view && [I.view.events.length, I.view.events.at(-1)?.id], I.view && I.view.instance.variables_data, I.view && [I.view.instance.status, I.view.instance.end_label],   // 이벤트는 개수 · 마지막 id 만(1500줄 전체를 2초마다 문자열로 만들지 않는다)
      I.viewErr, I.view && window.hydResultReport && hydResultReport.nowKey(I.view), I.graph && (I.graph.error || I.graph.graph || 'none'), I.graph && I.graph.projection, caseSig(I.caseProjection), I.more, moreOpen(), I.eventsShown, I.pview, UI.namesVersion]);
    feedRecord();                                  // 진행 상황은 2초 다시 읽기를 그때그때 받는다(이벤트 · 상태) — 스스로 바뀐 줄만 고친다
    updateKnowledgeChecked();                      // 지식 대조 시각(15초마다 바뀜)은 그 줄만 고친다
    if (!force && sig === I.sig && listSig === I.listSig) return;
    const detail = force || sig !== I.sig;
    I.sig = sig; I.listSig = listSig;
    // 글을 쓰는 중인 자리(「내가 할 일」 카드 · 복구 폼 · 단계 아래의 사유 칸)는 다시 그리지 않는다 — 칸을 통째로 바꾸면 한글 조합이 끊긴다(W1-21).
    // 건너뛴 자리가 있으면 서명을 비워 두어 칸을 떠난 뒤 다음 읽기(2초)에서 그린다
    let held = false;
    keepFocus(() => { renderBanner(); renderList(); if (detail) held = renderDetail(); });
    if (held) I.sig = null;
    } finally {
      I.loading = false;
      const done = I.reloadResolve; I.reloadDone = null; I.reloadResolve = null;
      if (I.reload) { I.reload = false; load(true).finally(() => done && done()); }
      else if (done) done();
    }
  }
  // 반영 상태 중 화면에 보이는 값만(대기 수 · 처리기 실행 · 오류). knowledge.last_checked(15초마다 바뀌는 대조 시각)는 넣지 않는다
  const caseSig = c => c && [c.error || null, c.pending, c.worker_running, (c.items || []).filter(x => x.last_error).map(x => [x.kind, x.source_id, x.last_error]), c.knowledge ? [!!c.knowledge.last_checked, c.knowledge.last_error || null] : null];
  const knowledgeChecked = c => c && c.knowledge && c.knowledge.last_checked ? UI.dateTime(new Date(c.knowledge.last_checked * 1000).toISOString()) : '아직 맞춰 보지 않음';
  function updateKnowledgeChecked() { document.querySelectorAll('[data-knowledge-checked]').forEach(x => { const t = knowledgeChecked(I.caseProjection); if (x.textContent !== t) x.textContent = t; }); }
  // 다시 그릴 때 입력 중이던 칸의 포커스 · 커서를 되돌린다(값은 각 폼이 상태에 담아 다시 그린다)
  function focusKey(x) {
    if (x.id) return '#' + CSS.escape(x.id);
    const attrs = [...x.attributes].filter(a => a.name.startsWith('data-')).map(a => `[${a.name}="${CSS.escape(a.value)}"]`).join('');
    return attrs ? x.tagName.toLowerCase() + attrs : null;
  }
  function keepFocus(fn) {
    const root = document.getElementById('view-instances') || document.body, a = document.activeElement;
    const key = a && a !== document.body && root.contains(a) && /^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(a.tagName) ? focusKey(a) : null;
    let caret = null;
    try { caret = a && typeof a.selectionStart === 'number' ? [a.selectionStart, a.selectionEnd] : null; } catch (_) { caret = null; }
    fn();
    if (!key || (document.activeElement === a && a.isConnected)) return;
    const next = root.querySelector(key);
    if (!next || next.disabled || next.type === 'hidden') return;
    next.focus({ preventScroll: true });
    if (caret && next.setSelectionRange) { try { next.setSelectionRange(...caret); } catch (_) { /* number 칸 등 커서 없는 칸 */ } }
  }
  const vars = inst => UI.valuesOf(inst);
  async function decisionIdOf(task) {
    if (I.view && I.view.instance.proc_inst_id === task.proc_inst_id) return vars(I.view.instance).decision_id || null;
    return vars((await getJ(API.process + '/api/instances/' + encodeURIComponent(task.proc_inst_id))).instance).decision_id || null;   // 실패는 부르는 쪽이 I.decError 로 보인다
  }

  /* ------------------------------------------------ 연결 실패 알림 */
  // 흐름 엔진이 답하지 않거나 고른 처리 건을 잠깐 못 읽었을 때: 까닭과, 아래에 보이는 것이 언제 것인지. 이어지면 스스로 사라진다
  function renderBanner() {
    const b = $('#instBanner'), down = !I.mode ? null : I.mode.error || (I.view && I.viewErr) || null;
    b.innerHTML = down ? UI.errorBlock(I.mode.error ? UI.t('inst.noConn') : '처리 건을 새로 읽지 못했습니다', `${down}${I.loaded && I.view ? ' — 아래는 마지막으로 읽은 내용입니다. 다시 연결되면 자동으로 새로 읽습니다' : ''}`, { retry: true }) : '';
    b.querySelector('[data-retry]')?.addEventListener('click', () => load(true));
  }
  // 그 단계에 붙은 기한 타이머 가운데 가장 이른 것 → { at, ends(기한이 지나면 단계를 끝내는가) }. 없으면 null — 타이머도 진행 중 작업 행으로 같은 목록에 온다
  function dueOf(t) {
    const inst = I.instances.find(x => x.proc_inst_id === t.proc_inst_id), timers = inst ? I.defTimers[`${inst.proc_def_id}@${inst.proc_def_version}`] || {} : {};
    return I.timers.filter(r => r.proc_inst_id === t.proc_inst_id && timers[r.activity_id]?.step === t.activity_id).map(r => ({ at: r.due_date, ends: timers[r.activity_id].ends })).sort((a, b) => a.at.localeCompare(b.at))[0] || null;
  }
  // 지연 알림이 이미 나간 단계의 그 기한(알리기만 하는 타이머는 울리면 끝나 진행 중 목록에서 사라진다 — 단계가 시작한 때와 흐름에 적힌 길이로 안다). 늦지 않았으면 null.
  // 사람 단계의 기한은 벽시계다(engine.timer_scale)
  const spanMs = t => { const m = /^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:([\d.]+)S)?)?$/.exec(String(t || '')); return m ? ((+m[1] || 0) * 86400 + (+m[2] || 0) * 3600 + (+m[3] || 0) * 60 + (+m[4] || 0)) * 1000 : 0; };
  function lateOf(t) {
    if (dueOf(t) || !t.start_date) return null;
    const inst = I.instances.find(x => x.proc_inst_id === t.proc_inst_id), timers = inst ? I.defTimers[`${inst.proc_def_id}@${inst.proc_def_version}`] || {} : {};
    const at = Object.values(timers).filter(x => x.step === t.activity_id && !x.ends && spanMs(x.span)).map(x => Date.parse(t.start_date) + spanMs(x.span)).filter(x => x <= Date.now()).sort((a, b) => b - a)[0];
    return at ? new Date(at).toISOString() : null;
  }
  // 「승인 3분 늦음」 — 기한이 지나면 남은 시간이 있던 자리에 늦은 시간이 온다. 시각은 1초마다 updateApprovalClock 이 고친다
  const lateMark = (at, tool, cls = 'late') => `<span class="${cls}" data-over data-approval-late="${esc(at)}" data-late-word="${tool && !/^formHandler:(select_card|approve)$/.test(tool) ? '처리' : '승인'}"></span>`;
  // 다른 처리 건 · 단계를 고르면 지난 단계의 오류 · "이미 처리됨" 안내를 지운다
  function pick(sel, taskSel) {
    if (sel !== I.sel || taskSel !== I.taskSel) { I.msg = ''; I.gone = null; }
    I.sel = sel; I.taskSel = taskSel; load(true);
  }
  // 거절된 요청: 서버가 4xx 로 거절하면 단계가 이미 닫혔을 수 있다 — 다시 읽은 뒤 단계가 없으면 패널 자리에 이 안내를 남긴다
  function refused(task, e, what) {
    I.msg = e.message;
    if (e.status >= 400 && e.status < 500) I.gone = { inst: task.proc_inst_id, task: task.id, title: `이미 처리된 ${what}입니다`, text: e.message };
  }

  /* ------------------------------------------------ 목록(본: process-gpt-lite ProjectList): 묶음 셋 — 내가 할 일 → 진행 중 → 처리 완료 3건 + 「처리 완료 N건 더 보기」.
     한 줄 = 이름 · 오른쪽 끝 상태 알약 하나 · 보조 줄(설비 · 지금 단계 · 기한 · 시작 시각). 끝난 줄은 옅게([data-done]).
     설비는 이름 끝이 아니라 보조 줄의 첫머리에 둔다 — 이름이 길면 끝이 잘리는데, 하필 어느 설비인지가 잘려 나갔다(「쿨러 경보 처리 (다시 판단) HYD…」).
     「내가 할 일」 묶음의 한 줄은 사람이 처리할 단계 하나다(에이전트의 질문 먼저, 멈춘 단계는 맨 뒤) — 줄에 그 단계와 맡은 역할이 보이고, 상태 알약은 멈춘 것에만 단다(그 밖은 묶음 머리가 같은 말을 한다).
     찾는 말을 적으면(번호 · 이름 · 설비 · 경보 번호) 묶음 대신 찾은 줄만 최근 것부터 보인다. 찾기 칸은 처리 건이 열 건을 넘을 때만 둔다 */
  const DONE_SHOWN = 3, FIND_FROM = 10;
  const sameDay = (a, b) => a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
  // 오늘 것은 시각만, 그 밖은 날짜와 시각
  const shortTime = t => { const d = new Date(t); return isNaN(d) ? '' : sameDay(d, new Date()) ? d.toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hour12: false }) : UI.dateTime(t); };
  const againText = r => r && r.count ? `같은 경보 ${r.count}번 더 울림` : '';
  // 처리 건 이름(「냉각 긴급 대응 HYD-01」)을 흐름 이름과 설비로 — 이름이 그 설비로 끝날 때만 떼어 낸다(질문 · 문서 이름은 그대로)
  function nameParts(x) { const name = String(x.proc_inst_name || '이름 없는 처리 건'), asset = String(vars(x).asset || ''); return asset && name.endsWith(' ' + asset) ? [name.slice(0, -asset.length - 1), asset] : [name, '']; }
  function rowHtml(x, task) {
    const names = I.defNames[`${x.proc_def_id}@${x.proc_def_version}`] || {};
    const step = task ? UI.flowName(task.activity_name)
      : x.attention ? (x.attention.steps || []).map(s => UI.flowName(typeof s === 'string' ? s : s.name)).join(' · ')
      : x.status === 'RUNNING' ? (x.current_activity_ids || []).map(id => UI.flowName(names[id] || id.replace(/^task:|^ev:/, ''))).join(' · ') : '';
    const due = task ? dueOf(task) : null;
    const role = task && !task.stuck ? (I.defRoles[`${x.proc_def_id}@${x.proc_def_version}`] || {})[task.user_id] || UI.who(task.user_id) : '';
    const [title, asset] = nameParts(x);
    const bits = [asset, step ? `${step} 단계` : '', role && !step.includes(role) ? role : '', due ? `${due.ends ? '기한' : '지연 알림'} ${shortTime(due.at)}` : '',
      x.start_date ? `${shortTime(x.start_date)} 시작` : '', x.status === 'RUNNING' ? againText(x.repeats) : endText(x)].filter(Boolean);
    const chip = task ? task.stuck ? UI.chipText('멈춤', 'danger') : '' : stateChip(x), late = task ? lateOf(task) : null, parts = bits.map(b => `<span class="nowrap">${esc(b)}</span>`);
    if (late) parts.unshift(lateMark(late, task.tool, 'nowrap'));
    return `<span class="row-title">${esc(title)}</span>${chip}<span class="row-meta">${parts.map((t, i) => (i < parts.length - 1 ? t.replace(/<\/span>$/, ' ·</span>') : t)).join(' ')}</span>`;      // 가운뎃점은 앞말에 붙는다 — 줄이 「· 00:03 시작」으로 시작하지 않게
  }
  const sums = () => I.counts ? hydCases.tally(I.counts, I.todoRows || []) : { open: 0, done: 0, jobs: 0 };      // 묶음 머리의 수(서버가 센 것) — 홈과 같은 함수
  function findBox() {
    const side = $('#instList').parentElement; let box = side.querySelector('#instFind');
    const need = !!I.q || sums().open + sums().done > FIND_FROM;
    if (!box && need) {
      box = el('div', '', `<input type="search" class="input" id="instFindText" placeholder="이름 · 설비 · 번호로 찾기" aria-label="처리 건 찾기" autocomplete="off">`); box.id = 'instFind';
      side.insertBefore(box, $('#instList'));
      let timer = 0;
      box.firstElementChild.addEventListener('input', e => { clearTimeout(timer); timer = setTimeout(() => { const q = e.target.value.trim(); if (q === I.q) return; I.q = q; I.found = page0(); I.foundFor = null; renderList(); load(true); }, 300); });
    }
    if (box) box.hidden = !need;
  }
  function renderList() {
    const box = $('#instList');
    if (!I.loaded) { box.innerHTML = '<div class="sk-row"><div class="skeleton sk-line" style="width:60%"></div><div class="skeleton sk-line" style="width:85%"></div></div>'.repeat(3); return; }
    if (I.mode && I.mode.error && !I.instances.length) { box.innerHTML = ''; return; }
    findBox();
    const top = box.scrollTop;
    box.innerHTML = '';
    if (I.listError) {
      box.innerHTML = UI.errorBlock('처리 건 목록을 읽지 못했습니다', I.listError + (I.instances.length ? ' — 아래는 마지막으로 읽은 목록입니다' : ''), { retry: true, cls: 'compact' });
      box.querySelector('[data-retry]')?.addEventListener('click', () => load(true));
    }
    const group = (name, n) => box.appendChild(el('div', 'rows-group', `${esc(name)}<span class="num">${esc(n)}</span>`));
    const add = (on, x, html, onPick, data = {}) => {
      const it = document.createElement('button');
      it.type = 'button'; it.className = 'row'; it.innerHTML = html;
      if (on) it.setAttribute('aria-current', 'true');
      if (isSystemJob(x)) it.dataset.job = '';
      if (x.status !== 'RUNNING') it.dataset.done = '';
      Object.assign(it.dataset, data);
      it.addEventListener('click', onPick);
      box.appendChild(it);
    };
    const row = x => add(x.proc_inst_id === I.sel, x, rowHtml(x), () => pick(x.proc_inst_id, null), { inst: x.proc_inst_id });
    // 묶음 맨 아래의 글 단추 하나. busy 면 읽는 중이라 말한다
    const more = (html, fn, busy) => { const m = el('div', 'rows-more', busy ? `<span class="muted">${esc(UI.t('loading'))}</span>` : html); m.querySelector('button')?.addEventListener('click', fn); box.appendChild(m); };
    const next = (b, query, attr, what) => { if (b.more) more(`<button type="button" class="more-link" ${attr}>${esc(what)} 더 보기</button>`, () => readMore(b, query), b.busy); };
    if (I.q) {
      if (I.foundFor !== I.q) { if (!I.listError) box.insertAdjacentHTML('beforeend', UI.loading('찾는 중', 'compact')); return; }
      if (!I.found.rows.length) { box.insertAdjacentHTML('beforeend', UI.empty('찾은 처리 건이 없습니다', '이름 · 설비 · 처리 건 번호 · 경보 번호로 찾을 수 있습니다', 'compact')); return; }
      group('찾은 처리 건', I.foundCount); I.found.rows.forEach(row); next(I.found, { q: I.q }, 'data-found-more', '오래된 것');
      box.scrollTop = top; return;
    }
    // ① 내가 할 일: 담당 작업 목록을 못 읽으면 「없음」이 아니다 — 까닭과 마지막으로 읽은 목록
    if (I.todoError) {
      box.insertAdjacentHTML('beforeend', UI.errorBlock('내가 할 일을 읽지 못했습니다', I.todoError + (I.todo.length || I.asked.length ? ' — 아래는 마지막으로 읽은 목록입니다' : ''), { retry: true, cls: 'compact' }));
      box.lastElementChild.querySelector('[data-retry]')?.addEventListener('click', () => load(true));
    }
    // 무엇이 「내가 할 일」인지는 ui.js hydCases 가 정한다 — 메뉴의 건수 점 · 홈의 단계 카드가 같은 함수로 센다
    const tasks = hydCases.mine(I.todoRows || []), mine = new Set(tasks.map(t => t.proc_inst_id));
    if (tasks.length) group(turnWord(), tasks.length);
    tasks.forEach(t => {
      const x = I.instances.find(r => r.proc_inst_id === t.proc_inst_id) || (I.view?.instance.proc_inst_id === t.proc_inst_id ? I.view.instance : null) || { proc_inst_id: t.proc_inst_id, proc_inst_name: t.proc_inst_name, proc_def_id: t.proc_def_id, status: 'RUNNING' };
      add(t.proc_inst_id === I.sel && (!I.taskView || I.taskView.id === t.id || t.draft_status === 'HUMAN_ASKED'), x, rowHtml(x, t), () => pick(t.proc_inst_id, t.id), { inst: t.proc_inst_id, todoTask: t.id });
    });
    // ② 진행 중: 멈춘 건 먼저, 그다음 서버가 준 차례(최근 것부터). 「내가 할 일」 묶음에 있는 건은 또 적지 않는다
    const running = I.running.rows.filter(x => !mine.has(x.proc_inst_id)), open = running.filter(x => x.attention).concat(running.filter(x => !x.attention));
    if (open.length) group('진행 중', I.running.more ? Math.max(open.length, sums().open) : open.length);
    open.forEach(row);
    next(I.running, { kind: 'case', status: 'RUNNING' }, 'data-running-more', '진행 중');
    // ③ 처리 완료: 접은 채로는 3건과 지금 고른 건. 펴면 최근 것부터 이어서 읽는다. 묶음 머리의 수는 접었든 폈든 끝난 사건 처리 건 전부다(서버가 센 것)
    const done = I.ended.rows, total = Math.max(done.length, sums().done), head = I.doneOpen ? done : done.slice(0, DONE_SHOWN);
    const chosen = I.view && I.view.instance.proc_inst_id === I.sel && I.view.instance.status !== 'RUNNING' && !isSystemJob(I.view.instance) ? done.find(x => x.proc_inst_id === I.sel) || I.view.instance : null;
    const shown = !chosen || head.some(x => x.proc_inst_id === I.sel) ? head : I.doneOpen ? head.concat([chosen]) : head.slice(0, DONE_SHOWN - 1).concat([chosen]);
    if (total) group('처리 완료', total);
    shown.forEach(row);
    if (!I.doneOpen && total > shown.length) more(UI.moreButton(total - shown.length, 'data-done-more', { what: '처리 완료', unit: '건' }), () => { I.doneOpen = true; renderList(); });
    else if (I.doneOpen) next(I.ended, { kind: 'case', status: 'ENDED' }, 'data-done-next', '이전 처리 완료');
    // ④ 시스템 작업(질문하기 · 문서 추출처럼 다른 화면이 연 처리 건): 맨 아래에 접어 둔다 — 진행 중이든 끝났든 이 한 묶음이고, 위 묶음 셋의 수에 들지 않는다.
    // 그 화면의 「처리 건에서 보기」로 온 건이 이 안에 있으면 편 채로 그린다(접힌 안에 고른 줄이 숨지 않게)
    const jobs = I.jobs.rows.filter(x => !mine.has(x.proc_inst_id)), jobTotal = sums().jobs;
    if (I.jobsOpen || jobs.some(x => x.proc_inst_id === I.sel)) { if (jobs.length || jobTotal) { group('시스템 작업', Math.max(jobs.length, jobTotal)); jobs.forEach(row); if (!jobs.length) more('', null, true); else next(I.jobs, { kind: 'job' }, 'data-jobs-next', '이전 시스템 작업'); } }
    else if (jobTotal) more(UI.moreButton(jobTotal, 'data-jobs-more', { what: '시스템 작업', unit: '건' }), () => { I.jobsOpen = true; renderList(); load(true); });
    // 처리 건이 하나도 없으면 목록 칸은 비워 둔다 — 「아직 없습니다」와 그 일을 하는 단추는 오른쪽 칸이 한 번만 말한다(같은 말을 두 칸에 두지 않는다)
    box.scrollTop = top;
    // 목록이 잘리는 폭에서도 고른 줄이 보이게
    const cur = box.querySelector('.row[aria-current="true"]');
    if (cur && box.scrollHeight > box.clientHeight && I.shownSel !== I.sel) { const d = cur.getBoundingClientRect().top - box.getBoundingClientRect().top; if (d < 0 || d + cur.offsetHeight > box.clientHeight) box.scrollTop = Math.max(0, box.scrollTop + d - 8); }
    I.shownSel = I.sel;
    updateApprovalClock();
  }

  /* ------------------------------------------------ 내가 할 일 판 (디자인 기준 5-1 2번, 키트 .turn): 물음 한 문장 · 승인하면 일어나는 일 · 판단에 쓸 숫자 넷 · 단추 줄.
     제품색 면은 이 판 하나뿐이다. 다른 안과 그 손익 · 점수 근거는 [다른 안 고르기]를 눌렀을 때만 판 안에 펼친다. 사유 칸은 반려할 때와 다른 안을 고를 때, 두 번째 승인일 때만 나온다. */
  // 판의 틀(키트 .turn): 머리(아이콘 칸 · 「내가 할 일 · 승인」 · 기한 · 물음 한 문장 · 까닭) → 판단에 쓸 숫자(최대 넷) → (펼친 것) → 단추 줄(오른쪽 끝에 어느 역할로 기록되는지) → 까닭 한 줄
  // facts: [[이름, 값, 단위]] · late: 기한 줄(clockLine) · who: 「운전원 역할로 기록됩니다」
  // msg: 막힌 까닭 · 서버가 거절한 까닭(빨간 글) · note: 알아 둘 것(보통 글)
  // 앞 AI 단계가 남긴 알림 가운데 「결과 글」에 대한 것(AI 설명 속 값이 판단 때 값이라는 것 · 지금 값과 다른 곳): 그 글을 읽고 결정하는 자리에도 같은 말을 보인다.
  // 가장 최근에 끝난 AI 단계의 것만 본다(진행 상황의 그 단계 옆 판에 같은 문장이 있다)
  // 결과 글이 지금 값과 다를 수 있음을 알리는 종류(worker ai_replay.NOTICE_KINDS)
  const RESULT_NOTICE_KINDS = ['typed_differs', 'values_differ', 'reads_differ', 'reads_unchecked'];
  function resultNotices(kinds = RESULT_NOTICE_KINDS) {
    const view = I.view; if (!view || !window.hydRecord) return [];
    const agentRows = (view.workitems || []).filter(w => (w.agent_orch === 'cliagents' || w.agent_mode) && w.end_date).sort((a, b) => String(b.end_date).localeCompare(String(a.end_date)));
    if (!agentRows.length) return [];
    return hydRecord.noticeTexts(hydRecord.rowsOf((view.events || []).filter(ev => ev.todo_id === agentRows[0].id)), kinds);
  }
  function todoCard({ label, icon = 'user-check', title, desc = '', late = '', facts = [], acts = '', who = '', more = '', msg = '', note = '', attrs = '', ai = false, live = false }) {
    // 결정하는 자리에는 사실 한 줄만 두고(무엇이 다른지는 길다), 문장들은 접기 안에 둔다 — 같은 문장이 아래 진행 상황의 그 AI 단계 옆 판에 있다
    // 달라진 것을 이미 찾은 알림이다 — 「다를 수 있습니다」라고 흐리지 않는다. 다시 조회하지 못해 견주지 못한 것(reads_unchecked)만 있을 때는 확인하지 못했다고 말한다.
    // live: 이 카드의 값과 규정 판정이 이 처리 건에서 다시 계산한 것인가(조치 후보 승인). 앞 AI 단계의 글 자체를 읽는 카드(인계 · 일반 승인)에서는 그렇게 말하지 않는다
    const notes = resultNotices(), differs = resultNotices(RESULT_NOTICE_KINDS.filter(k => k !== 'reads_unchecked')).length;
    // 저장된 답이라 내 스킬을 고쳐도 바뀌지 않는다는 말(stored_answer)은 접지 않는다 — 모르고 읽으면 내 스킬이 통한 줄 안다
    desc += resultNotices(['stored_answer']).map(t => `<div class="turn-notice">${UI.icon('info')}<span>${esc(t)}</span></div>`).join('');
    const told = notes.length ? `<div class="turn-notice">${UI.icon('info')}<span>${differs ? `AI가 쓴 글에 지금 값과 다른 곳이 있습니다.${live ? ' 이 카드는 지금 값으로 계산했습니다.' : ''}` : 'AI가 쓴 글의 값이 지금도 같은지 확인하지 못한 곳이 있습니다.'}</span></div>` +
      UI.fold(`${differs ? '다른' : '확인하지 못한'} 곳 ${notes.length}건 보기`, notes.map(t => `<p class="turn-notice-line">${esc(t)}</p>`).join('')) : '';
    if (told) desc += told;
    return `<section class="turn" aria-label="내가 할 일" ${attrs}>
      <div class="turn-head"><div><div class="turn-eyebrow">${UI.icon(icon)}${esc(label)}${late}</div><h3>${esc(title)}</h3>${desc}${ai ? '<div class="turn-ai" data-ai-slot></div>' : ''}</div></div>
      ${UI.factCells(facts)}
      ${more ? `<div class="turn-more">${more}</div>` : ''}
      ${acts || who ? `<div class="turn-foot">${acts}${who ? `<span class="who">${who}</span>` : ''}</div>` : ''}
      ${note ? `<p class="turn-msg">${esc(note)}</p>` : ''}${msg ? `<p class="turn-msg" data-tone="danger" role="status">${esc(msg)}</p>` : ''}</section>`;
  }
  // 문장 하나: 짧은 괄호와 거기 붙은 조사는 줄이 바뀌어도 떨어지지 않게 한다(「B-OEM (순정) / 에 발주합니다」)
  const sentence = t => esc(t).replace(/\([^()]{1,24}\)[가-힣]*\.?/g, x => `<span class="nowrap">${x}</span>`);
  const roleLine = name => name ? `${esc(name)} 역할로 기록됩니다` : '';
  /* 승인 판의 「AI 판단」 한 줄: 승인을 정하는 데 필요한 만큼만 — 이 건에서 판단을 낸 AI 단계의 결론 한 문장과, 근거 · 후보 비교를 여는 길 하나(그 단계의 옆 판).
     결론은 진행 상황이 그 단계 줄에 적는 것과 같은 함수(caseRecord.js agentFront)에서 온다. 진행 상황이 그려진 뒤에 채운다(그 전에는 자리를 비워 둔다) */
  function fillAi() {
    const slot = document.querySelector('#todoPanel [data-ai-slot]'); if (!slot) return;
    const m = I.record && I.recordFor === I.sel ? I.record.model : null;
    const hit = m ? m.steps.filter(x => x.type === 'agent' && !x.live).map(x => [x, hydRecord.agentFront(x, m)]).reverse().find(([, f]) => f.verdict) : null;
    setHtml(slot, hit ? `<p><b>AI 판단</b> ${esc(hit[1].verdict)}</p><button type="button" class="btn" data-variant="outline" data-size="sm" data-open-step="${esc(hit[0].key)}" data-open-tab="judge" aria-haspopup="dialog">판단 근거 · 후보 비교 보기</button>` : '');
  }
  // 사유 칸: 반려(꼭 적는다)와 다른 안(적으면 기록에 남는다)일 때만
  const reasonField = (label, hint) => UI.field({ label, cls: 'turn-reason', hint, input: `<textarea id="tdReason" rows="2">${esc(I.form.reason || '')}</textarea>` });
  const caseAlert = () => vars(I.view?.instance || {}).alert || {};
  const caseAsset = d => (d && d.asset) || vars(I.view?.instance || {}).asset || '';
  // 이 처리 건의 설비가 지금 명령을 받을 수 있는 상태인가 — 바뀌면 승인 판을 다시 그린다
  function plantSig() { const u = window.hydApprove && I.dec ? hydApprove.unitOf(caseAsset(I.dec)) : null; return u ? [u.status.mode, u.status.state] : null; }
  // 유온 칸: 경보 때 얼마였고 지금 얼마인가. 승인을 미루는 동안에도 유온은 오른다 — 경보 때 값만 두면 급한 줄 모른다. 가상 설비가 아니거나 지금 값을 모르면 경보 때 값만 보인다
  function liveCell(tag) {
    const W = window.hydWords, cur = ((caseAlert().evidence || {}).values || {})[tag.toUpperCase()]; if (cur == null || !Number.isFinite(+cur)) return null;
    const u = window.hydApprove.unitOf(caseAsset(I.dec)), live = u?.tags?.[tag.toUpperCase()], name = W.fieldName(tag), unit = W.unit(tag);
    if (typeof live !== 'number') return [`경보 때 ${name}`, W.num(+cur), unit];
    const left = tag === 'ts1' && typeof TS_TRIP === 'number' ? TS_TRIP - live : null;
    return [`${name} (경보 때 → 지금)`, `${W.num(+cur)} → ${W.num(live)}`, unit, u.status.state === 'TRIP' ? '보호 정지로 서 있음' : left == null ? '' : `보호 정지 ${TS_TRIP} ${unit}`, `data-live="${esc(tag)}"`];
  }
  function updateLiveCells() {
    document.querySelectorAll('#todoPanel [data-live]').forEach(n => { const c = liveCell(n.dataset.live); if (!c) return; const next = el('div', '', UI.factCells([c])).querySelector('dl > div').innerHTML; if (n.innerHTML !== next) n.innerHTML = next; });
  }
  /* 판단에 쓸 숫자(최대 넷). 안을 바꿔 골라도, 값을 바꿔 다시 봐도 이름과 차례가 같고 값만 바뀐다 — 「발주 금액」이 첫째였다가 넷째로 가서 안끼리 견줄 수 없었다.
     ① 예측이 고르는 근거인 판단: 그 값이 경보 때와 지금 얼마인가 · 조치 뒤 예측 ② 정비 시점을 고르는 판단: 마지막 정비 뒤 운전시간 · 정비할 때의 운전시간
     ③ 나머지 칸은 판단이 쓴 사실 — 판단 서비스의 설명에 그 값이 나온 것 먼저. 무엇을 보일지는 추천안으로 한 번 정한다
     d: 이 판단, chosen: 고른 안(값을 바꿔 다시 봤으면 그것), now: 다시 본 때의 사실, stale: 값을 바꾸고 아직 다시 보지 않았다. 모두 서버가 준 값이다 — 없으면 그 칸을 그리지 않는다 */
  function turnFacts(d, chosen, { now = null, stale = false } = {}) {
    const W = window.hydWords, A = window.hydApprove, out = [];
    if (!W || !chosen) return out;
    const rec = A.pick(d, null).rec, all = { ...(d.facts || {}), ...(now || {}), ...(chosen.facts || {}) }, evidence = caseAlert().evidence || {}, isNum = x => typeof x === 'number' && Number.isFinite(x);
    const f = A.forecastDecides(chosen, d.options || []) ? (chosen.forecast || [])[0] : null, serviced = !f && isNum(all.hours_since_pm);
    if (f) {
      const tag = String(f.variable || '').replace(/^sv:/, ''), first = liveCell(tag);
      if (first) out.push(first);
      // 지금 세우고 정비하는 조치(window.immediate — 서버 cards.stops_now)의 예측은 「조치 뒤」가 아니라 정비하는 동안 서 있는 설비의 값이다.
      // 서버가 그 조건을 예측 이름(forecast[].name)의 괄호에 적으므로, 머리가 같은 말을 하면 괄호를 되풀이하지 않는다
      // 시기를 아무도 정하지 않은 정비(window.undecided)의 예측은 정비하기 전 상태를 계산한 값이다
      const during = !!(chosen.window && chosen.window.immediate === true), before = !!(chosen.window && chosen.window.undecided === true), fname = UI.idText(f.name), bare = fname.replace(/\s*\([^)]*\)\s*$/, '');
      // 효과는 평형에 닿기 전에 잰다 — 평형 유온만 두면 「15분 뒤 55.9 ℃」로 미달이 될 안이 기준 안(53.4 ℃)으로 읽힌다
      const fc = chosen.forecastContext || {}, soon = !during && !before && isNum(fc.values?.[tag]) && fc.horizon_s >= 60 ? `${Math.round(fc.horizon_s / 60)}분 뒤 ${W.num(fc.values[tag])} ${f.unit || ''}` : '';
      const name = during ? `정비하는 동안 예측 ${bare}` : before ? `정비하기 전 예측 ${bare}` : `조치 뒤 예측 ${fname}`;
      out.push(stale ? [name, '–', '', '바꾼 값으로 다시 계산해야 합니다'] : [name, W.num(+f.value), f.unit || '', soon]);
    }
    if (serviced) {
      const plan = (chosen.maintenancePlan || rec.maintenancePlan || {}).assets?.[0] || {}, every = plan.service?.interval_h ?? evidence.pm_interval_h, limit = all.pm_limit_hours ?? plan.applicability?.limit_hours, w = chosen.window || {}, at = w.immediate === true ? all.hours_since_pm : all[w.basis];
      out.push([W.fieldName('hours_since_pm'), UI.hoursText(all.hours_since_pm), '', isNum(every) ? `정비 주기 ${W.num(every)}시간` : '']);
      out.push([W.fieldName('hours_at_next_window'), isNum(at) ? UI.hoursText(at) : '–', '', isNum(limit) ? `허용 상한 ${W.num(limit)}시간` : '']);
    }
    const said = String(d.explanation || ''), base = Object.entries({ ...(d.facts || {}), ...(rec.facts || {}) }).filter(([k, x]) => isNum(x) && W.known(k) && !(serviced && /^(hours_|pm_limit)/.test(k)));
    const named = base.filter(([k, x]) => new RegExp(`(^|[^0-9.])${String(x).replace('.', '\\.')}([^0-9.]|$)`).test(said) || (W.unit(k) === '시간' && said.includes(UI.hoursText(x))));
    // 시간 길이(단위 「시간」 — 납기까지 5.99)는 「5시간 59분」으로 적는다(UI.hoursText). 그 밖의 값은 숫자와 단위
    const cell = k => { const x = all[k], name = W.fieldName(k);
      if (!isNum(x)) return [name, '–', ''];
      if (k === 'spare_gap' && isNum(evidence.available) && isNum(evidence.reorder_point) && evidence.available - evidence.reorder_point === x) return [W.fieldName('available'), W.num(evidence.available), '개', `재주문점 ${W.num(evidence.reorder_point)}개`];      // 차이(−2)만 적으면 재고가 마이너스로 읽힌다
      if (k === 'order_due_h' && x < 0) return ['납기', `${UI.hoursText(-x)} 지남`, ''];
      return W.unit(k) === '시간' ? [name, UI.hoursText(x), ''] : ['supplier_fail_rate', 'spare_gap'].includes(k) ? [name, W.value(k, x), ''] : [name, W.num(x), W.unit(k)]; };
    [...new Set(named.concat(base).map(([k]) => k))].forEach(k => { if (out.length < 4) out.push(cell(k)); });
    return out;
  }
  function setMode(mode) { I.form.mode = I.form.mode === mode ? null : mode; I.msg = ''; renderTodoPanel(); if (I.form.mode === 'reject') $('#tdReason')?.focus({ preventScroll: true }); }

  /* 누른 뒤 서버가 답할 때까지(승인은 서버가 지금 조건을 다시 확인하느라 1~2초, 실제 AI 모드에서는 더 길다): 단추만 꺼 두지 않고 판 아래에 지금 하는 일을 말한다
     (I.busyNow = { text, hint, since }). 판을 다시 그려도(2초마다) 같은 줄이 남고, 걸린 시간이 이어진다 */
  const BUSY_SAY = {
    승인: ['승인을 보내는 중', '지금 설비 상태에서 이 조치를 실행해도 되는지 다시 확인한 뒤 승인을 기록합니다.'],
    고르기: ['승인을 보내는 중', '승인을 기록하고 다음 단계로 넘깁니다.'],
    반려: ['반려를 보내는 중', '반려한 사람과 사유를 기록합니다. 제안한 조치는 실행하지 않습니다.'],
    미리: ['예측을 다시 계산하는 중', '고른 값으로 예측과 실행 조건을 다시 계산합니다. 설비에는 아무것도 보내지 않습니다.'],
    단계: ['제출하는 중', '적은 내용을 검사하고 다음 단계로 넘깁니다.'],
    질문: ['답을 보내는 중', '답을 기록하면 AI 에이전트가 그 답을 받아 이어서 일합니다.'],
    닫기: ['답하지 않고 닫는 중', '닫은 사람과 사유를 기록하고 이 단계를 취소로 끝냅니다. AI 에이전트에게는 답이 가지 않습니다.'],
  };
  const busyNow = (say, task) => ({ text: BUSY_SAY[say][0], hint: BUSY_SAY[say][1], since: new Date().toISOString(), inst: task.proc_inst_id, name: task.proc_inst_name || '' });
  function renderTodoPanel() {
    drawTodoPanel();
    const box = $('#todoPanel'), B = I.busy && I.busyNow; if (!box || !B) return;
    (box.querySelector('section.turn') || box).insertAdjacentHTML('beforeend', `<div class="turn-busy" data-turn-busy>${hydLive.waitHtml(B.inst === I.sel ? B.text : `다른 처리 건${B.name ? `(${B.name})` : ''}의 ${B.text}`, { since: B.since, hint: B.hint, late: 2 })}</div>`);
  }
  function drawTodoPanel() {
    const box = $('#todoPanel'); if (!box) return;
    const asked = I.asked.find(t => t.proc_inst_id === I.sel);
    if (asked) { renderAskPanel(asked); return; }
    const task = I.taskView;
    if (!task && I.taskViewError) {
      box.innerHTML = UI.errorBlock('이 단계를 열지 못했습니다', I.taskViewError, { retry: true });
      box.querySelector('[data-retry]')?.addEventListener('click', () => load(true));
      return;
    }
    if (!task) {
      const g = I.gone && I.gone.inst === I.sel ? I.gone : null;
      box.innerHTML = g ? `<div class="alert" data-gone>${UI.icon('info')}<h2>${esc(g.title)}</h2><section>이 단계는 이미 처리됐거나 닫혀서 「내가 할 일」에서 빠졌습니다. 결과는 아래 진행 상황에서 확인하세요.<br><span class="muted">서버 응답: ${esc(g.text)}</span></section></div>` : '';
      return;
    }
    if (task.tool === 'formHandler:select_card') { renderSelectPanel(task); return; }
    if (task.tool === 'formHandler:approve') { renderApprovePanel(task); return; }
    const fields = task.form && task.form.fields_json;
    if (!fields) { box.innerHTML = UI.errorBlock(UI.flowName(task.activity_name), UI.t('inst.noForm')); return; }
    if (I.fieldTask !== task.id) { I.fieldTask = task.id; I.fieldValues = {}; }
    const control = (f, index) => {
      const id = 'tdField' + index, val = I.fieldValues[f.key] ?? '';
      if (UI.asserts(f)) return `<div role="group" class="field wide"><label class="turn-check" for="${id}"><input type="checkbox" class="input" id="${id}" ${String(val) === 'true' ? 'checked' : ''}><span>${esc(f.text)}${f.required !== false ? ' <span aria-hidden="true">*</span>' : ''}</span></label></div>`;
      let input;
      if (f.type === 'select' || f.type === 'boolean') {
        const options = f.type === 'boolean' ? [['true', UI.t('yes')], ['false', UI.t('no')]] : (f.items || []).flatMap(x => typeof x === 'object' ? Object.entries(x) : [[x, x]]);
        input = `<select id="${id}"><option value="">선택하세요</option>${options.map(([v, l]) => `<option value="${esc(v)}" ${String(val) === String(v) ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select>`;
      } else if (['textarea', 'object', 'array'].includes(f.type)) {
        input = `<textarea id="${id}" rows="3" placeholder="${['object', 'array'].includes(f.type) ? 'JSON으로 입력' : ''}">${esc(val)}</textarea>`;
      } else input = `<input id="${id}" type="${['number', 'integer'].includes(f.type) ? 'number' : 'text'}" step="${f.type === 'integer' ? '1' : 'any'}" value="${esc(val)}">`;
      const label = f.text || window.hydWords.fieldName(f.key);      // 칸 이름은 그 흐름의 정의가 정한 말이다(학생이 흐름에 적은 이름도 같다)
      return UI.field({ label, required: f.required !== false, cls: ['textarea', 'object', 'array'].includes(f.type) ? 'wide' : '', input });
    };
    const isEscalate = task.tool === 'formHandler:escalate';
    const title = isEscalate ? UI.t('escalate') : UI.flowName(task.activity_name);
    const given = window.hydTaskDetail.reading(task.inputs, I.view);
    const why = isEscalate ? (task.inputs?.recovered === false ? '효과 확인에서 회복되지 않아 넘어온 사건입니다' : '선택 시간이 지나 넘어온 사건입니다') : (task.description || '');
    const byMe = window.hydInbox?.byField('td', I.form);   // 제출 · 답은 이 PC의 담당자로만(서버 require_task_actor) — 못 읽었으면 안내만, 단추는 꺼 둔다
    const folds = new Map([...box.querySelectorAll('details')].map(d => [d.querySelector('summary')?.textContent, d.open]));
    box.innerHTML = todoCard({ label: `내가 할 일 · ${isEscalate ? '확인' : '입력'}`, icon: 'pencil', title,
      desc: why ? `<p>${esc(why)}</p>` : '', late: clockLine(task), who: roleLine(who(task.user_id)),
      // 읽고 판단할 글(인계안 등)은 편 채로 입력 칸 앞에 둔다 — 접혀 있으면 읽지 않고도 고를 수 있다
      more: `${given ? `<section class="turn-read" aria-label="먼저 읽을 내용">${given}</section>` : ''}
        ${byMe || pickMe()}${UI.section('', fields.map(control).join(''))}`,
      acts: `<button type="button" class="btn" id="tdDone" ${byMe && !I.busy ? '' : 'disabled'}>${UI.icon('check')}${esc(isEscalate ? UI.t('btn.confirm') : UI.t('btn.submit'))}</button>`,
      msg: I.msg });
    box.querySelectorAll('details').forEach(d => { const k = d.querySelector('summary')?.textContent; if (folds.has(k)) d.open = folds.get(k); });
    const read = (f, i) => { const box = $('#tdField' + i); return UI.asserts(f) ? String(box.checked) : box.value; };
    fields.forEach((f, i) => $('#tdField' + i).addEventListener('input', () => { I.fieldValues[f.key] = read(f, i); }));
    updateApprovalClock();
    $('#tdDone').addEventListener('click', () => {
      try {
        const output = {};
        fields.forEach((f, i) => {
          const value = read(f, i);
          if (!value.trim()) { if (f.required !== false) throw Error(UI.t('form.err.required')); return; }
          const label = f.text || UI.t('var.' + f.key);
          if (['object', 'array', 'boolean'].includes(f.type)) {
            try { output[f.key] = JSON.parse(value); } catch (_) { throw Error(`‘${label}’ 칸은 ${f.type === 'array' ? '[ ]로 감싼 JSON 목록' : '{ }로 감싼 JSON'}으로 적으세요.`); }
          } else if (['number', 'integer'].includes(f.type)) {
            output[f.key] = Number(value);
            if (!Number.isFinite(output[f.key]) || (f.type === 'integer' && !Number.isInteger(output[f.key]))) throw Error(`‘${label}’ 칸에는 ${f.type === 'integer' ? '정수' : '숫자'}를 적으세요.`);
          } else output[f.key] = value;
        });
        submitTask(task, output);
      } catch (e) { I.msg = e.message; renderTodoPanel(); }
    });
  }

  function timerFor(task) {
    if (!I.view || I.view.instance.proc_inst_id !== task.proc_inst_id) return null;
    const def = I.view.definition || {}, activity = (def.activities || []).find(a => a.id === task.activity_id) || {};
    const ids = (def.events || []).filter(e => e.attachedTo === task.activity_id || (activity.attachedEvents || []).includes(e.id)).map(e => e.id);
    return I.view.workitems.find(w => ids.includes(w.activity_id) && w.status === 'IN_PROGRESS');
  }
  // 이 단계에서 이미 울린 지연 알림의 기한(처리 건의 작업 행 그대로) — 없으면 null
  function pastDue(task) {
    if (!I.view || I.view.instance.proc_inst_id !== task.proc_inst_id) return null;
    const def = I.view.definition || {}, ids = new Set((def.events || []).filter(e => e.attachedTo === task.activity_id && e.cancelActivity === false).map(e => e.id));
    return I.view.workitems.filter(w => ids.has(w.activity_id) && w.status === 'DONE' && w.due_date && String(w.due_date) >= String(task.start_date || '')).map(w => w.due_date).sort().at(-1) || null;
  }
  // 승인 단계의 기한 한 줄(1초마다 updateApprovalClock 이 문구를 고친다). 멈추는 타이머(cancelActivity 가 false 가 아님)면 기한이 지나면
  // 이 단계가 닫히고 다음 단계로 넘어가므로 그 단계 이름을 싣는다 — 멈추지 않는 타이머는 지연 알림만 보낸다
  function clockLine(task) {
    const timer = timerFor(task);
    if (!timer || !timer.due_date) { const at = pastDue(task); return at ? lateMark(at, task.tool) : ''; }
    const def = I.view?.definition || {};
    const ev = (def.events || []).find(e => e.id === timer.activity_id) || {};
    if (ev.cancelActivity === false) return `<span class="late" data-approval-until="${esc(timer.due_date)}"></span>`;
    const nextId = ((def.sequences || []).find(s => s.source === ev.id) || {}).target;
    const next = nextId ? ([...(def.activities || []), ...(def.events || [])].find(a => a.id === nextId) || {}).name : '';
    return `<span class="late" data-approval-until="${esc(timer.due_date)}" data-approval-cut="${esc(next ? UI.flowName(next) : '')}"></span>`;
  }
  // 담당자 정보를 아직 못 읽었으면(업무 DB 연결 문제) 사람 행동의 자리에 그 까닭을 보인다 — 모든 단계 패널이 이 한 줄을 쓴다
  const pickMe = () => `<div class="alert" data-variant="destructive" role="alert" data-pick-me>${UI.icon('circle-alert')}<h2>담당자 정보를 읽지 못해 지금은 처리할 수 없습니다</h2><section>화면을 새로 고친 뒤 다시 해 주세요.</section></div>`;

  function renderAskPanel(task) {
    const box = $('#todoPanel');
    const events = (I.view && I.view.events || []).filter(e => e.todo_id === task.id);
    const answered = new Set(events.filter(e => e.event_type === 'human_response').map(e => e.job_id));
    const open = events.filter(e => e.event_type === 'human_asked' && !answered.has(e.job_id)).slice(-1)[0];
    const stepName = UI.flowName(task.activity_name);
    if (!open) { box.innerHTML = todoCard({ label: `내가 할 일 · ${UI.t('inst.askTitle')}`, icon: 'message-circle-question', title: stepName, desc: `<p>${esc(UI.t('inst.askWait'))}</p>` }); return; }
    const d = open.data || {};
    if (I.answer.job !== open.job_id) I.answer = { job: open.job_id, text: '' };      // 답은 질문마다 따로 둔다 — 승인 사유와도 섞이지 않는다
    const options = Array.isArray(d.options) ? d.options.filter(x => typeof x === 'string') : [];
    const byMe = window.hydInbox?.byField('td', I.form);
    // 답하지 않고 닫기(사유 한 줄): 되물음은 답하기 말고는 끝낼 길이 없었다 — 같은 [단계 닫기](POST /close, 서버 close_agent_task)로 닫는다.
    // 닫으면 에이전트에게 답이 가지 않고 그 단계는 취소로 끝난다(AI 를 다시 부르지 않음). 누가 · 왜 닫았는지는 처리 기록에 남는다
    const closing = I.askClose && I.askClose.id === task.id;
    box.innerHTML = todoCard({ label: `내가 할 일 · ${UI.t('inst.askTitle')}`, icon: 'message-circle-question', title: humanQuestionText(d),
      desc: `<p>AI 에이전트가 「${esc(stepName)}」 단계에서 묻습니다. 답하면 그 단계가 이어집니다.</p>`,
      more: closing
        ? `<p class="muted">${esc(UI.t('inst.askCloseNote'))}</p>${UI.field({ label: UI.t('inst.askCloseReason'), required: true, cls: 'turn-reason', input: `<input id="tdAskCloseReason" value="${esc(I.askClose.reason || '')}">` })}${byMe || pickMe()}`
        : `${options.length ? `<div class="chips">${options.map((o, i) => `<button class="btn" data-variant="outline" data-size="sm" type="button" data-human-option="${i}">${esc(o)}</button>`).join('')}</div>` : ''}
        ${UI.field({ label: UI.t('form.answer'), required: true, cls: 'turn-reason', input: `<textarea id="tdAnswer" rows="2">${esc(I.answer.text)}</textarea>` })}${byMe || pickMe()}`,
      acts: closing
        ? `<button type="button" class="btn" data-variant="ghost" id="tdAskCloseAbort">${esc(UI.t('btn.cancel'))}</button><button type="button" class="btn" data-variant="destructive" id="tdAskCloseGo" ${byMe && !I.busy ? '' : 'disabled'}>${esc(UI.t('btn.askClose'))}</button>`
        : `<button type="button" class="btn" data-variant="outline" id="tdAskClose" ${byMe && !I.busy ? '' : 'disabled'}>${esc(UI.t('btn.askClose'))}</button><button type="button" class="btn" id="tdAnswerGo" ${byMe && !I.busy ? '' : 'disabled'}>${UI.icon('send')}${esc(UI.t('btn.answer'))}</button>`,
      msg: I.msg });
    if (closing) {
      $('#tdAskCloseReason').addEventListener('input', e => { I.askClose.reason = e.target.value; });
      $('#tdAskCloseAbort').addEventListener('click', () => { I.askClose = null; I.msg = ''; renderTodoPanel(); });
      $('#tdAskCloseGo').addEventListener('click', () => {
        const reason = (I.askClose.reason || '').trim();
        if (!reason) { I.msg = UI.t('form.err.reason'); renderTodoPanel(); return; }
        act(task, '질문', () => postJ(API.process + `/api/todolist/${encodeURIComponent(task.id)}/close`, { by: actor(), reason }),
          { say: '닫기', toast: '답하지 않고 닫았습니다. 이 단계는 취소로 끝났고 AI 에이전트에게는 답이 가지 않았습니다.', done: () => { I.askClose = null; } });
      });
      return;
    }
    $('#tdAskClose').addEventListener('click', () => { I.askClose = { id: task.id, reason: '' }; I.msg = ''; renderTodoPanel(); });
    box.querySelectorAll('[data-human-option]').forEach(button => button.addEventListener('click', () => {
      I.answer.text = options[Number(button.dataset.humanOption)]; $('#tdAnswer').value = I.answer.text;
    }));
    $('#tdAnswer').addEventListener('input', e => I.answer.text = e.target.value);
    $('#tdAnswerGo').addEventListener('click', () => {
      if (!I.answer.text.trim()) { I.msg = '답을 적으세요.'; renderTodoPanel(); $('#tdAnswer')?.focus(); return; }
      act(task, '질문', () => postJ(API.process + `/api/todolist/${encodeURIComponent(task.id)}/human-response`, { job_id: open.job_id, answer: I.answer.text, by: actor() }), { toast: '답을 보냈습니다. AI 에이전트가 이어서 일합니다.' });
    });
  }

  // 설비에 보낼 값 가운데 지금 고른 안에 있는 것(값 조정 칸) — 미리 보기와 승인이 같은 값을 보낸다
  const paramsOf = () => ({ ...(I.form.hasFan ? { fan_pct: I.form.fan } : {}), ...(I.form.hasLoad ? { load_pct: I.form.load } : {}) });
  // 이 승인이 몇 번째이고 앞에서 누가 무엇을 승인했나(서버 approval_turn). 지금 판이 그 단계의 것일 때만 쓴다
  const turnOf = task => { const t = I.view && I.view.approval_turn; return t && t.todo_id === task.id ? t : null; };
  // 이 승인에 오기까지: 반려되어 되돌아왔으면 누가 왜 돌려보냈나, 앞 단계의 승인이 있으면 누가 어느 역할로 언제 무엇을 왜 승인했나. 둘 다 없으면 빈 글
  function previousHtml(turn) {
    const b = turn && turn.sent_back, xs = (turn && turn.previous) || [];
    const back = b ? `<section class="turn-prev" aria-label="앞서 반려한 까닭"><h4>반려되어 다시 돌아왔습니다</h4><dl class="kv"><dt>${esc(UI.flowName(b.step || '승인'))}</dt><dd>${esc(b.role_name || who(b.role))} · ${esc(UI.dateTime(b.at))}</dd><dt>반려 사유</dt><dd>${b.reason ? esc(b.reason) : '<span class="muted">적지 않음</span>'}</dd></dl></section>` : '';
    if (!xs.length) return back;
    return back + `<section class="turn-prev" aria-label="앞 단계의 승인"><h4>앞 단계의 승인</h4>${xs.map(p => `<dl class="kv"><dt>${esc(UI.flowName(p.step || '승인'))}</dt><dd>${esc(p.role_name || who(p.role))} · ${esc(UI.dateTime(p.at))}</dd><dt>승인한 안</dt><dd>${esc(UI.idText(p.option_name || hydWords.idName(p.option)))}</dd><dt>사유</dt><dd>${p.reason ? esc(p.reason) : '<span class="muted">적지 않음</span>'}</dd></dl>`).join('')}</section>`;
  }
  // 지금 설비에 들어가 있는 값(팬 · 부하) — 승인 문장이 「올립니다」 · 「낮춥니다」를 가르는 데 쓴다. 못 읽었으면 비워 둔다(지어내지 않는다)
  function plantNow(asset) {
    const t = state.plant?.units?.[asset]?.tags;
    return t ? { fan_pct: t.FanSpeedSP, load_pct: t.LoadSP } : null;
  }

  /* 조치 후보 승인(formHandler:select_card) */
  function renderSelectPanel(task) {
    const box = $('#todoPanel'), A = window.hydApprove, label = '내가 할 일 · 승인';
    const focused = box.contains(document.activeElement) ? document.activeElement : null;
    const caret = focused && typeof focused.selectionStart === 'number' ? [focused.selectionStart, focused.selectionEnd] : null;
    const folds = new Map([...box.querySelectorAll('details')].map(el => [el.querySelector('summary')?.textContent, el.open]));
    const d = I.dec, turn = turnOf(task);
    if (!d && I.decError) {
      box.innerHTML = todoCard({ label, title: UI.flowName(task.activity_name), more: UI.errorBlock('조치 후보를 읽지 못했습니다', I.decError, { retry: true }) });
      box.querySelector('[data-retry]')?.addEventListener('click', () => load(true));
      return;
    }
    if (!d) { box.innerHTML = todoCard({ label, title: UI.flowName(task.activity_name), desc: `<p>${esc(UI.t('inst.loadingCards'))}</p>` }); return; }
    // 두 번째 승인부터는 앞에서 승인한 그 안(바꾼 값까지)만 승인하거나 반려한다
    const only = turn?.only_option || null, before = only ? (I.view.approvals || []).find(a => a.todo_id === turn.previous.at(-1).todo_id)?.payload?.plan?.option || null : null;
    const opts = d.options || [];
    if (only) I.form.option = only;
    if (!I.form.option) I.form.option = d.recommended || (opts.find(o => o.feasible) || opts[0] || {}).id;
    const card = opts.find(o => o.id === I.form.option) || {}, chosen = before ? { ...card, actions: before.actions || card.actions } : card;
    const cmd = p => (chosen.actions || []).find(a => a.kind === 'command' && a.param === p);
    const fanA = cmd('fan_pct'), loadA = cmd('load_pct'), pumpA = cmd('pump');
    if (I.form.cardFor !== I.form.option) { I.form.fan = fanA ? fanA.value : null; I.form.load = loadA ? loadA.value : null; I.form.cardFor = I.form.option; }
    I.form.hasFan = !!fanA; I.form.hasLoad = !!loadA;
    const parameters = paramsOf();
    const review = window.hydCards?.reviewMatches(I.form.review, d.id, I.form.option, parameters, { workitem: task.id }) ? I.form.review : null;
    const reviewed = review?.snapshot?.options?.[0];
    const changed = (fanA && I.form.fan !== fanA.value) || (loadA && I.form.load !== loadA.value);
    const canApprove = (reviewed ? reviewed.feasible : chosen.feasible && !changed) && !UI.executionBlocked(reviewed || chosen, review?.snapshot || d);
    const activity = (I.view?.definition?.activities || []).find(a => a.id === task.activity_id);
    // 어느 역할로 승인하는가: 첫 승인은 서버가 판단의 각 안에 싣는 승인할 수 있는 역할(options[].approvable_roles), 두 번째부터는 그 단계가 맡긴 역할이다.
    // 화면은 역할 등급 규칙을 따로 갖지 않는다
    const roleTable = review?.snapshot?.roles || d.roles || {}, meNow = window.hydInbox?.me?.() || null, stepRole = String(task.user_id || '');
    const need = only ? { id: stepRole, name: who(stepRole) } : (reviewed || chosen).approver || null;
    const signs = (role, o) => { if (only) return role === stepRole; const opt = opts.find(x => x.id === o?.id) || o; return !opt?.approver?.id || (opt.approvable_roles || []).includes(role); };
    const byMe = window.hydInbox?.byField('td', I.form);          // 담당자 id 를 폼 상태(form.by)에 싣는다
    if (meNow) { const want = need?.id; I.form.role = want && meNow.roles.includes(want) ? want : (meNow.roles.find(r => signs(r, reviewed || chosen)) || meNow.roles[0] || ''); }
    const needName = need?.id ? (roleTable[need.id]?.name || need.name || UI.who(need.id)) : '';
    const roleName = I.form.role ? (roleTable[I.form.role]?.name || UI.who(I.form.role)) : '';
    const meSigns = !!meNow && signs(I.form.role, reviewed || chosen);
    const meRejects = !!meNow && (!opts.length || opts.some(o => signs(I.form.role, o)));
    const roleHint = meNow && !meSigns ? `이 안은 ${needName} 역할이 승인하는데, 이 PC의 담당자가 그 역할에 들어 있지 않아 승인할 수 없습니다. 「${UI.t('nav.agents')}」 화면에서 담당 배정을 확인하세요.` : '';
    const canReject = (activity?.outputData || []).includes('approval');
    const delayed = (I.view?.events || []).some(e => e.data?.report?.outcome === '승인 지연') || vars(I.view?.instance || {}).result_report?.outcome === '승인 지연';
    const inst = I.view?.instance || {}, sc = d.scenario || {}, P = A.pick(d, I.form.option), def = I.view?.definition || {};
    // 승인하면 일어나는 일: 이 흐름의 다음 단계와 이 안의 동작에서 만든다. 값을 바꿔 다시 본 안이면 바꾼 값을 말한다(부하 70 %를 75 %로 바꿔 승인하면 75 %가 나간다)
    // 값을 바꾸고 아직 다시 보지 않았어도 문장은 바꾼 값을 말한다(칸막이는 85 %인데 「100 %로 올립니다」라고 하지 않게)
    const stale = !!changed && !reviewed, tuned = !stale ? chosen.actions : (chosen.actions || []).map(a => a === fanA ? { ...a, value: I.form.fan } : a === loadA ? { ...a, value: I.form.load } : a);
    const plan = { ...chosen, actions: tuned, ...(reviewed || {}), flow_skips: P.cur.flow_skips, component: chosen.component }, asset = caseAsset(d);
    const look = P.none ? null : A.outlook(def, task.activity_id, plan, d, plantNow(d.asset || vars(inst).asset));
    const tune = !only && !!(fanA || loadA || pumpA), tuneName = tune ? '조치 값 조정 · 미리 보기' : '지금 조건으로 다시 확인';
    const adjust = !only && (tune || chosen.maintenancePlan || chosen.economicComparison) ? UI.fold(tuneName, UI.section('', `${pumpA ? UI.readonly(UI.t('form.pump'), esc(pumpA.value)) : ''}${fanA ? hydCards.rangeField('tdFan', UI.t('form.fan'), fanA, I.form.fan) : ''}${loadA ? hydCards.rangeField('tdLoad', UI.t('form.load'), loadA, I.form.load) : ''}`) +
      `<div id="tdReviewed">${reviewed ? `<p><b>다시 본 예측</b> <span class="muted">${esc(UI.dateTime(review.created))}</span></p>${hydCards.optionDetail(reviewed, { decision: review.snapshot })}` : tune ? `<p class="muted">${esc(UI.t('form.hint.preview'))}</p>` : ''}</div>` +
      UI.actions(`<button type="button" class="btn" data-variant="outline" data-size="sm" id="tdPreview" ${I.busy || !I.form.option ? 'disabled' : ''}>${esc(UI.t('btn.preview'))}</button>`), { open: !!changed || !!reviewed || !!I.form.needPreview }) : '';
    /* [승인] 단추 아래의 한 줄: 막혔으면 왜 막혔고 무엇을 하면 풀리는지를 여기서 바로 말한다(펼쳐야 보이는 자리를 가리키기만 하지 않는다).
       설비가 지금 명령을 받지 않는 것(현장 제어 · 보호 정지)은 누르기 전부터 말하고, 풀면 저절로 사라진다. 누를 수는 있다 — 누르면 서버가 같은 까닭으로 돌려보낸다 */
    const noneFeasible = !reviewed?.feasible && !opts.some(o => o.feasible), why = reviewed && !reviewed.feasible ? A.excludedWhy(reviewed, review.snapshot) : [];
    const block = noneFeasible && !reviewed ? '' : A.plantBlock(plan, asset), modeBack = !block && why.length > 0 && (reviewed.violations || []).some(v => /\bplc_(mode|state)\b/.test(v.when || '')) && A.unitOf(asset)?.status.mode === 'REMOTE_AUTO';
    const hint = block ? `${reviewed && !canApprove ? '지금은 이 안을 승인할 수 없습니다.' : I.form.refused ? '승인하지 못했습니다.' : '지금 승인하면 막힙니다.'} ${block}`
      : noneFeasible || canApprove ? ''
      : stale ? `값을 바꿨습니다. [${UI.t('btn.preview')}]로 예측과 실행 조건을 확인한 뒤 승인할 수 있습니다.`
      : modeBack ? `${asset}의 운전 모드가 「${UI.status('REMOTE_AUTO')}」으로 돌아왔습니다. [${UI.t('btn.preview')}]를 눌러 이 안을 다시 확인하면 승인할 수 있습니다.`
      : reviewed ? `이 안은 승인할 수 없습니다 — ${why.join(' · ') || '실행 검사를 통과하지 못했습니다'}. ${changed ? '값을 다시 바꾸거나, ' : ''}다른 안을 고르거나 반려하세요.`
      : P.blocked ? '실행 조건을 검사하지 않은 안이라 승인할 수 없습니다. 다른 안을 고르거나 반려하세요.' : '';
    // 설비가 다시 명령을 받게 됐는데 앞서 돌려보내졌으면 이제 된다는 것을 말한다
    const cleared = I.form.refused && !block && canApprove ? `${asset}${josa(asset, '이/가')} 다시 원격 명령을 받습니다. 승인할 수 있습니다.` : '';
    const timer = timerFor(task), due = timer?.due_date, dueName = (def.events || []).find(e => e.id === timer?.activity_id)?.cancelActivity === false ? '지연 알림' : UI.t('form.deadline');
    const caseInfo = UI.metaFold([[UI.t('dec.asset'), esc(d.asset || vars(inst).asset || '')], ['고장 유형', esc(UI.idText(sc.failureMode || ''))], [UI.t('dec.cause'), esc(UI.idText(sc.cause || ''))], [dueName, due ? esc(UI.dateTime(due)) : '']], 'fold.case');
    if (I.form.needPreview || noneFeasible) I.form.mode = I.form.mode === 'reject' ? 'reject' : 'more';   // 예측을 다시 봐야 하거나 고를 안이 없으면 펼쳐서 까닭을 보인다
    const mode = I.form.mode, name = UI.idText(chosen.name || ''), none = P.none ? A.noneSummary(d) : null;
    // 값을 바꾼 안은 바꾼 값으로 부른다 — 팬을 30 %로 낮춘 안을 「팬 최대 운전을 승인할까요?」라고 묻지 않는다
    const moved = [[fanA, UI.t('form.fan'), I.form.fan], [loadA, UI.t('form.load'), I.form.load]].filter(([a, , v]) => a && v !== a.value), turned = moved.map(([, n, v]) => `${n} ${v} %`).join(' · ');
    const title = P.none ? '지금은 승인할 수 있는 안이 없습니다' : moved.length ? `${turned}로 바꾼 안을 승인할까요?` : `${name}${josa(name, '을/를')} 승인할까요?`;
    const risk = P.none || P.blocked || stale || block || why.length ? '' : A.recoveryRisk(def, task.activity_id, reviewed || chosen, d, vars(inst).pattern || sc.pattern, vars(inst).alert);
    // 모든 안이 같은 까닭으로 제외됐으면 그 까닭을 여기서 한 번만 말한다(안마다 되풀이하지 않는다 — 원문은 아래 접기에)
    const will = P.none ? `<p>조치 후보 ${opts.length}개가 모두 제외됐습니다${none.same ? ` — ${esc(none.reasons.join(' · '))}.` : '. 까닭은 아래에 안마다 적었습니다.'}</p>`
      : `${look.lines.length ? `<p>${P.blocked ? esc(UI.t('eval.calcOnly')) : look.lines.map(sentence).join(' ')}</p>` : ''}${P.cur.flow_skip_text ? `<p>${esc(P.cur.flow_skip_text)}.</p>` : ''}${moved.length ? `<p class="muted">「${esc(name)}」에서 ${moved.map(([a, n, v]) => `${esc(n)}${josa(n, '을/를')} ${esc(a.value)} %에서 ${esc(v)} %로`).join(', ')} 바꾼 안입니다.</p>` : P.changed && !only ? '<p class="muted">추천안 대신 직접 고른 안입니다.</p>' : ''}${risk ? `<div class="turn-notice" data-tone="warn">${UI.icon('triangle-alert')}<span>${esc(risk)}</span></div>` : ''}`;
    const previewNow = (I.form.needPreview || modeBack) && I.form.option ? `<button type="button" class="btn" data-variant="outline" id="tdPreviewNow" ${I.busy ? 'disabled' : ''}>${esc(UI.t('btn.preview'))}</button>` : '';
    const moreText = only ? (mode === 'more' ? '후보 접기' : '다른 후보 보기') : mode === 'more' ? '다른 안 접기' : '다른 안 고르기';
    const acts = mode === 'reject'
      ? `<button type="button" class="btn" data-variant="destructive" id="tdRejectCard" ${meRejects && !I.busy ? '' : 'disabled'}>반려 확정</button><button type="button" class="btn" data-variant="ghost" id="tdModeOff">취소</button>`
      // 승인할 안이 없는 상태의 주 행동: 반려하는 것(이 흐름이 반려를 받을 때). 새 판단은 「다시 수행」으로 요청한다 — 꺼진 [승인]을 주 단추 자리에 두지 않는다
      : P.none ? `${canReject ? `<button type="button" class="btn" id="tdRejectOpen" ${meRejects && !I.busy ? '' : 'disabled'}>반려하기</button>` : ''}<button type="button" class="btn" ${canReject ? 'data-variant="outline" ' : ''}data-case-act="recover">${UI.icon('rotate-ccw')}새 판단 요청하기</button>`
      : `<button type="button" class="btn" id="tdGo" ${canApprove && meSigns && !I.busy ? '' : 'disabled'}>${UI.icon('check')}${esc(UI.t('btn.approve'))}</button>${previewNow}${canReject ? `<button type="button" class="btn" data-variant="outline" id="tdRejectOpen" ${meRejects && !I.busy ? '' : 'disabled'}>${esc(UI.t('btn.reject'))}</button>` : ''}${opts.length > 1 || adjust ? `<button type="button" class="btn" data-variant="ghost" id="tdMore" aria-expanded="${mode === 'more'}">${moreText}</button>` : ''}`;
    const rejects = A.rejectLine(def, task.activity_id);
    const more = mode === 'reject' ? reasonField('반려 사유 (필수)', `${rejects} 사유는 진행 상황에 남습니다.`)
      : P.none ? A.noneHtml(d, { extra: caseInfo })
      : mode === 'more' ? (only ? '<p class="muted">앞 단계에서 승인한 안만 승인할 수 있습니다. 다른 안이 맞다고 보면 반려하세요.</p>' : '') + A.choicesHtml(d, I.form.option, { pending: true, only, adjust, extra: caseInfo })
      : '';
    // 사유 칸: 다른 안을 펴 놓고 고를 때와 두 번째 승인(앞사람의 사유와 따로 남는다)
    const reasonBox = !P.none && mode !== 'reject' && (mode === 'more' || only) ? reasonField('사유 (선택)', only ? '적으면 이 단계의 승인 기록에 남습니다.' : '다른 안을 고른 까닭을 적으면 진행 상황에 남습니다.') : '';
    box.innerHTML = todoCard({ label, title, desc: will, ai: true, live: true, attrs: `aria-busy="${I.busy}"`,
      late: clockLine(task), who: meNow ? roleLine(roleName) : '', facts: P.none ? [] : turnFacts(d, reviewed || chosen, { now: reviewed ? review.snapshot.facts : null, stale }),
      acts, more: (meNow && byMe ? '' : pickMe()) + (P.none ? '' : previousHtml(turn)) + more + reasonBox,
      note: P.none && mode !== 'reject' ? `${canReject ? rejects + ' ' : ''}제외된 까닭이 풀린 뒤 [새 판단 요청하기]에서 「다시 수행」을 요청하면 AI 에이전트가 그때 값으로 다시 판단합니다.`
        : cleared || (delayed || pastDue(task) ? '기한이 지나 승인 지연 알림을 보냈습니다. 지금도 승인하거나 반려할 수 있습니다.' : ''), msg: roleHint || (block ? hint : I.msg || hint) });
    const choose = id => { I.form.option = id; I.form.review = null; I.form.needPreview = false; I.form.refused = false; I.msg = ''; const o = opts.find(x => x.id === id); if (o && o.approver) I.form.role = o.approver.id; renderTodoPanel(); };
    box.querySelectorAll('input[name=hopt]').forEach(r => r.addEventListener('change', () => choose(r.value)));
    const on = (id, ev, fn) => { const e = document.getElementById(id); if (e) e.addEventListener(ev, fn); };
    const invalidate = () => { I.form.review = null; const go = $('#tdGo'); if (go) go.disabled = true; $('#tdReviewed').innerHTML = `<p class="muted">${esc(UI.t('form.hint.preview'))}</p>`; };
    on('tdFan', 'input', e => { I.form.fan = +e.target.value; e.target.nextElementSibling.textContent = e.target.value + ' %'; invalidate(); });
    on('tdLoad', 'input', e => { I.form.load = +e.target.value; e.target.nextElementSibling.textContent = e.target.value + ' %'; invalidate(); });
    on('tdFan', 'change', renderTodoPanel); on('tdLoad', 'change', renderTodoPanel);
    on('tdReason', 'input', e => I.form.reason = e.target.value);
    on('tdGo', 'click', () => selectCard(task, look.toast));
    on('tdRejectOpen', 'click', () => setMode('reject'));
    on('tdModeOff', 'click', () => setMode(I.form.mode));
    on('tdMore', 'click', () => setMode('more'));
    on('tdRejectCard', 'click', () => rejectCard(task));
    on('tdPreview', 'click', () => previewCard(task, parameters));
    on('tdPreviewNow', 'click', () => previewCard(task, parameters));
    // 펴 둔 접기는 다시 그려도 그대로 둔다. 안마다의 값은 이름이 모두 「이 안의 값」이라 고른 안의 것만 편다
    box.querySelectorAll('details').forEach(el => { const key = el.querySelector('summary')?.textContent; if (folds.has(key) && !el.classList.contains('ap-detail')) el.open = folds.get(key); });
    if (I.form.needPreview) { const fold = $('#tdPreview')?.closest('details'); if (fold) fold.open = true; }
    if (I.busy) box.querySelectorAll('input, select, textarea, button').forEach(el => { el.disabled = true; });
    else if (focused?.id) { const next = document.getElementById(focused.id); next?.focus({ preventScroll: true }); if (caret && next?.setSelectionRange) next.setSelectionRange(...caret); }
    fillAi();
    updateApprovalClock();
  }

  const lateText = (at, word) => { const min = Math.floor((Date.now() - Date.parse(at)) / 60000); return min < 1 ? `${word} 기한 지남` : `${word} ${UI.hoursText(min / 60)} 늦음`; };
  function updateApprovalClock() {
    document.querySelectorAll('[data-approval-until]').forEach(el => {
      const left = Math.max(0, Math.ceil((Date.parse(el.dataset.approvalUntil) - Date.now()) / 1000));
      const t = left < 60 ? left + '초' : UI.hoursText(Math.ceil(left / 60) / 60), next = el.dataset.approvalCut;
      // 단계를 끝내는 타이머는 기한이 지나면 이 단계가 닫힌다 — 「지연 알림」이 아니다
      if (next !== undefined) el.textContent = left ? `기한까지 ${t} — 지나면 ${next ? `「${next}」 단계로 넘어갑니다` : '이 단계가 닫힙니다'}` : `기한 지남 — ${next ? `「${next}」 단계로 넘어가는 중` : '이 단계를 닫는 중'}`;
      else if (left) el.textContent = `지연 알림까지 ${t}`;
      else { el.dataset.over = ''; el.textContent = lateText(el.dataset.approvalUntil, '승인'); }
    });
    document.querySelectorAll('[data-approval-late]').forEach(el => { const text = lateText(el.dataset.approvalLate, el.dataset.lateWord); if (el.textContent !== text) el.textContent = text; });
    updateLiveCells();
  }

  /* 사람 승인(formHandler:approve — 학생이 그린 흐름): 앞 AI 단계가 낸 안 가운데 하나를 승인하거나 사유와 함께 반려한다. 다른 안과 받은 값은 [다른 안 고르기]에 */
  function renderApprovePanel(task) {
    const box = $('#todoPanel'), A = window.hydApprove, label = '내가 할 일 · 승인', def = (I.view && I.view.instance.proc_inst_id === task.proc_inst_id && I.view.definition) || null;
    const step = (def?.activities || []).find(a => a.id === task.activity_id);
    if (!step) {
      // 처리 건을 못 읽었거나(사유) 정의에 이 단계가 없으면 「불러오는 중」으로 남지 않는다
      const why = I.viewErr ? I.viewErr : I.view ? `흐름 정의에 이 단계(${task.activity_id})가 없습니다. 흐름의 판본이 바뀌었을 수 있습니다` : '';
      box.innerHTML = todoCard({ label, title: UI.flowName(task.activity_name), more: why ? UI.errorBlock('승인 단계를 열지 못했습니다', why, { retry: true, cls: 'compact' }) : UI.loading('', 'compact') });
      box.querySelector('[data-retry]')?.addEventListener('click', () => load(true));
      return;
    }
    const m = A.proposal(task.inputs, step.approval), turn = turnOf(task), only = turn?.only_option != null ? String(turn.only_option) : null;
    if (only) I.form.option = only;
    if (!I.form.option && m.usable) I.form.option = String(((m.rec || m.options[0]) || {})[m.key]);
    // 담당 = 이 처리 건에 묶인 담당(작업 행 user_id — 서버 instances._approval_actor 가 보는 값). 일반 승인은 역할 등급 없이 그 담당 그 자체만 받는다
    const endpoint = task.user_id || ((def.roles || []).find(r => r.name === step.role) || {}).endpoint || '';
    const me = window.hydInbox?.me?.() || null, byMe = window.hydInbox?.byField('td', I.form);
    if (me && me.roles.includes(endpoint)) I.form.role = endpoint;      // 승인 역할 = 이 단계의 담당 역할
    const meFits = !me || (String(endpoint).startsWith('user:') ? me.id === endpoint : I.form.role === endpoint), ready = !!byMe && !I.busy && meFits;
    const fitHint = me && !meFits ? `이 단계는 ${UI.roleName(endpoint, def)} 역할이 승인하는데, 이 PC의 담당자가 그 역할에 들어 있지 않아 승인하거나 반려할 수 없습니다.` : '';
    const cur = m.options.find(o => String(o[m.key]) === String(I.form.option)) || m.rec || m.options[0] || null;
    if (!m.usable || m.problems.length) I.form.mode = I.form.mode === 'reject' ? 'reject' : 'more';   // 받은 값의 형식이 맞지 않으면 펼쳐 보인다
    const mode = I.form.mode, name = cur ? String(cur[m.key]) : '';
    const folds = new Map([...box.querySelectorAll('details')].map(d => [d.querySelector('summary')?.textContent, d.open]));
    const moreText = only ? (mode === 'more' ? '후보 접기' : '다른 후보 보기') : mode === 'more' ? '다른 안 접기' : '다른 안 고르기';
    const acts = mode === 'reject'
      ? `<button type="button" class="btn" data-variant="destructive" id="tdReject" ${ready ? '' : 'disabled'}>반려 확정</button><button type="button" class="btn" data-variant="ghost" id="tdModeOff">취소</button>`
      : `<button type="button" class="btn" id="tdGo" ${ready && m.usable ? '' : 'disabled'}>${UI.icon('check')}${esc(UI.t('btn.approve'))}</button><button type="button" class="btn" data-variant="outline" id="tdRejectOpen" ${ready ? '' : 'disabled'}>${esc(UI.t('btn.reject'))}</button><button type="button" class="btn" data-variant="ghost" id="tdMore" aria-expanded="${mode === 'more'}">${moreText}</button>`;
    const numbers = cur ? Object.entries(cur).filter(([k, x]) => k !== m.key && typeof x === 'number' && Number.isFinite(x)).slice(0, 4).map(([k, x]) => [k === 'score' ? '점수' : hydWords.fieldName(k), hydWords.num(x), k === 'score' ? '' : hydWords.unit(k)]) : [];
    const look = cur && m.usable ? A.outlook(def, task.activity_id, { id: name, actions: [] }, null, null) : null, rejects = A.rejectLine(def, task.activity_id);
    box.innerHTML = todoCard({ label, ai: true, title: name ? `「${name}」 안을 승인할까요?` : UI.flowName(task.activity_name),
      desc: `${cur && cur.reason ? `<p>${esc(cur.reason)}</p>` : ''}${look && look.lines.length ? `<p>${look.lines.map(sentence).join(' ')}</p>` : ''}`, facts: numbers,
      late: clockLine(task), who: byMe ? roleLine(UI.roleName(endpoint, def)) : '',
      acts, more: (byMe ? '' : pickMe()) + previousHtml(turn) + (mode === 'reject' ? reasonField('반려 사유 (필수)', `${rejects} 사유는 진행 상황에 남습니다.`)
        : `${mode === 'more' ? A.proposalHtml(m, I.form.option, { pending: true, only }) : ''}${mode === 'more' || only ? reasonField('사유 (선택)', '적으면 진행 상황에 남습니다.') : ''}`),
      msg: I.msg || fitHint || (!m.usable ? '고를 안의 형식이 맞지 않아 승인할 수 없습니다. 반려하거나 앞의 AI 단계를 다시 수행하세요.' : '') });
    box.querySelectorAll('details').forEach(d => { const k = d.querySelector('summary')?.textContent; if (folds.has(k)) d.open = folds.get(k); });
    box.querySelectorAll('input[name=hopt]').forEach(r => r.addEventListener('change', () => { I.form.option = r.value; I.msg = ''; renderTodoPanel(); }));
    $('#tdReason')?.addEventListener('input', e => I.form.reason = e.target.value);
    $('#tdGo')?.addEventListener('click', () => approveTask(task, '승인', look ? look.toast : undefined));
    $('#tdRejectOpen')?.addEventListener('click', () => setMode('reject'));
    $('#tdModeOff')?.addEventListener('click', () => setMode(I.form.mode));
    $('#tdMore')?.addEventListener('click', () => setMode('more'));
    $('#tdReject')?.addEventListener('click', () => {
      if (!String(I.form.reason || '').trim()) { I.msg = '반려 사유를 적으세요.'; renderTodoPanel(); $('#tdReason')?.focus(); return; }
      approveTask(task, '반려', REJECTED);
    });
    fillAi();
    updateApprovalClock();
  }

  /* 단계 판의 쓰기 한 번(승인 · 반려 · 제출 · 답): 바쁨 → 단추를 끈 채 다시 그림 → 요청 → 다시 읽기가 끝날 때까지 단추를 꺼 둔다.
     서버는 승인을 저장한 뒤에도 같은 요청 안에서 다음 시스템 단계(설비 명령)까지 이어 돌리고 나서 답한다. 그 사이 2초마다 읽은 처리 건에서 이 단계가 이미 끝나 있으면
     (settle) 답을 기다리지 않고 끝난 것으로 말한다 — 「승인했습니다」가 진행 상황에 보이는데 위에서는 「승인을 보내는 중」이 돌고 있었다. */
  async function act(task, what, send, { say, toast, done } = {}) {
    if (I.busy) return null;
    const run = I.run = { task, toast: toast || '처리했습니다. 다음 단계로 넘어갑니다.', over: false };
    I.busy = true; I.busyNow = busyNow(say || what, task); I.msg = ''; renderTodoPanel();
    let failed = null;
    try { await send(); } catch (e) { failed = e; }
    if (run.over) {      // 화면이 먼저 끝난 것을 보고 알렸다. 늦게 온 실패(답을 기다리는 한도 30초)는 이 단계의 실패가 아니다 — 뒤 단계의 까닭은 진행 상황과 멈춤 알림에 있다
      if (failed) console.warn('[처리 건] 단계는 끝났고 요청의 답만 실패했습니다', task.id, failed);
      await load(true); return null;
    }
    if (failed) refused(task, failed, what); else if (done) done();
    try { await load(true); } finally { finish(run, !failed); }
    return failed;
  }
  function finish(run, ok) {
    if (run.over) return;
    run.over = true; I.run = null; I.busy = false; I.busyNow = null;
    renderTodoPanel(); refreshTop();      // 판이 사라진 자리에 결과 카드 · 멈춤 알림이 바로 놓이게 — 반려하자마자 끝난 건은 다시 읽어도 바뀐 것이 없어 결과 카드가 나오지 않았다
    if (!ok) return;                      // 실패의 까닭은 판 안에 남는다
    window.hydInbox?.refresh?.();         // 처리한 일의 알림은 읽음이 됐다 — 안 읽은 수를 바로 맞춘다
    UI.toast(run.toast, { tone: 'ok' });
    window.scrollTo({ top: 0, behavior: 'smooth' });      // 누른 뒤의 상태(머리 · 결과)가 첫 화면에 보이게
  }
  // 지금 읽은 처리 건에서, 요청을 보낸 단계가 이미 끝났는가. 취소(CANCELLED)는 기한 등 다른 까닭일 수 있어 서버의 답을 기다린다
  function settle() {
    const run = I.run, v = I.view; if (!run || run.over || !v || v.instance.proc_inst_id !== run.task.proc_inst_id) return false;
    const w = v.workitems.find(x => x.id === run.task.id); if (!w) return false;
    const over = run.task.draft_status === 'HUMAN_ASKED' ? w.draft_status !== 'HUMAN_ASKED' && ['IN_PROGRESS', 'SUBMITTED', 'DONE'].includes(w.status) : ['SUBMITTED', 'DONE'].includes(w.status);
    if (over) finish(run, true);
    return over;
  }
  function approveTask(task, decision, toast) {
    return act(task, '승인', () => postJ(API.process + `/api/todolist/${encodeURIComponent(task.id)}/approve`, { decision, option: decision === '승인' ? I.form.option : null,
      by: I.form.by, role: I.form.role, reason: I.form.reason }), { say: decision === '승인' ? '고르기' : '반려', toast });
  }

  async function previewCard(task, parameters) {
    if (I.busy) return; I.busy = true; I.busyNow = busyNow('미리', task); I.msg = ''; renderTodoPanel();
    const form = I.form, decision = I.decId, option = form.option;
    try { const review = await postJ(API.process + `/api/todolist/${encodeURIComponent(task.id)}/decision-preview`, { decision, option, parameters });
      if (I.form === form && I.decId === decision && I.form.option === option) { I.form.review = review; I.form.needPreview = false; }
    }
    catch (e) { if (I.form === form) { I.form.review = null; I.msg = e.message; } }
    finally { I.busy = false; I.busyNow = null; renderTodoPanel(); }
  }

  const REJECTED = '반려했습니다. 제안한 조치는 실행하지 않습니다.';
  async function rejectCard(task) {
    if (I.busy || !window.hydInbox?.me?.()) return;   // 담당자를 못 읽었으면 보내지 않는다(단추도 꺼져 있다)
    const reason = I.form.reason.trim();
    if (!reason || Array.from(reason).length > 2000) { I.msg = reason ? '반려 사유는 2,000자까지 적을 수 있습니다.' : '반려 사유를 적으세요.'; renderTodoPanel(); $('#tdReason')?.focus(); return; }
    if (!I.form.by.trim() || !I.form.role) { I.msg = '담당자 정보를 읽지 못해 보낼 수 없습니다. 화면을 새로 고친 뒤 다시 해 주세요.'; renderTodoPanel(); return; }
    return act(task, '승인', () => postJ(API.process + `/api/todolist/${encodeURIComponent(task.id)}/reject-card`, {
      decision: I.decId, by: I.form.by.trim(), role: I.form.role, reason }), { say: '반려', toast: REJECTED, done: () => { I.dec = null; } });
  }

  async function selectCard(task, toast) {
    if (!window.hydInbox?.me?.()) return;
    const e = await act(task, '승인', () => postJ(API.process + `/api/todolist/${encodeURIComponent(task.id)}/select`, { decision: I.decId, option: I.form.option, by: I.form.by, role: I.form.role,
      reason: I.form.reason, fan_pct: I.form.fan, load_pct: I.form.load, review_id: matchingReviewId(task) }), { toast, done: () => { I.form.needPreview = false; } });
    // 다시 본 예측이 오래됐다는 거절: 승인 전에 [예측 다시 보기]로 지금 조건을 다시 확인해야 한다 — 그 단추를 승인 옆에 꺼내 보인다
    // 서버가 주는 기계용 코드(instance_mode.REVIEW_REQUIRED, G4-16)로 판정한다 — 안내 문장 글자로 판정하지 않는다
    // 설비가 명령을 받지 않아 막힌 것이면 그 까닭과 푸는 자리를 판이 스스로 말한다(풀면 사라진다) — 예측을 다시 볼 일이 아니다
    if (e && e.detail?.code === 'review_required' && !e.detail.needs_new_preview && blockedNow()) { I.form.refused = true; I.msg = ''; renderTodoPanel(); return; }
    if (e && e.detail?.code === 'review_required') { I.form.needPreview = true; I.form.review = null; I.msg = UI.words(String(e.message || '').replace(UI.ID_RE, m => UI.names[m] ? `「${UI.names[m]}」` : m)).replace(/[.\s]*$/, '') + `. [${UI.t('btn.preview')}]로 지금 조건을 다시 확인한 뒤 승인하세요.`; renderTodoPanel(); }
  }
  // 지금 고른 안의 명령을 설비가 받지 못하는가
  const blockedNow = () => !!I.dec && !!window.hydApprove.plantBlock((I.dec.options || []).find(o => o.id === I.form.option), caseAsset(I.dec));
  function matchingReviewId(task) {
    const parameters = paramsOf();
    return window.hydCards?.reviewMatches(I.form.review, I.decId, I.form.option, parameters, { workitem: task.id }) ? I.form.review.id : null;
  }
  function submitTask(task, output) {
    return act(task, '단계', () => postJ(API.process + `/api/todolist/${encodeURIComponent(task.id)}/submit`, { output, by: actor() }), { toast: '제출했습니다. 다음 단계로 넘어갑니다.' });
  }

  /* ------------------------------------------------ 한 건(본: process-gpt-lite InstanceHeader): 머리 → 내가 할 일 | 결과 → 진행 상황 카드(목록 / 흐름 그림)
     뼈대는 처리 건이 바뀔 때 한 번만 만들고, 그 뒤에는 조각(머리 · 카드 · 그림 · 단계 아래 칸)만 바뀐 것을 고친다 —
     2초마다 다시 읽어도 쓰던 칸 · 펼친 접기 · 옆으로 민 그림이 그대로다. */
  function ensureRecord(view) {
    if (!window.hydRecord) return null;
    if (!I.record) {
      I.recordHost = document.createElement('div'); I.recordHost.id = 'instRecord';
      I.record = hydRecord.mount(I.recordHost, { mine: () => new Set(I.asked.concat(I.todo).filter(t => t.proc_inst_id === I.sel).map(t => t.id)),
        // 아직 시작하지 않은 단계의 옆 판: 흐름 정의에 적힌 담당 · 읽을 값 · 만들 값(taskDetail.js)
        planned: actId => (I.view && window.hydTaskDetail ? hydTaskDetail.planned(I.view, actId) : null),
        onDraw: () => { fillSlots(); if (renderRecovery()) I.sig = null; fillAi(); openPending(); } });   // 단계 줄이 그려진 뒤: 그 아래 칸(단추 · 복구 묶음)과 승인 판의 AI 판단 한 줄을 제자리에
      I.record.keep = true;
    }
    I.recordFor = view.instance.proc_inst_id;
    return I.record;
  }
  function feedRecord() {
    if (I.view && window.hydStream) hydStream.fromPoll(I.view.events);
    if (I.view && I.record && I.recordFor === I.view.instance.proc_inst_id) I.record.update(I.view);
  }
  // 주소(#/instances/<처리 건>/task/<단계>) · 알림으로 온 단계: 그 단계가 그려지면 옆 판을 연다. 지금 내가 처리할 단계면 판을 열지 않는다 — 「내가 할 일」이 그 자리다
  function openPending() {
    const wid = I.pendingStep; if (!wid || !I.record || !I.record.model || I.recordFor !== I.sel) return;
    if (!I.record.model.steps.some(x => x.key === wid)) return;
    I.pendingStep = null;
    if (!I.asked.concat(I.todo).some(t => t.id === wid)) I.record.openSheet(wid);
  }
  const alertIdOf = inst => { const v = vars(inst); return v.alert_id || (v.alert || {}).alertId || ''; };
  const flowNameOf = view => UI.flowName(view.definition?.processDefinitionName || UI.defName(view.instance.proc_def_id));
  /* 몇 단계 가운데 몇을 끝냈나(진행 막대와 보조 줄이 함께 쓴다). 센 것만 쓴다: 분자는 끝난 단계, 분모는 지나온 단계 + 정해진 남은 단계.
     길이 갈리는 곳(아직 나지 않은 결과가 정한다) 뒤는 가장 짧은 가지만큼만 분모에 넣고, 그때는 「n/m」이라 하지 않고 「n단계 완료」라고만 한다(open) */
  function progressOf(view) {
    const path = window.hydFlow ? hydFlow.pathModel(view.definition || {}, view.workitems, view.instance) : { nodes: [] };
    // 끝 이벤트까지 간 건은 지나온 단계가 모두 끝난 것이다 — 기한이 지나 시계가 끊은 단계(납기가 늦은 입고 확인)도 더 기다리지 않는다. 4/5에서 멈춘 막대는 할 일이 남은 것처럼 읽혔다.
    // 끝까지 가지 못하고 닫힌 건(보고에 end_event 가 있다)은 멈춘 데까지만 찬다
    const through = view.instance.status === 'COMPLETED' && !(vars(view.instance).result_report || {}).end_event;
    const done = path.nodes.filter(n => n.state === 'done' || (through && n.state === 'cancel')).length;
    const tail = path.fork ? Math.min(...path.fork.branches.map(b => b.steps.length + (b.more ? 1 : 0))) : 0;
    return { done, total: path.nodes.length + tail, open: !!path.fork };
  }
  // 머리의 보조 줄(lite 「정의 이름 · 시작 시각 · n/m 단계」): 무슨 사건(경보 이름 — 없으면 흐름 이름) · 언제 시작 · 몇 단계 가운데 몇 · 걸린 시간
  function metaLine(view, pr) {
    const inst = view.instance, v = vars(inst), bits = [];
    if (isSystemJob(inst)) bits.push('시스템 작업');
    bits.push(v.pattern ? UI.patternName(v.pattern) : flowNameOf(view));
    if (inst.start_date) bits.push(`${UI.dateTime(inst.start_date)} 시작`);
    if (pr.total && (pr.done || !pr.open)) bits.push(pr.open ? `${pr.done}단계 완료` : `${pr.done}/${pr.total} 단계`);
    const span = inst.start_date && inst.end_date ? Date.parse(inst.end_date) - Date.parse(inst.start_date) : NaN;
    if (inst.status !== 'RUNNING' && span >= 0 && window.hydTrace) bits.push(`${hydTrace.fmtMs(span)} 걸림`);
    const again = view.repeats || inst.repeats; if (again) bits.push(`${againText(again)}${again.last_at ? `(마지막 ${shortTime(again.last_at)})` : ''}`);
    return esc(bits.filter(Boolean).join(' · '));      // 경보 번호는 읽는 값이 아니라 찾을 때 쓰는 번호다 — 머리 줄에 두지 않고 「…」의 「경보 번호 복사」로 낸다
  }
  // 끝난 건은 결과 카드. 진행 중인데 멈춘 단계가 있으면 그 자리에 무엇이 멈췄고 어디서 조치하는지
  function topCardHtml(view) {
    const inst = view.instance;
    if (inst.status !== 'RUNNING') {
      const html = window.hydResultReport ? hydResultReport.html(view) : '';
      if (html) return html;
      return UI.card({ cls: 'case-result', attrs: 'aria-label="결과"', title: '결과', body: `<p class="result-main">${esc(outcomeOf(inst).label)}</p><p class="result-sub">무엇을 했는지는 아래 진행 상황에서 봅니다.</p>` });
    }
    const a = view.attention;
    if (!a) return '';
    const rows = (a.steps || []).map(s => `<li><span><b>${esc(UI.flowName(s.name))}</b> ${s.label && s.kind !== 'pending' && s.label !== a.label ? `<span class="muted">· ${esc(s.label)}</span>` : ''}${s.reason ? `<br>${esc(UI.logText(s.reason))}` : ''}</span>${s.workitem ? `<button type="button" class="btn" data-variant="outline" data-size="sm" data-goto-step="${esc(s.workitem)}">이 단계에서 조치하기</button>` : ''}</li>`).join('');
    return `<div class="alert" data-variant="destructive" role="status" aria-label="멈춘 단계">${UI.icon('triangle-alert')}<h2>${esc(/사람 조치 필요/.test(a.label || '') ? a.label : `사람 조치 필요 — ${a.label || '멈춤'}`)}</h2><section><ul class="stuck-list">${rows}</ul></section></div>`;
  }
  function flowNotes(view) {
    const inst = view.instance, heir = view.taken_over; let html = '';
    // 같은 경보를 새 흐름(판본)의 처리 건이 이어받았다: 이 건은 무엇까지만 하는지와 그 건으로 가는 길. 끝난 건은 결과 카드가 같은 말과 길을 갖는다
    if (heir && inst.status === 'RUNNING') html += `<p class="muted">같은 경보가 다시 울려 「${esc(UI.flowName(heir.name))}」 흐름의 새 처리 건이 이어받았습니다. 이 처리 건은 하던 일만 마무리합니다. <a class="go" href="#/instances/${esc(encodeURIComponent(heir.instance))}">새 처리 건 보기</a></p>`;
    if (inst.status === 'RUNNING' && inst.flow_state?.end_arrivals?.length) html += `<p class="muted">${esc(UI.t('inst.endWaiting'))}</p>`;
    const waiting = Object.entries(inst.flow_state?.dependency_schedule || {}).filter(([id, spec]) => spec.flow_arrived && view.workitems.some(w => w.id === id && w.status === 'TODO'));
    waiting.forEach(([id, spec]) => {
      const task = view.workitems.find(w => w.id === id);
      const producers = [...new Set(spec.requires.map(dep => view.workitems.find(w => w.id === dep.workitem)?.activity_name || dep.activity))];
      const missingInitial = (spec.waiting_for || []).filter(x => x.reason === 'initial_input_unavailable').map(x => hydTaskDetail.varName(x.variable, view));
      const reason = missingInitial.length ? `시작할 때 넣어야 하는 값(${missingInitial.join(', ')})이 없습니다. 값을 넣어 새 처리 건을 시작하세요.`
        : (spec.waiting_for || []).some(x => x.reason === 'fresh_output_unavailable') ? '앞 단계가 새 결과를 내지 않아 기다리는 중입니다.' : `${producers.map(UI.flowName.bind(UI)).join(', ')}의 결과가 나오면 시작합니다.`;
      html += `<p class="muted"><b>${esc(UI.t('inst.waitingResult'))}</b> · ${esc(UI.flowName(task?.activity_name || spec.activity))}: ${esc(reason)}</p>`;
    });
    return html;
  }
  const setHtml = (node, html) => { if (node && node._html !== html) { UI.swap(node, html); node._html = html; return true; } return false; };      // swap: 2초마다 새로 읽어 다시 그려도 펼쳐 읽던 접기를 닫지 않는다
  // 진행 상황 카드의 보기: 목록(기본 — 단계 타임라인) / 흐름 그림. 그림은 고른 때에만 싣는다
  function applyView() {
    const box = $('#instDetail'); if (!box) return;
    box.querySelectorAll('[data-case-view]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.caseView === I.pview)));
    const rec = box.querySelector('#instRecord'), path = box.querySelector('#casePath');
    box.querySelector('.case-progress')?.setAttribute('data-view', I.pview);
    if (rec) rec.hidden = I.pview !== 'list';
    if (path) path.hidden = I.pview !== 'flow';
    if (I.pview === 'flow' && I.view) mountPath(I.view);
  }
  // 돌려주는 값: 글을 쓰는 중이라 건너뛴 자리가 있으면 true(다음 읽기에서 다시 그린다)
  function renderDetail() {
    const box = $('#instDetail');
    if (!I.view) {
      I.skelFor = null;
      box.innerHTML = I.mode && I.mode.error ? '' : !I.loaded ? '<div class="loading"><div class="skeleton sk-line" style="width:40%;height:20px"></div><div class="skeleton sk-line" style="width:70%"></div><div class="skeleton" style="height:120px;border-radius:12px"></div><div class="skeleton" style="height:240px;border-radius:12px"></div></div>' : I.sel && I.viewErr ? UI.errorBlock(UI.t('inst.cannotOpen'), String(I.viewErr).replace(/^\d{3}\s*/, ''), { retry: true })
        : !I.instances.length && !I.listError ? UI.emptyGo(UI.t('inst.empty'), UI.t('inst.emptySub'), 'scenario', UI.t('nav.scenario') + ' 열기') : UI.empty(UI.t('inst.select'), '왼쪽 목록에서 처리 건을 고르면 진행 상황이 여기에 보입니다');
      box.querySelector('[data-retry]')?.addEventListener('click', () => load(true));
      renderRecovery(); renderMore();
      return false;
    }
    const view = I.view, inst = view.instance, pid = inst.proc_inst_id;
    const record = ensureRecord(view);
    if (I.skelFor !== pid || !box.querySelector('#casePath')) {
      // 머리(lite InstanceHeader 의 제목 블록): 이름 + 상태 알약 → 보조 줄 → 진행 막대, 오른쪽 끝에 「…」. 그 아래 그 상황일 때만 놓이는 판 → 진행 상황 카드
      box.innerHTML = `<header class="case-head"><div class="case-head-main"><h2 class="case-title"></h2><p class="case-meta"></p></div>
          <div class="dropdown-menu pane-acts" id="caseMenu"><button type="button" class="btn" data-variant="ghost" data-size="icon-sm" id="caseMenu-trigger" aria-haspopup="menu" aria-controls="caseMenu-menu" aria-expanded="false" aria-label="더 보기" data-tooltip="더 보기" data-side="left">${UI.icon('ellipsis')}</button>
            <div id="caseMenu-popover" data-popover aria-hidden="true" data-align="end"><div role="menu" id="caseMenu-menu" aria-labelledby="caseMenu-trigger"><div role="menuitem" id="instReload" data-case-act="reload">${UI.actHtml('reload')}</div>${alertIdOf(inst) ? `<div role="menuitem" data-id-copy="${esc(alertIdOf(inst))}">${UI.actHtml('copy', '경보 번호 복사')}</div>` : ''}<div role="menuitem" data-case-act="flow">${UI.icon('maximize-2')}전체 흐름 보기</div><div role="menuitem" data-case-act="more">${UI.icon('file-json')}자세한 기록</div></div></div></div>
          <div class="case-bar"></div></header>
        <div id="todoPanel"></div><div id="caseTop"></div>
        <section class="card case-progress" aria-label="진행 상황"><header><h3>진행 상황</h3><div class="card-action">${UI.tabs([['list', '목록'], ['flow', '흐름 그림']], I.pview, 'data-case-view')}</div></header>
          <section><p class="case-live" data-record-side role="status"></p><div id="instRecord"></div><div id="casePath" hidden></div><div id="caseNotes"></div></section>
          <footer></footer></section>`;
      const slot = box.querySelector('#instRecord'); if (slot && I.recordHost) slot.replaceWith(I.recordHost);
      I.skelFor = pid; I.recoverIn = null;
    }
    let held = false;
    const pr = progressOf(view);
    setHtml(box.querySelector('.case-title'), `<span>${esc(inst.proc_inst_name || '이름 없는 처리 건')}</span>${stateChip({ ...inst, attention: view.attention }, false)}`);
    setHtml(box.querySelector('.case-meta'), metaLine(view, pr));
    setHtml(box.querySelector('.case-bar'), pr.total ? UI.progress(pr.done, pr.total, { label: '끝난 단계' }) : '');
    // 다음 할 일(4-3): 이 건이 따라간 흐름을 보러 가는 길 하나 — 카드 아래 고정 줄의 오른쪽 끝
    // 판본은 흐름을 고쳐 다시 배포했을 때(판본 2부터)만 적는다 — 처음 판(1)에서는 학생이 읽을 까닭이 없는 숫자다
    const ver = Number(inst.proc_def_version) > 1 ? ` · 판본 ${esc(inst.proc_def_version)}` : '';
    setHtml(box.querySelector('.case-progress > footer'), `<span class="muted">흐름 「${esc(flowNameOf(view))}」${ver}</span>${UI.goLink('flows', '흐름 보기')}`);
    // 내가 할 일(질문 · 승인 · 입력) — 쓰는 중이면 건드리지 않는다
    const panel = box.querySelector('#todoPanel');
    if (typingIn(panel)) held = true; else renderTodoPanel();
    refreshTop();
    const side = box.querySelector('[data-record-side]');
    if (side) {
      // 「끊겼습니다」는 정말 끊긴 때(다시 연결 중 · 끊김)에만 말한다 — 연결을 새로 맺는 1~2초(연결 중)에는 말하지 않는다(승인을 누른 직후 실패처럼 보였다). 이어져 있을 때는 아무 말도 두지 않는다
      const conn = window.hydStream ? hydStream.conn() : { state: 'off', text: '' }, lost = inst.status === 'RUNNING' && (conn.state === 'retry' || conn.state === 'off');
      setHtml(side, lost ? `<i class="dot"></i>실시간 연결이 끊겼습니다 — ${esc(conn.text)}. 2초마다 다시 읽습니다` : '');
    }
    applyView();
    setHtml(box.querySelector('#caseNotes'), flowNotes(view));
    if (record) record.update(view);
    if (fillSlots()) held = true;
    if (renderRecovery()) held = true;
    renderMore();
    return held;
  }
  // 내가 할 일 판이 없을 때 그 자리에 놓는 것: 끝난 건의 결과 카드 · 멈춘 단계 알림. 그 밖의 진행 중인 건에는 아무것도 두지 않는다 —
  // 지금 누가 무엇을 하는지는 머리의 상태 알약과 진행 상황의 지금 단계(그 아래 흘러나오는 줄)가 말한다
  function refreshTop() {
    const box = $('#instDetail'), panel = box && box.querySelector('#todoPanel'), top = box && box.querySelector('#caseTop'), view = I.view;
    if (!panel || !top || !view) return;
    setHtml(top, panel.firstElementChild && !panel.querySelector('[data-gone]') ? '' : topCardHtml(view));
  }
  const mineActs = view => I.asked.concat(I.todo).filter(t => t.proc_inst_id === view.instance.proc_inst_id).map(t => t.activity_id);
  // 흐름 그림의 상자를 누르면 옆 판: 지나온 단계는 그 단계가 남긴 것, 아직 시작하지 않은 단계는 정의에 적힌 담당 · 읽을 값 · 만들 값
  function pickNode(activityId) {
    const view = I.view; if (!view || !I.record) return;
    const rows = view.workitems.filter(w => w.activity_id === activityId && w.status !== 'TODO' && !UI.neverReached(w)).sort((a, b) => (b.generation || 0) - (a.generation || 0) || String(b.start_date || '').localeCompare(String(a.start_date || '')));
    I.record.openSheet(rows[0] && I.record.model && I.record.model.steps.some(x => x.key === rows[0].id) ? rows[0].id : 'act:' + activityId);
  }
  function mountPath(view) {
    const host = $('#casePath'); if (!host || !window.hydFlow) return;
    hydFlow.mount(host, view, { mine: mineActs(view), onPick: pickNode, autoHeight: true });
  }
  function openFullFlow() {
    const view = I.view; if (!view || !window.hydFlow) return;
    hydFlow.openFull(view, { mine: mineActs(view) });
  }
  function gotoStep(wid) {
    if (I.pview !== 'list') { I.pview = 'list'; applyView(); }
    const li = document.querySelector(`#instRecord .step[data-step="${CSS.escape(wid)}"]`); if (!li) return false;
    li.scrollIntoView({ block: 'center', behavior: 'smooth' });
    li.dataset.flash = ''; setTimeout(() => { delete li.dataset.flash; }, 1600);
    return true;
  }

  /* ------------------------------------------------ 단계 아래 칸: 그 상황일 때만 나오는 것
     실행 중인 AI 단계의 [실행 취소], 멈춘 단계의 [단계 닫기](사유 한 줄), 그리고 멈춘 단계가 있을 때의 복구 묶음(승인 재전달 · 폐기 · 다시 평가 · 이전 조치의 영향 · 다시 수행). */
  function stepExtra(w) {
    const view = I.view; if (!view || !w) return '';
    const inst = view.instance;
    const act = (view.definition?.activities || []).find(a => a.id === w.activity_id);
    const canClose = (w.agent_orch && w.agent_mode && (w.status === 'PENDING' || (w.status === 'IN_PROGRESS' && ['FAILED', 'CANCELLED'].includes(w.draft_status)))) || (act?.type === 'serviceTask' && w.status === 'PENDING');
    const closeBtn = canClose && inst.status === 'RUNNING' ? `<button type="button" class="btn" data-variant="outline" data-size="sm" data-close-task="${esc(w.id)}">${esc(UI.t('btn.closeTask'))}</button>` : '';
    const cancelBtn = w.agent_orch && w.agent_mode && inst.status === 'RUNNING' && w.status === 'IN_PROGRESS' && w.draft_status === 'STARTED' && w.consumer ? `<button type="button" class="btn" data-variant="outline" data-size="sm" data-cancel-task="${esc(w.id)}">${UI.icon('square')}${esc(UI.t('btn.cancelTask'))}</button>` : '';
    // 멈춘 까닭은 맨 위 「멈춤」 알림(topCardHtml)이 한 번 말한다 — 이 칸은 그 단계에서 할 수 있는 일(단추 · 복구 묶음)만 둔다. 같은 문장이 머리 알림 · 단계 줄 · 단계 아래에 세 번 나왔다
    const closing = I.closing && I.closing.id === w.id ? I.closing : null, isClose = closing?.kind === 'close';
    const reasonForm = closing ? `<div class="step-form" data-reason-form>${UI.section(isClose ? '멈춘 단계 닫기' : 'AI 단계 실행 취소', `<p class="muted wide">${isClose ? '이 단계를 취소로 닫습니다. 일이 된 것으로 기록하지 않습니다.' : 'AI 에이전트에게 하던 일을 멈추라고 요청합니다.'}</p>${UI.actorInput('data-close-by', closing.by || '')}${UI.field({ label: isClose ? UI.t('inst.closeReason') : UI.t('inst.cancelReason'), required: true, cls: 'wide', input: `<input data-close-reason value="${esc(closing.reason || '')}">` })}`)}${UI.actions(`<button type="button" class="btn" data-variant="ghost" data-size="sm" data-close-abort>${esc(UI.t('btn.cancel'))}</button><button type="button" class="btn" data-size="sm" data-close-go ${I.busy ? 'disabled' : ''}>${isClose ? '닫기 확정' : '취소 요청'}</button>`, I.pmsg.close || '')}</div>` : '';
    return closeBtn || cancelBtn || reasonForm ? `${closeBtn || cancelBtn ? `<div class="chips step-acts">${closeBtn}${cancelBtn}</div>` : ''}${reasonForm}` : '';
  }
  function fillSlots() {
    const host = I.recordHost, view = I.view; if (!host || !view) return false;
    let held = false;
    const byId = new Map(view.workitems.map(w => [w.id, w]));
    host.querySelectorAll('.step[data-key] [data-step-slot]').forEach(slot => {
      const li = slot.closest('.step'), w = byId.get(li.dataset.step);
      let extra = slot.querySelector(':scope > [data-slot-extra]');
      if (!extra) { extra = document.createElement('div'); extra.dataset.slotExtra = ''; slot.prepend(extra); }
      if (typingIn(extra)) { held = true; return; }
      setHtml(extra, w ? stepExtra(w) : '');
    });
    return held;
  }
  /* 복구 묶음: 평소에는 「자세한 기록」의 「다시 수행 · 복구」 보기에, 멈춘 단계가 있을 때는 그 단계 아래에 놓는다(같은 DOM 을 옮긴다 — 쓰던 칸이 남는다) */
  function recoverHost() {
    if (!I.recover) {
      I.recover = document.createElement('div'); I.recover.className = 'recover';
      I.recover.innerHTML = '<p class="muted" data-recover-lead></p><div data-approvals></div><div id="taskDeferralPanel"></div><div id="effectsPanel"></div><div id="reworkPanel"></div><div data-rework-history></div>';
    }
    return I.recover;
  }
  function renderRecovery() {
    const view = I.view, home = $('#caseRecoverHome'); if (!home) return false;
    const host = recoverHost();
    if (!view) { if (host.parentElement) host.remove(); home.innerHTML = UI.empty('고른 처리 건이 없습니다', '왼쪽 목록에서 처리 건을 고르면 여기에 보입니다', 'compact'); home._html = null; return false; }
    // 그 상황인가: 서버가 멈춘 단계를 알렸거나(attention), 실패한 승인 전달이 있다
    const stuck = ((view.attention || {}).steps || []).map(s => s.workitem).filter(Boolean);
    const slot = stuck.map(wid => I.recordHost?.querySelector(`.step[data-step="${CSS.escape(wid)}"] [data-step-slot]`)).find(Boolean) || null;
    const target = slot || home;
    if (typingIn(host)) return true;
    if (host.parentElement !== target) { if (target === home) { home.innerHTML = ''; home._html = null; } target.appendChild(host); }
    if (slot) setHtml(home, `<p class="muted">멈춘 단계가 있어 복구 기능을 그 단계 아래에 놓았습니다. <button type="button" class="btn" data-variant="link" data-goto-step="${esc(stuck[0])}">그 단계로 가기</button></p>`);
    if (slot) host.dataset.inStep = ''; else delete host.dataset.inStep;
    setHtml(host.querySelector('[data-recover-lead]'), slot ? '이 단계에서 할 수 있는 일입니다. 필요한 것을 펼치세요.' : view.instance.status === 'RUNNING' ? '조건이 바뀌어 판단부터 다시 하거나, 이미 나간 조치를 정리할 때 씁니다. 단계가 멈추면 그 단계 아래에 같은 것이 나옵니다.' : '');
    const ap = host.querySelector('[data-approvals]');
    const folds = new Map([...ap.querySelectorAll('details')].map(d => [d.querySelector('summary')?.textContent.trim(), d.open]));
    if (setHtml(ap, approvalHtml(view) + effectRetryHtml(view))) {
      ap.querySelectorAll('details').forEach(d => { const k = d.querySelector('summary')?.textContent.trim(); if (folds.has(k)) d.open = folds.get(k); });
      wireApprovalButtons(ap);
    }
    window.hydTaskDeferral?.mount(host.querySelector('#taskDeferralPanel'), { view, by: actor(), changed: () => load(true) });
    window.hydEffects?.mount(host.querySelector('#effectsPanel'), { view, by: actor(), changed: () => load(true) });
    window.hydRework?.mount(host.querySelector('#reworkPanel'), { view, by: actor(), changed: () => load(true) });
    setHtml(host.querySelector('[data-rework-history]'), (view.reworks || []).length ? UI.fold(`${esc(UI.t('inst.reworkHistory'))} <span class="muted">${view.reworks.length}건</span>`, view.reworks.map(r => `<p>${esc(Number(r.generation) + 1)}${esc(UI.t('inst.gen'))} · ${esc(UI.who(r.request.by))} (${esc(who(r.request.role))}) · ${esc(r.request.reason)}</p>`).join('')) : '');
    return false;
  }
  // 재전달 · 폐기 폼의 승인 역할: 승인 기록에 남은 역할을 읽기 전용으로 보이고 값은 숨은 칸에 싣는다. 못 읽었으면 그 까닭
  const roleField = (key, r) => r ? UI.readonly('승인 역할', esc(who(r))) + `<input type="hidden" data-retry-role="${esc(key)}" value="${esc(r)}">`
    : `<input type="hidden" data-retry-role="${esc(key)}" value=""><p class="muted" data-tone="danger">승인 기록에서 승인 역할을 읽지 못했습니다.</p>`;
  /* 멈춘 시스템 단계를 다시 하는 판. 무엇이 되는지는 서버가 정한다(처리 건의 attention 단계 행동):
       effect_retry — 승인한 내용이 있는 단계(정비 요청 등록 · 승인 뒤 MCP 호출)를 그 내용 그대로 다시 보낸다. 역할은 그 승인을 한 역할(retry_role)
       step_retry   — 승인한 내용이 없는 단계를 다시 한다. retry_role 이 비어 있으면 담당자의 아무 역할이나 된다
     둘 다 같은 주소(effect-retry)로 보낸다. 까닭은 맨 위 「멈춤」 알림이 말한다 */
  function effectRetryHtml(view) {
    const byId = new Map(view.workitems.map(w => [w.id, w]));
    return ((view.attention || {}).steps || []).filter(s => (s.actions || []).some(x => x === 'effect_retry' || x === 'step_retry')).map(s => {
      const w = byId.get(s.workitem), same = s.actions.includes('effect_retry'), role = s.retry_role || (same ? '' : window.hydInbox?.me?.()?.roles?.[0] || ''), f = retryForm(w.id);
      return UI.fold(`「${esc(UI.flowName(w.activity_name || w.activity_id))}」 단계 다시 하기`, `<div data-approval-panel="${esc(w.id)}"><p class="muted">${same ? '문제를 해결한 뒤, 승인한 내용 그대로 다시 보냅니다.' : '문제를 해결한 뒤, 이 단계를 처음부터 다시 합니다.'}</p>
      ${UI.section('', `${UI.actorInput(`data-retry-by="${esc(w.id)}"`, f.by)}${same ? roleField(w.id, role) : `<input type="hidden" data-retry-role="${esc(w.id)}" value="${esc(role)}">`}`)}
      ${UI.actions(`<button type="button" class="btn" data-size="sm" data-effect-retry="${esc(w.id)}" ${I.busy || !role ? 'disabled' : ''}>${esc(same ? UI.t('btn.retry') : '이 단계 다시 하기')}</button>`, I.pmsg[w.id] || '')}</div>`, { open: true }); }).join('');
  }
  // 재전달 · 폐기 폼의 칸 값은 다시 그려도 남도록 상태에 둔다(작업 id 마다). 담당자 기본값은 지금의 승인자 칸 값("나"면 그 id)
  function retryForm(key) {
    const f = I.retryForm[key] || (I.retryForm[key] = { by: null, role: '', reason: '' });
    if (f.by == null || (String(f.by).startsWith('user:') && f.by !== actor())) f.by = actor();
    return f;
  }
  // A147: 승인 폐기 요청은 보내기 전에 sessionStorage 에 보존(같은 request_id) — 응답을 잃으면 같은 요청으로 결과만 다시 확인한다(instanceRework.js 와 같은 방식)
  const discardKey = wid => 'hyd:discard:' + wid;
  function discardPending(wid) { try { return JSON.parse(sessionStorage.getItem(discardKey(wid)) || 'null'); } catch (_) { return I.discardPending?.[wid] || null; } }
  function setDiscardPending(wid, req) {
    I.discardPending = { ...(I.discardPending || {}), [wid]: req };
    try { req ? sessionStorage.setItem(discardKey(wid), JSON.stringify(req)) : sessionStorage.removeItem(discardKey(wid)); } catch (_) { /* in-memory copy above */ }
    if (!req) delete I.discardPending[wid];
  }
  function approvalHtml(view) {
    // 전달까지 끝나 더 할 일이 없는 승인은 여기 두지 않는다 — 누가 무엇을 승인했는지는 진행 상황의 그 단계에 있다
    return (view.approvals || []).map(a => {
      const p = a.payload || {}, step = view.workitems.find(w => w.id === a.todo_id), option = (p.plan || {}).option || {};
      const last = (a.history || []).at(-1), reviewRequired = last?.kind === 'review_required';
      // 승인한 뒤 조건이 바뀌어 멈춘 명령만 — 승인한 안에 설비 명령이 없어 멈춘 단계는 다시 판단하거나 승인을 폐기할 일이 아니다(그 단계에서 할 수 있는 일은 서버가 정한다)
      const commandPending = ((view.attention || {}).steps || []).some(s => (s.actions || []).includes('rework') && view.workitems.some(w => w.id === s.workitem && w.tool === 'incident:command' && w.status === 'PENDING'));
      const reviewable = view.instance.status === 'RUNNING' && (a.status === 'FAILED' || (a.status === 'DELIVERED' && commandPending));
      let lost = discardPending(a.todo_id);
      if (lost && a.status === 'DISCARDED') { setDiscardPending(a.todo_id, null); lost = null; }   // the server holds the outcome: nothing to replay
      if (!lost && !reviewable && a.status !== 'FAILED' && a.status !== 'DISCARDED') return '';
      const f = retryForm(a.todo_id), dp = I.discardPreview[a.todo_id];
      const retry = lost ? `<p>앞서 보낸 폐기 요청의 답을 받지 못했습니다. [폐기 결과 확인]을 누르면 같은 요청의 결과만 확인합니다. 두 번 처리되지 않습니다.</p>${UI.actions(`<button type="button" class="btn" data-variant="outline" data-size="sm" data-discard-retry="${esc(a.todo_id)}" ${I.busy ? 'disabled' : ''}>폐기 결과 확인</button>`, I.pmsg[a.todo_id] || '')}`
        : reviewable ? `<p class="muted">${reviewRequired ? '승인한 뒤 조건이 달라져 이 승인은 전달할 수 없습니다. 「다시 수행」으로 새 판단과 승인을 받으세요.' : a.status === 'FAILED' ? '승인한 내용은 그대로 남아 있습니다. 문제를 해결한 뒤 같은 내용을 다시 전달할 수 있습니다.' : '조건이 바뀌어 명령을 보내지 않았으면 「다시 수행」으로 판단을 새로 받으세요. 사건이 이미 끝났으면 [영향 보기]로 확인한 뒤 승인을 폐기할 수 있습니다.'}</p>
        ${UI.section('', `${UI.actorInput(`data-retry-by="${esc(a.todo_id)}"`, f.by)}${roleField(a.todo_id, p.role || '')}
        ${UI.field({ label: '폐기 사유', cls: 'wide', hint: '사건이 끝났고 실제로 나간 조치가 없을 때만 승인을 폐기하고 처리 건을 취소할 수 있습니다.', input: `<input data-discard-reason="${esc(a.todo_id)}" value="${esc(f.reason)}" placeholder="이 조치를 하지 않고 끝내는 까닭">` })}`)}
        ${UI.actions(`${a.status === 'FAILED' && !reviewRequired ? `<button type="button" class="btn" data-size="sm" data-approval-retry="${esc(a.todo_id)}" ${I.busy ? 'disabled' : ''}>${esc(UI.t('btn.retry'))}</button>` : ''}<button type="button" class="btn" data-variant="outline" data-size="sm" data-approval-discard-preview="${esc(a.todo_id)}" ${I.busy ? 'disabled' : ''}>${esc(UI.t('btn.effects'))}</button>`, I.pmsg[a.todo_id] || '')}
        <div data-discard-preview role="status">${dp ? discardPreviewHtml(dp) : ''}</div>` : '';
      const discarded = a.status === 'DISCARDED' ? `<p class="muted">${last?.via === 'rework' ? '「다시 수행」으로 이 승인을 폐기했습니다. 새 판단과 새 승인이 필요합니다.' : '이 승인을 폐기하고 처리 건을 취소했습니다.'} 승인했던 내용은 기록에 남아 있습니다.</p>${UI.raw(last)}` : '';
      const name = UI.idText(option.name || p.option || '');
      return UI.fold(`「${esc(UI.flowName(step?.activity_name || '승인'))}」 전달 ${UI.deliveryChip(a.status)}`, `<div data-approval-panel="${esc(a.todo_id)}"><p>${name ? `‘${esc(name)}’ · ` : ''}${esc(who(p.role))} 역할로 승인 · 전달 ${esc(a.attempts)}번 시도</p>
        ${retry}${discarded}${a.error ? UI.raw(a.error, { title: '오류 원문' }) : ''}</div>`, { open: reviewable || a.status === 'FAILED' || !!lost });
    }).join('');
  }

  /* ------------------------------------------------ 「자세한 기록」 접기(한 건의 맨 아래 하나): 개발 · 운영용 보기를 조각 탭으로 바꿔 본다.
     접혀 있거나 고르지 않은 보기는 그리지 않는다. */
  function renderMore() {
    const fold = $('#caseMore'); if (!fold) return;
    UI.markViewTab($('#caseMoreTabs'), b => b.dataset.moreTab === I.more);
    fold.querySelectorAll('.case-more-pane').forEach(p => { p.hidden = p.dataset.more !== I.more; });
    if (!fold.open) return;
    const view = I.view, none = UI.empty('고른 처리 건이 없습니다', '왼쪽 목록에서 처리 건을 고르면 여기에 보입니다', 'compact');
    if (I.more === 'log') { const box = $('#caseLog'); setHtml(box, view ? logPane(view) : none); box.querySelector('[data-events-more]')?.addEventListener('click', () => { I.eventsShown += 40; box._html = null; renderMore(); }); }
    if (I.more === 'values') setHtml($('#caseValues'), view ? valuesPane(view, vars(view.instance)) : none);
    if (I.more === 'graph') setHtml($('#caseGraph'), view ? graphHtml(view.instance) : none);
  }
  /* 처리 건 값: 이름 · 값 · 낸 단계를 한 표로. 판단 · 경보 같은 묶음 값은 진행 상황의 그 단계에 풀어 두었으므로 여기서는 한 줄 요약만 보이고, 받은 그대로는 맨 아래 원문 접기 하나에 있다 */
  function valuesPane(view, v) {
    const inst = view.instance, T = window.hydTaskDetail, d = I.dec || (I.record && I.recordFor === inst.proc_inst_id && I.record.model ? I.record.model.decision : null);
    const from = key => { const s = (inst.variable_sources || {})[key], w = s?.kind === 'workitem' ? view.workitems.find(x => x.id === s.id) : null; return s?.kind === 'input' ? UI.givenFrom(inst) : s?.kind === 'workitem' ? UI.flowName(w?.activity_name || s.activity) : s?.kind === 'runtime' ? '흐름 엔진' : '기록 없음'; };
    // 사람 · 역할의 이름만 따로 적은 값(approved_by_name · approved_role_name)은 바로 위 줄과 같은 말일 때가 많다 — 같으면 한 번만 보인다(원문 접기에는 그대로 있다)
    const shown = new Map((inst.variables_data || []).map(r => [r.key, T.brief(r.key, r.value, d, view)])), twin = k => /_name$/.test(k) && shown.has(k.slice(0, -5)) && shown.get(k) === shown.get(k.slice(0, -5));
    const rows = (inst.variables_data || []).filter(r => !['text', 'cliagents_session_id'].includes(r.key) && !twin(r.key)).map(r => `<tr><td class="io-name">${esc(T.varName(r.key, view))}</td><td>${esc(shown.get(r.key)) || '<span class="muted">값 없음</span>'}</td><td>${esc(from(r.key))}</td></tr>`).join('');
    return `<dl class="kv"><dt>${esc(UI.t('inst.started'))}</dt><dd>${esc(UI.dateTime(inst.start_date))}</dd>${inst.end_date ? `<dt>${esc(UI.t('inst.ended'))}</dt><dd>${esc(UI.dateTime(inst.end_date))}</dd>` : ''}<dt>처리 건 번호</dt><dd class="mono">${esc(inst.proc_inst_id)}</dd><dt>흐름</dt><dd>${esc(flowNameOf(view))} <span class="muted">· 판본 ${esc(inst.proc_def_version ?? '')}</span></dd></dl>
      <h3 class="case-sub">지금 값</h3>${rows ? `<div class="table-container"><table class="table cr-table io-table"><thead><tr><th>이름</th><th>값</th><th>낸 단계</th></tr></thead><tbody>${rows}</tbody></table></div>` : `<p class="muted">${esc(UI.t('empty.noData'))}</p>`}
      ${UI.raw(v, { title: '지금 값 원문' })}${inst.initial_variables == null ? '' : UI.raw(inst.initial_variables, { title: '시작 값 원문' })}`;
  }
  /* 단계 표 원문: 작업 행마다 엔진의 상태 값 · 시각 · 메모 · 출력 원문 + 에이전트 활동(도구 호출 · 결과 묶음).
     실제로 한 단계를 진행 상황과 같은 차례로 세우고, 가지 않은 단계(다른 갈래)는 이름만 접어 둔다. 낸 값은 이름만이 아니라 값까지 적는다 — 미달인 건의 효과 확인에 「회복」이라고만 적혀 회복한 것으로 읽혔다 */
  const outText = out => Object.entries(out || {}).filter(([k, x]) => !['text', 'cliagents_session_id'].includes(k) && x != null && x !== '').map(([k, x]) => { const name = UI.terms['var.' + k] || hydWords.fieldName(k);
    return typeof x === 'object' ? name : `${name}: ${String(hydTaskDetail.brief(k, x, null)).slice(0, 120)}`; }).join(' · ');
  function logPane(view) {
    const doer = id => /^sys:/.test(String(id || '')) ? hydWords.system(id) : who(id);
    const went = view.workitems.filter(w => !UI.neverReached(w)).sort(UI.workitemOrder(view)), skipped = [...new Set(view.workitems.filter(w => UI.neverReached(w)).map(w => UI.flowName(w.activity_name)))];
    const rows = went.map(w => `<tr data-status="${esc(w.status)}"><td>${esc(UI.flowName(w.activity_name))}${w.generation ? `<br><span class="muted">${esc(w.generation + 1)}${esc(UI.t('inst.gen'))}</span>` : ''}</td><td>${esc(UI.status(w.status))}${w.draft_status && w.status !== 'DONE' ? `<br><span class="muted">${esc(UI.status(w.draft_status))}</span>` : ''}</td>
      <td>${esc(doer(w.user_id))}</td>
      <td class="num">${w.start_date ? `${esc(UI.time(w.start_date))}${w.end_date ? '<br>→ ' + esc(UI.time(w.end_date)) : ''}${w.due_date && !w.end_date ? `<br><span class="muted">${esc(UI.t('inst.due'))} ${esc(UI.time(w.due_date))}</span>` : ''}` : '–'}</td>
      <td class="case-memo">${[outText(w.output), hydRecord.plainLog(w.log)].filter(Boolean).map(t => `<p>${esc(t)}</p>`).join('')}${UI.raw({ id: w.id, activity_id: w.activity_id, output: w.output, log: w.log, generation: w.generation, agent_orch: w.agent_orch, agent_mode: w.agent_mode, consumer: w.consumer, draft_status: w.draft_status, supersedes_id: w.supersedes_id, gateway_decisions: w.gateway_decisions })}</td></tr>`).join('');
    // a tool call and its result become one record with the duration
    const evs = view.events.slice();
    const started = new Map(); evs.forEach(e => { if (e.event_type === 'tool_usage_started' && e.data?.tool_use_id) started.set(e.data.tool_use_id, e); });
    // A141: 최근 20건만 먼저, 나머지는 더 보기. 도구 이름은 UI.toolName(원문은 각 기록의 원문 접기에 그대로)
    const all = evs.reverse().filter(e => !(e.event_type === 'tool_usage_started' && evs.some(x => x.event_type === 'tool_usage_finished' && x.data?.tool_use_id === e.data?.tool_use_id)));
    const events = all.slice(0, I.eventsShown).map(e => {
      // 줄의 굵은 글: 시스템이 이름 붙인 사건(data.name — 「승인 접수」 · 「효과 확인 시작」 · 「결함 시뮬레이션의 [쿨러 열화 주입]」 …)은 그 이름으로 적는다.
      // 그런 이름이 없는 진행 기록만 「진행」이다(전에는 모두 「진행 · 담당자」라 무슨 일인지 알 수 없었다). AI 실행의 것(data.name 이 실행기 이름)은 사건 종류 그대로
      const named = typeof e.data?.name === 'string' && e.event_type !== 'task_started' && !e.data.tool && !e.data.goal ? UI.words(e.data.name) : '';
      let detail = eventDetail(e), name = e.job_id === 'TASK_REVIEW_REQUIRED' ? e.job_id : named || e.event_type;
      if (e.event_type === 'tool_usage_finished') { const s0 = started.get(e.data?.tool_use_id); if (s0) detail = `${UI.toolName(e.data.tool)} · ${hydTrace.fmtMs(new Date(e.timestamp) - new Date(s0.timestamp))}`; name = 'tool_usage_started'; }
      // A132: the worker says where the result came from (result_source file | message)
      const chips = e.event_type === 'task_completed' && e.data?.result_source === 'file' ? `<span class="muted">${esc(UI.t('inst.resultFile'))}</span>` : '';
      const actor = CREW[e.crew_type] || (/^cliagents:/.test(e.crew_type || '') ? 'AI 에이전트' : '');
      if (actor && (detail === actor || detail.startsWith(actor + ' · '))) detail = detail.slice(actor.length).replace(/^ · /, '');      // 「담당자 · 담당자」처럼 같은 이름을 두 번 적지 않는다
      return UI.eventRecord({ time: e.timestamp, name, actor, detail, raw: e.data, chips });
    }).join('') + UI.moreButton(all.length - I.eventsShown, 'data-events-more', { what: '이전 활동', unit: '건' });
    return `<h3 class="case-sub">${esc(UI.t('inst.steps'))} ${went.length}줄</h3><div class="table-container"><table class="table case-table log-table"><thead><tr><th>${esc(UI.t('inst.stepTable.step'))}</th><th>${esc(UI.t('inst.stepTable.status'))}</th><th>${esc(UI.t('inst.stepTable.who'))}</th><th>${esc(UI.t('inst.stepTable.when'))}</th><th>낸 값 · 메모</th></tr></thead><tbody>${rows}</tbody></table></div>
      ${skipped.length ? UI.fold(`가지 않은 단계 ${skipped.length}개`, `<p class="muted">흐름이 다른 갈래로 가서 하지 않은 단계입니다: ${esc(skipped.join(' · '))}</p>`) : ''}
      <h3 class="case-sub">활동 기록 ${view.events.length}줄</h3><div class="stream-log case-events">${events || `<p class="muted">${esc(UI.t('empty.noData'))}</p>`}</div>`;
  }
  // 지식 지도 반영 표의 「지식」 칸: 그 단계가 가리키는 지식 항목의 종류(지식 지도의 이름 — enterprise.js LABEL_KO 와 같은 말)
  const KNOWLEDGE_KIND = { Task: '단계', Event: '이벤트', Gateway: '분기' };
  function graphHtml(inst) {
    const g = I.graph;
    if (!g && !I.caseProjection) return `<p class="muted">${esc(UI.t('loading'))}</p>`;   // 이 탭을 연 뒤 첫 읽기가 끝나기 전
    const pending = g && g.projection, cases = I.caseProjection;
    const sync = `<p>${esc(UI.t('inst.projectionPending'))}: ${pending ? esc(pending.pending) + '건' : esc(UI.t('inst.projectionNone'))} · ${esc(UI.t('inst.projectionAll'))}: ${cases && !cases.error ? esc(cases.pending) + '건' : esc(UI.t('inst.projectionNone'))}</p>
      ${cases && cases.worker_running === false ? `<div class="alert" data-variant="destructive" role="status">${UI.icon('circle-alert')}<h2>지식 지도에 반영하는 작업이 멈춰 있습니다</h2><section>반영이 늦어집니다. 잠시 뒤에도 그대로면 시스템 › 시스템 구성에서 흐름 엔진의 상태를 확인하세요.</section></div>` : ''}
      ${cases && cases.error ? `<p class="muted" data-tone="danger">반영 상태를 읽지 못했습니다: ${esc(cases.error)}</p>` : ''}
      ${cases?.knowledge ? `<p class="muted">지식 지도와 맞춰 본 때: <span data-knowledge-checked>${esc(knowledgeChecked(cases))}</span>${cases.knowledge.last_error ? '<br><span class="muted" data-tone="danger">맞춰 보지 못했습니다: ' + esc(cases.knowledge.last_error) + '</span>' : ''}</p>` : ''}
      ${pending && pending.last_error ? UI.raw(pending.last_error, { title: pending.last_error.startsWith('ProjectionConflict:') ? '반영이 멈춘 까닭 (오류 원문)' : '반영을 다시 시도하는 중 (오류 원문)' }) : ''}
      ${pending?.last_error?.startsWith('ProjectionConflict:') || cases?.items?.some(x => x.last_error?.startsWith('ProjectionConflict:')) ? `<div class="alert" data-variant="destructive" role="status">${UI.icon('circle-alert')}<h2>지식 지도 자동 반영이 멈췄습니다</h2><section>이 처리 건의 기록과 지식 지도의 내용이 서로 달라 자동 반영을 멈췄습니다. 이 화면에서는 고칠 수 없습니다. 아래 오류 원문과 함께 시스템 관리자에게 알리세요.</section></div>` : ''}
      ${cases && (cases.items || []).some(x => x.last_error) ? UI.raw(cases.items.filter(x => x.last_error), { title: '사건 · 판단 반영 오류' }) : ''}`;
    if (!g) return sync + `<p class="muted">${esc(UI.t('loading'))}</p>`;
    if (g.error) return sync + `<p class="muted">${esc(UI.t('error.load'))}: ${esc(g.error)}</p>`;
    const cy = UI.raw(g.cypher, { title: UI.t('inst.query'), lang: 'cypher' }) + UI.raw(g.params, { title: '쿼리에 넣은 값' });
    const x = g.graph;
    if (!x) return sync + '<p class="muted">이 처리 건은 아직 지식 지도에 반영되지 않았습니다.</p>' + cy;
    const rows = (x.workitems || []).map(w => `<tr data-status="${esc(w.status)}"><td>${esc(UI.flowName(w.activity_name || w.activity_id || ''))}</td><td>${UI.neverReached(I.view.workitems.find(y => y.id === w.id)) ? UI.chipText('가지 않음') : UI.chip(w.status)}</td><td>${w.executes ? `${esc(UI.flowName(w.executes_name || ''))}<br><span class="muted">${esc(KNOWLEDGE_KIND[w.executes_type] || w.executes_type || '')}</span>` : '–'}</td><td>${w.assigned_to ? w.assigned_to.split(',').map(id => esc(who(id))).join(', ') : '–'}</td></tr>`).join('');
    const warnings = (x.warnings || []).map(w => `<p class="muted" data-tone="danger">확인 필요: ${esc(w)}</p>`).join('');
    const version = x.definition || {};
    return sync + warnings + `<p>흐름 <b>${esc(flowNameOf(I.view))}</b> · 판본 ${esc(version.version || x.process.version || '')}${x.asset ? ` · ${esc(UI.t('dec.asset'))} ${esc(x.asset)}` : ''}</p>
      <div class="table-container"><table class="table case-table"><thead><tr><th>${esc(UI.t('step'))}</th><th>${esc(UI.t('inst.stepTable.status'))}</th><th>${esc(UI.t('knowledge'))}</th><th>${esc(UI.t('inst.stepTable.who'))}</th></tr></thead><tbody>${rows}</tbody></table></div>${cy}`;
  }
  // 기록 줄의 「누가」: 실행기 이름(cliagents:claude-code) 같은 내부 값을 그대로 보이지 않는다. 값 이름(영문 키)은 이름 사전으로, 원문(JSON)은 그 줄의 원문 접기에만 둔다
  const CREW = { agent: 'AI 에이전트', human: '담당자', result: '시스템' };
  // 출력 이름: 업무 값만 이름으로 적는다. 끝맺는 글(text)과 AI 실행기가 붙이는 실행 번호(cliagents_session_id)는 값 이름이 아니다 — 원문 접기에 그대로 있다
  const valueNames = keys => (keys || []).filter(k => !['text', 'cliagents_session_id'].includes(k)).map(k => UI.terms['var.' + k] || hydWords.fieldName(k)).join(', ');
  const plainContent = c => { const t = String(c || '').trim(); return /^[\[{]/.test(t) ? '결과를 JSON으로 냈습니다' : UI.clean(hydWords.text(t)).slice(0, 200); };
  function eventDetail(e) {
    const d = e.data || {};
    if (d.friendly) return UI.logText(d.friendly);
    if (d.tool) return `${UI.toolName(d.tool)}${d.input ? ' ' + String(hydWords.ask(d.tool, d.input) || '').slice(0, 120) : ''}${d.output ? ' → ' + String(hydWords.got(d.tool, d.output) || '').slice(0, 120) : ''}`;      // 처리 과정(trace.js)과 같은 요약 — JSON 원문은 각 기록의 원문 접기에
    if (d.goal) return `${UI.logText(d.goal)}${d.name ? ' · ' + UI.who(d.name) : ''}`;
    if (d.type === 'run_start') return 'AI 실행을 시작했습니다';
    if (d.type === 'text' && d.complete && !d.content) return '글을 다 썼습니다';
    if (d.by && typeof d.by === 'string' && !d.message && !d.note && !d.reason) return [UI.who(d.by), d.role ? UI.who(d.role) : ''].filter(Boolean).join(' · ');
    if (d.text || d.question) return humanQuestionText(d).slice(0, 160);
    return UI.logText(d.message || d.note || d.raw_error || d.reason || '') || (d.content ? plainContent(d.content) : '') || (d.output_keys ? UI.t('inst.output') + ' ' + valueNames(d.output_keys) : '') || (d.answer ? UI.t('form.answer') + ' ' + d.answer : '');
  }

  /* ------------------------------------------------ 단계 아래 칸의 단추(위임 한 번 — 칸은 스스로 다시 그려진다) */
  function wireStepButtons(box) {        // A161-U1: delegated once — the trace redraws its own steps
    if (box._stepWired) return; box._stepWired = true;
    box.addEventListener('click', async e => {
      const b = e.target.closest('[data-close-task],[data-cancel-task]');
      if (b) { I.closing = { id: b.dataset.closeTask || b.dataset.cancelTask, kind: b.dataset.closeTask ? 'close' : 'cancel', reason: '', by: actor() }; I.pmsg.close = ''; fillSlots(); return; }
      if (e.target.closest('[data-close-abort]')) { I.closing = null; fillSlots(); return; }
      const go = e.target.closest('[data-close-go]'); if (!go || I.busy || !I.closing) return;
      const reason = (I.closing.reason || '').trim(), by = (I.closing.by || '').trim();
      if (!by) { I.pmsg.close = '담당자 정보를 읽지 못했습니다. 화면을 새로 고친 뒤 다시 해 주세요.'; fillSlots(); return; }
      if (!reason) { I.pmsg.close = UI.t('form.err.reason'); fillSlots(); return; }
      I.busy = true; go.disabled = true;
      try { await postJ(API.process + `/api/todolist/${encodeURIComponent(I.closing.id)}/${I.closing.kind}`, { by, reason }); I.pmsg.close = ''; I.closing = null; }
      catch (err) { I.pmsg.close = err.message; }
      finally { I.busy = false; await load(true); fillSlots(); window.hydInbox?.refresh?.(); }
    });
    box.addEventListener('input', e => { if (e.target.matches('[data-close-reason]') && I.closing) I.closing.reason = e.target.value; if (e.target.matches('[data-close-by]') && I.closing) I.closing.by = e.target.value; });
  }
  async function sendDiscard(wid) {
    const req = discardPending(wid); if (!req || I.busy) return;
    I.busy = true;
    try { await postJ(API.process + `/api/todolist/${encodeURIComponent(wid)}/approval-discard`, req); setDiscardPending(wid, null); I.pmsg[wid] = ''; }
    catch (e) {
      I.pmsg[wid] = e.message;
      if (e.status >= 400 && e.status < 500) setDiscardPending(wid, null);   // refused (other request, wrong role …): a new preview is needed
    }
    finally { I.busy = false; await load(true); }
  }
  function discardPreviewHtml(p) {
    const evidence = p.evidence;
    return UI.card({ title: '폐기 전 확인', body: `<dl class="kv"><dt>사건 상태</dt><dd>${UI.chip(evidence.incident.state)}</dd><dt>설비에 보낸 명령</dt><dd>없음</dd><dt>업무 시스템 기록</dt><dd>${esc(evidence.enterprise_receipts.length)}건</dd><dt>취소할 남은 단계</dt><dd>${esc(evidence.cancel_workitems.length)}개</dd><dt>사유</dt><dd>${esc(p.reason)}</dd></dl>
      <p>${esc(evidence.outcome)}</p>
      ${UI.actions(`<button type="button" class="btn" data-variant="destructive" data-size="sm" data-confirm-discard ${I.busy ? 'disabled' : ''}>승인 폐기 · 처리 건 취소</button>`)}` });
  }
  function wireApprovalButtons(box) {
    // 칸 값을 상태로(다시 그려도 남는다). 값을 바꾸면 이미 받아 둔 폐기 전 확인은 무효
    box.querySelectorAll('[data-retry-by],[data-retry-role],[data-discard-reason]').forEach(input => {
      const key = input.dataset.retryBy || input.dataset.retryRole || input.dataset.discardReason;
      const field = 'retryBy' in input.dataset ? 'by' : 'retryRole' in input.dataset ? 'role' : 'reason';
      const save = () => {
        const f = retryForm(key); if (f[field] === input.value) return;
        f[field] = input.value;
        if (I.discardPreview[key]) { delete I.discardPreview[key]; const r = input.closest('[data-approval-panel]')?.querySelector('[data-discard-preview]'); if (r) r.innerHTML = ''; }
      };
      input.addEventListener('input', save); input.addEventListener('change', save);
    });
    box.querySelectorAll('[data-discard-retry]').forEach(button => button.addEventListener('click', () => { button.disabled = true; sendDiscard(button.dataset.discardRetry); }));
    box.querySelectorAll('[data-approval-retry], [data-effect-retry]').forEach(button => button.addEventListener('click', async () => {
      if (I.busy) return;
      const panel = button.closest('[data-approval-panel]');
      const by = panel.querySelector('[data-retry-by]').value.trim();
      const role = panel.querySelector('[data-retry-role]').value;
      const key = button.dataset.effectRetry || button.dataset.approvalRetry;
      if (!by || !role) { I.pmsg[key] = UI.t('form.err.byRole'); renderRecovery(); return; }
      I.busy = true; button.disabled = true;
      try {
        const step = button.dataset.effectRetry;
        const path = step ? `${encodeURIComponent(step)}/effect-retry` : `${encodeURIComponent(button.dataset.approvalRetry)}/approval-retry`;
        await postJ(API.process + `/api/todolist/${path}`, { by, role });
        I.pmsg[key] = '';
      } catch (e) { I.pmsg[key] = e.message; }
      finally { I.busy = false; await load(true); }
    }));
    box.querySelectorAll('[data-approval-discard-preview]').forEach(button => {
      const panel = button.closest('[data-approval-panel]');
      const result = panel.querySelector('[data-discard-preview]');
      const wid = button.dataset.approvalDiscardPreview;
      const wireConfirm = target => target.querySelector('[data-confirm-discard]')?.addEventListener('click', async event => {
        const p = I.discardPreview[wid];
        if (I.busy || !p) return;
        event.currentTarget.disabled = true;
        delete I.discardPreview[wid];
        setDiscardPending(wid, { by: p.by, role: p.role, reason: p.reason, request_id: p.request_id });
        await sendDiscard(wid);
      });
      wireConfirm(result);   // 다시 그려도 받아 둔 폐기 전 확인(같은 request_id)이 남는다
      button.addEventListener('click', async () => {
        if (I.busy) return;
        const by = panel.querySelector('[data-retry-by]').value.trim();
        const role = panel.querySelector('[data-retry-role]').value;
        const reason = panel.querySelector('[data-discard-reason]').value.trim();
        if (!by || !role || !reason) { result.textContent = UI.t(reason ? 'form.err.byRole' : 'form.err.reason'); return; }
        I.busy = true; button.disabled = true;
        try {
          const evidence = await postJ(API.process + `/api/todolist/${encodeURIComponent(wid)}/approval-discard-preview`, { by, role });
          I.discardPreview[wid] = { evidence, by, role, reason, request_id: UI.uuid() };
          I.busy = false;
          const live = document.querySelector(`[data-approval-panel="${CSS.escape(wid)}"] [data-discard-preview]`) || result;
          live.innerHTML = discardPreviewHtml(I.discardPreview[wid]);
          wireConfirm(live);
        } catch (e) { result.textContent = e.message; }
        finally { I.busy = false; button.disabled = false; }
      });
    });
  }

  /* ------------------------------------------------ hooks */
  window.hydInstancesSelect = id => pick(id, null);
  // 주소 #/instances/<처리 건>/task/<단계> 는 셸(shell.js)만 읽는다 — 셸이 이 함수로 처리 건을 고르고, 그 단계가 화면에 오면 단계 상세가 연다
  function openTask(id, taskId) {
    I.pendingStep = taskId || null;                     // 그 단계가 그려지면 옆 판을 연다(openPending)
    pick(id, taskId || null);
  }
  hydTabs.onShow(name => { if (name === 'instances') load(true); });
  const detailBox = $('#instDetail');
  wireStepButtons(detailBox);
  detailBox.addEventListener('click', e => {
    const go = e.target.closest('[data-goto-step]'); if (go) { gotoStep(go.dataset.gotoStep); return; }
    const seg = e.target.closest('[data-case-view]'); if (seg) { I.pview = seg.dataset.caseView; applyView(); return; }
    const st = e.target.closest('[data-open-step]'); if (st && I.record) { I.record.openSheet(st.dataset.openStep, st.dataset.openTab || ''); return; }
    // 머리의 더 보기 메뉴: 다시 읽기 · 전체 흐름 보기 · 자세한 기록 펼치기
    const act = e.target.closest('[data-case-act]'); if (!act) return;
    if (act.dataset.caseAct === 'reload') load(true);
    else if (act.dataset.caseAct === 'flow') openFullFlow();
    else if (act.dataset.caseAct === 'more') { const fold = $('#caseMore'); fold.open = true; fold.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
    // 내가 할 일 판의 [새 판단 요청하기]: 자세한 기록의 「다시 수행 · 복구」 보기를 펼쳐 그 자리로 간다
    else if (act.dataset.caseAct === 'recover') { const fold = $('#caseMore'); I.more = 'recover'; fold.open = true; renderMore(); renderRecovery(); const rw = fold.querySelector('#reworkPanel details'); if (rw) rw.open = true; fold.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
  });
  $('#caseMoreTabs').addEventListener('click', e => { const b = e.target.closest('[data-more-tab]'); if (!b) return; I.more = b.dataset.moreTab; renderMore(); if (I.more === 'graph') load(true); });
  $('#caseMore').addEventListener('click', e => { const go = e.target.closest('[data-goto-step]'); if (go) gotoStep(go.dataset.gotoStep); });
  $('#caseMore').addEventListener('toggle', () => { renderMore(); if ($('#caseMore').open && I.more === 'graph') load(true); });
  window.addEventListener('hyd:me', () => { if (state.tab === 'instances' && I.view && !typingIn($('#todoPanel'))) renderTodoPanel(); });   // 담당자를 읽고 나면 꺼져 있던 단추를 켠다
  setInterval(() => load(false), 2000);
  setInterval(updateApprovalClock, 1000);
  // 셸이 주소에 적는 지금 화면: 처리 건 + 열어 둔 단계(단계 상세가 열려 있으면 그 단계, 아니면 「내 할 일」에서 고른 단계)
  const route = () => { const open = I.record && I.record.sheetKey && !String(I.record.sheetKey).startsWith('act:') && I.record.sheetKey !== 'start' ? I.record.sheetKey : null; return { inst: I.sel || null, task: open || I.taskSel || null }; };
  window.hydInstances = { I, load, openTask, route, stateOf, logPane, valuesPane, progressOf, metaLine };   // logPane · valuesPane: 「자세한 기록」의 보기 둘(시험이 그 글을 본다)
})();
