/* Shared presentation helpers. API identifiers stay unchanged — only on-screen wording lives here.
   A122 (workspace/개발/문서/UIUX_PLAN.md §4 용어 · §5 상태): every user-facing phrase comes from UI.terms,
   every status chip from UI.chip(), every form field from UI.field(). Change the wording here and all screens follow. */
// 포털 전체의 HTML 이스케이프 하나(이 파일이 가장 먼저 실린다 — 다른 화면은 사본을 두지 않는다)
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const UI = {
  toolCallKey(event) {
    return JSON.stringify([event.proc_inst_id ?? null,event.todo_id ?? null,event.job_id ?? null,event.data?.tool_use_id || event.id]);
  },
  evaluationInfo(record, parent) {
    const owns = value => value && typeof value === 'object' && ['evaluation_mode','execution_checked'].some(k => Object.prototype.hasOwnProperty.call(value,k));
    const source = owns(record) ? record : owns(parent) ? parent : {};
    const mode=source.evaluation_mode, checked=source.execution_checked;
    const parentConflict=owns(record) && owns(parent) && (parent.evaluation_mode!==mode || parent.execution_checked!==checked);
    const state=parentConflict ? 'unknown' : mode==='execution' && checked===true ? 'execution' : mode==='rule_analysis' && checked===false ? 'analysis' : mode==='structural' && checked===false ? 'structural' : 'unknown';
    return {state, recorded:owns(source), raw:{evaluation_mode:mode,execution_checked:checked,pattern:source.pattern,execution_notice:source.execution_notice,...(parentConflict ? {parent:{evaluation_mode:parent.evaluation_mode,execution_checked:parent.execution_checked}} : {})}};
  },
  executionBlocked(record, parent) {
    const info=this.evaluationInfo(record,parent);
    // Historical records retain the server's approval compatibility checks.
    return info.recorded && info.state!=='execution';
  },
  evaluationRawHtml(record, parent) {
    const info=this.evaluationInfo(record,parent);
    if(info.state==='execution') return '';
    return this.raw(info.raw, { title: '평가 범위 원문' }).replace('<details','<details data-evaluation-raw');
  },
  evaluationHtml(record, parent, opt = {}) {
    const info=this.evaluationInfo(record,parent);
    if(info.state==='execution') return '';
    // 실행 조건을 검사하지 않은 결과(규칙 비교 · 구조 검사 · 검사 기록이 어긋난 것)는 한 문장으로 말한다. 평가 범위 기록이 아예 없는 옛 기록은 승인이 막히지 않으므로(executionBlocked) 「실행하지 않습니다」라고 하지 않는다
    const text=info.state==='unknown' && !info.recorded ? this.t('eval.noRecord') : this.t('eval.calcOnly');
    return `<div class="muted" role="status" data-evaluation-notice><p>${esc(text)}</p>${opt.raw===false ? '' : this.evaluationRawHtml(record,parent)}</div>`;
  },
  skillLabel(k, historical = false) {
    const raw = k.name || k.skill_name || k.skill || '';
    if (k.title && k.title !== raw && /[가-힣]/.test(k.title)) return {label:k.title, note:'', raw};
    if (k.description && /[가-힣]/.test(k.description)) return {label:k.description, note:historical ? '당시 설명' : '등록 설명', raw};
    return {label:raw || '이름 없는 스킬', note:'', raw};   // 한국어 이름 · 설명이 없으면 등록된 스킬 이름 그대로
  },
  // 문서 등록 검토 화면용: 이번에 뽑은 규칙 글(annotation)이 먼저다 — 사람이 원문과 견주는 것은 그 글이다. 이미 넣은 규칙을 보이는 화면은 ruleText(사전 먼저)
  ruleLabel(r) { return this.idText(r.annotation || this.names[r.rule || r.id] || '규칙 이름 없음'); },
  toolKey(t) {
    const raw=String(t || ''); if(raw==='shell')return 'Bash';
    const alias=/^([^/\s]+)\/([^/\s]+)$/.exec(raw);
    return alias ? `mcp__${alias[1]}__${alias[2]}` : raw;
  },
  // _provided_skills omits written on a verified file; Codex adds prompt
  // delivery after checking registered bytes/hash. Missing metadata is unknown.
  skillDelivery(k) {
    if (k.written === false) return {kind:'failed', label:'스킬을 전달하지 못함', tone:'danger'};
    if (k.delivery === 'prompt') return {kind:'prompt', label:'프롬프트로 본문 전달', tone:'neutral'};
    if ((k.delivery == null || k.delivery === 'file') && (k.written === true || (k.path && k.sha256))) return {kind:'file', label:'파일 전달', tone:'neutral'};
    return {kind:'unknown', label:'전달 상태 기록 없음', tone:'warning'};
  },
  skillDeliverySummary(entries) {
    const counts = {file:0,prompt:0,failed:0,unknown:0};
    entries.forEach(k => counts[this.skillDelivery(k).kind]++);
    return [['file','파일 전달'],['prompt','프롬프트로 본문 전달'],['failed','전달 실패'],['unknown','전달 상태 기록 없음']]
      .filter(([k])=>counts[k]).map(([k,n])=>`${n} ${counts[k]}개`).join(' · ') || '전달한 스킬 없음';
  },
  /* ---------- 명칭표 (UIUX_PLAN §4) — 화면 문구만. 코드·API·DB 이름은 그대로다. ---------- */
  terms: {
    // 메뉴 · 헤더
    // 화면 이름 nav.<화면>: 메뉴 줄 · 위 막대 · 화면 찾기에 보이는 이름이자 화면 제목(h1)이다 — 한 곳에서 정해 서로 어긋나지 않게 한다. 메뉴 이름은 nav.menu.<메뉴>(index.html 의 주 메뉴 표)
    'nav.main': '홈', 'nav.home': '시스템 구성', 'nav.scenario': '결함 시뮬레이션', 'nav.incidents': '설비 회로', 'nav.trends': '실시간 모니터링',
    'nav.ontology': '지식 지도', 'nav.skills': '조치 방법', 'nav.decision': '규칙 판단', 'nav.process': '업무 시스템 기록', 'nav.instances': '처리 건',
    'nav.knowledge': '문서 등록', 'nav.admin': '관리', 'nav.mcp': '도구 연결',
    'header.services': '서비스', 'header.noResponse': '응답 없음', 'header.connected': '연결됨', 'header.connecting': '연결 중', 'header.waiting': '실시간 연결됨',
    // 공통 단위
    'case': '사건', 'step': '단계', 'agent': 'AI 에이전트', 'system': '시스템',
    'candidate': '조치 후보', 'decision': '결정', 'decisions': '판단 결과', 'method': '조치 방법', 'select': '조치 선택', 'escalate': '책임자 확인',
    'workOrder': '정비 요청', 'command': '설비에 명령', 'control': '설비 제어', 'ack': '설비 응답',
    'alert': '설비 경보', 'closed': '종결', 'done': '완료', 'knowledge': '지식', 'kpi': '성과 지표',
    // 버튼
    'btn.approve': '승인', 'btn.reject': '반려', 'btn.submit': '제출', 'btn.answer': '답변', 'btn.askClose': '답하지 않고 닫기', 'btn.rework': '다시 수행', 'btn.confirm': '확인',
    'btn.preview': '예측 다시 보기', 'btn.effects': '영향 보기', 'btn.reassess': '다시 평가', 'btn.save': '저장', 'btn.cancel': '취소', 'btn.more': '더 보기',
    'btn.retry': '같은 내용 다시 전달', 'btn.closeTask': '단계 닫기', 'btn.cancelTask': '실행 취소',
    // 폼 라벨
    'form.reason': '사유', 'form.note': '메모', 'form.answer': '답변', 'form.fan': '팬 속도', 'form.load': '펌프 부하', 'form.pump': '운전 펌프',
    'form.hint.preview': '조치값을 바꿨으면 예측을 다시 본 뒤 결정합니다',
    'form.deadline': '기한',
    'form.err.required': '필수 항목을 입력하세요', 'form.err.reason': '사유를 입력하세요', 'form.err.byRole': '담당자 정보나 승인 기록의 역할을 읽지 못해 보낼 수 없습니다. 화면을 새로 고친 뒤 다시 해 주세요.',
    // 카드 칩
    'chip.recommended': '추천', 'chip.chosen': '결정', 'chip.excluded': '제외', 'chip.control': '설비 제어', 'chip.workOrder': '정비 요청',
    'card.score': '점수', 'card.approver': '승인 역할', 'card.precedent': '과거 같은 선택', 'card.precedentFixed': '지금 지식에 있는 선례만 셉니다 — 승인해도 늘지 않습니다', 'card.expected': '조건에 따라 달라지는 것',
    'card.scoreHow': '점수 계산 방법', 'card.baseSop': '기준 절차', 'card.steps': '절차',
    'card.penalty': '감점', 'card.warn': '경고', 'card.noAction': '세부 동작 없음',
    'score.bsc': '성과 지표', 'score.forecast': '예측 유온 여유', 'score.warn': '경고', 'score.penalty': '감점', 'score.precedent': '과거 선택', 'score.delivery': '납기', 'score.quality': '품질',
    // 조치 판단 규칙
    'dec.asset': '설비', 'dec.mode': '운전 모드', 'dec.state': '설비 상태', 'dec.fan': '팬 100 % 연속 운전 (시간)', 'dec.standby': '예비 펌프',
    'dec.cause': '원인', 'dec.causeTop': '판정', 'dec.causeMore': '다른 원인 후보', 'dec.candidates': '조치 후보', 'dec.rules': '적용한 규칙', 'dec.inputs': '판단에 쓴 값', 'dec.trace': '처리 과정', 'dec.fired': '발동', 'dec.notApplicable': '해당 없음', 'dec.noFact': '사실 없음', 'dec.ruleSelect': '후보 선택', 'dec.ruleCompliance': '규정 적합성',
    'dec.col.rule': '규칙', 'dec.col.target': '대상', 'dec.col.result': '결과', 'dec.col.input': '입력 데이터', 'dec.col.source': '출처', 'dec.col.value': '값', 'dec.col.how': '가져온 방법',
    'dec.failed': '판단 실패', 'dec.noPatterns': '이상 패턴을 불러오지 못했습니다',
    // 이상 확인 · 조치
    'inc.noCandidates': '고를 조치 후보가 없습니다', 'inc.approvedBy': '승인자', 'inc.noEvidence': '증거 규칙 없음', 'inc.unknown': '판정 기록 없음', 'inc.pass': '조건 충족', 'inc.fail': '조건 미충족',
    // 처리 건
    'inst.running': '진행 중',
    'inst.empty': '아직 처리 건이 없습니다', 'inst.emptySub': '설비에 경보가 나면 처리 건이 생깁니다. 결함 시뮬레이션에서 결함을 주입해 보세요', 'inst.select': '처리 건을 선택하세요', 'inst.noConn': '흐름 엔진에 연결할 수 없습니다',
    'inst.started': '시작', 'inst.ended': '종료', 'inst.steps': '단계',
    'inst.waitingResult': '새 결과를 기다리는 단계', 'inst.endWaiting': '한쪽 길은 끝까지 갔고, 아직 남은 단계가 있습니다. 남은 단계가 끝나면 처리 건이 완료됩니다.', 'inst.effects': '이전 조치의 영향', 'inst.rework': '다시 수행', 'inst.reworkHistory': '다시 수행 이력', 'inst.reassess': '다시 평가',
    'inst.gen': '차', 'inst.askTitle': '에이전트의 질문', 'inst.askCloseNote': '답하지 않고 이 단계를 닫습니다. 에이전트에게 답이 가지 않고, 이 단계는 취소로 끝납니다(AI를 다시 부르지 않습니다). 닫은 사람과 사유는 처리 기록에 남습니다.', 'inst.askCloseReason': '답하지 않고 닫는 사유', 'inst.askWait': '질문을 읽는 중…', 'inst.loadingCards': '조치 후보를 불러오는 중…', 'inst.noForm': '이 단계의 입력 양식을 찾을 수 없습니다',
    'var.asset': '설비', 'var.pattern': '이상 패턴', 'var.cause': '원인', 'var.failure_mode': '고장 유형', 'var.chosen_skill': '고른 조치', 'var.chosen_skill_kind': '조치 종류', 'var.recovered': '회복', 'var.work_order': '정비 요청', 'var.note': '메모', 'var.approved_by': '승인자', 'var.approved_by_name': '승인자 이름', 'var.approved_role': '승인 역할', 'var.approved_role_name': '승인 역할 이름', 'var.alert_id': '경보', 'var.incident':'사건', 'var._deferral':'보류 평가 기록',
    // 처리 건 변수의 화면 이름(정의 설명문에는 규칙 id · 클래스 이름이 섞여 화면 이름으로 쓰지 않는다)
    'var.alert': '경보 메시지', 'var.guide_card': '원인 진단 결과', 'var.candidates': '조치 후보', 'var.compliance': '규정 판정', 'var.decision': '추천안(판단 기록)', 'var.decision_id': '판단 기록 번호', 'var.commands': '설비 명령', 'var.chosen_option': '고른 안', 'var.incident_outcome': '사건 결과', 'var.manual_source': '원문 문서', 'var.segment': '담당 구간', 'var.proposal': '추출 제안', 'var.ontology_catalog': '지식 목록', 'ontology.field.AnomalyPattern.code':'이상 패턴 코드', 'ontology.class.AnomalyPattern':'이상 패턴', 'val.SPARE_BELOW_MIN':'예비품 재고 기준 이탈', 'val.PM_DUE':'정기 정비 도래',
    'var.package_semantics':'정비 내용의 구분','var.configured_base_package':'등록된 기본 정비 내용','val.base_interval_configuration':'등록된 기본 정비 설정(이번 차례에 고른 정비 묶음은 아님)',
    'inst.output': '출력', 'inst.due': '기한',
    'inst.projectionPending': '반영 대기', 'inst.projectionAll': '사건 · 판단 반영 대기 (전체)', 'inst.projectionNone': '조회하지 못함', 'inst.query': '쿼리 보기',
    'inst.stepTable.step': '단계', 'inst.stepTable.status': '상태', 'inst.stepTable.who': '누가', 'inst.stepTable.when': '시각',
    'inst.closeReason': '이 단계를 닫는 사유', 'inst.cancelReason': '실행을 취소하는 사유',
    // 승인과 실행 'proc.select': '판단을 선택하세요',
    'proc.manual': '수동 실행', 'proc.override': '추천과 다른 선택', 'proc.submitted': '제출', 'proc.executions': '실행 결과', 'proc.history': '이력', 'tx.col.field': '항목', 'tx.col.before': '변경 전', 'tx.col.after': '변경 후', 'tx.noDiff': '바뀐 값 없음', 'proc.noEnt': '업무 시스템에 연결할 수 없습니다', 'proc.listError': '판단 목록을 갱신할 수 없습니다. 마지막으로 받은 목록입니다.',
    // 설비
    'plant.ts1': '유온', 'plant.ce': '냉각 효율', 'plant.fan': '팬 속도', 'plant.load': '펌프 부하', 'plant.ps1': '토출 압력', 'plant.fs1': '유량', 'plant.vs1': '팬 진동', 'plant.state': '설비 상태', 'plant.lastCmd': '최근 명령 결과',
    'plant.modes': '운전 모드', 'plant.noCmd': '아직 누른 단추와 검증된 명령이 없습니다',
    'plant.noConn': '설비 값을 읽지 못했습니다', 'plant.noConnSub': '가상 설비가 응답하면 저절로 다시 보입니다.', 'plant.none': '아직 없음', 'plant.faultOn': '결함 진행 중',
    // 홈
    'main.noConn': '설비 연결 끊김',
    'main.liveTs1': '실시간 유온',
    // 지식 지도 · 지식 관리 · 조치 방법
    'onto.loadFail': '지식을 불러올 수 없습니다',
    'kn.noFile': '선택한 파일 없음',
    'kn.history': '매뉴얼 등록 이력',
    'kn.current': '현재 판본', 'kn.previous': '이전 판본', 'kn.rolledBack': '되돌림', 'kn.revise': '이 문서 개정', 'kn.undo': '이 판본 되돌리기', 'kn.sections': '절', 'kn.procedures': '조치 방법', 'kn.steps': '단계',
    // 이 문서로 답할 수 있는 질문 (A118 골든 퀘스천 — 화면 문구만)
    'golden.title': '이 문서로 답할 수 있는 질문', 'golden.questions': '질문', 'golden.questionsHint': '한 줄에 하나 · 최대 20개 · 이 문서를 읽은 뒤 답할 수 있어야 하는 질문을 적습니다',
    'golden.ask': '확인 요청', 'golden.asking': '요청 중…', 'golden.askMore': '다른 질문 확인하기', 'golden.pending': '진행 중', 'golden.correcting': '교정 중', 'golden.done': '완료', 'golden.failed': '실패',
    'golden.checking': '등록한 지식으로 질문 {n}개에 답해 보는 중…', 'golden.checkingSub': 'AI 에이전트가 이 문서가 넣은 지식만으로 답하는지 확인합니다',
    'golden.answerable': '답할 수 있음', 'golden.partial': '일부만 답함', 'golden.notYet': '답할 수 없음', 'golden.grounded': '근거 있음', 'golden.confidence': '확신도',
    'golden.conf.high': '높음', 'golden.conf.medium': '보통', 'golden.conf.low': '낮음', 'golden.evidence': '근거 보기', 'golden.cited': '인용한 지식 항목', 'golden.noCited': '인용한 항목 없음', 'golden.query': '쿼리 보기',
    'golden.err.empty': '질문을 한 줄 이상 적으세요', 'golden.err.many': '질문은 최대 20개입니다', 'golden.err.load': '확인 결과를 읽지 못했습니다', 'golden.corrections': '형식 교정 {n}회',
    'inst.resultFile': '결과 파일로 제출',
    // A141 다이어트: 보조 정보 접기 · 에이전트 도구 이름 · 정의 이름
    'fold.meta': '상세 정보', 'fold.case': '사건 정보', 'fold.penalty': '감점 · 경고', 'fold.violations': '제외 사유',
    'card.sop': '절차 번호',
    'def.anomaly_response': '설비 이상 조치', 'def.alert_triage': '받는 흐름이 없는 경보 검토', 'def.ask_agent': '에이전트에게 질문하기',
    'def.c3_cooling': '냉각 긴급 대응', 'def.c3_pm': '정기 정비', 'def.c3_spare': '예비품 구매',
    'def.manual_extraction': '매뉴얼 추출', 'def.manual_source_extraction': '문서 추출', 'def.golden_questions': '매뉴얼 확인 질문', 'def.timeseries_question': '시계열 질문', 'def.business_question': '업무 질문', 'def.rule_question': '규칙 질문',
    'skill.new': '새 조치 방법', 'skill.select': '조치 방법을 선택하세요', 'skill.name': '이름', 'skill.desc': '설명', 'skill.approver': '승인 역할', 'skill.kind': '종류',
    'skill.kind.control': '설비 제어', 'skill.kind.workOrder': '정비 요청', 'skill.rel.remedy': '근본 조치', 'skill.rel.mitigate': '완화 조치', 'skill.rel.prevent': '예방 조치', 'skill.sop': '절차 번호', 'skill.fm': '대상 고장 유형', 'skill.relation': '관계',
    'skill.steps': '절차 — 한 줄에 한 단계', 'skill.stepsTitle': '절차', 'skill.linked': '연결된 지식', 'skill.causes': '해당 원인', 'skill.actions': '세부 동작', 'skill.rules': '적용 규칙', 'skill.affects': '영향 지표',
    'skill.allCauses': '고장 유형의 모든 원인', 'skill.noSteps': '절차 없음', 'skill.none': '없음', 'skill.noFm': '대상 고장 유형 없음', 'skill.add': '추가', 'skill.unsaved': '저장하지 않은 변경 사항',
    'skill.saved': '저장했습니다', 'skill.nameRequired': '이름을 입력하세요',
    // 스트림
    'stream.tool': '도구', 'stream.start': '단계 시작', 'stream.done': '단계 완료', 'stream.working': '진행', 'stream.cancel': '단계 취소', 'stream.deferred': '보류', 'stream.reassess': '다시 평가 요청',
    'stream.asked': '사람에게 질문', 'stream.answered': '사람의 답변', 'stream.error': '오류', 'stream.cancelReq': '실행 취소 요청 (사람)', 'stream.closed': '단계 닫음 (사람)', 'stream.stopped': '실행 멈춤',
    // 흐름도 (정의 이름 → 화면 이름, UIUX_PLAN §4)
    'flow.name.경보 수신': '설비 경보', 'flow.name.원인 진단': '원인 진단', 'flow.name.조치 후보 조회': '조치 후보 조회', 'flow.name.규정 검토': '규정 검토', 'flow.name.우선순위 · 카드 작성': '조치 후보 정리',
    // 옛 판본으로 돈 처리 건은 옛 단계 이름을 갖는다 — 지금 이름으로 보인다
    'flow.name.재관측': '효과 확인', 'flow.name.작업지시 등록': '정비 요청 등록', 'flow.name.결과 보고: 거절': '결과 보고: 반려', 'flow.name.거절 종결': '반려 종결',
    'flow.name.조치 카드 선택 (HITL)': '조치 선택', 'flow.name.상급자 호출': '책임자 확인', 'flow.name.PLC 명령 발행': '설비에 명령', 'flow.name.재관측 (15분)': '효과 확인 (15분)', 'flow.name.정비 작업지시': '정비 요청',
    'flow.name.선택 시간 초과': '선택 시간 초과', 'flow.name.종결': '종결', 'flow.name.에스컬레이션 종료': '책임자 확인으로 종료',
    'flow.name.즉시 제어 포함?': '설비 제어가 있나?', 'flow.name.회복?': '회복됐나?',
    // A6: 끝 이벤트 id가 이름 없이 오는 자리(처리 건 목록 end_event · 로그 "instance ended (ev:…)") — 정의 events[].name과 같은 말
    'flow.name.start': '시작', 'flow.name.alert': '설비 경보', 'flow.name.select-timeout': '선택 시간 초과', 'flow.name.unhandled-alert': '받는 흐름이 없는 경보 접수', 'flow.name.review-recorded': '현장 검토 기록 완료',
    'flow.name.escalate': '책임자 확인', 'flow.name.triage': '현장 검토', 'flow.name.end': '종료', 'flow.name.끝': '처리 완료', 'flow.name.closed': '종결', 'flow.name.escalated': '책임자 확인으로 종료', 'flow.name.rejected': '반려', 'flow.name.accepted': '승인',
    'flow.seq.선택 스킬 kind == control': '설비 제어', 'flow.seq.선택 스킬 kind == work_order': '정비 요청만', 'flow.seq.TS1 < 55 and 경보 해제': '회복', 'flow.seq.미회복': '미회복',
    // 일반
    // A161-U1: 결과 값(영문 코드) → 화면 말 (판단 · 출력 칸)
    'val.answered': '답함', 'val.unanswerable': '답할 수 없음', 'val.not_answerable': '답할 수 없음', 'val.ok': '정상', 'val.normal': '정상', 'val.abnormal': '비정상',
    'val.recovered': '회복', 'val.not_recovered': '미회복', 'val.approved': '승인', 'val.rejected': '반려', 'val.pending': '대기',
    'inst.cannotOpen': '이 처리 건은 열 수 없습니다',
    // 실행 조건을 검사하지 않은 결과의 한 문장(UI.evaluationHtml · 처리 건의 AI 단계 · 승인 판이 같은 말을 쓴다)
    'eval.calcOnly': '계산만 한 결과입니다. 승인하거나 실행하지 않았습니다.', 'eval.noRecord': '실행 조건을 검사한 기록이 없습니다.',
    'empty.noData': '없음', 'loading': '불러오는 중…', 'error.load': '불러오지 못했습니다', 'more': '자세히', 'raw': '원문', 'yes': '예', 'no': '아니요',
  },
  t(key, vars) {
    let s = Object.prototype.hasOwnProperty.call(this.terms, key) ? this.terms[key] : key;
    if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace('{' + k + '}', v);
    return s;
  },
  // 끝 이벤트의 이름이 이런 말이면 「어디서 끝났는지」로 따로 보일 것이 없다(그냥 처리 완료다) — 「처리 건은 「처리 완료」에서 끝났습니다」 같은 문장을 만들지 않는다.
  // 처리 건 목록(instances.js) · 진행 상황(caseRecord.js) · 결과 보고(resultReport.js)가 이 한 곳을 쓴다
  PLAIN_ENDS: new Set(['끝', '종료', '완료', '처리 완료', 'end', 'End', '']),
  plainEnd(name) { return this.PLAIN_ENDS.has(String(name ?? '').trim()); },
  // 참 · 거짓 칸의 이름이 묻는 말이 아니라 확인하는 말(「… 인계 확인입니다」)인가. 입력 화면은 예 · 아니요를 고르게 하지 않고 표시하는 칸으로 내고(instances.js), 결과에는 표시한 것만 적는다
  // (caseRecord.js · resultReport.js) — 「…인계 확인입니다: 아니요」는 뒤집어 읽어야 하는 말이 된다
  asserts(f) { return f.type === 'boolean' && /다[.\s]*$/.test(String(f.text || '')); },
  /* definition names (process definition JSON) → display names; the definition itself is not changed */
  flowName(name) { return this.terms['flow.name.' + name] || name; },
  // 조건식 이름(교대 흐름의 sender_decision == 'approve')은 그림에 사람 말로 보인다 — 「인계자 승인」
  flowSeq(name) {
    if (this.terms['flow.seq.' + name]) return this.terms['flow.seq.' + name];
    const m = /^\s*(\w+)\s*==\s*'(\w+)'\s*$/.exec(name || '');
    const who = { sender_decision: '인계자', receiver_decision: '인수자' }, what = { approve: '승인', revise: '보완 요청', reject: '반려', confirm: '확인' };
    return m && who[m[1]] && what[m[2]] ? `${who[m[1]]} ${what[m[2]]}` : name || '';
  },
  defName(id) { const base=String(id || '').split('.')[0]; return this.terms['def.'+base] || this.names[id] || '흐름 이름 없음'; },
  // 도구 표시 이름은 plainWords(hydWords) 사전 하나가 정한다(W3-09) — 이 함수는 그 문을 연다
  toolName(t) { return window.hydWords.toolName(t); },
  toolIdentityFold(raw) {
    if (!raw || window.hydWords.knownTool(raw)) return '';
    return this.raw(raw, { title: '호출 도구 원문' });
  },

  /* ---------- A141 원문 id → 이름 (names.json: workspace/개발/scripts/portal_names.py 가 Neo4j 실제 이름으로 생성) ----------
     응답에 이름이 있으면 그것을 쓰고, 없을 때만 이 사전으로 바꾼다. 사전에 없는 id 는 그대로 둔다(지어내지 않음). */
  names: {}, namesVersion: 0,
  // 문장 속 원래 id(접두어:이름 — fm: · cause: · action: · in: · sen: · dept: · ks:manual:… 등)는 접두어 목록 없이 한 꼴로 찾고, 사전에 있는 것만 이름으로 바꾼다(W2-02)
  ID_RE: /\b[a-z][a-z-]*:[A-Za-z0-9_][A-Za-z0-9_.:%-]*/g,
  name(id) { return (id && this.names[id]) || id || ''; },
  idText(text) { return this.words(this.serverQuotes(String(text ?? '').replace(this.ID_RE, m => this.names[m] || m))); },
  // 워커 · 서버의 까닭 글은 도구 서버를 등록 이름으로 「hyd-dmn」처럼 부른다(워커에는 화면 이름이 없다). 화면 이름은 plainWords 의 표 한 곳이 정하므로
  // 「등록 이름」을 그 화면 이름으로 바꾸고 바로 뒤 조사를 새 이름에 맞춘다(2026-12-11 전수 점검: 재생 모드 안내가 「hyd-dmn」을 고르라는데
  // 에이전트 화면의 칸 이름은 「판단 서비스」였다). 표에 없는 이름(학생이 지은 서버)은 그대로다.
  serverQuotes(text) {
    const W = window.hydWords; if (!W || !W.serverName) return text;
    return text.replace(/「([^「」]+)」(으로|로|을|를|이|가|은|는|과|와)?/g, (m, id, p) => {
      const n = W.serverName(id); if (!n || n === id) return m;
      const pair = p && { 으로: '으로/로', 로: '으로/로', 을: '을/를', 를: '을/를', 이: '이/가', 가: '이/가', 은: '은/는', 는: '은/는', 과: '과/와', 와: '과/와' }[p];
      return `「${n}」${pair ? W.josa(n, pair) : ''}`;
    });
  },
  // 판단 규칙(순위 규칙 · 선정 규칙 { rule, annotation })의 화면 글: 이름 사전(names.json — 규칙 id 마다 학생 말로 옮긴 설명)이 먼저, 없으면 그래프 글.
  // 그래프 글(annotation)은 「high 1 · medium 0.6 …」처럼 영문이 섞인 원래 글이라 바로 보이면 내부어가 드러났다(2026-12-11 승인 단계 상세 · 점수를 매기는 법)
  // 규칙 id 는 판단 기록에서는 rule 칸, 조치 방법(/api/kg/skills)의 연결된 규칙에서는 id 칸이다(2026-12-11: id 칸을 안 봐 조치 방법 화면만 그래프 글이 그대로 보였다)
  ruleText(r) {
    const key = r && [r.rule, r.id].find(x => typeof x === 'string' && this.names[x] && /^rule:/.test(x));
    return this.idText(key ? this.names[key] : r ? r.annotation || r.message || r.name || r.rule || '' : '');      // 사전 글도 같은 화면 말 바꾸기를 거친다 — 「정기 정비 도래(PM_DUE)」의 코드 괄호
  },
  // 값 칸(키트 .turn-facts — 승인 판의 「경보 때 유온 55.6 ℃」 줄과 같은 부품): facts = [[이름, 값, 단위]]. 이름은 작은 글, 값은 굵은 글, 단위는 값 뒤 작은 글
  // 넷째 칸 note = 그 값을 읽는 데 드는 짧은 말(「보호 정지 65 ℃까지 2.6 ℃」) — 값 아래 제 줄에. 다섯째 = 그 칸의 속성(1초마다 고칠 자리 표시)
  factCells(facts, attrs = '') { return (facts || []).length ? `<dl class="turn-facts"${attrs ? ' ' + attrs : ''}>${facts.map(([k, x, u, note, cell]) => `<div${cell ? ' ' + cell : ''}><dt>${esc(k)}</dt><dd class="num">${esc(x)}${u ? `<small>${esc(u)}</small>` : ''}${note ? `<small class="fact-note">${esc(note)}</small>` : ''}</dd></div>`).join('')}</dl>` : ''; },
  // 시간 길이(소수 시간 — 납기까지 5.99 등)를 사람이 읽는 「5시간 59분」으로. 1시간 미만은 분만(「45분」), 분이 0이면 시간만(「6시간」). 분에서 반올림한다
  hoursText(h) {
    const v = Number(h); if (h == null || h === '' || !Number.isFinite(v)) return '';
    const m = Math.round(Math.abs(v) * 60), H = Math.floor(m / 60), M = m % 60;
    return (v < 0 && m ? '−' : '') + (H ? `${H.toLocaleString('ko-KR')}시간${M ? ` ${M}분` : ''}` : `${M}분`);
  },
  // 값 하나를 화면 말로(plainWords W.value) — 단위가 「시간」인 숫자만 hoursText 꼴로 적는다(처리 건 화면 · 승인 카드가 이 문을 쓴다)
  valueText(key, v) { const W = window.hydWords; return typeof v === 'number' && Number.isFinite(v) && W.unit(key) === '시간' ? this.hoursText(v) : W.value(key, v); },
  // 원문 인용(문서 적재의 anchor.quote — 원문 그대로의 글)을 보일 때: 줄 머리의 문서 서식 제목 표시(「### 」)만 뗀다. 낱말은 바꾸지 않는다(원문 대조용)
  quoteText(text) { return String(text ?? '').replace(/^#{1,6}[ \t]+/gm, ''); },
  // A161-U1: 화면에 쓰지 않는 말(데이터 · 온톨로지 원문에 남은 것) → 화면 말. "정비창"은 "예정된 정비 시간"으로 부른다(사용자 결정 2026-10-09).
  // 문장 속 경보 패턴 코드(그래프 규칙 설명 「COOLER_DEGRADATION 경보에서 …」 등)도 사람 이름으로 — 표에 있는 코드만 바꾼다
  // 서버가 준 글(흐름 정의의 역할 설명 · 에이전트의 역할 · 목표)에 남은 「PLC 명령 발행」 · 「작업지시」도 정본 말(UIUX_PLAN 4절 — 설비에 명령 · 정비 요청)로 — 화면마다 따로 바꾸지 않는다.
  // 「타이머」는 여기서 바꾸지 않는다: 「경계 타이머」처럼 그대로 쓰는 말이 있어 문장을 가리지 않고 바꾸면 틀린 말이 된다(에이전트 화면의 역할 설명에서만 agents.js 가 바꾼다)
  // 옛 판본으로 돈 처리 건의 저장된 기록에만 남아 있는 말(「수업 버튼 [쿨러 열화 주입]」 · 「재관측」)도 여기서 지금 화면 말로 읽는다 — 진행 상황 · 실시간 기록 · 단계 표가 모두 이 한 곳을 거친다(새 서버는 이 말을 내지 않는다)
  // 정비 시간은 시작한 때에서 9시간 뒤라 낮일 수 있어 「야간」이라 부르지 않는다. 납기를 넘기면 물어 주는 돈은 교재의 이름 「납기 지연 위약금」 하나로 읽는다(지식의 이름은 지체상금 · 시간당 보상)
  words(text) { return this.swapWord(this.swapWord(this.timeText(String(text ?? '')).replace(/수업 버튼\s*(?=\[)/g, '결함 시뮬레이션 '), /수업 버튼/g, '결함 시뮬레이션 단추'), /(?:정비\s*)?작업지시/g, '정비 요청').replace(/효과 재관측/g, '효과 확인').replace(/재관측/g, '효과 확인').replace(/추천 카드 한 장과 지는 대안/g, '추천안과 뽑히지 않은 안').replace(/지는 대안/g, '뽑히지 않은 안').replace(/에스컬레이션 검토/g, '책임자 확인').replace(/에스컬레이션/g, '책임자 확인')
    .replace(/야간\s*정비창|야간 정비 시간/g, '예정된 정비 시간').replace(/정비창/g, '예정된 정비 시간').replace(/(?:납기 )?지연 시 시간당 보상|지체상금/g, '납기 지연 위약금').replace(/인터록 트립/g, '보호 정지').replace(/PLC 명령\s*발행(\s*\(Incident 경로\))?/g, '설비에 명령').replace(/\(([A-Z][A-Z_]{3,}[A-Z])\)/g, (m, code, at, all) => this.patterns[code] && all.slice(0, at).endsWith(this.patterns[code]) ? '' : m)      // 「정기 정비 도래(PM_DUE)」 — 이름 뒤 괄호 속 코드는 지운다(바꾸면 「정기 정비 도래(정기 정비 도래)」로 겹쳤다, 2026-12-11)
    .replace(/\b[A-Z][A-Z_]{3,}[A-Z]\b/g, code => this.patterns[code] || code); },
  // 사람이 읽는 글 속의 기계 시각(시간대가 붙은 ISO 8601 — 「2026-12-11T20:42:03.739549+00:00」 · 「…Z」)을 화면의 시각 꼴(dateTime — 이 PC의
  // 한국 시각 「12. 12. 05:42」)로. AI 설명 · 교대 인계안 · 기록 글이 도구가 준 값을 UTC 원문 그대로 옮겨 적어, 학생이 한국 시각과 9시간 다른
  // 기계 글자를 읽었다(2026-12-11 전수 점검 — 실제 AI 냉각 건 · 강사 녹화의 정기 정비 설명 · 교대 인계안). 화면의 다른 시각과 같은 한 꼴이다.
  // 시간대가 없는 시각은 어느 시계인지 모르므로 그대로 둔다(지어내지 않음). 바로 뒤에 덧붙여 적은 「(UTC)」는 함께 뺀다 — 한국 시각으로 바꾼 뒤의 「15:54(UTC)」는 틀린 말이다.
  // 바로 뒤의 쌍점은 글의 것이다(「…23Z: 지금 값이 아님」). 시간대가 숫자로 끝난 뒤 숫자가 이어지는 쌍점(「+09:00:30」)만 시각의 일부로 보고 두지 않는다
  ISO_TIME_RE: /\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z(?![A-Za-z\d])|[+-]\d{2}:?\d{2}(?!:?\d))(\s*\((?:UTC|세계 ?표준시)[^()]*\)|\s+UTC(?![\w+-]))?/g,
  // 서버가 문장에 넣는 한국 시각(hydcommon korea_text 「12-23 14:36」)도 같은 꼴로 — 한 카드에 「12-23 14:36」과 「12. 23. 05:36」이 함께 보였다
  timeText(text) {
    return String(text ?? '').replace(this.ISO_TIME_RE, (m, zone) => { const at = zone ? m.slice(0, -zone.length) : m, t = this.dateTime(at); return t && t !== at && t !== '–' ? t : m; })
      .replace(/(?<![\d-])(\d{2})-(\d{2}) (\d{2}:\d{2})(?!:?\d)/g, (m, mo, d, t) => `${+mo}. ${+d}. ${t}`);
  },
  // 낱말을 바꾸면 받침이 달라질 수 있어 바로 뒤 조사도 새 낱말에 맞춘다(2026-12-11 전수 점검: 기록 글의 「작업지시와」가 「정비 요청와」로 보였다).
  // 조사 뒤에 한글이 이어지면(「작업지시서」 · 「…이력」) 조사가 아니라 낱말의 일부라 그대로 둔다. 받침이 같은 낱말끼리 바꾸는 줄은 이 문을 쓰지 않아도 된다.
  swapWord(text, re, to) {
    const code = to.charCodeAt(to.length - 1) - 0xAC00, fin = code >= 0 && code < 11172 ? code % 28 : -1;
    const PAIRS = { 과: 0, 와: 0, 을: 1, 를: 1, 이: 2, 가: 2, 은: 3, 는: 3, 으로: 4, 로: 4 }, FORMS = [['과', '와'], ['을', '를'], ['이', '가'], ['은', '는'], ['으로', '로']];
    return text.replace(new RegExp(`(?:${re.source})(?:(으로|과|와|을|를|이|가|은|는|로)(?![가-힣]))?`, 'g'), (m, p) => {
      if (!p || fin < 0) return to + (p || '');
      const [withFinal, without] = FORMS[PAIRS[p]];
      return to + (PAIRS[p] === 4 ? (fin && fin !== 8 ? withFinal : without) : fin ? withFinal : without);
    });
  },
  // 이름 사전 읽기: 실패를 삼키지 않는다 — 머리에 한 번 알리고 10초 뒤 다시 읽는다(그동안 원래 id · 「이름 없음」이 보일 수 있다, W1-28)
  async loadNames() {
    try {
      const r = await fetch('names.json', { cache: 'no-store' });
      if (!r.ok) throw new Error(`요청 실패 ${r.status}`);
      this.names = await r.json(); this.namesVersion = Object.keys(this.names).length; this.namesError = '';
    } catch (e) {
      this.namesError = e.message;
      console.error('이름 사전(names.json)을 읽지 못했습니다', e);
      if (this.toast) this.toast(`이름 사전을 읽지 못해 원래 id가 보일 수 있습니다(${e.message}) — 10초 뒤 다시 읽습니다`, { tone: 'neg', timeout: 8000 });
      setTimeout(() => this.loadNames(), 10000);
    }
  },

  /* ---------- A141 단계 로그(영문) → 화면 문구. 원문은 호출하는 쪽이 접기에 보존한다.
     A155: process 는 로그를 "조각; 조각; "으로 덧붙인다(procsvc instances.py·engine.py). logText 가 ';'로 먼저 자르므로
     패턴은 조각 하나에 맞춰야 한다 — ';'를 품은 패턴은 맞을 수 없다. ---------- */
  logPatterns: [
    [/^cancelled: (?:ev:|task:)?([\w-]+) completed first;?$/, m => m[1] === 'select-timeout' ? '선택 시간 초과가 먼저 와서 취소' : '다른 갈래가 먼저 끝나 취소'],   // A147: 경계 타이머 경쟁
    [/^human approval accepted$/, () => '담당자 승인 접수'],
    [/^delivery tracked separately$/, () => '실행 결과는 따로 남김'],
    [/^approval accepted by (.+)$/, (m, U) => `${U.who(m[1])} 승인 접수`],
    [/^delivery pending$/, () => '전달 대기'],
    [/^approval discarded: (.+)$/, () => '승인 폐기'],
    [/^cancelled: instance closed by a person$/, () => '담당자가 처리 건을 닫아 취소'],
    [/^fired at (\S+)$/, m => `발생 ${m[1].replace('T', ' ').replace(/\.\d+Z?$|Z$/, '')}`],
    [/^\[Rejected (\d+)\/(\d+)\] ?(.*)$/, m => `[형식 검사에서 되돌려 보냄 ${m[1]}/${m[2]}] ${m[3]}`.trim()],
    [/^\[Error\] ?(?:[A-Z]\w*: )?(.*)$/, m => `[오류] ${m[1]}`.trim()],      // 엔진 내부 오류 이름(StepNeedsPerson: …)은 원문 접기에만
    [/^\[DELIVERY RETRY\] ?(.*)$/, m => `[전달 재시도] ${m[1]}`.trim()],
    [/^CMMS retry requested by (.+?) \((.+)\)$/, (m, U) => `${U.who(m[1])} 정비 요청 재시도`],
    [/^\[Lease expired after (\d+) claims: run marked FAILED\]$/, m => `실행이 ${m[1]}번 끊겨 실패로 처리`],
    [/^submitted by (.+)$/, (m, U) => `${U.who(m[1])} 제출`],
    [/^waiting for the incident re-observation verdict$/, () => '효과 확인 결과 대기'],
    [/^cancelled: incident (\w+) before any action \(cleared=(True|False)\)$/, (m, U) => `조치 전 사건 종료(${U.status(m[1])})로 취소`],
    [/^reached by abort: incident (\w+) before any action \(cleared=(True|False)\)$/, (m, U) => `조치 전 사건 종료(${U.status(m[1])})로 도달`],
    [/^rework superseded: (.+)$/, () => '다시 수행으로 대체됨'],
    // 서버가 까닭을 한국어로 적은 취소 줄(「cancelled: 조치 전 해소 — …」 · 「취소: …」): 영문 머리를 화면에 내지 않는다. 위의 정해진 꼴에 걸리지 않은 것만 여기로 온다
    [/^(?:cancelled|취소):\s*(.+)$/i, (m, U) => `취소 — ${U.idText(m[1])}`],
    [/^\[Lease expired: reclaimed by (.+?) \(claim (\d+)\)\]$/, m => `실행이 끊겨 다른 실행기가 이어받음 (${m[2]}번째)`],
    [/^action\.cmd (CMD-[\w-]+) issued$/, m => `설비 명령 ${m[1]} 전송`],
    [/^waiting ACK$/, () => '설비 응답 대기'],
    [/^waiting ACK until (\S+)$/, (m, U) => `설비 응답 대기(${U.dateTime(m[1])}까지)`],   // instances.py 명령 전송 로그
    [/^\[Cancel requested by (.+?)\] ?(.*)$/, (m, U) => `[${U.who(m[1])} 실행 취소 요청] ${m[2]}`.trim()],
    [/^\[Closed by (.+?)\] ?(.*)$/, (m, U) => `[${U.who(m[1])} 단계 닫음] ${m[2]}`.trim()],
    [/^\[DEFERRED\] ?(.*)$/, m => `[보류] ${m[1]}`.trim()],
    [/^cleared before any action$/, () => '조치 전에 경보 해제'],
    [/^cleared=(True|False) (\w+)=(-?[\d.]+|None) \(criterion (.+)\)$/, m => `${m[1] === 'True' ? '경보 해제됨' : '경보가 아직 남음'} · ${m[2]} ${m[3] === 'None' ? '값 없음' : m[3]} (기준 ${m[4]})`],
    [/^alert (ALT-[\w-]+)$/, m => `경보 ${m[1]}`],
    [/^source handler lease expired$/, () => '접수 처리가 끊김'],
    [/^[A-Z_]{4,}$/, (m, U) => U.status(m[0])],
  ],
  /* ---------- A161-U1 화면 정리: 호스트 경로 → 파일 이름, 모델 이름 → "AI 모델", 내부 오류 문구 → 사용자 말 (원문은 접기에만) ---------- */
  PATH_RE: /(?:[A-Za-z]:\\|\/(?:Users|home|private|tmp|var|root|opt|mnt|workspace|app)\/)[^\s"'`<>()\],;]*|(?:\.evidence|\.claude)\/[^\s"'`<>()\],;]*/g,
  MODEL_RE: /\b(?:claude-(?:opus|sonnet|haiku)[\w.-]*|claude-\d[\w.-]*|gpt-[\w.-]+|o\d-[\w.-]+|gemini-[\w.-]+|frentis-[\w.-]+)\b/gi,
  baseName(p) { const parts = String(p || '').split(/[\\/]+/).filter(Boolean); return parts.length ? parts[parts.length - 1] : ''; },
  // 흐름 정의의 단계 · 이벤트 id(task:x · ev:x · gw:x)와 온톨로지 id를 화면 이름으로 (A160 결함 11)
  plain(text) {
    return this.idText(String(text ?? '')).replace(/\b(?:task|ev|gw):([A-Za-z0-9_-]+)/g, (m, id) => { const n = this.flowName(id); return n !== id ? n : (this.names[m] || id.replace(/[-_]/g, ' ')); });
  },
  clean(text) {
    if (text == null) return '';
    return this.words(this.mask(text));
  },
  // AI 에이전트 · 도구가 낸 글(질문하기의 답 · 처리 건의 「AI 에이전트가 남긴 말」 · 실시간 기록): 비밀값 · 경로만 가리고, 아는 id는 이름으로,
  // 표에 있는 경보 패턴 코드는 이름으로 읽는다. 낱말은 바꾸지 않고(words의 「작업지시 → 정비 요청」 등은 이 시스템이 낸 글에만 — 학생 MES의
  // 「작업지시」를 「정비 요청」으로 바꿔 뜻이 달라졌다, 2026-11-25 감사), 이름 사전에 없는 id도 자리표시 글로 가리지 않고 그대로 둔다
  saidText(text) {
    if (text == null) return '';
    const W = window.hydWords;
    return this.mask(text).replace(this.ID_RE, m => (W && W.knownName(m)) || m).replace(/\b[A-Z][A-Z_]{3,}[A-Z]\b/g, code => this.patterns[code] || code);
  },
  // 원문 칸(물은 원문 · 받은 원문)용: 이 PC 경로 · 모델 이름만 가리고 글은 그대로 — 코드 값을 이름으로 바꾸지 않는다(words는 설명 문장용).
  // 한바퀴3: 「물은 원문」의 "pattern": "COOLER_DEGRADATION"이 "쿨러 성능 저하"로 바뀌어 원문이 실제 호출과 달랐다
  mask(text) {
    if (text == null) return '';
    return String(text).replace(this.PATH_RE, m => this.baseName(m) || '작업 폴더').replace(this.MODEL_RE, 'AI 모델');
  },
  // 도구 결과 문구로 본 상태: ok | warn(잘림 · 막힘) | fail. 칩이 "완료"인데 실제로는 잘린 결과를 받은 경우를 가려낸다(A160 결함 5)
  outcome(output, isError) {
    const s = typeof output === 'string' ? output : (output && typeof output === 'object' && typeof output.error === 'string' ? output.error : '');
    if (/exceeds maximum allowed tokens|result \(\d[\d,]*\s*characters\) exceeds/i.test(s)) return { tone: 'warn', label: this.t('trace.truncated'), text: this.t('trace.truncatedText') };
    if (/Contains brace with quote|requires approval|was blocked|not allowed|permission denied for this tool|denied by/i.test(s)) return { tone: 'blocked', label: this.t('trace.blocked'), text: this.t('trace.blockedText') };
    if (isError) return { tone: 'fail', label: this.t('trace.failed'), text: '' };
    return { tone: 'ok', label: '', text: '' };
  },
  logText(raw) {
    const text = String(raw ?? '').trim(); if (!text) return '';
    return text.split(/;\s*/).map(s => s.trim()).filter(Boolean).map(seg => {
      for (const [re, fn] of this.logPatterns) { const m = seg.match(re); if (m) return fn(m, this); }
      return this.idText(seg);
    }).join(' · ');
  },
  // 보조 메타(담당자 · 시각 · id)는 기본 접기: items = [[label, value]], 값이 비면 뺀다
  metaFold(items, label = 'fold.meta') {
    const rows = (items || []).filter(([, v]) => v != null && v !== '' && v !== '–');
    if (!rows.length) return '';
    return this.fold(esc(this.t(label)), `<dl class="kv">${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>`);
  },

  /* ---------- 상태 이름 (UIUX_PLAN §5 + 사건 상태) ---------- */
  states: {
    PENDING_APPROVAL: "승인 대기", AWAITING_APPROVAL: "조치 선택 대기", APPROVED_EXECUTING: "승인 — 실행 중", GUIDE_RECEIVED: "분석 완료", CMD_ISSUED: "명령 전송", AWAITING_ACK: "설비 응답 대기",
    ACKED: "설비가 명령을 실행함", RE_OBSERVING: "효과 확인 중", RESOLVED: "이상 완화", WORK_ORDER_CREATED: "정비 요청 등록됨", AWAITING_CLEAR: "경보 해제 기다림", CLOSED: "종결",
    ESCALATED: "책임자 확인", REJECTED_BY_OPERATOR: "반려", RESOLVED_WITHOUT_ACTION: "자연 회복", APPROVED: "승인됨", EXECUTED: "실행 완료",
    PARTIAL: "일부 실행", REJECTED: "반려", CLOSED_UNAPPROVED: "승인 전 종료", FAILED: "실패", SUBMITTED: "제출됨", DONE: "완료", RUNNING: "진행 중",
    RUN: "운전 중", TRIP: "보호 정지", STOP: "계획 정지", RAISED: "경보 발생", RAISE: "경보 발생", CLEAR: "경보 해제", CLEARING: "회복 확인 중",
    CANDIDATE: "이상 징후", IDLE: "감시 중", VIA_HITL: "사람 승인 필요", REMOTE_AUTO: "원격 자동", REMOTE_MANUAL: "원격 수동", LOCAL: "현장 제어",
    WITHHELD: "데이터 부족", REJECTED_BY_GUARDRAIL: "안전 규칙으로 중단", NO_FEASIBLE_OPTION: "가능한 조치 없음", NOT_APPLICABLE: "해당 없음", EVALUATED: "판단 완료",
    NEW: "생성", TODO: "예정", IN_PROGRESS: "진행 중", PENDING: "보류", HUMAN_ASKED: '답변 기다림', FB_REQUESTED: '반영 중', STARTED: '진행 중', CANCELLED: "취소",
    COMPLETED: "완료", SKIPPED: "건너뜀", DELIVERED: "전달 완료", DISCARDED: "폐기", OK: "완료",
    UNSUPPORTED_ALERT_PATTERN: "받는 흐름이 없는 경보", SELECT_TIMEOUT: "선택 시간 초과", NOT_RECOVERED: "미회복",
    RECORDED: "기록됨", HANDLED: "처리 완료", QUEUED: "차례 기다림", CLAIMED: "처리 중", WAITING: "대기", SUPERSEDED: "대체됨", ACTIVE: "현재 판본", ROLLED_BACK: "되돌림",   // A6
    UNKNOWN: "판정 불가", UNSUPPORTED: "지원하지 않음", READY: "준비됨", OCR_REQUIRED: "글자 인식 필요", AWAITING_AGENT: "에이전트 대기", BLOCKED_FOR_REVIEW: "사람 확인 필요", CORRECTED: "교정됨",
    PROCESS_RESTART_REVIEW: "서비스가 다시 켜져 다시 확인", MITIGATION_FAILED: "완화 실패", ACK_TIMEOUT: "설비 응답 시간 초과", PASS: "통과", INTERLOCK: "안전 연동(인터록)",
  },
  tones: {
    neutral: ['EVALUATED', 'TODO', 'NEW', 'SKIPPED', 'IDLE', 'STOP', 'NOT_APPLICABLE', 'GUIDE_RECEIVED', 'LOCAL', 'DISCARDED', 'CLOSED_UNAPPROVED', 'CANCELLED'],
    accent: ['IN_PROGRESS', 'SUBMITTED', 'RUNNING', 'STARTED', 'FB_REQUESTED', 'APPROVED', 'APPROVED_EXECUTING', 'CMD_ISSUED', 'AWAITING_ACK', 'ACKED', 'WORK_ORDER_CREATED', 'REMOTE_AUTO', 'RE_OBSERVING', 'DELIVERED'],
    success: ['DONE', 'COMPLETED', 'CLOSED', 'EXECUTED', 'RESOLVED', 'RESOLVED_WITHOUT_ACTION', 'RUN', 'CLEAR', 'OK'],      // 초록은 정상 · 끝남 · 연결됨에만 — 계산이 끝났다는 것(EVALUATED)은 상태색을 쓰지 않는다
    warning: ['PENDING', 'HUMAN_ASKED', 'PENDING_APPROVAL', 'AWAITING_APPROVAL', 'AWAITING_CLEAR', 'PARTIAL', 'VIA_HITL', 'WITHHELD', 'REMOTE_MANUAL', 'CLEARING', 'CANDIDATE', 'ESCALATED'],
    danger: ['FAILED', 'REJECTED', 'REJECTED_BY_OPERATOR', 'REJECTED_BY_GUARDRAIL', 'NO_FEASIBLE_OPTION', 'TRIP', 'RAISED', 'RAISE'],
  },
  // 처리 건 값(variables_data 행 목록) → {키: 값} — 화면 모듈이 같은 펼치기를 따로 두지 않는다(W1-11)
  valuesOf(inst) { return Object.fromEntries(((inst && inst.variables_data) || []).map(r => [r.key, r.value])); },
  // 처리 건이 열릴 때 받은 값의 출처 이름: 경보로 열렸으면 사람이 넣은 것이 아니다
  givenFrom(inst) { return this.valuesOf(inst).alert ? '경보와 함께 온 값' : '시작할 때 넣은 값'; },
  // 수 뒤에 붙는 단위: 우리말 단위(개 · 건 · 시간)는 붙여 쓰고(「6개」), 기호 단위(℃ · bar)는 띄운다(「49.8 ℃」)
  unitText(u) { const t = String(u || '').trim(); return !t ? '' : /^[가-힣]/.test(t) ? t : ' ' + t; },
  // 작업 행의 주체: AI 에이전트(워커 단계) · 사람(사람 단계) · 시스템(그 밖 — 서비스 · 설비 · 타이머)
  doerOf(w) { return w.agent_orch === 'cliagents' || w.agent_mode ? 'agent' : !w.agent_orch && !w.agent_mode ? 'human' : 'system'; },
  // 처리 건 작업 행을 일어난 차례로: 시작 시각 → 끝 시각 → 같은 순간이면 흐름 순서(서버 view.flow_order = 정의의 흐름 차례 — 단계 id → 순번).
  // 한 트랜잭션에서 연달아 끝난 시스템 단계(정비 오더 등록 → 결과 보고)는 시각이 같다 — 시각만으로는 순서가 거꾸로 보일 수 있다(W1-01).
  /* 가지 않은 길의 단계: 처리 건이 열릴 때(다시 수행이면 새 차수가 열릴 때) 예정으로 만들어졌다가 한 번도 시작되지 않은 채 닫힌 작업 행.
     처리 건이 다른 갈래로 끝났거나(반려 · 다른 조치 종류) 다시 수행이 새 차수를 열어 닫힌 것이라, 실행된 일도 실패도 아니다 — 진행 상황의 목록 · 흐름 그림 · 단계 표가 모두 이 한 판정을 쓴다.
     판정은 서버가 작업 행마다 싣는 reached_at 하나다(흐름이 그 단계에 닿은 시각, 닿은 적이 없으면 null — procsvc engine.reached_at).
     취소된 줄은 둘로 갈린다: reached_at이 null 이면 가지 않은 길, 값이 있으면 닿았다가(하다가) 취소된 단계다.
     서버가 적는 까닭 글이나 시작 시각으로 짐작하지 않는다 — 까닭 글이 한국어로 바뀌자 옛 판정이 모두 빗나가 취소 줄이 「명령을 보냈습니다」로 읽혔다.
     reached_at 칸이 아예 없는 행(그 칸을 싣지 않는 목록 응답)은 판정할 수 없으므로 가지 않은 길로 보지 않는다 */
  neverReached(w) { return !!w && w.status === 'CANCELLED' && w.reached_at === null; },
  // 진행 상황의 줄 차례 = 줄 옆에 보이는 시각의 차례(끝난 단계는 끝난 때, 아직 도는 단계는 시작한 때 — caseRecord 의 단계 줄 시각과 같은 규칙), 같은 순간이면 흐름 차례.
  // 전에는 시작 시각 차례였는데 줄 옆 시각은 끝난 때라, 16:42에 시작해 16:55에 반려된 승인 줄 뒤에 16:52 「승인 지연 알림」이 와서 시각이 거꾸로 읽혔다(2026-12-11)
  workitemOrder(view) {
    const rank = new Map(Object.entries(view?.flow_order || {}));
    const at = x => { const t = x ? Date.parse(x) : NaN; return Number.isFinite(t) ? t : 9e15; };
    const shown = w => at(w.end_date || w.start_date);
    return (a, b) => shown(a) - shown(b) || at(a.start_date) - at(b.start_date) || (rank.get(a.activity_id) ?? 9e9) - (rank.get(b.activity_id) ?? 9e9);
  },
  // 승인 전달(승인한 내용을 업무 시스템 · 설비로 넘기는 일)의 상태 — 단계 상태(PENDING = 보류)와 다른 축이라 이름표를 따로 둔다(W1-04)
  deliveryStates: { PENDING: '전달 대기', DELIVERED: '전달 완료', FAILED: '전달 실패', DISCARDED: '승인 폐기' },
  deliveryChip(value) { return this.chip(value, this.deliveryStates[value] || this.status(value), { PENDING: 'warning', DELIVERED: 'success', FAILED: 'danger', DISCARDED: 'neutral' }[value]); },
  status(value) { return this.states[value] || value || "–"; },
  toneOf(value) { for (const [tone, list] of Object.entries(this.tones)) if (list.includes(value)) return tone; return 'neutral'; },
  /* 상태 알약(디자인기준 4-5 — portal-kit.css .tag): 점 없는 알약. 색은 2-2의 다섯 상태뿐이다.
     tone은 neutral(보통) · accent(진행 중) · success(정상 · 완료) · warning(주의) · danger(실패 · 멈춤) · mine(내가 할 일이 있을 때만)으로 받아 data-tone으로 바꾼다. 보통은 속성이 없다.
     어디서 쓰는가: 상세 머리의 이름 바로 뒤 · 목록 줄의 오른쪽 끝 · 카드 머리 줄의 이름 뒤. 예: UI.chip('FAILED') · UI.chipText('내가 할 일 2', 'mine') */
  toneAttr(tone) { const t = { accent: 'run', success: 'ok', warning: 'warn', danger: 'danger', mine: 'mine' }[tone]; return t ? ` data-tone="${t}"` : ''; },
  chip(value, label, tone) {
    return `<span class="tag"${this.toneAttr(tone || this.toneOf(value))} data-status="${esc(value || '')}">${esc(label != null ? label : this.status(value))}</span>`;
  },
  chipText(label, tone = 'neutral') { return `<span class="tag"${this.toneAttr(tone)}>${esc(label)}</span>`; },

  /* ---------- 경보 패턴 이름(감지기 · 업무 경보 · 인터록 트립 코드 → 사람 말). 포털 전체가 이 표 하나를 쓴다 ---------- */
  // 경보 패턴 코드 → 이름: 그래프(AnomalyPattern.name)가 정본 — agent /api/ontology/patterns를 한 번 읽어 채운다(화면 사본 없음, G3b-8)
  patterns: {}, patternsError: '',
  async loadPatterns() {
    try {
      const list = await getJ(API.agent + '/api/ontology/patterns');
      this.patterns = Object.fromEntries(requireList(list, '이상 패턴 목록').filter(p => p.code && p.name).map(p => [p.code, this.words(p.name)]));
      this.patternsError = ''; this.namesVersion += 1;   // 이름이 바뀌었으니 서명에 namesVersion을 쓰는 화면이 다시 그린다
    } catch (e) {
      this.patternsError = e.message;
      console.error('이상 패턴 이름을 읽지 못했습니다', e);
      if (this.toast) this.toast(`이상 패턴 이름을 읽지 못해 영문 코드가 보일 수 있습니다(${e.message}) — 10초 뒤 다시 읽습니다`, { tone: 'neg', timeout: 8000 });
      setTimeout(() => this.loadPatterns(), 10000);
    }
  },
  // 표에 없는 코드(PBL에서 학생이 만든 경보 등)는 지어내지 않고 원래 코드를 그대로 둔다
  patternName(code) { return code ? this.patterns[code] || this.idText(code) : ''; },
  // 이상 패턴 고르기 칸의 선택지(규칙 판단 · 조건별 손익 · 정답표가 함께 쓴다). 서버가 줄마다 판단할 수 있는지(judgeable)와 못 하는 까닭(reason)을 준다 —
  // 화면이 짐작하지 않고 그 칸으로 가른다: 판단할 수 있는 패턴이 먼저, 판단할 수 없는 패턴은 묶음 아래에(고르면 patternWhy의 까닭이 칸 아래에 보인다)
  patternOptions(list, selected) {
    const opt = p => `<option value="${esc(p.code)}"${p.code === selected ? ' selected' : ''}>${esc(this.words(p.name))}${p.failureModes && p.failureModes.length ? ' → ' + esc(p.failureModes.join(', ')) : ''}</option>`;
    const ok = (list || []).filter(p => p.judgeable !== false), no = (list || []).filter(p => p.judgeable === false);
    return ok.map(opt).join('') + (no.length ? `<optgroup label="원인 진단 대상이 아님">${no.map(opt).join('')}</optgroup>` : '');
  },
  patternWhy(list, code) { const p = (list || []).find(x => x.code === code); return p && p.judgeable === false ? p.reason || '이 이상 패턴은 원인을 진단할 수 없습니다' : ''; },

  /* ---------- 수행 주체 (명칭표 "행위자") ---------- */
  // 시스템(sys:* · actr:* · 감지기) 이름은 plainWords W.system 한 길(W2-03 — 「정비 시스템」/「정비 관리」 두 벌이었다) — 그래프 id의 이름은 names.json(portal_names.PLAIN). 여기는 사람 역할 · 수행 갈래만
  performers: { agent: 'AI 에이전트', 'role:operator': '운전원', operator: '운전원', 'role:prod-mgr': '생산관리자', 'role:maint-mgr': '설비보전팀장',
    'role:plant-mgr': '공장장', 'role:quality-mgr': '품질팀장', 'role:purchasing-mgr': '구매팀장', 'role:purchasing': '구매 담당', plc: '설비', process: '시스템',
    cliagents: 'AI 에이전트', human: '담당자', result: '시스템' },
  // 시드의 기본 AI 수행자 이름(제품 이름이 붙음)은 화면에서 「인공지능 에이전트」 — 처리 기록 · 그래프의 실행 주체 노드(id가 다름)도 같은 이름이라 이름으로 본다
  // 사람 이름은 내 작업함이 사람 목록을 읽으면 performers에 채운다(inbox.js). 읽기 전 · 못 읽은 사람 id는 원래 id(user:…)를 보이지 않는다
  who(id) {
    if (id == null || id === '') return '–';
    if (this.performers[id]) return this.performers[id];
    if (/^(sys|actr|sen):/.test(id) || id === 'detector') return window.hydWords.system(id);
    return /^user:/.test(id) ? '담당자 (이름 확인 안 됨)' : /^agent:/.test(id) ? 'AI 에이전트' : id;
  },
  roleName(id, definition) { return (definition?.roles || []).find(r => r.endpoint === id)?.name || this.who(id); },
  // 담당자 값: 쓰는 사람은 늘 담당자 한 명이다(inbox.js 머리말). 담당자 id는 숨은 칸에 실어 보내고 화면에는 아무것도 그리지 않는다(못 읽었을 때만 까닭 한 줄).
  // attrs는 입력 요소의 속성 원문(id="rwBy" · data-retry-by 등) — 읽는 코드는 그대로 .value를 읽는다.
  actorInput(attrs, value, extra = '') {
    const m = window.hydInbox?.me?.();
    if (m) return `<input type="hidden" ${attrs} value="${esc(m.id)}">`;      // 화면에 칸을 그리지 않는다 — 쓰는 사람이 한 명이라 보일 정보가 없다
    // 서버는 사람 행동을 등록된 담당자(user:…)로만 받는다 — 자유 글 칸을 두지 않는다(W1-08)
    return `<input type="hidden" ${attrs} value=""><span class="muted" data-tone="danger" role="alert" data-pick-me>담당자 정보를 읽지 못했습니다. 화면을 새로 고치세요.</span>`;
  },
  // 요청 id(같은 요청을 다시 보낼 때 서버가 알아보는 번호). 포털은 127.0.0.1 에만 열리므로(compose.yaml) 늘 보안 문맥 — randomUUID가 있다
  uuid() { return window.crypto.randomUUID(); },
  // 서버가 영문으로 돌려주는 거절 사유 → 학생이 읽을 한국어 한 줄(모르는 문구는 그대로 둔다)
  serverTexts: [
    [/^no such work item$/, '작업을 찾지 못했습니다 — 이미 처리됐거나 지워졌을 수 있습니다.'],
    // 입력 검사(422)의 프레임워크 기본 문구 — 2026-10-25 수업 한 바퀴: [다시 평가] 긴 사유에 「String should have at most 2000 characters」가 그대로 보였다
    [/^String should have at most (\d+) characters?$/, m => `${m[1]}자 이하로 줄여 적으세요.`],
    [/^String should have at least (\d+) characters?$/, m => `${m[1]}자 이상 적으세요.`],
    [/^Field required$/, '필수 항목을 입력하세요.'],
    [/^Input should be a valid (integer|number)/, '숫자를 입력하세요.'],
  ],
  // 422 detail 배열의 한 줄: 칸 이름(아는 것만 한국어 — 처리 건 변수의 화면 이름 var.* 와 같은 이름) + 번역한 문구
  validationText(x) {
    const key = (x && x.loc || []).slice(-1)[0];
    const field = ({ reason: '사유', by: '담당자', note: '메모', name: '이름' })[key] || this.terms['var.' + key];
    const text = this.serverText(x && x.msg || JSON.stringify(x));
    return field ? `${field}: ${text}` : text;
  },
  // 서버가 준 까닭 한 줄 → 화면 말: 알려진 영문 문구는 한국어로, 그 밖의 글은 경보 패턴 코드 · 정본 말을 화면 이름으로(words — 규칙 판단의 보류 글과
  // 조건별 손익의 같은 글이 같은 이름으로 보이게, 2026-11-24). 원문 id(rule:… 등)는 그대로 둔다 — 화면마다 그 id를 「이름」으로 감싸 보인다
  serverText(message) {
    const text = String(message ?? '');
    for (const [re, out] of this.serverTexts) { const m = re.exec(text.trim()); if (m) return typeof out === 'function' ? out(m) : out; }
    return this.words(text);
  },

  dateTime(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value || '–' : date.toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });
  },
  // 시각(시:분:초, 24시간) — 포털의 시각 형식 하나(처리 과정 · 처리 기록 · 결과 보고가 같은 꼴, W1-14)
  time(value) {
    if (value == null || value === '') return '–';   // new Date(null)은 1970년 0시 — 「09:00:00」을 지어 보이지 않는다
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value || '–' : date.toLocaleTimeString('en-GB', { hour12: false });
  },
  eventNames: {
    task_deferred: '진단 보류', task_reassessment_requested: '다시 평가 요청',
    GUIDE_SUBMITTED: '분석 결과 제출', GUIDE_APPROVED: '분석 결과 승인',
    DECISION_SUBMITTED: '조치 후보 제출', DECISION_APPROVED: '조치 승인', DECISION_DENIED: '승인 권한 부족', DECISION_REJECTED: '조치 반려',
    CMD_ISSUED: '설비에 명령', ACK_RECEIVED: '설비 응답', INCIDENT_CREATED: '사건 시작', INCIDENT_OPENED: '사건 시작', INCIDENT_CLOSED: '사건 종결',
    STATE_CHANGED: '상태 변경', REOBSERVE_DONE: '효과 확인 완료', ACK_DONE: '설비 응답 완료', ALERT_CLEARED: '경보 해제', CMD_PUBLISHED: '설비에 명령',
    MANUAL_INGESTED: '매뉴얼 등록', REOBSERVATION: '효과 확인', REOBSERVATION_EXTENDED: '효과 확인 연장', APPROVAL_CURRENT_CHECK: '승인 조건 재확인',
    SKILL_EDITED: '조치 방법 수정', SKILL_EXECUTED: '조치 실행', WORK_ORDER_CREATED: '정비 요청', EFFECT_ACKNOWLEDGED: '영향 확인 기록',
    INCIDENT_ENDED_BEFORE_ACTION: '조치 전 사건 종료', INCIDENT_REOPENED: '사건 다시 열림', ALERT_REPEATED: '같은 경보가 또 울림', ALERT_TAKEN_OVER: '새 처리 건이 경보를 이어받음', INCIDENT_AWAITING_CLEAR: '경보 해제 기다림', INCIDENT_ESCALATED: '책임자 확인으로 넘김', CLEAR_TIMEOUT: '경보 해제 시간 초과', TIMER_IGNORED: '이미 끝난 일의 타이머라 넘김', MANUAL_GOLDEN_REQUESTED: '매뉴얼 확인 질문 요청',
    INSTANCE_STARTED: '처리 건 시작', TASK_COMPLETED: '단계 완료', TASK_PENDING: '조건 미충족', TASK_REVIEW_REQUIRED: '새 판단 · 승인 필요', SELECT_TIMEOUT: '선택 시간 초과',
    task_started: '단계 시작', task_completed: '단계 완료', task_working: '진행', tool_usage_started: '도구 호출', tool_usage_finished: '도구 결과',
    human_asked: '사람에게 질문', human_response: '사람의 답변', task_cancelled: '단계 취소', error: '오류',
    '명령 검증 통과': '명령 검증 통과', '명령 거절': '명령 거절',
    ACK_REJECTED: '설비 명령 거절', GUIDE_REJECTED: '분석 결과 반려', WORK_ORDER_FAILED: '정비 요청 실패', SKILL_FAILED: '조치 실행 실패', SKILL_CREATED: '조치 방법 추가',   // A6
    AGENT_TASK_CLOSED: '에이전트 작업 닫음', MANUAL_ROLLED_BACK: '매뉴얼 되돌림', DDL_INGESTED: '업무 데이터 구조 등록', DDL_SOURCE_DRIFT: '업무 데이터 구조 변경 감지',
    INGEST_CLEARED: '업무 데이터 연결 해제', SCM_SOURCE_SYNCED: '공급망 원천 동기화',
  },
  eventName(name) { return this.eventNames[name] || this.states[name] || name || '–'; },
  // chips: optional pre-rendered small chips after the actor (A132: `결과 파일로 제출` on a task_completed whose result_source is file)
  // extra: optional pre-rendered fold before the raw fold (A147: 기업 거래의 `변경 전·후`)
  eventRecord({ time, name, actor = '', detail = '', raw, chips = '', extra = '' }) {
    // 실시간 줄(.line)과 같은 모양: 아이콘 + 굵은 한 문장 + 보조 줄(누가 · 무엇) + 오른쪽 시각. 원문은 그 아래 접기
    const sub = [actor ? esc(this.who(actor)) : '', detail ? esc(detail) : ''].filter(Boolean).join(' · ');
    return `<article class="event-record"><div class="line">${this.icon('circle-dot')}<span class="line-text"><b>${esc(this.eventName(name))}</b>${chips ? `<span class="line-chips">${chips}</span>` : ''}${sub ? `<span class="line-sub">${sub}</span>` : ''}</span><time class="line-time num" title="${esc(this.dateTime(time))}">${esc(this.time(time))}</time></div>${extra}${raw ? this.raw(raw) : ''}</article>`;
  },
  /* ---------- 공통 부품 — 키트(vendor/basecoat)와 portal-kit.css의 마크업을 낸다(디자인기준 4절). 함수 이름 · 인자 · 반환 꼴은 화면 모듈이 부르던 그대로다 ---------- */
  // card: 제목 · 보조 한 줄 · (오른쪽) 뱃지와 단추 · 핵심 값 · 본문
  // (디자인기준 4-15) 머리 줄: 이름 · 상태 알약(chips) · 오른쪽 끝 「…」(actions) → 본문 → 아래 고정 줄(foot — 위 선 하나, 오른쪽 끝에 다른 화면 링크 UI.goLink)
  card({ title, chips = '', value = '', sub = '', body = '', cls = '', actions = '', attrs = '', foot = '' }) {
    const side = actions ? `<div class="card-action">${actions}</div>` : '';
    return `<div class="card${cls ? ' ' + cls : ''}" ${attrs}>` +
      (title || sub || chips || side ? `<header>${title ? `<h3>${title}</h3>` : ''}${chips}${side}${sub ? `<p>${sub}</p>` : ''}</header>` : '') +
      (value || body ? `<section>${value ? `<div class="stat-value num">${value}</div>` : ''}${body}</section>` : '') + (foot ? `<footer>${foot}</footer>` : '') + '</div>';
  },
  // field: 이름표 위 · 입력 아래 · 필수 * · 도움말 또는 오류 한 줄. 입력 요소에 클래스가 없으면 키트의 것(input · textarea · select)을 붙인다
  kitInput(html) {
    return String(html).replace(/<(input|textarea|select)\b(?![^>]*\bclass=)([^>]*)>/, (all, tag, rest) =>
      tag === 'input' && /\btype="(checkbox|radio|range|file|hidden)"/.test(rest) ? all : `<${tag} class="${tag}"${rest}>`);
  },
  field({ label, input, hint = '', required = false, cls = '', error = '' }) {
    // 이름표는 늘 입력 칸과 이어진다(for/id). 입력에 id가 없으면 이름표와 그 칸의 data-* 로 정한 id를 붙인다 — 다시 그려도 같은 id 라 HTML이 달라지지 않는다
    let inputId = /(?:^|\s)id="([^"]+)"/.exec(input)?.[1];
    if (!inputId && /<(input|select|textarea)\b/.test(input)) {
      const seed = String(label) + '|' + ((/\sdata-[\w-]+="[^"]*"/.exec(input) || [''])[0]);
      let h = 0; for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
      inputId = 'fld-' + h.toString(36);
      input = String(input).replace(/<(input|select|textarea)\b/, `<$1 id="${inputId}"`);
    }
    // 도움말 · 오류 줄의 field-hint · field-error는 모양이 아니라 찾는 이름이다(flows.js idField가 도움말을 바꿔 쓴다)
    return `<div role="group" class="field${cls ? ' ' + cls : ''}"${error ? ' data-invalid' : ''}><label${inputId ? ` for="${inputId}"` : ''}>${esc(label)}${required ? ' <span aria-hidden="true">*</span>' : ''}</label>${this.kitInput(input)}${error ? `<p class="field-error" role="alert">${esc(error)}</p>` : hint ? `<p class="field-hint">${esc(hint)}</p>` : ''}</div>`;
  },
  // 폼의 한 묶음: 제목(legend) + 입력 격자
  section(title, body, cls = '') { return `<fieldset class="fieldset${cls ? ' ' + cls : ''}">${title ? `<legend>${esc(title)}</legend>` : ''}<div role="group">${body}</div></fieldset>`; },
  // 폼 아래의 단추 줄: (왼쪽) 못 한 까닭 한 줄 · (오른쪽) 단추
  actions(body, msg = '') { return `<footer class="form-foot">${msg ? `<span class="muted" data-tone="danger" role="status">${esc(msg)}</span>` : ''}${body}</footer>`; },
  /* 긴 문장을 결론 한 마디(lead)와 이어지는 근거(rest)로 가른다 — 글은 빼지 않는다. 가르는 자리는 괄호 밖의 첫 「 (」 · 「 — 」 · 「. 」이고(앞머리 12자는 건너뛴다),
     문장이 min 자보다 짧거나 가를 자리가 없으면 통째로 lead 다. 처리 건의 결과 카드와 진행 상황이 같은 규칙으로 쓴다 */
  leadRest(text, min = 90) {
    const whole = String(text || '');
    if (whole.length <= min) return [whole, ''];
    let depth = 0, cut = -1;
    for (let i = 0; i < whole.length && cut < 0; i++) {
      const c = whole[i];
      if (i >= 12 && depth === 0 && (whole.startsWith(' (', i) || whole.startsWith(' — ', i) || whole.startsWith('. ', i))) cut = i;
      else if (c === '(') depth++;
      else if (c === ')') depth = Math.max(0, depth - 1);
    }
    return cut > 0 ? [whole.slice(0, cut), whole.slice(cut).replace(/^(\s—\s|\.\s|\s)/, '')] : [whole, ''];
  },
  /* 긴 글을 문장마다 가른다 — 받는 사람이 하나씩 확인해야 하는 글(인계안 요약)이 아홉 줄 한 덩어리면 읽다가 놓친다. 글은 빼지도 고치지도 않는다. 가르는 자리는 줄바꿈과 한글 뒤의 마침표 · 물음표뿐이다
     (「12. 23. 23:19」 · 「182.42」의 점은 문장 끝이 아니다) */
  sentences(text) { return String(text || '').split(/(?<=[가-힣)」’”][.?!])\s+|\s*\n\s*/).filter(Boolean); },
  // fold: 요약 한 줄 + 꺾쇠. 옛 크기 이름(small)은 받지 않는다 — 접기의 모양은 하나다
  fold(summary, body, { open = false, cls = '' } = {}) {
    const extra = cls.split(/\s+/).filter(c => c && c !== 'small').join(' ');
    return `<details class="fold${extra ? ' ' + extra : ''}" ${open ? 'open' : ''}><summary>${summary}</summary><div class="fold-body">${body}</div></details>`;
  },
  /* longText: 긴 글 접기(디자인기준 4-9, 본: process-gpt-lite InstanceHeader) — 140px까지 보이고 아래가 흐려지며, 아래 가운데의 둥근 꺾쇠 단추로 펼치고 다시 접는다.
     무엇을: 이미 만든 HTML(마크다운으로 그린 글 · 문단 · 목록)을 받아 그대로 넣는다. 글이 140px 안에 다 들어가면 흐림도 단추도 없다(브라우저에서 잰다 — 아래 fitLongText).
     어디서 쓰는가: 스킬 문서 · 결과 보고 원문 · 조치 방법의 적용 규칙처럼 긴 글이 있던 그 자리. 짧은 묶음을 접는 것은 UI.fold 다.
     예: UI.longText(`<div class="prose">${html}</div>`) · 다시 그려도 펼친 채로 두려면 UI.longText(html, { key: 'skill-doc' })와 UI.swap 대신 data-k로 찾는다 */
  longText(html, { open = false, key = '', cls = '' } = {}) {
    if (!html) return '';
    return `<div class="longtext${cls ? ' ' + cls : ''}" data-longtext${key ? ` data-k="${esc(key)}"` : ''}${open ? ' data-open' : ''}><div class="longtext-body">${html}</div>` +
      `<button type="button" class="longtext-toggle" data-longtext-toggle aria-expanded="${open}" aria-label="${open ? '접기' : '전체 보기'}">${this.icon('chevron-down')}</button></div>`;
  },
  // 긴 글 접기의 글이 한도(140px) 안에 다 들어가는지 재서, 들어가면 data-fits를 붙인다(흐림 · 단추 없음). 가려진 화면에서는 높이가 0 이라 잴 수 없다 — 크기가 생길 때 다시 잰다
  fitLongText(root = document) {
    if (typeof ResizeObserver === 'undefined') return;
    this.longWatch = this.longWatch || new ResizeObserver(entries => entries.forEach(en => {
      const body = en.target, box = body.parentElement; if (!box || !body.isConnected) return;
      if (!body.scrollHeight) return;                                    // 가려져 있다
      const limit = 140, was = box.hasAttribute('data-fits');
      // 펼친 채로는 한도 안인지 알 수 없다 — 글의 온 높이(scrollHeight)로 판정한다
      const fits = body.scrollHeight <= limit + 1;
      if (fits !== was) box.toggleAttribute('data-fits', fits);
    }));
    root.querySelectorAll('[data-longtext] > .longtext-body').forEach(b => { if (!b.dataset.watched) { b.dataset.watched = '1'; this.longWatch.observe(b); } });
  },
  /* 주기적으로 다시 그리는 자리(처리 건의 복구 묶음 — 2초마다)의 HTML 바꾸기: 사람이 펴거나 접은 접기는 다시 그려도 그대로 둔다.
     접기의 열쇠는 data-k, 없으면 요약 줄의 첫 글. 처음 나오는 접기만 그 HTML의 open을 따른다. 전에는 다시 그릴 때마다 기본값으로 돌아가 학생이 연 [다시 수행]이 2초 안에 닫혔다 */
  swap(host, html) {
    const key = d => d.dataset.k || (d.querySelector('summary')?.firstChild?.textContent || '').trim();
    const open = new Map([...host.querySelectorAll('details')].map(d => [key(d), d.open]));
    host.innerHTML = html;
    host.querySelectorAll('details').forEach(d => { const k = key(d); if (open.has(k)) d.open = open.get(k); });
  },
  /* empty: 빈 상태 하나(디자인기준 4-10, 본: process-gpt-lite) — 한 덩어리 문장 + 그 일을 하는 단추 하나(있으면). 아이콘 상자와 굵은 제목을 그리지 않는다.
     문장은 「무엇이 아직 없는지 + 어떻게 하면 생기는지」다: 제목(title)과 설명(sub)을 한 문단으로 잇는다. 부르는 법은 그대로 둘이다
       empty({ title, sub, action, cls, attrs }) — action = { label, tab }(그 화면으로 간다) | { label, attrs, icon }(그 화면이 받는 단추) | 이미 만든 단추 HTML. icon은 받되 그리지 않는다
       empty(제목, 설명, cls) — 목록 · 절 안의 「아직 없음」 한 줄
     어디서 쓰는가: 그 목록 · 결과가 올 자리 */
  empty(title, sub = '', cls = '') {
    const o = title && typeof title === 'object' ? title : { title, sub, cls };
    const a = o.action;
    const button = !a ? '' : typeof a === 'string' ? a
      : `<button type="button" class="btn" data-variant="outline" data-size="sm" ${a.tab ? `data-go-tab="${esc(a.tab)}"` : a.attrs || ''}>${a.icon ? this.icon(a.icon) : ''}${esc(a.label)}${a.tab ? this.icon('arrow-right') : ''}</button>`;
    const head = String(o.title ?? '').trim(), rest = String(o.sub ?? '').trim();
    const text = head && rest ? head + (/[.?!…]$/.test(head) ? ' ' : '. ') + rest : head || rest;
    return `<section class="empty${o.cls ? ' ' + o.cls : ''}"${o.attrs ? ' ' + o.attrs : ''}><p>${esc(text).replace(/\[[^\]]{1,20}\][가-힣]*/g, m => `<span class="nowrap">${m}</span>`)}</p>${button ? `<footer>${button}</footer>` : ''}</section>`;
  },
  // emptyGo: 빈 화면 + 다음 할 일로 가는 단추 하나(tab = 화면 이름, index.html의 view-<이름>). 「없음」에서 끝나지 않고 무엇을 하면 채워지는지로 잇는다
  emptyGo(title, sub, tab, label, cls = '') { return this.empty({ title, sub, cls, action: { label, tab } }); },

  /* ---------- 날것의 데이터를 보이는 한 가지 방식 — 화면은 JSON.stringify와 <pre> 를 직접 쓰지 않고 이 셋만 쓴다 ----------
     raw(값)  원문 판(디자인기준 4-20): 늘 접힌 한 줄(「원문 · JSON · 7,357자」). 펼치면 밝은 코드 상자 + 복사 단추. JSON은 들여쓴 접히는 나무로 보인다 — 이름마다 한국어 이름표(hydWords.fieldName)와
              원래 키가 나란히, 둘째 깊이까지 펼쳐 있고 더 깊은 것은 눌러 편다(아래 jsonTree). JSON이 아닌 글(질의문 · XML)은 구문 강조한 글 그대로. 복사는 늘 원문 글 전체다.
     id(값)   번호 · 해시 조각: 고정폭 조각, 누르면 복사. 해시 · UUID는 앞 8자만 보이고 전체는 툴팁에. 본문 문장 안에 넣지 않는다(줄 끝이나 이름–값 줄에 둔다).
     code(글) 조건식 · 질의문 · 파일 이름: 꺾지 않는 한 줄(넘치면 가로 스크롤). */
  rawText(value) {
    if (value == null) return { text: '', lang: '' };
    if (typeof value !== 'string') return { text: JSON.stringify(value, null, 2), lang: 'json' };
    const t = value.trim();
    if (/^[\[{]/.test(t)) { try { return { text: JSON.stringify(JSON.parse(t), null, 2), lang: 'json' }; } catch (_) { /* JSON이 아니면 받은 글 그대로 */ } }
    return { text: value, lang: '' };
  },
  rawLangs: { json: 'JSON', cypher: 'Cypher', sql: 'SQL', xml: 'XML', yaml: 'YAML', python: 'Python', bash: '명령' },
  // title: 접기 머리의 이름(글). lang: json이 아닌 글의 종류(cypher · sql …). mask: 이 PC 경로 · 모델 이름을 가린다. attrs: details에 붙일 속성(data-k 등)
  raw(value, { title, lang, open = false, attrs = '', mask = false } = {}) {
    const r = this.rawText(value), kind = lang || r.lang, text = mask ? this.mask(r.text) : r.text;
    if (!text) return '';
    return `<details class="fold raw"${attrs ? ' ' + attrs : ''}${open ? ' open' : ''}><summary>${esc(title || this.t('raw'))}<span class="muted num">${kind ? esc(this.rawLangs[kind] || kind) + ' · ' : ''}${Array.from(text).length.toLocaleString('ko-KR')}자</span></summary>` +
      `<div class="fold-body raw-body"><button type="button" class="btn raw-copy" data-variant="ghost" data-size="icon-sm" data-raw-copy aria-label="${esc(this.acts.copy[0])}" data-tooltip="${esc(this.acts.copy[0])}" data-side="left">${this.icon(this.acts.copy[1])}</button>` +
      `<pre class="code"${kind ? ` data-lang="${esc(kind)}"` : ''}><code>${esc(text)}</code></pre></div></details>`;
  },
  // 해시 · UUID(사람이 읽을 수 없는 번호)는 앞 8자 + …, 사람이 읽는 번호(WO-1114-… · ALT-…)는 그대로
  idShort(value) {
    const s = String(value ?? '').replace(/^sha256:/, '');
    return /^[0-9a-f]{16,}$/i.test(s) || /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-/i.test(s) ? s.slice(0, 8) + '…' : s;
  },
  id(value, { label = '' } = {}) {
    const s = String(value ?? ''); if (!s) return '';
    return `<button type="button" class="idc" data-id-copy="${esc(s)}" title="${esc(s)}" aria-label="${esc((label ? label + ' ' : '') + s + ' ' + this.acts.copy[0])}">${label ? `<span>${esc(label)}</span>` : ''}${esc(this.idShort(s))}</button>`;
  },
  code(text) { return text == null || text === '' ? '' : `<code class="codeline">${esc(text)}</code>`; },
  /* jsonTree(값) → 요소: JSON 원문을 읽는 나무(디자인기준 4-20). UI.raw의 원문 판을 펼칠 때 쓰인다(화면 모듈이 직접 부를 일은 없다).
     줄 하나 = 이름표 + 값. 이름표는 화면 사전에 있는 키면 한국어 이름 뒤에 원래 키를 작게, 없는 키면 원래 키 그대로다(지어내지 않는다). 배열의 줄은 차례 번호.
     객체 · 배열은 접히는 마디(「{3}」 · 「[12]」 — 든 것의 수)이고 둘째 깊이까지 펼쳐 있다. 닫힌 마디의 안쪽은 처음 펼 때 그린다. 한 마디에 줄이 100을 넘으면 100개씩 더 보인다 */
  jsonTree(value) {
    const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
    const label = (key, inArray) => {
      const box = document.createDocumentFragment();
      if (inArray) { box.append(el('span', 'jt-raw num', String(key + 1))); return box; }
      const known = typeof window !== 'undefined' && window.hydWords && window.hydWords.fieldName ? window.hydWords.fieldName(key) : '';
      if (known && known !== key && known !== String(key).replace(/_/g, ' ')) { box.append(el('span', 'jt-k', known), el('code', 'jt-raw', key)); }
      else box.append(el('span', 'jt-k', key));
      return box;
    };
    const fill = (host, v, depth) => {
      const entries = Array.isArray(v) ? v.map((x, i) => [i, x]) : Object.entries(v), inArray = Array.isArray(v), STEP = 100;
      const draw = from => {
        entries.slice(from, from + STEP).forEach(([k, x]) => host.append(node(k, x, depth, inArray)));
        if (entries.length > from + STEP) {
          const more = el('button', 'jt-more', `나머지 ${(entries.length - from - STEP).toLocaleString('ko-KR')}개 더 보기`); more.type = 'button';
          more.addEventListener('click', () => { more.remove(); draw(from + STEP); }); host.append(more);
        }
      };
      draw(0);
    };
    const node = (key, v, depth, inArray) => {
      if (v !== null && typeof v === 'object') {
        const d = el('details', 'jt-n'), sum = el('summary'), kids = el('div', 'jt-ch'), n = Array.isArray(v) ? v.length : Object.keys(v).length;
        sum.append(label(key, inArray), el('span', 'jt-c num', Array.isArray(v) ? `[${n}]` : `{${n}}`)); d.append(sum, kids);
        const open = () => { if (!kids.dataset.done) { kids.dataset.done = '1'; fill(kids, v, depth + 1); } };
        if (depth < 1 && n) { d.open = true; open(); } else d.addEventListener('toggle', () => { if (d.open) open(); });
        return d;
      }
      const row = el('div', 'jt-l'), val = el('span', 'jt-v', typeof v === 'string' ? JSON.stringify(v) : String(v));
      val.dataset.t = v === null ? 'null' : typeof v; row.append(label(key, inArray), val); return row;
    };
    const root = el('div', 'code jt'); root.setAttribute('data-json-tree', '');
    fill(root, value, 0);
    return root;
  },

  /* ---------- 동작 이름과 아이콘의 사전 — 같은 동작은 모든 화면에서 같은 이름 · 같은 아이콘이다 ----------
     reload 서버에서 다시 읽는다 · reset 내가 만든 것을 지우고 기준으로(관리 › 내 설정 한 곳) · revert 시험값을 비우고 기준 결과로 · cancel 폼을 닫는다 · save 저장
     · remove 지운다 · run 실행 · 계산 · send 사람이 적은 것을 보낸다 · load 파일을 불러온다 · export 파일로 받는다 · add 새로 만든다 · copy 복사 · repair 설비 복구 · plantReset 가상 설비를 정상 운전점으로 */
  acts: {
    reload: ['다시 읽기', 'refresh-cw'], reset: ['기준으로 되돌리기', 'rotate-ccw'], revert: ['원래대로', 'rotate-ccw'], cancel: ['취소', ''], save: ['저장', 'check'],
    remove: ['지우기', 'trash-2'], run: ['실행', 'play'], send: ['보내기', 'send'], load: ['불러오기', 'upload'], export: ['파일 받기', 'download'], add: ['추가', 'plus'],
    copy: ['복사', 'copy'], repair: ['복구', 'wrench'], plantReset: ['설비 초기화', 'power'], more: ['더 보기', 'ellipsis'],
  },
  // 단추 속 내용(아이콘 + 이름). label을 주면 이름만 바꾼다(「채점 실행」 · 「파일 받기」처럼 무엇을 하는지 붙일 때) — 아이콘은 사전의 것이다
  actHtml(key, label) { const a = this.acts[key]; if (!a) throw new Error(`UI.actHtml: 모르는 동작 '${key}' — ${Object.keys(this.acts).join(' · ')} 중 하나`); return (a[1] ? this.icon(a[1]) : '') + esc(label || a[0]); },
  // 단추 하나: variant를 주지 않으면 주 단추. attrs는 id · data-* · disabled 등 속성 원문, submit은 폼을 보내는 단추
  btn(key, { label, variant = '', size = '', attrs = '', submit = false } = {}) {
    return `<button type="${submit ? 'submit' : 'button'}" class="btn"${variant ? ` data-variant="${variant}"` : ''}${size ? ` data-size="${size}"` : ''}${attrs ? ' ' + attrs : ''}>${this.actHtml(key, label)}</button>`;
  },
  // 「내가 만든 것을 지운다」(되돌리기)는 관리 › 내 설정 한 곳에만 있다 — 다른 화면은 단추의 사본을 두지 않고 이 한 줄로 그곳에 보낸다(configBundle.js가 범위를 골라 연다)
  resetLink(scope, what) { return `<p class="muted pane-foot reset-link">${esc(what)} 지우려면 <a href="#/admin" data-go-reset="${esc(scope)}">관리 › 내 설정에서 ${esc(this.acts.reset[0])}</a></p>`; },
  // 폼 끝: 늘 [취소 outline] [저장 주 단추] 오른쪽 맞춤. primary는 주 단추 HTML(UI.btn), cancelAttrs는 취소 단추의 속성 원문(주지 않으면 취소 단추 없음), msg는 왼쪽 한 줄
  formFoot(primary, { cancelAttrs = '', cancelLabel, msg = '', msgAttrs = '' } = {}) {
    return `<footer class="form-foot"><span class="muted" role="status"${msgAttrs ? ' ' + msgAttrs : ''}>${msg}</span>${cancelAttrs ? this.btn('cancel', { label: cancelLabel, variant: 'outline', attrs: cancelAttrs }) : ''}${primary}</footer>`;
  },
  // 더 보기 메뉴(키트 dropdown-menu): 자주 쓰지 않는 동작을 넣는다. items = [{ act, label, icon, attrs, danger }] — act를 주면 이름 · 아이콘은 사전의 것
  moreMenu(id, items, { size = 'icon', side = 'left' } = {}) {
    const rows = items.filter(Boolean).map(it => { const a = it.act ? this.acts[it.act] : null;
      return `<div role="menuitem" tabindex="-1"${it.attrs ? ' ' + it.attrs : ''}>${this.icon(it.icon || (a && a[1]) || 'circle')}${esc(it.label || (a && a[0]) || '')}</div>`; }).join('');
    if (!rows) return '';
    return `<div class="dropdown-menu" id="${esc(id)}"><button type="button" class="btn" data-variant="outline" data-size="${size}" id="${esc(id)}-trigger" aria-haspopup="menu" aria-controls="${esc(id)}-menu" aria-expanded="false" aria-label="${esc(this.acts.more[0])}" data-tooltip="${esc(this.acts.more[0])}" data-side="${side}">${this.icon(this.acts.more[1])}</button>` +
      `<div id="${esc(id)}-popover" data-popover aria-hidden="true" data-align="end"><div role="menu" id="${esc(id)}-menu" aria-labelledby="${esc(id)}-trigger">${rows}</div></div></div>`;
  },
  /* ---------- 화면 머리 정본: 제목 + 한 문장(한 줄) | 오른쪽에 보조 outline 0~1 · 주 단추 0~1 · ⋯ 더 보기 ----------
     tab = 화면 이름(제목은 nav.<tab> 한 곳에서 온다). sub = 이 화면에서 무엇을 하는지 한 문장. tools = 오른쪽 도구 HTML. more = 더 보기 메뉴 항목(다시 읽기는 여기에 둔다).
     거르기 묶음 단추와 상태 알약은 머리에 두지 않는다(거르기는 목록 바로 위, 살아 있음 표시는 위 막대와 메뉴 줄 아래).
     index.html의 화면은 자리만 적는다: <div data-page-head="화면" data-sub="한 문장" data-head-more="동작:단추 id, …">도구 HTML</div> — 아래 fillPageHeads가 같은 함수로 그린다. */
  pageHead(tab, { sub = '', tools = '', more = [] } = {}) {
    const menu = this.moreMenu(tab + 'HeadMore', more);
    return `<div class="page-head"><div><h1>${esc(this.t('nav.' + tab))}</h1>${sub ? `<p>${esc(sub)}</p>` : ''}</div>${tools || menu ? `<div class="page-tools">${tools}${menu}</div>` : ''}</div>`;
  },
  fillPageHeads(root = document) {
    root.querySelectorAll('[data-page-head]').forEach(n => {
      const more = (n.dataset.headMore || '').split(',').map(s => s.trim()).filter(Boolean).map(s => { const [act, id] = s.split(':'); return { act, attrs: `id="${esc(id)}"` }; });
      n.outerHTML = this.pageHead(n.dataset.pageHead, { sub: n.dataset.sub || '', tools: n.innerHTML.trim(), more });
    });
  },
  /* ---------- 조치 후보 표 한 부품(.opts) — 처리 건 · 규칙 판단 · 조건별 손익 · 시험 비교가 같은 표를 쓴다 ----------
     칸: 순위 · 조치(이름 굵게, 코드는 뒤에 작게, 둘째 줄에 진 까닭) · 종류 · 점수(소수 둘째, + 부호 없음) · 막대 · 승인 역할 + 화면마다 더하는 칸(opt.extra — 손익 · A/B).
     값이 하나도 없는 칸(종류 · 점수 · 승인 역할)은 그리지 않는다.
     rows = [{ rank, name, code, kind, score, role, note, pick(고른 줄), out(제외된 줄), attrs, extra: [칸 HTML…],
               lead(순위 칸 대신 넣을 HTML — 고르기 칸), forId(이름을 누르면 고를 입력의 id), nameHtml(이름 뒤에 붙일 HTML), noteHtml(둘째 줄 HTML), scoreHtml(점수 칸 HTML — 「제외」 · 바뀐 값) }] */
  optionsTable(rows, { extra = [], lead = '', scoreLabel, cls = '', attrs = '' } = {}) {
    const has = k => rows.some(r => r[k] != null && r[k] !== '');
    const kind = has('kind'), score = has('score') || has('scoreHtml'), role = has('role');
    const nums = rows.filter(r => !r.out).map(r => Math.abs(Number(r.score))).filter(Number.isFinite), max = Math.max(0, ...nums), bar = score && max > 0;
    const fmt = v => Number.isFinite(Number(v)) ? Number(v).toFixed(2) : esc(v);
    const th = (label, c = '') => `<th${c ? ` class="${c}"` : ''}>${label}</th>`;
    const head = th(lead ? `<span class="sr-only">${esc(lead)}</span>` : '<span class="sr-only">순위</span>', 'opts-rank') + th(esc(this.t('candidate'))) + (kind ? th(esc(this.t('skill.kind'))) : '') +
      (score ? th(esc(scoreLabel || this.t('card.score')), 'num') + (bar ? th('', 'opts-bar') : '') : '') + (role ? th(esc(this.t('card.approver'))) : '') + extra.map(x => th(esc(x.label), x.num ? 'num' : '')).join('');
    const body = rows.map(r => {
      const n = Math.abs(Number(r.score)), w = bar && !r.out && r.score != null && r.score !== '' && Number.isFinite(n) ? Math.min(100, Math.round(n / max * 100)) : 0;
      return `<tr${r.pick ? ' data-pick' : ''}${r.out ? ' data-out' : ''}${r.attrs ? ' ' + r.attrs : ''}><td class="opts-rank">${r.lead != null ? r.lead : `<span class="rank num">${esc(r.rank ?? '–')}</span>`}</td>` +
        `<td class="opts-name">${r.forId ? `<label for="${esc(r.forId)}"><b>${esc(r.name)}</b></label>` : `<b>${esc(r.name)}</b>`}${r.code ? `<span class="opts-code">${esc(r.code)}</span>` : ''}${r.nameHtml || ''}${r.noteHtml ? `<span class="opts-why">${r.noteHtml}</span>` : r.note ? `<span class="opts-why">${esc(r.note)}</span>` : ''}</td>` +
        (kind ? `<td>${r.kind ? `<span class="badge" data-variant="secondary">${esc(r.kind)}</span>` : ''}</td>` : '') +
        (score ? `<td class="num">${r.scoreHtml != null ? r.scoreHtml : r.score == null || r.score === '' ? '–' : fmt(r.score)}</td>` + (bar ? `<td class="opts-bar"><span class="bar"><i style="width:${w}%"></i></span></td>` : '') : '') +
        (role ? `<td class="opts-role">${esc(r.role ?? '')}</td>` : '') + (r.extra || []).map((x, k) => `<td${extra[k] && extra[k].num ? ' class="num"' : ''}>${x}</td>`).join('') + '</tr>';
    }).join('');
    return `<div class="table-container"${attrs ? ' ' + attrs : ''}><table class="opts${cls ? ' ' + cls : ''}"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
  },
  // tabs: 거르기 — 세그먼트(디자인기준 4-6, .seg): --muted 알약 안에서 고른 칸만 흰 알약. 목록을 줄일 때 목록 칸 맨 위에 둔다. items = [[key, label, count?]]
  tabs(items, active, attr = 'data-tab-key') {
    return `<div class="seg" role="group">${items.map(([k, l, n]) => `<button type="button" aria-pressed="${k === active}" ${attr}="${esc(k)}">${esc(l)}${n != null ? `<span class="num">${esc(n)}</span>` : ''}</button>`).join('')}</div>`;
  },
  // viewTabs: 보기 탭(디자인기준 4-6) — 내용이 통째로 바뀌는 하위 보기를 바꾸는 밑줄 탭(키트 .tabs — 고른 탭 표시와 화살표 키는 키트가 한다). 머리 아래 첫 줄에 둔다. 목록을 거르는 것은 tabs(.seg)다
  viewTabs(items, active, attr = 'data-tab-key', { label = '보기', id = '', small = false } = {}) {
    return `<div class="tabs view-tabs"${id ? ` id="${esc(id)}"` : ''}${small ? ' data-size="sm"' : ''}><nav role="tablist" aria-orientation="horizontal" aria-label="${esc(label)}">${items.map(([k, l, n]) =>
      `<button type="button" role="tab" aria-selected="${k === active}" tabindex="${k === active ? 0 : -1}" ${attr}="${esc(k)}">${esc(l)}${n != null ? `<span class="num">${esc(n)}</span>` : ''}</button>`).join('')}</nav></div>`;
  },
  // 코드에서 보기를 바꿨을 때(다른 화면이 이 보기를 열 때) 탭의 고른 표시를 맞춘다
  markViewTab(box, isActive) { box.querySelectorAll('[role="tab"]').forEach(b => { const on = !!isActive(b); b.setAttribute('aria-selected', String(on)); b.setAttribute('tabindex', on ? '0' : '-1'); }); },
  // paged list (A122 coordinator request): first `shown` rows, the selected row pinned on top when it is beyond them, one 더 보기 button
  PAGE: 20,
  page(items, shown, isSelected) {
    const head = items.slice(0, shown);
    const pinned = items.slice(shown).find(isSelected);
    return { rows: pinned ? [pinned, ...head] : head, rest: Math.max(0, items.length - shown), pinned: !!pinned };
  },
  // 「N개 더 보기」(디자인기준 4-14): 목록 묶음의 맨 아래에 두는 테두리 없는 글 단추. 숨은 개수를 문구에 넣는다. what = 무엇이 숨었는지(「처리 완료」 → 「처리 완료 12건 더 보기」), unit = 세는 말
  // 예: UI.moreButton(rest) · UI.moreButton(rest, 'data-done-more', { what: '처리 완료', unit: '건' })
  moreButton(rest, attr = 'data-more', { what = '', unit = '개' } = {}) { return rest > 0 ? `<button type="button" class="more-link" ${attr}>${what ? esc(what) + ' ' : ''}<span class="num">${rest}</span>${esc(unit)} ${esc(this.t('btn.more'))}</button>` : ''; },
  /* ---------- 디자인기준 4절의 작은 부품 — 화면 모듈은 마크업을 손으로 적지 않고 이 도우미를 쓴다 ----------
     goLink(tab, label)  다른 화면으로 가는 링크(4-3): 보조 글 + 「→」. 그 내용의 맨 끝(카드는 아래 고정 줄의 오른쪽 끝, 결과는 결과 맨 아래)에 둔다. 문장 안에 끼우지 않는다.
                         label을 주지 않으면 그 화면 이름. attrs로 data-* 를 더한다. 예: UI.goLink('instances', '처리 건에서 보기')
     scope(text)         범위 한 줄(4-22): 작은 정보 아이콘 + 한 문장. 그 범위가 걸리는 내용의 바로 아래에, 한 화면에 한 번. 예: UI.scope('가상 설비 3기의 지금 값으로 계산만 하고 실행하지 않습니다.')
     progress(done, total, { label })  진행 막대(4-12): 센 값으로만 채운다(시간으로 차오르게 하지 않는다). 상세 머리 보조 줄 아래. 예: UI.progress(3, 7, { label: '단계' })
     timeline(items)     단계 타임라인(4-11): items = [{ state: 'done'|'now'|'mine'|'fail'|'todo'|'skip', name, sub(누가 · 결론 한 마디 — 글), time(글), busy(기계가 지금 일하는 중), gateway(갈림길),
                         body(줄 아래 HTML — 지금 단계의 방금 한 일), attrs(줄에 붙일 속성 — 누르면 옆 판을 여는 data-*) }]. 처리 건의 진행 상황 · 문서 등록의 단계 · 실시간 단계 목록.
                         예: UI.timeline([{ state: 'done', name: '올리기', time: '10:02' }, { state: 'now', busy: true, name: 'AI 추출', sub: '절 3/8을 읽는 중' }, { state: 'todo', name: '검토' }])
     statCard(o)         숫자 카드(4-17): o = { label(설명), value(큰 숫자 — 글), unit, note(아래 한 줄), pill(오른쪽 위 상태 알약 HTML), tone('warn'|'danger'|'ok' — 숫자 색), tab(누르면 갈 화면),
                         go(아래 고정 줄의 링크 글 — tab이 있을 때), title(까닭 툴팁), attrs }. 성과 지표 요약 · 홈 단계 카드. 여럿은 <div class="stats"> 안에 둔다.
                         예: UI.statCard({ label: '진행 중인 처리 건', value: '2', unit: '건', pill: UI.chipText('내가 할 일 1', 'mine'), tab: 'instances', go: '처리 건' })
     settingRow(o)       설정 줄(4-16): o = { title(굵은 이름), desc(한 줄 설명), action(오른쪽 끝 동작 하나 — 단추 HTML), attrs }. 여럿은 <div class="settings"> 안에 둔다. 관리 › 내 설정 · 도구 연결의 비밀 값.
                         예: `<div class="settings">${UI.settingRow({ title: '내보내기', desc: '내가 만든 것을 파일 하나로 받습니다.', action: UI.btn('export', { variant: 'outline' }) })}</div>` */
  goLink(tab, label, attrs = '') { return `<a class="go" href="#/${esc(tab)}" data-go-tab="${esc(tab)}"${attrs ? ' ' + attrs : ''}>${esc(label || this.t('nav.' + tab))}</a>`; },
  scope(text) { return text ? `<p class="scope">${this.icon('info')}<span>${esc(text)}</span></p>` : ''; },
  progress(done, total, { label = '진행' } = {}) {
    const n = Math.max(0, Number(done) || 0), m = Math.max(0, Number(total) || 0), w = m ? Math.min(100, Math.round(n / m * 100)) : 0;
    return `<span class="pbar" role="progressbar" aria-label="${esc(label)}" aria-valuemin="0" aria-valuemax="${m}" aria-valuenow="${Math.min(n, m)}"><i style="width:${w}%"></i></span>`;
  },
  timeline(items) {
    const mark = { done: 'check', fail: 'x', mine: 'user' };
    return `<ol class="steps">${(items || []).map(it => `<li class="step" data-state="${esc(it.state || 'todo')}"${it.busy ? ' data-busy' : ''}${it.gateway ? ' data-kind="gateway"' : ''}${it.attrs ? ' ' + it.attrs : ''}>` +
      `<span class="step-mark">${mark[it.state] ? this.icon(mark[it.state]) : ''}</span><div class="step-main"><div class="step-head"><span class="step-title">${esc(it.name)}</span>${it.time ? `<time class="step-time">${esc(it.time)}</time>` : ''}</div>` +
      `${it.sub ? `<span class="step-sub">${esc(it.sub)}</span>` : ''}${it.body ? `<div class="step-body">${it.body}</div>` : ''}</div></li>`).join('')}</ol>`;
  },
  statCard({ label, value, unit = '', note = '', pill = '', tone = '', tab = '', go = '', title = '', attrs = '' }) {
    const tag = tab ? 'a' : 'div';
    return `<${tag} class="stat"${tab ? ` href="#/${esc(tab)}" data-go-tab="${esc(tab)}"` : ''}${tone ? ` data-tone="${esc(tone)}"` : ''}${title ? ` title="${esc(title)}"` : ''}${attrs ? ' ' + attrs : ''}>` +
      `<span class="stat-label">${esc(label)}</span>${pill ? `<span class="stat-pill">${pill}</span>` : ''}<span class="stat-value num">${esc(value)}${unit ? `<small>${esc(unit)}</small>` : ''}</span>` +
      `${note ? `<span class="stat-note">${esc(note)}</span>` : ''}${tab ? `<span class="stat-foot"><span class="go">${esc(go || this.t('nav.' + tab))}</span></span>` : ''}</${tag}>`;
  },
  settingRow({ title, desc = '', action = '', attrs = '' }) {
    return `<div class="setting"${attrs ? ' ' + attrs : ''}><div><b>${esc(title)}</b>${desc ? `<p>${esc(desc)}</p>` : ''}</div>${action ? `<div class="setting-act">${action}</div>` : ''}</div>`;
  },
  // 읽기만 하는 이름–값 한 줄(이전 단계 입력 · 변수). 여럿이 이어지면 줄이 맞게 놓인다(portal-kit.css dl.kv + dl.kv)
  readonly(label, value, sub = '') { return `<dl class="kv"><dt>${esc(label)}</dt><dd>${value}${sub ? `<p class="muted">${esc(sub)}</p>` : ''}</dd></dl>`; },

  // Human-readable labels belong to the UI; API step names and raw records stay intact.
  steps: {
    freshness: ['데이터 상태 확인', '최근 데이터가 들어오는지 확인합니다.'],
    t1_causes: ['고장 원인 조회', '경보와 증상에 연결된 원인 후보를 찾습니다.'],
    evidence: ['관측값으로 근거 확인', '센서 이력에서 각 원인을 뒷받침하는 조건을 확인합니다.'],
    rank: ['원인 후보 비교', '사전확률과 관측 근거로 원인 후보의 순위를 정합니다.'],
    t2_actions: ['조치 방법 조회', '원인에 연결된 조치, 허용 범위, 절차와 매뉴얼을 찾습니다.'],
    card: ['분석 결과 작성', '원인과 추천안을 근거와 함께 정리합니다.'],
    guardrail: ['제약과 근거 검증', '추천안이 정해진 제약을 지키고 근거를 갖추었는지 검사합니다.'],
    submit: ['승인 절차로 전달', '판단 결과를 담당자가 검토할 수 있도록 전달합니다.'],
    enterprise: ['관련 업무 판단 연결', '설비 문제와 이어진 생산 · 정비 · 품질 판단을 합니다.'],
    ontology_context: ['판단에 필요한 지식 조회', '상황에 연결된 조치 방법, 성과 지표와 규정을 찾습니다.'],
    precedents: ['이전 판단 사례 확인', '같은 상황에서 사람이 승인한 선택을 살펴봅니다.'],
    info_routing: ['정보를 가진 시스템 찾기', '필요한 정보가 어느 업무 시스템에 있는지 확인합니다.'],
    fetch: ['업무 시스템 조회', '생산 · 정비 · 품질 시스템에서 지금 값을 읽습니다.'],
    impacts: ['대안별 영향 계산', '각 대안이 성과 지표에 미치는 금액 영향을 계산합니다.'],
    policies: ['규정 위반 확인', '제외할 대안과 불이익을 반영할 대안을 구분합니다.'],
    perspectives: ['부서와 전사 관점 비교', '부서별 목표와 회사 전체 목표에서 유리한 대안을 비교합니다.'],
    recommend: ['추천안 정리', '추천안, 선택 근거와 필요한 승인 역할을 정리합니다.'],
    error: ['처리 실패', '실패 원인은 아래 처리 기록에서 확인할 수 있습니다.'],
  },
  revealDetail(detail) {
    const split = detail.closest(".split");
    if (split && getComputedStyle(split).gridTemplateColumns.split(" ").length === 1) detail.scrollIntoView({ block: "start" });
  },
  /* ---------- 아이콘: Lucide(vendor/lucide/icons.svg — 쓰는 것만 묶은 한 파일). 이름 목록은 vendor/lucide/icons.txt, 없는 이름은 workspace/개발/scripts/portal_vendor.sh의 ICONS에 더한다 ---------- */
  // 옛 이름(이 포털이 손으로 그리던 아이콘) → Lucide 이름. 새로 쓰는 코드는 Lucide 이름을 그대로 적는다
  iconNames: { home: 'house', map: 'network', alert: 'triangle-alert', chart: 'chart-line', nodes: 'network', skills: 'list-checks', decision: 'scale', process: 'workflow',
    gear: 'settings', book: 'book-open', agent: 'bot', tool: 'plug', compare: 'git-compare', score: 'clipboard-check', whatif: 'calculator', kpi: 'gauge', fabric: 'database' },
  icon(name, cls = '') {
    return `<svg class="ic${cls ? ' ' + cls : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><use href="vendor/lucide/icons.svg#${esc(this.iconNames[name] || name)}"/></svg>`;
  },
  // HTML에 적어 둔 아이콘 자리([data-icon="<이름>"])에 아이콘을 그린다 — 틀(index.html)과 화면 모듈이 문자열로 svg를 적지 않아도 된다. 같은 자리를 두 번 그리지 않는다
  fillIcons(root = document) {
    root.querySelectorAll('[data-icon]').forEach(n => { if (n.dataset.iconDone) return; n.dataset.iconDone = '1'; n.insertAdjacentHTML('afterbegin', this.icon(n.dataset.icon)); });
  },

  /* ---------- 큰 부품은 필요할 때 싣는다: await UI.need('bpmn') → 전역 BpmnJS를 쓸 수 있다 ----------
     이름: bpmn(흐름 그림 보기 — BpmnJS) · bpmn-layout(배치 정보가 없는 BPMN 자동 배치 — BpmnAutoLayout) · graph(지식 지도 — cytoscape + fcose) · chart(시계열 차트 — uPlot)
          · markdown(마크다운 → 소독한 HTML — marked + DOMPurify) · code(구문 강조 — Prism).
     같은 부품은 한 번만 싣고(부르는 곳이 여럿이어도 같은 Promise), 못 실으면 어느 파일을 왜 못 실었는지와 함께 실패한다(조용히 넘어가지 않는다). 실패한 뒤 다시 부르면 다시 싣는다. */
  parts: {
    bpmn: { css: ['vendor/bpmn-js/diagram-js.css', 'vendor/bpmn-js/bpmn-js.css', 'vendor/bpmn-js/bpmn-font/css/bpmn.css'], js: ['vendor/bpmn-js/bpmn-navigated-viewer.production.min.js'], global: 'BpmnJS' },
    'bpmn-layout': { js: ['vendor/bpmn-auto-layout/bpmn-auto-layout.min.js', 'bpmnLayout.js'], global: 'hydBpmnLayout' },      // bpmnLayout.js: hydBpmnLayout.ensureLayout(xml) — 선의 양 끝을 채운 뒤 BpmnAutoLayout으로 배치한다
    graph: { js: ['vendor/cytoscape/cytoscape.min.js', 'vendor/cytoscape-fcose/layout-base.js', 'vendor/cytoscape-fcose/cose-base.js', 'vendor/cytoscape-fcose/cytoscape-fcose.js'], global: 'cytoscape' },
    chart: { css: ['vendor/uplot/uPlot.min.css'], js: ['vendor/uplot/uPlot.iife.min.js'], global: 'uPlot' },
    markdown: { js: ['vendor/marked/marked.umd.js', 'vendor/dompurify/purify.min.js'], global: 'marked' },
    code: { js: ['vendor/prism/prism.min.js'], attrs: { 'data-manual': '' }, global: 'Prism' },
  },
  needing: {},
  need(name) {
    const part = this.parts[name];
    if (!part) return Promise.reject(new Error(`UI.need: 모르는 부품 이름 '${name}' — ${Object.keys(this.parts).join(' · ')} 중 하나`));
    if (this.needing[name]) return this.needing[name];
    const css = href => new Promise((ok, fail) => {
      const link = Object.assign(document.createElement('link'), { rel: 'stylesheet', href });
      link.onload = ok; link.onerror = () => { link.remove(); fail(new Error(`화면 파일을 받지 못했습니다(${href}). 화면을 새로 고치세요.`)); };
      // 화면별 CSS 보다 앞(키트 바로 뒤)에 둔다 — 포털의 값(portal-kit.css)이 부품의 기본 모양을 이기게
      document.head.insertBefore(link, document.head.querySelector('link[href="portal-kit.css"]'));
    });
    const js = src => new Promise((ok, fail) => {
      const script = Object.assign(document.createElement('script'), { src, async: false });
      Object.entries(part.attrs || {}).forEach(([k, v]) => script.setAttribute(k, v));
      script.onload = ok; script.onerror = () => { script.remove(); fail(new Error(`화면 파일을 받지 못했습니다(${src}). 화면을 새로 고치세요.`)); };
      document.head.append(script);
    });
    // 스크립트는 적힌 차례대로 하나씩(뒤 파일이 앞 파일의 전역을 쓴다 — fcose는 layout-base → cose-base 차례)
    const load = async () => {
      await Promise.all((part.css || []).map(css));
      for (const src of part.js) await js(src);
      if (typeof window[part.global] === 'undefined') throw new Error(`부품 ${name} 을 실었지만 전역 ${part.global} 이 없습니다 — vendor/ 의 파일이 다른 판일 수 있습니다`);
      return window[part.global];
    };
    return this.needing[name] = load().catch(e => { delete this.needing[name]; throw e; });
  },
};

/* A115 (r14 A12, process-gpt-vue3 shared/hitlFeedback humanQuestionText): a person's question card reads `text`, and an
   SDK agent's `question` when there is no text — before, an SDK question showed an empty card. */
function humanQuestionText(data) {
  return String((data && (data.text || data.question)) || "");
}
UI.loadNames();   // A141: 원문 id → 이름 사전(정적 names.json). 읽기 전에는 id가 그대로 보이고, 화면은 주기 갱신 때 따라온다.

/* A5 (U7 포털 셸): 수강생 동선 메뉴 이름 · 새 화면 아이콘 · 토스트 · 확인 대화상자 · 로딩/오류 블록.
   덧붙이기만 한다(위 UI 객체는 그대로). 화면 규칙: workspace/개발/문서/UIUX_PLAN.md */
Object.assign(UI.terms, {
  'var.approval': '승인 여부', 'var.approval_reason': '결정 사유', 'var.result_report': '결과 보고', 'var.request_id': '요청 번호', 'var.approved_option': '승인한 안',
  'nav.agents': '에이전트 · 스킬', 'nav.compare': '에이전트 시험 비교', 'nav.flows': '흐름', 'nav.oil': '오일 분석 입력', 'nav.eval': '판단 채점',
  'nav.whatif': '조건별 손익', 'nav.kpi': '성과 지표', 'nav.fabric': '데이터 원천',
  'nav.ask': '질문하기',   // B5
  // 메뉴 여덟(index.html 주 메뉴의 data-menu)
  'nav.menu.main': '홈', 'nav.menu.instances': '처리 건', 'nav.menu.knowledge': '지식', 'nav.menu.flows': '흐름', 'nav.menu.agents': 'AI 에이전트',
  'nav.menu.plant': '유압 설비', 'nav.menu.trial': '판단 실험', 'nav.menu.system': '시스템',
  'shell.railFold': '메뉴 줄 접기', 'shell.railOpen': '메뉴 줄 펴기',
  'shell.bell': '알림', 'shell.bellCount': '새 알림 {n}건',
  'shell.mountFail': '화면을 그리지 못했습니다', 'shell.unknownRoute': '없는 화면 주소입니다. 홈으로 이동했습니다.',
  'dialog.ok': '확인', 'dialog.cancel': '취소', 'state.retry': '다시 시도',
});
(function () {
  // 읽는 중: 내용이 놓일 자리에 스켈레톤 줄 셋. 무엇을 읽는지 글을 받았으면 그 아래 한 줄로 보인다(받지 않았으면 낭독기만 읽는다).
  // 1초 안에 끝나는 읽기에만 쓴다 — 오래 걸리는 일은 과정이 흘러나오는 실시간 상자(hydLive)로 보인다(디자인 기준 7절)
  UI.loading = function (text, cls = '') {
    return `<div class="loading${cls ? ' ' + cls : ''}" role="status" aria-live="polite"><div class="skeleton sk-line" style="width:38%"></div><div class="skeleton sk-line" style="width:72%"></div><div class="skeleton sk-line" style="width:54%"></div>${text ? `<p>${esc(text)}</p>` : `<span class="sr-only">${esc(this.t('loading'))}</span>`}</div>`;
  };
  // 오류 판: 무엇을 못 했는지 + 사람이 읽을 까닭 한 줄 + (선택) 다시 시도 단추. 단추는 data-retry로 찾아 붙인다.
  UI.errorBlock = function (title, reason = '', { retry = false, cls = '' } = {}) {
    return `<div class="alert${cls ? ' ' + cls : ''}" data-variant="destructive" role="alert">${this.icon('circle-alert')}<h2>${esc(title || this.t('error.load'))}</h2>${reason ? `<section>${esc(reason)}</section>` : ''}${retry ? `<footer><button type="button" class="btn" data-variant="outline" data-size="sm" data-retry>${esc(this.t('state.retry'))}</button></footer>` : ''}</div>`;
  };

  // 알림 한 줄(키트의 토스트 — index.html의 #toaster): 오른쪽 아래에 잠깐 뜬다. tone = 'ok' | 'neg' | 'neutral'. 같은 문구가 겹치면 하나만 둔다.
  // 성공 · 실패의 결과만 알린다 — 진행은 토스트로 알리지 않는다(디자인 기준 4절). 돌려주는 값은 그 토스트 노드(.close()로 닫는다)
  UI.toast = function (message, { tone = 'neutral', timeout = 4000 } = {}) {
    if (!['ok', 'neg', 'neutral'].includes(tone)) console.error(`UI.toast: 모르는 tone '${tone}' — ok · neg · neutral 중 하나`, message);   // 색이 빠진 채 조용히 지나가지 않게(W3-22)
    const host = document.getElementById('toaster');
    if (host && typeof host.toast !== 'function') window.basecoat.init('toaster');      // 문서가 다 읽히기 전에 불렸다 — 키트가 스스로 준비하기 전이라 지금 준비시킨다
    if (!host || typeof host.toast !== 'function') throw new Error('알림 자리(#toaster)가 준비되지 않았습니다 — index.html이 vendor/basecoat/basecoat.min.js를 ui.js 보다 먼저 싣는지 확인');
    // 모달 대화상자(showModal — 옆 판 · 확인 창)는 문서의 맨 위 층이라, 그 밖에 둔 알림은 밑에 깔려 보이지 않는다. 열려 있으면 그 안에 띄우고 닫히면 제자리로 돌린다
    const top = [...document.querySelectorAll('dialog:modal')].pop() || document.body;
    if (host.parentElement !== top) { top.append(host); if (top !== document.body) top.addEventListener('close', () => document.body.append(host), { once: true }); }
    const text = String(message ?? '');
    [...host.querySelectorAll('.toast')].filter(n => n.dataset.text === text).forEach(n => n.remove());
    const node = host.toast({ category: { ok: 'success', neg: 'error' }[tone] || 'info', title: text, duration: timeout > 0 ? timeout : -1 });
    node.dataset.text = text;
    return node;
  };

  // A161-U1 (A160 결함 11): 브라우저 기본 파일 칸("Choose File / No file chosen")을 한국어 파일 고르기(지식 관리와 같은 모양)로 바꾼다.
  // input 자체는 그대로 두고 감싸기만 하므로 각 화면의 change 처리 · files 읽기는 바뀌지 않는다.
  UI.enhanceFiles = function (root = document) {
    root.querySelectorAll('input[type=file]').forEach(input => {
      if (input.closest('.file-picker') || input.dataset.enhanced) return;
      input.dataset.enhanced = '1';
      const wrap = document.createElement('label'); wrap.className = 'file-picker';
      const btn = document.createElement('span'); btn.className = 'btn'; btn.dataset.variant = 'outline'; btn.dataset.size = 'sm'; btn.textContent = '파일 선택';
      const name = document.createElement('span'); name.className = 'file-name';
      // 이 감싸기는 칸이 그려진 조금 뒤에 붙는다(아래 MutationObserver) — 그 사이에 이미 고른 파일이 있으면 그 이름으로 시작한다(파일을 골랐는데 「선택한 파일 없음」으로 남았다)
      const show = () => { name.textContent = input.files && input.files[0] ? input.files[0].name : '선택한 파일 없음'; };
      show();
      input.parentNode.insertBefore(wrap, input); wrap.append(btn, input, name);
      if (!input.getAttribute('aria-label')) input.setAttribute('aria-label', '파일 선택');
      input.addEventListener('change', show);
    });
  };
  if (typeof document !== 'undefined' && document.addEventListener && typeof MutationObserver !== 'undefined') {
    const boot = () => { UI.enhanceFiles(); UI.fitLongText(); let t = 0; new MutationObserver(() => { if (!t) t = setTimeout(() => { t = 0; UI.enhanceFiles(); UI.fitLongText(); }, 50); }).observe(document.body, { childList: true, subtree: true }); };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else if (document.body) boot();
  }

  // 확인 대화상자(키트의 alert-dialog): Promise<boolean>. 위험한 행동(danger)은 확인 단추가 빨강이고, 기본 초점은 취소에 둔다. Esc는 취소다.
  // confirm-dialog는 모양이 아니라 찾는 이름이다(시험 · 확인 도구가 이 창을 이 이름으로 찾는다)
  UI.confirm = function ({ title = '', body = '', ok, cancel, danger = false } = {}) {
    return new Promise(resolve => {
      const dlg = document.createElement('dialog');
      dlg.className = 'alert-dialog confirm-dialog';
      dlg.innerHTML = `<form method="dialog"><header><h2>${esc(title)}</h2>${body ? `<p>${esc(body)}</p>` : ''}</header>
        <footer><button value="cancel" class="btn" data-variant="outline" autofocus>${esc(cancel || this.t('dialog.cancel'))}</button><button value="ok" class="btn" data-variant="${danger ? 'destructive' : 'primary'}">${esc(ok || this.t('dialog.ok'))}</button></footer></form>`;
      document.body.append(dlg);
      dlg.addEventListener('close', () => { dlg.remove(); resolve(dlg.returnValue === 'ok'); });
      dlg.showModal();
    });
  };
  // A work item may remain PENDING after its execution has ended. Match the
  // terminal receipt to that run so late text cannot reopen it; a new start can.
  // One envelope boundary for inline MCP results and verified stored originals.
  UI.normalizeToolOutput = (raw,contentType) => {
    if(contentType==='text') return typeof raw==='string' && raw.trim() ? {state:'text',raw,value:raw,isError:false} : {state:'invalid',raw,value:null,error:'보관된 응답이 비어 있거나 읽을 수 없습니다',isError:false};
    let value=raw, isError=false;
    const seen=new Set();
    while (true) {
      if (value==null) return {state:'invalid',raw,value:null,error:'도구 응답 값이 없습니다',isError};
      if (typeof value==='string') {
        const text=value.trim();
        if (/^[\[{]/.test(text)) {
          try { value=JSON.parse(text); continue; }
          catch (_) { return {state:'invalid',raw,value:null,error:'도구 응답이 JSON 형식이 아닙니다',isError}; }
        }
        return {state:'text',raw,value,isError};
      }
      if (typeof value!=='object') return {state:'inline',raw,value,isError};
      if (seen.has(value)) return {state:'invalid',raw,value:null,error:'도구 응답의 구조가 잘못됐습니다',isError};
      seen.add(value);
      isError ||= value.is_error===true || value.isError===true || value.result==='error' || value.result==='failed';
      if (value.kind==='tool_output_preview' && value.truncated===true) return {state:'needs_full',raw,value:null,error:'앞부분만 보입니다. 전체 결과를 열어 확인하세요',isError};
      if (value.structured_content!=null || value.structuredContent!=null) { value=value.structured_content ?? value.structuredContent; continue; }
      const content=Array.isArray(value) ? value : value.content;
      if (Array.isArray(content) && content.length && content.every(x=>x?.type==='text' && typeof x.text==='string')) { value=content.map(x=>x.text).join(''); continue; }
      if (!Array.isArray(value) && Array.isArray(value.content)) return {state:'invalid',raw,value:null,error:'도구 응답이 비어 있거나 이 화면이 보일 수 없는 형식입니다',isError};
      if (!Array.isArray(value) && Object.keys(value).length===1 && 'result' in value) { value=value.result; continue; }
      return {state:'inline',raw,value,isError};
    }
  };
  const toolPayloads=new Map();
  const payloadKey=(ev,direction='output')=>{
    const ref=ev.data?.[direction==='input' ? 'full_input' : 'full_output'];
    return JSON.stringify([ev.proc_inst_id,ref?.ref,ref?.sha256,direction]);
  };
  const payloadReference=(ev,direction)=>ev.data?.[direction==='input' ? 'full_input' : 'full_output'];
  const payloadChanged=()=>window.dispatchEvent(new CustomEvent('hyd-tool-payload'));
  const charCount=s=>Array.from(s).length;
  UI.fullToolIO = (ev,direction='output',hydrate=false) => {
    const fo=payloadReference(ev,direction), raw=ev.data?.[direction];
    if (!fo) {
      if (direction==='output' && ev.data?.output_truncated) return {state:'needs_full',raw,value:null,error:'앞부분만 남아 있고, 전체 원문은 기록에 없습니다'};
      return UI.normalizeToolOutput(raw);
    }
    if (!fo.stored || !fo.ref) return {state:'unavailable',raw,value:null,error:`원문을 보관하지 못했습니다${fo.error ? `: ${fo.error}` : ''}`,reference:fo};
    if (!/^[0-9a-f]{64}$/.test(fo.ref) || !ev.proc_inst_id || !ev.todo_id || !ev.job_id || !fo.sha256) return {state:'invalid',raw,value:null,error:'이 도구 호출의 보관 기록이 온전하지 않아 원문을 열 수 없습니다',reference:fo};
    const key=payloadKey(ev,direction), cached=toolPayloads.get(key);
    if (cached && cached.event.proc_inst_id!==ev.proc_inst_id) return {state:'invalid',raw,value:null,error:'이 원문은 다른 처리 건의 것입니다',reference:fo};
    if (cached && ['ref','sha256','chars','original_chars','cut','content_type','source'].some(k=>cached.reference[k]!==fo[k])) return {state:'invalid',raw,value:null,error:'보관된 원문이 앞서 확인한 것과 다릅니다',reference:fo};
    if (!cached && hydrate) queueMicrotask(()=>UI.loadFullToolIO(ev,direction));
    return cached ? {...cached.result,reference:fo,text:cached.text} : {state:'needs_full',raw,value:null,error:'앞부분만 보입니다. 전체 결과는 보관돼 있습니다',reference:fo};
  };
  UI.loadFullToolIO = (ev,direction='output',retry=false) => {
    const fo=payloadReference(ev,direction), key=payloadKey(ev,direction);
    const prior=toolPayloads.get(key);
    if (prior && !retry) return prior.promise ? prior.promise.then(()=>UI.fullToolIO(ev,direction)) : Promise.resolve(UI.fullToolIO(ev,direction));
    if (!fo?.stored || !/^[0-9a-f]{64}$/.test(fo.ref || '') || !ev.proc_inst_id || !ev.todo_id || !ev.job_id || !fo.sha256) return Promise.resolve({state:'invalid',value:null,error:'이 도구 호출의 보관 기록이 온전하지 않아 원문을 열 수 없습니다'});
    const entry={event:ev,reference:{...fo},text:'',result:{state:'loading',raw:ev.data?.[direction],value:null,error:'보관된 원문을 읽는 중입니다'}};
    toolPayloads.set(key,entry); payloadChanged();
    entry.promise=(async()=>{
      try {
        let offset=0, total=null;
        do {
          const chunk=await getJ(`${API.process}/api/event-payloads/${encodeURIComponent(fo.ref)}?offset=${offset}&limit=200000`);
          if (chunk.id!==fo.ref || chunk.proc_inst_id!==ev.proc_inst_id) throw new Error('받은 원문이 이 도구 호출의 것이 아닙니다');
          if (chunk.source!==fo.source || chunk.meta?.original_chars!==fo.original_chars || (!fo.cut && fo.original_chars!==fo.chars)) throw new Error('받은 원문의 출처나 길이가 기록과 다릅니다');
          if (chunk.meta?.content_sha256!==fo.sha256 || chunk.content_type!==fo.content_type || chunk.meta?.cut!==!!fo.cut) throw new Error('받은 원문의 확인값(해시)이나 형식이 기록과 다릅니다');
          if (chunk.offset!==offset || typeof chunk.content!=='string' || !Number.isSafeInteger(chunk.chars) || chunk.chars!==fo.chars || (total!=null && total!==chunk.chars)) throw new Error('받은 원문의 순서나 길이가 기록과 다릅니다');
          total=chunk.chars;
          const end=offset+charCount(chunk.content);
          if (end>total || (chunk.next_offset==null ? end!==total : chunk.next_offset!==end || end<=offset)) throw new Error('원문을 나눠 받다가 빠지거나 겹친 부분이 있습니다');
          entry.text+=chunk.content; offset=chunk.next_offset;
        } while (offset!=null);
        if (charCount(entry.text)!==fo.chars) throw new Error('받은 원문의 길이가 기록과 다릅니다');
        if (!window.crypto?.subtle) throw new Error('이 주소에서는 원문이 바뀌지 않았는지 확인할 수 없습니다');
        const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(entry.text));
        const sha=Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,'0')).join('');
        if (sha!==fo.sha256) throw new Error('받은 원문의 확인값(해시)이 기록과 다릅니다');
        if (fo.cut) entry.result={state:'truncated',raw:entry.text,value:null,error:'원문이 길어 앞부분만 보관했습니다. 전체 결과는 알 수 없습니다'};
        else if (fo.content_type==='json') {
          let parsed; try { parsed=JSON.parse(entry.text); } catch (_) { throw new Error('보관된 원문이 JSON 형식이 아닙니다'); }
          entry.result={...UI.normalizeToolOutput(parsed),state:'complete'};
          if (entry.result.error) entry.result.state='invalid';
        } else if(fo.content_type==='text') {
          entry.result=UI.normalizeToolOutput(entry.text,'text');
          if(!entry.result.error) entry.result.state='complete';
        } else throw new Error('이 화면이 보일 수 없는 형식의 원문입니다');
      } catch (err) { entry.result={state:'unavailable',raw:entry.text,value:null,error:err.status===404 ? '보관된 원문이 없습니다. 지워졌거나 볼 권한이 없습니다' : err.message}; }
      finally { entry.promise=null; payloadChanged(); }
      return entry.result;
    })();
    return entry.promise;
  };
  UI.toolAsk = (ev,hydrate=false) => {
    const io=UI.fullToolIO(ev,'input',hydrate);
    return {...io,summary:['inline','text','complete'].includes(io.state) ? window.hydWords ? hydWords.ask(ev.data?.tool,io.value) : '요청 내용은 원문에서 확인하세요' : io.error};
  };
  UI.toolResult = (ev,hydrate=false) => {
    const io=UI.fullToolIO(ev,'output',hydrate), data=ev.data || {};
    if (data.attempt_failed) return {...io,status:'fail',badge:'실패한 시도',summary:'도구 실행이 실패했습니다'};
    if (!['inline','text','complete'].includes(io.state)) return {...io,status:data.is_error ? 'fail' : 'warn',badge:io.state==='loading' ? '원문 읽는 중' : '원문 확인 필요',summary:io.error};
    const outcome=UI.outcome(io.value,data.is_error || io.isError);
    if (UI.toolKey(data.tool)==='mcp__hyd-effects__send_mail' && outcome.tone==='ok' && !window.hydWords?.mailReceipt(io.value)) return {...io,status:'warn',badge:'발송 기록 없음',summary:'메일을 보냈다는 기록이 없습니다'};
    if(io.reference?.content_type==='text' && outcome.tone==='ok') return {...io,status:'ok',badge:'받음',summary:`받은 글: ${UI.clean(io.value.split('\n')[0]).slice(0,160)}`};
    const failed=window.hydWords?.purchaseTool(data.tool) && hydWords.purchaseFailed(io.value);
    return {...io,status:failed ? 'fail' : outcome.tone==='ok' ? 'ok' : outcome.tone,badge:failed ? '구매 요청 처리 실패' : outcome.label,
      summary:outcome.tone==='blocked' ? outcome.text : outcome.tone==='fail' ? typeof io.value?.message==='string' ? UI.clean(io.value.message) : '도구가 오류를 반환했습니다' : window.hydWords ? hydWords.got(data.tool,io.value) : ''};
  };
  UI.fullToolIOHtml = (ev,direction='output') => {
    const fo=payloadReference(ev,direction); if(!fo)return '';
    const io=UI.fullToolIO(ev,direction,true), label=direction==='input' ? '전달한 입력 전문' : '보관된 결과 전문';
    const raw=io.text || (io.state==='complete' && io.raw!=null ? io.raw : '');
    const key=payloadKey(ev,direction);
    // 보관된 전문은 원문 판 하나(UI.raw)로 — 아직 읽지 못했거나 읽기에 실패했으면 그 까닭 한 줄과 [다시 읽기]
    return `<div class="tool-payload" data-tool-payload data-tool-ref="${esc(fo.ref || '')}" data-tool-direction="${esc(direction)}" data-tool-payload-state="${esc(io.state)}">${raw ? UI.raw(raw,{title:label,attrs:`data-k="payload:${esc(key)}"`}) : `<p class="muted">${esc(label)} · ${esc(io.error || '읽는 중입니다')}</p>`}${raw && io.error ? `<p class="muted">${esc(io.error)}</p>` : ''}${['unavailable','invalid'].includes(io.state) && fo.stored ? `<button type="button" class="btn" data-variant="outline" data-size="sm" data-tool-payload-retry="${esc(key)}">${UI.actHtml('reload','원문 다시 읽기')}</button>` : ''}</div>`;
  };
  if(typeof document!=='undefined' && document.addEventListener) document.addEventListener('click',event=>{
    const button=event.target.closest('[data-tool-payload-retry]'); if(!button)return;
    const entry=toolPayloads.get(button.dataset.toolPayloadRetry); if(entry) UI.loadFullToolIO(entry.event,JSON.parse(button.dataset.toolPayloadRetry)[3],true);
  });
  // 판단 기록이 지닌 판들, AI 가 처음 낸 것부터. 사람이 값을 바꾸거나 예측을 다시 보고 승인하면 기록은 그 판(안 하나 · 다시 매긴 추천)으로 바뀌고 앞 판은 original_decision 에 남는다 —
  // 두 사람이 차례로 다시 보면 두 겹이다. AI 의 추천과 낸 안을 말하는 자리는 맨 앞 판(asProposed)을 읽는다(서버 decisions.as_proposed 와 같다)
  UI.decisionVersions = d => d ? [...UI.decisionVersions(d.original_decision), d] : [];
  UI.asProposed = d => UI.decisionVersions(d)[0] || null;
  // 그 단계가 등록한 판단을 찾는다. 단계가 결과에 적어 둔 것(recorded:
  // 추천 · 후보마다 순위와 점수)과 같은 판을 고른다. 점수까지 같은 판이 먼저이고, 없으면 추천 · 후보 · 순위가 같은 판이다: 결과 글의 점수는 그 글을 쓸 때의
  // 값이라, 준비된 결과 글을 재생한 단계에서는 이 PC가 등록한 판단의 점수와 다를 수 있다(그때도 그 단계가 등록한 판단은 이 id의 것이고, 승인 판이 보이는
  // 것도 그 판단이다 — 전에는 점수가 다르면 판단이 없는 것으로 읽어 AI 단계의 결론에 추천안이 빠졌다). 추천이나 후보 · 순위가 다르면 다른 판단이므로 없음(null)
  UI.recordedDecision = (decision, recorded, id) => {
    // 거래를 낸 뒤 같은 안을 새 번호로 다시 물은 판단(…-2)은 처음 번호를 asked_first 에 지닌다(서버 decisions.reissue) — 그 단계가 등록한 그 판단이다
    if (!id || !decision || ![decision.id,decision.asked_first].includes(id)) return null;
    if (!recorded) return UI.asProposed(decision);
    const matches = (d, scores) => (!recorded.recommended || d.recommended===recorded.recommended) &&
      (recorded.order || []).every(o=>(d.options || []).some(x=>x.id===o.id && (o.rank==null || x.rank===o.rank) && (!scores || o.score==null || x.score===o.score)));
    const versions = UI.decisionVersions(decision);
    return versions.find(d => matches(d, true)) || versions.find(d => matches(d, false)) || null;
  };
  UI.taskExecution = (w, events = [], instance = {}) => {
    const relevant = events.filter(ev => ev.todo_id === w.id);
    const ordered = [...relevant].sort((a,b) => String(a.timestamp || '').localeCompare(String(b.timestamp || '')));
    const terminals = new Set(['task_deferred','task_completed','task_cancelled','task_failed']);
    const runId = ev => ev.data?.receipt?.id || String(ev.job_id || '').replace(/^deferral:/,'');
    const starts = ordered.filter(ev => ev.event_type === 'task_started');
    const latestStart = starts.at(-1);
    const terminal = [...ordered].reverse().find(ev => terminals.has(ev.event_type) &&
      (!latestStart || runId(ev) === runId(latestStart)) &&
      (!latestStart || String(ev.timestamp || '') >= String(latestStart.timestamp || '')));
    const eligible = instance.status === 'RUNNING' && ['IN_PROGRESS','SUBMITTED','PENDING','NEW'].includes(w.status);
    // 「일을 받기를 기다리는 중」은 AI 에이전트 단계에만 있다(워커가 가져가기 전). 시스템 단계(agent_orch가 hyd-process — 입고 대기 · 시간 대기 등)는
    // 시작 기록(task_started)을 남기지 않으므로 여기에 넣으면 기다리는 내내 「진행 중이 아님」으로 읽혀 「결과 기록이 없습니다」가 나온다
    const agent = UI.doerOf(w) === 'agent';
    const awaiting = eligible && agent && !latestStart && !terminal;
    return { live: eligible && !terminal && !awaiting, awaiting,
      terminal: terminal || null };
  };
})();

