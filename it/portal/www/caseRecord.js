/* 처리 건 한 건의 「진행 상황」 — 무슨 일이 어떤 차례로 왜 일어났나. 시작(신호 · 값 · 시각) → AI 에이전트(받은 일 · 가져온 데이터 · 지식 · 도구 호출 · 추천) →
   사람 승인(누가 · 언제 · 무엇을 · 왜) → 시스템 처리(무엇을 어느 시스템에 · 결과) → 확인(값과 기준) → 결과 보고.
   시나리오 이름 · 단계 id 를 코드에 두지 않는다. 단계 종류는 작업 행의 주체(에이전트 · 사람 · 시스템)와 tool 로만 가른다.

   데이터(모두 이미 있는 읽기 API):
     GET /api/instances/{id}   처리 건 · 정의 · 작업 행 · 이벤트(도구 호출 · 에이전트 말 · 시스템 기록) · 승인 단계마다의 승인 기록
     GET /api/decisions/{id}   판단: 조치 후보(점수 · 점수 항목 · 제외 규칙 · 득실 경로 · SOP 절 · 매뉴얼 출처) · 가져온 데이터(provenance)
     GET /api/incidents/{id}   사건: 설비 명령 번호 · 설비 응답 · 효과 확인의 기준과 잰 값
     GET /api/agents           AI 에이전트 설정(목표 · 스킬 · 붙인 도구 서버)
   실시간: liveStream.js 버스(hydStream.subscribe)의 이벤트를 받아 같은 그리기 함수로 채운다. 2초 다시 읽기는 instances.js 가 넘긴다. */
/* 2026-11-16 process-gpt-lite 의 StepTimeline · AgentActivity 를 본으로: 이 파일이 처리 건 한 건의 「진행 상황 › 목록」(단계 타임라인 — 디자인기준 4-11)과 단계 한 줄의 옆 판(4-19)을 그린다.
   단계 한 줄 = 점(끝남 · 지금 · 내가 할 일 · 실패 · 남음) · 단계 이름 · (그 상태일 때만) 알약 · 오른쪽 끝 시각, 아래 한 줄 「누가 · 결론 한 마디」. 줄을 누르면 옆 판이 열린다.
   옆 판의 보기: AI 단계는 판단(결론 · 근거 · 후보 비교) · 실행 기록 · 받은 일 · 데이터와 지식 · 받은 값과 넘긴 값 · 원문, 그 밖의 단계는 내용(결론 한 문장 → 이름–값 → 기록) · 받은 값과 넘긴 값 · 원문.
   기계가 일하는 중인 단계는 그 줄 아래에 지금 하는 일 한 줄과 방금 한 일이 한 줄씩 흘러나오고(7절), 줄을 누르면 그 호출의 요청 · 결과 원문이 펼쳐진다. 사람을 기다리는 단계는 멈춘 모양이다.
   남은 단계는 정해진 데까지만 이름만 선 줄로 둔다. 길이 갈리는 곳 뒤의 길(아직 나지 않은 결과가 정할 가지)과 지금 단계에 걸린 기한이 먼저 오면 가는 길, 끝난 건의 가지 않은 길은
   그리지 않는다 — 흐름 그림을 아는 사람이 확인할 정보라 학생 이야기에 쓰이지 않는다(사용자 2026-11-20 「가지않은 단계를 표시를 해야하는 이유」 · 「다 처리해줘」).
   흐름 그림 보기는 그 갈래를 흐리게 그대로 보이고, 기한은 「내가 할 일」 카드가 말한다.
   내부 번호 · 엔진 메모 · 도구 호출의 요청과 결과 · 원문 JSON · 「기록에 없는 것」은 모두 옆 판의 「원문」 보기에 있다. */
