/* A161 처리 기록 — 쉬운 말 사전. 도구 이름 · 시스템 · 값 이름 · 단위 · 규칙 식 · 실행 코드를 사람 말로 바꾼다.
   처리 기록(caseRecord.js)이 쓰고, 다른 화면도 window.hydWords 로 쓸 수 있다. 사전에 없는 것은 지어내지 않고 원래 이름을 그대로 둔다.
   원래 이름(id)은 기본으로 숨기고, 화면의 "원래 이름 보기"를 켜면 이름 옆에 작게 보인다(showIds).

   참고: n8n 실행 화면은 노드 이름을 사람이 붙인 이름으로 보이고 원래 종류(type)는 패널 안쪽에만 둔다
   (https://docs.n8n.io/workflows/executions/), Dify tracing-panel 의 노드 제목도 같은 방식이다(web/app/components/workflow/run/node.tsx). */
(function () {
  const W = { showIds: false };
  try { W.showIds = localStorage.getItem('hyd:record:ids') === '1'; } catch (_) { /* 저장소가 없으면 기본(숨김) */ }

  /* ---------------------------------------------------------------- 시스템 (어디에 물었나 · 어디에 했나) */
  // 도구 서버 표시 이름 — 포털 전체(도구 연결 · 에이전트 · 시험 비교 · 질문 · 처리 기록)가 이 표 하나를 쓴다
  const SERVERS = {
    neo4j: '지식 그래프', 'hyd-dmn': '판단 서비스', enterprise: '업무 자료 (생산 · 구매 · 정비)', 'enterprise-maint': '정비 업무 자료',
    'enterprise-purchase': '구매 업무 자료', 'hyd-effects': '메일 · 알림', effects: '메일 · 알림',
  };
  // 등록한 설명이 한국어면 그것, 아니면 위 표, 둘 다 없으면 서버 이름 그대로(학생이 지은 이름은 내부어가 아니다)
  W.serverName = (name, description) => description && /[가-힣]/.test(description) ? description.split(/\r?\n/)[0] : SERVERS[name] || name || '';
  // 그래프에 있는 시스템 · 구동기(sys:* · actr:*)의 화면 이름은 이름 사전 names.json 한 곳(생성기 portal_names.py 의 PLAIN 표)이 정한다.
  // 여기에는 그래프에 없는 감시 주체(업무 감시가 연 처리 건의 observedBy)와, 같은 대상을 서비스 이름으로 부르는 id → 그래프 id 만 둔다.
  const MONITORS = { 'sys:erp-monitor': '재고 감시', 'sys:cmms-monitor': '정비 계수기 감시' };
  const SAME = { detector: 'sys:cep' };
  W.system = raw => {
    if (!raw) return '';
    const id = SAME[raw] || raw;
    if (MONITORS[id]) return MONITORS[id];
    if (/^sen:/.test(id)) return `센서 ${String(id).slice(4).toUpperCase()}`;
    if (/^(sys|actr):/.test(id)) return (UI.names && UI.names[id]) || id.replace(/^\w+:/, '').replace(/[-_]/g, ' ');
    return SERVERS[id] || id;
  };

  /* ---------------------------------------------------------------- 값 이름 · 단위 (센서 태그 · 판단 사실 · 업무 값) */
  const F = {
    ts1: ['유온', '℃'], ts2: ['유온 2', '℃'], ts4: ['캐비닛 온도', '℃'], t_amb: ['주변 온도', '℃'], ce: ['냉각 효율', '%'], ps1: ['토출 압력', 'bar'], fs1: ['유량', 'L/min'],
    vs1: ['진동', 'mm/s'], load: ['펌프 부하', '%'], loadsp: ['펌프 부하 설정', '%'], fanspeedsp: ['쿨러 팬 속도 설정', '%'], load_pct: ['펌프 부하', '%'], fan_pct: ['팬 속도', '%'], score: ['경보 점수', ''], ts1_slope: ['유온 상승 속도', '℃/설비 초']   /* 감지기 기울기는 설비 시간(TIME_SCALE 배속) 1초당 — G3b-25 */,
    vs1_slope: ['진동 상승 속도', '(mm/s)/설비 초'], cooler_health: ['쿨러 상태', ''], plc_mode: ['운전 모드', ''], plc_state: ['설비 상태', ''], hot_lot_qty: ['출하 대기 로트', '개'],
    order_due_h: ['납기까지', '시간'], fan100_hours: ['팬 100 % 운전 누적', '시간'], standby_ready: ['예비 설비 준비', ''], order_customer_tier: ['고객 등급', ''],
    order_penalty_per_h: ['납기 지연 위약금', '만 원/시간'], hot_lot_claim: ['출하 로트 클레임', '만 원'], oil_analysis_out_of_spec: ['오일 분석 기준 밖', ''],
    cause: ['판정 원인', ''], pattern: ['이상 패턴', ''], failure_mode: ['고장 유형', ''], severity: ['심각도', ''], alertid: ['경보 번호', ''], alert_id: ['경보 번호', ''],
    // 정기 정비 (CMMS 계수기 · 계획)
    hours_since_pm: ['마지막 정비 뒤 운전시간', '시간'], pm_since_h: ['마지막 정비 뒤 운전시간', '시간'], pm_interval_h: ['정비 주기', '시간'], pm_tolerance_pct: ['허용 오차', '%'],
    pm_notice_h: ['사전 알림', '시간'], pm_due_in_h: ['정비 기한까지', '시간'], pm_limit_in_h: ['허용 한도까지', '시간'], hours_at_next_window: ['정비할 때의 운전시간', '시간'],
    hours_at_following_window: ['미뤄서 정비할 때의 운전시간', '시간'], pm_crew_available: ['정비 가능 인원', '명'], spare_available: ['씰 키트 가용 재고', '개'],
    next_window_at: ['다음 정비 시간', ''], next_window_in_h: ['다음 정비 시간까지', '시간'], next_window_label: ['다음 정비 시간 구분', ''], next_window_crew_size: ['다음 정비 시간의 작업 인원', '명'],
    night_window_in_h: ['예정된 정비 시간까지', '시간'], night_window_at: ['예정된 정비 시간', ''], cycle: ['정비 차례', '번째'], package: ['정비 묶음', ''], kit_qty: ['키트 수량', '개'],
    kit_part_no: ['키트 부품', ''], bundle_peer: ['함께 정비할 설비', ''], bundle_peer_since_h: ['함께 정비할 설비 운전시간', '시간'], pm_window_open: ['정비 시간 열림', ''],
    configured_base_package: ['등록된 기본 정비 내용', ''], package_semantics: ['정비 내용의 구분', ''],
    // 예비품 (구매 · 재고 관리 재고 · 견적)
    part_no: ['부품 번호', ''], name: ['이름', ''], on_hand: ['현재고', '개'], reserved: ['정비 예약', '개'], available: ['가용 재고', '개'], on_order: ['입고 예정', '개'],
    spare_gap: ['재주문점과의 차이', '개'], reorder_point: ['재주문점', '개'], target_stock: ['목표 재고', '개'], need_qty: ['필요 수량', '개'], need_by_days: ['필요일까지', '일'],
    below_since: ['기준 아래로 내려간 시각', ''], spare_quotes: ['공급사 견적', ''], po_amount: ['발주 금액', '만 원'], lead_slack_days: ['납기 여유', '일'],
    supplier_fail_rate: ['공급사 불량률', ''], supplier_avl: ['승인 공급사(AVL)', ''], approved_amount: ['승인 금액', '만 원'], approved_qty: ['수량', '개'], approved_supplier: ['공급사', ''], approved_supplier_name: ['공급사 이름', ''],
    approved_unit_price: ['단가', '만 원'], approved_part_no: ['부품', ''], lead_d: ['리드타임', '일'], delay_d: ['공급사 지연', '일'],
    // 업무 사실 (MES · 구매 · 재고 관리)
    due_in_h: ['납기까지', '시간'], remaining_qty: ['남은 수량', '개'], rate_per_h: ['시간당 생산', '개/시간'], alt_rate_per_h: ['대체 설비 시간당', '개/시간'], alt_free_h: ['대체 설비 빌 때까지', '시간'],
    changeover_h: ['전환 시간', '시간'], fg_stock: ['완제품 재고', '개'], ship_in_h: ['출하까지', '시간'], penalty_per_h: ['납기 지연 위약금', '만 원/시간'], failure_cost: ['고장 비용', '만 원'],
    claim_cost: ['클레임 비용', '만 원'], customer_tier: ['고객 등급', ''], order_id: ['생산 주문', ''], sales_order: ['판매 계약', ''],
  };
  // 학생 현장 처리 건(가상 설비가 아닌 설비 — 서버 plant_case 가 false)에서는 그 흐름이 붙인 칸 이름(caseFields)이 실습장 사전을 이긴다 — 학생 흐름의
  // load(kN)가 「펌프 부하 %」로, cycle 이 「정비 회차」로 보였다(2026-11-25 감사). 그 칸에는 실습장 단위도 붙이지 않는다(W.unit)
  const own = k => (W.caseFieldsFirst && W.caseFields && W.caseFields[k]) || null;
  W.fieldName = (key, context) => { const k = String(key || ''); if (own(k)) return own(k); if(k==='package' && context?.package_semantics==='base_interval_configuration') return '등록된 기본 정비 내용'; const f = F[k] || F[k.toLowerCase()]; return f ? f[0] : UI.terms['var.' + k] || W.caseFields?.[k] || k.replace(/_/g, ' '); };   // 실습장 처리 건은 화면 사전이 이긴다 — 처리 건 정의의 칸 설명(caseFields)은 사전에 없는 칸에만
  // 판단에 쓴 값(provenance 한 줄)의 이름: 지식이 붙인 입력 이름을 그대로 쓰되, 화면이 한 이름으로 부르기로 한 것(납기 지연 위약금)은 그 이름으로. 이름 끝의 단위는 옆 칸의 값이 말한다
  W.inputName = p => UI.words(p.name || W.fieldName(p.variable)).replace(/ \((만 ?원|h|개|명)\)$/, '');
  W.setpointsText = data => {
    const s = data?.setpoints;
    if (!s) return '';
    return [['FanSpeedSP', '쿨러 팬 속도'], ['LoadSP', '펌프 부하']].map(([k, label]) =>
      s.before?.[k] != null && s.after?.[k] != null ? `${label} ${s.before[k]} % → ${s.after[k]} %` : '').filter(Boolean).join(' · ');
  };
  W.effectText = (job, d) => {
    if (!['EFFECT_COMPENSATION', 'EFFECT_REVIEW'].includes(job)) return '';
    // 한 문장씩: 누가(기록에 있을 때만) 무엇을 했나 → 사유 → 결과 건수. 기록에 없는 사람을 지어 넣지 않는다
    const actor = d.by ? `${W.who(d.by)}${d.role ? `(${W.who(d.role)})` : ''}` : '';
    const subject = actor ? `${actor}${W.josa(W.who(d.by), '이/가')} ` : '';      // 괄호 속 역할이 아니라 이름에 맞춘 조사(「담당자(구매 담당)가」)
    const why = String(d.reason || '기록 없음').trim(), reason = ` 사유: ${why}${/[.!?…]$/.test(why) ? '' : '.'}`;
    if (job === 'EFFECT_REVIEW') return `${subject}되돌릴 수 없는 이전 조치의 영향을 확인했습니다. 조치를 되돌린 것은 아닙니다.${reason}`;
    // 요청했다는 것보다 어떻게 됐는지가 먼저다 — 거절된 되돌리기가 「되돌리도록 요청했습니다」로만 보이고 까닭은 어디에도 없었다
    const results = d.results || [], failed = results.filter(r => !r.ok), done = results.length - failed.length, errors = [...new Set(failed.map(r => String(r.error || '').replace(/[.\s]+$/, '')).filter(Boolean))].join(' / ');
    const cause = failed.length ? ` 까닭: ${errors ? W.text(errors) : '기록 없음'}.` : '';
    return `${subject}${!results.length ? '이전 조치를 되돌리도록 요청했습니다' : !failed.length ? `이전 조치 ${done}건을 되돌렸습니다` : done ? `이전 조치 ${done}건을 되돌렸고, ${failed.length}건은 되돌리지 못했습니다` : '이전 조치를 되돌리려 했지만 되돌리지 못했습니다'}.${cause}${reason}`;
  };
  W.deferralReason = record => {
    const assessment=record?.assessment || record || {};
    return W.text(assessment.reason || record?.reason || '보류 사유 기록 없음').replace(/\bWO_RESCHEDULE\b/g,W.code('WO_RESCHEDULE'));
  };
  W.deferralEvidenceHtml = record => {
    const e=UI.esc || esc, assessment=record?.assessment || record || {};
    const response=assessment.evidence?.evaluate_cards, evaluated=response?.result==='ok' ? response.document : null;
    const options=Array.isArray(evaluated?.options) ? evaluated.options : null;
    // 「실행 기록이 아니다」는 이 머리 한 곳에서만 말한다 — 대안마다 되풀이하지 않는다
    const body=options ? `<p>보류할 때 평가한 조치 후보는 ${options.length}개입니다. 평가만 했고 승인이나 실행은 하지 않았습니다.</p>`+
      options.map(option=>`<section data-deferral-option><h4>${e(option?.name && option.name!==option.id ? W.text(option.name) : '이름 없는 조치 후보')}</h4><p>${option?.feasible===false ? '후보에서 제외된 안입니다.' : option?.feasible===true ? '평가할 때 후보였던 안입니다.' : '후보가 될 수 있는지 확인한 기록이 없습니다.'}</p>${W.maintenanceHtml(option)}${!option?.maintenancePlan && !option?.maintenanceDiagnostics ? (option?.violations || []).map(v=>`<p>${e(v.annotation ? W.text(v.annotation) : '제외 사유 설명이 기록에 없습니다.')}</p>`).join('') : ''}</section>`).join('')
      : '<p>조치 후보를 평가한 기록이 없습니다. 조회하지 못한 값이 있어서이고, 그 값이 0이거나 문제가 없다는 뜻은 아닙니다.</p>';
    return `<div data-deferral-evidence><p><b>판단을 보류했습니다.</b> 이 단계는 아직 끝나지 않았습니다.</p><p>${e(W.deferralReason(record))}</p>${body}`+
      UI.raw(assessment, { title: '보류 평가 근거 원문' }).replace('<details','<details data-deferral-raw')+'</div>';
  };
  /* 정기 정비 안 한 장(승인 카드 · 처리 기록 · 보류 근거가 함께 쓴다). 읽는 차례:
     ① 이 안을 고르면 무엇이 일어나는가 한 문장(서버가 준 계획 값으로만 만든다 — 없는 값은 「기록에 없습니다」) ② 판단에 걸리는 것(제외 · 실행 불가 · 인력 부족)
     ③ 수치 근거는 「설비별 근거」 접기 ④ 원문 접기. */
  const pmCount = (v, unit = '시간') => typeof v === 'number' && Number.isFinite(v) ? `${W.num(v)}${unit}` : '기록 없음';
  const pmAsset = a => typeof a === 'string' && /^HYD-\d+$/.test(a) ? a : UI.names?.[a] || '설비 이름 없음';
  const pmAssets = plan => (Array.isArray(plan?.assets) ? plan.assets : []).filter(row => row && typeof row === 'object').map(row => pmAsset(row.asset));
  // 부품을 어떻게 다루는가 한 문장 — 서버 계획의 stock_effect 세 값만 안다
  function pmStockSentence(plan) {
    const named = new Map((plan.assets || []).flatMap(a => a?.parts || []).map(p => [p?.part_no, p?.name]));      // 합계 줄에는 부품 번호뿐이다 — 이름은 설비별 부품 줄에 있다
    const totals = (Array.isArray(plan.parts_totals) ? plan.parts_totals : []).filter(p => p && typeof p.qty === 'number')
      .map(p => `${p.name || named.get(p.part_no) || p.part_no || '부품'} ${W.num(p.qty)}개`).join(', ');
    const parts = totals ? `필요한 부품(${totals})` : '필요한 부품';
    if (plan.stock_effect === 'reserve') return `${parts}은 예약해 둡니다.`;
    if (plan.stock_effect === 'issue') return `${parts}은 창고에서 출고합니다.`;
    if (plan.stock_effect === 'preserve') return '기존 정비 요청에 잡아 둔 부품을 그대로 씁니다.';
    return '부품을 어떻게 처리하는지는 기록에 없습니다.';
  }
  // 이 안을 고르면 일어나는 일 한 문장: 대상 설비 · 정비 시간 · 정비 요청(새로 등록 / 기존 요청 일정 변경)
  function pmPlanSentence(plan) {
    const assets = pmAssets(plan), who = assets.join(' · ');
    const window = plan.window, start = window?.starts_at ? UI.dateTime(window.starts_at) : '';
    const together = plan.scope === 'bundle' && assets.length > 1 ? '함께 ' : '';
    if (plan.code === 'WO_RESCHEDULE') {
      const order = `${who ? who + '의 ' : ''}기존 정기 정비 요청${plan.ref ? ' ' + plan.ref : '(번호 기록 없음)'}`;
      const to = window?.immediate === true ? '지금으로 ' : start ? `${start}${W.josa(start, '으로/로')} ` : '';
      return `${order}의 정비 시간을 ${to}바꾸는 안입니다. 새 정비 요청은 만들지 않습니다.${to ? '' : ' 바꿀 정비 시간은 기록에 없습니다.'}`;
    }
    if (plan.code === 'WO_CREATE') {
      const when = window?.immediate === true ? '지금 바로 ' : start ? `${start}에 ` : '';
      return `${who ? `${who}${W.josa(who, '을/를')} ` : ''}${when}${together}정비하는 안입니다. 새 정기 정비 요청을 등록합니다.${when ? '' : ' 정비 시간은 기록에 없습니다.'}`;
    }
    return '정비 계획의 종류가 기록에 없어, 이 안이 무엇을 실행하는지 말할 수 없습니다.';
  }
  // told: 제외 까닭을 부르는 자리(후보 표의 그 줄 · 근거 판의 「제외 사유」)가 이미 말했다 — 같은 말을 이 안에서 되풀이하지 않는다. asset: 이 판단의 설비 —
  // 한 대만 정비하는 안의 검사 근거에도 함께 묶을 수 있는 설비의 값까지 실려 와 「대상 2대」로 보였다. 그 안이 정비하는 설비만 보인다(원문은 그대로)
  W.maintenanceHtml = (option, { told = false, asset = '' } = {}) => {
    const given=option?.maintenanceDiagnostics, plan=option?.maintenancePlan, mine=given?.scope==='single' && Array.isArray(given.assets) ? given.assets.filter(a=>a?.asset===asset) : [], diagnostics=mine.length ? {...given,assets:mine} : given, excluded=(option?.violations || []).filter(v=>v.rule==='execution:pm-plan');
    if (!plan && !diagnostics && !excluded.length) return '';
    const e=UI.esc || esc;
    const lead=plan ? pmPlanSentence(plan) : diagnostics ? '실행할 정비 계획이 정해지지 않았습니다. 아래는 검사하면서 확인한 근거입니다.' : '정비 실행 계획이 기록에 없습니다.';
    const numbers=[typeof plan?.hours_at_window==='number' ? `정비 시점의 운전시간은 ${W.num(plan.hours_at_window)}시간` : '', typeof plan?.limit_hours==='number' ? `허용 한도는 ${W.num(plan.limit_hours)}시간` : ''].filter(Boolean).join(', ');
    return (excluded.length && told ? '<p>실행할 정비 계획을 세우지 못했습니다. 아래는 검사하면서 확인한 값입니다.</p>' : excluded.length ? `<p><b>정비 계획을 실행할 수 없어 후보에서 제외된 안입니다.</b></p><p>${e(lead)}</p>` : `<p><b>${e(lead)}</b></p>`)+
      (told ? '' : excluded.map(v=>`<p>${e(v.annotation ? W.text(v.annotation) : '제외 사유 설명이 기록에 없습니다.')}</p>`).join(''))+
      (plan && ['WO_CREATE','WO_RESCHEDULE'].includes(plan.code) && Object.prototype.hasOwnProperty.call(plan,'stock_effect') ? `<p>${e(pmStockSentence(plan))}</p>` : '')+
      (numbers ? `<p class="muted">${e(numbers)}입니다.</p>` : '')+
      W.maintenanceScopeHtml(plan || diagnostics,{lead:false,told:told && excluded.length>0})+
      UI.raw({maintenancePlan:plan,maintenanceDiagnostics:given,violations:excluded}, { title: '정비 실행 계획 · 제외 근거 원문' });
  };
  // 정비 범위(대상 설비 · 부품 · 인력)의 근거. lead: 대상과 부품 처리를 문장으로 먼저 말할지 — maintenanceHtml 은 위에서 이미 말했으므로 끈다
  W.maintenanceScopeHtml = (plan, { lead = true, told = false } = {}) => {
    if (!plan || !Object.prototype.hasOwnProperty.call(plan,'scope') && !Object.prototype.hasOwnProperty.call(plan,'assets')) return '';
    const e=UI.esc || esc, n=pmCount;
    const assets=Array.isArray(plan.assets) ? plan.assets : [];
    const yes=(v,ok,no,none)=>v===true ? ok : v===false ? no : none;
    const rows=list=>'<ul>'+list.filter(Boolean).map(([k,v])=>`<li>${e(k)}: ${e(v)}</li>`).join('')+'</ul>';
    let html='';
    if (lead) {
      const names=pmAssets(plan).join(' · ');
      html+=`<p><b>${e(plan.scope==='bundle' && assets.length>1 ? `${names} ${assets.length}대를 같은 정비 시간에 함께 정비하는 계획입니다.` : names ? `${names} 정비 계획입니다.` : '정비 대상 설비가 기록에 없습니다.')}</b> ${e(pmStockSentence(plan))}</p>`;
    }
    // 판단에 걸리는 것만 접기 밖에 둔다
    if (!told && plan.ready===false) html+='<p class="muted" data-tone="danger">검사 결과 지금은 실행할 수 없는 계획입니다. 까닭은 설비별 근거에 있습니다.</p>';
    else if (!told && !(plan.scope==='bundle' && assets.length===2) && !(plan.scope==='single' && assets.length===1)) html+='<p class="muted" data-tone="danger">정비 대상 범위 기록이 계획과 맞지 않습니다. 설비별 근거를 확인하세요.</p>';
    const staff=plan.staffing && typeof plan.staffing==='object' ? plan.staffing : null;
    if (!told && staff?.arrangement_required===true && staff.confirmed!==true) html+=`<p class="muted" data-tone="danger">정비 인력을 더 확보해야 합니다${typeof staff.shortfall==='number' ? ` (${W.num(staff.shortfall)}명 부족)` : ''}.</p>`;
    let detail=assets.map(row=>{
      if(!row || typeof row!=='object') return '<p>이 설비의 정비 근거를 읽지 못했습니다.</p>';
      const service=row.service || {}, parts=Array.isArray(row.parts) ? row.parts : [], a=row.applicability;
      const name=service.package_name || (typeof service.package_interval_h==='number' ? n(service.package_interval_h)+' 정비 묶음' : '이번 차례 정비 묶음 기록 없음');
      const check=a && typeof a==='object' ? [
        ['같은 기종 범위(원문 기준)',yes(a.source_model_member,'확인됨','범위 밖','확인 기록 없음')],
        ['운전시간 하한',`${n(a.lower_hours)} (실제 ${n(a.observed_hours)}) — ${yes(a.lower_hours_met,'충족','미달','판정 기록 없음')}`],
        ['정비 시점 운전시간',`${n(a.target_hours)} (허용 상한 ${n(a.limit_hours)}) — ${yes(a.within_limit,'상한 이내','상한 초과','판정 기록 없음')}`],
        ['공통 정비 시간',yes(a.common_window_verified,'확인됨','맞지 않음','확인 기록 없음')+(a.common_start ? ` (${UI.dateTime(a.common_start)})` : '')],
      ] : [['같은 기종 · 운전시간 · 공통 정비 시간 검사','기록 없음']];
      const partRows=parts.length ? '<p>부품</p><ul>'+parts.map(p=>`<li>${e(p?.name || p?.part_no || '부품 이름 없음')}${p?.name && p?.part_no ? ` (${e(p.part_no)})` : ''}: 필요 ${e(n(p?.qty,'개'))}, 가용 ${e(n(p?.available,'개'))}, ${yes(p?.verified,'근거 확인됨','근거 확인 안 됨','근거 검증 기록 없음')}${plan.stock_effect==='issue' ? `, 현재고 ${e(n(p?.on_hand,'개'))}, 이미 예약한 수량 ${e(n(p?.reserved,'개'))}` : plan.stock_effect==='preserve' ? `, 기존 정비 요청에 잡아 둔 수량 ${e(n(p?.owned_qty,'개'))}` : ''}</li>`).join('')+'</ul>' : '<p>이 설비의 부품 근거는 기록에 없습니다.</p>';
      return `<div data-pm-asset="${e(row.asset)}"><h4>${e(pmAsset(row.asset))} — ${e(name)}</h4>`+rows([
        service.package_sop ? ['원문 절차',service.package_sop] : null,
        ['정비 간격',n(service.interval_h)],['마지막 정비 뒤 운전시간',n(service.since_pm_h)],['누적 운전시간',n(service.total_h)],
        ['마지막 정비 때의 누적 운전시간',n(service.last_service_total_h)],['이번 정비 기준 누적 운전시간',n(service.next_due_total_h)],['정비 차례',n(service.service_position,'번째')],
        typeof service.package_interval_h==='number' ? ['이번 차례 정비 묶음의 간격',n(service.package_interval_h)] : null,
        ...check])+partRows+'</div>';
    }).join('');
    if (staff) detail+='<h4>정비 인력</h4>'+rows([['필요',n(staff.required,'명')],['가용',n(staff.available,'명')],['부족',n(staff.shortfall,'명')],
      ['확보 여부',staff.confirmed===true ? '확보를 확인한 기록 있음' : staff.arrangement_required===true ? '더 확보해야 함' : '확보를 확인한 기록 없음']]);
    if (Array.isArray(plan.parts_totals) && plan.parts_totals.length) detail+='<h4>전체 대상 설비의 부품 필요량</h4><ul>'+plan.parts_totals.map(p=>`<li>${e(p?.name || p?.part_no || '부품 번호 기록 없음')}: 필요 ${e(n(p?.qty,'개'))}, 가용 ${e(n(p?.available,'개'))}</li>`).join('')+'</ul>'+UI.raw(plan.parts_totals, { title: '전체 부품 근거 원문' });
    return html+(detail ? UI.fold(`설비별 근거 (대상 ${assets.length}대)`,detail) : '');
  };
  W.maintenanceReceiptSummary = (receipt, { performs } = {}) => {
    const after=receipt?.after, plan=after?.plan, orders=Array.isArray(after?.orders) ? after.orders : [];
    const complete=orders.length && orders.every(o=>o && typeof o.asset==='string' && typeof o.ref==='string' && o.ref && typeof o.status==='string');
    if(!complete) return '정비 요청을 등록한 기록이 없어, 등록됐는지 알 수 없습니다.';
    if(plan?.scope==='bundle' && (!Array.isArray(plan.assets) || plan.assets.length!==2 || orders.length!==2 || !plan.assets.every(a=>orders.some(o=>o.asset===a.asset)))) return '두 설비를 함께 정비하는 계획인데 등록 기록의 설비 범위가 다릅니다. 두 대 모두 등록됐다고 볼 수 없습니다.';
    if(orders.every(o=>['취소됨','취소'].includes(o.status))) return `${orders.map(o => pmAsset(o.asset)).join(' · ')} 정비 요청이 취소된 것으로 기록됐습니다.`;
    // 정비를 마쳤는지를 어디서 보는가: 이 흐름에 정비 수행 단계가 있을 때만 그 단계를 가리킨다(performs). 없는 흐름(정기 정비)은 등록까지가 이 처리 건의 일이다
    return `정비 관리에 ${orders.map(o => pmAsset(o.asset)).join(' · ')} 정비 요청을 등록했습니다.${performs === true ? ' 정비를 마쳤는지는 정비 수행 단계에서 확인합니다.' : performs === false ? ' 이 흐름은 정비 요청 등록까지 하고, 정비 수행은 다루지 않습니다.' : ''}`;
  };
  W.unit = key => { const k = String(key || ''); if (own(k)) return ''; const f = F[k] || F[k.toLowerCase()]; return f ? f[1] : ''; };
  W.known = key => !!(F[key] || F[String(key || '').toLowerCase()]);
  const STATES = UI.states;   // 상태 이름은 ui.js 표 하나(UIUX_PLAN §5) — 여기 사본을 두지 않는다(W2-03: STOP 「정지」/「계획 정지」가 갈렸다)
  W.num = v => {
    if (typeof v !== 'number' || !Number.isFinite(v)) return v;
    const a = Math.abs(v);
    return v.toLocaleString('ko-KR', { maximumFractionDigits: a >= 100 ? 0 : a >= 10 ? 1 : a >= 1 ? 2 : 3 });
  };
  // 값 하나를 화면 말로: 숫자는 자릿수 · 단위, 참거짓은 예 · 아니요, 상태 코드는 한국어, id 는 이름
  W.value = (key, v) => {
    if (v == null || v === '') return '–';
    if (v === true) return '예';
    if (v === false) return '아니요';
    if (typeof v === 'number' && key === 'supplier_fail_rate') return `${W.num(Math.round(v * 1e6) / 1e4)} %`;      // 비율(0.02)은 같은 값을 백분율(2 %)로 적는다
    if (typeof v === 'number' && key === 'spare_gap') return v ? `${W.num(Math.abs(v))}개 ${v < 0 ? '모자람' : '남음'}` : '없음';      // 가용 재고 − 재주문점: 「가용 재고 −2개」는 재고가 마이너스로 읽혔다
    if (typeof v === 'number') { const u = W.unit(key); return `${W.num(v)}${u ? (/^[가-힣]/.test(u) ? '' : ' ') + u : ''}`; }
    if (typeof v === 'string') {
      if(key==='package_semantics' && v==='base_interval_configuration') return '등록된 기본 정비 설정(이번 차례에 고른 정비 묶음은 아님)';
      if (/^\d{4}-\d\d-\d\dT/.test(v)) return UI.dateTime(v);
      if (STATES[v]) return STATES[v];
      if (key === 'pattern' || /^[A-Z][A-Z_]+$/.test(v) && W.pattern(v) !== v) return W.pattern(v);
      return W.text(v);
    }
    if (Array.isArray(v)) return `${v.length}건`;
    return '…';
  };

  /* ---------------------------------------------------------------- 경보 패턴 · 규칙 식 */
  /* 원인 이름표 — 판단 origin.cause_route(dmn-mcp 가 실제로 원인을 받아 준 근거). 센서 진단(증상 → 고장 유형 ← 원인)이 아닌 업무 경보의
     원인은 고장 판정이 아니라 "왜 이 부품인가"(재고: 부품 → 그 부품이 고치는 원인) · "왜 이 정비인가"(정기 정비: 정비가 막는 고장의 원인)다.
     칸이 없는 판단(이 칸 이전 기록)은 진단 이름표 — 그때 판단 기록은 모두 진단 근거 문장으로 적혔다. 모르는 값은 지어내지 않고 실패한다. */
  const CAUSE_WORDS = {
    'purchase-part': { cause: '구매 대상 부품', failureMode: null, input: null, inputFm: null,
      found: () => { throw new Error('구매 부품 경로는 고장 원인을 판정하지 않습니다'); } },
    diagnosis: { cause: '원인', failureMode: '고장 유형', found: c => `원인을 ‘${c}’${W.josa(c, '으로/로')} 보고`, input: null, inputFm: null },
    part: { cause: '이 부품이 고치는 원인', failureMode: '그 원인이 일으키는 고장', found: c => `이 부품이 고치는 원인 ‘${c}’${W.josa(c, '을/를')} 찾고`,
            input: '이 부품이 고치는 원인', inputFm: '그 원인이 일으키는 고장' },
    prevention: { cause: '정기 정비로 막는 원인', failureMode: '정기 정비로 막는 고장', found: c => `정기 정비로 막는 원인 ‘${c}’${W.josa(c, '을/를')} 찾고`,
                  input: '정기 정비로 막는 원인', inputFm: '정기 정비로 막는 고장' },
  };
  W.causeWords = route => {
    if (route == null) return CAUSE_WORDS.diagnosis;
    if (!CAUSE_WORDS[route]) throw new Error(`판단 origin.cause_route를 모릅니다: ${route}`);
    return CAUSE_WORDS[route];
  };
  W.startValue = (key,value) => {
    if (value==null || value==='') return '값 없음';
    // 사건 · 경보 번호는 내부 번호라 값 자리에 그대로 내지 않는다 — 연결돼 있다는 사실만(번호 원문은 그 화면의 원문 접기에). 이 문장은 여기 한 곳(taskDetail 도 이 함수를 쓴다)
    if (['incident','alert_id','alertId'].includes(key)) return '연결됨';
    if (key==='pattern') { const label=W.pattern(value); return label===value ? '이상 패턴 이름 없음' : label; }
    return W.value(key,value);
  };
  W.pattern = code => UI.patternName(code);   // 경보 패턴 이름표는 ui.js 하나
  const OPS = { '>': '보다 높음', '>=': '이상', '<': '보다 낮음', '<=': '이하', '==': '같음', '!=': '다름' };
  W.op = op => OPS[op] || op;
  // 비교 기호 하나(식 기호 · 규칙의 낱말 연산자 lt · gte … 모두) — 화면의 다른 사본(taskDetail OP · hitl · caseRecord 삼항)은 이것을 쓴다(W1-11)
  W.sym = op => ({ '>=': '≥', '<=': '≤', '==': '=', '!=': '≠', lt: '<', lte: '≤', le: '≤', gt: '>', gte: '≥', ge: '≥', eq: '=', ne: '≠' })[op] || op;
  // 증거 규칙의 집계 이름(avg · slope …) — 원문 낱말을 화면에 내지 않는다
  W.agg = a => ({ avg: '평균', mean: '평균', min: '최솟값', max: '최댓값', slope: '변화율', last: '마지막 값', latest: '최신값', sum: '합계', count: '개수' })[a] || a || '';
  /* 증거 하나(지식의 Evidence — 원인을 뒷받침하는 관측)의 화면 말. 증거의 이름은 「최근 30초 냉각 효율 평균 저하」처럼 조건의 이름이라 바로 뒤에 잰 값을 붙이면
     「저하 46.2 %」(46.2 %나 떨어졌다)로 읽힌다 — 멀쩡한 설비가 「저하 84 %」로 보였다. 이름과 값을 잇지 않고, 무엇을 쟀나 · 잰 값 · 기준 · 맞았나로 갈라 낸다.
     판단 근거 · 규칙 판단 · 처리 기록 · 문서 검토가 이 함수 하나를 쓴다.
       W.evidence({ name: '최근 30초 냉각 효율 평균 저하', tag: 'CE', expect: 'lt', threshold: 70, value: 46.2, passed: true })
         → { what: '최근 30초 냉각 효율 평균', value: '46.2 %', limit: '70 % 미만', met: true, verdict: '맞음', say: '최근 30초 냉각 효율 평균 46.2 %' }
     무엇을 쟀나 = 기간 + 태그의 화면 이름 + 셈. 기간과 셈은 칸(window_seconds · aggregate)이 있으면 그 칸, 없으면 이름에서 읽는다(판단 결과는 이름으로만 준다 — card.rank_causes).
     화면 사전이 모르는 태그이거나 기준이 없는 증거는 지어내지 않고 지식의 이름 그대로 두며, 그때 say는 「이름 · 잰 값 …」으로 가른다. met: 값을 읽지 못했으면 null. field: 이 문서가 새로 넣는 센서의 이름(hitl.js) */
  const BOUND = { lt: '미만', lte: '이하', gt: '초과', gte: '이상' };
  const spanText = s => `최근 ${s % 3600 === 0 ? `${s / 3600}시간` : s % 60 === 0 ? `${s / 60}분` : `${s}초`}`;
  W.evidence = (x, { field = '' } = {}) => {
    const tag = String(x.tag || (x.coverage && x.coverage.tag) || '').toLowerCase(), name = String(x.name || '').trim(), human = x.source === 'human_input';
    const unit = human ? x.unit || '' : field ? '' : W.unit(tag), withUnit = v => `${v}${unit ? (/^[가-힣]/.test(unit) ? '' : ' ') + unit : ''}`;
    const label = field || own(tag) || (W.known(tag) ? (UI.names && UI.names['in:' + tag]) || W.fieldName(tag) : '');
    const bounded = !human && typeof x.threshold === 'number' && !!BOUND[x.expect], seconds = Number(x.window_seconds ?? x.windowSeconds);
    const span = seconds > 0 ? spanText(seconds) : (/최근\s*\d+\s*(?:초|분|시간)/.exec(name) || [''])[0], agg = x.aggregate ? W.agg(x.aggregate) : (/평균|최댓값|최솟값|변화율|합계/.exec(name) || [''])[0];
    const what = label && bounded ? [span, label, agg].filter(Boolean).join(' ') : name || label || '이름 없는 증거';
    // 반올림한 값이 기준과 같은 글이 되면(69.96 → 70, 기준 70 미만) 판정과 어긋나 보인다 — 그때는 자리를 더 보인다
    const raw = human ? x.measured : x.value, digits = v => v.toLocaleString('ko-KR', { maximumFractionDigits: 3 });
    const value = typeof raw === 'number' && Number.isFinite(raw) ? withUnit(bounded && raw !== x.threshold && W.num(raw) === W.num(x.threshold) ? digits(raw) : W.num(raw)) : raw != null && raw !== '' ? withUnit(raw) : '';
    const met = x.status === 'UNKNOWN' || x.passed == null || x.error || (!human && x.value == null) ? null : !!x.passed;
    return { what, value, limit: bounded ? `${withUnit(W.num(x.threshold))} ${BOUND[x.expect]}` : '', met, verdict: met == null ? '확인하지 못함' : met ? '맞음' : '맞지 않음',
      say: !value ? what : label && bounded ? `${what} ${value}` : `${what} · 잰 값 ${value}` };
  };
  // "TS1 > 55 and CE < 70 and slope(TS1) > 0" → "유온 > 55 ℃ 그리고 냉각 효율 < 70 % 그리고 유온 오르는 중"
  // 설비 태그: 센서(TS1 · PS1 …) · 냉각 효율(CE) · 구동 설정값(LoadSP · FanSpeedSP, it/neo4j/v2/instances.cypher 의 Actuator resource)
  const TAG = String.raw`[A-Z]{2,3}\d|CE|LoadSP|FanSpeedSP`;
  // 경보가 꺼지려면 그 값이 어디까지 가야 하나 — 해제 규칙(alert.evidence.definition.clearRule, 「TS1 < 52 and slope(TS1) <= 0」)에서 그 태그의 문턱 → { op, limit, met(값), text }. 없으면 null
  W.clearNeed = (alert, tag) => {
    const m = new RegExp(`(?:^|[^\\w(])${tag}\\s*(<=|<|>=|>)\\s*(-?\\d+(?:\\.\\d+)?)`, 'i').exec(String(((alert || {}).evidence || {}).definition?.clearRule || '')); if (!m) return null;
    const key = String(tag).toLowerCase(), limit = Number(m[2]), unit = W.unit(key), name = W.fieldName(key);
    return { op: m[1], limit, met: v => ({ '<': v < limit, '<=': v <= limit, '>': v > limit, '>=': v >= limit }[m[1]]),
      text: `경보는 ${name}${W.josa(name, '이/가')} ${W.num(limit)}${unit ? ' ' + unit : ''} ${{ '<': '아래로 내려가야', '<=': '이하로 내려가야', '>': '위로 올라가야', '>=': '이상으로 올라가야' }[m[1]]} 꺼집니다` };
  };
  W.rule = expr => {
    if (!expr) return '';
    return String(expr)
      .replace(/PLC\.state\s*==\s*'(\w+)'/g, (m, st) => `설비 상태 ${STATES[st] || st}`)
      .replace(/slope\((\w+)\)\s*>\s*0(?:\.0+)?/gi, (m, t) => `${W.fieldName(t.toLowerCase())} 오르는 중`)
      .replace(/slope\((\w+)\)\s*<=\s*0(?:\.0+)?/gi, (m, t) => `${W.fieldName(t.toLowerCase())} 더 오르지 않음`)
      .replace(new RegExp(String.raw`\b(${TAG})\s*(>=|<=|>|<|==)\s*(-?[\d.]+)`, 'g'), (m, t, op, n) => `${W.fieldName(t.toLowerCase())} ${op} ${n}${W.unit(t.toLowerCase()) ? ' ' + W.unit(t.toLowerCase()) : ''}`)
      .replace(new RegExp(String.raw`\b(${TAG})\b`, 'g'), t => W.fieldName(t.toLowerCase()))
      .replace(/\s+and\s+/gi, ' 그리고 ').replace(/\s+or\s+/gi, ' 또는 ').replace(/>=/g, '≥').replace(/<=/g, '≤');
  };
  // 지식의 관계에 글로 적힌 조건(「VS1 ≥ 2.0 mm/s 진동 인터록」 · 「베어링 마모 시 크게」): 태그는 이름으로, 비교는 말로 → 「진동 2.0 mm/s 이상이면 진동 인터록」
  const THAN = { '>=': '이상이면', '≥': '이상이면', '<=': '이하면', '≤': '이하면', '>': '초과면', '<': '미만이면' };
  W.condition = text => String(text || '').replace(new RegExp(String.raw`\b(${TAG})\s*(>=|<=|≥|≤|>|<)\s*(-?[\d.]+)\s*(bar|℃|mm\/s|%|L\/min)?`, 'g'), (m, t, op, n, u) => { const unit = u || W.unit(t.toLowerCase()); return `${W.fieldName(t.toLowerCase())} ${n}${unit ? ' ' + unit : ''} ${THAN[op]}`; });
  // 기준 [tag, op, limit] → "유온 < 55 ℃"
  W.criterion = c => Array.isArray(c) && c.length === 3 ? `${W.fieldName(String(c[0]).toLowerCase())} ${W.sym(c[1])} ${W.num(c[2])}${W.unit(String(c[0]).toLowerCase()) ? ' ' + W.unit(String(c[0]).toLowerCase()) : ''}` : '';

  /* ---------------------------------------------------------------- 실행 코드 (승인 뒤 시스템이 하는 일) */
  const CODES = {
    FAN_SET: ['쿨러 팬 속도', '%'], LOAD_SET: ['펌프 부하', '%'], PUMP_SELECT: ['펌프 전환', ''], WO_CREATE: ['정비 요청 등록', ''], WO_RESCHEDULE: ['기존 정비 요청 일정 변경', ''], WO_COMPLETE: ['정비 요청 완료', ''],
    PR_CREATE: ['발주', ''], GR_CONFIRM: ['입고 · 검수', ''], MAIL: ['메일', ''],
  };
  W.code = c => (CODES[c] || [c])[0];
  // {code, value} 또는 {code, load_pct: 70} → "펌프 부하 70 %"
  W.action = a => {
    if (!a) return '';
    const spec = CODES[a.code];
    const val = a.value != null ? a.value : a.load_pct != null ? a.load_pct : a.fan_pct != null ? a.fan_pct : a.pump != null ? a.pump : null;
    if (!spec) return `${a.name || a.code}${val != null ? ' ' + val : ''}`;
    if (spec[1] && val != null) return `${spec[0]} ${val} ${spec[1]}`;
    return val != null && !/^(sup|SOP)/.test(String(val)) ? `${spec[0]} ${UI.idText(val)}` : spec[0];
  };

  /* ---------------------------------------------------------------- 도구 (무엇을 물었고 무엇을 받았나) */
  const unescapeU = s => String(s).replace(/\\u([0-9a-fA-F]{4})/g, (m, h) => String.fromCharCode(parseInt(h, 16)));
  function parse(x) {
    return UI.normalizeToolOutput(x).value;
  }
  const doc = o => (o && typeof o === 'object' && !Array.isArray(o) && 'document' in o) ? o.document : o;
  const nm = id => W.idName(id);
  const list = (arr, n = 3) => arr.filter(Boolean).slice(0, n).join(', ') + (arr.filter(Boolean).length > n ? ` 외 ${arr.filter(Boolean).length - n}` : '');
  const factsLine = (o, n = 4) => Object.entries(o || {}).filter(([k, v]) => W.known(k) && v != null && typeof v !== 'object').slice(0, n).map(([k, v]) => `${W.fieldName(k,o)} ${W.value(k, v)}`).join(' · ');
  const PURCHASE_TOOLS = new Set(['purchase_context','evaluate_purchase','submit_purchase']);
  W.purchaseTool = raw => {
    const key=UI.toolKey(raw), name=key.startsWith('mcp__hyd-dmn__') ? key.slice('mcp__hyd-dmn__'.length) : key;
    return PURCHASE_TOOLS.has(name) ? name : '';
  };
  function purchaseRecord(output) {
    let value=parse(output);
    if (value?.structured_content || value?.structuredContent) value=parse(value.structured_content || value.structuredContent);
    else if (Array.isArray(value?.content)) value=parse(value.content);
    return value;
  }
  W.purchaseFailed = output => { const record=purchaseRecord(output); return record?.result==='error' || doc(record)?.status==='FAILED'; };
  const purchasePart = part => part && typeof part === 'object' ? [part.name && part.name !== part.id ? part.name : (W.idName(part.id)!==part.id ? W.idName(part.id) : '부품 이름 없음'),part.partNo].filter(Boolean).join(' · ') : '';
  function purchaseQuote(option) {
    const resolved=option?.resolvedSupplier;
    if (!resolved || typeof resolved!=='object') return '';
    const policies={oem:'순정품 견적',lowest_approved:'승인된 대체품 중 최저가',fastest_quote:'가장 빠른 납기'};
    const policy=Object.prototype.hasOwnProperty.call(policies,resolved.policy) ? policies[resolved.policy] : '선정 기준 기록 없음';
    const quote=resolved.quote || {}, label=quote.name;
    const supplier=label && label!==resolved.id ? label : '공급사 이름 없음';
    return [policy,supplier,typeof quote.price==='number' ? `단가 ${W.num(quote.price)}만 원` : '',typeof quote.lead_d==='number' ? `납기 ${W.num(quote.lead_d)}일` : '',quote.avl===true ? '승인 공급사(AVL) 검사 통과' : quote.avl===false ? '승인 공급사(AVL) 검사 미통과' : '승인 공급사(AVL) 검사 기록 없음'].filter(Boolean).join(' · ');   // AVL 문장은 여기 한 곳
  }
  W.purchaseQuote = purchaseQuote;
  W.purchaseEconomics = option => {
    const c=option?.economicComparison;
    if (!c || typeof c!=='object' || Array.isArray(c)) return null;
    return c;
  };
  const costValue = v => typeof v==='number' && Number.isFinite(v) ? `${v.toLocaleString('ko-KR',{maximumFractionDigits:20})}만 원` : '금액 기록 없음';
  W.purchaseCostLabel=option=>`비교 총비용 ${costValue(option?.economicComparison?.total_cost)}`;
  W.purchaseCostSummary = option => {
    const c=W.purchaseEconomics(option);
    return c ? `발주 금액 ${costValue(c.purchase_amount)} · 기대 불량 비용 ${costValue(c.expected_failure_cost)} · 전수 검사 비용 ${costValue(c.inspection_cost)} · 비교 총비용 ${costValue(c.total_cost)}` : '';
  };
  W.purchaseContextHtml = (option, decision = {}) => {
    if (!(option?.actions || []).some(a=>a.code==='PR_CREATE')) return '';
    const values={...(decision.facts || {}),...(option.facts || {})}, part=decision.origin?.part, comparison=W.purchaseEconomics(option);
    const rows=[['구매 대상 부품',purchasePart(part) || (values.part_no || values.spare_part_no ? `부품 번호 ${values.part_no || values.spare_part_no}` : '부품 근거 기록 없음')],
      ...['need_qty','po_amount','lead_slack_days'].filter(k=>values[k]!=null && !(comparison && ['po_amount','need_qty'].includes(k))).map(k=>[W.fieldName(k),W.value(k,values[k])]),
      ['공급사 선정 근거',purchaseQuote(option) || '공급사 선정 근거가 기록에 없습니다.']];
    if (comparison) {
      rows.push(['필요 수량',typeof comparison.quantity==='number' ? `${W.num(comparison.quantity)}개` : '수량 기록 없음'],['견적 단가',costValue(comparison.unit_price)]);
      rows.push(...[['발주 금액','purchase_amount'],['기대 불량 비용','expected_failure_cost'],['전수 검사 비용','inspection_cost'],['비교 총비용','total_cost']].map(([label,key])=>[label,costValue(comparison[key])]));
      rows.push(['견적 불량률',typeof comparison.fail_rate==='number' && Number.isFinite(comparison.fail_rate) ? `${W.num(comparison.fail_rate*100)} %` : '기록 없음']);
      const policy=comparison.policy || {};
      rows.push(['원문 비용 기준',`불량 1개당 손실 ${costValue(policy.loss_per_failure)} · 검사 기준 ${typeof policy.inspection_threshold==='number' ? W.num(policy.inspection_threshold*100)+' % 초과' : '기록 없음'} · 전수 검사비 ${costValue(policy.inspection_cost)}`]);
    } else rows.push(['구매 총비용 비교','비교한 기록이 없습니다.']);
    return `<section class="ap-business" aria-label="구매 요청"><b>구매 요청</b><dl class="kv">${rows.map(([label,value])=>`<dt>${esc(label)}</dt><dd>${esc(value)}</dd>`).join('')}</dl><p class="muted">구매 요청 계획입니다. 승인 전이라 발주하지 않았습니다.</p>${UI.raw({part:part || null,facts:values,resolvedSupplier:option.resolvedSupplier || null,economicComparison:option.economicComparison || null,actions:option.actions}, { title: '구매 요청 근거 원문' })}</section>`;
  };
  W.purchaseAsk = (name, input) => {
    const i=parse(input) || {}, use=name==='purchase_context' ? '부족 재고와 원문 구매 절차 확인' : name==='evaluate_purchase' ? '구매 후보 비교(조회와 계산만)' : '이 처리 건에 구매 판단 등록 요청(승인 전)';
    return [i.asset,i.part_no ? `부품 번호 ${i.part_no}` : '부품 번호 기록 없음',use,name==='evaluate_purchase' && i.overrides && Object.keys(i.overrides).length ? '가정값을 넣은 비교' : ''].filter(Boolean).join(' · ');
  };
  W.purchaseGot = (name, output) => {
    const record=purchaseRecord(output);
    if (record?.result==='error') return `구매 도구가 요청을 처리하지 못했습니다${record.message ? ' · '+W.text(record.message) : ''}`;
    const d=doc(record);
    if (!d || typeof d!=='object' || Array.isArray(d)) return '구매 결과를 읽지 못했습니다. 받은 내용은 원문에 있습니다.';
    if (name==='purchase_context') {
      if (!d.part || typeof d.part!=='object' || Array.isArray(d.part) || typeof d.part.id!=='string' || !d.part.id || typeof d.part.partNo!=='string' || !d.part.partNo || !Array.isArray(d.procedures)) return '구매 부품의 근거를 읽지 못했습니다. 받은 내용은 원문에 있습니다.';
      const execution=d.procedures.filter(p=>p?.executable===true).length, reference=d.procedures.filter(p=>p?.executable===false).length;
      const unknown=d.procedures.length-execution-reference;
      const titles=list(d.procedures.map(p=>p?.name && p.name!==p.id ? p.name : '절차 이름 없음'),3);
      return [purchasePart(d.part),`원문 구매 절차 ${d.procedures.length}개`,titles,`실행 후보 검토 대상 ${execution}개`,`참고 보관 ${reference}개`,unknown ? `사용 방식 기록 없음 ${unknown}개` : '', '근거만 조회했습니다(판단 등록 전)'].filter(Boolean).join(' · ');
    }
    const options=d.options ?? d.result?.options, recommended=d.recommended ?? d.result?.recommended;
    if (!Array.isArray(options) || options.some(o=>!o || typeof o!=='object' || Array.isArray(o))) return '구매 후보를 읽지 못했습니다. 받은 내용은 원문에 있습니다.';
    const chosen=options.find(o=>o.id===recommended), label=chosen?.name && chosen.name!==chosen.id ? chosen.name : recommended ? (W.idName(recommended)!==recommended ? W.idName(recommended) : '추천 조치 이름 없음') : '';
    const quotes=chosen ? [purchaseQuote(chosen),W.purchaseCostSummary(chosen)].filter(Boolean).join(' · ') : list(options.map(o=>[purchaseQuote(o),W.purchaseCostSummary(o)].filter(Boolean).join(' · ')),3);
    const evidence=[purchasePart(d.part ?? d.origin?.part) || '부품 근거 기록 없음',typeof d.facts?.need_qty==='number' ? `필요 수량 ${W.num(d.facts.need_qty)}개` : '',`구매 후보 ${options.length}개`,options.some(o=>o.feasible===false) ? `규정 등으로 제외 ${options.filter(o=>o.feasible===false).length}개` : '',label ? `추천 ‘${label}’` : '추천 기록 없음',quotes].filter(Boolean);
    if (name==='evaluate_purchase') {
      const state=d.status==='NO_FEASIBLE_OPTION' ? '추천할 수 있는 구매 후보 없음' : d.status==='REJECTED_BY_GUARDRAIL' ? '검사 규칙으로 구매 판단 중단' : d.status==='EVALUATED' ? '후보 비교 완료' : '후보 비교가 끝났는지 기록에 없음';
      return [state,'조회와 계산만 한 결과입니다(판단 등록 전)',...evidence].join(' · ');
    }
    const registered=d.status==='SUBMITTED' && typeof d.id==='string' && !!d.id;
    return [registered ? '구매 판단을 등록했습니다(승인 전)' : '구매 판단을 등록했다는 기록이 없습니다',...evidence].join(' · ');
  };
  // 지식 그래프 질의 → 사람 말 (무엇과 연결된 무엇을 찾았나)
  function cypherAsk(q) {
    const s = String(q || '');
    const ids = [...s.matchAll(/id\s*[:=]\s*['"]([^'"]+)['"]/g)].map(m => nm(m[1]));
    const labels = [...s.matchAll(/\(\w*:(\w+)/g)].map(m => m[1]);
    const rels = [...s.matchAll(/\[:?(\w*):?([A-Z_]+)\]/g)].map(m => m[2]);
    const LBL = { Skill: '조치 방법', Role: '승인 역할', Incident: '사건', Cause: '원인', FailureMode: '고장 유형', Symptom: '증상', Part: '부품', Measure: '성과 지표', Rule: '규칙', Manual: '매뉴얼' };
    const REL = { APPROVED_BY: '승인 역할', ADDRESSES: '다루는 원인', RAISED_BY: '경보로 열린 사건', MITIGATED_BY: '완화 조치', REMEDIED_BY: '근본 조치', PREVENTED_BY: '예방 조치', INVOLVES_PART: '쓰는 부품', AFFECTS: '영향' };
    if (/\bdb\.index\.fulltext\.queryNodes\s*\(/i.test(s)) return '지식의 이름·본문 검색';
    if (ids.length) return `‘${list(ids, 2)}’와 연결된 것`;
    if (/\$ids|\$id/.test(s) && labels.length) return `${list(labels.map(l => LBL[l]).filter(Boolean), 2)}${rels.length ? '의 ' + list(rels.map(r => REL[r]).filter(Boolean), 2) : ''}`;
    if (labels.length) return list(labels.map(l => LBL[l]).filter(Boolean), 3);
    return '지식 그래프 조회';   // 무엇을 찾는지 읽어 내지 못한 질의 — 질의 원문은 그 줄을 펼치면 있다
  }
  function rowsGot(o) {
    const v = doc(purchaseRecord(o));
    const rows = Array.isArray(v) ? v : Array.isArray(v?.rows) ? v.rows : Array.isArray(v?.records) ? v.records : null;
    if (rows) {
      const names=rows.map(r=>r && typeof r==='object' ? r.name || r['s.name'] || r.title : '').filter(x=>typeof x==='string' && /[가-힣]/.test(x));
      return `${rows.length}건${names.length ? ' · '+list([...new Set(names)],3) : ''}`;
    }
    return '';
  }
  // 질의 · 명령의 목적은 기록에 없다 — 줄마다 같은 꼬리를 붙이지 않고 종류만 말한다(원문은 그 줄을 펼치면 있다)
  function sqlAsk() { return '업무 자료 조회'; }
  function shellAsk(i) {
    if (typeof i==='object' && typeof i.description==='string' && /[가-힣]/.test(i.description) && !/\b(?:SELECT|MATCH|CALL)\b|[A-Za-z]+_[A-Za-z_]+/.test(i.description)) return i.description;
    const original=typeof i==='string' ? i : i?.command;
    if(typeof original!=='string')return '명령 실행';
    let command=original.trim();
    const wrapper=/^"[^"]*powershell\.exe"\s+-Command\s+"([\s\S]*)"$/i.exec(command);
    if(wrapper)command=wrapper[1];
    // Only the observed read-command contract is described. Compound or unknown
    // scripts remain unknown; parsing never executes or rewrites the original.
    if (/^Get-Content\b/i.test(command) && !/[\r\n;|`]|&&|\$\(/.test(command)) {
      const path=/-LiteralPath\s+['"]([^'"]+)['"]/i.exec(command)?.[1];
      const purpose=path==='context/task.json' ? ' — 처리 건의 작업 입력' : path?.endsWith('/SKILL.md') ? ' — 스킬 문서' : '';
      return '파일 읽기 요청'+purpose;
    }
    return '명령 실행';
  }
  function genericGot(output) {
    const v=doc(purchaseRecord(output)), rows=rowsGot(output);
    if (rows) return rows;
    if (v==null) return '받은 값 없음';
    if (typeof v==='string') return v.length ? `받은 글 ${v.length}자` : '받은 글 없음';
    if (typeof v==='number') return `받은 값 ${W.num(v)}`;
    if (typeof v==='boolean') return `받은 값 ${v ? '예' : '아니요'}`;
    const known=factsLine(v?.facts || v);
    return known || '결과를 받았습니다';
  }
  const TOOLS = {
    'mcp__codex__list_mcp_resources': {name:'참고 자료 목록 조회', minor:true},
    'mcp__codex__list_mcp_resource_templates': {name:'참고 자료 형식 조회', minor:true},
    ToolSearch: { name: '쓸 도구 불러오기', minor: true, ask: i => list(String(i.query || '').replace(/^select:/, '').split(',').map(t => W.toolName(t.trim())), 4), got: o => Array.isArray(o) ? `${o.length}개 준비됨` : '' },
    Write: { name: '파일 쓰기', minor: true, ask: i => UI.baseName(i.file_path || ''), got: () => '파일을 썼습니다' },
    Edit: { name: '파일 고치기', minor: true, ask: i => UI.baseName(i.file_path || ''), got: () => '파일을 고쳤습니다' },
    Read: { name: '파일 읽기', minor: true, ask: i => UI.baseName(i.file_path || '') },
    Bash: { name: '명령 실행', minor: true, ask: shellAsk },
    Glob: { name: '파일 찾기', minor: true, ask: i => i.pattern || '' }, Grep: { name: '내용 찾기', minor: true, ask: i => i.pattern || '' },
    PowerShell: { name: '명령 실행', minor: true, ask: shellAsk }, WebFetch: { name: '웹 읽기', minor: true, ask: i => i.url || '' }, WebSearch: { name: '웹 검색', minor: true, ask: i => i.query || '' },
    Agent: { name: '하위 에이전트', minor: true },
    Skill: { name: '스킬 읽기', ask: i => i.skill || i.name || '' },
    'mcp__neo4j__read_neo4j_cypher': { name: '지식 그래프 조회', sys: '지식 그래프', ask: i => cypherAsk(i.query), got: rowsGot },
    'mcp__neo4j__get_neo4j_schema': { name: '지식 그래프 구조 보기', sys: '지식 그래프', ask: () => '노드와 관계의 종류' },
    'mcp__neo4j__write_neo4j_cypher': { name: '지식 그래프 쓰기', sys: '지식 그래프', ask: i => cypherAsk(i.query) },
    'mcp__hyd-dmn__diagnose': { name: '원인 진단', sys: '판단 서비스', ask: i => `${i.asset || ''} ‘${W.pattern(i.pattern)}’ 경보의 원인`,
      got: o => { const d = doc(parse(o)) || {}; const c = (d.causes || []).find(x => x.id === d.topCause) || (d.causes || [])[0]; return c ? `가장 유력한 원인 ‘${c.name}’ (점수 ${W.num(c.score)})` : ''; } },
    'mcp__hyd-dmn__business_causes': { name: '업무 경보 원인 찾기', sys: '판단 서비스 · 지식 그래프', ask: i => `${i.asset || ''} ‘${W.pattern(i.pattern)}’ 경보의 원인`,
      got: o => { const d = doc(parse(o)) || {}; return [d.cause && `원인 ‘${nm(d.cause)}’`, d.failure_mode && `고장 유형 ‘${nm(d.failure_mode)}’`, d.part && `부품 ${nm(d.part)}`].filter(Boolean).join(' · '); } },
    'mcp__hyd-dmn__purchase_context': {name:'구매 부품 근거 조회',sys:'판단 서비스 · 구매 · 재고 관리 · 지식 그래프',ask:i=>W.purchaseAsk('purchase_context',i),got:o=>W.purchaseGot('purchase_context',o)},
    'mcp__hyd-dmn__evaluate_purchase': {name:'구매 후보 비교',sys:'판단 서비스',ask:i=>W.purchaseAsk('evaluate_purchase',i),got:o=>W.purchaseGot('evaluate_purchase',o)},
    'mcp__hyd-dmn__submit_purchase': {name:'구매 판단 등록 (승인 전)',sys:'판단 서비스 → 처리 건',ask:i=>W.purchaseAsk('submit_purchase',i),got:o=>W.purchaseGot('submit_purchase',o)},
    'mcp__hyd-dmn__timeseries_query': { name: '센서 기록 조회', sys: '센서 기록', ask: sqlAsk },
    'mcp__hyd-dmn__timeseries_schema': { name: '센서 기록 구조 보기', sys: '센서 기록' },
    'mcp__hyd-dmn__dmn_rules': { name: '판단 규칙표 보기', sys: '판단 서비스', ask: i => nm(i.decision || ''),
      got: o => { const d = doc(parse(o)); return Array.isArray(d) && d[0] ? `‘${d[0].decisionName || nm(d[0].decision)}’ 규칙 ${(d[0].rules || []).length || d.length}개` : ''; } },
    'mcp__hyd-dmn__evaluate_cards': { name: '대안 평가 (후보 · 규정 · 득실 · 순위)', sys: '판단 서비스', ask: i => [i.asset, nm(i.failure_mode || ''), nm(i.cause || '')].filter(Boolean).join(' · '),
      got:o=>{const d=doc(parse(o)), options=d?.options; if(!d || !Array.isArray(options)) return '대안 평가 결과를 읽지 못했습니다(펼쳐서 원문 보기)';   // 판단 서비스 read_outcome 꼴: 맨 위 options · recommended
        const chosen=options.find(x=>x.id===d.recommended);
        return [d.status==='NO_FEASIBLE_OPTION' ? '추천할 수 있는 조치 후보 없음' : d.status==='EVALUATED' ? '비교 완료' : '평가가 끝났는지 기록에 없음',`조치 후보 ${options.length}개`,options.some(x=>x.feasible===false) ? `제외 ${options.filter(x=>x.feasible===false).length}개` : '',chosen?.name ? `당시 추천 ‘${chosen.name}’` : '', '조회와 계산만 한 결과입니다(판단 등록 전)'].filter(Boolean).join(' · '); } },
    'mcp__hyd-dmn__gather_facts': { name: '판단 사실 모으기', sys: '판단 서비스', ask: i => [i.asset, nm(i.failure_mode || '')].filter(Boolean).join(' · '),
      got: o => factsLine((doc(parse(o)) || {}).facts) },
    'mcp__hyd-dmn__precedents': { name: '과거 선택 조회', sys: '판단 서비스', ask: i => nm(i.failure_mode || ''),
      got: o => { const d = doc(parse(o)); return Array.isArray(d) ? `${d.length}건 · ${list(d.map(x => nm(x.skill)), 2)}` : ''; } },
    'mcp__hyd-dmn__submit_decision': { name: '판단 제출', sys: '판단 서비스', ask: i => i.recommended ? `추천 ‘${nm(i.recommended)}’` : (i.asset || ''),
      got: o => { const d = doc(parse(o)) || {}; return d.id ? `판단을 저장했습니다${d.recommended ? ` · 추천 ‘${nm(d.recommended)}’` : ''}` : ''; } },      // 판단 번호(DEC-…)는 문장에 넣지 않는다 — 원문 보기와 처리 건의 번호 조각에 있다
    'mcp__hyd-dmn__forecast_actions': { name: '조치 효과 예측', sys: '판단 서비스' },
    'mcp__hyd-dmn__tradeoffs': { name: '성과 지표 득실 경로', sys: '판단 서비스 · 지식 그래프' },
    'mcp__hyd-dmn__inputs': { name: '판단 입력 보기', sys: '판단 서비스' },
    'mcp__hyd-dmn__read_evaluation_evidence': { name: '대안 평가 근거 이어 읽기', sys: '판단 서비스', ask: i => i.field || '' },
    'mcp__hyd-dmn__fabric_query': { name: '두 자료 묶어 보기', sys: '판단 서비스 · 센서 기록 · 업무 자료', ask: i => [i.asset, i.query].filter(Boolean).join(' · ') },
    'mcp__enterprise__mes_orders': { name: '생산 주문 조회', sys: '생산 관리', ask: i => i.asset || '', got: o => factsLine((doc(parse(o)) || {}).facts) },
    'mcp__enterprise__erp_contract': { name: '계약 조회', sys: '구매 · 재고 관리', ask: i => i.asset || '', got: o => factsLine((doc(parse(o)) || {}).facts) },
    'mcp__enterprise__erp_inventory': { name: '완제품 재고 조회', sys: '구매 · 재고 관리', ask: i => i.asset || '', got: o => factsLine((doc(parse(o)) || {}).facts) },
    'mcp__enterprise__query': { name: '업무 자료 쿼리', sys: '업무 자료', ask: sqlAsk, got: rowsGot },
    'mcp__hyd-effects__send_mail': { name: '메일 보내기', sys: '메일', ask: i => `${i.to || ''}${i.subject ? ` · 제목 ‘${i.subject}’` : ''}`, got: o => W.mailReceipt(o) ? '보냈습니다' : '메일을 보냈다는 기록이 없습니다' },
  };
  // 업무 MCP는 서버가 셋(전부 · 정비용 · 구매용)이라 도구 이름으로 한 번 더 찾는다
  const BIZ = {
    pm_status: { name: '정비 계수기 · 계획 조회', sys: '정비 관리' }, maintenance_windows: { name: '정비 시간 계획 조회', sys: '정비 관리' },
    cmms_history: { name: '정비 이력 조회', sys: '정비 관리' }, mes_orders: TOOLS['mcp__enterprise__mes_orders'], spare_stock: { name: '예비품 재고 조회', sys: '구매 · 재고 관리' },
    part_quotes: { name: '공급사 견적 조회', sys: '공급망 관리' }, scm_suppliers: { name: '공급사 조회', sys: '공급망 관리' },
    erp_contract: TOOLS['mcp__enterprise__erp_contract'], erp_inventory: TOOLS['mcp__enterprise__erp_inventory'], query: TOOLS['mcp__enterprise__query'],
    describe_catalog: { name: '업무 자료 목록 보기', sys: '업무 자료' }, describe_schema: { name: '업무 자료 구조 보기', sys: '업무 자료' },
    qms_lots: { name: '품질 로트 조회', sys: '품질 관리' }, ems_demand: { name: '전력 수요 조회', sys: '전력 관리' },
  };
  function spec(raw) {
    const t = UI.toolKey(raw);
    if (TOOLS[t]) return TOOLS[t];
    const m = /^mcp__([^_]+(?:[-_][^_]+)*?)__(.+)$/.exec(t);
    if (m && /^enterprise/.test(m[1]) && BIZ[m[2]]) return Object.assign({ ask: i => i.asset || i.part || '', got: o => factsLine((doc(parse(o)) || {}).facts) || rowsGot((doc(parse(o)))) }, BIZ[m[2]], { sys: BIZ[m[2]].sys || SERVERS[m[1]] });
    if (m) return { name: registeredName(raw), sys: SERVERS[m[1]] || '도구 서버 이름 없음', unknown: !window.hydToolNames?.resolve(raw)?.name };
    return { name: registeredName(raw), unknown: !window.hydToolNames?.resolve(raw)?.name };
  }
  // 사전에 없는 도구(학생이 붙인 바깥 서버 등): 서버에 등록된 이름(toolNames.js) — 없으면 그 상태를 그대로(지어내지 않는다)
  function registeredName(raw) {
    const r = window.hydToolNames?.resolve(raw);
    if (r?.name) return r.name;
    return r?.state === 'error' ? '도구 이름을 읽지 못함' : ['loading', 'unread'].includes(r?.state) ? '도구 이름 읽는 중' : r?.state === 'missing' ? '도구 이름 없음' : '도구 이름 없음';
  }
  W.toolName = raw => spec(raw).name;
  W.knownTool = raw => !spec(raw).unknown;
  W.toolSystem = raw => spec(raw).sys || '';
  W.minorTool = raw => !!spec(raw).minor;
  // 물은 것 한 줄
  W.ask = (raw, input) => {
    const s = spec(raw), i = parse(input) || {};
    // 사전이 모양을 모르면 아래 일반 요약(원래 값은 화면의 "물은 원문"에 그대로 있다). 사전 결함은 콘솔에 도구 이름과 함께 남긴다
    try { if (s.ask) { const a = s.ask(i); if (a) return UI.clean(a); } } catch (err) { console.warn('[hydWords] 물음 요약 실패', raw, err); }
    const facts=typeof i==='object' ? factsLine(i,3) : '';
    return facts || '요청 내용 요약 없음';
  };
  // 받은 것 한 줄 (잘림 · 막힘 · 실패는 상태로 따로)
  W.got = (raw, output) => {
    const parsed=UI.normalizeToolOutput(output);
    if (parsed.error) return parsed.error;
    const s = spec(raw);
    try { if (s.got) { const g = s.got(parsed.value); if (g) return UI.clean(g); } } catch (err) { console.warn('[hydWords] 받음 요약 실패', raw, err); }
    return genericGot(parsed.value);
  };

  /* ---------------------------------------------------------------- id → 이름: 이 처리 건이 아는 이름(판단 · 진단 카드 · 역할) → 사전(names.json) → 종류 + 꼬리
     사전에 아직 없는 id(새로 적재한 시나리오의 조치 · 역할)도 원래 id를 그대로 드러내지 않는다. 원래 id는 "원래 이름 보기"에서. */
  const KIND = { cause: '원인', skill: '조치', fm: '고장 유형', sv: '상태 값', msr: '성과 지표', role: '역할', sup: '공급사', part: '부품', rule: '규칙', evd: '증거',
    pattern: '이상 패턴', sys: '시스템', dec: '판단 규칙', sym: '증상', action: '동작', actr: '구동부', sen: '센서', comp: '부품', asset: '설비', dept: '부서', user: '사용자' };
  W.caseNames = {};
  W.idName = id => {
    if (id == null || id === '') return '';
    const k = String(id);
    if (W.caseNames[k]) return W.caseNames[k];
    if (UI.names && UI.names[k]) return UI.names[k];
    if (UI.performers && UI.performers[k]) return UI.performers[k];
    const m = /^([a-z]+):(.+)$/.exec(k);
    if (m && KIND[m[1]]) return `${KIND[m[1]]} 이름 없음`;
    return k;
  };
  // 알림 문장이 가리키는 조회(「업무 DB 조회(ent.work_orders)」 · 「시계열 DB 조회(public.tag_1s)」 · 「지식 지도 조회(ManualSection)」 — worker ai_replay.read_subject)를 사람 말로: 「정비 요청 기록」.
  // 이름을 다 아는 조회만 바꾸고, 모르는 표(학생이 만든 표)가 섞이면 원래 이름을 남기고 아는 표 앞에만 이름을 단다. 조회문 원문은 처리 과정의 그 조회에 있다
  const TABLES = { work_orders: '정비 요청', purchase_requests: '구매 요청', goods_receipts: '입고', spare_stock: '예비품 재고', production_orders: '생산 오더', suppliers: '공급사', parts: '부품',
    assets: '설비', pm_status: '정기 정비 상태', maintenance_history: '정비 이력', part_quotes: '부품 견적', stock_movements: '재고 이동' };
  const SERIES = { 'public.tag_1s': '센서' }, NODES = { Skill: '조치 방법', Step: '절차 단계', Role: '역할', Rule: '규칙', Cause: '원인', FailureMode: '고장 유형', Symptom: '증상', Evidence: '증거', AnomalyPattern: '이상 패턴',
    ManualSection: '매뉴얼 절', KnowledgeSource: '지식 출처', Asset: '설비', Component: '구성 요소', Part: '부품', Supplier: '공급사', Measure: '성과 지표', ExecutionActor: '담당자' };
  const READS = [[/업무 DB 조회\(([^()]+)\)/g, n => TABLES[n.replace(/^ent\./, '')], '기록'], [/시계열 DB 조회\(([^()]+)\)/g, n => SERIES[n], '기록'], [/지식 지도 조회\(([^()]+)\)/g, n => NODES[n], '지식']];
  const readWords = text => READS.reduce((s, [re, name, tail]) => s.replace(re, (m, list) => { const names = list.split(' · ').map(name); return names.every(Boolean) ? `${[...new Set(names)].join(' · ')} ${tail}` : m; }), text);
  W.tableWords = t => readWords(String(t ?? '')).replace(/\bent\.([a-z_]+)\b/g, (m, name) => TABLES[name] ? `${TABLES[name]} 표 ${m}` : m);
  W.text = t => UI.words(String(t ?? '').replace(UI.ID_RE, m => W.idName(m)));
  // 이름이 있는 id만 이름으로(없으면 null) — AI · 도구 원문(UI.saidText)은 사전에 없는 id를 자리표시 글로 바꾸지 않는다
  W.knownName = id => { const k = String(id ?? ''); return W.caseNames[k] || (UI.names && UI.names[k]) || (UI.performers && UI.performers[k]) || null; };

  /* ---------------------------------------------------------------- 조사: 앞말 끝소리로 고른다 ("발주를" · "씰 마모를" · "WO-1009-E85A를" · "김운전이")
     pair = '을/를' · '이/가' · '은/는' · '과/와' · '으로/로'. 끝 글자가 한글 · 숫자 · 영문이 아니면 "을(를)" 처럼 둘 다 쓴다 */
  const DIGIT_FINAL = { 0: 21, 1: 8, 2: 0, 3: 16, 4: 0, 5: 0, 6: 1, 7: 8, 8: 8, 9: 0 };      // 영 · 일 · 이 · 삼 · 사 · 오 · 육 · 칠 · 팔 · 구 의 받침(0 없음, 8 ㄹ)
  const LETTER_FINAL = { L: 8, M: 16, N: 4, R: 8 };                                          // 엘 · 엠 · 엔 · 알 (나머지 영문 이름은 받침 없음)
  function finalOf(word) {
    const c = String(word ?? '').trim().replace(/[\s’'")\]]+$/, '').slice(-1);
    if (!c) return null;
    const code = c.charCodeAt(0);
    if (code >= 0xAC00 && code <= 0xD7A3) return (code - 0xAC00) % 28;
    if (/\d/.test(c)) return DIGIT_FINAL[c];
    if (/[A-Za-z]/.test(c)) return LETTER_FINAL[c.toUpperCase()] || 0;
    if (c === '%' || c === '℃') return 0;                                                    // 퍼센트 · 도
    return null;
  }
  W.josa = (word, pair) => {
    const [withFinal, without] = pair.split('/'), f = finalOf(word);
    if (f == null) return `${withFinal}(${without})`;
    if (withFinal === '으로') return f && f !== 8 ? '으로' : '로';
    return f ? withFinal : without;
  };
  W.who = id => W.caseNames[id] || UI.names?.[id] || UI.performers?.[id] || (/^agent:/.test(id || '') ? 'AI 에이전트' : /^user:/.test(id || '') ? '담당자 (이름 확인 안 됨)' : W.idName(id)) || '–';

  /* ---------------------------------------------------------------- 원래 이름(id) 보이기 */
  W.id = id => W.showIds && id ? ` <code class="cr-id">${esc(id)}</code>` : '';
  W.setShowIds = on => { W.showIds = !!on; try { localStorage.setItem('hyd:record:ids', on ? '1' : '0'); } catch (_) { /* 이 브라우저에서만 */ } };
  W.mailReceipt = o => { const d=o?.document; return !!(o?.result==='ok' && d && typeof d.message_id==='string' && d.message_id.trim() && typeof d.sent_at==='string' && Number.isFinite(Date.parse(d.sent_at)) && Array.isArray(d.to) && d.to.length && d.to.every(x=>typeof x==='string' && x.trim())); };
  W.parse = parse; W.doc = doc;
  window.hydWords = W;
})();