// 원문 판 · 번호 조각의 동작(문서 하나에 한 번): 복사 단추, 펼칠 때 구문 강조(Prism은 처음 펼칠 때 싣는다 — 못 실으면 강조 없이 글 그대로 보인다)
if (typeof document !== 'undefined' && document.addEventListener) {
  const copy = async (text, what) => {
    try { await navigator.clipboard.writeText(text); UI.toast(`${what} 복사했습니다`, { tone: 'ok', timeout: 2000 }); }
    catch (e) { UI.toast(`복사하지 못했습니다(${e.message}) — 글을 끌어서 고른 뒤 복사하세요`, { tone: 'neg', timeout: 6000 }); }
  };
  document.addEventListener('click', e => {
    const raw = e.target.closest && e.target.closest('[data-raw-copy]');
    if (raw) { e.preventDefault(); return copy(raw.parentElement.querySelector('pre.code').textContent, '원문을'); }
    const id = e.target.closest && e.target.closest('[data-id-copy]');
    if (id) { e.preventDefault(); e.stopPropagation(); return copy(id.dataset.idCopy, '번호를'); }
    // 긴 글 접기(UI.longText)의 둥근 꺾쇠 단추: 펼치고 다시 접는다
    const long = e.target.closest && e.target.closest('[data-longtext-toggle]');
    if (long) { const open = long.parentElement.toggleAttribute('data-open'); long.setAttribute('aria-expanded', String(open)); long.setAttribute('aria-label', open ? '접기' : '전체 보기'); }
  });
  document.addEventListener('toggle', e => {
    const d = e.target; if (!d.matches || !d.matches('details.raw[open]')) return;
    const pre = d.querySelector('pre.code[data-lang]'); if (!pre || pre.dataset.lit) return;
    pre.dataset.lit = '1';
    const code = pre.firstElementChild, text = code.textContent;
    if (text.length > 200000) return;                                   // 아주 긴 원문은 강조하지 않는다(화면이 멈춘다)
    // JSON은 들여쓴 접히는 나무로 보인다. 원문 글(pre)은 숨긴 채 남긴다 — 복사 단추가 그 글 전체를 복사한다. JSON으로 읽히지 않으면 글 그대로 둔다
    if (pre.dataset.lang === 'json') {
      let value, ok = true; try { value = JSON.parse(text); } catch (_) { ok = false; }
      if (ok && value !== null && typeof value === 'object') { pre.hidden = true; pre.after(UI.jsonTree(value)); return; }
    }
    UI.need('code').then(Prism => { const g = Prism.languages[pre.dataset.lang]; if (g && code.isConnected) code.innerHTML = Prism.highlight(text, g, pre.dataset.lang); })
      .catch(err => console.error('구문 강조 파일을 받지 못해 원문을 강조 없이 보입니다', err));
  }, true);
  if (document.querySelectorAll) UI.fillPageHeads();                    // index.html의 화면 머리 자리 — 화면 모듈이 실리기 전에 그려 둔다(머리의 단추를 id로 찾는다)
}