(function () {
  const W = () => window.hydWords;
  const TR = () => window.hydTrace;
  const e = s => esc(s);
  const ts = x => { const t = x ? Date.parse(x) : NaN; return Number.isFinite(t) ? t : null; };
  const fmtMs = ms => TR().fmtMs(ms), hhmmss = t => TR().hhmmss(t);   // 시간 표시는 trace.js 하나
  // 결과 값이 아직 없을 때의 문장 — 진행 중일 때만 「…하는 중」. 끝났거나 멈춘 단계는 그 상태와 함께 「결과 기록 없음」(진행 중처럼 읽히지 않게)
  // 일은 끝났는데(끝 이벤트가 실시간 연결로 먼저 왔다) 처리 흐름이 그 결과를 아직 단계에 적지 않은 사이(1초 안팎): 「결과 기록이 없습니다」가 아니라 받는 중이다 —
  // 실행 중인 처리 건에서 그 문장이 잠깐 떴다 사라져, 결과가 빠진 것처럼 읽혔다
  const settling = b => ['IN_PROGRESS', 'SUBMITTED'].includes(b.w.status) && !['FAILED', 'CANCELLED'].includes(b.w.draft_status) && b.terminal?.event_type === 'task_completed';
  const SETTLING = '이 단계의 일은 끝났습니다. 결과를 받아 다음 단계로 넘기는 중입니다.';
  const notYet = (b, doing) => b.live ? doing : settling(b) ? SETTLING : `결과 기록이 없습니다 — 단계 상태: ${UI.status(b.w.status)}${b.w.draft_status === 'FAILED' ? ' · 실행 실패' : ''}.`;
  const vars = inst => UI.valuesOf(inst);
  const nm = id => W().idName(id);
  const named = (name, id) => `${e(name)}${W().id(id)}`;
  // 맡은 쪽이 AI 에이전트(agent:…)인 작업 행은 워커가 가져가기 전(agent_orch 가 비어 있는 순간)에도 AI 단계다 — 그 순간 사람 단계로 그리지 않는다
  const byAgent = w => /^agent:/.test(String(w.user_id || ''));
  const isAgent = w => UI.doerOf(w) === 'agent' || byAgent(w), isHuman = w => UI.doerOf(w) === 'human' && !byAgent(w);
  const CHECK = /^(incident:reobserve|plant:test-run|enterprise:GR_CONFIRM)$/;
  const PLANT = /^(plant:|incident:(command|reobserve)$)/;          // 설비에 닿는 단계(설비 명령 · 재관측 · 정비 모사 · 시운전)
  const CASE_LEVEL = new Set(['SCENARIO_BUTTON', 'CASE_LINK_FAILED']);   // 단계(todo)가 아니라 처리 건에 붙는 기록 — 시작 단계에 보인다
  const LANE = { person: '담당자', agent: 'AI 에이전트', system: '시스템' };
  const firstSentence = t => { const s = UI.clean(W().text(String(t || ''))).replace(/`[^`]*`에?/g, '').replace(/\*\*/g, '').trim(); const m = s.match(/^[^\n]*?[.。](?=\s|$)/); return (m ? m[0] : s.split('\n')[0]).slice(0, SENTENCE_MAX_CHARS); };
  const isoDur = s => { const m = /^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$/.exec(String(s || '')); if (!m) return s || ''; return [m[1] && `${m[1]}일`, m[2] && `${m[2]}시간`, m[3] && `${m[3]}분`, m[4] && `${m[4]}초`].filter(Boolean).join(' '); };
  // 설비 시간(TIME_SCALE 배속 — 설비 · 감지 · 재관측이 쓰는 시계)과 실제 시간을 한 형식으로: 「설비 시간 20분 (실제 1분)」. 사람 단계 시한은 실제 시간만
  // 부품을 기다리는 시간(납기 · 입고)은 설비의 시계가 아니라 업무 시간을 줄인 것이다 — 그때는 「업무 시간」이라고 적는다(clock)
  const simText = (simS, clock) => clock === BIZ && simS >= 86400 && simS % 86400 === 0 ? `${simS / 86400}일` : fmtMs(simS * 1000);      // 납기는 날로 말한다(「납기 7일」 옆에 「168시간」이 서지 않게)
  const simSpan = (simS, realMs, clock = '설비 시간') => simS != null ? `${clock} ${simText(simS, clock)}${realMs != null ? ` (실제 ${fmtMs(realMs)})` : ''}` : realMs != null ? `실제 ${fmtMs(realMs)}` : '';
  const virtual = (plan, clock = '설비 시간') => plan && plan.virtual_s != null ? simSpan(plan.virtual_s, (plan.real_s || 0) * 1000, clock) : plan && plan.real_s != null ? `실제 ${fmtMs(plan.real_s * 1000)}${plan.virtual ? ` (${clock} ${isoDur(plan.virtual)})` : ''}` : '';
  const BIZ = '업무 시간';
  const AP = () => window.hydApprove;
  const NONE = '기록 없음';
  // 화면 한도 · 다시 읽기 주기 (글자 수 · 줄 수 · ms)
  const SENTENCE_MAX_CHARS = 220, NOTE_MAX_CHARS = 600;
  const OLDER_PAGE_ROWS = 500, LIVE_MAX_ROWS = 3000;
  const EXT_REFRESH_MS = 4000, SHARED_TTL_MS = 60000;
  // 처리 건과 상관없이 같은 목록: AI 에이전트 설정(목표 · 스킬 · 도구) · 사람 이름(승인한 사람 id → 이름)
  const SHARED_LISTS = { agents: '/api/agents', people: '/api/inbox/users' };
  // 판단 · 사건 · AI 에이전트 설정 읽기 상태: 'none'(번호 없음) · 'loading' · 'error' · 'ok' — 읽는 중을 실패로 보이지 않는다
  const extState = (x, id) => !id ? 'none' : x === undefined ? 'loading' : x && x.error ? 'error' : 'ok';

  /* ================================================================ 이벤트 → 도구 호출 · 말 · 시스템 기록 행 */
  function rowsOf(evs) {
    if (window.hydTrace) evs=hydTrace.publicNotes(evs);
    const rows = [], byTool = new Map();
    for (const ev of evs) {
      const d = ev.data || {};
      if (ev.event_type === 'tool_usage_started') {
        const prior=byTool.get(UI.toolCallKey(ev));
        if (prior) { Object.assign(prior,{t0:ev.timestamp,tool:d.tool,input:d.input,inputEvent:ev,fullInput:d.full_input || null,minor:W().minorTool(d.tool)}); continue; }
        const r = { key: 't:' + UI.toolCallKey(ev), kind: 'tool', t0: ev.timestamp, tool: d.tool, input: d.input, inputEvent:ev, fullInput:d.full_input || null, status: 'running', minor: W().minorTool(d.tool) };
        byTool.set(UI.toolCallKey(ev), r); rows.push(r);
      } else if (ev.event_type === 'tool_usage_finished') {
        let r = byTool.get(UI.toolCallKey(ev));
        if (!r) { r = { key: 't:' + UI.toolCallKey(ev), kind: 'tool', t0: ev.timestamp, tool: d.tool, minor: W().minorTool(d.tool) }; rows.push(r); byTool.set(UI.toolCallKey(ev),r); }
        const result=UI.toolResult(ev);
        Object.assign(r, { t1: ev.timestamp, output: d.output, status:result.status, badge:result.badge, ioEvent:ev, full: d.full_output || null });
      } else if (ev.event_type === 'task_working' && d.type === 'text' && d.content) {
        rows.push({ key: 'n:' + ev.id, kind: 'note', t0: ev.timestamp, text: UI.saidText(d.content), data:d });
      } else if (ev.event_type === 'task_working' && d.type === 'skill_used') {
        // TOOL_START audit: a read request, not proof of successful reading/use.
        rows.push({ key: 'k:' + ev.id, kind: 'skill', t0: ev.timestamp, job: ev.job_id, data: d });
      } else if (ev.event_type === 'task_working' && d.type === 'skills_provided') {
        rows.push({ key: 'kp:' + ev.id, kind: 'note', t0: ev.timestamp, minor: true, data: d,
          text: Array.isArray(d.skills) ? UI.skillDeliverySummary(d.skills) + ((d.missing || []).length ? ` · 본문 없음: ${d.missing.join(', ')}` : '') : '스킬 전달 상태 기록 없음' });
      } else if (ev.event_type === 'task_working' && d.type === 'file_artifact') {
        rows.push({ key: 'f:' + ev.id, kind: 'file', t0: ev.timestamp, minor: true, text: UI.baseName(d.path || '') });
      } else if (ev.event_type === 'task_working' && (d.type === 'notice' || d.type === 'evidence')) {
        // 알림(notice): 워커가 이 실행에 대해 사람에게 알리는 말(AI 설명 속 조회 값이 판단 때 값이라는 것 등) — 줄이지 않고 결론 아래에 그대로 보인다
        // 알림의 종류는 서버가 칸으로 싣는다(data.kind, 재생 알림은 문장마다 data.parts[{kind,text}] — worker runner.py · ai_replay.NOTICE_KINDS). 문장을 읽어 가르지 않는다
        const say = t => UI.clean(W().tableWords(W().text(t || '')));
        rows.push({ key: 'n:' + ev.id, kind: 'note', notice: d.type === 'notice', noticeKind: d.kind || '', t0: ev.timestamp, text: say(d.content || d.name),
          parts: Array.isArray(d.parts) ? d.parts.filter(p => p && p.text).map(p => ({ kind: p.kind || '', text: say(p.text) })) : null });
      } else if (ev.event_type === 'task_working' && d.name && !d.type) {
        // 서버가 기록 줄 이름에 적어 보내는 「수업 버튼 [쿨러 열화 주입]」은 화면에서 「결함 시뮬레이션 [쿨러 열화 주입]」으로 읽는다(서버 문구는 instances.py — 화면은 원문 접기에 그대로 둔다)
        rows.push({ key: 's:' + ev.id, kind: 'sys', t0: ev.timestamp, job: ev.job_id, text: UI.clean(UI.logText(d.name)) + (d.attempt_failed ? ' · 실패한 시도' : ''), data: d });
      } else if (ev.event_type === 'error') {
        rows.push({ key: 'e:' + ev.id, kind: 'error', t0: ev.timestamp, text: UI.clean(d.friendly || d.message || d.name || '오류'), data: d });
      } else if (ev.event_type === 'human_asked') {
        rows.push({ key: 'a:' + ev.id, kind: 'note', t0: ev.timestamp, text: '사람에게 물음: ' + UI.clean(d.text || d.question || '') });
      } else if (ev.event_type === 'human_response') {
        rows.push({ key: 'r:' + ev.id, kind: 'note', t0: ev.timestamp, text: `사람의 답: ${d.answer || ''}` });   // 답한 사람은 늘 담당자 한 명 — 담당자 id(user:…) 꼬리를 붙이지 않는다
      }
    }
    return rows;
  }

  /* ================================================================ 모델 */
  function build(view, ext = {}, live = []) {
    const inst = view.instance, v = vars(inst), def = view.definition || {};
    const acts = Object.fromEntries((def.activities || []).map(a => [a.id, a]));
    const evDefs = Object.fromEntries((def.events || []).map(x => [x.id, x]));
    const all = new Map();
    (view.events || []).concat(live).forEach(x => { if (x && x.id && !all.has(x.id) && (!x.proc_inst_id || x.proc_inst_id === inst.proc_inst_id)) all.set(x.id, x); });
    const evs = [...all.values()].sort((a, b) => String(a.timestamp || '').localeCompare(String(b.timestamp || '')) || String(a.id).localeCompare(String(b.id)));
    const byTodo = new Map(); evs.forEach(x => { const k = x.todo_id || ''; if (!byTodo.has(k)) byTodo.set(k, []); byTodo.get(k).push(x); });
    const running = inst.status === 'RUNNING';
    const d = ext.decision && !ext.decision.error ? ext.decision : null;
    const inc = ext.incident && !ext.incident.error ? ext.incident : null;
    const agents = Object.fromEntries(((ext.agents) || []).map(a => [a.id, a]));
    const sources = inst.variable_sources || {};
    const producedBy = wid => Object.entries(sources).filter(([, s]) => s && s.kind === 'workitem' && s.id === wid).map(([k]) => k);
    W().caseNames = caseNames(v, d, ext.agents, ext.people);
    (view.definition?.roles || []).forEach(r => { if (r.endpoint && r.name) W().caseNames[r.endpoint] = r.name; });
    // 이 처리 건 정의가 붙인 칸 이름 — 실습장 처리 건에서는 화면 사전(plainWords F · UI.terms var.*)에 없는 칸에만, 학생 현장 처리 건(서버 plant_case
    // false)에서는 사전보다 먼저 쓰인다(W.fieldName · W.unit). 실습장 처리 건에서는 정의 설명문이 화면 이름을 덮지 않는다
    W().caseFieldsFirst = view.plant_case === false;
    W().caseFields =Object.fromEntries((inst.variables_data || []).filter(r => r.name && r.name !== r.key).map(r => [r.key, r.name]));
    const forms = [view.definition?.startForm, ...Object.values(view.definition?.forms || {}), ...(view.definition?.activities || []).map(a => a.form)];
    forms.forEach(f => (f?.fields_json || []).forEach(x => { if (x.key && x.text && x.text !== x.key) W().caseFields[x.key] = x.text; }));
    const read = {
      decision: { state: extState(ext.decision, v.decision_id), error: ext.decision && ext.decision.error },
      incident: { state: extState(ext.incident, v.incident), error: ext.incident && ext.incident.error },
      agents: { state: ext.agentsErr ? 'error' : ext.agents ? 'ok' : 'loading', error: ext.agentsErr },
      people: { state: ext.peopleErr ? 'error' : ext.people ? 'ok' : 'loading', error: ext.peopleErr },
    };
    const ctx = { inst, v, d, inc, agents, read, view, running, byTodo, acts, evDefs, gaps: [], producedBy, olderDone: !!ext.olderDone };
    const steps = [];
    steps.push(startStep(ctx));
    // 가지 않은 길의 단계(흐름이 닿은 적 없이 닫힌 줄 — ui.js neverReached, 서버의 reached_at)는 일어난 일이 아니라 본줄에 세우지 않는다(실패도 아니다)
    const neverRan = w => UI.neverReached(w);
    const wis = (view.workitems || []).filter(w => !(w.status === 'TODO' && !byTodo.has(w.id)) && !neverRan(w))
      .filter(w => !(evDefs[w.activity_id] && w.status === 'CANCELLED'))        // 울리지 않은 타이머(승인이 먼저 옴)는 일어난 일이 아니다
      .filter(w => !(evDefs[w.activity_id] && evDefs[w.activity_id].eventDefinition !== 'timer'))
      .sort(UI.workitemOrder(view));
    const agentCount = wis.filter(isAgent).length;
    wis.forEach(w => {
      const act = acts[w.activity_id] || {};
      const execution = UI.taskExecution(w, byTodo.get(w.id) || [], inst);
      const live = execution.live;
      const base = { key: w.id, w, act, t0: w.start_date, t1: w.end_date, live, awaiting: execution.awaiting, terminal: execution.terminal, gen: w.generation || 0,
        name: UI.flowName(w.activity_name || act.name || w.activity_id), rows: rowsOf(byTodo.get(w.id) || []) };
      let s;
      if (evDefs[w.activity_id]) s = timerStep(ctx, base);
      else if (isAgent(w)) s = agentStep(ctx, base, agentCount);
      else if (isHuman(w) && act.type !== 'serviceTask') s = humanStep(ctx, base);
      else if (w.tool === 'process:report') s = reportStep(ctx, base);
      else if (CHECK.test(w.tool || '')) s = checkStep(ctx, base);
      else s = systemStep(ctx, base);
      s.state = s.state || (w.status === 'DONE' || w.status === 'COMPLETED' ? 'ok' : w.status === 'CANCELLED' ? 'stop' : w.draft_status === 'FAILED' ? 'fail' : execution.awaiting || execution.terminal?.event_type === 'task_deferred' ? 'wait' : live ? (w.status === 'PENDING' ? 'wait' : 'run') : 'idle');
      // 일은 끝냈는데 엔진이 아직 다음 단계로 넘기지 않은 순간(작업 행이 진행 중 · 제출됨): 「남음」(점선)이 아니라 「지금」으로 보인다
      if (s.state === 'idle' && running && ['IN_PROGRESS', 'SUBMITTED'].includes(w.status)) s.state = 'run';
      // 시작은 됐지만 실행 기록 없이 취소된 단계: 한 일의 문장(「명령을 보냈고 …」 · 「회복으로 판정했습니다」)을 만들지 않는다 — 실행하지 않았다는 것과 까닭만 말한다.
      // (입고 대기처럼 그 단계의 만들개가 멈춘 까닭을 스스로 적은 것은 그대로 둔다)
      /* 닿았다가 취소된 단계(승인 전에 경보가 풀려 건이 닫힘 · 다른 갈래가 먼저 끝남 · 사람이 닫음): 고장이 아니다 — 빨간 「멈춤」이 아니라 보통 색의 「취소」로 보이고(state cancel),
         한 일의 문장(「명령을 보냈고 …」 · 「승인을 기다리는 중」)을 만들지 않는다. 문장은 「언제 닫혔는지 — 까닭」 한 번이다. 까닭은 서버가 작업 행에 적은 글의 첫 마디(영문 머리 cancelled: 는 뗀다).
         (입고 대기처럼 그 단계의 만들개가 멈춘 까닭을 스스로 적은 것 — 기한이 먼저 와서 입고가 없는 것 — 은 실제로 밟은 실패 가지라 그대로 둔다) */
      if (w.status === 'CANCELLED' && !s.stopNote) {
        const first = String(w.log || '').split(/;\s*/).map(x => x.trim()).filter(Boolean)[0] || '', own = /^(?:cancelled|취소):\s*(.+)$/i.exec(first);
        const why = (own && /[가-힣]/.test(own[1]) ? UI.idText(own[1]) : UI.logText(first)).replace(/^취소 — /, '').replace(/ — 사건 .*조치 전 종료$/, '').replace(/[.\s]+$/, '');
        const started = byTodo.has(w.id) || s.type === 'approve' || s.type === 'human';
        // 사람이 멈춘 단계를 닫았으면 그 기록(누가 · 사유)과 멈췄던 까닭으로 말한다 — 엔진 메모의 첫 토막은 내부 오류 줄이라 「[오류] StepNeedsPerson: …」이 까닭으로 보였다
        const mineEvs = byTodo.get(w.id) || [], closedBy = [...mineEvs].reverse().find(x => x.job_id === 'TASK_CLOSED'), broke = [...mineEvs].reverse().find(x => ['error', 'task_deferred'].includes(x.event_type));
        const halted = broke && broke.data ? String(broke.data.reason || broke.data.friendly || '').replace(/[.\s]+$/, '') : '';
        const when = s.lane === 'person' ? '사람이 처리하기 전에 이 단계가 닫혔습니다' : started ? '일을 끝내기 전에 이 단계가 닫혔습니다' : '이 단계에 이르렀지만, 일을 시작하기 전에 닫혔습니다';
        Object.assign(s, { state: 'cancel', stopNote: '', sentence: closedBy ? `${halted ? '단계가 멈춰 담당자가 닫았습니다' : '담당자가 이 단계를 닫았습니다'}. 닫은 사유: ${String(closedBy.data?.reason || NONE).replace(/[.\s]+$/, '')}${halted ? `. 멈춘 까닭: ${UI.idText(halted)}` : ''}.` : `${when}${why ? ` — ${why}` : ''}.`, badge: null, verdict: null, now: '', liveBox: '', notRun: !started,
          // 하지 않은 일의 구획(「승인 기록」 등)은 두지 않는다. 일을 하다가 닫힌 기계 단계만 그때까지의 기록을 남긴다
          sections: (s.sections || []).filter(x => x && (started && s.lane !== 'person' || x.raw)) });
        // 다시 수행으로 닫힌 앞 차수의 줄(사람이 답하기 전이던 단계 등): 새 차수에서 다시 진행했다는 것만 말한다(까닭 글을 두 번 적지 않는다)
        if (/^rework superseded/i.test(String(w.log || '').trim())) Object.assign(s, { state: 'idle', sentence: '다시 수행을 요청해 이 단계는 닫혔습니다. 새로 연 단계에서 다시 진행했습니다.' });
      }
      steps.push(s);
    });
    for (const ev of byTodo.get('') || []) {
      if (!['EFFECT_COMPENSATION', 'EFFECT_REVIEW'].includes(ev.job_id)) continue;
      const data = ev.data || {}, failed = ev.event_type === 'error' || (data.results || []).some(r => r.ok === false);
      steps.push({ key: 'effect:' + ev.id, type: 'effect', lane: 'person',
        title: ev.job_id === 'EFFECT_REVIEW' ? '이전 조치 영향 확인' : '이전 조치 되돌리기', actor: W().who(data.by),
        t0: ev.timestamp, t1: ev.timestamp, sentence: W().effectText(ev.job_id, data), state: failed ? 'fail' : 'ok',
        sections: [sec('기록 원문', rawBlock(data), { raw: true })] });
    }
    if (!running && !steps.some(s => s.type === 'report' && !s.notice)) { const r = endStep(ctx); if (r) steps.push(r); }      // 도중에 나간 알림(notice)은 끝이 아니다
    gapsOf(ctx, steps);
    const t0 = inst.start_date, t1 = inst.end_date;
    return { view, inst, v, steps, gaps: ctx.gaps, running, t0, t1, tools: steps.reduce((n, s) => n + (s.rows || []).filter(r => r.kind === 'tool').length, 0),
      outcome: window.hydResultReport ? hydResultReport.fromValues(v) : null, decision: d,
      namesUnread: read.agents.state === 'error' || read.people.state === 'error' };   // 이름 목록(AI 에이전트 · 사람)을 못 읽음 — 머리 요약에 한 줄(사유는 「기록에 없는 것」)
  }

  const SEVERITY = { HIGH: '높음', MEDIUM: '보통', LOW: '낮음', CRITICAL: '매우 높음' };
  // 이 처리 건이 이미 아는 이름: 판단의 대안 · 승인 역할 · 시나리오(원인 · 고장 유형), 판단 기록의 원인 진단(서버 진단)의 원인 후보, AI 에이전트 이름
  function caseNames(v, d, agents, people) {
    const n = {};
    const put = (id, name) => { if (id && name && typeof name === 'string' && !n[id]) n[id] = name; };
    if (d) {
      UI.decisionVersions(d).flatMap(x => x.options || []).forEach(o => { put(o.id, o.name); if (o.approver) put(o.approver.id, o.approver.name); });
      Object.entries(d.roles || {}).forEach(([id, r]) => put(id, r && r.name));
      const o = d.origin || {}, sc = d.scenario || {};
      put(o.cause, sc.cause); put(o.failureMode, sc.failureMode);
      (((o.diagnosis || {}).causes) || []).forEach(c => put(c.id, c.name));
    }
    if (v.chosen_option) put(v.chosen_option.id, v.chosen_option.name);
    (agents || []).forEach(a => put(a.id, a.name));
    (people || []).forEach(p => put(p.id, p.name));
    return n;
  }

  /* ---------------------------------------------------------------- 시작 */
  function startStep(ctx) {
    const { inst, v } = ctx;
    const alert = v.alert || (inst.initial_variables || {}).alert || null;
    if (alert && typeof alert === 'object') {
      const ev = alert.evidence || {};
      const biz = !!alert.source && alert.source !== 'detector' && /erp|cmms|mes|scm/i.test(alert.source);
      const pressed = biz && !!ev.trigger;                           // 업무 감시가 아니라 사람이 화면의 단추를 눌러 연 처리 건(근거 값은 감시와 같은 칸)
      // 누른 사람: 담당자(requested_user)가 있을 때만 이름. 바깥 프로그램이 부른 것과 옛 판의 자리표에는 이름이 없다 — 지어내지 않고 기록에 없다고 말한다
      const presser = ev.requested_user ? ev.requested_by : NONE;
      const who = pressed ? presser : (alert.observedBy && alert.observedBy.name) || (biz ? W().system('sys:' + alert.source) + ' 감시' : W().system('detector'));
      const defn = ev.definition || {};
      // 버튼 기록 줄의 시각은 누른 때(data.at)다 — 기록 줄의 timestamp는 처리 건에 붙인 때라 센서 경보로 열린 A 에서는 경보 뒤 시각이 된다
      const caseRows = rowsOf((ctx.byTodo.get('') || []).filter(x => CASE_LEVEL.has(x.job_id)))
        .map(r => r.job === 'SCENARIO_BUTTON' && r.data && r.data.at ? Object.assign(r, { t0: r.data.at }) : r);
      const plantBound = (ctx.view.definition && ctx.view.definition.activities || []).some(a => PLANT.test(a.tool || ''));
      const shown = biz ? Object.entries(ev).filter(([k, x]) => W().known(k) && x != null && typeof x !== 'object' && !/^(spare_below_min|pm_due)$/.test(k))
        : Object.entries(ev.values || {}).map(([k, x]) => [k.toLowerCase(), x]).concat(Object.entries(ev).filter(([k, x]) => /^(ts1|ce|ps1|fs1|vs1|load)$/.test(k) && typeof x === 'number' && !(ev.values || {})[k.toUpperCase()]));
      const sentence = pressed && !ev.requested_user ? `${ev.trigger}${W().josa(ev.trigger, '으로/로')} ${alert.asset || ''} ‘${W().pattern(alert.pattern)}’ 처리 건을 열었습니다. 누가 눌렀는지는 기록에 없습니다.`
        : pressed ? `${who}${W().josa(who, '이/가')} ${ev.trigger}${W().josa(ev.trigger, '을/를')} 눌러 ${alert.asset || ''} ‘${W().pattern(alert.pattern)}’ 처리 건을 열었습니다.`
        : biz ? `${who}${W().josa(who, '이/가')} ${alert.asset || ''} 업무 데이터에서 ‘${W().pattern(alert.pattern)}’${W().josa(W().pattern(alert.pattern), '을/를')} 찾아 처리 건을 열었습니다.`
        : `${alert.asset || ''}의 ${shown.length ? shown.slice(0, 2).map(([k, x]) => `${W().fieldName(k)} ${UI.valueText(k, x)}`).join(' · ') + ' 값이' : '센서 값이'} 경보 규칙에 걸려 ‘${W().pattern(alert.pattern)}’ 경보가 났고, 처리 건이 열렸습니다.`;
      const pressRows = pressed ? [['누른 사람', presser, ''], ['누른 시각', UI.dateTime ? UI.dateTime(ev.requested_at) : ev.requested_at, '']] : [];
      const again = ctx.view.repeats || inst.repeats;
      const sections = [
        pressRows.length ? sec('누른 기록', kvTable(pressRows)) : '',
        sec(biz ? '그때의 업무 데이터' : '경보가 울린 때의 값', kvTable(shown.map(([k, x]) => [W().fieldName(k), UI.valueText(k, x), k])) || '<p class="muted">함께 온 값이 없습니다.</p>'),
        again ? sec('같은 경보가 또 울림', kvTable([['횟수', `${again.count}번`], ...(again.times || []).map((t, i) => [`${i + 1}번째`, UI.dateTime(t)])])) : '',
        defn.rule || defn.condition ? sec('경보 규칙', kvTable([['울리는 조건', W().rule(defn.rule || defn.condition)], defn.clearRule ? ['풀리는 조건', W().rule(defn.clearRule)] : null, defn.severity ? ['심각도', SEVERITY[defn.severity] || defn.severity] : null].filter(Boolean))) : '',
        caseRows.length ? sec('화면에서 누른 단추', recordLines(caseRows)) : '',
        biz && !plantBound ? sec('이 흐름이 하는 일', '<p>설비를 움직이는 단계가 없는 흐름입니다. 업무 시스템에 요청을 넣고 끝나고, 처리되면 시작할 때의 업무 표시(재고 부족 · 정비 도래)가 꺼집니다.</p>') : '',
        sec('경보 원문', rawBlock(alert), { raw: true }),
      ];
      // 사람이 넣은 값으로 난 경보(오일 분석 입력 — alert.source human_input · enteredBy): 센서가 낸 경보가 아니다. 누가 무엇을 넣었는지로 말한다
      if (alert.source === 'human_input') {
        const by = (alert.enteredBy && alert.enteredBy.name) || '담당자', item = ev.item_name || ev.item || '분석 항목';
        const measured = ev.value != null && Number.isFinite(+ev.value), criterion = typeof ev.criterion === 'string' ? ev.criterion : ev.criterion && ev.criterion.text;      // 청정도(ISO 4406)는 「18/16/13」처럼 수가 아닌 등급 글이라 받은 그대로 쓴다
        const val = ev.value == null ? '' : measured ? ` ${W().num(+ev.value)}${ev.unit ? ' ' + ev.unit : ''}` : ` ${ev.value}`;
        return { key: 'start', type: 'start', lane: 'person', title: '담당자가 넣은 값으로 시작', actor: by, t0: alert.t || inst.start_date, t1: inst.start_date,
          sentence: `${by}${W().josa(by, '이/가')} ${alert.asset || ''}의 ${item}${val}${W().josa(val ? (measured && ev.unit) || String(ev.value) : item, '을/를')} ${ev.out_of_spec ? '기준 이탈로 ' : ''}넣어 ‘${W().pattern(alert.pattern)}’ 경보가 났고, 처리 건이 열렸습니다.`,
          sections: [sec('넣은 값', kvTable([[item, val.trim() || NONE], ...(criterion ? [['기준', criterion]] : []), ['기준 이탈', ev.out_of_spec ? '예' : '아니요'], ...(ev.memo ? [['메모', String(ev.memo)]] : [])])), sec('경보 원문', rawBlock(alert), { raw: true })], rows: caseRows, state: 'ok', ids: [alert.alertId, alert.pattern], biz: false, pressed: true };
      }
      return { key: 'start', type: 'start', lane: pressed ? 'person' : 'system',
        title: pressed ? '담당자가 직접 시작' : biz ? '업무 데이터 감시로 시작' : '센서 경보로 시작',
        actor: who, t0: alert.t || inst.start_date, t1: inst.start_date, sentence: sentence + (again ? ` 그 뒤 같은 경보가 ${again.count}번 더 울렸습니다.` : ''), sections, rows: caseRows,
        state: caseRows.some(r => r.kind === 'error') ? 'bad' : 'ok', ids: [alert.alertId, alert.pattern], biz, pressed };
    }
    const init = inst.initial_variables || {};
    const rows = Object.entries(init).filter(([, x]) => x != null && typeof x !== 'object').slice(0, 8);
    return { key: 'start', type: 'start', lane: 'person', title: '시작', actor: '담당자', t0: inst.start_date, t1: inst.start_date,
      sentence: `‘${ctx.view.definition?.processDefinitionName || inst.proc_inst_name || UI.defName(inst.proc_def_id)}’ 흐름을 시작했습니다.`,
      sections: [rows.length ? sec('시작 값', kvTable(rows.map(([k, x]) => [W().fieldName(k), W().startValue(k,x), k]))) : '', sec('시작 값 원문', rawBlock(init), { raw: true })], state: 'ok' };
  }

  /* ---------------------------------------------------------------- AI 에이전트 */
  function agentStep(ctx, b, agentCount) {
    const { v, agents } = ctx, w = b.w;
    const recorded = w.output?.decision || w.draft?.decision;
    const recordedId = w.output?.decision_id || w.draft?.decision_id ||
      (ctx.producedBy(w.id).includes('decision_id') ? ctx.d?.id : null);
    const d = recorded ? UI.recordedDecision(ctx.d,recorded,recordedId) : UI.asProposed(ctx.d);
    const evs = ctx.byTodo.get(w.id) || [];
    const started = evs.find(x => x.event_type === 'task_started');
    const done = [...evs].reverse().find(x => x.event_type === 'task_completed');
    const ag = agents[w.user_id] || null;
    const produced = ctx.producedBy(w.id);
    const owns = k => produced.includes(k) || (agentCount === 1 && !produced.length);
    const tools = b.rows.filter(r => r.kind === 'tool');
    const major = tools.filter(r => !r.minor);
    const out = w.output || {};
    const sections = [];
    // 받은 일
    const desc = (started && started.data && started.data.task_description) || w.query || '';
    const instr = (/\[Instruction\]\s*([\s\S]*?)(?:\n\[|$)/.exec(desc) || [])[1] || '';
    if (instr || ag) sections.push(sec('받은 일', kvTable([instr ? ['지시', UI.clean(W().text(instr.trim()))] : null, ag && ag.goal ? ['에이전트의 목표', ag.goal] : null, ag ? ['쓸 수 있는 도구', (ag.tools || []).map(x => W().system(x)).join(' · ') || '없음'] : null].filter(Boolean), { text: true })));
    // 스킬: 실행마다 넘긴 스킬 문서와 그 전달 상태(실행이 여러 번이면 실행마다 — 뒤 실행의 전달이 앞 실행의 실패를 가리지 않게). 넘긴 기록이 없으면 그 사실만 말한다
    const provided = evs.filter(x => x.event_type === 'task_working' && x.data?.type === 'skills_provided');
    const starts = evs.filter(x => x.event_type === 'task_started');
    const runs = starts.length ? starts.map(x => {
      const fallback = x.job_id && provided.find(p => p.job_id === x.job_id);
      return {event:x, data:Array.isArray(x.data?.skills) ? x.data : fallback ? {...fallback.data, skills_missing:fallback.data.missing} : x.data || {}};
    }) : provided.map(x => ({event:x, data:{...x.data, skills_missing:x.data.missing}}));
    if (runs.length || ag) {
      const src = x => x === 'activity' ? '이 단계의 설정' : x === 'agent' ? 'AI 에이전트 설정' : (x || '');
      const table = ({ event, data: sd }, i) => {
        const skills = Array.isArray(sd.skills) ? sd.skills : null, head = runs.length > 1 ? `<h4 class="cr-h">${i + 1}번째 실행 <span class="muted">${e(UI.dateTime(event.timestamp))}</span></h4>` : '';
        const miss = (sd.skills_missing || []).length ? `<p class="cr-gapline">배정했지만 본문이 없어 넘기지 못한 스킬: ${e(sd.skills_missing.join(', '))}</p>` : '';
        if (!skills) return head + '<p class="muted">스킬을 넘긴 기록이 없어, 넘겼는지 확인할 수 없습니다.</p>' + miss;
        if (!skills.length) return head + '<p class="muted">이 단계에 넘긴 스킬이 없습니다.</p>' + miss;
        return `${head}<div class="table-container"><table class="table cr-table"><thead><tr><th>스킬</th><th>전달</th><th>정한 곳</th><th>저장본</th></tr></thead><tbody>${skills.map(k => {
          const st = UI.skillDelivery(k), name = UI.skillLabel(k, true);
          return `<tr><td><b>${e(name.label)}</b>${k.description && k.description !== name.label ? `<br><span class="muted">${e(UI.clean(k.description))}</span>` : ''}</td><td>${UI.chipText(st.label, st.tone)}${k.error ? `<br><span class="muted">${e(k.error)}</span>` : ''}</td><td>${e(src(k.source))}</td><td>${k.updated_at ? e(UI.dateTime(k.updated_at)) : '<span class="muted">시각 기록 없음</span>'}</td></tr>`;
        }).join('')}</tbody></table></div>${miss}`;
      };
      const used = b.rows.filter(r => r.kind === 'skill');
      const read = used.length ? `<p class="muted">스킬 문서 읽기를 요청한 때: ${used.map(r => `${e(hhmmss(r.t0))} ${e(skillTitle(r.data))}${r.data.known === false ? '(제공 목록에 없는 스킬)' : ''}`).join(' · ')}. 읽은 내용을 일에 어떻게 썼는지는 기록에 남지 않습니다.</p>` : '';
      sections.push(sec('넘긴 스킬', (runs.length ? runs.map(table).join('') : `<p class="muted">스킬을 넘긴 기록이 없어, 넘겼는지 확인할 수 없습니다.${(ag.skills || []).length ? ` 지금 에이전트 설정의 스킬은 ${e(ag.skills.join(', '))}입니다.` : ''}</p>`) + read));
      if (runs.some(r => Array.isArray(r.data.skills) && r.data.skills.length)) sections.push(sec('넘긴 스킬 원문', rawBlock(runs.map(r => ({ at: r.event.timestamp, skills: r.data.skills || null, missing: r.data.skills_missing || [] }))), { raw: true }));
    }
    // 가져온 데이터 (판단이 쓴 사실의 출처 + 도구로 직접 읽은 값)
    const prov = owns('decision') && d && Array.isArray(d.provenance) ? d.provenance : [];
    const pw = W().causeWords(d && d.origin && d.origin.cause_route);
    const provName = p => (p.variable === 'cause' && pw.input) || (p.variable === 'failure_mode' && pw.inputFm) || W().inputName(p);      // 이름은 화면 사전 하나(plainWords inputName)
    // 경보 종류를 누가 알렸나: 지식에는 센서 경보 감지기로 적혀 있지만, 사람이 단추를 눌렀거나 업무 표 감시가 연 처리 건이면 그것을 말한다
    const alarm = v.alert || {}, pressed = !!(alarm.evidence || {}).trigger, opened = alarm.source === 'human_input' ? ['담당자', '담당자가 넣은 값으로 난 경보입니다'] : pressed ? ['담당자', `${alarm.evidence.trigger}${W().josa(alarm.evidence.trigger, '을/를')} 눌러 열었습니다`]
      : alarm.observedBy && alarm.observedBy.id && alarm.observedBy.id !== 'sys:cep' ? [W().system(alarm.observedBy.id), ''] : null;
    const provFrom = p => p.variable === 'pattern' && opened ? opened[0] : (p.source && W().system(p.source)) || p.sourceName || '', provHow = p => p.variable === 'pattern' && opened && opened[1] ? opened[1] : UI.clean(p.how || '');
    const dataCalls = major.filter(r => /업무|ERP|MES|CMMS|SCM|센서|정비|구매|생산|공급/.test(W().toolSystem(r.tool)));
    if (prov.length || dataCalls.length) {
      const provRows = prov.map(p => `<tr><td>${named(provName(p), p.variable)}</td><td class="num"><b>${e(UI.valueText(p.variable, p.value))}</b></td><td>${e(provFrom(p))}${W().id(p.source)}</td><td class="muted">${e(provHow(p))}</td></tr>`).join('');
      sections.push(sec(`가져온 데이터 ${prov.length ? prov.length + '건' : ''}`, `${prov.length ? `<div class="table-container"><table class="table cr-table prov-table"><thead><tr><th>값</th><th class="num">읽은 값</th><th>어느 시스템</th><th>어떻게</th></tr></thead><tbody>${provRows}</tbody></table></div>` : ''}
        ${dataCalls.length ? `<p class="muted">도구로 직접 읽은 곳: ${[...new Set(dataCalls.map(r => W().toolSystem(r.tool)))].map(x => e(x)).join(' · ')}</p>` : ''}`));
    }
    // 지식 경로 (진단: 경보 → 증상 → 고장 유형 ← 원인 · 증거, 판단: 원인 → 조치 → 규칙 · 출처 절 · 득실 경로)
    sections.push(...knowledgeSecs(ctx, owns('guide_card') || owns('cause') ? serverDiagnosis(d) : null, owns('decision') ? d : null));
    // 도구 호출의 요청 · 결과 원문(「원문」 보기) — 보조 작업(도구 불러오기 · 파일 · 명령)은 접어 둔다
    if (b.rows.length) sections.push(sec(`도구 호출 ${tools.length}회`, toolListHtml(b.rows, b.live, b.key), { cls: 'cr-tools' }));
    // A deferral contains evaluated evidence, not a registered recommendation.
    evs.filter(ev=>ev.event_type==='task_deferred').forEach(ev=>{
      sections.push(sec('판단을 보류한 까닭', W().deferralEvidenceHtml(ev.data?.receipt || ev.data)));
    });
    // 비교한 조치 후보 · 추천
    let rec = null;
    if (owns('decision') && d && (d.options || []).length) {
      rec = d.options.find(o => o.id === d.recommended) || null;
      sections.push(sec(`후보 비교 ${d.options.length}`, optsTable(d)));
    } else if (owns('decision') && v.decision_id && !d) {
      // 판단을 보이지 못한 까닭은 셋이다: 아직 읽는 중 · 읽기 실패 · 읽었지만 이 단계가 결과에 적은 판단(번호 · 추천 · 후보 순위)과 맞지 않음(UI.recordedDecision).
      // 셋째를 「읽지 못했습니다 — 이유 모름」으로 말하던 것이 2026-12-10 5회차 실습 촬영을 막았다(AI가 순위를 꼴이 다른 글자 목록으로 적은 건)
      const r = ctx.read.decision;
      const why = r.state === 'loading' ? '<p class="muted">판단 기록을 읽는 중입니다…</p>'
        : r.state === 'error' || !ctx.d ? `<p class="cr-gapline">판단 기록${W().id(v.decision_id)}을 읽지 못했습니다 — ${e(r.error || '응답이 비었습니다')}</p>`
        : recordedId && ![ctx.d.id,ctx.d.asked_first].includes(recordedId) ? `<p class="cr-gapline">이 단계가 등록한 판단${W().id(recordedId)}은 이 처리 건의 지금 판단${W().id(ctx.d.id)}이 아닙니다. 단계를 다시 수행해 판단이 바뀌었습니다. 후보 비교와 가져온 데이터는 지금 판단을 등록한 단계에서 봅니다.</p>`
        : `<p class="cr-gapline">이 단계가 결과에 적은 판단 요약(추천 · 후보 순위)이 판단 기록${W().id(ctx.d.id)}과 맞지 않아, 그 판단의 후보 비교와 가져온 데이터를 여기에 표시하지 않습니다. 이 단계가 적은 요약은 「원문」의 「결과 값 원문」에 있습니다.</p>`;
      sections.push(sec('후보 비교', why));
    }
    const cause = owns('cause') && v.cause ? nm(v.cause) : '';
    const cw = W().causeWords(d && d.origin && d.origin.cause_route);
    // 끝맺는 말이 산문이면 그대로, 출력 계약(JSON — SQL · 적재 통계가 든다)이면 산문 칸에 흘리지 않고 원문 접기로(W1-13)
    if (done && done.data && done.data.text) {
      const said = String(done.data.text).trim();
      sections.push(/^[{[]/.test(said) ? sec('AI 에이전트가 낸 결과 원문', rawBlock(said), { raw: true }) : sec('AI 에이전트가 남긴 말', `<p class="prose">${e(UI.saidText(said).replace(/`/g, ''))}</p>`));
    }
    sections.push(sec('결과 값 원문', rawBlock(out), { raw: true }));
    // 한 문장
    const parts = [];
    if (tools.length) parts.push(`도구를 ${tools.length}번 써서`);
    if (cause) parts.push(cw.found(cause));
    let sentence;
    if (rec) sentence = UI.evaluationInfo(rec,d).state==='analysis'
      ? `${parts.join(' ')} 조치 후보 ${d.options.length}개를 규칙으로 비교해 ‘${W().text(rec.name)}’${W().josa(W().text(rec.name), '을/를')} 모의 1순위로 계산했습니다. ${UI.t('eval.calcOnly')}`
      : `${parts.join(' ')} 조치 후보 ${d.options.length}개를 비교해 ‘${W().text(rec.name)}’${W().josa(W().text(rec.name), '을/를')} 추천했습니다.`;
    else if (cause) sentence = `${parts.join(' ')} 판단을 넘겼습니다.`;
    // 끝맺는 글이 산문이면 그 첫 문장, 출력 계약(JSON)이면 글로 옮기지 않는다 — 「도구를 13번 써서 {」로 읽혔다(원문은 옆 판의 「원문」에 있다)
    else if (done && done.data && done.data.text) sentence = /^\s*[{[]/.test(String(done.data.text)) ? `${parts.length ? parts.join(' ') + ' ' : ''}결과 값을 냈습니다.` : (parts.length ? parts.join(' ') + ' ' : '') + firstSentence(done.data.text);
    else sentence = b.terminal?.event_type === 'task_deferred' ? `도구를 ${tools.length}번 쓴 뒤 판단을 보류했습니다. 다시 평가할 때까지 기다립니다.` : b.awaiting ? 'AI 에이전트가 일을 받기를 기다리는 중입니다.' : b.live ? (tools.length ? `도구를 ${tools.length}번 썼고, 지금 일하는 중입니다.` : 'AI 에이전트가 일을 시작했습니다.') : outNames(out) ? `${outNames(out)}${W().josa(outNames(out), '을/를')} 냈습니다.` : '이 단계가 낸 결과가 기록에 없습니다.';
    if (recorded && d && d!==ctx.d) sentence = `당시 ${sentence}`;
    const lastOpen = b.live ? [...b.rows].reverse().find(r => r.kind === 'tool' && r.status === 'running') : null;
    return Object.assign(b, { type: 'agent', lane: 'agent', title: b.name, actor: ag ? ag.name : W().who(w.user_id) || 'AI 에이전트', sentence, sections,
      now: lastOpen ? `${W().toolName(lastOpen.tool)} — ${W().ask(lastOpen.tool, lastOpen.input)}` : b.live ? '다음 행동을 정하는 중' : '', ids: [w.user_id, w.activity_id] });
  }

  // 단계가 낸 값의 이름(업무 값만 — 끝맺는 글과 실행 번호는 값 이름이 아니다). 둘을 넘으면 「외 n가지」
  const outNames = out => { const ns = Object.keys(out || {}).filter(k => !['text', 'cliagents_session_id'].includes(k)).map(k => UI.terms['var.' + k] || W().fieldName(k)); return ns.length > 2 ? `${ns[0]} 외 ${ns.length - 1}가지` : ns.join(' · '); };

  // 원인 진단 = 이 처리 건이 등록한 판단 기록의 서버 진단(origin.diagnosis — 판단 서비스가 판단을 등록할 때 다시 한 진단: 원인 순위 · 근거 판정 ·
  // 인용). AI 가 결과 칸에 옮겨 적은 가이드 카드(guide_card)는 원인 · 근거로 쓰지 않는다 — 서버가 대조하지 않은 글이다(2026-11-22 탐사 N1).
  // 등록한 판단이 없거나 센서 진단으로 원인을 정한 판단이 아니면 null — 원인 후보 · 잰 값을 그리지 않는다
  function serverDiagnosis(d) {
    const dx = d && d.origin && d.origin.diagnosis;
    if (!dx || typeof dx !== 'object' || !Array.isArray(dx.causes)) return null;
    const fm = (d.scenario && d.scenario.failureMode) || '';
    return { topCause: dx.top_cause, summary: dx.summary, citations: dx.citations || [],
             causes: dx.causes.map(c => c.id === dx.top_cause ? { ...c, failureModeId: dx.failure_mode, failureMode: fm } : c) };
  }

  /* 「데이터 · 지식」 보기의 지식 부분: 원인을 찾은 과정(경보 → 증상 → 고장 유형 ← 원인) → 원인 후보와 증거(잰 값과 기준) → 추천안이 나온 과정(규칙 · 작업 순서) → 성과 지표에 주는 영향 */
  function knowledgeSecs(ctx, gc, d) {
    const out = [];
    if (gc) {
      const causes = gc.causes || [], top = causes.find(c => c.id === gc.topCause) || causes[0], pat = ctx.v.pattern;
      const symptoms = top && (top.symptoms || []).length ? [['증상', top.symptoms.join(' · ')]] : [];
      if (top) out.push(sec('원인을 찾은 과정', pathHtml([['경보', W().pattern(pat), pat], ...symptoms, ['고장 유형', top.failureMode, top.failureModeId], ['원인', top.name, top.id]], [...symptoms.map(() => '→'), '→', '←'])));
      if (causes.length) out.push(sec('원인 후보와 증거 — 센서 기록에서 잰 값', `<div class="table-container"><table class="table cr-table" data-causes><thead><tr><th>원인</th><th class="num">점수</th><th>증거</th><th class="num">잰 값</th><th class="num">기준</th><th>판정</th></tr></thead><tbody>${
        causes.map(c => { const ev = (c.evidence || []).length ? c.evidence : [{}]; return ev.map(x => [x, W().evidence(x)]).map(([x, s], i) => `<tr${c.id === (top && top.id) ? ' data-pick' : ''}>${i === 0 ? `<td rowspan="${ev.length}" class="cr-cause"><b>${named(c.name, c.id)}</b></td><td rowspan="${ev.length}" class="num">${e(W().num(c.score))}</td>` : ''}<td>${e(x.name ? s.what : '증거 없음')}</td><td class="num">${e(s.value || '–')}</td><td class="num">${e(s.limit || '–')}</td><td>${x.status ? UI.chipText(s.verdict, s.met ? 'success' : 'neutral') : ''}</td></tr>`).join(''); }).join('')}</tbody></table></div>
        ${causes.some(c => c.prior != null) ? `<p class="muted">점수 = 사전확률(${causes.filter(c => c.prior != null).map(c => `${e(c.name)} ${e(W().num(c.prior))}`).join(' · ')}) × 맞은 증거의 가중치 비율</p>` : ''}`));
    }
    if (d) {
      const o = d.origin || {}, rec = (d.options || []).find(x => x.id === d.recommended);
      if (rec) {
        const REL = { MITIGATED_BY: '완화 조치', REMEDIED_BY: '근본 조치', PREVENTED_BY: '예방 조치' };
        const fm = o.failureMode, cause = o.cause, cw = W().causeWords(o.cause_route);
        const path = o.cause_route === 'purchase-part' ? [['구매 대상 부품', o.part?.name || o.part?.partNo || '부품 이름 기록 없음', o.part?.id], ['구매 절차', W().text(rec.name), rec.id]]
          : [[cw.cause, nm(cause), cause], [cw.failureMode, nm(fm), fm], [REL[rec.relation] || '조치', W().text(rec.name), rec.id]];
        const rules = (rec.selectedBy || []).map(r => [`${UI.ruleText(r)}`, (r.sources || []).join(', ')]);
        out.push(sec('추천안이 나온 과정', pathHtml(path, path.slice(1).map(()=>'→')) + (rules.length ? `<ul class="cr-list">${rules.map(([t, src]) => `<li>${e(t)}${src ? ` <span class="muted">(${e(src)})</span>` : ''}</li>`).join('')}</ul>` : '')));
        // SOP 단계 글은 문서(매뉴얼)에서 검토해 넣은 글 그대로다 — 화면 사전(UI.words)을 걸면 바로 아래 원문 인용과 다른 말이 되고, 조치 방법 화면의 같은 단계와도 달라 보인다
        // 같은 절을 여러 단계가 근거로 들면 원문은 처음 한 번만 보이고, 그다음 단계는 절 번호로 가리킨다(정기 정비는 열 줄짜리 인용이 네 번 되풀이됐다)
        const cited = new Set(), cite = m => { const ref = m.ref || m.id, again = cited.has(`${ref}|${m.excerpt || ''}`); cited.add(`${ref}|${m.excerpt || ''}`); return `<div class="cr-src">${e(ref)}${again ? ' (위와 같은 절)' : ` ${e(m.title || '')}${m.excerpt ? ` — “${e(m.excerpt)}”` : ''}`}</div>`; };
        const steps = (rec.steps || []).map(s => `<li>${e(s.text || '')}${s.manual ? cite(s.manual) : ''}</li>`).join('');
        if (steps) out.push(sec('추천안의 작업 순서', `<ol class="cr-list">${steps}</ol>`));
        // 길은 빠짐없이(앞의 네 줄만 두어 전력 사용량이 사라졌었다), 조건 없이 걸리는 것 먼저. 화살표와 조건의 말은 승인 판의 후보 표와 같다(approvalCard.js effectRows)
        const paths = (rec.tradeoffEvaluation || []).filter(p => (p.edges || []).length || (p.nodes || []).length).sort((a, b) => !!a.conditional - !!b.conditional);
        if (paths.length) out.push(sec('성과 지표에 주는 영향', `<table class="cr-effects"><tbody>${paths.map(p => `<tr><td>${UI.chipText(p.conditional ? '조건에 따라' : p.good === false ? '나빠짐' : '좋아짐', p.conditional ? 'neutral' : p.good === false ? 'warning' : 'success')}</td><td><b>${e(p.name || '')}${p.dir === 1 ? ' ↑' : p.dir === -1 ? ' ↓' : ''}</b></td><td class="muted">${chainText(p, rec)}${(p.conds || []).length ? `<br>조건: ${e(p.conds.map(W().condition).join(', '))} — 맞으면 ${p.good === false ? '나빠집니다' : '좋아집니다'}` : ''}</td></tr>`).join('')}</tbody></table>`));
      }
      if (d.rankRule && d.rankRule.annotation) out.push(sec('점수를 매기는 법', UI.fold('계산식 보기', `<p class="prose">${e(UI.ruleText(d.rankRule))}</p>${(d.rankRule.sources || []).length ? `<p class="muted">출처 ${d.rankRule.sources.map(x => e(x)).join(', ')}</p>` : ''}`)));
      if (o.cause_basis) out.push(sec(o.cause_route === 'purchase-part' ? '구매 부품을 정한 근거 원문' : '원인을 정한 근거 원문', rawBlock({ cause_basis: o.cause_basis }), { raw: true }));
    }
    return out;
  }
  function chainText(p, rec) {
    const name = id => id === rec.id ? W().text(rec.name) : nm(id);
    if ((p.nodes || []).length) return p.nodes.map(n => e(name(n))).join(' → ');
    const parts = [e(W().text(rec.name))];
    (p.edges || []).forEach(x => parts.push(`${e(name(x.target))}${x.note ? ` (${e(x.note)}${x.unit && !/[a-z%]$/i.test(String(x.note)) ? ' ' + e(x.unit) : ''})` : ''}`));
    return parts.join(' → ') + (p.dir != null ? ` ${p.dir > 0 ? '↑' : '↓'}` : '');
  }
  function pathHtml(nodes, arrows) {
    return `<div class="cr-path">${nodes.map(([label, name, id], i) => `${i ? `<span class="cr-arrow" aria-hidden="true">${arrows[i - 1] || '→'}</span>` : ''}<span class="cr-node"><small>${e(label)}</small><b>${e(name || '–')}</b>${W().id(id)}</span>`).join('')}</div>`;
  }

  /* ---------------------------------------------------------------- 사람 */
  function humanStep(ctx, b) {
    const w = b.w, tool = w.tool || b.act.tool || '', role = W().who(w.user_id);
    if (tool !== 'formHandler:select_card' && tool !== 'formHandler:approve') return inputStep(ctx, b, role);
    // 이 승인 단계의 기록만 쓴다(approvalCard.js recordOf). 아직 승인하지 않은 단계에는 그 단계가 맡긴 역할을 보인다 — 앞사람 · 뒷사람의 승인을 끌어오지 않는다
    const r = AP().recordOf(ctx.view, w, ctx.byTodo.get(w.id) || []), t0 = ts(b.t0), t1 = ts(b.t1);
    const waited = t0 != null && t1 != null ? ['기다린 시간', `${fmtMs(t1 - t0)} (승인 단계가 열린 때부터)`] : null;
    if (!r) return Object.assign(b, { type: 'approve', lane: 'person', title: b.name, actor: role, sentence: b.live ? '승인을 기다리는 중입니다.' : w.status === 'DONE' ? '승인한 기록을 찾지 못했습니다.' : UI.logText(w.log),
      sections: [sec('승인 단계 원문', rawBlock(w.output), { raw: true })], now: b.live ? '위의 「내가 할 일」에서 승인하거나 반려하면 다음 단계로 넘어갑니다.' : '', headline: b.live ? '아직 승인하지 않았습니다. 처리 건 맨 위의 「내가 할 일」에서 승인하거나 반려합니다.' : '', ids: [w.activity_id] });
    const by = r.by ? W().who(r.by) : '담당자', as = W().who(r.role), subject = as && as !== by ? `${by}(${as})` : by, at = r.t ? UI.dateTime(r.t) : NONE;
    const who = `${subject}${W().josa(by, '이/가')}`, why = r.reason ? ` — 사유: ${r.reason}` : '';
    const common = { type: 'approve', lane: 'person', title: b.name, actor: as && as !== by ? `${by} · ${as}` : by, ids: [w.activity_id, r.role] };
    if (r.no) return Object.assign(b, common, { badge: ['반려', 'neutral'], sentence: `${who} 승인 요청을 반려했습니다${why || '.'}`, headline: `${who} 승인 요청을 반려했습니다.`,
      sections: [sec('승인 기록', kvTable([['결정', '반려'], ['반려한 사람', by], ['역할', as], ['시각', at], ['사유', r.reason || NONE], waited].filter(Boolean), { text: true })), sec('단계 결과 원문', rawBlock(w.output), { raw: true })] });
    const p = (r.row && r.row.payload) || {}, d = ctx.d && r.row && r.row.decision_id === ctx.d.id ? ctx.d : null, o = r.option || {};
    const live = d ? (d.options || []).find(x => x.id === o.id) || o : o, key = b.act.approval?.key || 'slot', name = o.name ? W().text(o.name) : o[key] != null ? String(o[key]) : o.id ? nm(o.id) : '';
    // 추천안을 어떻게 했나: [이름 앞의 말, 이름 뒤의 말, 「고른 안」 칸의 덧붙임]. 서버가 승인 기록에 실은 것(decisions.choice)을 옮긴다 — 화면이 판단 기록(ctx.d)과 견주면, 승인이 처리되면서
    // 그 기록이 다시 계산한 판으로 바뀌어 말이 도중에 뒤집혔다
    const [before, after, tag] = { as_proposed: ['', '추천안 그대로 ', ' (추천안)'], tuned: ['추천안의 값을 바꿔 ', '', ''], other: ['', '추천안 대신 골라 ', ' (추천안과 다름)'] }[r.row && r.row.choice] || ['', '', ''];
    const skipped = new Set((live.flow_skips || []).map(x => x.code)), acts = o.actions || [];
    const does = AP().outlook({}, w.activity_id, { ...live, ...o, flow_skips: live.flow_skips, actions: acts }, d, null).lines.map(t => `<li>${e(t.replace(/^승인하면 /, ''))}</li>`).join('') + acts.filter(a => skipped.has(a.code)).map(a => `<li>${e(W().action({ code: a.code, name: a.name, value: a.value }))} <span class="muted">— 이 흐름에는 이 일을 하는 단계가 없어 실행하지 않습니다</span></li>`).join('');
    const cc = p.current_check, st = r.row && r.row.status, waiting = st === 'PENDING' && ctx.running && w.status !== 'DONE';
    const said = `${who} ${before}${name ? `‘${name}’${W().josa(name, '을/를')} ${after}` : '어느 안인지 기록되지 않은 채 '}승인했습니다`;
    return Object.assign(b, common, { badge: r.void ? ['승인 폐기', 'neutral'] : waiting ? ['조건 확인 중', 'accent'] : null, sentence: `${said}${why || '.'}${waiting ? ' 지금 조건을 다시 확인하고 있습니다.' : ''}`, headline: `${said}.`, sections: [
      sec('승인 기록', kvTable([['고른 안', `${name || NONE}${tag}`], ['승인한 사람', by], ['역할', as || NONE], ['시각', at], ['사유', r.reason || '적지 않음'], waited].filter(Boolean), { text: true })),
      does ? sec('승인한 조치', `<ul class="cr-list">${does}</ul>`) : '',
      cc ? sec('승인할 때 다시 확인한 설비 상태', `<p>${UI.chipText(cc.allowed ? '실행할 수 있음' : '실행할 수 없음', cc.allowed ? 'success' : 'danger')} ${(cc.reasons || []).map(x => e(W().text(x.annotation || x.rule || x))).join(' · ')}</p>${kvTable(Object.entries(cc.facts || {}).filter(([k, x]) => W().known(k) && x != null && typeof x !== 'object').map(([k, x]) => [W().fieldName(k, cc.facts), UI.valueText(k, x), k]))}${(cc.unknown || []).length ? `<p class="cr-gapline">그때 읽지 못한 값: ${e(cc.unknown.map(k => W().fieldName(k, cc.facts)).join(', '))}</p>` : ''}`) : '',
      waiting && !r.row.attempts ? sec('다음 단계로 전달', '<p>지금 조건을 다시 확인하고 있습니다. 확인이 끝나면 다음 단계로 넘어갑니다.</p>')
        : st && st !== 'DELIVERED' ? sec('다음 단계로 전달', `<p>${UI.deliveryChip(st)} ${e(r.row.attempts)}번 시도했습니다.${r.row.error ? ` ${e(UI.idText(r.row.error))}` : ''}</p>`) : '',
      sec('승인 기록 원문', rawBlock(r.row || w.output), { raw: true })] });
  }
  // 사람이 칸을 채우는 단계(인계자 검토 · 책임자 확인 …): 고른 것과 적은 글을 그 양식의 이름으로 말한다
  function inputStep(ctx, b, role) {
    const w = b.w, out = w.output || {}, forms = ctx.view.definition?.forms || {}, form = forms[String(w.tool || b.act.tool || '').split(':').pop()] || b.act.form || {};
    const fields = (form.fields_json || []).filter(f => out[f.key] !== undefined && out[f.key] !== null && out[f.key] !== ''), known = new Set(fields.map(f => f.key));
    const label = (f, x) => { if (UI.asserts(f)) return x === true ? '표시함' : '표시하지 않음'; const it = (f.items || []).flatMap(y => typeof y === 'object' ? Object.entries(y) : [[y, y]]).find(([k]) => String(k) === String(x)); return it ? it[1] : typeof x === 'object' ? `${Object.keys(x).length}건` : UI.valueText(f.key, x); };
    const rows = fields.map(f => [f.text || W().fieldName(f.key), label(f, out[f.key])]).concat(Object.entries(out).filter(([k, x]) => !known.has(k) && x != null && x !== '' && typeof x !== 'object').map(([k, x]) => [W().fieldName(k), UI.valueText(k, x)]));
    const choice = fields.find(f => f.type === 'select'), note = fields.find(f => f.type === 'textarea' || f.type === 'text');
    // 결과 칸(resultReport.js personHtml)이 쓰는 토막: 고른 것 · 적은 말(글 칸이 하나면 그 글만, 여럿이면 칸 이름과 함께) · 표시한 확인란
    const notes = fields.filter(f => f.type === 'textarea' || f.type === 'text'), named = rows.map(([k, x], i) => [fields[i], k, x]).filter(([f]) => f !== choice && !(f && UI.asserts(f)));
    const wrote = rows.length ? { picked: choice ? label(choice, out[choice.key]) : '', lines: named.map(([f, k, x]) => notes.length === 1 && f === note ? x : `${k}: ${x}`), ticks: fields.filter(f => UI.asserts(f) && out[f.key] === true).map(f => f.text) } : null;
    const did = w.status !== 'DONE' ? '' : `${role}${W().josa(role, '이/가')} ${choice ? `「${label(choice, out[choice.key])}」${W().josa(label(choice, out[choice.key]), '을/를')} 골랐습니다` : `‘${b.name}’${W().josa(b.name, '을/를')} 마쳤습니다`}${note ? ` — ${out[note.key]}` : '.'}`;
    return Object.assign(b, { type: 'human', lane: 'person', title: b.name, actor: role, wrote, sentence: did || (b.live ? '입력을 기다리는 중입니다.' : UI.logText(w.log)), now: b.live ? '위의 「내가 할 일」에서 내용을 보고 제출하면 다음 단계로 넘어갑니다.' : '', headline: b.live ? '아직 제출하지 않았습니다. 처리 건 맨 위의 「내가 할 일」에서 내용을 보고 제출합니다.' : '',
      sections: [rows.length ? sec('입력한 내용', kvTable(rows, { text: true })) : '', sec('입력한 값 원문', rawBlock(out), { raw: true })] });
  }

  /* ---------------------------------------------------------------- 시스템 처리 */
  // 시스템이 남긴 기록 줄: 시각 · 무엇 · 덧붙임(사건 기록과 단계 기록을 한 차례로)
  function recordLines(rows, inc) {
    const xs = rows.filter(r => r.kind === 'sys' || r.kind === 'error').map(r => [r.t0, r.text, sysDetail(r), r.kind === 'error'])
      .concat((inc || []).map(h => [h.t, UI.status(h.state), h.note ? ` <span class="muted">${e(W().rule(UI.logText(h.note)))}</span>` : '', false])).sort((x, y) => String(x[0]).localeCompare(String(y[0])));
    return xs.length ? `<ol class="cr-rows">${xs.map(([t, text, more, bad]) => `<li class="cr-r"${bad ? ' data-err' : ''}><time>${e(hhmmss(t))}</time><div><b>${e(text)}</b>${more}</div></li>`).join('')}</ol>` : '';
  }
  const mailOf = o => { const n = o && o.notice; return n && n.arguments ? n : null; };
  const mailSec = m => sec('보낸 메일', kvTable([['받는 사람', m.arguments.to || NONE], ['제목', m.arguments.subject || ''], ['본문', W().text(m.arguments.body || '')], m.called_at ? ['보낸 시각', UI.dateTime(m.called_at)] : null].filter(Boolean), { text: true }));
  const mailSay = m => m.arguments.to ? ` ${m.arguments.to}에 메일도 보냈습니다.` : ' 메일도 보냈습니다(받는 사람은 기록에 없습니다).';
  // 이 명령 단계가 보낸 명령: 그 앞의 마지막 승인이 정한 것. 다시 판단해 새로 승인하면 처리 건의 commands 는 새 것으로 바뀐다
  function commandsOf(ctx, w) {
    const at = ts(w.reached_at || w.start_date), before = (ctx.view.approvals || []).filter(a => Array.isArray(a.payload?.commands) && (at == null || ts(a.payload.consented_at || a.created_at) <= at))
      .sort((a, b) => ts(a.payload.consented_at || a.created_at) - ts(b.payload.consented_at || b.created_at));
    return before.length ? before[before.length - 1].payload.commands : Array.isArray(ctx.v.commands) ? ctx.v.commands : [];
  }
  function systemStep(ctx, b) {
    const { v, inc } = ctx, w = b.w, out = w.output || {}, tool = w.tool || '', sections = [];
    let sentence = '', target = '', badge = null, bad = false;
    if (tool === 'incident:command') {
      target = W().system('sys:scada');
      const asset = v.asset || (inc && inc.asset) || '설비', label = commandsOf(ctx, w).map(c => W().action(c)).join(' · ') || '승인한 조치';
      // 사건의 설비 응답은 마지막 명령의 것이다 — 앞 바퀴의 명령 단계에 새 명령의 응답을 붙이지 않는다
      const ack = inc && (!out.command?.cmdId || !inc.cmdId || inc.cmdId === out.command.cmdId) ? inc.ack : null;
      // 명령이 어떻게 됐나: 단계가 끝났으면 단계의 결과(output.command), 그 전에는 사건의 설비 응답
      const res = out.command || (ack ? { result: ack.rejectedBy ? 'BLOCKED' : ack.result, text: ack.text || ack.reason_text } : null), id = (res && res.cmdId) || (inc && inc.cmdId) || '', why = res && res.text ? ` — ${W().text(res.text)}` : '';
      const sent = `${asset}에 ‘${label}’ 명령${id ? `(${id})` : ''}을 보냈고, `;
      sentence = !res ? (id ? sent + ackMissing(ctx, inc) : b.live ? `${asset}에 ‘${label}’ 명령을 보내는 중입니다.` : `${asset}에 ‘${label}’ 명령을 보낸 기록이 없습니다. ${ackMissing(ctx, inc)}`)
        : res.result === 'DONE' ? `${sent}설비가 실행했다고 답했습니다${ack && ack.interlock ? ` (안전 연동(인터록) ${UI.status(ack.interlock)})` : ''}.`
        : res.result === 'REJECTED' ? `${sent}설비가 거절했습니다${why || '.'}` : res.result === 'BLOCKED' ? `‘${label}’ 명령을 명령 관문이 막았습니다${why || '. 설비로 가지 않았습니다.'}`
        : res.result === 'NO_ANSWER' ? `${sent}설비가 답하지 않았습니다${why || '.'}` : res.result === 'NOT_SENT' ? `‘${label}’ 명령을 보내지 않았습니다${why || '.'}` : `${sent}응답은 ‘${hydSteps.commandText(res.result)}’입니다${why || '.'}`;
      b.headline = sentence.replace(id ? `(${id})` : '\u0000', '').replace(/ \(안전 연동\(인터록\) [^)]*\)/, '').replace(why || '\u0000', '.');      // 번호 · 안전 연동 · 까닭은 바로 아래 이름–값에 있다
      if (res && res.result !== 'DONE') { bad = true; badge = [res.result === 'BLOCKED' ? '막힘' : hydSteps.commandText(res.result), 'danger']; }
      const sentAt = ((inc && inc.history) || []).filter(h => h.state === 'CMD_ISSUED'), issued = sentAt.find(h => id && h.note === id) || (sentAt.length === 1 ? sentAt[0] : null);
      const answered = !res || ['DONE', 'REJECTED'].includes(res.result), kept = res && ['BLOCKED', 'NOT_SENT'].includes(res.result);      // 설비까지 가지 않은 명령에는 보낸 시각도 설비 응답도 없다
      sections.push(sec(kept ? '명령' : '명령과 설비 응답', kvTable([['명령', label], ['설비', asset], id ? ['명령 번호', { html: UI.id(id) }] : null, issued && !kept ? ['보낸 시각', UI.dateTime(issued.t)] : null, [kept ? '결과' : '설비 응답', { html: res ? `${hydSteps.commandChip(res.result)}${res.text ? ` ${e(W().text(res.text))}` : ''}` : '아직 없음' }],
        answered && ack && ack.t ? ['응답 시각', UI.dateTime(ack.t)] : null, answered && ack && ack.interlock ? ['안전 연동(인터록)', UI.status(ack.interlock)] : null].filter(Boolean), { text: true })));
      if (inc) sections.push(sec('사건 기록 원문', rawBlock(inc.history), { raw: true })); else incidentGap(ctx, '설비 응답(명령 번호 · 응답 · 안전 연동(인터록))');
    } else if (/WO_CREATE|WO_RESCHEDULE/.test(tool)) {
      target = W().system('sys:cmms');
      const wo = out.work_order || (w.status === 'CANCELLED' ? {} : v.work_order) || {}, after = wo.after || {}, plan = after.plan, orders = (Array.isArray(after.orders) ? after.orders : []).filter(o => o && typeof o === 'object');
      // 이 흐름에 정비 수행 단계(plant:restore)가 있을 때만 「정비 수행 단계에서 확인」을 말한다 — 없는 흐름(정기 정비)에서 없는 단계를 가리키지 않는다
      const performs = (ctx.view.definition?.activities || []).some(a => a.tool === 'plant:restore'), later = performs ? ' 정비를 마쳤는지는 정비 수행 단계에서 확인합니다.' : '';
      const soon = after.window_label === '즉시', atOnce = t => t === '즉시' ? '요청한 때 바로' : t;      // 「즉시」는 이 화면을 보는 지금으로 읽힌다 — 업무 시스템 기록(enterprise.js whenText)과 같은 말
      const when = soon ? atOnce('즉시') : after.window_label || after.window || (after.window_starts_at ? UI.dateTime(after.window_starts_at) : ''), moved = /WO_RESCHEDULE/.test(tool) || wo.skill === 'skill:reschedule-maintenance';
      const start = o => o.window_starts_at ? `${UI.dateTime(o.window_starts_at)} 시작` : atOnce(o.window_label) || o.window || '일정 미정';
      sentence = plan || orders.length ? W().maintenanceReceiptSummary(wo, { performs })
        : moved ? (wo.ref ? `이미 등록한 정비 요청 ${wo.ref}의 일정을 바꿨습니다.${later}` : '정비 요청의 일정을 바꾼 결과가 기록에 없습니다.')
        : wo.ref ? `${target}에 정비 요청 ${wo.ref}${W().josa(wo.ref, '을/를')} 등록했습니다${soon ? ` — ${when} 설비를 세우고 하는 정비입니다` : when ? ` — ${UI.words(when).replace(' — ', ', ')}` : ''}.` : b.live ? `${target}에 정비 요청을 등록하는 중입니다.` : settling(b) ? SETTLING : `정비 요청을 등록한 결과가 없습니다.${w.status === 'CANCELLED' ? ' 이 단계는 취소됐습니다.' : ''}`;
      if (orders.length) sections.push(sec('등록한 정비 요청', `<div class="table-container"><table class="table cr-table"><thead><tr><th>설비</th><th>정비 요청</th><th>시기</th><th>상태</th></tr></thead><tbody>${orders.map(o => `<tr><td><b>${e(o.asset || NONE)}</b></td><td>${e(o.ref || o.id || NONE)}</td><td>${e(UI.words(start(o)))}</td><td>${e(o.status ? UI.status(o.status) : NONE)}</td></tr>`).join('')}</tbody></table></div>`));
      else if (wo.ref) sections.push(sec('등록한 정비 요청', kvTable([['정비 요청', wo.ref], ['설비', after.asset || v.asset || NONE], ['할 일', W().text(after.task || wo.detail || NONE)], after.sop ? ['조치 방법', after.sop] : null, ['시기', UI.words(when) || '일정 미정'], after.status ? ['상태', UI.status(after.status)] : null].filter(Boolean), { text: true })));
      if (plan) sections.push(sec('정비 계획의 근거', W().maintenanceScopeHtml(plan)));
      const m = mailOf(wo); if (m) { sentence += mailSay(m); sections.push(mailSec(m)); }
    } else if (/PR_CREATE/.test(tool)) {
      target = W().system('sys:erp');
      const po = out.purchase_order || v.purchase_order || {}, sup = supplierName(ctx, v.approved_supplier), part = (ctx.d && ctx.d.origin && ctx.d.origin.part) || {}, goods = part.name || (po.after && po.after.part) || W().text(v.approved_part_no || '부품'), qty = v.approved_qty != null ? ` ${W().num(v.approved_qty)}개` : '', lead = po.after && po.after.lead_d;
      const price = AP().won(v.approved_amount);
      sentence = po.ref ? `${sup}에 ${goods}${qty}${W().josa(goods + qty, '을/를')} 발주했습니다 — 발주 번호 ${po.ref}${price ? `, ${price}` : ''}${lead != null ? `, 납기 ${lead}일` : ''}.` : notYet(b, '발주를 넣는 중입니다.');
      sections.push(sec('발주 내용', kvTable([po.ref ? ['발주 번호', po.ref] : null, ['공급사', sup], ['부품', `${goods}${part.name && v.approved_part_no ? ` (${v.approved_part_no})` : ''}`], ['수량', UI.valueText('approved_qty', v.approved_qty)], ['단가', AP().won(v.approved_unit_price) || NONE], ['금액', price || NONE], lead != null ? ['납기', `${lead}일`] : null].filter(Boolean), { text: true })));
      const m = mailOf(po); if (m) { sentence += mailSay(m); sections.push(mailSec(m)); }
    } else if (tool === 'plant:restore') {
      target = W().system('sys:cmms');
      const m = out.maintenance || v.maintenance || {}, waitEv = b.rows.find(r => r.kind === 'sys' && r.data && r.data.plan), skipped = b.rows.find(r => r.kind === 'sys' && r.job === 'WAIT_SKIPPED');
      // 무엇을 고쳤는지는 서버가 정한다(maintenance.notice — 승인한 조치가 다루는 구성 요소만 고치고, 다루지 않은 결함은 남는다고 말한다). 화면이 「복구」를 지어 말하지 않는다
      sentence = w.status === 'DONE' ? (m.notice ? `${skipped ? '' : waitEv ? '예정된 정비 시간까지 기다린 뒤: ' : ''}${W().text(m.notice)}` : `정비를 마쳤습니다${m.work_order ? ` (정비 요청 ${m.work_order} 완료)` : ''}. 무엇을 고쳤는지는 기록에 남지 않았습니다.`)
        : !b.live ? notYet(b) : waitEv ? `예정된 정비 시간까지 기다리는 중입니다 (${virtual(waitEv.data.plan)}).` : '정비를 하는 중입니다.';
      const fixed = ((m.scope || {}).targets || []).map(t => W().text(t.name || t.label || nm(t.id)));
      if (m.work_order || m.scope || m.parts_note) sections.push(sec('정비 결과', kvTable([m.work_order ? ['정비 요청', `${m.work_order} 완료`] : null, m.scope ? ['고친 것', fixed.length ? fixed.join(' · ') : W().text(m.scope.why || '없음 — 설비 상태는 그대로입니다')] : null, m.parts_note ? ['쓴 부품', W().text(m.parts_note)] : null].filter(Boolean), { text: true })));
    } else if (tool === 'process:wait') {
      target = LANE.system;
      const p = (out.waited) || ((b.rows.find(r => r.data && r.data.plan) || {}).data || {}).plan;
      sentence = p ? `${p.label || '정해진 시간'}까지 기다렸습니다 (${virtual(p)}).` : notYet(b, '정해진 시간까지 기다리는 중입니다.');
    } else if (tool === 'mcp:call') {
      const r = Object.values(out).find(x => x && x.tool) || {}, name = r.tool ? W().toolName(`mcp__${r.server}__${r.tool}`) : '';
      target = W().system(r.server); sentence = r.tool ? `${target}의 ‘${name}’${W().josa(name, '을/를')} 불렀습니다.` : notYet(b, '승인 뒤 도구를 부르는 중입니다.');
    } else {
      sentence = plainLog(w.log) || (w.status === 'DONE' ? `‘${b.name}’${W().josa(b.name, '을/를')} 마쳤습니다.` : notYet(b, `‘${b.name}’${W().josa(b.name, '을/를')} 하는 중입니다.`));
      target = W().who(w.user_id);
    }
    // 닿지 못해 쉬었다가 다시 하는 중: 까닭은 마지막 오류 기록의 문장, 다음에 다시 하는 때는 작업 행의 마감
    if (w.status === 'SUBMITTED' && w.retry) {
      const err = [...b.rows].reverse().find(r => r.kind === 'error');
      sentence = `${err ? err.text.replace(/\s*\d+초 뒤 다시 합니다\(\d+번째\)\.?$/, '') : '실행하지 못했습니다.'} ${w.due_date ? `${hhmmss(w.due_date)}에` : '곧'} 다시 합니다(${w.retry}번째).`; badge = ['다시 하는 중', 'warning'];
    }
    if (w.status === 'PENDING') sentence = plainLog(w.log) || '조건이 맞을 때까지 기다립니다.';
    const lines = recordLines(b.rows);
    if (lines) sections.push(sec('기록', lines));
    if (plainLog(w.log)) sections.push(sec('엔진 메모', rawBlock(String(w.log).trim()), { raw: true }));
    sections.push(sec('결과 값 원문', rawBlock(out), { raw: true }));
    return Object.assign(b, { type: 'system', lane: 'system', title: b.name, actor: target || LANE.system, sentence, badge, sections, state: bad ? 'bad' : undefined, now: b.live ? (b.rows.length ? b.rows[b.rows.length - 1].text || '' : '시스템이 처리하는 중') : '', ids: [w.tool] });
  }
  // 작업 행의 메모 가운데 읽을 것만: 「시스템이 제출」처럼 단계가 끝났다는 뜻뿐인 토막은 뺀다
  const plainLog = log => String(log || '').split(/;\s*/).map(x => x.trim()).filter(x => x && !/^(submitted by |system submitted|waiting )/i.test(x)).map(x => UI.logText(x)).join(' · ');
  // 설비 응답이 없을 때: 진행 중이면 기다림, 사건을 읽는 중 · 못 읽음 · 끝났는데 응답 기록 없음을 가른다
  function ackMissing(ctx, inc) {
    if (inc) return ctx.running ? '설비의 응답을 기다립니다.' : '설비 응답이 사건 기록에 남지 않았습니다.';
    const r = ctx.read.incident;
    return r.state === 'loading' ? '설비 응답을 읽는 중입니다.' : '사건 기록을 읽지 못해 설비 응답을 알 수 없습니다.';
  }
  // 사건 기록이 없을 때 이유별 한 줄 — 번호 없음 · 읽는 중 · 실패(서버 사유)를 섞지 않는다
  function incidentGap(ctx, what) {
    const r = ctx.read.incident;
    if (r.state === 'loading') return;
    ctx.gaps.push({ key: 'inc', strong: true, text: r.state === 'none' ? `이 처리 건에 연결된 사건이 없어 ${what}을 보이지 못했습니다.`
      : `사건 기록을 읽지 못해 ${what}을 보이지 못했습니다 — ${r.error || '이유 모름'}` });
  }
  // 승인한 공급사 이름은 서버가 승인 때 업무 DB 공급사 원장(ent.suppliers.name)에서 확정한 approved_supplier_name 하나 — 공급사는 그래프 시드가
  // 아니라 업무 DB 동기화로 생겨 이름 사전에 없고, 판단 카드 선택지 이름에서 떼어 내면 선택지에 없는 자리에서 id 가 보였다
  function supplierName(ctx, sid) {
    if (!sid) return '–';
    const v = ctx.v || {};
    return sid === v.approved_supplier && v.approved_supplier_name ? v.approved_supplier_name : `공급사(이름 기록 없음 — ${sid})`;
  }

  /* ---------------------------------------------------------------- 확인 (값 vs 기준) */
  function checkStep(ctx, b) {
    const { v, inc } = ctx, w = b.w, out = w.output || {};
    const sections = [];
    let sentence = '', verdict = null, badge = null;
    if (w.tool === 'incident:reobserve') {
      // 다시 판단으로 돌아간 건은 효과 확인이 둘 이상이고 사건 이력도 둘 이상이다 — 이 단계가 돌던 동안의 줄만 읽는다(앞 차례의 판정을 이 단계의 것으로 보이지 않게)
      const from = (ts(w.start_date) ?? 0) - 5000, to = w.end_date ? ts(w.end_date) + 5000 : Infinity, mine = t => { const at = ts(t); return at == null || (at >= from && at <= to); };
      const hist = (inc ? inc.history || [] : []).filter(h => mine(h.t));
      const obs = [...hist].reverse().find(h => h.state === 'RE_OBSERVING');
      const fin = [...hist].reverse().find(h => /RESOLVED|ESCALATED|NOT_RECOVERED|MITIGATION_FAILED/.test(h.state) && h.note);
      const crit = inc && inc.recoveryPolicy && inc.recoveryPolicy.criterion;
      const m = fin && fin.reobservation;           // 서버가 사건 이력에 남긴 칸(machine._go): tag · op · limit · value · cleared · recovered
      const rec = out.recovered != null ? out.recovered : w.status === 'DONE' ? v.recovered : null;
      verdict = rec;
      if (!inc) incidentGap(ctx, '효과 확인의 기준과 사건 기록');
      const tag = m && m.tag ? m.tag.toLowerCase() : crit ? String(crit[0]).toLowerCase() : '';
      const valTxt = m && m.tag ? `${W().fieldName(tag)} ${m.value == null ? '값 없음' : `${W().num(m.value)} ${W().unit(tag)}`}` : '';
      // 지켜본 길이: 시작 줄의 기본 창(설비 시간 15분)과 판정 줄의 설비 시간(연장까지). 판정 줄이 더 길면 그 차이를 「+ 연장」으로 따로 적는다 —
      // 늘린 합(20분)만 적으면 도는 동안 본 「15분」과 다른 시간으로 읽힌다. 판정 줄이 없으면(도는 중) 기본 창
      const baseS = obs && obs.reobservation && obs.reobservation.sim_s != null ? obs.reobservation.sim_s : null;
      const win = { baseS, simS: m && m.sim_s != null ? m.sim_s : baseS }, simS = win.simS;
      const span = reobsSpan(win, null);
      sentence = rec == null ? `설비가 기준 안으로 돌아오는지 지켜보는 중입니다${span ? ` (${span})` : ''}.`
        : `${span ? span + ' 동안 ' : ''}지켜본 뒤 ${reobsBasis(valTxt, crit, rec)}${rec ? '회복된 것으로' : '회복되지 않은 것으로'} 판정했습니다.`;
      // 지켜보는 동안(1분 남짓)은 실제로 보는 값이 흘러나온다: 지금 값(설비 상태 1초 값) · 기준 · 판정까지 남은 시간(서버가 기록 줄에 적은 마감 시각 — 연장되면 새 마감) · 서버가 적은 기록 줄
      // (시스템 단계는 워커가 가져가는 일이 아니라 실행 판정(live)이 서지 않는다 — 작업 행이 아직 끝나지 않았는지로 본다)
      if (ctx.running && rec == null && !w.end_date && ['IN_PROGRESS', 'SUBMITTED'].includes(w.status)) {
        const ro = (obs && obs.reobservation) || {};
        const plan = [...b.rows].reverse().map(r => r.data && r.data.plan).find(p => p && p.due_at) || null;
        const watch = { asset: v.asset || (inc && inc.asset) || '', tag: String(ro.tag || (crit && crit[0]) || ''), op: ro.op || (crit && crit[1]) || '', limit: ro.limit != null ? ro.limit : crit ? crit[2] : null, plan, simS };
        if (watch.asset && watch.tag) { b.liveBox = watchBox(b, watch); b.liveLine = watchLine(watch); }
      }
      // 판정 때 읽은 것(기록 줄 REOBSERVATION 의 reading). 보호 정지(trip) · 승인한 조치 밖의 조작(outside)이 끼었으면 값이 기준 안이든 밖이든 조치의 효과를 알 수 없다 — 「기준 밖」이라고 하지 않는다
      const verdictRead = ([...b.rows].reverse().find(r => r.job === 'REOBSERVATION') || {}).data?.reading || null;
      const blur = rec === false && verdictRead ? (verdictRead.trip ? `승인한 뒤 설비가 보호 정지(${W().text(verdictRead.trip)})했습니다`
        : verdictRead.outside ? `승인한 조치 밖의 조작으로 설비가 바뀌었습니다(${W().text(verdictRead.outside.what || '기록 없음')}${verdictRead.outside.at ? ` · ${UI.dateTime(verdictRead.outside.at)}` : ''})` : '') : '';
      const alarmOn = rec === false && !blur && (m ? m.value != null && crit && INSIDE[crit[1]] && INSIDE[crit[1]](+m.value, +crit[2]) && m.cleared === false : verdictRead && verdictRead.inside && !verdictRead.cleared);
      if (rec === false) badge = blur ? ['효과 알 수 없음', 'danger'] : alarmOn ? ['경보 안 꺼짐', 'danger'] : null;
      // A161-G3: 지켜본 동안의 값 흐름 (사건 reobsSeries, 작업지시 뒤 재관측은 REOBSERVATION 이벤트 reading.series)
      const evSeries = (b.rows.find(r => r.data && r.data.reading && r.data.reading.series) || {}).data;
      const series = (inc && inc.reobsSeries && (inc.reobsSeries.error || mine(inc.reobsSeries.from)) ? inc.reobsSeries : null) || (evSeries && evSeries.reading.series) || (out.reading && out.reading.series) || null;
      if (series && series.error) {
        // 백엔드가 값 흐름을 읽지 못한 경우 — "값이 없었다"와 구별해 사유를 그대로 보인다
        b.series = series;
        sections.push(sec('지켜본 동안의 값', `<p class="cr-gapline">값 흐름을 읽지 못했습니다: ${e(series.error)}</p>`));
      } else if (series && (series.points || []).length) {
        b.series = series;
        const evRead = verdictRead || (evSeries && evSeries.reading);      // 정비 요청 뒤 효과 확인은 판정 때 읽은 값이 기록 줄(REOBSERVATION)에 있다
        sentence = rec == null ? `${seriesSentence(series, win)} — 아직 판정하지 않았습니다.` : verdictSentence(series, win, rec, m && m.tag ? m : evRead && evRead.tag ? evRead : null);
        sections.push(sec('지켜본 동안의 값', seriesHtml(series)));
      }
      if (blur) sentence = `승인한 조치가 효과를 냈는지 알 수 없습니다 — ${blur}.${valTxt ? ` 판정할 때 잰 값은 ${valTxt}입니다.` : ''}`;
      sections.unshift(sec('판정', kvTable([rec == null ? ['결과', '아직 판정하지 않음'] : ['결과', rec ? '회복' : blur ? '알 수 없음' : '미회복'], crit ? ['회복 기준', `${W().criterion(crit)} 그리고 경보 해제`] : null, valTxt ? ['판정할 때 잰 값', valTxt] : null,
        inc && inc.cleared != null && rec != null ? ['경보 해제', inc.cleared ? '예' : '아니요'] : null, span ? [rec == null ? '지켜보는 시간' : '지켜본 시간', span] : null].filter(Boolean), { text: true })));
      if (rec != null && !b.series) ctx.gaps.push({ key: 'reobs', text: '지켜본 동안의 값 흐름은 처리 건에 남지 않았습니다. 판정할 때 잰 값 하나만 있습니다.' });
    } else if (w.tool === 'plant:test-run') {
      const tr = out.test_run || v.test_run || null;
      const settle = b.rows.find(r => r.job === 'TEST_RUN_STARTED');
      verdict = tr ? tr.passed : null;
      sentence = tr ? `${settle && settle.data && settle.data.plan ? `안정될 때까지 기다린 뒤(${virtual(settle.data.plan)}) ` : ''}${(tr.readings || []).length}개 값을 재어 ${tr.passed ? '모두 기준 안 — 통과' : '기준 밖 값이 있어 미달'}로 판정했습니다.${tr.counter && tr.counter.detail ? ` ${W().text(tr.counter.detail)}.` : ''}`
        : !b.live ? notYet(b) : settle ? `시운전 — 안정될 때까지 기다리는 중입니다 (${virtual(settle.data.plan)}).` : '시운전을 준비하는 중입니다.';
      if (tr) sections.push(sec('잰 값과 기준', `<div class="table-container"><table class="table cr-table"><thead><tr><th>값</th><th class="num">잰 값</th><th class="num">기준</th><th>판정</th></tr></thead><tbody>${(tr.readings || []).map(r => `<tr><td>${named(W().fieldName(String(r.tag).toLowerCase()), r.tag)}</td><td class="num">${r.value == null ? '모름' : e(UI.valueText(String(r.tag).toLowerCase(), r.value))}</td><td class="num">${e(W().sym(r.op))} ${e(UI.valueText(String(r.tag).toLowerCase(), r.limit))}</td><td>${UI.chipText(r.ok ? '통과' : '미달', r.ok ? 'success' : 'danger')}</td></tr>`).join('')}</tbody></table></div>${tr.at ? `<p class="muted">잰 시각 ${e(hhmmss(tr.at))}</p>` : ''}`));
    } else {   // 입고 확인
      // 입고를 기다리는 동안: 어느 발주를 언제까지 기다리는지(서버의 입고 대기 기록 — 발주 번호 · 입고 예정 시각 · 리드타임). 공급사가 늦췄으면 늦춘 예정을 말한다
      const receiptWaiting = (wait, delay) => { const p = (delay || wait).data.plan || {}, po = (delay || wait).data.purchase_order || '';
        return `${po ? `발주 ${po}의 ` : ''}입고를 기다리는 중입니다${p.due_at ? ` — 입고 예정 ${UI.time(p.due_at)}, ` : ' — '}${virtual(p, BIZ)}.${delay ? ' 공급사가 납기를 늦춰 예정이 뒤로 밀렸습니다.' : ''}`; };
      const gr = out.goods_receipt || v.goods_receipt || null;
      const waitR = b.rows.find(r => r.job === 'RECEIPT_WAIT'), delayR = b.rows.find(r => r.job === 'RECEIPT_DELAYED');
      // 검수에서 일부가 불합격이면 서버가 received: false 로 넘긴다(부분 입고 → 「미달」 가지) — 입고 기록이 있다는 것만으로 「정상」이라 하지 않는다
      const complete = out.received != null ? out.received : gr ? v.received : null, rejected = gr && gr.after ? gr.after.rejected_qty : null;
      const partial = !!gr && complete === false;
      verdict = gr ? !partial : w.status === 'CANCELLED' ? false : null;
      const got = (gr && gr.after) || {}, counted = got.ordered_qty != null && got.qty != null;      // 업무 시스템의 긴 글(불량률 · 기다린 시간)은 옆 판의 「검수 결과」에 있다
      sentence = partial ? `${counted ? `발주한 ${W().num(got.ordered_qty)}개 가운데 ${W().num(got.qty)}개만` : '일부만'} 입고됐습니다.${rejected ? ` ${W().num(rejected)}개는 검수에서 불합격해 반품했습니다.` : ''}`
        : gr ? `물건을 받아 검수했고, 입고로 기록했습니다${gr.ref ? ` (${gr.ref})` : ''}${gr.detail ? ` — ${W().text(gr.detail)}` : ''}.`
        : w.status === 'CANCELLED' ? `입고되기 전에 정해 둔 기한이 지났습니다.${delayR ? ' 공급사가 납기를 늦췄습니다.' : ''} 입고는 기록되지 않았습니다.`
        : !b.live ? notYet(b) : waitR ? receiptWaiting(waitR, delayR) : '입고를 확인하는 중입니다.';
      const aft = (gr && gr.after) || {}, wp = ((delayR || waitR || {}).data || {}).plan || {};
      sections.push(sec('입고 내용', kvTable([(waitR || delayR) && (delayR || waitR).data.purchase_order ? ['발주 번호', (delayR || waitR).data.purchase_order] : null, wp.lead_d != null ? ['약속한 납기', `${wp.lead_d}일`] : null, delayR ? ['공급사 지연', `${delayR.data.plan.delay_d}일`] : null, wp.virtual_s ? ['기다린 시간', virtual(wp, BIZ)] : null, !gr && wp.due_at ? ['입고 예정', UI.dateTime(wp.due_at)] : null,
        gr ? ['입고 번호', gr.ref || NONE] : null, gr && gr.detail ? ['검수 결과', W().text(gr.detail)] : null, aft.rejected_qty ? ['불합격 반품', `${W().num(aft.rejected_qty)}개`] : null].filter(Boolean), { text: true })));
      if (partial) badge = ['일부 입고', 'danger'];
      if (w.status === 'CANCELLED') { b.stopNote = '기한 지남'; badge = ['기한 지남', 'danger']; }
    }
    const lines = recordLines(b.rows);
    if (lines) sections.push(sec('기록', lines));
    if (w.tool === 'incident:reobserve' && inc) sections.push(sec('사건 기록 원문', rawBlock(inc.history), { raw: true }));
    sections.push(sec('결과 값 원문', rawBlock(out), { raw: true }));
    return Object.assign(b, { type: 'check', lane: 'system', title: b.name, actor: /^(incident:reobserve|plant:test-run)$/.test(w.tool) ? '센서' : '구매 · 재고 관리', sentence, sections, verdict, badge,
      state: w.status === 'DONE' && verdict === false ? 'bad' : undefined, now: b.live ? '확인하는 중' : '', ids: [w.tool] });
  }

  /* 효과 확인(재관측)을 지켜보는 동안의 실시간 표시. 값은 지어내지 않는다:
     - 지금 값: 화면이 1초마다 받는 설비 상태(app.js state.plant — [data-cr-tag] 자리를 tickWatch 가 채운다). 못 받으면 「–」
     - 기준: 사건 기록의 재관측 기준(태그 · 비교 · 한계)
     - 판정까지: 서버가 기록 줄(REOBSERVE_STARTED · REOBSERVATION_EXTENDED)에 적은 마감 시각. 마감이 없으면 그 칸을 그리지 않는다(시간으로 차오르는 막대를 만들지 않는다) */
  const watchUnit = w => W().unit(String(w.tag).toLowerCase());
  // 그릴 때 이미 아는 값(화면이 1초마다 받는 설비 상태)과 남은 시간을 바로 적는다 — 「–」로 그렸다가 다음 똑딱임에 채우면 첫 1초 동안 「지금 유온 – ℃ · –」가 보인다
  const plantTag = (asset, tag) => { const units = typeof state === 'object' && state && state.plant && state.plant.units ? state.plant.units : null;
    const raw = units && units[asset] && units[asset].tags ? units[asset].tags[tag] : null, val = raw == null ? null : Number(raw); return val == null || !Number.isFinite(val) ? null : val; };
  const untilText = (due, label) => { const left = Math.ceil((Date.parse(due) - Date.now()) / 1000); return Number.isFinite(left) ? (left > 0 ? (label ? '판정까지 ' : '') + fmtMs(left * 1000) : '판정하는 중') : '–'; };
  const watchValue = w => { const val = plantTag(w.asset, w.tag); return `<span data-cr-tag="${e(w.asset + ':' + w.tag)}" data-cr-op="${e(w.op)}" data-cr-limit="${e(w.limit == null ? '' : w.limit)}">${val == null ? '–' : e(W().num(val))}</span>`; };
  // 효과 확인이 늘어났으면(서버 기록 줄 REOBSERVATION_EXTENDED 의 plan.extensions) 그 사실과 까닭을 말한다 — 말없이 「판정까지」를 다시 세지 않는다
  const extendedNote = w => w.plan && w.plan.extensions > 0 ? `연장됨${w.plan.extensions > 1 ? ` ${w.plan.extensions}번째` : ''} — 값은 기준 안인데 경보가 아직 꺼지지 않아 더 지켜봅니다` : '';
  function watchLine(w) {
    const u = watchUnit(w);
    return `지금 ${e(W().fieldName(String(w.tag).toLowerCase()))} <b class="num">${watchValue(w)}${u ? ' ' + e(u) : ''}</b>${w.limit != null ? ` · 기준 ${e(W().sym(w.op))} ${e(W().num(w.limit))}${u ? ' ' + e(u) : ''}` : ''}${w.plan ? ` · <b class="num" data-cr-until="${e(w.plan.due_at)}" data-cr-label>${e(untilText(w.plan.due_at, true))}</b>` : ''}${extendedNote(w) ? ` · <span data-cr-extended>${e(extendedNote(w))}</span>` : ''}`;
  }
  function watchBox(b, w) {
    const u = watchUnit(w), name = W().fieldName(String(w.tag).toLowerCase());
    const lines = b.rows.filter(r => r.kind === 'sys' || r.kind === 'error').map(r => {
      const d = r.data || {}, rd = d.reading, p = d.plan;
      const sub = [rd && rd.value != null ? `${name} ${W().num(rd.value)}${u ? ' ' + u : ''} — 기준 ${rd.inside ? '안' : '밖'}` : '', p && p.window_s != null && !rd ? `${fmtMs(p.window_s * 1000)} 동안 지켜봅니다` : '', p && p.due_at ? `판정 예정 ${hhmmss(p.due_at)}` : ''].filter(Boolean).join(' · ');
      return `<div class="line" data-kind="${r.kind === 'error' ? 'fail' : 'ok'}">${UI.icon(r.kind === 'error' ? 'x' : 'check')}<span class="line-text"><b>${e(r.text)}</b>${sub ? `<span class="line-sub">${e(sub)}</span>` : ''}</span><span class="line-time num">${e(hhmmss(r.t0))}</span></div>`;
    }).join('');
    return `<div class="stream" data-cr-watch><div class="stream-head"><i class="dot" data-tone="run" data-live></i><span><b>효과 확인</b><span class="muted"> — ${extendedNote(w) ? e(extendedNote(w)) : '설비가 기준 안으로 돌아오는지 지켜보는 중'}</span></span>${b.t0 ? `<span class="elapsed num" data-since="${e(b.t0)}">${e(fmtMs(Date.now() - ts(b.t0)))}</span>` : ''}</div>
      <dl class="turn-facts watch-facts"><div><dt>지금 ${e(name)}</dt><dd class="num">${watchValue(w)}${u ? `<small>${e(u)}</small>` : ''}<span class="tag" data-cr-inside hidden></span></dd></div>
        ${w.limit != null ? `<div><dt>기준</dt><dd class="num">${e(W().sym(w.op))} ${e(W().num(w.limit))}${u ? `<small>${e(u)}</small>` : ''}</dd></div>` : ''}
        ${w.plan ? `<div><dt>판정까지${w.plan.extensions > 0 ? ' (연장)' : ''}</dt><dd class="num" data-cr-until="${e(w.plan.due_at)}">${e(untilText(w.plan.due_at, false))}</dd></div>` : ''}
        ${w.simS != null ? `<div><dt>지켜보는 시간</dt><dd class="num">${e(fmtMs(w.simS * 1000))}<small class="fact-note">설비 시간${w.plan && w.plan.window_s != null ? ` · 실제 ${e(fmtMs(w.plan.window_s * 1000))}` : ''}</small></dd></div>` : ''}</dl>
      ${lines ? `<div class="stream-log" data-cr-livelog>${lines}</div>` : ''}</div>`;
  }
  // 1초마다: 지켜보는 값과 남은 시간을 그 자리에 적는다(다시 그리지 않는다). 기준 안 · 밖은 서버가 준 비교(op · 한계)로만 가른다
  const INSIDE = { '<': (a, b) => a < b, '<=': (a, b) => a <= b, '>': (a, b) => a > b, '>=': (a, b) => a >= b };
  function tickWatch() {
    if (typeof document === 'undefined' || !document.querySelectorAll) return;
    document.querySelectorAll('[data-cr-tag]').forEach(n => {
      const [asset, tag] = n.dataset.crTag.split(':');
      const val = plantTag(asset, tag);
      const text = val == null ? '–' : W().num(val);
      if (n.textContent !== text) n.textContent = text;
      const badge = n.parentElement.querySelector('[data-cr-inside]'), cmp = INSIDE[n.dataset.crOp], limit = n.dataset.crLimit === '' ? null : Number(n.dataset.crLimit);
      if (badge && cmp && limit != null && val != null && Number.isFinite(val)) { const inside = cmp(val, limit); badge.hidden = false; badge.textContent = inside ? '기준 안' : '기준 밖'; badge.dataset.tone = inside ? 'ok' : 'warn'; }
    });
    document.querySelectorAll('[data-cr-until]').forEach(n => {
      const text = untilText(n.dataset.crUntil, 'crLabel' in n.dataset);
      if (n.textContent !== text) n.textContent = text;
    });
  }
  setInterval(tickWatch, 1000);

  // "토출 압력 182 bar — 기준 ‘토출 압력 ≥ 165 bar’ 안이라 " · 잰 값 · 기준을 모르면 그 말을 빼고 판정만
  function reobsBasis(valTxt, crit, rec) {
    const basis = [valTxt, crit ? `기준 ‘${W().criterion(crit)}’` : ''].filter(Boolean).join(' — ');
    return basis ? `${basis}${rec ? ' 안이라 ' : ' 밖이라 '}` : '';
  }
  const SIDE = { '<': '아래', '<=': '이하', '>': '위', '>=': '이상' };
  // 효과 확인의 지켜본 길이(win = { baseS 시작 줄의 기본 창, simS 판정 줄의 설비 시간 }) — 서버가 값은 기준 안인데 경보가 아직 꺼지지 않아 창을 늘렸으면
  // (service_parts._reobserve) 「설비 시간 15분 + 연장 5분 (실제 1분 2초)」, 아니면 「설비 시간 15분 (실제 46초)」
  const reobsSpan = (win, realMs) => win && win.baseS != null && win.simS > win.baseS
    ? `설비 시간 ${fmtMs(win.baseS * 1000)} + 연장 ${fmtMs((win.simS - win.baseS) * 1000)}${realMs != null ? ` (실제 ${fmtMs(realMs)})` : ''}`
    : simSpan(win ? win.simS : null, realMs);
  function seriesSentence(x, win = null) {
    const tag = String(x.tag || '').toLowerCase(), u = W().unit(tag);
    const span = reobsSpan(win, x.from && x.to ? ts(x.to) - ts(x.from) : null);
    return `${span ? span + ' 동안 ' : ''}${W().fieldName(tag)} ${W().num(x.first)}→${W().num(x.last)}${u ? ' ' + u : ''}, 기준(${W().num(x.limit)}${u ? ' ' + u : ''} ${SIDE[x.op] || ''}) 안에 있던 시간 ${Math.round((x.inside_share || 0) * 100)} %`;
  }
  /* 효과 확인의 판정 문장 — 실제 판정 근거를 먼저 말한다. 서버의 판정(service_parts._reobserve)은 「판정 때 읽은 마지막 값이 기준 안이고 경보가 꺼졌는가」다.
     기준 안에 있던 시간의 비율(reobs_series.inside_share)은 지켜본 동안의 모습일 뿐 판정에 쓰이지 않는다 — 그것을 앞세우면 「60 %인데 회복」으로 읽힌다. 그래서 판정을 말한 다음 문장에 둔다.
     read: 판정 때 읽은 값(사건 이력의 reobservation 칸 또는 기록 줄의 reading — { value, cleared }). 없으면 값 흐름의 마지막 값과 그 안 · 밖(inside_last)으로 말한다 */
  function verdictSentence(x, win, rec, read) {
    const tag = String(x.tag || '').toLowerCase(), u = W().unit(tag), unit = u ? ' ' + u : '';
    const span = reobsSpan(win, x.from && x.to ? ts(x.to) - ts(x.from) : null);
    const seen = read && read.value != null && Number.isFinite(+read.value), last = seen ? +read.value : x.last;
    const inside = seen && INSIDE[x.op] && x.limit != null ? INSIDE[x.op](last, +x.limit) : !!x.inside_last;
    const cleared = read && read.cleared != null ? !!read.cleared : null;
    const basis = `${W().fieldName(tag)}의 마지막 값(${W().num(last)}${unit})이 기준(${W().num(x.limit)}${unit} ${SIDE[x.op] || ''}) ${inside ? '안' : '밖'}`;
    const how = rec ? (cleared ? '이고 경보도 꺼져 회복된 것으로' : '이라 회복된 것으로') : inside ? (cleared === false ? '이지만 경보가 꺼지지 않아 회복되지 않은 것으로' : '이지만 회복되지 않은 것으로') : '이라 회복되지 않은 것으로';
    return `${basis}${how} 판정했습니다. ${span ? span + ' 동안 ' : ''}${W().num(x.first) === W().num(x.last) ? `${W().num(x.last)}${unit} 그대로였고` : `${W().num(x.first)}${unit}에서 ${W().num(x.last)}${unit}로 바뀌었고`}, 기준 안에 있던 시간은 ${Math.round((x.inside_share || 0) * 100)} %입니다.`;
  }
  // 작은 선 그림: 값 흐름 + 기준선(점선) + 마지막 점
  function seriesHtml(x) {
    const pts = (x.points || []).filter(p => Number.isFinite(+p.v));
    const W0 = 280, H0 = 64, pad = 4;
    const vals = pts.map(p => +p.v).concat([+x.limit]);
    let lo = Math.min(...vals), hi = Math.max(...vals); if (hi - lo < 1e-6) { hi += 1; lo -= 1; }
    const t0 = ts(pts[0].t), t1 = ts(pts[pts.length - 1].t) || t0 + 1;
    const X = t => pad + (W0 - 2 * pad) * ((ts(t) - t0) / Math.max(1, t1 - t0));
    const Y = v => pad + (H0 - 2 * pad) * (1 - (v - lo) / (hi - lo));
    const line = pts.map((p, i) => `${i ? 'L' : 'M'}${X(p.t).toFixed(1)},${Y(+p.v).toFixed(1)}`).join(' ');
    const last = pts[pts.length - 1], tag = String(x.tag || '').toLowerCase(), u = W().unit(tag);
    const svg = `<svg class="cr-spark" viewBox="0 0 ${W0} ${H0}" role="img" aria-label="${e(seriesSentence(x))}">
      <line x1="${pad}" x2="${W0 - pad}" y1="${Y(+x.limit).toFixed(1)}" y2="${Y(+x.limit).toFixed(1)}" class="lim"/>
      <path d="${line}" class="val"/><circle cx="${X(last.t).toFixed(1)}" cy="${Y(+last.v).toFixed(1)}" r="3" ${x.inside_last ? 'data-ok' : 'data-bad'}/></svg>`;
    return `<div class="cr-series">${svg}<dl class="kv"><dt>처음 → 마지막</dt><dd class="num">${e(W().num(x.first))} → ${e(W().num(x.last))}${u ? ' ' + e(u) : ''}</dd>
      <dt>가장 낮음 · 높음</dt><dd class="num">${e(W().num(x.min))} · ${e(W().num(x.max))}${u ? ' ' + e(u) : ''}</dd>
      <dt>기준</dt><dd>${e(W().fieldName(tag))} ${e(W().sym(x.op))} ${e(W().num(x.limit))}${u ? ' ' + e(u) : ''} <span class="muted">(점선)</span></dd>
      <dt>기준 안에 있던 시간</dt><dd class="num">${Math.round((x.inside_share || 0) * 100)} %</dd>
      <dt>잰 값 수</dt><dd class="num">${e(x.samples)}개${x.step_s ? ` <span class="muted">(점 하나가 ${e(W().num(x.step_s))}초 평균)</span>` : ''}</dd>
      ${x.extensions ? `<dt>연장</dt><dd>${e(x.extensions)}회</dd>` : ''}</dl></div>`;
  }

  /* ---------------------------------------------------------------- 타이머 (정해 둔 시간이 지나 울림) */
  function timerStep(ctx, b) {
    const ev = ctx.evDefs[b.w.activity_id] || {};
    const host = ev.attachedTo ? UI.flowName((ctx.acts[ev.attachedTo] || {}).name || ev.attachedTo) : '';
    const dur = isoDur(ev.timer || '');   // 정의 · 엔진의 타이머 칸은 timer 하나(engine.py)
    // 기한이 지나 어디로 갔나: 그 시계에서 나가는 선의 다음 단계 이름. 전에는 시계에 적은 글자(「10분」)를 단계 이름처럼 말했다
    const defn = ctx.view.definition || {}, to = ((defn.sequences || []).find(s => s.source === b.w.activity_id) || {}).target, next = to ? UI.flowName((ctx.acts[to] || ctx.evDefs[to] || {}).name || '') : '';
    const waits = host && (ctx.view.workitems || []).some(w => w.activity_id === ev.attachedTo && ['IN_PROGRESS', 'SUBMITTED'].includes(w.status));
    const over = `${host ? `‘${host}’${W().josa(host, '이/가')} ` : ''}기한${dur ? ` ${dur}` : ''} 안에 끝나지 않아${next ? ` ‘${next}’${W().josa(next, '으로/로')}` : ' 다음 길로'} 갔습니다.`;
    return Object.assign(b, { type: 'timer', lane: 'system', title: b.name, actor: '기한 확인', t0: b.w.end_date || b.w.start_date,
      sentence: b.w.status === 'DONE' ? `${over}${host ? ev.cancelActivity === false ? ` ‘${host}’${W().josa(host, '은/는')} 계속 ${waits ? '기다립니다' : '기다렸습니다'}.` : ` ‘${host}’${W().josa(host, '은/는')} 여기서 끝냅니다.` : ''}` : '기한까지 남은 시간을 재는 중입니다.',
      sections: [sec('기한', kvTable([host ? ['기한을 건 단계', host] : null, dur ? ['기한', dur] : null, b.w.end_date ? ['넘긴 시각', UI.dateTime(b.w.end_date)] : null].filter(Boolean), { text: true }))], ids: [b.w.activity_id] });
  }

  /* ---------------------------------------------------------------- 결과 보고 */
  function reportStep(ctx, b) {
    const w = b.w, rep = (w.output || {}).result_report || null;
    // 도중에 나간 알림은 그때 적은 글 그대로다 — 처리 건의 값으로 읽으면 그 뒤에 나온 결과(「경보가 풀리고 …」)가 승인도 하기 전의 알림 줄에 선다
    const vv = rep && !rep.notice && window.hydResultReport ? hydResultReport.fromValues({ ...ctx.v, result_report: rep }) : null;
    const sections = [], text = rep ? W().text(vv?.summary || rep.summary || '') : '', outcome = rep ? rep.outcome || (vv && vv.label) || '' : '';
    const told = `담당자${(rep?.notified || []).length ? `(${W().text(rep.notified.join(' · '))})` : ''}`;      // 받는 사람은 담당자 한 명이고, 흐름에서 고른 역할로 받는다 — 승인 줄의 「담당자(운전원)」와 같은 꼴
    // 단계 이름(「결과 보고: 정상」)이나 요약의 첫머리가 이미 결과를 말하면 되풀이하지 않는다
    const said = !rep ? notYet(b, '결과를 정리하는 중입니다.') : rep.notice || (rep.level === 'info' && (rep.notified || []).length) ? `${told}에게 알렸습니다 — ${text || W().text(rep.title || outcome)}` : !text ? (outcome ? `「${outcome}」${W().josa(outcome, '으로/로')} 보고했습니다` : '결과를 보고했습니다') : b.name.includes(outcome) || text.startsWith(outcome) || vv?.verdict === 'fail' ? text : `${outcome} — ${text}`;
    // 결과를 더 알릴 역할(미달이면 설비보전팀장에게도)을 정했으면 그 사람에게도 갔다고 말한다 — 전에는 「「미달」로 보고했습니다」뿐이라 그림에서 정한 알림이 갔는지 알 수 없었다
    const say = rep && !rep.notice && rep.level !== 'info' && (rep.notified || []).length ? `${said.replace(/\.$/, '')}. ${told}에게도 알렸습니다` : said;
    if (rep) {
      const REF = { work_order: '정비 요청', purchase_order: '발주 번호', goods_receipt: '입고 번호', mcp_receipt: '도구 호출 번호' }, values = (rep.values || []).map(x => [W().text(x.name), `${x.value === true ? '예' : x.value === false ? '아니요' : W().num(x.value)}${UI.unitText(x.unit)}${x.limit != null ? ` (기준 ${x.limit})` : ''}`]);
      sections.push(sec('보고 내용', kvTable([['결과', outcome || NONE], ...values, ...Object.entries(rep.refs || {}).filter(([k]) => !values.some(([n]) => n === REF[k])).map(([k, x]) => [REF[k] || W().fieldName(k), x]),
        rep.notification_count == null ? null : ['알림', rep.notification_count > 0 ? `${told} ${rep.notification_count}명에게 보냄` : '받을 사람 없음']].filter(Boolean), { text: true })));
      if (rep.template_outcome && rep.template_outcome !== rep.outcome) sections.push(sec('흐름이 적은 결과와 다른 까닭', `<p>흐름에는 「${e(rep.template_outcome)}」${W().josa(rep.template_outcome, '으로/로')} 보고하도록 적혀 있지만, 실제로는 「${e(rep.outcome)}」입니다.${rep.cause?.text ? ` ${e(W().text(rep.cause.text))}` : ''}</p>`));
      if (!rep.notice && (rep.incident_note || rep.incident_closed != null)) sections.push(sec('사건은 어떻게 됐나', `<p>${e(rep.incident_note ? W().text(rep.incident_note) : hydResultReport.incidentMeaning(rep, ctx.inc, ctx.read.incident))}</p>`));
    }
    sections.push(sec('결과 보고 원문', rawBlock(rep), { raw: true }));
    return Object.assign(b, { type: 'report', notice: !!(rep && rep.notice), lane: 'system', title: b.name, actor: LANE.system, sentence: say, sections, badge: rep && vv && vv.verdict === 'fail' ? (b.name.includes(outcome) ? false : [outcome, 'danger']) : null,
      state: rep && vv && vv.verdict === 'fail' ? 'bad' : undefined, ids: [w.tool] });
  }
  // 결과 보고 단계가 없는 흐름: 처리 건 값으로 결과를 만든다(끝난 경우만). 끝 이벤트의 이름이 「끝」 · 「처리 완료」처럼 뜻 없는 말이면 적지 않는다
  function endStep(ctx) {
    const { inst, v } = ctx;
    const rep = window.hydResultReport ? hydResultReport.fromValues(v) : null, end = UI.plainEnd(inst.end_label) ? '' : UI.flowName(String(inst.end_label).trim());
    const label = rep ? (rep.label || (rep.verdict === 'ok' ? '정상' : rep.verdict === 'fail' ? '미달' : '확인 결과')) : '';
    // 엔진이 적은 끝(사람이 닫음 · 조치 전에 끝남 — 보고에 end_event 가 있다)은 그 글이 무슨 일이었는지를 다 말한다. 끝까지 간 것이 아니므로 초록 체크를 달지 않는다
    const cut = v.result_report && v.result_report.end_event && rep ? rep : null;
    if (cut) return { key: 'end', type: 'end', lane: v.result_report.end_event === 'closed-by-human' ? 'person' : 'system', title: v.result_report.end_event === 'closed-by-human' ? '처리 건을 닫음' : '처리 건이 끝남', actor: v.result_report.end_event === 'closed-by-human' ? '담당자' : LANE.system,
      t0: inst.end_date, t1: inst.end_date, sentence: W().text(cut.summary || label), sections: [], badge: [label, 'neutral'], state: 'cancel' };
    const say = [rep ? `${rep.title ? rep.title + ': ' : ''}${label}${rep.summary ? ' — ' + W().text(rep.summary) : ''}`.replace(/\.$/, '') + '.' : '', end && end !== label ? `‘${end}’${W().josa(end, '으로/로')} 끝났습니다.` : ''].filter(Boolean).join(' ');
    return { key: 'end', type: 'end', lane: 'system', title: '처리 완료', actor: LANE.system, t0: inst.end_date, t1: inst.end_date, sentence: say || (inst.status === 'CANCELLED' ? '처리 건을 취소했습니다.' : '모든 단계를 마쳤습니다.'),
      sections: [], badge: rep && rep.verdict === 'fail' ? [label, 'danger'] : null, state: rep && rep.verdict === 'fail' ? 'bad' : 'ok' };
  }

  /* ---------------------------------------------------------------- 기록에 없는 것 (블랙박스 점검) */
  function gapsOf(ctx, steps) {
    const G = ctx.gaps;
    const tools = steps.flatMap(s => (s.rows || []).filter(r => r.kind === 'tool'));
    const cut = tools.filter(r => r.status === 'warn' && !(r.full && r.full.stored)), blocked = tools.filter(r => r.status === 'blocked');
    if (cut.length) G.push({ key: 'cut', strong: true, text: `도구 결과 ${cut.length}건이 너무 커서 잘렸습니다 (${[...new Set(cut.map(r => W().toolName(r.tool)))].join(', ')}). AI 에이전트는 그 결과를 다 보지 못했고, 잘린 부분은 처리 건에 남지 않습니다. 판단에 쓴 값은 「데이터 · 지식」에서 확인하세요.` });
    if (blocked.length) G.push({ key: 'blocked', text: `허용되지 않은 명령 ${blocked.length}건은 실행되지 않았습니다.` });
    const skillsRecorded = steps.filter(s => s.type === 'agent').every(s => {
      const evs = ctx.byTodo.get(s.key) || [], starts = evs.filter(x=>x.event_type === 'task_started');
      const provided = evs.filter(x=>x.data?.type === 'skills_provided' && Array.isArray(x.data.skills));
      return starts.length ? starts.every(x=>Array.isArray(x.data?.skills) || (x.job_id && provided.some(p=>p.job_id === x.job_id))) : provided.length > 0;
    });
    if (steps.some(s => s.type === 'agent')) {
      if (ctx.read.agents.state === 'error') G.push({ key: 'agents', strong: true, text: `AI 에이전트 설정(목표 · 스킬 · 쓸 수 있는 도구)을 읽지 못했습니다 — ${ctx.read.agents.error}. 다시 읽는 중입니다.` });
      if (!skillsRecorded) G.push({ key: 'skill', strong: true, text: '스킬을 넘겼는지 기록되지 않은 실행이 있습니다. 지금 에이전트 설정으로는 그때 넘겼는지 알 수 없습니다.' });
      G.push({ key: 'think', text: 'AI 모델이 속으로 한 추론은 기록되지 않습니다. AI 에이전트가 쓴 말, 부른 도구, 받은 결과, 낸 결과만 남습니다.' });
      steps.filter(s => s.type === 'agent' && !(s.rows || []).length && !s.live).forEach(s => G.push({ key: 'noev:' + s.key, strong: true, text: `‘${s.title}’ 단계에는 도구를 부른 기록이 없습니다. 결과만 남았습니다.` }));
    }
    const start = steps[0];
    if (start && start.pressed && !(start.rows || []).some(r => r.kind === 'sys')) G.push({ key: 'button', strong: true, text: '화면에서 단추를 누른 기록이 이 처리 건에 없습니다. 누른 사람과 시각은 경보에 실려 온 값입니다.' });
    if (start && (start.rows || []).some(r => r.kind === 'error')) G.push({ key: 'link', strong: true, text: '화면에서 단추를 누른 기록을 이 처리 건에 잇지 못했습니다. 누가 언제 눌렀는지는 감사 기록에만 있습니다.' });
    if (ctx.read.people.state === 'error' && steps.some(s => s.lane === 'person' && s.type !== 'start')) G.push({ key: 'people', strong: true, text: `사람 이름 목록을 읽지 못해 승인 · 입력한 사람이 원래 이름(id)으로 보일 수 있습니다 — ${ctx.read.people.error}` });
    if (steps.some(s => s.type === 'approve' && s.w && s.w.status === 'DONE')) G.push({ key: 'who', text: '승인은 이 PC의 담당자 이름으로 기록됩니다. 로그인으로 본인 확인을 하지는 않습니다.' });
    const pg = ctx.view.events_page;
    if (pg && pg.has_more && !ctx.olderDone) G.push({ key: 'cap', strong: true, text: '기록이 많아 최근 것부터 받았습니다. 진행 상황 맨 위의 [이전 기록 더 보기]로 앞쪽 기록을 더 받을 수 있습니다.' });
    if (ctx.read.decision.state === 'error') G.push({ key: 'dec', strong: true, text: `판단 기록을 읽지 못해 후보 비교 · 가져온 데이터 · 지식을 보이지 못했습니다 — ${ctx.read.decision.error}` });
    if (ctx.d && !(ctx.d.provenance || []).length) G.push({ key: 'prov', text: '판단에 쓴 데이터의 출처 목록이 없습니다. 「원문」의 도구 호출 결과에서만 확인할 수 있습니다.' });
    if (steps.some(s => s.type === 'system' && /메일/.test(s.sentence || ''))) G.push({ key: 'mail', text: '메일은 보낸 것까지만 기록됩니다. 받는 사람이 읽었는지는 알 수 없습니다.' });
  }

  /* ================================================================ HTML 조각 */
  // 옆 판의 한 구획. raw 면 「원문」 보기로 간다
  function sec(title, body, { raw = false, cls = '' } = {}) { return body ? { title, body, raw, cls } : ''; }
  // 이름–값 줄: rows = [[이름, 값(글 또는 { html }), id]]. text: 문장 · 이름이 섞인 값(숫자만의 표가 아니다)
  function kvTable(rows, { text = false } = {}) {
    return rows.length ? `<dl class="kv"${!text && rows.length > 8 ? ' data-cols="2"' : ''}>${rows.map(([k, x, id]) => `<dt>${e(k)}${W().id(id)}</dt><dd${text ? '' : ' class="num"'}>${x && x.html != null ? x.html : e(x)}</dd>`).join('')}</dl>` : '';
  }
  // 원문 구획의 내용: 값 그대로 들고 있다가 그릴 때 원문 판(UI.raw) 하나로 낸다 — sec(제목, rawBlock(값), { raw: true })
  const rawBlock = x => x == null || x === '' || (typeof x === 'object' && !Object.keys(x).length) ? '' : { rawValue: x };
  // 원문 판 하나(UI.raw) — 이 PC 경로 · 모델 이름은 가린다. k 는 다시 그려도 펼친 채로 두는 열쇠
  const rawFold = (x, title, k) => x == null || (typeof x === 'object' && !Object.keys(x).length) ? '' : UI.raw(x, { title, mask: true, attrs: k ? `data-k="${e(k)}"` : '' });
  // Full original retrieval and integrity state are shared with Trace/TaskDetail in UI.
  function redrawAll() { mounted.forEach(C => C.draw && C.draw(true)); }

  /* 도구 호출 목록: 같은 도구는 한 줄로 묶고 횟수를 붙인다(Langfuse 「조회 (3/3)」 — 여섯 번 부른 것을 여섯 줄로 늘어놓지 않는다).
     줄을 누르면 그 도구를 부른 요청 · 결과와 원문이 차례대로 열린다. 말 · 스킬 읽기 · 시스템 기록 · 오류는 그 아래에 시각 순으로 둔다. */
  function callHtml(r, live) {
    const ask = r.inputEvent ? UI.toolAsk(r.inputEvent, true).summary : W().ask(r.tool, r.input);
    const fo = r.full;
    const result = r.ioEvent ? UI.toolResult(r.ioEvent, true) : null;
    if (result) { r.status = result.status; r.badge = result.badge; }
    const got = r.status === 'running' ? '' : result ? result.summary : W().got(r.tool, r.output);
    const dur = r.t0 && r.t1 ? fmtMs(ts(r.t1) - ts(r.t0)) : '';
    const full = (r.fullInput && r.inputEvent ? UI.fullToolIOHtml(r.inputEvent, 'input') : '') + (fo && r.ioEvent ? UI.fullToolIOHtml(r.ioEvent) : '');
    // 같은 것의 「전문」과 「미리보기」를 둘 다 두지 않는다: 보관된 전문이 있으면 그것 하나, 없으면 받은 그대로의 원문 하나
    const io = full + (r.fullInput && r.inputEvent ? '' : rawFold(r.input, '요청 원문', 'in:' + r.key)) + (fo && r.ioEvent ? '' : rawFold(r.output, '결과 원문', 'out:' + r.key));
    return { ask, got, dur, io, stored: !!(fo && fo.stored),
      line: `<div class="tg-call"><div class="tg-line"><time>${e(hhmmss(r.t0))}</time><span>${ask ? `<span class="cr-q">요청</span> ${e(ask)}` : ''}${got || r.status !== 'running' ? ` <span class="cr-a">→</span> ${e(got || '결과를 받았습니다')}` : live ? ' <span class="muted">실행 중</span>' : ''}${r.badge ? ` <span class="tg-warn" data-state="${e(r.status)}">${e(r.badge)}</span>` : ''}${fo && fo.stored ? ' <span class="muted">· 원문 보관</span>' : ''}</span>${dur ? `<span class="cr-dur num">${e(dur)}</span>` : ''}</div>${io}</div>` };
  }
  function toolListHtml(rows, live, stepKey) {
    const tools = rows.filter(r => r.kind === 'tool'), rest = rows.filter(r => r.kind !== 'tool');
    const groups = new Map();
    tools.forEach(r => { if (!groups.has(r.tool)) groups.set(r.tool, []); groups.get(r.tool).push(r); });
    const minor = [...groups.values()].filter(g => g.every(r => r.minor)).reduce((n, g) => n + g.length, 0) + rest.filter(r => r.minor).length;
    const groupHtml = [...groups].map(([tool, list]) => {
      const calls = list.map(r => callHtml(r, live));
      const sys = W().toolSystem(tool);
      const total = list.reduce((n, r) => n + (r.t0 && r.t1 ? ts(r.t1) - ts(r.t0) : 0), 0);
      const bad = list.filter(r => r.status === 'fail').length, warn = list.filter(r => r.status === 'warn' || r.status === 'blocked').length, running = list.some(r => r.status === 'running');
      const state = bad ? `<span class="tg-warn" data-state="fail">실패 ${bad}회</span>` : warn ? `<span class="tg-warn" data-state="warn">${e(list.find(r => r.badge)?.badge || '확인 필요')}${warn > 1 ? ` ${warn}회` : ''}</span>` : '';
      return `<li class="tg"${list.every(r => r.minor) ? ' data-minor' : ''}><details class="cr-call" data-k="${e(stepKey + ':g:' + tool)}"><summary><span class="tg-name"><b>${e(W().toolName(tool))}</b>${sys ? `<span class="muted">${e(sys)}</span>` : ''}</span><span class="tg-meta">${state}${running && live ? '<i class="dot" data-tone="run" data-live></i>' : ''}<span class="num">${list.length}회</span>${total ? `<span class="cr-dur num">${e(fmtMs(total))}</span>` : ''}</span></summary>
        <div class="tg-body"><p class="cr-toolid">${UI.id(tool, { label: '도구 식별자' })}</p>${UI.toolIdentityFold(tool)}${calls.map(c => c.line).join('')}</div></details></li>`;
    }).join('');
    const items = rest.map(r => {
      const time = `<time>${e(hhmmss(r.t0))}</time>`;
      if (r.kind === 'note') return `<li class="cr-r"${r.minor ? ' data-minor' : ''}>${time}<div><q>${e(r.text.slice(0, NOTE_MAX_CHARS))}${r.text.length > NOTE_MAX_CHARS ? '…' : ''}</q>${r.text.length > NOTE_MAX_CHARS ? rawFold(r.data, '전체 글', stepKey + ':' + r.key) : ''}</div></li>`;
      if (r.kind === 'skill') return `<li class="cr-r">${time}<div><b>스킬 파일 읽기 요청</b> ${e(UI.skillLabel(r.data, true).label)} <span class="muted">(${e(W().toolName(r.data.via))}) · 읽기 요청은 읽기 성공을 뜻하지 않습니다</span>${rawFold(r.data, '', stepKey + ':' + r.key)}</div></li>`;
      if (r.kind === 'file') return `<li class="cr-r" data-minor>${time}<div>결과 파일 ${e(r.text)}</div></li>`;
      if (r.kind === 'sys') return `<li class="cr-r">${time}<div><b>${e(r.text)}</b>${sysDetail(r)}</div></li>`;
      if (r.kind === 'error') return `<li class="cr-r" data-err>${time}<div><b>${e(r.text)}</b>${rawFold(r.data, '', stepKey + ':' + r.key)}</div></li>`;
      return '';
    }).join('');
    return `${minor ? `<label class="cr-minor-toggle"><input type="checkbox" data-cr-minor> 보조 작업 ${minor}건도 보기 <span class="muted">(쓸 도구 불러오기 · 파일 쓰기 · 명령 실행)</span></label>` : ''}${groupHtml ? `<ul class="tg-list">${groupHtml}</ul>` : ''}${items ? `<ol class="cr-rows">${items}</ol>` : ''}`;
  }
  function sysDetail(r) {
    const d = r.data || {};
    if (r.job === 'MCP_RESULT_VALUES') return kvTable(Object.entries(d.values || {}).map(([k, value]) => [W().fieldName(k), UI.valueText(k, value), k]));
    if (d.setpoints) return ` <span class="muted">${e(W().who(d.by))} · ${e(W().setpointsText(d))}</span>`;
    if (W().effectText(r.job, d)) return ` <span class="muted">${e(W().effectText(r.job, d))}</span>`;
    if (d.plan) return ` <span class="muted">${e(d.plan.label || '')} ${e(virtual(d.plan, /^RECEIPT/.test(r.job || '') ? BIZ : undefined))}${d.plan.source ? ` · ${e(W().text(d.plan.source))}` : ''}</span>`;
    if (d.notice) return ` <span class="muted">${e(W().text(d.notice))}</span>`;
    if (d.by) return ` <span class="muted">${e(W().who(d.by))}${d.role ? ' · ' + e(W().who(d.role)) : ''}${d.reason ? ' · ' + e(d.reason) : ''}</span>`;
    if (d.readings) return ` <span class="muted">${e(d.passed ? '통과' : '미달')}</span>`;
    if (d.receipt) return ` <span class="muted">${e(d.receipt.ref || '')} ${e(W().text(d.receipt.detail || ''))}</span>`;
    if (d.report) return ` <span class="muted">${e(d.report.outcome || '')}</span>`;
    return '';
  }

  /* ---------------------------------------------------------------- 단계 한 줄(디자인기준 4-11, 키트 .steps > .step — UI.timeline 과 같은 마크업)과 그 단계의 옆 판(4-19) */
  const PIN = { ok: 'done', run: 'now', wait: 'now', idle: 'todo', bad: 'fail', fail: 'fail', stop: 'fail', cancel: 'todo' };      // 취소는 보통 색(남음과 같은 점) + 「취소」 알약
  const PREFIX = { bad: '기준 밖 — ', fail: '실패 — ' };
  const MARK = { done: 'check', fail: 'x', mine: 'user' };
  function gapLines(gaps) {
    return gaps.length ? `<section class="cr-sec cr-gap"><h4 class="cr-h">기록에 없는 것</h4><ul class="cr-gaps">${gaps.map(g => `<li${g.strong ? ' data-strong' : ''}>${e(g.text)}</li>`).join('')}</ul></section>` : '';
  }
  function idsLine(s) {
    const ids = [...new Set([s.w && s.w.id, ...(s.ids || [])].filter(Boolean))];
    const extra = s.w ? [s.gen ? `${s.gen + 1}${UI.t('inst.gen')}` : '', s.w.status ? `단계 상태 ${UI.status(s.w.status)}${s.w.draft_status && s.w.status !== 'DONE' ? ' · ' + UI.status(s.w.draft_status) : ''}` : ''].filter(Boolean) : [];
    return ids.length || extra.length ? `<p class="cr-ids"><span class="muted">내부 번호</span> ${ids.map(id => UI.id(id)).join(' ')}${extra.length ? ` <span class="muted">${e(extra.join(' · '))}</span>` : ''}</p>` : '';
  }
  // 그 단계의 한 문장 전체(줄에는 결론 한 마디만 선다 — 나머지 근거는 옆 판의 첫 문단에서 읽는다)
  const waitsMe = s => !!(s.live && s.now && s.lane === 'person');
  const headOf = s => s.badge ? '' : PREFIX[s.state] || (s.state === 'stop' ? `${s.stopNote || '멈춤'} — ` : '');      // 단계의 알약이 무슨 일인지 말하면 앞머리로 되풀이하지 않는다(「기준 밖 — … 기준 안이지만」)
  const fullSay = s => waitsMe(s) ? s.now : headOf(s) + (s.sentence || '');
  /* AI 단계의 「판단」 보기(결론 먼저 · 근거 다음 · 후보 비교): 결론 문장 → 이 실행의 알림 → 근거 줄(원인 · 판단을 가른 값 · 까닭) → 후보 비교 표(.opts).
     그 아래 접기에 점수 구성(항목마다의 점수). 모두 서버가 준 값에서만 뽑는다(agentFront) — 없으면 그 줄을 그리지 않는다. 결론 값이 없는 끝난 단계는 실패 · 멈춤이면 서버가 남긴 오류 문장, 아니면 그 단계의 한 문장 */
  function judgeHtml(s, f, view) {
    let main = f.verdict, label = '결론';
    if (!main) {
      const err = [...(s.rows || [])].reverse().find(r => r.kind === 'error'), stopped = ['fail', 'stop'].includes(s.state);
      main = headOf(s) + (stopped && err ? err.text : stopped ? '결론을 내지 못하고 끝났습니다.' : s.sentence || '');
      if (stopped) label = '결론 없음';
    }
    const evid = f.evid.length ? `<section class="cr-sec"><h4 class="cr-h">근거</h4><ul class="evid">${f.evid.map(([ic, html]) => `<li>${UI.icon(ic)}<span>${html}</span></li>`).join('')}</ul></section>` : '';
    const alts = f.opts.length ? `<section class="cr-sec"><h4 class="cr-h">후보 비교 <span class="num">${f.opts.length}</span></h4>${optsTable(f.d)}</section>` : '';
    const made = !f.evid.length && !f.opts.length && s.w && s.w.status === 'DONE' && view ? hydTaskDetail.reading(s.w.output, view) : '';
    if (made) return `${noticeHtml(s.rows)}${made}`;
    return `<section class="cr-sec cr-judge"><h4 class="cr-h">${e(label)}</h4><p class="result-main">${e(main)}</p>${UI.factCells(f.facts, 'data-cr-facts')}</section>${noticeHtml(s.rows)}${evid}${alts}`;
  }
  /* 옆 판의 보기(밑줄 탭)로 나눈 그 단계의 기록 — 접기 안에 접기를 두지 않는다. 접는 것은 원문(UI.raw)뿐이다.
     AI 단계: 판단 · 실행 기록 · 받은 일 · 데이터와 지식 · 받은 값과 넘긴 값 · 원문. 그 밖의 단계: 내용(결론 한 문장 → 이름–값 → 기록) · 받은 값과 넘긴 값 · 원문. */
  const SHEET_GROUPS = [['log', '실행 기록', null], ['task', '받은 일', /^받은 일|^넘긴 스킬|남긴 말$|^판단을 보류/], ['data', '데이터 · 지식', /^가져온 데이터|^원인을 찾은|^원인 후보|^추천안|^성과 지표|^점수를 매기는|^후보 비교/]];
  const sayHtml = text => { let [lead, rest] = UI.leadRest(text, 70); if (/^\(.*\)\.?$/s.test(rest)) rest = rest.replace(/^\((.*)\)\.?$/s, '$1'); return `<div class="cr-judge"><p class="result-main">${e(lead)}</p>${rest ? `<p class="result-sub">${e(rest)}</p>` : ''}</div>`; };
  function detailGroups(s, gaps, m) {
    const secs = (s.sections || []).filter(Boolean), raws = secs.filter(x => x.raw), out = [];
    const secHtml = x => `<section class="cr-sec ${x.cls || ''}"><h4 class="cr-h">${e(x.title)}</h4><div class="cr-sec-body">${x.body}</div></section>`;
    if (s.type === 'agent') {
      const f = !s.live || ['fail', 'stop', 'bad'].includes(s.state) ? agentFront(s, m) : null;
      if (f) out.push({ key: 'judge', label: f.verdict || !['ok', undefined].includes(s.state) ? '판단' : '결과', html: judgeHtml(s, f, m && m.view) });
      const calls = secs.find(x => !x.raw && /^도구 호출/.test(x.title)), lines = lineRows(s);      // 도구마다의 요청 · 결과 원문은 「원문」 보기로, 「실행 기록」에는 한 일이 한 줄씩
      if (calls) raws.unshift(calls);
      const plain = secs.filter(x => !x.raw && x !== calls && !(f && f.opts.length && /^후보 비교/.test(x.title))), taken = new Set();      // 「판단」 보기의 후보 비교와 같은 것은 또 두지 않는다
      SHEET_GROUPS.forEach(([key, label, re]) => {
        const own = re ? plain.filter(x => re.test(x.title)) : []; own.forEach(x => taken.add(x));
        const html = (key === 'log' && lines.length ? `<div class="stream-log cr-lines">${lines.map(r => lineOf(r, false, false)).join('')}</div>` : '') + own.map(secHtml).join('');
        if (html) out.push({ key, label, html });
      });
      const rest = plain.filter(x => !taken.has(x));
      if (rest.length) out.push({ key: 'etc', label: '그 밖', html: rest.map(secHtml).join('') });
    } else {
      const say = s.headline || fullSay(s), html = (say ? sayHtml(say) : '') + secs.filter(x => !x.raw).map(secHtml).join('');
      if (html) out.push({ key: 'main', label: '내용', html });
    }
    const io = s.w && m && m.view && window.hydTaskDetail ? hydTaskDetail.ioHtml(m.view, s.w, m.decision) : '';
    if (io) out.push({ key: 'io', label: '받은 값 · 넘긴 값', html: io });
    const raw = raws.map((x, j) => x.raw ? rawFold(x.body.rawValue, x.title, s.key + ':raw' + j) : secHtml(x)).join('') + gapLines(gaps) + idsLine(s);
    if (raw) out.push({ key: 'raw', label: '원문', html: raw });
    return out;
  }
  const sheetHead = (title, sub) => `<header class="sheet-head"><div><h2>${e(title)}</h2>${sub ? `<p class="muted">${sub}</p>` : ''}</div>` +
    `<button type="button" class="btn" data-variant="ghost" data-size="icon" data-cr-sheet-close aria-label="닫기" data-tooltip="닫기" data-side="left">${UI.icon('x')}</button></header>`;
  function sheetHtml(s, groups, tab) {
    const g = groups.find(x => x.key === tab) || groups[0];
    const names = [...new Set(String(s.actor || '').split(' · ').filter(Boolean))].join(' · ') || LANE[s.lane] || '';
    const dur = s.t0 && s.t1 && ts(s.t1) - ts(s.t0) > 0 ? fmtMs(ts(s.t1) - ts(s.t0)) : '';
    // 머리의 시각도 단계 줄과 같은 규칙: 끝난 단계는 끝난 때, 아직 끝나지 않은 단계는 시작한 때. 그 뒤는 걸린 시간
    return { tab: g ? g.key : '', head: sheetHead(s.title, [e(names), s.t1 || s.t0 ? e(`${UI.dateTime(s.t1 || s.t0)}${s.w && s.type !== 'timer' ? s.t1 ? ' 끝' : ' 시작' : ''}`) : '', dur ? e(`${dur} ${s.lane === 'person' ? '기다림' : '걸림'}`) : ''].filter(Boolean).join(' · ')) +
        (groups.length > 1 ? UI.viewTabs(groups.map(x => [x.key, x.label]), g.key, 'data-cr-tab', { label: '단계 자세히' }) : ''),
      body: g ? g.html : '<p class="muted">이 단계가 남긴 기록이 없습니다.</p>' };
  }

  /* 실시간 줄(키트 .line): AI 가 한 일 한 가지 = 한 줄. 아이콘(끝남 체크 · 하는 중은 도구 종류 · 실패 ×) + 굵은 한 문장 + 보조 줄(어느 도구 · 물음 → 받은 것) + 오른쪽 시각.
     보조 작업(쓸 도구 불러오기 · 파일 읽기 · 명령 실행)은 줄로 세우지 않는다 — 스킬 문서 읽기와 결과 파일 작성은 그 기록 줄이 따로 온다 */
  // 스킬의 등록 이름(GET /api/skills 의 title) — 처음 한 번 읽고, 읽히면 다시 그린다. 못 읽었으면 「스킬 문서」라고만 한다(영문 이름을 내밀지 않는다)
  let SKILLS = null;
  function skillTitle(d) {
    const id = d.skill || d.name || d.skill_name || '';
    if (SKILLS === null && typeof getJ === 'function') { SKILLS = {}; getJ(API.process + '/api/skills').then(rows => { (rows || []).forEach(k => { if (k.title) SKILLS[k.skill_name] = k.title; }); redrawAll(); }).catch(() => {}); }
    const known = UI.skillLabel(d, true);
    return (SKILLS && SKILLS[id]) || (known.label !== known.raw ? known.label : '스킬 문서');
  }
  const TOOL_ICON = [[/diagnos|cause/i, 'network'], [/evaluat|rank|compar/i, 'scale'], [/submit|decision/i, 'send'], [/neo4j|cypher|graph/i, 'network'], [/sql|query|select|timeseries/i, 'database'], [/mail|notify/i, 'send']];
  const toolIcon = tool => (TOOL_ICON.find(([re]) => re.test(String(tool || ''))) || [0, 'plug'])[1];
  // 스킬 문서 읽기는 그 기록 줄(kind skill — 등록한 이름으로 적는다)이 따로 온다. 그 줄이 있으면 같은 일을 한 도구 호출 줄(Skill — 영문 폴더 이름이 보인다)을 또 세우지 않는다
  const lineRows = s => { const named = (s.rows || []).some(r => r.kind === 'skill'); return (s.rows || []).filter(r => (r.kind === 'tool' && !r.minor && !(named && r.tool === 'Skill')) || r.kind === 'skill' || r.kind === 'file' || r.kind === 'error'); };
  function lineOf(r, live, fresh) {
    const wrap = (kind, icon, text, sub, pending) => `<div class="line"${kind ? ` data-kind="${kind}"` : ''}${pending ? ' data-pending' : ''}${fresh ? ' data-new' : ''}>${UI.icon(icon)}<span class="line-text"><b>${e(text)}</b>${sub ? `<span class="line-sub" title="${e(sub)}">${e(sub)}</span>` : ''}</span><span class="line-time num">${e(hhmmss(r.t0))}</span></div>`;
    if (r.kind === 'tool' && r.tool === 'Skill' && r.status !== 'running' && r.status !== 'fail') return wrap('ok', 'check', '스킬 문서를 읽었습니다', skillTitle({ skill: String((W().parse(r.input) || {}).skill || '').split(':').pop() }));
    if (r.kind === 'tool') {
      const name = W().toolName(r.tool), sys = W().toolSystem(r.tool);
      const ask = r.inputEvent ? UI.toolAsk(r.inputEvent, true).summary : W().ask(r.tool, r.input);
      if (r.status === 'running') return live ? wrap('tool', toolIcon(r.tool), `${name} 중`, [sys, ask].filter(Boolean).join(' · '), true)
        : wrap('', toolIcon(r.tool), `${name} — 결과 기록 없음`, [sys, ask].filter(Boolean).join(' · '));
      // 받은 것 한 줄: 워커는 4,000자를 넘는 도구 결과를 잘라 보내고(output_truncated) 전체는 따로 보관한다(full_output). 잘린 미리보기를 JSON 으로 읽지 않고
      // 보관된 전체 결과로 요약한다(UI.fullToolIO — 처음 한 번 읽어 오고, 읽히면 다시 그린다). 읽어 오는 동안은 비워 둔다 — 그것은 화면의 사정이지 AI 가 한 일의 결과가 아니다
      const io = r.ioEvent ? UI.fullToolIO(r.ioEvent, 'output', true) : UI.normalizeToolOutput(r.output);
      const got = ['inline', 'text', 'complete'].includes(io.state) ? W().got(r.tool, io.value) : ['needs_full', 'loading'].includes(io.state) ? '' : io.error || '';
      const bad = r.status === 'fail', flag = ['warn', 'blocked'].includes(r.status) && r.badge ? ` — ${r.badge}` : '';
      return wrap(bad ? 'fail' : 'ok', bad ? 'x' : 'check', bad ? `${name}에 실패했습니다` : `${name}${W().josa(name, '을/를')} 마쳤습니다${flag}`, [sys, [ask, got].filter(Boolean).join(' → ')].filter(Boolean).join(' · '));
    }
    // 스킬은 등록한 이름으로(영문 폴더 이름 cooling-emergency-response 는 원문 보기에만), 결과 파일 이름(result.json)은 줄에 적지 않는다
    if (r.kind === 'skill') return wrap('ok', 'check', '스킬 문서를 읽었습니다', skillTitle(r.data));
    if (r.kind === 'file') return wrap('ok', 'check', '결과를 적었습니다', '');
    if (r.kind === 'error') return wrap('fail', 'x', r.text, '');
    return '';
  }
  /* 기계가 일하는 중인 AI 단계의 줄 아래(디자인기준 7절 ②): 방금 한 일이 한 줄씩 붙는다. 줄 하나 = 도구 호출 하나(누르면 그 호출의 요청 · 결과 원문이 펼쳐진다) · 스킬 읽기 · 결과 작성 · 오류.
     시간으로 넘기지 않는다 — 실제 사건이 올 때만 줄이 생긴다. seen: 이미 그린 줄(새 줄만 한 번 비친다). 지금 하는 일 한 줄(①)은 단계 줄의 보조 줄이 맡는다(rowParts) */
  function liveHtml(s, seen) {
    const rows = lineRows(s);
    const lines = rows.map(r => {
      const fresh = seen && !seen.has(r.key); if (seen) seen.add(r.key);
      const line = lineOf(r, true, fresh);
      if (r.kind !== 'tool' || r.status === 'running') return line;
      const io = callHtml(r, true).io;
      return io ? `<details class="line-fold" data-k="${e(s.key + ':line:' + r.key)}"><summary>${line}</summary><div class="line-io">${io}</div></details>` : line;
    }).join('');
    // 사람에게 물어 놓고 기다리는 동안은 묻는 글을 여기 또 적지 않는다 — 「내가 할 일」이 그 질문이다
    const note = s.w && s.w.draft_status === 'HUMAN_ASKED' ? null : [...(s.rows || [])].reverse().find(r => r.kind === 'note' && !r.minor && !r.notice);
    const last = rows[rows.length - 1];
    const typing = note && (!last || String(note.t0) >= String(last.t1 || last.t0)) ? `<div class="typing">${e(note.text.slice(0, NOTE_MAX_CHARS))}</div>` : '';
    return `<div class="stream-log cr-live" data-cr-live data-cr-livelog>${lines || `<div class="line">${UI.icon('circle-dashed')}<span class="line-text muted">${s.awaiting ? 'AI 에이전트가 일을 시작하면 한 일이 여기에 한 줄씩 보입니다.' : '아직 부른 도구가 없습니다. 도구를 부르면 여기에 한 줄씩 보입니다.'}</span><span></span></div>`}</div>${typing}`;
  }

  // AI 단계의 첫 화면에 놓을 것(5-2): 결론 문장 · 근거(원인 · 판단을 가른 값 · 까닭) · 비교한 조치. 모두 서버가 준 값에서만 뽑는다 — 없으면 그 줄을 그리지 않는다
  function agentFront(s, m) {
    const v = m.v || {}, w = s.w, sources = (m.inst.variable_sources || {});
    const produced = Object.entries(sources).filter(([, x]) => x && x.kind === 'workitem' && x.id === w.id).map(([k]) => k);
    const agentCount = m.steps.filter(x => x.type === 'agent').length;
    const owns = k => produced.includes(k) || (agentCount === 1 && !produced.length);
    const recorded = w.output?.decision || w.draft?.decision;
    const recordedId = w.output?.decision_id || w.draft?.decision_id || (produced.includes('decision_id') ? m.decision?.id : null);
    const d = owns('decision') ? (recorded ? UI.recordedDecision(m.decision, recorded, recordedId) : UI.asProposed(m.decision)) : null;
    // 원인 진단은 이 처리 건이 등록한 판단의 서버 진단(serverDiagnosis) — 이 단계가 판단을 냈으면 그 판단, 아니면(앞 단계의 진단) 처리 건의 판단
    const gc = owns('guide_card') || owns('cause') ? serverDiagnosis(owns('decision') ? d : m.decision) : null;
    const top = gc ? (gc.causes.find(c => c.id === gc.topCause) || gc.causes[0] || null) : null;
    const cause = owns('cause') && v.cause ? nm(v.cause) : '';
    const opts = d && (d.options || []).length ? [...d.options].sort((a, b) => (b.id === d.recommended) - (a.id === d.recommended) || (b.feasible - a.feasible) || ((a.rank || 99) - (b.rank || 99))) : [];
    const rec = opts.find(o => o.id === d.recommended) || null;
    const recName = rec ? W().text(rec.name) : '';
    const mock = rec && UI.evaluationInfo(rec, d).state === 'analysis';
    // 원인을 어느 길로 정했는가(판단 origin.cause_route — plainWords.js causeWords): 센서 진단이면 「원인은 …로 보고」, 정기 정비 · 부품 부족 같은 업무 경보면
    // 고장을 판정한 것이 아니라 「정기 정비로 막는 원인」 · 「이 부품이 고치는 원인」을 찾은 것이다 — 그 말로 쓴다. 구매 부품 경로는 원인을 정하지 않는다.
    // 이 단계가 판단을 냈는데 그 판단을 읽지 못했으면(d 없음) 어느 길인지 모르므로 원인 문장을 쓰지 않는다
    const route = d ? (d.origin && d.origin.cause_route) || null : null;
    const cw = W().causeWords(route), diagnosed = route == null || route === 'diagnosis';
    const told = cause && route !== 'purchase-part' && !(owns('decision') && !d) ? cause : '';
    const act = mock ? '모의 1순위로 계산했습니다' : '추천합니다';
    let verdict = '';
    if (rec && told) verdict = diagnosed ? `원인은 ${told}${W().josa(told, '으로/로')} 보고, 「${recName}」${W().josa(recName, '을/를')} ${act}.`
      : `${cw.found(told)}, 「${recName}」${W().josa(recName, '을/를')} ${act}.`;
    else if (rec) verdict = `조치 후보 ${opts.length}개를 비교해 「${recName}」${W().josa(recName, '을/를')} ${act}.`;
    else if (opts.length && !opts.some(o => o.feasible)) verdict = `${told && diagnosed ? `원인은 ${told}${W().josa(told, '으로/로')} 봤지만, ` : ''}조치 후보 ${opts.length}개가 모두 제외돼 추천안을 내지 못했습니다.`;
    else if (told) verdict = diagnosed ? `원인을 ${told}${W().josa(told, '으로/로')} 판단했습니다.` : `${cw.cause}${W().josa(cw.cause, '은/는')} ${told}입니다.`;
    // 다시 판단한 처리 건의 앞 바퀴: 처리 건의 값은 새 판단의 것이라, 이 단계가 낸 결과(원인 · 조치 순위)로 말한다 — 새 판단의 값을 앞 단계의 것으로 적지 않는다
    const past = (recorded && Array.isArray(recorded.order) ? recorded.order : []).find(o => o && (recorded.recommended ? o.id === recorded.recommended : o.rank === 1));
    if (!verdict && past) {
      const name = UI.names[past.id] ? nm(past.id) : W().text(past.name || ''), why = w.output && w.output.cause ? nm(w.output.cause) : '';
      if (name) verdict = `${why ? `원인은 ${why}${W().josa(why, '으로/로')} 보고, ` : ''}「${name}」${W().josa(name, '을/를')} 추천했습니다.`;
    }
    // 결론 아래 값 칸: 추천안의 예측 · 좋아지는 것 · 감수할 것을 이름과 값으로 나눠(approvalCard.js reasonFacts — 승인 판의 값 칸과 같은 부품 UI.factCells)
    // 주의(감점 · 경고 규칙의 글)는 문장이 길어 이 칸에 넣지 않고 아래 근거 줄 하나로 보인다
    const facts = rec && window.hydApprove ? hydApprove.reasonFacts(rec, d) : [];
    // 근거: 원인(고장 유형) → 원인 판정에 쓴 관측값(잰 값과 기준, 여섯 줄까지) → 판단 서비스가 그 안에 대해 한 말
    const evid = [];
    // 「관측값과 맞습니다」는 센서 진단일 때만 한다 — 업무 경보의 원인은 관측값으로 가린 것이 아니라 지식 지도의 길(정비가 막는 고장 · 부품이 고치는 원인)로 찾은 것이다
    const fmName = d && d.scenario && d.scenario.failureMode ? W().text(d.scenario.failureMode) : '';
    if (told && diagnosed && top) evid.push(['network', `지식 지도의 원인 후보 가운데 <b>${e(told)}</b>${W().josa(told, '이/가')} 관측값과 맞습니다${top && top.failureMode ? ` <span class="muted">— 고장 유형: ${e(top.failureMode)}</span>` : ''}.`]);
    else if (told && !diagnosed) evid.push(['network', `${e(cw.cause)}${W().josa(cw.cause, '은/는')} <b>${e(told)}</b>입니다${fmName && cw.failureMode ? ` <span class="muted">— ${e(cw.failureMode)}: ${e(fmName)}</span>` : ''}. 지식 지도에서 찾았고, 센서 값으로 진단한 것이 아닙니다.`]);
    // 증거의 이름(조건의 이름)과 잰 값을 잇지 않는다 — 「평균 저하 46.2 %」가 46.2 %나 떨어졌다는 말로 읽혔다(plainWords.js evidence)
    (top ? (top.evidence || []).filter(x => x && x.name && x.value != null).slice(0, 6) : []).forEach(x => { const s = W().evidence(x), judged = [s.limit ? `기준 ${s.limit}` : '', x.status || x.passed != null ? s.verdict : ''].filter(Boolean).join(', ');
      evid.push(['activity', `<b>${e(s.say)}</b>${judged ? ` — ${e(judged)}` : ''}`]); });
    if (rec) {
      const ref = rec.sopId || (((rec.steps || []).find(x => x.manual && x.manual.ref) || {}).manual || {}).ref;
      const said = window.hydApprove ? W().text(hydApprove.sentenceAbout(d.explanation, rec.name)) : '';
      if (said) evid.push(['scale', e(said)]);
      else if (opts.length > 1) {
        const head = `조치 후보 ${opts.length}개를 비교한 결과 <b>「${e(recName)}」</b>${ref ? ` <span class="muted mono">${e(ref)}</span>` : ''}의`, cost = window.hydApprove ? hydApprove.costText(rec) : '';
        if (cost) evid.push(['scale', `${head} 비교 총비용이 <b class="num">${e(cost)}</b>으로 가장 낮습니다.`]);
        else if (Number.isFinite(+rec.score)) evid.push(['scale', `${head} 점수가 <b class="num">${e(W().num(+rec.score).replace(/^-/, '−'))}점</b>으로 가장 높습니다${+rec.score < 0 ? ' (감점을 뺀 점수라 음수일 수 있습니다)' : ''}.`]);
      }
      if (window.hydApprove) hydApprove.cautions(rec).slice(0, 2).forEach(t => evid.push(['triangle-alert', `<b>주의</b> ${e(W().text(t))}`]));
    }
    return { verdict, facts, evid, opts, rec, d, mock };
  }
  /* 후보 비교 표(키트 .opts): 순위 · 조치 후보(둘째 줄부터 까닭 — 승인 판의 표와 같은 줄 approvalCard.js whyLines) · 종류 · 점수(구매 안은 비교 총비용) · 승인 역할.
     그 아래 접기는 점수 구성: 항목마다의 점수를 세로로 맞춘 표(구매 안은 비용으로 가르므로 없다) */
  function optsTable(d) {
    const A = AP(), all = d.options || [], rec = all.find(o => o.id === d.recommended) || null, byCost = all.some(o => A.costOf(o) != null);
    const opts = [...all].sort((a, b) => (b.id === d.recommended) - (a.id === d.recommended) || (b.feasible - a.feasible) || ((a.rank || 99) - (b.rank || 99)));
    const table = UI.optionsTable(opts.map((o, i) => ({ rank: o.feasible ? o.rank || i + 1 : '–', name: W().text(o.name), code: o.sopId, kind: A.kindText(o), noteHtml: A.whyLines(o, d), pick: !!(rec && o.id === rec.id), out: !o.feasible,
      score: o.feasible && !byCost && +o.score > 0 ? +o.score : null, scoreHtml: !o.feasible ? '제외' : byCost ? e(A.costText(o)) : A.minus(o.score), role: o.approver && o.approver.name })), { scoreLabel: byCost ? '비교 총비용' : undefined });
    const keys = byCost ? [] : ['bsc', 'forecast', 'delivery', 'quality', 'precedent', 'warn', 'penalty'].filter(k => opts.some(o => Number.isFinite(o.scoreParts?.[k]) && o.scoreParts[k] !== 0));
    const sign = x => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(x).toFixed(2)}`, rows = opts.filter(o => o.feasible && o.scoreParts);
    return table + (keys.length && rows.length ? UI.fold('점수 구성', `<div class="table-container"><table class="table cr-table"><thead><tr><th>조치 후보</th>${keys.map(k => `<th class="num">${e(UI.t('score.' + k))}</th>`).join('')}<th class="num">점수</th></tr></thead><tbody>${
      rows.map(o => `<tr${rec && o.id === rec.id ? ' data-pick' : ''}><td><b>${e(W().text(o.name))}</b></td>${keys.map(k => `<td class="num">${Number.isFinite(o.scoreParts[k]) ? sign(o.scoreParts[k]) : '–'}</td>`).join('')}<td class="num"><b>${Number.isFinite(+o.score) ? Number(o.score).toFixed(2) : '–'}</b></td></tr>`).join('')}</tbody></table></div>`) : '');
  }
  // 이 실행의 알림 줄(같은 말은 한 번): 결론 바로 아래, 읽히는 크기의 한 문단씩
  // kinds 를 주면 그 종류의 문장만(알림 한 줄이 문장 여럿이면 parts 의 종류로, 아니면 그 줄의 종류로 가른다)
  const noticeTexts = (rows, kinds) => [...new Set((rows || []).filter(r => r.kind === 'note' && r.notice && r.text).flatMap(r =>
    !kinds ? r.parts ? r.parts.map(p => p.text) : [r.text] : r.parts ? r.parts.filter(p => kinds.includes(p.kind)).map(p => p.text) : kinds.includes(r.noticeKind) ? [r.text] : []))];
  const noticeHtml = rows => { const xs = noticeTexts(rows); return xs.length ? `<div class="cr-notices">${xs.map(t => `<p class="cr-notice">${UI.icon('info')}<span>${e(t)}</span></p>`).join('')}</div>` : ''; };
  /* 한 단계의 줄: 점의 상태 · 머리(이름 · 알약 · 시각) · 보조 줄(누가 · 결론 한 마디) · 줄 아래(기계가 일하는 중일 때만 흘러나오는 줄).
     점: 끝남 done · 지금 now(기계가 실제로 일하는 중이면 busy — 맥박) · 내가 할 일 mine(멈춘 모양) · 실패 fail · 남음 todo. 알약은 그 상태일 때만(실패 · 기준 밖 · 멈춤 · 보류) —
     내가 할 단계에는 알약을 달지 않는다: 보조 줄이 「위의 「내가 할 일」에서 …」로 말하고, 같은 말이 처리 건 머리 · 카드 · 목록에 이미 있다 */
  function rowParts(s, m, mine, seen, stuck) {
    const failed = ['fail', 'stop', 'bad'].includes(s.state);
    const myTurn = !!(mine && s.w && mine.has(s.w.id)) && !failed;
    // 서버가 멈췄다고 알린 단계(처리 건의 attention)는 작업 행이 「보류」여도 멈춤이다 — 판단을 미룬 것(deferred)만 보류로 둔다
    const halt = s.w && stuck ? stuck.get(s.w.id) : null, halted = halt && halt.kind !== 'deferred';
    const state = myTurn ? 'mine' : halted ? 'fail' : PIN[s.state] || 'todo';
    const busy = s.state === 'run' && s.lane !== 'person' && !myTurn && !halted && !(s.w && s.w.retry);
    const hold = s.state === 'wait' && s.w && s.w.status === 'PENDING';
    const pill = myTurn ? '' : halted && s.state !== 'fail' ? UI.chipText('멈춤', 'danger') : s.badge === false ? '' : s.badge ? UI.chipText(...s.badge) : s.state === 'bad' ? UI.chipText('기준 밖', 'danger') : s.state === 'fail' ? UI.chipText('실패', 'danger')
      : s.state === 'stop' ? UI.chipText('멈춤', 'danger') : s.state === 'cancel' ? UI.chipText('취소', 'neutral') : hold ? UI.chipText('보류', 'warning') : '';
    const names = [...new Set(String(s.actor || '').split(' · ').filter(Boolean))];
    const who = (names.length ? names : [LANE[s.lane]]).join(' · ') + (s.gen ? ` · ${s.gen + 1}${UI.t('inst.gen')}` : '');
    let say;
    // 멈춘 단계의 까닭은 처리 건 맨 위 「멈춤」 알림이 한 번 크게 말한다(instances.js topCardHtml — 서버 attention 의 그 단계 까닭). 이 줄은 무슨 멈춤인지만 말하고 그 알림을 가리킨다 — 같은 문장을 또 적지 않는다
    // 일은 끝냈는데 엔진이 아직 다음 단계로 넘기지 않은 순간(2~3초): 흘러나온 줄을 그대로 두고 그 사실을 말한다 — 줄이 사라졌다가 결론으로 바뀌어 보였다
    const handing = s.type === 'agent' && !s.live && s.state === 'run' && !s.t1;
    if (halt) say = `${halt.label}. 까닭은 맨 위 알림에 있습니다`;
    else if (s.w && s.w.draft_status === 'HUMAN_ASKED' && s.live) say = '답을 기다리는 중입니다. 위의 「내가 할 일」에서 답하면 이어서 일합니다';
    else if (handing) say = '결과를 냈습니다 — 다음 단계로 넘기는 중';
    else if (s.type === 'agent' && s.live && !failed) say = s.awaiting ? '일을 받기를 기다리는 중' : s.now || '일하는 중';      // ① 지금 하는 일 한 줄: 부르는 도구 이름과 물음
    else if (s.type === 'agent' && s.state === 'cancel') say = s.sentence;
    else if (s.type === 'agent') {
      const f = agentFront(s, m), err = [...(s.rows || [])].reverse().find(r => r.kind === 'error'), stopped = ['fail', 'stop'].includes(s.state);
      say = f.verdict || (stopped && err ? err.text : stopped ? '결론을 내지 못하고 끝났습니다.' : s.sentence || '');
    } else say = UI.leadRest(waitsMe(s) ? s.now : (s.state === 'stop' ? headOf(s) : '') + (s.sentence || ''), 110)[0];
    const waiting = (s.live || busy) && !s.t1 && !failed;
    // 오른쪽 끝 시각은 한 규칙이다: 끝난 단계는 끝난 때(작업 행의 끝 시각 t1), 아직 끝나지 않은 단계는 시작한 때부터의 경과(기계가 일하는 중) 또는 시작 시각.
    // 끝난 줄에 시작 시각을 적으면 문장이 말하는 일(승인 · 판정)이 그 시각에 일어난 것으로 읽힌다 — 승인을 기다린 시간만큼 어긋났다. 시작 시각은 title 에 남긴다
    const ended = !!s.t1 && !waiting;
    const time = !s.t0 ? '' : waiting ? `<time class="step-time num" title="${e(UI.dateTime(s.t0))} 시작" data-since="${e(s.t0)}">${e(fmtMs(Date.now() - ts(s.t0)))}</time>`
      : ended ? `<time class="step-time num" data-ended title="${e(UI.dateTime(s.t0))} 시작 · ${e(UI.dateTime(s.t1))} 끝">${e(hhmmss(s.t1))}</time>`
      : `<time class="step-time num" title="${e(UI.dateTime(s.t0))} 시작">${e(hhmmss(s.t0))}</time>`;
    // 보조 줄 「누가 · 결론 한 마디」: 문장이 이미 그 이름으로 시작하면(「담당자(운전원)가 …」 · 「설비 제어에 …」) 이름을 앞에 또 적지 않는다
    const told = say && names.some(n => say.startsWith(n));
    const row = `<span class="step-head"><span class="step-title">${e(s.title)}</span>${pill}${time}</span><span class="step-sub">${told ? '' : e(who)}${say ? `${told ? '' : ' · '}${e(say)}` : ''}</span>`;
    const body = s.type === 'agent' && (s.live || handing) && !failed ? liveHtml(s, seen) : s.liveBox || '';
    return { state, busy, row, body };
  }
  // 「기록에 없는 것」을 그 단계의 접기 안으로 보낸다: 종류별로 그 말이 가리키는 단계(없으면 마지막 단계)
  function gapsByStep(m) {
    const uniq = [...new Map(m.gaps.map(g => [g.key, g])).values()].sort((a, b) => (b.strong ? 1 : 0) - (a.strong ? 1 : 0));
    const steps = m.steps, last = t => [...steps].reverse().find(t);
    const home = g => {
      const k = g.key;
      if (k.startsWith('noev:')) return k.slice(5);
      if (k === 'button' || k === 'link') return 'start';
      if (['cut', 'blocked', 'agents', 'skill', 'think', 'dec', 'prov'].includes(k)) return (last(s => s.type === 'agent') || {}).key;
      if (k === 'people' || k === 'who') return (last(s => s.type === 'approve') || last(s => s.lane === 'person' && s.type !== 'start') || {}).key;
      if (k === 'mail') return (last(s => s.type === 'system' && /메일/.test(s.sentence || '')) || {}).key;
      if (k === 'reobs') return (last(s => s.type === 'check') || {}).key;
      if (k === 'inc') return (last(s => s.w && /^incident:/.test(s.w.tool || '')) || {}).key;
      return null;
    };
    const out = new Map();
    uniq.forEach(g => { const key = (steps.find(s => s.key === home(g)) || steps[steps.length - 1] || {}).key; if (!key) return; if (!out.has(key)) out.set(key, []); out.get(key).push(g); });
    return out;
  }

  /* ================================================================ 컨트롤러: mount(host, opts) → { update(view), ingest(event), openSheet(key, tab) }
     opts.mine()  — 지금 내가 처리할 작업 id 묶음(그 단계의 점과 알약이 「내가 할 일」 모양이 된다)
     opts.planned(activityId) — 아직 시작하지 않은 단계의 옆 판에 넣을 것({ title, sub, html }) · 없으면 그 줄은 눌리지 않는다
     opts.onDraw(model, host) — 그린 뒤 부른다. 단계마다 [data-step-slot] 칸이 있고 그 안은 부른 쪽이 채운다(멈춘 단계의 복구 단추 등) — 다시 그려도 그 칸은 건드리지 않는다
     옆 판(dialog.sheet)은 문서 몸에 하나 붙인다 — 목록이 가려진 때(흐름 그림 보기)에도 그림의 상자를 눌러 열 수 있게 */
  // 같은 목록은 처리 기록 여럿이 같이 쓴다(1분 보관). 실패는 던져서 처리 기록이 "기록에 없는 것"에 사유를 보인다
  const SHARED = {};
  async function sharedList(key) {
    const c = SHARED[key] || (SHARED[key] = { at: 0, rows: null });
    if (c.rows && Date.now() - c.at < SHARED_TTL_MS) return c.rows;
    c.rows = await getJ(API.process + SHARED_LISTS[key]); c.at = Date.now();
    return c.rows;
  }
  const mounted = new Set();
  function mount(host, opts = {}) {
    const C = { host, opts, view: null, live: new Map(), older: new Map(), ext: {}, raf: 0, fetching: false, pid: null, sheetKey: null };
    host.classList.add('cr');
    host.innerHTML = '<div data-cr-older></div><p class="cr-gapline" data-cr-names hidden role="status">이름 목록을 읽지 못해 일부 사람 · AI 에이전트의 이름이 보이지 않습니다. 다시 읽는 중입니다.</p><div class="steps" data-cr-steps role="list"></div>';
    const sheet = document.createElement('dialog');
    sheet.className = 'sheet'; sheet.dataset.wide = ''; sheet.dataset.crSheetBox = ''; sheet.setAttribute('aria-label', '단계 자세히');
    sheet.innerHTML = '<div data-cr-sheet-head></div><div class="sheet-body cr-detail" data-cr-sheet-body></div>';
    document.body.appendChild(sheet);
    C.sheet = sheet;
    const closeSheet = () => { C.sheetKey = null; if (sheet.open) sheet.close(); };
    sheet.addEventListener('close', () => { C.sheetKey = null; });
    // 옆 판: 열려 있는 동안 그 단계가 다시 그려지면 따라 그린다(고른 보기 · 펼친 원문 · 스크롤 자리는 지킨다). 그 단계가 사라지면 닫는다
    function drawSheet(force) {
      if (!C.sheetKey || !C.model) return;
      let h;
      if (C.sheetKey.startsWith('act:')) {
        const p = opts.planned ? opts.planned(C.sheetKey.slice(4)) : null;
        if (!p) { closeSheet(); return; }
        h = { tab: '', head: sheetHead(p.title, e(p.sub || '')), body: p.html };
      } else {
        const s = C.model.steps.find(x => x.key === C.sheetKey);
        const groups = s ? detailGroups(s, gapsByStep(C.model).get(s.key) || [], C.model) : [];
        if (!s || !groups.length) { closeSheet(); return; }
        h = sheetHtml(s, groups, C.sheetTab);
      }
      const headBox = sheet.querySelector('[data-cr-sheet-head]'), body = sheet.querySelector('[data-cr-sheet-body]');
      C.sheetTab = h.tab;
      if (headBox._html !== h.head) { headBox.innerHTML = h.head; headBox._html = h.head; }
      if (force || body._html !== h.body) {
        if (body.contains(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) return;
        const openK = new Set([...body.querySelectorAll('details[data-k][open]')].map(d => d.dataset.k)), top = force ? 0 : body.scrollTop, minorOn = !!body.querySelector('[data-cr-minor]:checked');
        body.innerHTML = h.body; body._html = h.body;
        body.querySelectorAll('details[data-k]').forEach(d => { if (openK.has(d.dataset.k)) d.open = true; });
        if (minorOn) { const c = body.querySelector('[data-cr-minor]'); if (c) { c.checked = true; c.closest('.cr-sec-body')?.setAttribute('data-show-minor', ''); } }
        body.scrollTop = top;
      }
      if (!sheet.open) sheet.showModal();
    }
    C.openSheet = (key, tab) => { C.sheetKey = key; C.sheetTab = tab || ''; drawSheet(true); };
    C.seen = new Map();                                    // 단계마다 이미 그린 실시간 줄(새 줄만 한 번 비친다)
    const onClick = ev => {
      if (ev.target.closest('[data-cr-older-btn]')) { loadOlder(); return; }
      const t = ev.target.closest('[data-cr-tab]'); if (t) { C.sheetTab = t.dataset.crTab; drawSheet(true); return; }
      if (ev.target === sheet || ev.target.closest('[data-cr-sheet-close]')) { closeSheet(); return; }      // 바깥(어두운 곳)을 누르거나 닫기
      const o = ev.target.closest('[data-cr-sheet]'); if (o) C.openSheet(o.dataset.crSheet);
    };
    host.addEventListener('click', onClick); sheet.addEventListener('click', onClick);
    const onChange = ev => { if (ev.target.matches('[data-cr-minor]')) ev.target.closest('.cr-sec-body, .fold-body')?.toggleAttribute('data-show-minor', ev.target.checked); };
    host.addEventListener('change', onChange); sheet.addEventListener('change', onChange);
    C.update = view => {
      if (!view || !view.instance) return;
      if (C.pid !== view.instance.proc_inst_id) { C.pid = view.instance.proc_inst_id; C.live.clear(); C.older.clear(); C.ext = {}; C.model = null; C.olderBefore = undefined; C.olderCount = 0; C.olderErr = null; C.seen.clear(); closeSheet(); host.querySelector('[data-cr-steps]').innerHTML = ''; }
      C.view = view; fetchExt(); schedule();
    };
    C.ingest = ev => {
      if (!ev || !ev.id || C.live.has(ev.id) || !C.pid || (ev.proc_inst_id && ev.proc_inst_id !== C.pid)) return;
      C.live.set(ev.id, ev); if (C.live.size > LIVE_MAX_ROWS) C.live.delete(C.live.keys().next().value);
      schedule();
    };
    // A161-G4: 처리 건 화면은 최신 기록 한 창만 준다 — 더 오래된 기록은 /api/events?before=… 로 한 쪽씩
    async function loadOlder() {
      const pg = C.view && C.view.events_page; if (!pg || C.olderBusy) return;
      const before = C.olderBefore !== undefined ? C.olderBefore : pg.before;
      if (!before) return;
      C.olderBusy = true; drawOlder();
      try {
        const r = await getJ(`${API.process}/api/events?proc_inst_id=${encodeURIComponent(C.pid)}&before=${encodeURIComponent(before)}&limit=${OLDER_PAGE_ROWS}&page=true`);
        const rows = Array.isArray(r) ? r : r.events || [];
        // 앞쪽 기록은 실시간 줄(상한 LIVE_MAX_ROWS — 먼저 넣은 것부터 버림)과 따로 둔다: 사람이 더 보기로 받은 줄이 상한에 밀려 빠지지 않게(W1-30)
        rows.forEach(x => { if (x && x.id && !C.live.has(x.id)) C.older.set(x.id, x); });
        C.olderCount = (C.olderCount || 0) + rows.length;
        C.olderBefore = Array.isArray(r) ? null : (r.has_more ? r.before : null);
        if (!C.olderBefore) C.ext.olderDone = true;
        C.olderErr = null;
      } catch (err) { C.olderErr = err.message; }
      finally { C.olderBusy = false; draw(true); }
    }
    function drawOlder() {
      const box = host.querySelector('[data-cr-older]'); const pg = C.view && C.view.events_page;
      const more = pg && pg.has_more && !C.ext.olderDone;
      box.innerHTML = more ? `<div class="cr-older"><button type="button" class="btn" data-variant="outline" data-size="sm" data-cr-older-btn ${C.olderBusy ? 'disabled' : ''}>${C.olderBusy ? '받는 중…' : '이전 기록 더 보기'}</button><span class="muted">최근 ${e(W().num(pg.limit || 0))}줄${C.olderCount ? ` + 이전 ${e(W().num(C.olderCount))}줄` : ''}을 보고 있습니다. 앞쪽 기록이 더 있습니다.</span>${C.olderErr ? `<span class="muted" data-tone="danger">${e(C.olderErr)}</span>` : ''}</div>`
        : C.olderCount ? `<p class="muted cr-older">이전 기록 ${e(W().num(C.olderCount))}줄을 더 받아 처음부터 모두 보고 있습니다.</p>` : '';
    }
    async function fetchExt() {
      if (C.fetching || !C.view) return;
      const inst = C.view.instance, v = vars(inst), running = inst.status === 'RUNNING', now = Date.now();
      const stale = key => now - (C.ext[key + 'At'] || 0) > EXT_REFRESH_MS;
      // 다시 읽기: 번호가 바뀜 · 진행 중이면 주기마다 · 방금 끝남 · 지난번에 실패(주기마다 다시 시도)
      const due = (key, id) => id && (C.ext[key + 'Id'] !== id || (running && stale(key)) || (!running && C.ext[key + 'Running']) || (C.ext[key] && C.ext[key].error && stale(key)));
      const jobs = [];
      if (due('decision', v.decision_id)) jobs.push(['decision', v.decision_id, `/api/decisions/${encodeURIComponent(v.decision_id)}`]);
      if (due('incident', v.incident)) jobs.push(['incident', v.incident, `/api/incidents/${encodeURIComponent(v.incident)}`]);
      Object.keys(SHARED_LISTS).forEach(key => { if (!C.ext[key] || (C.ext[key + 'Err'] && stale(key))) jobs.push([key]); });
      if (!jobs.length) return;
      C.fetching = true;
      try {
        await Promise.all(jobs.map(async ([key, id, url]) => {
          if (SHARED_LISTS[key]) {
            C.ext[key + 'At'] = Date.now();
            try { C.ext[key] = await sharedList(key); C.ext[key + 'Err'] = null; } catch (err) { C.ext[key] = C.ext[key] || []; C.ext[key + 'Err'] = err.message; }
            return;
          }
          C.ext[key + 'Id'] = id; C.ext[key + 'At'] = Date.now(); C.ext[key + 'Running'] = running;
          try { C.ext[key] = await getJ(API.process + url); } catch (err) { C.ext[key] = { error: err.message }; }
        }));
      } finally { C.fetching = false; schedule(); }
    }
    function schedule() { if (C.raf) return; C.raf = requestAnimationFrame(() => { C.raf = 0; draw(); }); }
    function draw(force) {
      if (!C.view) return;
      const box = host.querySelector('[data-cr-steps]');
      let m;
      try { m = C.model = build(C.view, C.ext, [...C.older.values(), ...C.live.values()]); }
      catch (err) {
        console.error('진행 상황 그리기 실패', C.view?.instance?.proc_inst_id, err);   // 좌표(처리 건 · 줄)는 개발자 도구에
        box.innerHTML = `<div class="alert" data-variant="destructive">${UI.icon('circle-alert')}<h2>진행 상황을 그리지 못했습니다</h2><section>화면 프로그램 오류입니다. 화면을 새로 고쳐도 같으면 아래 오류 원문과 함께 시스템 관리자에게 알리세요.${UI.raw(err.stack || err.message, { title: '오류 원문' })}</section></div>`;
        return;
      }
      drawOlder();
      host.querySelector('[data-cr-names]').hidden = !m.namesUnread;
      // 아직 울리지 않은 기한 타이머는 일어난 일이 아니다 — 단계 줄로 그리지 않는다(기한은 「내가 할 일」 카드와 「자세한 기록」의 단계 표에 있다)
      const shown = m.steps.filter(s => !(s.type === 'timer' && s.w && s.w.status !== 'DONE'));
      const mine = opts.mine ? opts.mine() : null;
      // 남은 단계: 정해진 데까지만 이름만 선 남음 줄(흐름 그림의 남은 상자와 같은 차례) — 갈림 뒤의 길은 흐름 그림이 보인다
      const path = m.running && window.hydFlow ? hydFlow.pathModel(C.view.definition || {}, C.view.workitems, m.inst) : null;
      const rest = path ? path.nodes.filter(n => n.state === 'todo') : [];
      const want = shown.map(s => s.key).concat(rest.map(n => 'todo:' + n.id));
      [...box.children].forEach(li => { if (!want.includes(li.dataset.key)) li.remove(); });
      // 줄 하나: 점 · 누르는 줄(머리 + 보조 줄 — 옆 판을 연다. open 이 없으면 눌리지 않는 글) · 줄 아래(흘러나오는 줄 · 접기) · 부른 쪽이 채우는 칸
      const place = (key, i, parts) => {
        let li = [...box.children].find(x => x.dataset.key === key);
        if (!li) {
          li = document.createElement('div'); li.dataset.key = key; li.setAttribute('role', 'listitem');
          li.className = 'step fade-in';
          li.innerHTML = '<span class="step-mark"></span><div class="step-main"><div data-step-row></div><div class="step-body" data-step-body></div><div class="step-slot" data-step-slot></div></div>';
        }
        li.dataset.state = parts.state;
        li.toggleAttribute('data-busy', !!parts.busy);
        const mark = li.querySelector('.step-mark'), icon = MARK[parts.state] || '';
        if (mark._icon !== icon) { mark.innerHTML = icon ? UI.icon(icon) : ''; mark._icon = icon; }
        const rowBox = li.querySelector('[data-step-row]');
        const rowHtml = parts.open ? `<button type="button" class="step-row" data-cr-sheet="${e(parts.open)}" aria-haspopup="dialog">${parts.row}</button>` : `<div class="step-row">${parts.row}</div>`;
        // 걸린 시간은 1초마다 그 글자만 바뀐다(trace.js 의 [data-since] 시계) — 그 글자가 달라졌다고 줄을 다시 그리지 않는다
        const rowKey = rowHtml.replace(/(data-since="[^"]*">)[^<]*/g, '$1');
        if (rowBox._key !== rowKey) { const had = rowBox.contains(document.activeElement); rowBox.innerHTML = rowHtml; rowBox._key = rowKey; if (had) rowBox.firstElementChild.focus({ preventScroll: true }); }
        const main = li.querySelector('[data-step-body]'), html = parts.body || '';
        if (force || main._html !== html) {
          // 펼친 접기 · 원문 칸의 스크롤 자리를 지킨다. 그 안에서 글을 쓰는 중이면 바꾸지 않는다(다음 그리기에서 반영)
          if (main.contains(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) { schedule(); }
          else {
            const openK = new Set([...main.querySelectorAll('details[data-k][open]')].map(d => d.dataset.k));
            const scroll = new Map([...main.querySelectorAll('details[data-k][open] pre')].map((p, j) => [j, p.scrollTop]));
            const log = main.querySelector('[data-cr-livelog]'), follow = !log || log.scrollTop + log.clientHeight >= log.scrollHeight - 8;      // 맨 아래를 보고 있을 때만 새 줄을 따라간다
            const logTop = log ? log.scrollTop : 0;
            main.innerHTML = html; main._html = html;
            const next = main.querySelector('[data-cr-livelog]'); if (next) next.scrollTop = follow ? next.scrollHeight : logTop;
            main.querySelectorAll('details[data-k]').forEach(d => { if (openK.has(d.dataset.k)) d.open = true; });
            [...main.querySelectorAll('details[data-k][open] pre')].forEach((p, j) => { if (scroll.get(j)) p.scrollTop = scroll.get(j); });
          }
        }
        if (box.children[i] !== li) box.insertBefore(li, box.children[i] || null);
        return li;
      };
      const gaps = gapsByStep(m);
      const stuck = new Map((C.view.attention?.steps || []).filter(x => x.workitem && x.reason).map(x => [x.workitem, { label: x.label || '멈춤', kind: x.kind }]));
      shown.forEach((s, i) => {
        if (!C.seen.has(s.key)) C.seen.set(s.key, new Set());
        const parts = rowParts(s, m, mine, C.seen.get(s.key), stuck);
        const li = place(s.key, i, { ...parts, open: detailGroups(s, gaps.get(s.key) || [], m).length ? s.key : '' });
        li.dataset.lane = s.lane;
        if (s.live) li.dataset.live = ''; else delete li.dataset.live;
        if (s.w) li.dataset.step = s.w.id; else delete li.dataset.step;
      });
      let at = shown.length;
      const roleOf = n => n.who === 'agent' ? LANE.agent : n.who === 'human' ? (n.role || LANE.person) : LANE.system;
      rest.forEach(n => place('todo:' + n.id, at++, { state: 'todo', row: `<span class="step-head"><span class="step-title">${e(UI.flowName(n.name))}</span></span><span class="step-sub">${e(roleOf(n))}</span>`,
        open: opts.planned ? 'act:' + n.id : '' }));
      tickWatch();
      drawSheet();
      if (opts.onDraw) opts.onDraw(m, host);
    }
    C.draw = draw;
    mounted.add(C);
    return C;
  }
  // SSE 버스: 이벤트를 붙어 있는 처리 기록마다(각자 처리 건으로 거름)
  function onEvent(ev) { mounted.forEach(C => { if (!C.host.isConnected && !C.keep) { mounted.delete(C); return; } C.ingest(ev); }); }
  function wireBus() { if (window.hydStream && hydStream.subscribe) hydStream.subscribe(onEvent); else setTimeout(wireBus, 500); }
  wireBus();
  window.addEventListener('hyd-tool-payload',redrawAll);

  window.hydRecord = { mount, plainLog, build, rowsOf, lineOf, noticeTexts, mounted, agentFront, rowParts, detailGroups };
})();