// [data-go-tab="화면 이름"] 단추: 다음 할 일이 있는 화면으로 옮긴다(빈 화면 · 완료 안내 · 사본을 지운 자리의 「이제 어디서 하는가」 링크가 함께 쓴다 — UI.emptyGo)
if (typeof document !== 'undefined') document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('[data-go-tab]'); if (b && typeof selectTab === 'function') selectTab(b.dataset.goTab); });

/* 처리 건의 수(내가 할 일 · 진행 중 · 처리 완료)를 세는 곳 — 정본은 여기 하나다. 처리 건 화면의 목록(instances.js), 홈의 단계 카드(app.js refreshCases · main.js), 메뉴 「처리 건」 곁의
   건수 점(app.js refreshTodoCount)이 함께 쓴다. 같은 이름이 화면마다 다른 수를 내지 않게, 세는 식의 사본을 다른 파일에 두지 않는다.
     mine(todo)          내가 할 일 — 사람이 처리할 단계 하나가 한 줄. 에이전트의 질문 → 승인 · 입력 → 멈춘 단계(사람이 조치해야 이어진다 — 서버가 칸 stuck 으로 준다) 차례.
                         todo = GET /api/todolist?status=IN_PROGRESS&people=true 의 행
     tally(counts, todo) 진행 중 · 처리 완료 · 시스템 작업의 수. counts = GET /api/instances?page=true 가 센 것({ case: { RUNNING, COMPLETED, CANCELLED }, job: { … } })
   진행 중 · 처리 완료는 사건 처리 건만 센다 — 문서 한 건을 추출하고 사건 한 건을 처리한 사람에게 홈이 「2건 처리 완료」라고 말하지 않게(사용자 2026-11-20). 「내가 할 일」에 든 건은 진행 중 · 시스템 작업에 또 세지
   않는다. 「내가 할 일」은 사람이 할 일이라 시스템 작업 안의 차례(에이전트가 사람에게 되묻는 질문)도 센다. */
// 사람이 처리할 단계인가. 맡은 쪽이 AI 에이전트(agent:…)나 시스템(sys:…)인 작업 행은 워커가 아직 가져가기 전(agent_orch가 비어 있는 순간)에도 사람 단계가 아니다
const isHumanTask = t => UI.doerOf(t) === 'human' && !/^(agent:|sys:)/.test(String(t.user_id || ''));
// 사건이 아닌 시스템 작업: 다른 화면(질문하기 · 문서 등록 · 옛 DB 뜻 복원)이 여는 흐름의 처리 건. 목록의 줄에는 서버가 준 kind 가 있고, 처리 건 한 건과 담당 작업 행은 흐름 정의 id 로 가른다
// (서버의 정본은 업무 DB 의 public.is_system_job — 같은 넷이다)
const SYSTEM_DEFS = new Set(['ask_agent', 'manual_source_extraction', 'manual_golden_check', 'legacy_column_meaning']);
const isSystemJob = x => x && x.kind ? x.kind === 'job' : SYSTEM_DEFS.has(String((x && x.proc_def_id) || '').split('.')[0]);
// 멈춘 단계인가(서버 instances.stuck_kind). 질문 · 문서 추출의 실패는 그 화면이 말하므로 할 일로 세지 않는다
const isStuckTask = t => !!t.stuck && !isSystemJob(t);
const caseMine = todo => { const asked = todo.filter(t => t.draft_status === 'HUMAN_ASKED'), rest = todo.filter(t => t.draft_status !== 'HUMAN_ASKED'); return asked.concat(rest.filter(t => !t.stuck && isHumanTask(t)), rest.filter(isStuckTask)); };
function caseTally(counts, todo) {
  const n = counts && counts.case, mine = caseMine(todo), ids = job => new Set(mine.filter(t => isSystemJob(t) === job).map(t => t.proc_inst_id)).size;
  if (!n) throw new Error('처리 건의 수를 읽지 못했습니다. 흐름 엔진과 포털의 버전이 서로 다를 수 있습니다.');
  const all = Object.values(counts.job || {}).reduce((sum, x) => sum + Number(x || 0), 0);
  return { mine, open: Math.max(0, Number(n.RUNNING || 0) - ids(false)), done: Number(n.COMPLETED || 0) + Number(n.CANCELLED || 0), jobs: Math.max(0, all - ids(true)) };
}
window.hydCases = { mine: caseMine, tally: caseTally, isHumanTask, isStuckTask, isSystemJob };
