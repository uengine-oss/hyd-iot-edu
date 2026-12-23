/* 지식 지도 · 규칙 판단 · 업무 시스템 기록 (enterprise.js) — ontology v2.
   Loaded after app.js and reuses its helpers ($, el, esc, fmt, getJ, postJ, state, selectTab).
   Data: agent for the ontology and the decision engine, process for approval, enterprise-sim for ERP/MES/… — all through the same-origin table API (layers.js).
   A122: wording from UI.terms; action-candidate card = title · chips · score · one line · evidence folded. */

// 지식 지도의 묶음 = 온톨로지 v2 의 층(it/neo4j/v2/schema.json). 이름에 프레임워크 이름을 쓰지 않는다(명칭표).
// at: 지도에서 그 묶음이 모이는 자리(0 ~ 1, 왼쪽 위가 0,0). color: 점의 색(밝은 캔버스 — portal-kit.css --cv-violet · --cv-blue · --cv-red · --cv-teal · --cv-amber · --cv-pink 의 값.
// 캔버스에 그리는 Cytoscape 는 CSS 변수를 읽지 못해 값을 적는다). ink: 같은 색을 글자로 쓸 때의 짙은 값(묶음 이름 — 캔버스 바탕 #f7f8fa 와 대비 4.5 이상). 오른쪽 판에서는 color 를 점에만 쓴다.
const ONTO_GROUPS = [
  { key: 'value', title: '전략 목표', at: [0.13, 0.2], color: '#8b5cf6', ink: '#6a3fd0', labels: ['Perspective', 'Objective', 'Measure'] },
  { key: 'process', title: '프로세스', at: [0.4, 0.08], color: '#3b7cf6', ink: '#1f5bd4', labels: ['Process', 'Event', 'Task', 'Gateway'] },
  { key: 'resource', title: '자원', at: [0.14, 0.74], color: '#8a93a3', ink: '#535b6a', labels: ['OrgUnit', 'Role', 'System', 'Asset', 'Component', 'Sensor', 'Actuator', 'StateVariable', 'Part', 'Supplier'] },
  { key: 'diagnosis', title: '설비 진단', at: [0.4, 0.5], color: '#e5484d', ink: '#bf2a30', labels: ['AnomalyPattern', 'Symptom', 'FailureMode', 'Cause', 'Evidence', 'ManualSection'] },
  { key: 'skill', title: '조치 방법과 규칙', at: [0.76, 0.46], color: '#12a594', ink: '#0a776b', labels: ['Skill', 'Step', 'Action', 'Decision', 'DecisionTable', 'Rule', 'InputData', 'KnowledgeSource'] },
  { key: 'external', title: '외부 변수 · 예측 · 사례', at: [0.45, 0.93], color: '#e58a0a', ink: '#9c5600', labels: ['ExternalVariable', 'Forecast', 'Incident', 'DecisionCase'] },
  // 표 정의를 적재해 온 열은 하나하나 점으로 그리지 않고 표 하나로 묶는다(kgFold — 표 130개면 열이 1,700개라 지도가 굳고 읽을 수 없었다). 표를 누르면 그 열이 둘레에 펼쳐진다
  { key: 'data', title: '업무 DB 표', at: [0.82, 0.08], color: '#7c8f1e', ink: '#56650f', labels: ['DbTable'] },
  // G4: 학생 이름 공간의 업무 고유 클래스(students/<ID>/schema.json) — v2 에 없는 레이블은 모두 이 묶음에 그린다
  { key: 'student', title: '내 업무 개념', at: [0.8, 0.92], color: '#e0479a', ink: '#b5246e', labels: [], other: true },
];
const LABEL_KO = { Perspective: '관점', Objective: '전략 목표', Measure: '성과 지표', Process: '프로세스', Event: '이벤트', Task: '단계', Gateway: '분기',
  OrgUnit: '부서', Role: '역할', System: '시스템', Asset: '설비', Component: '구성 요소', Sensor: '센서', Actuator: '구동기', StateVariable: '상태 변수',
  Part: '부품', Supplier: '공급사', AnomalyPattern: '이상 패턴', Symptom: '증상', FailureMode: '고장 유형', Cause: '원인', Evidence: '증거', ManualSection: '매뉴얼 절',
  Skill: '조치 방법', Step: '절차 단계', Action: '세부 동작', Decision: '판단', DecisionTable: '결정표', Rule: '규칙', InputData: '입력 데이터',
  KnowledgeSource: '지식 출처', ExternalVariable: '외부 변수', Forecast: '예측', Incident: '사건', DecisionCase: '판단 사례', DbTable: '업무 DB 표' };
// 지식 지도 상세 칸의 속성 이름(그래프 속성 키 → 화면 이름). 여기에 없는 키(적재 출처 · 해시 · 정책 원문 같은 내부 값)는 「그 밖의 속성」 접기에 원래 이름으로 둔다
const PROP_KO = { description: '설명', annotation: '풀이', text: '내용', title: '제목', excerpt: '원문 발췌', citation: '인용 위치', ref: '참조 번호', order: '순서',
  aliases: '다른 이름', kind: '종류', unit: '단위', tag: '태그', zone: '구역', level: '수준', scope: '범위', source: '출처',
  kpiRole: '지표 성격', frequency: '측정 주기', direction: '좋은 방향', target: '목표', normal: '정상 범위', min: '최소', max: '최대', limit: '한도',
  rule: '규칙 식', formula: '계산식', when: '조건', effect: '효과', expect: '기대 값', hitPolicy: '적용 방식', weight: '가중치', prior: '사전 확률', penalty: '감점',
  threshold: '임계치', thresholdWarn: '경고 임계치', thresholdCrit: '위험 임계치', detectionMode: '감지 방식', holdSeconds: '지속 시간(초)',
  windowSeconds: '관찰 구간(초)', slopeWindowSeconds: '기울기 구간(초)', clearRule: '해제 규칙', clearHoldSeconds: '해제 지속 시간(초)', severity: '심각도',
  sopId: '절차 번호', executable: '실행 가능', isExecutable: '실행 가능', partNo: '부품 번호', avl: '승인 공급사', oem: '순정품', 
  question: '질문', note: '비고', virtual: '가상 값', schema: '스키마', table: '업무 DB 표', column: '열', sqlType: '자료형', assetColumn: '설비를 가르는 열' };
// 속성 값의 화면 말(열거 값). 여기에 없는 값은 받은 그대로 보인다. 식별자 성격의 값(코드 · 변수 · 자원 이름)은 이름표(PROP_KO)에 두지 않아 「그 밖의 속성」 접기로 간다
const PROP_VALUE_KO = { kpiRole: { lagging: '후행 지표(결과)', leading: '선행 지표(결과를 움직이는 요인)' }, direction: { UP: '높을수록 좋음', DOWN: '낮을수록 좋음' },
  severity: { CRITICAL: '매우 높음', HIGH: '높음', MEDIUM: '보통', LOW: '낮음' },
  detectionMode: { held: '조건이 지속 시간 동안 이어지면 경보', 'plc-trip': 'PLC 보호 정지 신호가 오면 경보' },
  effect: { SELECT: '허용', EXCLUDE: '제외', PENALTY: '감점', WARN: '경고', RANK: '순위 매김' },
  hitPolicy: { UNIQUE: '맞는 규칙 하나', PRIORITY: '맞는 규칙 가운데 우선순위가 높은 것', COLLECT: '맞는 규칙 모두' },
  kind: { command: '설비 명령', control: '설비 제어', work_order: '정비 요청', transaction: '업무 거래', reference: '참고 절차', manual: '매뉴얼', policy: '정책', regulation: '규정', strategy: '전략',
    controlled: '제어되는 변수', manipulated: '조작하는 변수', disturbance: '외란' },
  expect: { gte: '이상', gt: '초과', lte: '이하', lt: '미만', eq: '같음' }, scope: { purchase: '구매' }, zone: { OT: 'OT(현장)', DMZ: 'DMZ(경계망)', IT: 'IT(업무)' } };
// 식(규칙 식 · 해제 규칙 · 계산식 · 조건)은 식 그대로 고정폭 글꼴로 보인다. 태그는 설비 값 이름 뒤에 태그 코드를 작게 붙인다
const PROP_EXPR = ['rule', 'clearRule', 'formula', 'when'];
const RELATION_KO = {
  IN_PERSPECTIVE: '속한 관점', SUPPORTS: '받쳐 주는 목표', MEASURES: '측정하는 목표', OWNED_BY: '담당 부서', INFLUENCES: '영향 (+/−)',
  ACHIEVES: '달성하는 조직 목표', HAS_NODE: '흐름 노드', SEQUENCE_FLOW: '다음 단계', ATTACHED_TO: '경계 이벤트', PERFORMED_BY: '수행자', READS: '읽는 데이터',
  PRODUCES: '만드는 데이터', INVOKES: '부르는 판단', EXECUTES: '실행하는 조치 방법', CORRELATES: '시작시키는 경보', ACTS_ON: '대상 설비',
  MEMBER_OF: '소속 부서', HAS_COMPONENT: '구성 요소', MONITORED_BY: '감시 센서', ACTUATED_BY: '구동 장치', OBSERVES: '읽는 상태 변수', MANIPULATES: '바꾸는 변수',
  USES_PART: '교체 부품', SUPPLIED_BY: '공급사', HAS_SKILL: '수행 가능한 조치 방법', SOURCED_FROM: '데이터 출처', REPRESENTS: '나타내는 변수 · 지표',
  DETECTS: '감지 증상', OBSERVED_BY: '관측 센서', INDICATES: '나타내는 고장', OCCURS_IN: '발생 위치', LEADS_TO: '이어지는 고장', CAUSES: '일으키는 고장',
  INVOLVES_PART: '관련 부품', DISTURBS: '영향을 받는 변수', EVIDENCED_BY: '확증 증거', MITIGATED_BY: '완화 조치', REMEDIED_BY: '근본 조치', PREVENTED_BY: '예방 조치',
  ADDRESSES: '해당 원인', HAS_STEP: '절차 단계', REFERS_TO: '근거 매뉴얼', PART_OF: '속한 문서', CONSISTS_OF: '세부 동작', TARGETS: '조치 대상',
  APPROVED_BY: '승인 역할', AFFECTS: '움직이는 변수 · 지표', REQUIRES_INPUT: '필요한 입력', REQUIRES_DECISION: '먼저 내릴 판단', IMPLEMENTED_BY: '결정표',
  GOVERNED_BY: '통제 출처', HAS_RULE: '규칙', TESTS: '임계치 검사', OUTPUTS: '고르는 결과', APPLIES_TO: '적용 대상', PENALIZES: '감점 지표',
  DERIVED_FROM: '근거 출처', FORECASTS: '예측 대상', ASSUMES: '가정한 조치', GIVEN: '가정한 원인', ON_ASSET: '설비', RAISED_BY: '이상 패턴',
  DIAGNOSED_AS: '판정 원인', INSTANCE_OF: '판단 정의', CHOSE: '고른 조치', DECIDED_BY: '판단한 역할', FOR_INCIDENT: '대상 사건',
  HANDLES: '처리하는 사건', IN_INSTANCE: '속한 처리 건', ASSIGNED_TO: '맡은 담당', ROLE_BOUND: '역할을 맡은 담당', USES_VERSION: '쓰는 흐름 판본',
  DOCUMENTS: '같은 절차의 조치 방법', HAS_COLUMN: '표의 열',
};
const ent = { graph: null, graphAsset: null, sel: null, hidden: new Set(), focus: null, search: '', patterns: null, result: null,
  decisions: [], decSel: null, decDetail: null, entState: null, tx: [], roles: null, busy: false,
  form: { msg: '' }, lastDetailSig: null, decShown: 20,
  definitionNames: {}, definitionNamesError: '' };

/* ------------------------------------------------ tab hooks */
hydTabs.onShow(name => {
  if (name === 'ontology') loadGraph();
  if (name === 'decision') loadDecisionView();
  if (name === 'process') refreshProcess();
});
// fresh: 화면을 다시 열 때는 새로 읽는다 — 문서를 적재해 원인이 생긴 이상 패턴이 「원인 진단 대상이 아님」으로 남지 않게(판단할 수 있는지는 서버가 그때의 지식으로 정한다)
async function loadPatterns(fresh = false) {
  if (fresh || !ent.patterns || !ent.patterns.length) { try { ent.patterns = await getJ(API.agent + '/api/ontology/patterns'); ent.patternsError = ''; } catch (e) { if (!fresh) ent.patterns = null; ent.patternsError = e.message; } }
  return ent.patterns || [];
}

/* ================================================= 지식 지도 */
async function loadNamespaces(force) {
  // G4: 학생 이름 공간(화면 이름 「지식 묶음」) 목록(맨 위 = 기본 지식 = ns 없는 노드). 추가한 묶음이 없으면 고르기 칸을 보이지 않는다(고를 것이 하나뿐인 칸을 두지 않는다).
  // 못 읽으면 칸을 보이고 사유를 적는다 — 다음 [다시 읽기]에 또 읽는다
  const sel = $('#ontoNs'); if (!sel || (sel.dataset.loaded && !force)) return;
  const keep = sel.value;
  let list;
  try { list = await getJ(API.agent + '/api/ontology/namespaces'); }
  catch (e) {   // 이미 받은 이름 공간은 그대로 두고 사유 한 줄만 붙인다(고른 것이 사라지지 않게)
    sel.querySelectorAll('option[data-note]').forEach(o => o.remove());
    sel.append(nsNote('추가한 지식 묶음 목록을 읽지 못했습니다'));
    sel.title = `추가한 지식 묶음 목록을 읽지 못했습니다: ${e.message}`; delete sel.dataset.loaded; sel.hidden = false;
    return;
  }
  sel.querySelectorAll('option:not([value=""]), option[data-note]').forEach(o => o.remove());
  list.forEach(x => sel.append(new Option(`${x.ns} · 항목 ${x.nodes}개`, x.ns)));
  sel.title = ''; sel.dataset.loaded = '1'; sel.hidden = !list.length;
  if (list.some(x => x.ns === keep)) sel.value = keep;
  else if (keep) { sel.value = ''; UI.toast(`지식 묶음 「${keep}」${window.hydWords.josa(keep, '이/가')} 그래프에 없어 기본 지식을 보입니다`, { tone: 'neg' }); loadGraph(true); }
}
const nsNote = text => { const o = new Option(text, ''); o.disabled = true; o.dataset.note = '1'; return o; };
const ontoShown = () => !!$('#view-ontology')?.classList?.contains('active');
// 설비 고르기의 목록은 서버가 준다(plant /api/state 의 units — 유압 설비 화면이 읽는 그 응답). 화면에 설비 이름을 적어 두지 않는다
async function ontoAssets() {
  const sel = $('#ontoAsset'); if (sel.options.length) return;
  const units = (state.plant && state.plant.units) || (await getJ(API.plant + '/api/state')).units || {};
  if (!Object.keys(units).length) throw new Error('설비 상태 응답에 설비가 없습니다. 가상 설비 서비스를 확인한 뒤 다시 시도하세요.');
  Object.keys(units).forEach(a => sel.append(new Option(a, a)));
}
async function loadGraph(force) {
  // 가려진 동안에는 그리지 않는다(캔버스의 크기가 0 이라 배치할 수 없다) — 다음에 이 화면을 열 때 다시 읽는다. 문서 적재 · 되돌리기 뒤에 다른 화면이 부른다
  if (!ontoShown()) { if (force) ent.stale = true; return; }
  if (ent.stale) { force = true; ent.stale = false; }
  try { await ontoAssets(); }
  catch (e) {
    ent.graph = null; kgDrop();
    $('#ontoStats').textContent = UI.t('error.load'); $('#ontoNode').dataset.sig = '';
    kgSide(`<div class="node-sec">${UI.errorBlock('설비 목록을 읽지 못했습니다', e.message, { retry: true })}</div>`);
    $('#ontoNode').querySelector('[data-retry]')?.addEventListener('click', () => loadGraph(true));
    return;
  }
  const asset = $('#ontoAsset').value + '|' + (($('#ontoNs') || {}).value || '');
  if (ent.graph && ent.graphAsset === asset && !force) { drawGraph(); return; }
  $('#ontoStats').textContent = UI.t('loading'); if (!kg.cy) $('#ontoHint').textContent = '지식 그래프를 읽어 지도를 그리는 중입니다';
  loadNamespaces(force);
  const [code, ns] = asset.split('|');
  const current = () => $('#ontoAsset').value + '|' + (($('#ontoNs') || {}).value || '');
  try {
    const [graph] = await Promise.all([getJ(API.agent + '/api/ontology/graph?asset=' + encodeURIComponent(code) + (ns ? '&ns=' + encodeURIComponent(ns) : ''), { timeout: 30000 }), UI.need('graph')]);      // 표 정의를 많이 적재한 지도는 기본 한도 8초를 넘길 수 있다
    if (current() !== asset) return;
    if (!Array.isArray(graph?.nodes) || !Array.isArray(graph?.edges)) throw new Error('지식 지도 응답 형식이 올바르지 않습니다. 다시 조회하세요.');
    if (ent.graphAsset !== asset) ent.sel = null;
    ent.graph = graph; ent.graphAsset = asset;
  }
  catch (e) {
    if (current() !== asset) return;
    // 다시 연 화면은 다시 읽어야 한다 — 앞서 받은 지도를 되살아난 것처럼 보이지 않는다. 까닭과 [다시 시도]는 오른쪽 판을 열어 보인다
    ent.graph = null; kgDrop();
    $('#ontoLayers').innerHTML = ''; $('#ontoNode').dataset.sig = '';
    $('#ontoHint').textContent = '지도를 그리지 못했습니다. 까닭은 오른쪽에 있습니다';
    $('#ontoStats').textContent = UI.t('error.load');
    kgSide(`<div class="node-sec">${UI.errorBlock(UI.t('onto.loadFail'), e.message, { retry: true })}</div>`);
    $('#ontoNode').querySelector('[data-retry]')?.addEventListener('click', () => loadGraph(true));
    return;
  }
  // Relational definitions own user-created flow names; a graph id is not a display name.
  try {
    const defs = requireList(await getJ(API.process + '/api/process/definitions'), '흐름 이름 목록');
    if (current() !== asset) return;
    const names = {};
    defs.filter(d => d.name && d.name !== d.id).forEach(d => {
      names[d.id + '@' + d.version] = d.name;
      if (!names[d.id] || d.deployed) names[d.id] = d.name;
    });
    ent.definitionNames = names; ent.definitionNamesError = '';
  } catch (e) {
    if (current() !== asset) return;
    ent.definitionNames = {}; ent.definitionNamesError = '흐름 이름을 읽지 못했습니다: ' + e.message;
  }
  const pats = await loadPatterns(force), sel = $('#ontoFocus');
  if (pats.length && (force || sel.options.length <= 1)) { [...sel.options].slice(1).forEach(o => o.remove()); pats.forEach(p => sel.append(new Option(p.name, p.id))); sel.value = ent.focus && pats.some(p => p.id === ent.focus) ? ent.focus : ''; ent.focus = sel.value || null; }
  drawGraph();
}
function groupOf(label) {
  const i = ONTO_GROUPS.findIndex(g => g.labels.includes(label));
  return i >= 0 ? i : ONTO_GROUPS.findIndex(g => g.other);
}
// 그 항목의 묶음(ONTO_GROUPS 의 자리): 종류로 정하고, 표에서 펼친 열만 그 표의 묶음에 둔다
const DATA_GROUP = ONTO_GROUPS.findIndex(g => g.key === 'data');
const groupIx = n => n.inTable ? DATA_GROUP : groupOf(n.label);
/** 지도에 그릴 그래프: 표 정의를 적재해 온 열(InputData — 업무 DB의 표 · 열에 이어진 것)을 표 하나로 묶는다. 서버가 준 그래프는 바꾸지 않는다.
    열에 이어진 선(데이터 출처 · 나타내는 지표 · 규칙의 검사 …)은 그 표의 선으로 올리고(같은 것은 한 번), 어느 열 때문인지는 via 에 남긴다.
    → { nodes, edges, tables: Map(표 id → { id, cols: [열 항목] }), inTable: Map(열 id → 표 id), via: Map('from|type|to' → [열 id]) } */
function kgFold(graph) {
  const tables = new Map(), inTable = new Map(), via = new Map();
  for (const n of graph.nodes) {
    const p = n.props || {}; if (n.label !== 'InputData' || !p.table || !p.column) continue;
    const id = 'table:' + [p.datasource, p.schema, p.table].filter(Boolean).join('.');
    (tables.get(id) || tables.set(id, { id, cols: [] }).get(id)).cols.push(n); inTable.set(String(n.id), id);
  }
  if (!tables.size) return { nodes: graph.nodes, edges: graph.edges, tables, inTable, via };
  const nodes = graph.nodes.filter(n => !inTable.has(String(n.id))).concat([...tables.values()].map(t => { const p = t.cols[0].props;
    return { id: t.id, label: 'DbTable', name: p.table, props: { schema: p.schema, assetColumn: p.assetColumn } }; }));
  const edges = [], seen = new Set();
  for (const e of graph.edges) {
    const a = String(e.from), b = String(e.to), from = inTable.get(a) || a, to = inTable.get(b) || b;
    if (from === a && to === b) { edges.push(e); continue; }
    if (from === to) continue;
    const key = `${from}|${e.type}|${to}`;
    (via.get(key) || via.set(key, []).get(key)).push(from === a ? b : a);
    if (!seen.has(key)) { seen.add(key); edges.push({ from, to, type: e.type }); }
  }
  return { nodes, edges, tables, inTable, via };
}
// A141: the graph API fills `name` with the id when a node has no name (Rule nodes) — then the names.json dictionary (annotation) applies
// 이름 · 설명 속 경보 패턴 코드(COOLER_DEGRADATION 등)는 UI.words 가 사람 이름으로 바꾼다
// 사건 · 판단 사례는 이름이 번호뿐이다(INC-1209-01-f98f · case:DEC-1209-mcp-003-…) — 지도의 점 이름은 사람 말로(어느 설비의 무슨 경보 · 언제), 번호는 고른 항목 판의 ID 줄에 있다.
// 「언제」는 그 노드의 시각 칸(사건 openedAt · 판단 사례 decidedAt — case_projection 이 넣는다)을 처리 건 화면과 같은 꼴로 읽는다. 전에는 번호에서 날짜와 순번을 뜯어
// 「12.9 1번째」로 적었는데, 번호의 날짜는 서버 시계(UTC)라 한국 시각 12월 10일 새벽 사건이 9일로 보였고, 순번은 그날 몇 번째가 아니라 서버가 켜진 뒤 몇 번째였다(2026-12-11 전수 점검)
function caseNodeName(n) {
  const p = n.props || {};
  let alert = null; try { alert = typeof p.sourceAlert === 'string' ? JSON.parse(p.sourceAlert) : p.sourceAlert || null; } catch (_) { alert = null; }
  const asset = p.asset || (alert && alert.asset) || '', pattern = p.pattern || p.sourcePattern || (alert && alert.pattern) || '';
  const what = n.label === 'Incident' ? (pattern ? UI.patternName(pattern) + ' 사건' : '사건') : '판단 사례';
  const at = n.label === 'Incident' ? p.openedAt : p.decidedAt;
  return [asset, what, at ? UI.dateTime(at) : '시각 기록 없음'].filter(Boolean).join(' · ');
}
const nodeName = n => {
  if (n.name && n.name !== n.id) return UI.words(n.name);
  if (n.label === 'Incident' || n.label === 'DecisionCase') return caseNodeName(n);
  if (n.props?.annotation || n.props?.title) return UI.words(n.props.annotation || n.props.title);
  const id = n.props?.definition_id || n.id;
  if (n.label === 'Process' || n.label === 'ProcessVersion') {
    const registered = ent.definitionNames[id + '@' + n.props?.version] || ent.definitionNames[id];
    if (registered) return String(registered);
    if (UI.terms['def.' + id]) return UI.terms['def.' + id];
    const known = UI.name(n.id);
    if (known !== n.id) return String(known);
    return ent.definitionNamesError ? '흐름 이름을 읽지 못함' : '이름 없는 흐름';
  }
  return String(UI.name(n.id));
};
/** 이상 패턴 하나의 경로: 패턴 → 감지 증상 → 그 증상이 나타내는 고장 유형 → 그 고장을 일으키는 원인 · 그 고장의 조치 방법(디자인 기준 6-3).
    AI가 한 경보를 판단할 때 걷는 길의 뼈대다. 절차 단계 · 근거 매뉴얼 · 규칙처럼 그 뒤에 딸린 것은 조치 방법을 눌러서 본다.
    → null(패턴이 그래프에 없음) | { ids: Set, pattern, symptoms: [], modes: [], causes: [], skills: [] }. 선은 KG.PATH_RELS 의 관계만 길로 친다 */
function kgPath(graph, focus) {
  if (!focus || !graph || !(graph.nodes || []).some(n => String(n.id) === focus)) return null;
  const out = new Map(), inn = new Map();
  for (const e of graph.edges) { const a = String(e.from), b = String(e.to); (out.get(a) || out.set(a, []).get(a)).push(e); (inn.get(b) || inn.set(b, []).get(b)).push(e); }
  const walk = (ids, types, dir = 'out') => [...new Set(ids.flatMap(id => ((dir === 'out' ? out : inn).get(id) || []).filter(e => types.includes(e.type)).map(e => String(dir === 'out' ? e.to : e.from))))];
  const symptoms = walk([focus], ['DETECTS']), modes = walk(symptoms, ['INDICATES']);
  const causes = walk(modes, ['CAUSES'], 'in'), skills = walk(modes, ['MITIGATED_BY', 'REMEDIED_BY', 'PREVENTED_BY']);
  return { ids: new Set([focus, ...symptoms, ...modes, ...causes, ...skills]), pattern: focus, symptoms, modes, causes, skills };
}
/** 경로를 왼쪽에서 오른쪽으로 놓는 자리(배율 1 에서 화면 px): 이상 패턴 | 증상 | 고장 유형 | 원인(위) · 조치 방법(아래). 패턴은 제자리(center)에 둔다.
    앞의 세 줄은 이름을 점 아래에 쓰고(줄 사이로 선이 지나간다), 마지막 줄은 이름을 오른쪽에 쓴다. 'head:' 로 시작하는 id 는 그 줄 · 묶음의 이름 자리다.
    → { at: Map(id → { x, y, side: 'B' | 'R' }), labelW, colW(앞 세 줄의 이름 폭), bounds } */
function kgPathLay(center, path, box) {
  const [sMin, sMax] = KG.STEP, availH = Math.max(120, box.h - 230);
  const labelW = Math.round(Math.max(56, Math.min(KG.LABEL, box.w * 0.28)));
  const gap = Math.max(96, Math.min(190, (box.w - labelW - 110) / 3)), at = new Map();
  const col = (ids, head, k) => {      // 앞 세 줄: 세로 간격 50, 가운데 맞춤. 줄 이름은 맨 위 점의 위에
    const H = (ids.length - 1) * 50;
    ids.forEach((id, i) => at.set(id, { x: center.x + k * gap, y: center.y - H / 2 + i * 50, side: 'B' }));
    at.set('head:B:' + head, { x: center.x + k * gap, y: center.y - H / 2 - 28, side: 'B' });
    return H / 2;
  };
  let halfH = Math.max(col([path.pattern], '이상 패턴', 0), col(path.symptoms, '증상', 1), col(path.modes, '고장 유형', 2)) + 30;
  const last = [...(path.causes.length ? ['head:R:원인', ...path.causes] : []), ...(path.skills.length ? ['head:R:조치 방법', ...path.skills] : [])];
  const step = last.length > 1 ? Math.max(sMin, Math.min(sMax, availH / (last.length - 1))) : 0, H = (last.length - 1) * step;
  last.forEach((id, i) => at.set(id, { x: center.x + 3 * gap, y: Math.round((center.y - H / 2 + i * step) * 10) / 10, side: 'R' }));
  halfH = Math.max(halfH, H / 2);
  return { at, labelW, colW: Math.round(gap - 18), bounds: { x0: center.x - gap / 2 - 8, x1: center.x + 3 * gap + (last.length ? labelW + 24 : gap / 2), y0: center.y - halfH - 34, y1: center.y + halfH + 34 } };
}

/* ================================================= 지식 지도 그림 — 밝은 캔버스에 Cytoscape.js(vendor/cytoscape, 배치는 fcose)로 그린다 (디자인 기준 6-1 · 6-3)
   배치: 묶음(전략 목표 · 자원 …)마다 fcose 로 안을 놓고, 묶음을 ONTO_GROUPS.at 의 자리에 둔 뒤 겹친 묶음을 밀어낸다. 난수를 고정하고 항목 · 연결을 id 순으로
     세운 뒤 배치하므로 같은 그래프는 서버가 준 차례가 달라도 늘 같은 자리다. 배치의 크기는 항목 수로 정한다(캔버스 크기와 무관).
   이상 패턴 경로: 그 패턴에서 증상 · 고장 유형 · 원인 · 조치 방법까지의 길(kgPath)만 밝게 하고 왼쪽에서 오른쪽으로 줄지어 놓는다(kgPathLay). 고른 것이 있으면 고름이 앞선다.
   상태: 고름(pick) · 바로 이어짐(near) · 이상 패턴 경로(path) · 검색에 걸림(hit)이 서로 겹칠 수 있고, 어느 하나라도 켜지면 나머지는 흐리다(dim) — kgMarks.
   고름: 고른 항목은 제자리에 두고 이어진 항목을 그 둘레로 모은다 — 고른 항목을 가리키는 것은 왼쪽 호, 고른 항목이 가리키는 것은 오른쪽 호에 관계 이름별로
     세로로 놓고(kgGather), 이름은 호의 바깥쪽에 쓴다. 관계 묶음마다 그 위에 관계 이름(한국어, RELATION_KO)을 한 줄 적는다. 화면은 그 전체가 보이게 옮겨 간다.
     고름을 풀면 항목과 화면이 제자리로 돌아간다.
   글자: 캔버스 바탕 위에 바탕색 테두리와 함께 쓰고, 확대 배율과 상관없이 화면에서 같은 크기다. 고른 것 · 모은 이웃 · 경로의 이름은 늘 보이고, 그 밖의 이름은
     서로 겹치지 않고 점과 캔버스 안 도구를 가리지 않는 것만 보인다 — 검색에 걸린 것, 이어진 수가 많은 것부터 자리를 잡고(kgPlaceLabels) 확대할수록 더 많이 보인다.
     숨은 이름은 점에 마우스를 올리면 보인다. 묶음 이름을 누르면 지도가 그 묶음을 크게 보이고(kgGroup) 그 묶음의 항목 이름이 오른쪽 판에 종류별로 나온다.
   오른쪽 판: 항목이나 묶음을 골랐을 때만 열린다(kgSide). 아무것도 고르지 않았을 때는 캔버스가 폭을 다 쓰고, 무엇을 누르면 되는지는 캔버스 아래 안내 한 줄이 말한다. */
const KG = { SEED: 20261114, HUB: 14, ZOOM_MAX: 3, ZOOM_PICK: 1.25, STEP: [17, 26], STEP_TIGHT: 15, LABEL: 180, BG: '#f7f8fa', INK: '#16181d', INK_2: '#3d434f', EDGE: '#8e96a4', NOW: '#171717', NOW_INK: '#525252', HIT: '#e58a0a', BLUE: '#005ad7',
  PATH_RELS: ['DETECTS', 'INDICATES', 'CAUSES', 'MITIGATED_BY', 'REMEDIED_BY', 'PREVENTED_BY'],
  COLS: 40,      // 표를 눌렀을 때 지도에 펼치는 열의 한도(오른쪽 판에는 모두 나온다)
  FONT: 11.5, FONT_HUB: 12.5, NAME_W: 120, NAME_W_HUB: 180, NAME_W_HIT: 220,      // 이름의 글자 크기(px)와 한 줄 폭의 한도 — 넘으면 말줄임
  PICK_W: 360, PICK_LINES: 2,      // 고른 항목의 이름(14px · 700): 한 줄 폭의 한도와 줄 수 — 넘으면 끝을 말줄임(전체는 오른쪽 판의 제목 · 점의 말풍선)
  nearSize: ele => 11 + ele.data('size') * 0.14 };      // 모은 이웃의 점은 화면에서 13 ~ 17px(이어진 수의 차이는 남기되 세로 간격 안에 들어오게)
const kgCollator = new Intl.Collator('ko');
// 이름의 화면 폭(px): 브라우저에서는 실제 글꼴로 재고, 잴 수 없는 곳(시험의 node)에서는 어림한다(한글 · 한자는 글자 크기만큼, 그 밖은 0.6배)
function kgTextW(text, px, weight = 500) {
  if (typeof document !== 'undefined' && document.createElement) {
    const ctx = kgTextW.ctx || (kgTextW.ctx = document.createElement('canvas').getContext?.('2d'));
    if (ctx && ctx.measureText) { ctx.font = `${weight} ${px}px "Pretendard Variable", Pretendard, sans-serif`; const w = ctx.measureText(String(text)).width; if (w > 0) return w; }
  }
  let w = 0; for (const ch of String(text)) w += ch.charCodeAt(0) > 0x2E7F ? px : ch === ' ' ? px * 0.3 : px * 0.6; return w;
}
/** 이름을 한 줄 폭 maxW(px) 안에서 줄을 나눈다: 띄어쓰기 자리에서 끊고(띄어쓰기 없이 긴 낱말은 그 안에서), maxLines 줄을 넘으면 마지막 줄 끝을 「…」로 줄인다.
    → { text: 줄을 \n 으로 이은 글, lines, w(가장 긴 줄의 폭), clipped }. 고른 항목의 이름이 한 줄로 캔버스 양 끝 밖까지 그려져 잘리던 것을 막는다 */
function kgWrapName(text, px, weight, maxW, maxLines) {
  const chars = Array.from(String(text).replace(/\s+/g, ' ').trim()), lines = [], fits = (i, n) => kgTextW(chars.slice(i, i + n).join(''), px, weight) <= maxW;
  let i = 0;
  while (i < chars.length && lines.length < maxLines) {
    let lo = 1, hi = chars.length - i, n = 1;
    while (lo <= hi) { const mid = (lo + hi) >> 1; if (fits(i, mid)) { n = mid; lo = mid + 1; } else hi = mid - 1; }
    if (i + n < chars.length) { const sp = chars.slice(i, i + n).lastIndexOf(' '); if (sp > 0) n = sp + 1; }
    lines.push(chars.slice(i, i + n).join('').trim()); i += n;
    while (chars[i] === ' ') i++;
  }
  const clipped = i < chars.length;
  if (clipped) {
    let last = Array.from(lines[lines.length - 1]);
    while (last.length && kgTextW(last.join('') + '…', px, weight) > maxW) last.pop();
    lines[lines.length - 1] = last.join('').trimEnd() + '…';
  }
  return { text: lines.join('\n'), lines: lines.length, w: Math.max(0, ...lines.map(l => kgTextW(l, px, weight))), clipped };
}
/** 겹치지 않게 보일 이름을 고른다(화면 좌표). 늘 보이는 이름이 서로 포개지거나 점에 가려 읽히지 않던 것을 막는다.
    items: [{ id, x, y, r(점 반지름), w, h(이름 상자), prio }] — prio 가 큰 것부터 자리를 잡는다. fixed: 이미 자리가 정해진 글자 상자들 [x0, y0, x1, y1](고른 항목 · 모은 이웃 · 묶음 이름).
    discs: 가리면 안 되는 점들 [{ id, x, y, r }]. zones: 글자를 쓰지 않는 자리(캔버스 안 도구 줄 · 묶음 조각). size: 캔버스 { w, h }.
    이름은 점 아래 → 위 → 오른쪽 → 왼쪽 차례로 빈 자리를 찾고, 없으면 보이지 않는다(확대하면 자리가 생겨 나온다). → Map(id → 'b' | 't' | 'r' | 'l') */
function kgPlaceLabels(items, fixed, discs, zones, size) {
  const placed = fixed.map(b => b.slice()), out = new Map(), PAD = 3;
  const cross = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
  const free = (box, self) => box[0] >= 2 && box[2] <= size.w - 2 && box[1] >= 2 && box[3] <= size.h - 2 && !zones.some(z => cross(box, z)) && !placed.some(p => cross(box, p))
    && !discs.some(d => d.id !== self && d.x + d.r > box[0] && d.x - d.r < box[2] && d.y + d.r > box[1] && d.y - d.r < box[3]);
  for (const it of items.slice().sort((a, b) => b.prio - a.prio || (a.id < b.id ? -1 : 1))) {
    const { x, y, r, w, h } = it, g = 4;
    // 점 위 · 아래의 상자는 점의 가장자리부터 잡는다: Cytoscape 가 그리는 글자는 바탕색 테두리(2.5px)만큼 점 쪽으로도 나온다 — 틈(g)을 빼고 잡으면 위아래로 이웃한 두 이름이 몇 px 포개진다
    const at = { b: [x - w / 2 - PAD, y + r, x + w / 2 + PAD, y + r + g + h + PAD], t: [x - w / 2 - PAD, y - r - g - h - PAD, x + w / 2 + PAD, y - r],
      r: [x + r + g - 1, y - h / 2 - PAD, x + r + g + w + 2 * PAD, y + h / 2 + PAD], l: [x - r - g - w - 2 * PAD, y - h / 2 - PAD, x - r - g + 1, y + h / 2 + PAD] };
    const side = ['b', 't', 'r', 'l'].find(k => free(at[k], it.id));
    if (side) { placed.push(at[side]); out.set(it.id, side); }
  }
  return out;
}
const kgSize = deg => Math.round(14 + Math.min(26, Math.sqrt(deg) * 5.2));      // 점의 지름: 이어진 수의 제곱근에 비례(14 ~ 40)

/** 항목 하나의 표시. s = { sel, near: Set, path: Set | null, match: Set, query: boolean, only: Set | null } → ['pick' | 'near', 'path', 'hit', 'dim'] 가운데 해당하는 것.
    밝은 것 = 고른 것(pick) · 바로 이어진 것(near) · 이상 패턴 경로(path) · 검색에 걸린 것(hit). 그 가운데 하나라도 켜져 있으면 나머지는 흐리다(dim).
    only = 펼쳐 보는 묶음의 항목들: 고름 · 경로 · 검색이 없을 때 그 묶음 밖의 항목이 흐리다 */
function kgMarks(id, s) {
  const pick = id === s.sel, near = !pick && s.near.has(id), path = !!s.path && s.path.has(id), hit = s.match.has(id);
  const dim = !(pick || near || path || hit) && (s.sel != null || !!s.path || s.query || (!!s.only && !s.only.has(id)));
  return [pick && 'pick', near && 'near', path && 'path', hit && 'hit', dim && 'dim'].filter(Boolean);
}
/** 선의 표시: 고른 항목에 닿으면 near, 아니고 두 끝이 모두 경로 안이며 관계(type)가 경로의 관계(KG.PATH_RELS)면 path, 그 밖은 상태가 하나라도 있을 때 dim */
function kgEdgeMarks(a, b, s, type) {
  if (s.sel != null && (a === s.sel || b === s.sel)) return ['near'];
  if (s.path && s.path.has(a) && s.path.has(b) && KG.PATH_RELS.includes(type)) return ['path'];
  return s.sel != null || s.path || s.query || (s.only && !(s.only.has(a) && s.only.has(b))) ? ['dim'] : [];
}
/** 한 항목에 이어진 것을 방향 · 관계 종류로 묶는다 → { out: [[type, [id…]]…], inn: […] }. out = 이 항목이 가리키는 것, inn = 이 항목을 가리키는 것.
    묶음은 많은 것부터(같으면 관계 종류 이름 순), 묶음 안은 받은 차례. 오른쪽 칸과 캔버스의 모으기가 같은 차례를 쓴다 */
function kgRelGroups(edges, id) {
  const out = new Map(), inn = new Map();
  const put = (m, type, other) => { const list = m.get(type) || m.set(type, []).get(type); if (!list.includes(other)) list.push(other); };
  for (const e of edges) { const a = String(e.from), b = String(e.to); if (a === b) continue; if (a === id) put(out, e.type, b); if (b === id) put(inn, e.type, a); }
  const order = m => [...m.entries()].sort((p, q) => q[1].length - p[1].length || (p[0] < q[0] ? -1 : 1));
  return { out: order(out), inn: order(inn) };
}
/** 모은 자리를 비워 주는 자리: 고른 항목 둘레의 상자(box) 안에 있던 다른 항목(at)은 상자 밖으로 나가고, 상자 가까이 있던 항목은 그만큼 물러난다.
    고른 항목에서 본 방향은 그대로 두고 거리만 늘린다 — 상자 가장자리까지의 거리 R 에 대해 안쪽(r ≤ R)은 R + 0.35 r, 바깥쪽은 r + 0.35 R × (1 − (r − R) / R)(r ≥ 2R 이면 그대로).
    거리의 차례가 바뀌지 않으므로 항목끼리 포개지지 않는다 */
function kgMakeRoom(center, box, at) {
  let dx = at.x - center.x, dy = at.y - center.y, r = Math.hypot(dx, dy);
  if (r < 1e-6) { dx = 0; dy = 1; r = 1e-6; }
  const ux = dx / r, uy = dy / r;
  const R = Math.min(ux ? (ux > 0 ? box.x1 - center.x : center.x - box.x0) / Math.abs(ux) : Infinity, uy ? (uy > 0 ? box.y1 - center.y : center.y - box.y0) / Math.abs(uy) : Infinity);
  const to = r <= R ? R + 0.35 * r : r + 0.35 * R * Math.max(0, 1 - (r - R) / R);
  return { x: Math.round((center.x + ux * to) * 10) / 10, y: Math.round((center.y + uy * to) * 10) / 10 };
}
/** 고른 항목(center) 둘레에 이웃을 모으는 자리. 좌표는 배치 좌표이고 배율 1 에서 화면 px 과 같다.
    left · right = 위에서 아래로 놓을 이웃 id 들(left = 고른 항목을 가리키는 것, right = 고른 항목이 가리키는 것). box = 캔버스 { w, h }.
    id 가 'head:' 로 시작하는 것은 관계 이름 줄이다(그 아래 이웃들의 관계 이름을 적는 자리 — 줄의 맨 끝에 혼자 남기지 않는다).
    한 쪽의 이웃은 세로 간격 17 ~ 26 으로 타원 호에 놓는다(이름을 바깥쪽에 한 줄씩 쓸 수 있는 간격). 한 줄에 다 못 놓으면 바깥쪽에 줄을 더해 고르게 나눈다.
    → { at: Map(id → { x, y, side: 'L' | 'R' }), labelW(이름을 쓸 폭), rx(호의 가로 반지름 — 고른 항목의 이름은 두 호 사이에 쓴다), bounds: { x0, y0, x1, y1 }(고른 항목 · 이웃 · 이름이 다 들어가는 상자) } */
function kgGather(center, left, right, box) {
  const [sMin, sMax] = KG.STEP, availH = Math.max(120, box.h - 230);
  const rx = Math.max(96, Math.min(210, (box.w - 2 * KG.LABEL - 64) / 2));
  const labelW = Math.round(Math.max(56, Math.min(KG.LABEL, (box.w - 2 * rx - 48) / 2)));
  const cap = Math.floor(availH / KG.STEP_TIGHT) + 1, at = new Map();      // 한 줄에 놓는 수의 한도: 화면을 조금 줄여 맞췄을 때 줄 사이가 STEP_TIGHT 아래로 내려가지 않는 만큼
  const split = ids => {
    if (ids.length <= cap) return ids.length ? [ids] : [];
    const per = Math.ceil(ids.length / Math.ceil(ids.length / cap)), cols = []; let cur = [];
    ids.forEach((id, i) => { if (cur.length >= per && !String(ids[i - 1]).startsWith('head:')) { cols.push(cur); cur = []; } cur.push(id); });
    cols.push(cur);
    return cols;
  };
  let halfH = 0; const reach = { L: 0, R: 0 };
  const place = (ids, side) => {
    const sign = side === 'R' ? 1 : -1, cols = split(ids);
    const heights = cols.map(col => (col.length - 1) * (col.length > 1 ? Math.max(sMin, Math.min(sMax, availH / (col.length - 1))) : 0));
    const ry = Math.max(rx, Math.max(0, ...heights) / 2 / 0.72);      // 호의 끝에서도 가로로 0.69 rx 만큼은 떨어진다. 바깥 줄은 같은 호를 이름 폭만큼 옮긴 것이다
    cols.forEach((col, c) => {
      const n = col.length, H = heights[c], step = n > 1 ? H / (n - 1) : 0;
      col.forEach((id, i) => {
        const y = n > 1 ? -H / 2 + i * step : 0, x = rx * Math.sqrt(1 - (y / ry) * (y / ry)) + c * (labelW + 36);
        at.set(id, { x: Math.round((center.x + sign * x) * 10) / 10, y: Math.round((center.y + y) * 10) / 10, side });
      });
      halfH = Math.max(halfH, H / 2); reach[side] = rx + c * (labelW + 36) + labelW + 16;
    });
  };
  place(left, 'L'); place(right, 'R');
  return { at, labelW, rx, bounds: { x0: center.x - Math.max(reach.L, 90), x1: center.x + Math.max(reach.R, 90), y0: center.y - halfH - 56, y1: center.y + halfH + 28 } };
}

// of: 지금 그린 그래프(kgFold 의 결과 — 표를 펼치면 그 열과 선이 더해진다) · src: 서버가 준 그래프 · open: 펼친 표 { id, cols }
const kg = { cy: null, of: null, src: null, open: null, key: null, home: new Map(), raw: new Map(), deg: new Map(), labelW: KG.LABEL, colW: 120, back: null, moved: false, matches: [], matchAt: 0, state: null, raf: 0, at: null };
const kgColor = n => ONTO_GROUPS[groupIx(n)].color;
const kgKey = n => ONTO_GROUPS[groupIx(n)].key;
const kgPx = px => ele => px / ele.cy().zoom();      // 화면에서 늘 같은 크기
// 고른 항목의 이름을 쓸 폭(화면 px): KG.PICK_W 와 캔버스 폭 안, 이웃을 모았으면 두 호 사이(이웃의 점 · 이름은 호의 바깥쪽에 있다). 8px 눈금으로 잘라 확대하는 동안 줄이 자꾸 바뀌지 않게 한다
const kgPickW = cy => { const lim = [KG.PICK_W, cy.width() - 32]; if (kg.at && kg.at.rx) lim.push(2 * kg.at.rx * cy.zoom() - 32); return Math.max(140, Math.floor(Math.min(...lim) / 8) * 8); };
function kgPickName(ele) {
  const name = ele.data('name'), maxW = kgPickW(ele.cy()), key = name + '|' + maxW, got = ele.scratch('_pick');
  if (got && got.key === key) return got.v;
  const v = kgWrapName(name, 14, 700, maxW, KG.PICK_LINES);
  ele.scratch('_pick', { key, v });
  return v;
}
// 점에 마우스를 올렸을 때 그 이름이 말줄임으로 잘려 보이면 캔버스의 말풍선(title)으로 전체 이름을 보인다 — 그려진 이름의 폭 · 글자 크기를 Cytoscape 가 계산한 값으로 잰다
function kgNameClipped(n) {
  if (n.hasClass('pick')) return kgPickName(n).clipped;
  if (n.style('text-wrap') !== 'ellipsis') return false;
  const z = n.cy().zoom();
  return kgTextW(n.data('name'), parseFloat(n.style('font-size')) * z, n.style('font-weight')) > parseFloat(n.style('text-max-width')) * z + 1;
}
const kgStill = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
// 오른쪽 판(디자인 기준 6-3): 항목이나 묶음을 골랐을 때(와 읽기 실패를 알릴 때)만 열린다. 열고 닫으면 캔버스 폭이 바뀌므로 그림의 크기를 곧바로 다시 잰다 —
// 고른 항목 둘레에 이웃을 모으는 자리(kgGather)는 판이 열린 뒤의 폭으로 정해야 한다. kgSideOpen 은 고르기 전에, kgSide 는 판의 내용을 쓸 때 부른다
function kgSideOpen(open) {
  const box = $('#ontoNode'), frame = box.closest('.kg');
  if (box.hidden !== !open) { box.hidden = !open; if (frame) frame.toggleAttribute('data-side', open); if (kg.cy) kg.cy.resize(); }
}
function kgSide(html) { const box = $('#ontoNode'); box.innerHTML = html || ''; kgSideOpen(!!html); }
function kgDrop() { if (kg.cy) kg.cy.destroy(); Object.assign(kg, { cy: null, of: null, src: null, open: null, key: null, home: new Map(), back: null, state: null, at: null }); }

function kgStyle() {
  const font = 'Pretendard Variable, Pretendard, sans-serif', BG = KG.BG;
  return [
    { selector: 'node', style: { width: 'data(size)', height: 'data(size)', 'background-color': 'data(color)', 'background-opacity': 0.92, 'border-width': 1.5, 'border-color': BG,
        label: '', color: KG.INK_2, 'font-family': font, 'font-size': kgPx(KG.FONT), 'font-weight': 500, 'text-valign': 'bottom', 'text-halign': 'center', 'text-margin-y': kgPx(4), 'text-margin-x': 0,
        'text-max-width': kgPx(KG.NAME_W), 'text-wrap': 'ellipsis', 'min-zoomed-font-size': 0, 'text-outline-color': BG, 'text-outline-width': kgPx(2.5), 'text-outline-opacity': 1, 'overlay-opacity': 0,
        'transition-property': 'opacity, border-width, border-color', 'transition-duration': 180 } },
    // 이름: 겹치지 않게 자리를 잡은 것만 보인다(kgLabels 가 lab 과 자리 lp 를 단다). 글자는 화면에서 늘 같은 크기이고 캔버스 바탕색 테두리를 둘러 점 · 선 위에서도 읽힌다
    { selector: 'node.lab', style: { label: 'data(name)' } },
    { selector: 'node.lab[?hub]', style: { 'font-size': kgPx(KG.FONT_HUB), 'font-weight': 600, color: KG.INK, 'text-max-width': kgPx(KG.NAME_W_HUB) } },
    { selector: 'node.lab[lp = "t"]', style: { 'text-valign': 'top', 'text-margin-y': kgPx(-4) } },
    { selector: 'node.lab[lp = "r"]', style: { 'text-valign': 'center', 'text-halign': 'right', 'text-margin-x': kgPx(4), 'text-margin-y': 0 } },
    { selector: 'node.lab[lp = "l"]', style: { 'text-valign': 'center', 'text-halign': 'left', 'text-margin-x': kgPx(-4), 'text-margin-y': 0 } },
    { selector: 'edge', style: { width: 1, 'line-color': KG.EDGE, opacity: 0.42, 'curve-style': 'bezier', 'target-arrow-shape': 'triangle', 'target-arrow-color': KG.EDGE, 'arrow-scale': 0.7,
        'font-family': font, 'font-size': kgPx(10.5), 'font-weight': 500, color: KG.NOW_INK, 'text-background-color': BG, 'text-background-opacity': 0.92, 'text-background-padding': 2, 'text-background-shape': 'roundrectangle',
        'overlay-opacity': 0, 'transition-property': 'opacity, line-color', 'transition-duration': 180 } },
    { selector: 'node.gtitle', style: { width: 1, height: 1, 'background-opacity': 0, 'border-width': 0, label: 'data(name)', color: 'data(color)', 'font-size': kgPx(13), 'font-weight': 600, 'text-valign': 'top', 'text-margin-y': 0,
        'text-max-width': 600, 'text-wrap': 'none', 'text-outline-width': kgPx(4), 'text-opacity': 0.95 } },
    { selector: 'node.tuck', style: { 'text-opacity': 0 } },
    { selector: '.dim', style: { opacity: 0.16, 'text-opacity': 0 } },
    { selector: 'edge.dim', style: { opacity: 0.07 } },
    { selector: 'node.hover', style: { label: 'data(name)', color: KG.INK, 'font-size': kgPx(12), 'text-opacity': 1, 'text-max-width': kgPx(260), 'z-index': 70 } },
    { selector: 'node.path', style: { 'border-color': KG.BLUE, 'border-width': kgPx(1.5), color: KG.INK, 'z-index': 40 } },
    { selector: 'node.path[side]', style: { label: 'data(name)', 'font-size': kgPx(12) } },
    // 경로를 줄로 놓았을 때(고른 것이 없을 때): 앞 세 줄은 이름을 점 아래에, 마지막 줄은 오른쪽에
    { selector: 'node.path[side = "B"]', style: { width: kgPx(18), height: kgPx(18), 'text-margin-y': kgPx(5), 'text-max-width': ele => kg.colW / ele.cy().zoom() } },
    { selector: 'node.path[side = "R"]', style: { width: ele => KG.nearSize(ele) / ele.cy().zoom(), height: ele => KG.nearSize(ele) / ele.cy().zoom(), 'text-valign': 'center', 'text-halign': 'right', 'text-margin-x': kgPx(6), 'text-margin-y': 0,
        'text-max-width': ele => kg.labelW / ele.cy().zoom() } },
    { selector: 'edge.path', style: { opacity: 0.9, width: kgPx(1.4), 'line-color': KG.BLUE, 'target-arrow-color': KG.BLUE, 'arrow-scale': 0.9, 'z-index': 35 } },
    { selector: 'node.near', style: { width: ele => KG.nearSize(ele) / ele.cy().zoom(), height: ele => KG.nearSize(ele) / ele.cy().zoom(), 'border-color': KG.NOW, 'border-width': kgPx(1.5), label: 'data(name)', color: KG.INK, 'font-size': kgPx(12), 'font-weight': 600, 'text-valign': 'center', 'text-margin-y': 0,
        'text-max-width': ele => kg.labelW / ele.cy().zoom(), 'z-index': 50 } },
    { selector: 'node.near[side = "R"]', style: { 'text-halign': 'right', 'text-margin-x': kgPx(6) } },
    { selector: 'node.near[side = "L"]', style: { 'text-halign': 'left', 'text-margin-x': kgPx(-6) } },
    { selector: 'edge.near', style: { opacity: 0.9, width: kgPx(1.5), 'line-color': KG.NOW_INK, 'target-arrow-color': KG.NOW_INK, 'arrow-scale': 0.9, 'z-index': 45 } },
    // 관계 이름: 모은 이웃의 줄에서 관계 묶음마다 그 위에 한 줄로 적는다(선을 따라 적으면 선이 모이는 곳에서 글이 겹치고 기운다). 점은 그리지 않는다
    { selector: 'node.rhead', style: { width: 1, height: 1, 'background-opacity': 0, 'border-width': 0, label: 'data(name)', color: KG.NOW_INK, 'font-size': kgPx(10.5), 'font-weight': 600, 'text-valign': 'center',
        'text-margin-y': 0, 'text-wrap': 'none', 'text-max-width': 600, events: 'no', 'z-index': 48 } },
    { selector: 'node.rhead[side = "R"]', style: { 'text-halign': 'right', 'text-margin-x': kgPx(-2) } },
    { selector: 'node.rhead[side = "L"]', style: { 'text-halign': 'left', 'text-margin-x': kgPx(2) } },
    { selector: 'node.rhead[side = "B"]', style: { 'text-halign': 'center', color: '#5d6370' } },
    { selector: 'node.hit', style: { 'border-color': KG.HIT, 'border-width': kgPx(2.5), color: KG.INK, 'font-size': kgPx(KG.FONT_HUB), 'font-weight': 600, 'text-max-width': kgPx(KG.NAME_W_HIT), 'z-index': 60 } },
    // 모은 이웃이 검색에도 걸렸다: 글자색 · 테두리는 검색의 것, 크기와 폭은 모은 줄의 것(넓히면 왼쪽 줄의 이름이 캔버스 밖으로 잘린다)
    { selector: 'node.near.hit', style: { 'font-size': kgPx(12), 'text-max-width': ele => kg.labelW / ele.cy().zoom() } },
    // 고른 항목의 이름: 두 호 사이 폭 안에서 두 줄까지(kgPickName — 줄은 \n 으로 이미 나눠 두어 Cytoscape 는 그 자리에서만 꺾는다), 넘치면 끝을 말줄임
    { selector: 'node.pick', style: { width: kgPx(26), height: kgPx(26), 'border-color': KG.NOW, 'border-width': kgPx(2.5), 'underlay-color': KG.NOW, 'underlay-opacity': 0.1, 'underlay-padding': kgPx(7), 'underlay-shape': 'ellipse', color: KG.INK,
        label: ele => kgPickName(ele).text, 'font-size': kgPx(14), 'font-weight': 700, 'z-index': 99, 'text-wrap': 'wrap', 'text-max-width': kgPx(4000), 'line-height': 1.3, 'text-valign': 'top', 'text-halign': 'center', 'text-margin-y': kgPx(-8), 'text-margin-x': 0 } },
    { selector: 'node.pick.hit', style: { 'border-color': KG.HIT, color: KG.INK } },      // 고른 것이 검색에도 걸렸다: 테두리는 검색의 주황, 글자는 그대로 검정
    { selector: '.off', style: { display: 'none' } },
  ];
}
// 묶음 안의 배치(fcose)와 묶음의 자리. 난수를 고정해 같은 그래프는 늘 같은 자리에 놓인다
function kgLayout(cy) {
  const rnd = Math.random; let seed = KG.SEED;
  Math.random = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };
  const total = cy.nodes().length, world = [80 * Math.sqrt(total), 62 * Math.sqrt(total)], boxes = [];
  try {
    for (const gr of ONTO_GROUPS) {
      const ns = cy.nodes().filter(n => n.data('g') === gr.key); if (!ns.length) continue;
      ns.union(ns.edgesWith(ns)).layout({ name: 'fcose', quality: 'proof', randomize: true, animate: false, fit: false, nodeRepulsion: 3600, idealEdgeLength: 38, edgeElasticity: 0.4, gravity: 0.8,
        nodeSeparation: 40, packComponents: true, tile: true, numIter: 2500 }).run();
      const bb = ns.boundingBox({ includeLabels: false });
      boxes.push({ gr, ns, cx: gr.at[0] * world[0], cy: gr.at[1] * world[1], r: Math.max(bb.w, bb.h) / 2 + 34, ox: bb.x1 + bb.w / 2, oy: bb.y1 + bb.h / 2 });
    }
  } finally { Math.random = rnd; }
  for (let k = 0; k < 80; k++) for (const a of boxes) for (const b of boxes) {
    if (a === b) continue;
    const dx = b.cx - a.cx, dy = b.cy - a.cy, d = Math.hypot(dx, dy) || 1, need = a.r + b.r;
    if (d < need) { const m = (need - d) / 2 / d; a.cx -= dx * m; a.cy -= dy * m; b.cx += dx * m; b.cy += dy * m; }
  }
  for (const b of boxes) {
    b.ns.shift({ x: b.cx - b.ox, y: b.cy - b.oy });
    cy.add({ group: 'nodes', data: { id: 'title:' + b.gr.key, name: `${b.gr.title} ${b.ns.length}`, color: b.gr.ink, g: b.gr.key }, classes: 'gtitle', position: { x: b.cx, y: b.cy - b.r + 22 }, selectable: false, grabbable: false });
  }
  return boxes.map(b => ({ key: b.gr.key, title: b.gr.title, color: b.gr.color, count: b.ns.length }));
}
// 점 하나의 자료. find: 찾기 칸이 보는 글(이름 · ID — 표는 안의 열 이름까지)
function kgElement(n, d, table) {
  const id = String(n.id), name = nodeName(n), size = table ? kgSize(table.cols.length / 2) : kgSize(d);
  const find = [name, id, ...(table ? table.cols.flatMap(c => [nodeName(c), c.props.column]) : [n.props?.column || ''])].join('\n').toLowerCase();
  return { data: { id, name, find, kind: LABEL_KO[n.label] || n.label, g: kgKey(n), color: kgColor(n), size, deg: d, hub: d >= KG.HUB } };
}
/** 고른 것이 표(또는 그 표의 열)면 그 표의 열을 지도에 펼치고, 아니면 펼쳐 둔 표를 접는다. 한 번에 표 하나만 펼친다. 펼친 열은 표의 자리에서 나와 그 둘레에 모인다(kgArrange) */
function kgOpen(id) {
  const cy = kg.cy, v = kg.of; if (!cy || !v || !v.tables) return;
  const want = id == null ? null : v.tables.has(id) ? id : v.inTable.get(id) || null;
  if (kg.open && (kg.open.id !== want || (id !== want && !kg.home.has(id)))) {
    cy.batch(() => kg.open.cols.forEach(c => cy.getElementById(c).remove()));      // 점을 빼면 그 선도 함께 빠진다
    kg.open.cols.forEach(c => { kg.home.delete(c); kg.raw.delete(c); kg.deg.delete(c); });
    v.edges = v.flat; kg.open = null;
  }
  if (!want || kg.open) return;
  const all = v.tables.get(want).cols, cols = all.slice(0, KG.COLS), picked = id !== want && all.find(c => String(c.id) === id);
  if (picked && !cols.includes(picked)) cols.push(picked);
  const ids = new Set(cols.map(c => String(c.id))), at = kg.home.get(want);
  const own = kg.src.edges.map(e => ({ from: String(e.from), to: String(e.to), type: String(e.type) })).filter(e => (ids.has(e.from) || ids.has(e.to)) && [e.from, e.to].every(x => ids.has(x) || kg.raw.has(x)));
  const edges = [...ids].map(c => ({ from: want, to: c, type: 'HAS_COLUMN' })).concat(own);
  cols.forEach(c => { kg.raw.set(String(c.id), { ...c, inTable: want }); kg.home.set(String(c.id), { ...at }); kg.deg.set(String(c.id), 1); });
  cy.batch(() => cy.add([...ids].map(c => ({ group: 'nodes', ...kgElement(kg.raw.get(c), 1), position: { ...cy.getElementById(want).position() } }))
    .concat(edges.map((e, i) => ({ group: 'edges', data: { id: 'col-e' + i, source: e.from, target: e.to, type: e.type, rel: RELATION_KO[e.type] || e.type } })))));
  v.edges = v.flat.concat(edges); kg.open = { id: want, cols: [...ids] };
}
function kgBuild(src) {
  kgDrop();
  const g = kgFold(src); g.flat = g.edges;      // flat: 표를 펼치지 않았을 때의 선(펼친 열의 선은 kgOpen 이 더하고 뺀다)
  const raw = new Map(g.nodes.map(n => [String(n.id), n])), deg = new Map();
  const edges = g.edges.map(e => ({ from: String(e.from), to: String(e.to), type: String(e.type) })).filter(e => raw.has(e.from) && raw.has(e.to) && e.from !== e.to)
    .sort((a, b) => a.from < b.from ? -1 : a.from > b.from ? 1 : a.to < b.to ? -1 : a.to > b.to ? 1 : a.type < b.type ? -1 : a.type > b.type ? 1 : 0);
  edges.forEach(e => { deg.set(e.from, (deg.get(e.from) || 0) + 1); deg.set(e.to, (deg.get(e.to) || 0) + 1); });
  const elements = [...raw.keys()].sort().map(id => kgElement(raw.get(id), deg.get(id) || 0, g.tables.get(id)))
    .concat(edges.map((e, i) => ({ data: { id: 'e' + i, source: e.from, target: e.to, type: e.type, rel: RELATION_KO[e.type] || e.type } })));
  const cy = kg.cy = cytoscape({ container: $('#ontoMap'), elements, minZoom: 0.12, maxZoom: KG.ZOOM_MAX, boxSelectionEnabled: false, autoungrabify: true, style: kgStyle() });
  const groups = kgLayout(cy);
  kg.home = new Map(cy.nodes().not('.gtitle').map(n => [n.id(), { ...n.position() }]));
  Object.assign(kg, { of: g, src, open: null, key: ent.graphAsset, raw, deg, back: null, moved: false, at: null });
  // 묶음 조각(캔버스 아래쪽 — 범례를 겸한다): 항목이 있는 묶음만. 누르면 그 묶음이 꺼지고 켜진다
  $('#ontoLayers').innerHTML = groups.map(gr => `<button type="button" class="cv-chip" data-layer="${gr.key}" aria-pressed="true" style="--c:${gr.color}"><i></i>${esc(gr.title)}<span class="num">${gr.count}</span></button>`).join('');
  [...ent.hidden].forEach(key => { if (!groups.some(gr => gr.key === key)) ent.hidden.delete(key); });
  if (ent.group && !groups.some(gr => gr.key === ent.group)) ent.group = null;
  kgOpen(ent.sel);      // 다시 읽은 지도에서도 고른 표나 그 열은 펼친 채로 둔다
  if (ent.sel != null && !kg.home.has(ent.sel)) ent.sel = null;
  kgFit(true);
  cy.on('zoom', () => { if (!kg.raf) kg.raf = requestAnimationFrame(() => { kg.raf = 0; if (kg.cy === cy) cy.style().update(); }); });
  cy.on('scrollzoom dragpan pinchzoom', () => { kg.moved = true; });
  cy.on('viewport', () => kgLabelsSoon());
  cy.on('tap', 'node', ev => { if (ev.target.hasClass('gtitle')) kgGroup(ent.group === ev.target.data('g') ? null : ev.target.data('g')); else kgPick(ev.target.id()); });
  cy.on('tap', ev => { if (ev.target === cy && ent.sel != null) kgPick(null); });      // 빈 곳을 누르면 고른 것이 풀린다
  cy.on('mouseover', 'node', ev => { const n = ev.target, map = $('#ontoMap'); if (!n.hasClass('gtitle')) n.addClass('hover'); map.style.cursor = 'pointer';
    map.title = !n.hasClass('gtitle') && !n.hasClass('rhead') && kgNameClipped(n) ? n.data('name') : ''; });      // 잘린 이름의 전체는 말풍선으로
  cy.on('mouseout', 'node', ev => { ev.target.removeClass('hover'); const map = $('#ontoMap'); map.style.cursor = ''; map.title = ''; });
}
// 보일 이름을 다시 고른다(kgPlaceLabels). 부르는 때: 그린 뒤 · 상태가 바뀐 뒤 · 항목이 옮겨 간 뒤 · 화면을 옮기거나 확대한 뒤 · 캔버스 크기가 바뀐 뒤
function kgLabels() {
  const cy = kg.cy; if (!cy) return;
  const W = cy.width(), H = cy.height(), z = cy.zoom(); if (!W || !H) return;
  const bar = $('#view-ontology .canvas-bar'), foot = $('#ontoLayers'), hint = $('#ontoHint');
  const top = bar && bar.offsetHeight ? bar.offsetTop + bar.offsetHeight + 4 : 0, low = Math.min(foot && foot.offsetHeight ? foot.offsetTop : H, hint && hint.offsetHeight ? hint.offsetTop : H) - 4;
  const zones = [[0, 0, W, top], [0, low, W, H]];      // 캔버스 안 도구 줄 · 안내 한 줄 · 묶음 조각 자리에는 이름을 쓰지 않는다
  const fixed = [], discs = [], items = [];
  const box = (n, px, weight, maxW, how) => {      // 자리가 정해진 글자(고른 항목 · 모은 이웃 · 줄 이름 · 묶음 이름)의 상자
    const p = n.renderedPosition(), r = n.renderedWidth() / 2, w = Math.min(maxW, kgTextW(n.data('name'), px, weight)) + 6, h = px * 1.4;
    return how === 'T' ? [p.x - w / 2, p.y - r - h - 10, p.x + w / 2, p.y - r - 2] : how === 'B' ? [p.x - w / 2, p.y + r + 2, p.x + w / 2, p.y + r + h + 8]
      : how === 'R' ? [p.x + r + 3, p.y - h / 2 - 2, p.x + r + w + 9, p.y + h / 2 + 2] : how === 'L' ? [p.x - r - w - 9, p.y - h / 2 - 2, p.x - r - 3, p.y + h / 2 + 2] : [p.x - w / 2, p.y - h / 2, p.x + w / 2, p.y + h / 2];
  };
  cy.nodes().forEach(n => {
    if (!n.visible()) return;
    if (n.hasClass('gtitle')) {      // 묶음 이름: 테두리(4px)까지 넉넉히 잡는다. 캔버스 안 도구 자리에 걸리면 그동안 보이지 않는다
      const b = box(n, 13, 600, 600, 'T'), wide = [b[0] - 8, b[1] - 12, b[2] + 8, b[3] + 8], tucked = zones.some(zn => wide[0] < zn[2] && zn[0] < wide[2] && wide[1] < zn[3] && zn[1] < wide[3]);
      if (n.hasClass('tuck') !== tucked) n.toggleClass('tuck', tucked);
      if (!n.hasClass('dim') && !tucked) fixed.push(wide);
      return;
    }
    if (n.hasClass('rhead')) { fixed.push(box(n, 10.5, 600, 600, n.data('side') === 'B' ? 'C' : n.data('side'))); return; }
    if (n.hasClass('dim')) return;
    const p = n.renderedPosition(), r = n.renderedWidth() / 2;
    discs.push({ id: n.id(), x: p.x, y: p.y, r: r + 1 });
    if (n.hasClass('pick')) {      // 고른 항목의 이름(줄 수만큼 높다). 이웃을 모은 뒤 폭이 바뀌었으면 이름을 다시 나눈다
      const pl = kgPickName(n), w = pl.w + 6, h = pl.lines * 14 * 1.3 + 4;
      if (n.style('label') !== pl.text) n.updateStyle();
      fixed.push([p.x - w / 2, p.y - r - h - 10, p.x + w / 2, p.y - r - 2]);
    }
    else if (n.hasClass('near')) fixed.push(box(n, 12, 500, kg.labelW, n.data('side') || 'R'));
    else if (n.hasClass('path') && n.data('side')) fixed.push(box(n, 12, 500, n.data('side') === 'B' ? kg.colW : kg.labelW, n.data('side')));
    else {
      const hit = n.hasClass('hit'), hub = n.data('hub'), px = hit || hub ? KG.FONT_HUB : KG.FONT;
      items.push({ id: n.id(), x: p.x, y: p.y, r, w: Math.min(hit ? KG.NAME_W_HIT : hub ? KG.NAME_W_HUB : KG.NAME_W, kgTextW(n.data('name'), px, hit || hub ? 600 : 500)) + 2, h: px * 1.3,
        prio: (hit ? 1e6 : n.hasClass('path') ? 5e5 : 0) + n.data('deg') });
    }
  });
  const sides = kgPlaceLabels(items, fixed, discs, zones, { w: W, h: H });
  cy.batch(() => cy.nodes().forEach(n => {
    const side = sides.get(n.id());
    if (side) { if (n.data('lp') !== side) n.data('lp', side); n.addClass('lab'); }
    else if (n.hasClass('lab')) n.removeClass('lab');
  }));
}
// 조금 뒤에 한 번(끌거나 확대하는 동안은 기다렸다가 멈춘 뒤, 항목이 옮겨 가는 동안은 다 옮겨 간 뒤)
function kgLabelsSoon(ms = 90) { clearTimeout(kg.labelTimer); kg.labelTimer = setTimeout(() => { if (kg.cy) kgLabels(); }, ms); }
// 화면을 상자(배치 좌표)가 다 보이게 옮긴다. 위의 도구 줄과 아래의 묶음 조각 자리는 비운다
function kgShow(box, max, still = kgStill()) {
  const cy = kg.cy, W = cy.width(), H = cy.height(), top = 82, bottom = 78, side = 16;      // 위의 도구 줄 · 아래의 안내 한 줄과 묶음 조각 자리
  const bw = Math.max(1, box.x1 - box.x0), bh = Math.max(1, box.y1 - box.y0);
  const zoom = Math.max(cy.minZoom(), Math.min(max, (W - 2 * side) / bw, (H - top - bottom) / bh));
  const pan = { x: W / 2 - (box.x0 + bw / 2) * zoom, y: top + (H - top - bottom) / 2 - (box.y0 + bh / 2) * zoom };
  cy.stop();
  if (still) cy.viewport({ zoom, pan }); else cy.animate({ zoom, pan }, { duration: 380, easing: 'ease-out-cubic' });
}
const kgBoxOf = eles => { const b = eles.boundingBox({ includeLabels: false }); return { x0: b.x1 - 40, x1: b.x2 + 40, y0: b.y1 - 40, y1: b.y2 + 40 }; };
// 전체가 보이게 맞춘다: 보이는 점들의 자리로만 잰다(이름의 크기는 배율에 따라 달라져 같은 지도가 다르게 맞춰진다)
function kgFit(still) {
  const cy = kg.cy; if (!cy) return;
  kg.moved = false;
  const shown = cy.nodes().filter(n => n.visible());
  if (shown.length) { const b = kgBoxOf(shown); b.y0 -= 20; kgShow(b, 1.6, still === true || kgStill()); }      // 맨 위 묶음의 이름이 도구 줄에 걸려 숨지 않게 한 줄을 더 둔다
}
function kgZoomBy(f) { const cy = kg.cy; if (!cy) return; kg.moved = true; cy.zoom({ level: cy.zoom() * f, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } }); }
// 고른 항목의 이웃을 그 둘레로 모으고(kgGather) 그 자리에 있던 다른 항목은 비켜 주며(kgMakeRoom), 고름을 풀면 모두 제자리로 돌려보낸다. 모은 줄에는 관계 묶음마다 관계 이름 한 줄(rhead)을 끼운다 —
// 나가는 쪽은 「→ 감지 증상」, 들어오는 쪽은 「경보 패턴 →」(관계 이름은 화살표를 따라 읽는 말이다)
function kgArrange() {
  const cy = kg.cy, sel = ent.sel, want = new Map();
  cy.batch(() => { cy.nodes('.rhead').remove(); cy.nodes().filter(n => n.data('side')).forEach(n => n.removeData('side')); });
  kg.at = null;
  if (sel != null) {
    const used = new Set([sel]);
    const shown = id => kg.home.has(id) && !ent.hidden.has(kgKey(kg.raw.get(id))) && !used.has(id) && !!used.add(id);
    const rel = kgRelGroups(kg.of.edges, sel);
    const slots = (groups, side) => groups.map(([type, ids]) => [type, ids.filter(shown)]).filter(([, ids]) => ids.length).flatMap(([type, ids]) => [`head:${side}:${type}`, ...ids]);
    const right = slots(rel.out, 'R'), left = slots(rel.inn, 'L'), home = kg.home.get(sel);
    const lay = kgGather(home, left, right, { w: cy.width(), h: cy.height() });
    kg.labelW = lay.labelW; kg.at = lay;
    cy.batch(() => lay.at.forEach((p, id) => {
      if (!id.startsWith('head:')) { want.set(id, p); cy.getElementById(id).data('side', p.side); return; }
      const name = RELATION_KO[id.slice(7)] || id.slice(7);
      cy.add({ group: 'nodes', data: { id, name: p.side === 'R' ? '→ ' + name : name + ' →', side: p.side }, classes: 'rhead', position: { x: home.x, y: home.y }, selectable: false, grabbable: false });
      want.set(id, p);
    }));
    kg.home.forEach((at, id) => { if (id !== sel && !want.has(id)) want.set(id, kgMakeRoom(home, lay.bounds, at)); });      // 그 자리에 있던 다른 항목은 비켜 준다
  } else if (kg.state && kg.state.route) {
    // 이상 패턴 경로: 패턴 | 증상 | 고장 유형 | 원인 · 조치 방법의 줄로 놓는다(끈 묶음의 항목은 뺀다). 이름 순
    const on = ids => ids.filter(id => kg.home.has(id) && !ent.hidden.has(kgKey(kg.raw.get(id)))).sort((a, b) => kgCollator.compare(cy.getElementById(a).data('name'), cy.getElementById(b).data('name')) || (a < b ? -1 : 1));
    const r = kg.state.route, home = kg.home.get(r.pattern);
    if (home && !ent.hidden.has(kgKey(kg.raw.get(r.pattern)))) {
      const lay = kgPathLay(home, { pattern: r.pattern, symptoms: on(r.symptoms), modes: on(r.modes), causes: on(r.causes), skills: on(r.skills) }, { w: cy.width(), h: cy.height() });
      kg.labelW = lay.labelW; kg.colW = lay.colW; kg.at = lay;
      const mid = { x: (lay.bounds.x0 + lay.bounds.x1) / 2, y: (lay.bounds.y0 + lay.bounds.y1) / 2 };
      cy.batch(() => lay.at.forEach((p, id) => {
        if (!id.startsWith('head:')) { want.set(id, p); cy.getElementById(id).data('side', p.side); return; }
        cy.add({ group: 'nodes', data: { id, name: id.slice(7), side: p.side }, classes: 'rhead', position: { x: home.x, y: home.y }, selectable: false, grabbable: false });
        want.set(id, p);
      }));
      kg.home.forEach((at, id) => { if (!want.has(id)) want.set(id, kgMakeRoom(mid, lay.bounds, at)); });
    }
  }
  const still = kgStill();
  cy.nodes('.lab').removeClass('lab');      // 옮겨 가는 동안에는 이름을 걷고, 다 옮겨 간 뒤 다시 고른다
  kgLabelsSoon(still ? 30 : 440);
  cy.nodes().not('.gtitle').forEach(n => {
    const to = want.get(n.id()) || kg.home.get(n.id()), p = n.position();
    if (Math.abs(p.x - to.x) < 0.5 && Math.abs(p.y - to.y) < 0.5 && !n.animated()) return;
    n.stop(true, false);
    if (still) n.position({ x: to.x, y: to.y }); else n.animate({ position: { x: to.x, y: to.y } }, { duration: 340, easing: 'ease-out-cubic' });
  });
}
// 지금 상태(고름 · 경로 · 검색 · 끈 묶음)를 그림에 입힌다. 그림을 다시 만들지 않고 표시만 바꾼다
function kgApplyState() {
  const cy = kg.cy; if (!cy || !kg.of) return;
  const q = ent.search.trim().toLowerCase(), off = id => ent.hidden.has(kgKey(kg.raw.get(id)));
  if (ent.sel != null && (!kg.home.has(ent.sel) || off(ent.sel))) ent.sel = null;      // 끈 묶음의 항목은 고른 채로 두지 않는다
  const route = kgPath(kg.of, ent.focus), path = route ? route.ids : null;
  const ids = [...kg.home.keys()];
  const match = new Set(q ? ids.filter(id => !off(id) && cy.getElementById(id).data('find').includes(q)) : []);
  const near = new Set();
  if (ent.sel != null) cy.getElementById(ent.sel).neighborhood('node').forEach(n => near.add(n.id()));
  if (ent.group && ent.hidden.has(ent.group)) ent.group = null;
  const only = ent.group ? new Set(ids.filter(id => kgKey(kg.raw.get(id)) === ent.group)) : null;
  const s = { sel: ent.sel, near, path, match, query: !!q, only };
  const arrange = !kg.state || kg.state.sel !== s.sel || kg.state.hidden !== [...ent.hidden].sort().join('|') || kg.state.focus !== ent.focus;
  kg.state = { ...s, route, hidden: [...ent.hidden].sort().join('|'), focus: ent.focus };
  const ALL = 'pick near path hit dim';
  cy.batch(() => {
    cy.nodes().forEach(n => {
      if (n.hasClass('rhead')) return;
      if (n.hasClass('gtitle')) { n.toggleClass('off', ent.hidden.has(n.data('g'))).toggleClass('dim', s.sel != null || !!s.path || s.query || (!!ent.group && ent.group !== n.data('g'))); return; }
      n.removeClass(ALL).addClass(kgMarks(n.id(), s).join(' ')).toggleClass('off', off(n.id()));
    });
    cy.edges().forEach(e => e.removeClass('near path dim').addClass(kgEdgeMarks(e.data('source'), e.data('target'), s, e.data('type')).join(' ')));
  });
  if (arrange) kgArrange(); else kgLabelsSoon(220);      // 흐리던 항목이 밝아지는 0.18초 뒤에
  $('#ontoLayers').querySelectorAll('[data-layer]').forEach(b => b.setAttribute('aria-pressed', String(!ent.hidden.has(b.dataset.layer))));
  // 검색에 걸린 것의 차례: 묶음 → 이름
  kg.matches = ids.filter(id => match.has(id)).sort((a, b) => groupIx(kg.raw.get(a)) - groupIx(kg.raw.get(b)) || kgCollator.compare(cy.getElementById(a).data('name'), cy.getElementById(b).data('name')) || (a < b ? -1 : 1));
  if (kg.matchAt >= kg.matches.length) kg.matchAt = 0;
  const fmtN = v => Number(v).toLocaleString('ko-KR'), word = ent.search.trim();
  const folded = kg.of.tables.size;
  $('#ontoHint').textContent = kg.open && s.sel === kg.open.id ? '이 표의 열이 오른쪽에 펼쳐졌습니다. 열을 누르면 그 열에 이어진 것이 보이고, 빈 곳을 누르면 다시 접힙니다'
    : s.sel != null ? '왼쪽은 고른 항목을 가리키는 것, 오른쪽은 고른 항목이 가리키는 것입니다. 빈 곳을 누르면 제자리로 돌아갑니다'
    : path ? `「${cy.getElementById(ent.focus).data('name') || ''}」 경보에서 증상 · 고장 유형 · 원인 · 조치 방법으로 가는 길입니다. 항목을 누르면 그 항목에 이어진 것이 보입니다`
    : q ? (match.size ? `이름이나 ID에 「${word}」 글자가 든 항목 ${fmtN(match.size)}개가 밝게 보입니다${folded ? '(업무 DB 표는 열 이름까지 찾습니다)' : ''}. Enter를 누르면 차례로 고릅니다` : `이름이나 ID에 「${word}」 글자가 든 항목이 없습니다`)
    : ent.group ? `「${ONTO_GROUPS.find(x => x.key === ent.group).title}」 묶음만 밝게 보입니다. 확대하면 이름이 더 보이고, 묶음 이름을 다시 누르면 전체로 돌아갑니다`
    : '점을 누르면 이어진 것이 그 둘레에 모이고 속성이 오른쪽에 열립니다. 묶음 이름을 누르면 그 묶음만 크게 봅니다';      // 아무것도 고르지 않았을 때: 무엇을 누르면 되는지(오른쪽 판은 닫혀 있다)
  $('#ontoStats').textContent = `항목 ${fmtN(kg.src.nodes.length)} · 연결 ${fmtN(kg.src.edges.length)}` + (folded && !path && !q ? ` · 업무 DB 열 ${fmtN(kg.of.inTable.size)}개는 표 ${fmtN(folded)}개로 묶음` : '') + (path ? ` · 강조 경로 ${fmtN(path.size)}개` : '') + (q ? ` · 검색 결과 ${fmtN(match.size)}개` : '');
  const next = $('#ontoNext'); next.hidden = match.size < 2;
  next.querySelector('.num').textContent = `${Math.min(kg.matchAt + 1, match.size)} / ${match.size}`;
  ontoNote(ent.definitionNamesError ? ent.definitionNamesError + ' 흐름 항목의 이름이 「흐름 이름 확인 불가」로 보입니다. [다시 읽기]를 누르세요.' : '');
}
function drawGraph() {
  const g = ent.graph; if (!g) return;
  if (kg.src !== g) kgBuild(g);
  kgApplyState();
  renderNodePanel();
}
// 항목을 고르거나(같은 항목을 다시 누르면 풀린다) 푼다. 고르면 화면이 고른 것과 이웃이 다 보이게 옮겨 가고, 풀면 고르기 전의 화면으로 돌아간다
function kgPick(id) {
  const cy = kg.cy; if (!cy) return;
  const was = ent.sel;
  ent.sel = id == null || ent.sel === id ? null : id;
  if (was == null && ent.sel != null) kg.back = { zoom: cy.zoom(), pan: { ...cy.pan() } };
  kgOpen(ent.sel);
  kgSideOpen(ent.sel != null || !!ent.group);
  kgApplyState(); renderNodePanel();
  if (ent.sel != null && kg.at) kgShow(kg.at.bounds, KG.ZOOM_PICK);
  else if (ent.sel == null && was != null && kg.back) { cy.stop(); if (kgStill()) cy.viewport(kg.back); else cy.animate(kg.back, { duration: 340, easing: 'ease-out-cubic' }); kg.back = null; }
}
// 묶음 하나를 크게 본다(key) 또는 전체로 돌아간다(null): 그 묶음만 밝게 하고 그 묶음이 캔버스에 차게 옮긴다. 오른쪽 칸의 묶음 접기와 지도의 묶음 이름이 함께 쓴다
function kgGroup(key) {
  const cy = kg.cy; if (!cy) return;
  ent.group = key || null;
  if (ent.sel != null) { kg.back = null; kgPick(null); } else { kgSideOpen(!!ent.group); kgApplyState(); renderNodePanel(); }
  if (ent.focus) return;      // 이상 패턴 경로를 보는 중이면 그 화면을 지킨다
  const own = ent.group ? cy.nodes().filter(n => !n.hasClass('gtitle') && !n.hasClass('rhead') && n.data('g') === ent.group && n.visible()) : null;
  if (own && own.length) kgShow(kgBoxOf(own), 2.2); else kgFit();
}
// 흐름 이름을 못 읽었을 때의 한 줄(화면 머리 아래) — 통계 글에 이어 붙이지 않는다
function ontoNote(text) { const n = $('#ontoNote'); n.textContent = text; n.hidden = !text; }

/* ---------------- 오른쪽 판(고른 것이 있을 때만): 묶음 · 종류 → 이름 → 출처 문서 → ID → 속성 → 이어진 항목(관계 이름별 조각) → 그 밖의 속성 ---------------- */
// 문서에서 뽑은 항목(매뉴얼 절 · 절차 단계 …)의 출처 문서 이름: 그 항목의 source_id(없으면 인용 위치의 source_id)와 같은 source_id 를 가진 지식 출처 항목의 이름.
// 그래프에 그 지식 출처가 없으면 ''(이름을 지어 붙이지 않는다 — 원래 값은 「그 밖의 속성」에 있다)
function sourceDocName(n) {
  const p = n.props || {};
  let sid = p.source_id;
  if (!sid && p.citation) { try { sid = (typeof p.citation === 'string' ? JSON.parse(p.citation) : p.citation).source_id; } catch (_) { sid = ''; } }
  if (!sid || n.label === 'KnowledgeSource') return '';
  for (const m of kg.raw.values()) if (m.label === 'KnowledgeSource' && m.props && m.props.source_id === sid) return nodeName(m);
  return '';
}
function renderNodePanel() {
  const box = $('#ontoNode');
  const g = ent.graph; if (!g || !kg.cy) return;
  const n = ent.sel != null ? kg.raw.get(ent.sel) : null;
  const sig = JSON.stringify([ent.graphAsset, ent.sel, ent.sel == null ? ent.group : '', g.nodes.length, g.edges.length, UI.namesVersion, ent.definitionNamesError]);
  if (box.dataset.sig === sig && (box.innerHTML || (!n && !ent.group))) return;      // 검색 · 확대처럼 고른 항목이 그대로인 동안에는 다시 그리지 않는다(읽던 자리 · 편 접기가 유지된다)
  box.dataset.sig = sig;
  const chip = (id, extra = '') => { const m = kg.raw.get(id); return m ? `<button type="button" class="chip" data-go="${esc(id)}" style="--c:${kgColor(m)}" title="${esc(LABEL_KO[m.label] || m.label)}"><i></i><span>${esc(nodeName(m))}</span>${extra}</button>` : ''; };
  if (!n) {
    // 항목을 고르지 않았을 때: 묶음을 골랐으면(지도의 묶음 이름을 누른다) 그 묶음의 항목 이름을 종류별로 보이고, 아무것도 고르지 않았으면 판을 닫는다 —
    // 묶음의 목록(이름 · 수)은 캔버스 아래 조각 한 곳에만 있고, 무엇을 누르면 되는지는 캔버스 아래 안내 한 줄이 말한다
    const byLabel = new Map();
    [...kg.home.keys()].forEach(id => { const n = kg.raw.get(id), l = n.label; if (n.inTable) return; (byLabel.get(l) || byLabel.set(l, []).get(l)).push(id); });
    const nameOf = id => kg.cy.getElementById(id).data('name');
    byLabel.forEach(ids => ids.sort((a, b) => kgCollator.compare(nameOf(a), nameOf(b)) || (a < b ? -1 : 1)));
    const gi = ONTO_GROUPS.findIndex(gr => gr.key === ent.group), gr = gi >= 0 ? ONTO_GROUPS[gi] : null;
    const labels = !gr ? [] : gr.other ? [...byLabel.keys()].filter(l => groupOf(l) === gi).sort() : gr.labels.filter(l => byLabel.has(l));
    if (!gr || !labels.length) { kgSide(''); return; }
    const total = labels.reduce((sum, l) => sum + byLabel.get(l).length, 0);
    kgSide(`<div class="node-head kg-group" data-group="${gr.key}"><h2><span class="gtag" style="--c:${gr.color}"><i></i>${esc(gr.title)}</span> <span class="num muted">${total}</span></h2>` +
      `<button type="button" class="btn" data-variant="ghost" data-size="sm" data-kg-group-close>묶음 닫기</button></div>` +
      labels.map(l => { const ids = byLabel.get(l);
        return `<section class="rel-group"><h4>${esc(LABEL_KO[l] || l)} <span class="num">${ids.length}</span></h4><div class="chips">${ids.slice(0, 12).map(id => chip(id)).join('')}` +
          (ids.length > 12 ? `<details class="rel-more"><summary class="chip">+${ids.length - 12}</summary><div class="chips">${ids.slice(12).map(id => chip(id)).join('')}</div></details>` : '') + `</div></section>`; }).join(''));
    box.querySelector('[data-kg-group-close]').addEventListener('click', () => kgGroup(null));
  } else {
    const group = ONTO_GROUPS[groupIx(n)], id = String(n.id), table = kg.of.tables.get(id);
    const lead = n.props?.description || '';                 // 한 줄 설명은 서버가 준 값이 있을 때만(화면이 지어 붙이지 않는다)
    const props = Object.entries(n.props || {}).filter(([k, v]) => !['id', 'name', 'description'].includes(k) && v !== '' && v != null);
    const named = props.filter(([k]) => PROP_KO[k]), other = props.filter(([k]) => !PROP_KO[k]);
    const value = (v, k) => { const text = typeof v === 'string' ? v : typeof v === 'boolean' ? (v ? '예' : '아니요') : Array.isArray(v) && v.every(x => typeof x !== 'object') ? v.join(', ') : typeof v === 'number' ? String(v) : JSON.stringify(v);
      if (k === 'citation') {      // 인용 위치: 원문의 몇 쪽 어느 문장인지(받은 값은 { page, quote, … } — JSON 덩어리를 그대로 내지 않는다)
        let c = v; if (typeof c === 'string') { try { c = JSON.parse(c); } catch (_) { c = null; } }
        if (c && typeof c === 'object' && c.quote) return `${c.page != null ? esc(c.page) + '쪽 · ' : ''}${esc(UI.quoteText(c.quote).slice(0, 160))}`;
      }
      if (PROP_EXPR.includes(k)) return `<span class="mono">${esc(text)}</span>`;
      // 태그: 화면 사전이 아는 설비 값이면 그 이름을 앞에 둔다. 모르는 태그(문서가 넣은 다른 설비 센서의 태그)는 밑줄을 띄어 쓴 글을 이름처럼 붙이지 않고 태그만 보인다
      if (k === 'tag') { const name = window.hydWords.fieldName(text.toLowerCase()); return name && name !== text.toLowerCase() && name !== text.toLowerCase().replace(/_/g, ' ') ? `${esc(name)} <span class="mono muted">${esc(text)}</span>` : `<span class="mono">${esc(text)}</span>`; }
      return text.length > 160 ? `<details class="kv-more"><summary>${esc(text.slice(0, 60))}…</summary><div>${esc(text)}</div></details>` : esc(text); };
    // 이어진 것을 관계 이름별로 묶는다. 관계 이름표(RELATION_KO)는 나가는 쪽에서 본 말이라(증상 → 고장 「나타내는 고장」) 들어오는 쪽에 그대로 붙이면 거꾸로 읽힌다 —
    // 나가는 관계는 관계 이름으로, 들어오는 관계는 상대의 종류(증상 · 원인 …)로 묶고 관계 이름은 작게 곁들인다
    // 묶인 표로 올린 선은 어느 열 때문인지 조각에 함께 적는다(규칙이 검사하는 것은 표가 아니라 그 표의 열이다)
    const rel = kgRelGroups(kg.of.edges, id), groups = [], cols = (type, o, out) => { const v = kg.of.via.get(out ? `${id}|${type}|${o}` : `${o}|${type}|${id}`) || [];
      return !v.length || (table && v.length === table.cols.length) ? '' : `<span class="num">${esc(v.length > 2 ? `열 ${v.length}개` : v.map(c => nodeName(kg.of.tables.get(kg.of.inTable.get(c)).cols.find(x => String(x.id) === c))).join(', '))}</span>`; };
    rel.out = rel.out.filter(([type]) => !(table && type === 'HAS_COLUMN'));      // 표의 열은 위의 목록에 따로 있다
    rel.out.forEach(([type, ids]) => groups.push({ dir: 'out', type, title: RELATION_KO[type] || type, note: '', ids }));
    const inn = new Map();
    rel.inn.forEach(([type, ids]) => ids.forEach(o => { const kind = LABEL_KO[kg.raw.get(o)?.label] || kg.raw.get(o)?.label || '이어진 항목', key = kind + '|' + type;
      (inn.get(key) || inn.set(key, { dir: 'in', type, title: kind, note: RELATION_KO[type] || type, ids: [] }).get(key)).ids.push(o); }));
    groups.push(...inn.values());
    const total = groups.reduce((sum, x) => sum + x.ids.length, 0);
    const relHtml = groups.map(x => `<section class="rel-group" data-dir="${x.dir}"><h4>${UI.icon(x.dir === 'out' ? 'arrow-right' : 'arrow-left')}${esc(x.title)} <span class="num">${x.ids.length}</span>${x.note ? `<span class="rel-note">${esc(x.note)}</span>` : ''}</h4>` +
      `<div class="chips">${x.ids.slice(0, 14).map(o => chip(o, cols(x.type, o, x.dir === 'out'))).join('')}${x.ids.length > 14 ? `<details class="rel-more"><summary class="chip">+${x.ids.length - 14}</summary><div class="chips">${x.ids.slice(14).map(o => chip(o, cols(x.type, o, x.dir === 'out'))).join('')}</div></details>` : ''}</div></section>`).join('');
    // 표의 열: 이름과 업무 DB의 열 이름 · 자료형. 누르면 그 열을 고른다
    const colRows = !table ? '' : `<div class="node-sec"><h3>표의 열<span class="num">${table.cols.length}</span></h3>${table.cols.length > KG.COLS ? `<p class="muted">지도에는 앞의 ${KG.COLS}개만 펼쳐집니다.</p>` : ''}<div class="rows">${table.cols.map(c =>
      `<button type="button" class="row" data-go="${esc(c.id)}"><span class="row-title">${esc(nodeName(c))}</span><span class="row-meta">${esc([c.props.column, c.props.sqlType].filter(Boolean).join(' · '))}</span></button>`).join('')}</div></div>`;
    // 머리: 종류 → 이름 → 출처 문서(문서에서 뽑은 항목만) → ID. ID 는 사람이 읽지 않는 기계 번호라(문서에서 뽑은 항목은 해시가 이어진 250자) 한 줄 조각(UI.id — 넘치면 말줄임,
    // 전체는 말풍선, 누르면 복사)으로 둔다. 이름으로 찾지 못할 때 ID 로 찾는 길(찾기 칸)은 그대로다
    const src = sourceDocName(n);
    kgSide(`<div class="node-head fade-in"><span class="gtag" style="--c:${group.color}"><i></i>${esc([...new Set([group.title, LABEL_KO[n.label] || n.label])].join(' · '))}</span><h2>${esc(nodeName(n))}</h2>` +
      (src ? `<p class="node-src">출처 문서 <b>${esc(src)}</b></p>` : '') + (table ? '' : `<p class="node-id">${UI.id(id, { label: 'ID' })}</p>`) +      // 묶은 표는 지식 그래프의 항목이 아니라 ID가 없다
      (lead ? `<p class="node-lead">${esc(UI.words(lead))}</p>` : '') + `</div>` +
      (named.length ? `<div class="node-sec"><dl class="kv">${named.map(([k, v]) => `<dt>${esc(PROP_KO[k])}</dt><dd>${value((PROP_VALUE_KO[k] || {})[v] || v, k)}</dd>`).join('')}</dl></div>` : '') + colRows +
      `<div class="node-sec"><h3>이어진 항목<span class="num">${total}</span></h3>${relHtml || '<p class="muted">이어진 항목이 없습니다.</p>'}</div>` +
      (other.length ? `<div class="node-sec node-fold">${UI.fold(`그 밖의 속성<span class="muted num">${other.length}</span>`, `<dl class="kv">${other.map(([k, v]) => `<dt class="mono">${esc(k)}</dt><dd>${value(v)}</dd>`).join('')}</dl>`)}</div>` : ''));
    box.scrollTop = 0;
  }
  box.querySelectorAll('[data-go]').forEach(a => a.addEventListener('click', () => { const id = a.dataset.go; if (ent.sel !== id) kgPick(id); }));
}
function initOntology() {
  const map = $('#ontoMap');
  // 캔버스 크기가 바뀌면 그림도 따라간다. 사람이 옮기거나 확대하지 않았고 고른 것이 없으면 전체가 보이게 다시 맞춘다
  new ResizeObserver(() => { const cy = kg.cy; if (!cy || !map.clientWidth) return; cy.resize(); if (!kg.moved && ent.sel == null && !ent.focus && !ent.group) kgFit(true); else kgLabelsSoon(); }).observe(map);
  // 키보드: 화살표로 옮기고 + · − 로 확대 · 축소, 0 은 화면에 맞춤, Esc 는 고른 것 풀기. 항목은 찾기 칸에서 이름을 치고 Enter 로 고르거나 오른쪽 칸의 조각으로 고른다
  map.addEventListener('keydown', ev => {
    const cy = kg.cy; if (!cy || ev.ctrlKey || ev.metaKey || ev.altKey) return;
    const move = { ArrowLeft: [48, 0], ArrowRight: [-48, 0], ArrowUp: [0, 48], ArrowDown: [0, -48] }[ev.key];
    if (move) { ev.preventDefault(); kg.moved = true; cy.panBy({ x: move[0], y: move[1] }); }
    else if (ev.key === '+' || ev.key === '=') { ev.preventDefault(); kgZoomBy(1.25); }
    else if (ev.key === '-') { ev.preventDefault(); kgZoomBy(1 / 1.25); }
    else if (ev.key === '0') { ev.preventDefault(); kgFit(); }
    else if (ev.key === 'Escape' && ent.sel != null) { ev.preventDefault(); kgPick(null); }
  });
  $('#ontoZoomOut').addEventListener('click', () => kgZoomBy(1 / 1.25));
  $('#ontoZoomIn').addEventListener('click', () => kgZoomBy(1.25));
  $('#ontoFit').addEventListener('click', () => kgFit());
  // 묶음 조각: 누르면 그 묶음을 끄고 켠다
  $('#ontoLayers').addEventListener('click', ev => {
    const b = ev.target.closest('[data-layer]'); if (!b) return;
    ent.hidden.has(b.dataset.layer) ? ent.hidden.delete(b.dataset.layer) : ent.hidden.add(b.dataset.layer);
    kgApplyState(); renderNodePanel();
  });
  $('#ontoAsset').addEventListener('change', () => loadGraph(true));
  $('#ontoNs').addEventListener('change', () => { ent.sel = null; loadGraph(true); });
  // 이상 패턴 경로: 그 패턴에서 증상 · 고장 유형 · 원인 · 조치 방법까지 가는 길만 밝게 하고 줄로 놓은 뒤, 그 길이 다 보이게 옮긴다. 「전체」로 돌리면 제자리로
  $('#ontoFocus').addEventListener('change', ev => {
    ent.focus = ev.target.value || null;
    if (ent.sel != null) kgPick(null); else { kgApplyState(); renderNodePanel(); }
    const cy = kg.cy; if (!cy) return;
    if (ent.focus && kg.at) kgShow(kg.at.bounds, 1.1); else if (!ent.focus) kgFit();
  });
  // 이름 찾기: 치는 대로 걸린 항목이 밝아지고(노란 테두리) 그것들이 보이게 옮긴다. Enter · [다음]은 걸린 항목을 차례로 고른다(Shift+Enter 는 앞 항목)
  const goMatch = step => {
    if (!kg.matches.length) return;
    const at = kg.matches.indexOf(ent.sel);
    kg.matchAt = at < 0 ? 0 : (at + step + kg.matches.length) % kg.matches.length;
    const id = kg.matches[kg.matchAt];
    if (ent.sel !== id) kgPick(id); else kgApplyState();
  };
  $('#ontoSearch').addEventListener('input', ev => {
    ent.search = ev.target.value; kg.matchAt = 0; drawGraph();
    const cy = kg.cy; if (!cy || ent.sel != null) return;
    const hits = cy.nodes('.hit');
    if (hits.length) kgShow(kgBoxOf(hits), 1.1); else if (!ent.search.trim() && !kg.moved) kgFit();
  });
  $('#ontoSearch').addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); goMatch(ev.shiftKey ? -1 : 1); } });
  $('#ontoNext').addEventListener('click', () => goMatch(1));
  $('#ontoReload').addEventListener('click', () => loadGraph(true));
  // 질의문 보기(캔버스 도구의 { } 단추로 여는 옆 판 #ontoTplSheet): AI가 이 지도를 읽는 질의문을 종류별로 보인다
  const tpl = $('#ontoTplSheet');
  $('#ontoTplOpen').addEventListener('click', () => { if (!tpl.open) tpl.showModal(); });
  tpl.addEventListener('click', ev => { if (ev.target === tpl || ev.target.closest('#ontoTplClose')) tpl.close(); });
  document.querySelectorAll('#ontoTpl button').forEach(b => b.addEventListener('click', async () => {
    document.querySelectorAll('#ontoTpl button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    try { const t = await getJ(API.agent + '/api/ontology/template/' + b.dataset.t); $('#ontoTplText').textContent = t.text; }
    catch (e) { $('#ontoTplText').textContent = UI.t('error.load') + ': ' + e.message; }
  }));
}

/* ================================================= action candidate cards (shared with hitl.js and instances.js) */
function signNum(v) { return (v > 0 ? '+' : '') + Number(v).toFixed(2); }
// FAN_SET=100 → "팬 100 %" (명칭표 "카드"): the action code and target stay in the evidence fold
const ACTION_KO = { FAN_SET: ['팬', ' %'], LOAD_SET: ['부하', ' %'], PUMP_SELECT: ['펌프', ''], WO_CREATE: [null, ''], PR_CREATE: ['구매 요청', ''] };
function actionLabel(a, option) {
  const spec = ACTION_KO[a.code];
  if (spec && spec[0] === null) return UI.t('workOrder');
  // 값이 id 면 이름으로 — 숫자 값(팬 % 등)은 그대로. 구매 요청의 공급사(sup:…)는 그래프 시드가 아니라 업무 DB 동기화로 생겨 이름 사전에 없다:
  // 그 카드가 정한 공급사의 견적 이름(resolvedSupplier.quote.name — 업무 DB ent.suppliers.name)으로
  const resolved = option && option.resolvedSupplier;
  const supplier = a.code === 'PR_CREATE' && resolved && resolved.id === a.value && resolved.quote && resolved.quote.name;
  const value = supplier || (a.value != null ? UI.idText(String(a.value)) : null);
  if (spec) return `${spec[0]}${value != null ? ' ' + value + spec[1] : ''}`;
  return `${a.name || a.code}${value != null ? ' ' + value : ''}`;
}
// 머리말 값: 예측이 고르는 근거가 아닌 안은 이 안의 업무 값(규칙은 approvalCard.js forecastDecides · ownValues 한 곳). 예측이 근거인 안의 유온은 아래 「조치 뒤 예측」 한 줄이
// 말한다 — 같은 값을 「예상 유온 86 ℃」와 「평형 유온 85.9 ℃」로 두 번 적지 않는다
// decision: 같은 판단 {options, facts} — 카드 한 장만으로는 "안마다 예측이 갈리는가"를 알 수 없다
function headValue(o, decision) {
  if (!decision || !Array.isArray(decision.options)) throw new Error('optionDetail: opt.decision({options, facts})이 필요합니다');
  if (hydApprove.forecastDecides(o, decision.options)) return '';
  const v = hydApprove.ownValues(o, decision);
  return v.length ? `이 안의 값 <b>${esc(v.join(' · '))}</b>` : '';
}
/* 조치 후보 하나의 근거(펼친 한 판) — 조치 후보 표(UI.optionsTable)의 한 줄을 자세히 볼 때 쓴다: 규칙 판단의 「후보별 근거」, 값 조정 미리 보기의 검토 결과, 처리 건 없이 남은 판단.
   옛 조치 카드(hopt)를 대신한다. 접기를 두지 않는다 — 이름–값 줄(dl.kv) 하나와 손익 표 하나다. 순위 · 점수 막대 · 종류 · 승인 역할은 표가 이미 말하므로 되풀이하지 않는다.
   opt = { rec(추천 안 id), chosen(고른 안 id), decision({options, facts} — 머리 값이 예측인지 업무 값인지 가른다) } */
function optionDetail(o, opt = {}) {
  const evaluation = UI.evaluationInfo(o, opt.decision);
  const A = window.hydApprove;
  const sp = o.scoreParts || {};
  const scoreLabels = { bsc: UI.t('score.bsc'), forecast: UI.t('score.forecast'), warn: UI.t('score.warn'), penalty: UI.t('score.penalty'), precedent: UI.t('score.precedent'), delivery: UI.t('score.delivery'), quality: UI.t('score.quality') };
  const ranking = o.rankingEvidence;
  const chips = [o.id === opt.rec ? UI.chipText(evaluation.state === 'analysis' ? '모의 1순위' : UI.t('chip.recommended'), 'accent') : '',
    o.id === opt.chosen ? UI.chipText(UI.t('chip.chosen'), 'success') : '', o.feasible ? '' : UI.chipText(UI.t('chip.excluded'), 'danger')].join('');
  const rule = (r, label = '') => `<span title="${esc((r.when || '') + (r.sources && r.sources.length ? ' · 근거 ' + r.sources.join(', ') : ''))}">${label ? esc(label) + ' — ' : ''}${esc(UI.ruleLabel(r))}</span>`;
  // 성과 지표 경로의 조건: 글로만 적힌 조건은 맞는지 계산하지 못한다 — 그 말은 경로마다가 아니라 맨 위에 한 번만 적는다
  const paths = o.tradeoffEvaluation || [], untold = [...new Set(paths.flatMap(p => (p.checks || []).map(c => c.error).filter(Boolean)))];
  const fc = o.forecastContext, fcVal = k => Number.isFinite(fc?.values?.[k]) ? hydWords.num(fc.values[k]) : '미확인';
  // 점수 줄: 0점인 항목은 하나하나 적지 않는다(「감점 0.00 · 과거 선택 0.00 · 품질 0.00 …」이 값 있는 항목을 가렸다)
  const parts = Object.entries(sp), scored = parts.filter(([, v]) => !Number.isFinite(v) || Math.abs(v) >= 0.005);
  const rows = [
    [UI.t('fold.violations'), A.excludedWhy(o, opt.decision).concat(o.feasible ? [] : A.crewShort(o) || []).map(esc).join('<br>')],
    ['', headValue(o, opt.decision)],
    [UI.t('card.baseSop'), o.reviewed_choice ? `${esc(o.reviewed_choice.reference_name || o.sopId)} · ${(o.reviewed_choice.reference_actions || []).map(a => esc(actionLabel(a, o))).join(' · ')}` : ''],
    [UI.t('skill.actions'), (o.actions || []).map(a => `${esc(actionLabel(a, o))}${a.targetName ? ` <span class="muted">→ ${esc(a.targetName)}</span>` : ''}`).join(' · ') || esc(UI.t('card.noAction'))],
    [UI.t('card.score'), scored.map(([key, value]) => `${esc(scoreLabels[key] || key)} <span class="num">${Number.isFinite(value) ? signNum(value) : '미확인'}</span>`).join(' · ') + (scored.length && scored.length < parts.length ? ' <span class="muted">· 나머지 항목 0</span>' : parts.length && !scored.length ? '모든 항목 0' : '')],
    ...A.effectRows(o).map(([k, xs]) => [k, xs.map(x => `<span>${esc(x.text)}${x.owner ? ` <span class="muted">${esc(x.owner)}</span>` : ''}</span>`).join(' · ')]),
    [UI.t('fold.penalty'), [...(o.penalties || []).map(v => rule(v, `${UI.t('card.penalty')} ${v.penalty}`)), ...(o.warnings || []).map(v => rule(v, UI.t('card.warn')))].join('<br>')],
    ['조치 뒤 예측', (o.forecast || []).map(f => `<span title="계산 방법: ${esc(f.method)}">${esc(f.name)} ${esc(hydWords.num(f.value))}${esc(UI.unitText(f.unit))}</span>`).join(' · ') +
      (fc ? fc.error ? `<p class="muted" data-tone="danger">${esc(fc.error)}</p>` : `<p class="muted">${esc(fc.horizon_s >= 60 ? Math.round(fc.horizon_s / 60) + "분" : fc.horizon_s + "초")} 뒤 유온 ${fcVal('ts1')} ℃ · 압력 ${fcVal('ps1')} bar · 진동 ${fcVal('vs1')} mm/s, 그 사이 가장 높은 유온 ${fcVal('ts1_peak')} ℃. 쿨러 상태와 주변 온도가 지금 그대로라고 보고 계산한 값이며, 조치한 뒤에 잰 값이 아닙니다.</p>` : '')],
    [UI.t('skill.rules'), (o.selectedBy || []).map(r => `${esc(UI.ruleText(r))}${(r.sources || []).length ? ` <span class="muted">(${esc(r.sources.join(', '))})</span>` : ''}`).join('<br>')],
    [UI.t('card.precedent'), o.precedent && o.precedent.n ? `${o.precedent.n}건 (${Math.round(o.precedent.share * 100)} %) <span class="muted">${esc(UI.t('card.precedentFixed'))}</span>${(o.precedent.reasons || []).length ? `<p class="muted">${o.precedent.reasons.map(esc).join(' / ')}</p>` : ''}` : ''],
    // 값을 바꾼 안의 절차는 바꾸기 전 문서의 것이다 — 팬 30 %로 바꾼 안의 절차에 「100 %로 올린다」가 보였다
    [o.reviewed_choice ? '문서의 절차 (값을 바꾸기 전)' : UI.t('card.steps'), (o.steps || []).length ? `<ol class="opt-steps">${o.steps.map(st => `<li>${esc(UI.idText(st.text))}${st.manual ? ` <span class="badge" data-variant="outline" title="${esc(st.manual.excerpt || '')}">${esc(st.manual.ref)}</span>` : ''}</li>`).join('')}</ol>` : ''],
    // 점수 계산 방법: 항목별 점수는 위 「점수」 줄이 말한다. 순위 규칙의 식(코드)은 읽는 글이 아니라 원문이므로 원문 판 하나로 접는다
    [UI.t('card.scoreHow'), ranking && Object.keys(ranking.policy?.components || {}).length ? (ranking.conditionMode ? `<p class="muted">${esc(ranking.conditionMode)}</p>` : '') +
      UI.raw(Object.entries(ranking.policy.components).map(([key, expr]) => `${scoreLabels[key] || key} = ${expr}`).join('\n'), { title: '순위 규칙의 식' }) : ''],
    [`${UI.t('kpi')} 경로`, (untold.length ? `<p class="muted">「${esc(CHECK_STATUS.UNKNOWN)}」: ${esc(untold.join(' · '))}.</p>` : '') + paths.map(p => { const conds = (p.checks || []).filter(c => c.description).map(c => window.hydWords.condition(c.description));
      return `<div data-path="${esc(p.measure || p.name)}"><b>${esc(CHECK_STATUS[p.status] || p.status)}</b> ${esc(p.name)} <span class="muted">강도 ${esc(p.weight)} · ${(p.nodes || []).map(n => esc(n === o.id ? '이 안' : UI.idText(UI.name(n)))).join(' → ')}${conds.length ? ` (${esc(conds.join(', '))})` : ''}</span></div>`; }).join('')],
    [UI.t('card.sop'), o.sopId ? `<span class="mono">${esc(o.sopId)}</span>` : ''],
  ].filter(([, v]) => v);
  const money = o.money && window.hydWhatif ? hydWhatif.moneyHtml(o.money) : '';
  return `<article class="opt-detail" data-opt="${esc(o.id)}"><header class="opt-detail-head"><span class="rank num">${o.feasible ? esc(o.rank ?? '–') : '–'}</span><b>${esc(UI.idText(o.name))}</b>${chips}</header>` +
    (o.description ? `<p class="muted">${esc(UI.idText(o.description))}</p>` : '') +
    `${UI.evaluationHtml(o, opt.decision)}${window.hydWords?.purchaseContextHtml(o, opt.decision) || ''}${window.hydWords?.maintenanceHtml(o, { told: true, asset: opt.decision?.asset }) || ''}` +
    `<dl class="kv">${rows.map(([n, v]) => n ? `<dt>${esc(n)}</dt><dd>${v}</dd>` : `<dt class="sr-only">핵심 값</dt><dd class="opt-key">${v}</dd>`).join('')}</dl>${money}</article>`;
}
// 조치 후보 여럿의 근거를 한 번에 하나씩: 위에 고르기 칸, 아래에 고른 후보의 근거(optionDetail). 후보가 하나면 고르기 칸을 두지 않는다
function optionDetails(opts, opt = {}) {
  if (!opts.length) return '';
  const first = opts.find(o => o.id === opt.rec) || opts[0];
  const pick = opts.length > 1 ? `<div role="group" class="field opt-pick"><label>조치 후보</label><select class="select" data-opt-pick>${opts.map(o => `<option value="${esc(o.id)}"${o === first ? ' selected' : ''}>${o.feasible ? esc(o.rank ?? '') + '순위 · ' : '제외 · '}${esc(UI.idText(o.name))}</option>`).join('')}</select></div>` : '';
  return `<div class="opt-details">${pick}${opts.map(o => `<div data-opt-body="${esc(o.id)}"${o === first ? '' : ' hidden'}>${optionDetail(o, opt)}</div>`).join('')}</div>`;
}
document.addEventListener('change', ev => {
  const sel = ev.target.closest && ev.target.closest('[data-opt-pick]'); if (!sel) return;
  sel.closest('.opt-details').querySelectorAll('[data-opt-body]').forEach(n => { n.hidden = n.dataset.optBody !== sel.value; });
});
function reviewMatches(review, decision, option, parameters, scope = {}) {
  const saved = review?.snapshot?.options?.[0]?.reviewed_choice?.parameters;
  return !!(review?.id && review?.snapshot?.id === decision && review?.snapshot?.options?.[0]?.id === option
    && review?.scope?.decision === decision && review?.scope?.option === option && saved
    && Object.entries(scope).every(([key, value]) => review.scope[key] === value)
    && Object.keys(saved).length === Object.keys(parameters).length
    && Object.entries(parameters).every(([key, value]) => saved[key] === value));
}
// shared "사건 / 선택 / 사유·담당" form pieces (UIUX_PLAN §1)
function rangeField(id, label, a, value) {
  return `<div class="field range"><label for="${id}">${esc(label)}</label><div class="range-row"><input type="range" id="${id}" min="${a.min ?? 0}" max="${a.max ?? 100}" value="${esc(value)}"><output for="${id}">${esc(value)} %</output></div></div>`;
}
window.hydCards = { optionDetail, optionDetails, reviewMatches, rangeField, actionLabel };

/* ================================================= 규칙 판단(판단 실험)
   짜임(디자인기준 5-2, 본: shadcn/ui playground): 왼쪽 조건 칸(index.html #decForm — 칸 이름 → 입력 칸 → 맨 아래 주 단추 → 그 아래 「지난 판단」 #decPast) → 오른쪽 결과(#decResult).
   결과는 결론 한 줄과 숫자 넷 → 조치 후보 비교(.opts) → 근거(원인 · 증거) → 원문 접기.
   판단 한 번은 1초 안에 끝난다 — 그동안은 결과 자리에 읽는 중 줄(스켈레톤)을 두고 단추가 「판단하는 중 · 걸린 시간」으로 바뀐다.
   지난 판단: 이 화면을 연 뒤에 한 모의 판단이 조건과 1순위와 함께 왼쪽 아래에 쌓인다(서버에 따로 남기지 않는다 — 모의 판단은 승인 · 실행으로 이어지지 않는 계산이다). 줄을 누르면 그 결과가 다시 열린다 */
const decEmpty = () => UI.empty('아직 모의 판단을 하지 않았습니다', '왼쪽에서 설비와 이상 패턴을 고르고 [모의 판단]을 누르면 1순위 조치와 그 근거가 여기에 나옵니다.');
const DEC_PAST_MAX = 8;
// 지난 판단 한 줄: 설비 · 이상 패턴(오른쪽 끝에 시각) / 가정한 조건 → 결론(1순위 · 보류 · 판단할 수 없음)
function decRemember(entry) {
  ent.past = [{ ...entry, n: (ent.pastN = (ent.pastN || 0) + 1) }, ...(ent.past || [])].slice(0, DEC_PAST_MAX);
  ent.pastSel = ent.past[0].n;
  renderDecPast();
}
function renderDecPast() {
  const host = $('#decPast'), list = ent.past || [];
  host.hidden = !list.length;
  host.innerHTML = list.length ? `<h3>지난 판단<span class="muted num">${list.length}</span></h3><div class="rows">${list.map(x =>
    `<button type="button" class="row" data-dec-past="${x.n}"${x.n === ent.pastSel ? ' aria-current="true"' : ''}><span class="row-title">${esc(x.asset)} · ${esc(x.pattern)}</span><span class="num">${esc(UI.time(x.at))}</span>` +
    `<span class="row-meta">${esc(x.assumed)} → ${esc(x.says)}</span></button>`).join('')}</div>` : '';
}
document.getElementById('decPast')?.addEventListener('click', e => {
  const b = e.target.closest('[data-dec-past]'), x = b && (ent.past || []).find(p => String(p.n) === b.dataset.decPast); if (!x || ent.busy) return;
  ent.pastSel = x.n; renderDecPast();
  if (x.result) { ent.result = x.result; ent.facts = x.facts; renderDecision(x); } else $('#decResult').innerHTML = x.html;
  UI.revealDetail($('#decResult'));
});
async function loadDecisionView() {
  const sel = $('#decPattern'), box = $('#decResult');
  if (!box.innerHTML) box.innerHTML = decEmpty();
  // 설비 목록은 서버가 준다(plant /api/state 의 units — 유압 설비 화면이 읽는 그 응답). 화면에 설비 이름을 적어 두지 않는다
  const assetSel = $('#decAsset');
  // 들어올 때 이미 둘 다 채워져 있었으면 읽을 것이 없다 — 단추만 다시 정한다. 설비 목록을 [다시 시도]로 이번에 채웠으면 아래로 가서 앞의 오류 판을
  // 거두고 단추를 정한다(전에는 채운 직후 빠져나가 「설비 목록을 읽지 못했습니다」 판이 남고 [모의 판단]이 꺼진 채였다 — 2026-11-24 적대 검토)
  if (sel.options.length && assetSel.options.length) {
    const keep = sel.value, list = await loadPatterns(true);
    if (list.length) { sel.innerHTML = UI.patternOptions(list, keep); if ([...sel.options].some(o => o.value === keep)) sel.value = keep; }      // 다시 읽지 못했으면 앞서 읽은 목록을 그대로 쓴다(누르면 서버가 말한다)
    decRunState(); return;
  }
  if (!assetSel.options.length) {
    try { const units = (state.plant && state.plant.units) || (await getJ(API.plant + '/api/state')).units || {}; Object.keys(units).forEach(a => assetSel.append(new Option(a, a))); ent.assetsError = Object.keys(units).length ? '' : '설비 상태 응답에 설비가 없습니다'; }
    catch (e) { ent.assetsError = e.message; }
  }
  const pats = sel.options.length ? [...sel.options] : await loadPatterns();
  if (!sel.options.length) { sel.innerHTML = UI.patternOptions(pats); sel.onchange = decRunState; }
  decRunState();
  if (!pats.length) box.innerHTML = UI.errorBlock(UI.t('dec.noPatterns'), ent.patternsError || '지식 그래프에 이상 패턴이 없습니다', { retry: true });
  else if (!assetSel.options.length) box.innerHTML = UI.errorBlock('설비 목록을 읽지 못했습니다', ent.assetsError, { retry: true });
  else if (box.querySelector('.alert')) box.innerHTML = decEmpty();      // 다시 읽어 됐으면 앞의 오류 판을 거둔다
  box.querySelector('[data-retry]')?.addEventListener('click', () => loadDecisionView());
}
// [모의 판단]을 누를 수 있는지는 이 한 곳이 정한다(단추는 index.html 에서 꺼진 채 시작한다): 설비와 이상 패턴이 서버 목록으로 채워져 골라져 있고,
// 고른 이상 패턴이 원인 진단 대상일 때만 켠다. 진단 대상이 아니면(서버 judgeable=false) 누르기 전에 그 까닭(서버 reason)을 칸 아래에 보인다.
// 2026-11-24 3회차 실습 04: 화면을 열자마자 누르면 이상 패턴 칸이 채워지기 전이라 빈 패턴으로 판단을 청했고, 「''의 원인 지식이 아직 없습니다」가 떴다
function decRunState() {
  const why = UI.patternWhy(ent.patterns, $('#decPattern').value), line = $('#decWhy');
  line.hidden = !why; line.textContent = why;
  $('#decRun').disabled = ent.busy || !$('#decAsset').value || !$('#decPattern').value || !!why;
}
async function runDecision() {
  if (ent.busy) return; ent.busy = true;
  ent.result = null; // A failed new request must not retain the previous successful judgment.
  const end = hydLive.busy($('#decRun'), '판단하는 중'), box = $('#decResult');
  const facts = {};
  if ($('#decMode').value) facts.plc_mode = $('#decMode').value;
  if ($('#decState').value) facts.plc_state = $('#decState').value;
  if ($('#decFan').value !== '') facts.fan100_hours = Number($('#decFan').value);
  if ($('#decStandby').value) facts.standby_ready = $('#decStandby').value === 'true';
  box.innerHTML = `<section class="panel"><div class="panel-head">${UI.loading()}</div></section>`;
  const asked = { at: new Date().toISOString(), asset: $('#decAsset').value, code: $('#decPattern').value, pattern: UI.patternName($('#decPattern').value), facts, assumed: decAssumed(facts).join(' · ') || '지금 값 그대로' };
  try { ent.result = await postJ(API.agent + '/api/agent/decide', { asset: asked.asset, pattern: asked.code, facts }); ent.facts = facts; const top = renderDecision(asked); decRemember({ ...asked, result: ent.result, says: top ? '1순위 ' + top : '추천 없음' }); }
  catch (e) {
    // 판단 엔진의 답은 세 갈래다. 보류(409 — 지금 관측 값으로 뒷받침되는 원인이 없어 판단하지 않음)는 정상 결과라 실패로 그리지 않는다.
    // 판단할 수 없는 이상 패턴(404 — 원인 지식이 없거나 고장 진단 대상이 아님)은 다시 눌러도 같으므로 [다시 시도]를 붙이지 않는다. 그 밖(연결 · 서버 오류)만 「판단 실패」다
    const held = e.status === 409 && e.detail && typeof e.detail === 'object';
    if (held && state.biz === undefined) await refreshBiz();      // 결함을 일으킬 수 있는 범위(서버의 fault — withheldPanel 의 안내)를 아직 읽지 않았으면 읽는다
    box.innerHTML = held ? withheldPanel(e.detail, asked, { assumed: decAssumed(facts) })
      : e.status === 404 ? UI.errorBlock('이 설비와 이상 패턴으로는 판단할 수 없습니다', e.message)
      : UI.errorBlock(UI.t('dec.failed'), e.message, { retry: true });
    if (held || e.status === 404) decRemember({ ...asked, html: box.innerHTML, says: held ? '판단 보류' : '판단할 수 없음' });      // 보류 · 판단할 수 없음도 결과다(연결 · 서버 오류는 남기지 않는다)
  }
  finally { ent.busy = false; end(); decRunState(); }
  box.querySelector('[data-retry]')?.addEventListener('click', runDecision);
}
// 원인 하나와 그 증거: 이름 한 줄(고장 유형 · 점수) 아래에 증거마다 「무엇을 쟀나 · 잰 값 · 기준 · 맞았는가」를 한 줄씩 — 판단 결과의 「근거」와 판단 보류 판이 함께 쓴다.
// 증거의 이름(조건의 이름)과 잰 값을 잇지 않고 갈라 보인다(plainWords.js evidence). 값을 읽지 못한 증거를 「맞지 않음」으로 보이지 않는다
const decCause = c => { const list = c.evidence || [];
  const row = e => { const x = window.hydWords.evidence(e);
    return `<tr><td>${esc(x.what)}</td><td class="num">${esc(x.value || '–')}</td><td class="num">${esc(x.limit || '–')}</td><td><span class="dec-ok" data-ok="${x.met == null ? 'unknown' : x.met}">${UI.icon(x.met == null ? 'circle-dashed' : x.met ? 'check' : 'x')}${esc(x.verdict)}</span></td></tr>`; };
  return `<div class="dec-cause"><p><b>${esc(UI.idText(c.name))}</b><span class="muted">${c.failureMode ? `고장 유형 ${esc(UI.idText(c.failureMode))} · ` : ''}${esc(UI.t('card.score'))} <span class="num">${esc(c.score)}</span></span></p>` +
    (list.length ? `<div class="table-container"><table class="table"><thead><tr><th>증거</th><th class="num">잰 값</th><th class="num">기준</th><th>판정</th></tr></thead><tbody>${list.map(row).join('')}</tbody></table></div>` : `<p class="muted">${esc(UI.t('inc.noEvidence'))}</p>`) + '</div>'; };
const decAssumed = facts => Object.entries(facts || {}).filter(([k]) => FACT_LABEL[k]).map(([k, v]) => `${UI.t(FACT_LABEL[k])} ${k === 'standby_ready' ? (v ? '쓸 수 있음' : '정비 중') : factValue(k, v)}`);      // 예비 펌프는 고르기 칸의 말 그대로
/* 판단 보류(409): 지금 값에서 원인을 정할 수 없어 판단하지 않은 것이다. 오류로 그리지 않고, 까닭 → 다음에 할 일 → 확인한 증거 차례로 보인다. 규칙 판단과 조건별 손익이 함께 쓴다.
   detail: 서버가 준 { reason, causes, evidence_status } · asked: { asset, code | pattern } · again: 다시 누를 단추를 이르는 말(조건별 손익) · assumed: 가정한 조건(규칙 판단) */
/* 서버가 준 알림 글(「생산 오더의 납기가 2시간 지났습니다. 그래서 …」)을 결과 곁의 한 판으로: 첫 문장이 제목, 나머지가 할 일. 조건별 손익(notice · beyond)과 규칙 판단(moneyNotice)이 함께 쓴다 */
function saidAlert(text, attrs = '') {
  const [, first, rest] = /^(.*?[.!?])\s+([\s\S]*)$/.exec(String(text)) || [, String(text), ''], stop = t => t.trim().replace(/([^.!?])$/, '$1.');
  return `<div class="alert" role="status"${attrs}>${UI.icon('triangle-alert')}<h2>${esc(UI.idText(first.replace(/\.$/, '')))}</h2>${rest ? `<section>${esc(UI.idText(stop(rest)))}</section>` : ''}</div>`;
}
function withheldPanel(detail, asked, { again = '', assumed = null } = {}) {
  const causes = detail.causes || [], code = asked && (asked.code || asked.pattern);
  // 보류의 까닭은 서버가 말한 것(어느 문서 진단 규칙이 지금 값에 맞지 않았는지 · 원인 지식이 없음 · 근거를 다 읽지 못함)을 그대로 보인다 — compare.js whyNot 과 같다.
  // 서버 글이 없을 때만 화면의 안내를 쓴다. 「이상을 일으킨 뒤 다시」는 원인 후보가 있고 그 증거를 모두 읽었는데도 보류했고, 그 설비 · 경보가 「유압 설비」 화면의
  // 결함 단추로 일으킬 수 있는 것(서버의 fault — scenario_buttons.fault_scope)일 때만 맞는 말이다. 다른 설비 · 다른 경보(학생 현장 포함)에는 붙이지 않는다(2026-11-24 검토)
  const why = UI.idText(String(detail.reason || (detail.evidence_status || {}).reason || '')).trim();
  const observed = causes.length > 0 && causes.every(c => (c.evidence || []).every(e => e.status !== 'UNKNOWN'));
  const fault = faultUnit(), injectable = !!fault && !!asked && fault.asset === asked.asset && fault.pattern === code;
  const next = observed && injectable;
  const then = again ? `이 이상을 일으킨 뒤 ${again}을 다시 누르면 조치 후보의 순위와 손익이 나옵니다.` : '이 이상을 일으킨 뒤 다시 판단하면 원인과 조치 순위가 나옵니다.';
  return `<section class="panel"><div class="panel-head"><div><div class="result-label">${UI.icon('sparkles')}결론 ${UI.chipText('판단 보류', 'warning')}</div>` +
    `<h2>${why ? '판단을 보류했습니다.' : '지금 값으로 뒷받침되는 원인이 없어 판단을 보류했습니다.'}</h2>${why ? `<p data-dec-why>${esc(why)}</p>` : ''}` +
    `<p>원인을 정하지 않았으므로 조치 후보도 비교하지 않았습니다.${next ? ` 「${esc(UI.t('nav.scenario'))}」에서 ${then}` : ''}</p>${next ? `<p class="dec-go">${UI.goLink('scenario', `${UI.t('nav.scenario')} 열기`)}</p>` : ''}</div></div>` +      // 화면 이름은 nav.scenario 한 곳
    (assumed ? `<div class="panel-sec"><p class="muted"><b>가정한 조건</b> ${assumed.length ? esc(assumed.join(' · ')) : '없음. 설비의 지금 값으로 판단했습니다.'}</p></div>` : '') +
    `<div class="panel-sec"><h3>확인한 증거<span class="muted">원인 후보 ${causes.length}개</span></h3>` +
      (causes.length ? causes.map(decCause).join('') : `<p class="muted">비교할 원인 후보가 없습니다.</p>`) + `</div></section>`;
}
// 서버 설명문에서 글자까지 같은 문장 · 구절이 되풀이되면 처음 것만 남긴다(같은 제외 사유가 후보마다 달려 한 문단에 세 번 나온다)
// 「'A' — 사유; 'B' — 사유; 'C' — 사유.」를 「'A', 'B', 'C' — 사유.」로 묶는다. 내용은 빼지 않는다
const dedupeText = text => {
  const out = [];
  for (const part of String(text || '').split('; ')) {
    const m = part.match(/^([\s\S]*'[^']*') — ([\s\S]*)$/), prev = out[out.length - 1];      // 주어는 따옴표로 끝난다('조치 이름' — 사유)
    if (m && prev && prev.reason && (m[2] === prev.reason || m[2].startsWith(prev.reason + '.'))) { prev.subjects.push(m[1]); prev.tail = m[2].slice(prev.reason.length); }
    else out.push(m ? { subjects: [m[1]], reason: m[2], tail: '' } : { text: part });
  }
  return out.map(o => o.text != null ? o.text : `${o.subjects.join(', ')} — ${o.reason}${o.tail}`).join('; ');
};
// 처리 건 없이 남은 옛 판단의 설명문: 받은 글 그대로 한 문단(문장 부호로 쪼개 결론을 만들지 않는다)
const summaryBlock = raw => raw ? `<p class="result-sub">${esc(UI.idText(raw))}</p>` : '';
// 판단에 쓴 값 한 칸: 문자열 코드는 화면 말, 참거짓은 예 · 아니요, 숫자는 단위와 함께(plainWords.js value). 묶음 값만 원문
const factValue = (key, v) => v !== null && typeof v === 'object' ? JSON.stringify(v) : window.hydWords.value(key, v);
const CHECK_STATUS = { TRUE: '적용', FALSE: '미적용', UNKNOWN: '미확인' };
const FACT_LABEL = { plc_mode: 'dec.mode', plc_state: 'dec.state', standby_ready: 'dec.standby', fan100_hours: 'dec.fan' };
/** 학생이 바꾼 판단 조건 가운데 이번 판단의 어떤 규칙 조건(when)에도 나오지 않는 것 */
function unusedFacts(facts, trace) {
  return Object.keys(facts || {}).filter(k => FACT_LABEL[k] && !(trace || []).some(t => String(t.when || '').includes(k)));
}
// 처리 과정 원문: 판단 서비스가 거친 단계가 한 줄씩(키트 .line — 이름 · 한 일 · 시각). 단계 이름은 화면 말로 적고, 서버가 남긴 설명과 출력 원문은 그 아래 접기에 둔다
const DEC_STEPS = { ontology: ['판단 규칙 읽기', '지식에서 이 판단의 결정표와 규칙을 읽습니다.'], facts: ['판단에 쓸 값 가져오기', '규칙이 검사할 값을 지식이 정한 출처(업무 시스템 · 센서)에서 가져옵니다.'],
  forecast: ['조치별 예측', '조치마다 설비 예측 모델로 조치 뒤 값을 계산합니다.'], candidates: ['조치 후보 고르기', '고장 유형과 설비 상태 규칙으로 후보를 고릅니다.'],
  compliance: ['규정 적합성 검사', '후보마다 규칙의 기준과 비교해 제외 · 감점 · 경고를 정합니다.'], tradeoffs: ['성과 득실과 선례', '조치마다 성과 지표에 주는 이득과 손실을 모읍니다. 지금 지식에 선례가 없어 선례 점수는 0입니다.'],
  rank: ['점수와 순위', '순위 규칙의 식으로 점수를 내고 순위를 정합니다.'] };
function decTrace(steps) {
  return `<div class="stream-log" style="max-height:none;padding:0">` + steps.map(s => {
    const [name, note] = DEC_STEPS[s.name] || UI.steps[s.name] || [s.name, s.note || ''];
    const ok = s.status === 'DONE';
    return `<div class="line" data-kind="${ok ? 'ok' : 'fail'}">${UI.icon(ok ? 'check' : 'x')}<span class="line-text"><b>${esc(name)}</b><span class="line-sub">${esc(ok ? note : UI.status(s.status) + (note ? ' · ' + note : ''))}</span></span><span class="line-time num">${esc(UI.time(s.t))}</span></div>` +
      UI.raw(s.output);
  }).join('') + '</div>';
}
// 결과(디자인기준 5-2): 결론 한 줄 + 숫자 넷 → 조치 후보 비교(.opts — 1순위와 진 안이 왜 졌는지) → 근거(판정 원인과 증거) → 접기(판단에 쓴 값 · 후보별 근거 · 점수 계산 · 적용한 규칙 · 처리 과정 원문)
function renderDecision(asked) {
  const d = ent.result; const box = $('#decResult');
  if (!d || !d.result) { box.innerHTML = UI.errorBlock(UI.status(d && d.status) || UI.t('dec.failed'), (d && d.error) || '판단 결과가 오지 않았습니다. 조건을 바꿔 다시 눌러 보세요.'); return; }
  const r = d.result, opts = r.options || [], causes = d.causes || [], c0 = causes[0], trace = r.trace || [];
  // 결론 문장은 판단 응답의 칸으로 짓는다(1순위 원인 causes[0] · 추천 recommended · 후보 options[]) — 서버 설명문을 문장 부호로 쪼개 읽지 않는다. 처리 건의 AI 단계 결론과 같은 꼴이다.
  // 설명문 전문은 「자세히 보기 › 원문」에 받은 그대로 둔다
  const text = UI.idText(r.explanation), josa = (w, pair) => window.hydWords.josa(w, pair);
  const top = opts.find(o => o.id === r.recommended) || null;
  const nb = t => String(t || '').replace(/(\d) %/g, '$1\u00a0%');      // 이름 속 「80 %」가 줄 끝에서 갈라지지 않게
  const topName = top ? nb(UI.idText(top.name)) : '', causeName = c0 ? UI.idText(c0.name) : '';
  // 판단 엔진은 증거를 일부만 충족해도 점수가 가장 높은 원인을 고른다 — 그때는 결론이 그 사실을 말한다(정상인 설비에서 「원인은 …」으로 읽히지 않게)
  const partial = c0 && (c0.evidence || []).some(e => e.passed !== true);
  const first = top && causeName ? (partial ? `증거 일부만 맞은 ${causeName}${josa(causeName, '을/를')} 원인으로 두고, 「${topName}」${josa(topName, '을/를')} 1순위로 계산했습니다.`
      : `원인은 ${causeName}${josa(causeName, '으로/로')} 보고, 「${topName}」${josa(topName, '을/를')} 1순위로 계산했습니다.`)
    : top ? `조치 후보 ${opts.length}개를 비교해 「${topName}」${josa(topName, '을/를')} 1순위로 계산했습니다.`
    : opts.length ? `추천할 조치가 없습니다. 조치 후보 ${opts.length}개가 모두 규정에서 제외됐습니다.` : '이 설비와 이상 패턴에 맞는 조치 후보가 지식에 없습니다.';
  const feasible = opts.filter(o => o.feasible), second = feasible.filter(o => !top || o.id !== top.id).sort((a, b) => (a.rank || 99) - (b.rank || 99))[0];
  const gap = top && second && Number.isFinite(top.score) && Number.isFinite(second.score) ? `<small class="fact-note">2순위보다 ${(top.score - second.score).toFixed(2)} 높음</small>` : '';
  const fact = (label, value) => `<div><dt>${esc(label)}</dt><dd>${value}</dd></div>`;
  // 판정 원인의 증거가 다 충족된 것이 아니면 그 수를 원인 이름 옆에 적는다 — 판단 엔진은 증거 일부만 충족해도 점수가 가장 높은 원인을 고른다(정상인 설비에서도 원인 이름이 나온다)
  const evidenceCount = c => { const ev = c.evidence || [], ok = ev.filter(e => e.passed === true).length; return ev.length && ok < ev.length ? `<small>증거 ${ev.length}개 가운데 ${ok}개만 맞음</small>` : ''; };

  // 머리: 결론(큰 글) · 무엇을 언제 판단했나 · 숫자 넷
  let html = `<section class="panel"><div class="panel-head"><div><div class="result-label">${UI.icon('sparkles')}결론${d.status === 'EVALUATED' ? '' : ' ' + UI.chip(d.status)}</div><h2>${esc(first)}</h2>` +
    `<p>${esc([d.asset, UI.idText((d.scenario || {}).name || ''), '모의 판단 ' + UI.dateTime(d.created)].filter(Boolean).join(' · '))}</p></div></div>` +
    `<dl class="turn-facts">${fact(UI.t('dec.causeTop') + ' 원인', c0 ? esc(UI.idText(c0.name)) + evidenceCount(c0) : '없음')}${fact('1순위 점수', top && Number.isFinite(top.score) ? `<span class="num">${Number(top.score).toFixed(2)}</span>${gap}` : '–')}` +
    `${fact(UI.t('dec.candidates'), `<span class="num">${feasible.length}</span><small>개 가능${opts.length - feasible.length ? ` · ${opts.length - feasible.length}개 제외` : ''}</small>`)}` +
    `${fact('발동한 규칙', `<span class="num">${trace.filter(t => t.fired).length}</span><small>/ ${trace.length}개</small>`)}</dl>`;
  // 2026-10-25 수업 점검: 바꾼 판단 조건을 읽는 규칙이 지금 지식에 없으면 결과가 그대로라 학생이 고장으로 오해했다(HM-8에는 보호 정지 규칙이 없다)
  const unused = unusedFacts(ent.facts, trace);
  // 무엇을 가정하고 낸 결론인지 결론 바로 아래에 적는다 — 조건을 바꿔 가며 비교할 때 지금 보는 결과가 어느 조건의 것인지 헷갈리지 않게
  const assumed = decAssumed(ent.facts);
  // 바로 앞 판단과 무엇이 달라졌는지 한 줄(같은 설비 · 같은 이상 패턴에서 조건만 바꿔 다시 판단했을 때) — 앞 결과를 학생 기억에 맡기지 않는다
  const prev = asked && asked.n ? null : ent.prevDecision, now = { key: `${d.asset}|${asked ? asked.code : $('#decPattern').value}`, top: top ? UI.idText(top.name) : '', assumed: assumed.join(' · ') || '지금 값 그대로' };      // 지난 판단을 다시 연 것(asked.n)은 비교하지 않는다
  const changed = prev && prev.key === now.key && prev.assumed !== now.assumed
    ? `<p class="muted" data-dec-change><b>앞 판단과 비교하면</b> ${prev.top === now.top ? `1순위는 그대로 ${esc(now.top || '없음')}입니다` : `1순위가 ${esc(prev.top || '없음')}에서 ${esc(now.top || '없음')}${window.hydWords.josa(now.top || '없음', '으로/로')} 바뀌었습니다`} <span class="muted">(앞 판단의 가정: ${esc(prev.assumed)})</span></p>` : '';
  if (!(asked && asked.n)) ent.prevDecision = now;
  // 서버 설명문의 나머지는 첫 화면에 줄글로 펼치지 않는다 — 결론 한 줄과 숫자 넷, 후보 비교 표가 먼저이고 설명문은 접기 안이다
  const notes = `<p class="muted"><b>가정한 조건</b> ${assumed.length ? esc(assumed.join(' · ')) : '없음. 설비의 지금 값으로 판단했습니다.'}</p>` + changed +
    (unused.length ? `<p class="muted" role="status">${esc(unused.map(k => UI.t(FACT_LABEL[k])).join(', '))}: 이 조건을 보는 규칙이 지금 지식에 없어 결과에 영향이 없습니다.</p>` : '') +
    (d.moneyError ? `<p class="muted" data-tone="danger" role="status">손익(원)을 계산하지 못했습니다: ${esc(d.moneyError)}</p>` : '') + (d.moneyNotice ? saidAlert(d.moneyNotice, ' data-dec-money') : '');
  if (notes) html += `<div class="panel-sec">${notes}</div>`;

  // 조치 후보 비교: 1순위 줄이 맨 위(제품색 면). 진 안은 둘째 줄에 까닭 — 제외된 안은 걸린 규칙, 남은 안은 감점 규칙과 1순위와의 점수 차
  const kind = o => { const acts = o.actions || [], buy = a => a.code === 'PR_CREATE';      // 구매 요청(PR_CREATE)을 정비 요청으로 부르지 않는다
    return [acts.some(a => a.kind === 'command') ? UI.t('chip.control') : '', acts.some(buy) ? ACTION_KO.PR_CREATE[0] : '', acts.some(a => a.kind !== 'command' && !buy(a)) ? UI.t('chip.workOrder') : ''].filter(Boolean).join(' · '); };
  const why = o => {
    if (!o.feasible) return `<small>${esc((o.violations || []).map(v => UI.ruleText(v)).join(' · ') || '제외한 규칙의 이름이 기록에 없습니다')}</small>`;
    if (top && o.id === top.id) return '';
    const parts = [];
    if ((o.penalties || []).length) parts.push('감점: ' + o.penalties.map(v => UI.ruleText(v)).join(' · '));
    if (top && Number.isFinite(o.score) && Number.isFinite(top.score)) parts.push(`1순위보다 ${(top.score - o.score).toFixed(2)}점 낮음`);
    return parts.length ? `<small>${esc(parts.join(' · '))}</small>` : '';
  };
  const ordered = opts.slice().sort((a, b) => (b.id === r.recommended) - (a.id === r.recommended) || (b.feasible ? 1 : 0) - (a.feasible ? 1 : 0) || (a.rank || 99) - (b.rank || 99));
  html += `<div class="panel-sec"><h3>${esc(UI.t('dec.candidates'))} 비교<span class="muted">${opts.length}개</span></h3>` + (opts.length
    ? UI.optionsTable(ordered.map(o => ({ rank: o.feasible ? o.rank : '–', name: nb(UI.idText(o.name)), code: o.sopId, kind: kind(o), noteHtml: why(o), pick: o.id === r.recommended, out: !o.feasible,
        score: Number.isFinite(o.score) ? o.score : null, scoreHtml: o.feasible ? null : esc(UI.t('chip.excluded')), role: (o.approver || {}).name || '–' }))) : UI.empty(UI.t('inc.noCandidates'), '이 설비와 이상 패턴에 맞는 조치 방법이 지식에 없습니다.', 'compact')) + '</div>';

  // 근거: 판정 원인 한 줄과 그 증거(충족 여부는 상태 뱃지와 글로), 다른 원인 후보는 접기
  if (c0) html += `<div class="panel-sec"><h3>근거<span class="muted">${esc(UI.t('dec.causeTop'))} 원인과 관측 값</span></h3>${decCause(c0)}` +
    (causes.length > 1 ? UI.fold(`${esc(UI.t('dec.causeMore'))}<span class="muted">${causes.length - 1}개</span>`, causes.slice(1).map(decCause).join('')) : '') + '</div>';

  // 원문 접기: 판단에 쓴 값 · 후보별 근거 카드 · 점수 계산 방법 · 적용한 규칙 · 처리 과정 원문과 판단 번호
  const prov = d.provenance || [];
  const tr = trace.slice().sort((a, b) => (b.fired ? 1 : 0) - (a.fired ? 1 : 0) || (b.skill ? 1 : 0) - (a.skill ? 1 : 0));      // 발동한 규칙이 위로
  const target = t => t.skill ? UI.idText((opts.find(o => o.id === t.skill) || {}).name || t.skill) : '';
  // 결론 · 숫자 · 후보 표 · 근거 아래에는 접기 하나(「자세히 보기」)만 둔다. 그 안은 밑줄 탭 넷: 판단에 쓴 값 · 후보별 근거 · 적용한 규칙 · 원문
  const firedN = tr.filter(t => t.fired).length;
  const panes = [
    ['inputs', UI.t('dec.inputs'), prov.length, prov.length
      ? `<div class="table-container"><table class="table"><thead><tr><th>${esc(UI.t('dec.col.input'))}</th><th>${esc(UI.t('dec.col.value'))}</th><th>${esc(UI.t('dec.col.source'))}</th><th>${esc(UI.t('dec.col.how'))}</th></tr></thead><tbody>` +
        prov.map(p => `<tr><td>${esc(window.hydWords.inputName(p))}</td><td>${p.error ? `<span class="muted" data-tone="danger">${esc(p.error)}</span>` : esc(factValue(p.variable, p.value))}</td><td>${esc((p.source && window.hydWords.system(p.source)) || p.sourceName || UI.who(p.source))}</td><td class="muted">${esc(p.how || '')}</td></tr>`).join('') + '</tbody></table></div>'
      : `<p class="muted">이 판단에는 입력 값의 출처가 기록돼 있지 않습니다.</p>`],
    ['options', '후보별 근거', opts.length, optionDetails(ordered, { rec: r.recommended, decision: { ...r, asset: d.asset, facts: d.facts, origin: d.origin } })],
    ['rules', UI.t('dec.rules'), `${firedN}/${tr.length}`,
      `<div class="table-container"><table class="table"><thead><tr><th>${esc(UI.t('dec.col.rule'))}</th><th>${esc(UI.t('dec.col.target'))}</th><th>${esc(UI.t('dec.col.result'))}</th></tr></thead><tbody>` +
      tr.map(t => `<tr><td title="${esc([t.rule, t.when].filter(Boolean).join(' — '))}">${esc(UI.ruleText(t))}<p class="muted">${esc(t.decision === 'dec:action-candidates' ? UI.t('dec.ruleSelect') : UI.t('dec.ruleCompliance'))}</p></td><td>${esc(target(t))}</td>` +
        `<td>${t.fired ? UI.chipText(UI.t('dec.fired'), 'accent') : (t.unknown && t.unknown.length ? `<span class="muted">${esc(UI.t('dec.noFact'))}: ${esc(t.unknown.map(k => window.hydWords.fieldName(k)).join(', '))}</span>` : `<span class="muted">${esc(UI.t('dec.notApplicable'))}</span>`)}</td></tr>`).join('') + '</tbody></table></div>'],
    ['raw', UI.t('raw'), null, `<dl class="kv"><dt>판단 번호</dt><dd>${UI.id(d.id)}</dd></dl>` + (text ? `<h4 class="dec-h">판단 서비스 설명 전문</h4><p class="result-sub">${esc(dedupeText(text))}</p>` : '') +
      (r.rankRule && r.rankRule.annotation ? `<h4 class="dec-h">${esc(UI.t('card.scoreHow'))}</h4><p class="muted">${esc(UI.ruleText(r.rankRule))}</p>` : '') + `<h4 class="dec-h">${esc(UI.t('dec.trace'))}</h4>` + decTrace(d.steps || []) + UI.evaluationRawHtml(r, d)],
  ];
  html += `<div class="panel-sec"><details class="fold dec-more"><summary>자세히 보기</summary><div class="fold-body">${UI.viewTabs(panes.map(([k, l, n]) => [k, l, n]), 'inputs', 'data-dec-pane', { label: '판단 자세히', small: true })}` +
    panes.map(([k, , , body], i) => `<div data-dec-body="${k}"${i ? ' hidden' : ''}>${body}</div>`).join('') + '</div></details></div>';
  const scope = UI.evaluationHtml(r, d, { raw: false });      // 평가 범위(계산만 한 결과인지 실행 조건 검사인지)는 서버 기록 그대로, 맨 아래 한 줄
  if (scope) html += `<div class="trial-foot">${scope}</div>`;
  box.innerHTML = html + '</section>';
  box.querySelector('.dec-more')?.addEventListener('click', e => { const b = e.target.closest('[data-dec-pane]'); if (!b) return;
    UI.markViewTab(b.closest('.view-tabs'), x => x === b);
    box.querySelectorAll('[data-dec-body]').forEach(p => { p.hidden = p.dataset.decBody !== b.dataset.decPane; }); });
  return top ? UI.idText(top.name) : '';
}

$('#decForm').addEventListener('submit', e => { e.preventDefault(); runDecision(); });

/* ================================================= 업무 시스템 기록(유압 설비)
   이 화면의 몫은 모의 업무 시스템의 표와 거래 전 · 후 값이다. AI 판단 · 조치 후보 · 승인 · 실행 결과는 처리 건 화면 한 곳에서 본다 — 여기에 그 사본(판단 목록 · 흐름 그림 · 조치 카드)을 두지 않는다.
   예외 하나: 처리 건 없이 제출된 판단. 지금 서버는 사건과 처리 건이 있는 판단만 받지만(process main.py 판단 접수), 옛 판에서 남은 것은 처리 건 화면에 나오지 않아
   이 화면이 유일한 길이다 — 그런 판단이 있을 때만 「처리 건 없이 제출된 판단」 절(#decOrphans)이 보인다. */
const orphan = d => !(d.origin || {}).incident;
async function refreshProcess() {
  if (state.tab !== 'process') return;
  try {
    const all = requireList(await getJ(API.process + '/api/decisions'), '판단 목록');
    ent.decisions = all.filter(orphan); ent.decisionsError = '';
    // 판단 → 그 판단이 속한 처리 건: 거래 줄의 「처리 건에서 보기」가 쓴다(거래는 판단 번호만 갖는다)
    ent.decCase = new Map(all.map(d => [d.id, (((d.origin || {}).process_scope) || {}).instance]).filter(([, inst]) => inst));
  } catch (e) { ent.decisionsError = e.message; }
  try { [ent.entState, ent.tx] = await Promise.all([getJ(API.ent + '/api/state'), getJ(API.ent + '/api/transactions')]); ent.entError = ''; } catch (e) { ent.entState = null; ent.tx = []; ent.entError = e.message; }
  if (!ent.decisions.some(d => d.id === ent.decSel)) { ent.decSel = ent.decisions.length ? ent.decisions[0].id : null; ent.decDetail = null; }
  const selected = ent.decSel;
  if (selected) {
    // 고른 판단을 못 읽으면 「판단을 선택하세요」(안 고른 것)로 보이지 않는다 — 사유를 두고 2.5초마다 다시 읽는다
    try { const detail = await getJ(API.process + '/api/decisions/' + selected); if (selected !== ent.decSel) return; ent.decDetail = detail; ent.decDetailError = ''; }
    catch (e) { if (selected !== ent.decSel) return; ent.decDetail = null; ent.decDetailError = e.message; }
  }
  renderProcess();
}
function renderProcess() {
  renderSystems();
  // 처리 건 없이 남은 판단이 있을 때만 그 절을 보인다. 판단 목록을 못 읽은 것은 거래 줄의 링크가 빠지는 일이라 그 표 위에서 말한다(renderSystems)
  $('#decOrphans').hidden = !ent.decisions.length;
  if ($('#decOrphans').hidden) return;
  const list = $('#decList');
  const sig = JSON.stringify([ent.decisions, ent.decSel, ent.decisionsError, ent.decShown, UI.namesVersion]);
  if (list.dataset.sig !== sig) {
    list.dataset.sig = sig;
    const focused = list.contains(document.activeElement) ? document.activeElement.dataset.itemId : null;
    const scroll = list.scrollTop;
    list.innerHTML = '';
    if (ent.decisionsError) list.innerHTML = UI.errorBlock(UI.t('proc.listError'), ent.decisionsError);      // 앞서 받은 목록이 남아 있을 때
    const paged = UI.page(ent.decisions, ent.decShown, d => d.id === ent.decSel);
    for (const d of paged.rows) {
      const it = el('button', 'row'); it.type = 'button';
      it.setAttribute('aria-current', String(d.id === ent.decSel));
      it.dataset.itemId = d.id;
      it.innerHTML = `<span class="row-ic">${UI.icon('scale')}</span><span class="row-title">${esc(UI.idText((d.scenario || {}).name || ''))}</span>${UI.chip(d.state)}` +
        `<span class="row-meta">${esc(d.asset || '')} · ${esc(UI.dateTime(d.created))}${(d.origin || {}).kind !== 'alert' ? ' · ' + esc(UI.t('proc.manual')) : ''}${d.override ? ' · ' + esc(UI.t('proc.override')) : ''}</span>`;
      it.addEventListener('click', async () => {
        if (ent.decSel === d.id && ent.decDetail) { UI.revealDetail($('#decDetail')); return; }
        ent.decSel = d.id; ent.decDetail = null; ent.form.msg = ''; ent.lastDetailSig = null;
        $('#decDetail').innerHTML = UI.empty(UI.t('loading'));
        await refreshProcess();
        if (ent.decSel === d.id) UI.revealDetail($('#decDetail'));
      });
      list.append(it);
    }
    if (paged.rest) { const more = el('div', '', UI.moreButton(paged.rest)); more.querySelector('button').addEventListener('click', () => { ent.decShown += UI.PAGE; list.dataset.sig = ''; renderProcess(); }); list.append(more); }
    if (focused) [...list.children].find(e => e.dataset.itemId === focused)?.focus({ preventScroll: true });
    list.scrollTop = scroll;
  }
  renderDecisionApproval();
}
function renderDecisionApproval() {
  const box = $('#decDetail'); const d = ent.decDetail;
  if (!d) { ent.lastDetailSig = null; box.innerHTML = ent.decSel && ent.decDetailError ? UI.errorBlock('고른 판단을 읽지 못했습니다', ent.decDetailError + ' — 잠시 뒤 다시 읽습니다') : UI.empty(UI.t('proc.select')); return; }
  // the 2.5 s refresh must not wipe what the approver is typing or selecting: redraw only when the decision changed
  const sig = d.id + '|' + d.state + '|' + (d.executions || []).length + '|' + (d.history || []).length + '|' + UI.namesVersion;
  if (sig === ent.lastDetailSig && box.querySelector('.bz-orphan-head')) return;
  ent.lastDetailSig = sig;
  const pending = d.state === 'PENDING_APPROVAL';
  const opts = d.options || [];
  const sc = d.scenario || {};
  // A141: 제출 시각 · id · 사건 정보(설비 · 고장 유형 · 원인)는 접기로. 화면에는 제목 · 상태 · 한 줄 요약 · 선택 카드 · 사유 · 승인 버튼만
  let html = `<header class="bz-orphan-head"><h2>${esc(UI.idText(sc.name || ''))} ${UI.chip(d.state)}</h2><p class="muted">${esc(d.asset || '')}${d.approvedBy ? ` · ${esc(UI.t('inc.approvedBy'))} ${esc(UI.who(d.approvedBy))}` : ''}</p></header>`;
  html += UI.evaluationHtml(d) + summaryBlock(d.explanation);
  html += UI.metaFold([[UI.t('dec.asset'), esc(d.asset || '')], ['고장 유형', esc(UI.idText(sc.failureMode || ''))], [UI.t('dec.cause'), esc(UI.idText(sc.cause || ''))], [UI.t('proc.submitted'), esc(UI.dateTime(d.created))], ['ID', `<span class="mono">${esc(d.id)}</span>`]], 'fold.case');
  // 판단은 처리 건의 승인 단계에서만 승인 · 반려한다(서버에 판단 단독 승인 길이 없다 — test_main.test_처리_건_밖의_옛_승인_경로는_없다).
  // 이 절에 오는 것은 처리 건 없이 남은 판단뿐이라, 승인을 기다리는 것이면 승인할 길이 없음을 그대로 알린다
  if (pending) {
    html += optionDetails(opts, { rec: d.recommended, chosen: d.chosen, decision: d }) +
      `<div class="alert" role="status">${UI.icon('info')}<h2>이 판단은 승인하거나 반려할 수 없습니다</h2><section>경보로 열린 처리 건 없이 제출된 판단입니다. 판단은 처리 건 안에서만 승인합니다. 결함 시뮬레이션으로 경보를 내어 처리 건을 열고 그 승인 단계에서 고르세요.</section></div>`;
  } else {
    html += `<h3 class="bz-orphan-sec">${esc(UI.t('decisions'))}</h3>` + optionDetails(opts, { rec: d.recommended, chosen: d.chosen, decision: d });
  }
  if ((d.executions || []).length) html += `<h3 class="bz-orphan-sec">${esc(UI.t('proc.executions'))}</h3><div class="bz-orphan-cards">` +
    d.executions.map(x => UI.card({ title: esc(UI.who(x.system) + (x.code ? ' · ' + actionLabel({ code: x.code }) : '')), chips: UI.chip(x.status), value: x.ref ? `<span class="kv mono">${esc(x.ref)}</span>` : '', sub: esc(x.detail || ''), cls: 'soft' })).join('') + '</div>';
  html += `<div class="dc-folds">` + UI.fold(`${esc(UI.t('proc.history'))} ${(d.history || []).length}`, '<div class="stream-log">' + (d.history || []).map(h => UI.eventRecord({ time: h.t, name: h.state, actor: h.by, detail: h.reason || '', raw: h })).join('') + '</div>') + '</div>';
  box.innerHTML = html;
}
// 업무 시스템이 적는 상태 글의 화면 이름. 업무 DB의 값은 그대로다(DB 함수가 이 글자로 상태를 비교한다) — 화면 전체가 UI.status 로 이 이름을 읽는다
const BIZ_ROWS = 50;      // 업무 시스템이 표마다 보내는 최근 행 수의 한도(enterprise-sim SNAPSHOT_ROWS). 이 수를 채웠으면 앞의 기록이 더 있을 수 있다
// 업무 시스템 보드: 업무 상태(/api/state — 생산 주문 · 정비 오더 · 구매 요청 · 입고)에 있는 표만 그린다.
// 품질 처분 · 전력 · 대체 출하는 쓰는 거래가 없어 업무 DB에서 지웠다(FE 070) — 없는 칸을 읽지 않는다
// 정비 시점의 화면 말: 「즉시」는 언제를 말하는지 알 수 없어(이 표를 보는 지금으로도 읽힌다) 요청한 때를 기준으로 말한다. 예정된 정비 시간의 이름 · 시각의 꼴은 UI.words 가 맞춘다
const whenText = t => (t === '즉시' ? '요청한 때 바로' : UI.words(t || ''));
function systemBoards(s) {
  const buys = s.erp.purchase_requests || [], got = s.erp.goods_receipts || [], from = p => (p && (p.supplierName || p.supplier_name)) || '–', ordered = g => buys.find(p => p.id === g.pr_id), due = h => Number(h) < 0 ? `${UI.hoursText(-h)} 지남` : UI.hoursText(h) || '–';
  return [
    ['생산 관리', s.mes.orders.map(o => ({ ...o, where: o.moved_from ? `${o.moved_from} → ${o.asset}` : o.asset, due: due(o.due_in_h) })), ['order_id', 'where', 'due'], ['생산 오더', '설비', '납기까지'], false],
    // 정비 요청 한 줄: 어느 설비에 · 무슨 일을 · 언제 · 지금 상태. 할 일(task)과 시기(window_label)는 업무 시스템에 적힌 글이다(화면 말로만 바꾼다) — 승인한 조치의 이름을 할 일 자리에 쓰지 않는다
    // (팬만 돌린 뒤 남는 정비 요청의 할 일은 「오일 쿨러 점검(팬 최대 운전 뒤)」인데 「팬 최대 운전」으로 보여, 정비로 팬을 돌린다는 말이 됐다)
    ['정비 관리', s.cmms.work_orders.map(w => ({ id: w.id, asset: w.asset, todo: UI.words(w.task) || '–', when: whenText(w.window_label) || '–', status: UI.status(w.status) })),
      ['id', 'asset', 'todo', 'when', 'status'], ['정비 요청 번호', '설비', '할 일', '정비 시점', '상태'], s.cmms.work_orders.length >= BIZ_ROWS],
    // 발주와 입고를 한 표에: 무엇을 몇 개 · 누구에게서 · 지금 상태(입고 줄의 상태는 검수 결과). 입고 기록에는 부품 번호와 발주 번호만 있다 — 품목 이름과 공급사는 그 발주의 것이다
    ['구매 · 재고 관리', [...buys.map(p => ({ id: p.id, what: '발주', part: p.part || p.part_no || '–', qty: p.qty, from: from(p), status: UI.status(p.status) })),
      ...got.map(g => ({ id: g.id, what: '입고', part: ordered(g)?.part || g.part_no || '–', qty: g.qty, from: from(ordered(g)), status: `검수 ${UI.status(g.inspection)}` }))],
      ['id', 'what', 'part', 'qty', 'from', 'status'], ['번호', '구분', '품목', '수량', '공급사', '상태'], buys.length >= BIZ_ROWS || got.length >= BIZ_ROWS],
  ];
}
/* 거래 기록(디자인기준 4-18 표): 한 줄 = 언제 · 무엇을(정비 요청 · 발주 · 입고 …) · 어느 설비에 · 어느 조치를 승인해 · 그 내용(할 일과 정비 시점 / 품목과 공급사 / 입고 수량과 검수) · 번호 … 오른쪽 끝에 그 처리 건으로 가는 링크.
   줄을 누르면 그 줄 아래에 업무 시스템 · 누가, 변경 전 · 후, 원문이 열린다. 서버가 이어 붙인 문장(detail)은 원문 안에만 있다.
   「정비 요청」은 용어 정본의 이름이다(지식 그래프의 조치 이름 「정비 오더 발행」 대신 — UIUX_PLAN 4절). 여섯 줄까지 보이고 나머지는 「n건 더 보기」 */
const TX_COLS = ['시각', '종류', '설비', '승인한 조치', '내용', '번호'];
const TX_SHOWN = 6, TX_ROWS = 300;      // 처음 보이는 줄 수 · 업무 시스템이 한 번에 보내는 거래의 한도
const txWhat = x => (x.skill === 'skill:schedule-maintenance' ? UI.t('workOrder') : UI.name(x.skill) || '거래') + (x.compensates ? ' 되돌림' : '');
// 거래가 남긴 것의 한 마디: 정비 요청은 할 일과 정비 시점(「일정 미정 — 정비 담당자가 정함」의 덧붙은 말은 줄을 펼치면 나온다), 발주는 품목 · 수량 · 공급사, 입고는 받은 수량과 검수 결과. 거래 뒤 기록(after)에 그 칸이 있을 때만 말한다(없으면 –)
function txNote(x) {
  const a = x.after || {}, todo = t => UI.words(t || '').replace(/\s*\(SOP-[A-Z0-9-]+\)/g, ''), when = t => whenText(t).split(' — ')[0];      // 절차 번호는 줄을 펼치면 나온다
  if (a.window_label) return [todo(a.task), when(a.window_label)].filter(Boolean).join(' · ');
  // 정기 정비는 거래 하나에 설비마다의 정비 요청이 묶여 있다(orders) — 무엇을 · 언제, 두 대를 묶었으면 어느 설비들인지(한 대면 「설비」 칸이 이미 말한다)
  const orders = Array.isArray(a.orders) ? a.orders.filter(o => o && o.asset) : [], uniq = list => [...new Set(list.filter(Boolean))].join(', ');
  if (orders.length) return [uniq(orders.map(o => todo(o.task))), uniq(orders.map(o => when(o.window_label))), orders.length > 1 ? orders.map(o => o.asset).join(' · ') : ''].filter(Boolean).join(' · ');
  if (a.inspection != null) return `${a.qty ?? '–'}개 입고${a.ordered_qty != null ? ` (발주 ${a.ordered_qty}개)` : ''} · 검수 ${UI.status(a.inspection)}`;
  const supplier = a.supplier_name || a.supplierName, late = Number(a.delay_d) - Number((x.before || {}).delay_d);
  if (x.before && late > 0) return `${a.part || a.part_no || ''} ${a.qty ?? '–'}개 · 납기 ${late}일 늦어짐`.trim();      // 공급사 납기 지연 통보: 발주 줄과 같은 말만 하면 무엇이 달라졌는지 모른다
  if (supplier) return `${a.part || a.part_no || ''} ${a.qty ?? '–'}개 · ${supplier}`.trim();
  return '–';
}
function txRecordHtml(x) {
  const cells = [`<time class="num" title="${esc(UI.dateTime(x.t))}">${esc(UI.dateTime(x.t))}</time>`, `<b>${esc(txWhat(x))}</b>`, esc(x.asset || '–'), esc((x.option && UI.names[x.option]) || '–'),
    esc(txNote(x)).replace(/\d+\. \d+\. \d\d:\d\d/g, '<span class="nowrap">$&</span>'), `<span class="mono">${esc(x.ref || x.id || '–')}</span>`];
  const inst = ent.decCase && ent.decCase.get(x.decision);      // 이 거래를 낳은 판단이 속한 처리 건(없으면 링크를 두지 않는다)
  return `<article class="event-record"><details class="tx"><summary>${cells.map((c, i) => `<span data-col="${esc(TX_COLS[i])}">${c}</span>`).join('')}` +
    `<span class="tx-go">${inst ? UI.goLink('instances', '처리 건에서 보기', `data-open-inst="${esc(inst)}"`) : ''}</span>${UI.icon('chevron-down')}</summary>` +
    `<div class="tx-body"><p class="muted">${esc(window.hydWords.system(x.system))} · ${esc(UI.who(x.by))}</p>${txDiff(x)}${UI.raw(x)}</div></details></article>`;
}
function renderSystems() {
  const box = $('#sysBoards'); const s = ent.entState;
  // 2.5초마다 불리지만 값이 같으면 다시 그리지 않는다 — 다시 그리면 펴 둔 「변경 전·후」 접기가 2.5초마다 닫힌다
  const sig = JSON.stringify([s, ent.tx, ent.entError, UI.namesVersion, ent.bzView, ent.txAll, [...(ent.bzAll || [])], ent.decisionsError, [...(ent.decCase || [])]]);
  if (box.dataset.sig === sig) return;
  box.dataset.sig = sig;
  if (!s) {
    $('#txList').innerHTML = ''; $('#bzTabs').innerHTML = '';
    document.querySelectorAll('#view-process [data-bz-pane]').forEach(p => { p.hidden = p.dataset.bzPane !== 'now'; });
    box.innerHTML = ent.entError ? UI.errorBlock(UI.t('proc.noEnt'), withStop(ent.entError) + ' 연결되면 저절로 다시 보입니다.') : '<div class="skeleton" style="height:180px"></div>'.repeat(2);
    return;
  }
  const boards = systemBoards(s);
  // 표 한 장 = 업무 시스템 하나. 숫자 칸은 오른쪽 맞춤, 여섯 줄까지 보이고 나머지는 몇 건인지 적는다
  const cell = v => `<td${typeof v === 'number' ? ' class="num"' : ''}>${esc(v ?? '–')}</td>`;
  const t = (sys, rows, cols, labels, capped) => { const all = ent.bzAll && ent.bzAll.has(sys), shown = all ? rows : rows.slice(0, 6); return rows.length ? '<div class="table-container" tabindex="0"><table class="table"><thead><tr>' + labels.map((x, i) => `<th${rows.every(r => typeof r[cols[i]] === 'number') ? ' class="num"' : ''}>${esc(x)}</th>`).join('') + '</tr></thead><tbody>' +
    shown.map(r => '<tr>' + cols.map(c => cell(r[c])).join('') + '</tr>').join('') + '</tbody></table></div>' + UI.moreButton(rows.length - shown.length, `data-bz-more="${esc(sys)}"`, { unit: '건' }) + (capped && (all || rows.length <= 6) ? `<p class="bz-note">업무 시스템이 보내는 최근 ${BIZ_ROWS}건까지입니다.</p>` : '') : `<p class="bz-none">아직 기록이 없습니다.</p>`; };
  box.innerHTML = boards.map(([sys, rows, cols, labels, capped]) => `<section class="bz-board"><div class="sec-head"><h2>${esc(sys)}</h2><span class="muted num">${rows.length}${capped ? '+' : ''}건</span></div>${t(sys, rows, cols, labels, capped)}</section>`).join('');
  // 보기 둘(머리 아래 첫 줄의 보기 탭 — 4-6): 거래 기록(조치가 남긴 것) · 지금 기록(업무 시스템에 지금 있는 것 — 원래 있던 것 포함). 건수는 탭 이름 뒤 한 곳에만 있다
  const view = ent.bzView === 'now' ? 'now' : 'tx';
  $('#bzTabs').innerHTML = UI.viewTabs([['tx', '거래 기록', `${ent.tx.length}${ent.tx.length >= TX_ROWS ? '+' : ''}`], ['now', '지금 기록', `${boards.reduce((n, [, rows]) => n + rows.length, 0)}${boards.some(x => x[4]) ? '+' : ''}`]], view, 'data-bz-view', { label: '업무 시스템 기록 보기' });
  document.querySelectorAll('#view-process [data-bz-pane]').forEach(p => { p.hidden = p.dataset.bzPane !== view; });
  // 여섯 줄을 보이고 나머지는 「n건 더 보기」. 업무 시스템은 최근 거래를 300건까지 보낸다
  const all = ent.tx, shown = ent.txAll ? all : all.slice(0, TX_SHOWN);
  const openIds = new Set([...document.querySelectorAll('#txList details.tx[open]')].map(d => d.dataset.tx));
  const lost = ent.decisionsError ? `<p class="muted bz-note" data-tone="danger" role="status">판단 목록을 읽지 못해 「처리 건에서 보기」 링크가 빠져 있을 수 있습니다: ${esc(ent.decisionsError)}</p>` : '';
  $('#txList').innerHTML = lost + (shown.length ? `<div class="tx-head" aria-hidden="true">${TX_COLS.map(c => `<span>${esc(c)}</span>`).join('')}</div>` + shown.map(txRecordHtml).join('') + UI.moreButton(all.length - shown.length, 'data-tx-more', { unit: '건' }) + (ent.txAll && all.length >= TX_ROWS ? `<p class="bz-note">업무 시스템이 보내는 최근 ${TX_ROWS}건까지입니다.</p>` : '')
    : UI.empty({ title: '아직 거래가 없습니다', sub: '처리 건에서 조치를 승인하면 정비 요청이나 발주가 여기에 남습니다.', action: { label: '처리 건 열기', tab: 'instances' } }));
  $('#txList').querySelectorAll('details.tx').forEach((d, i) => { d.dataset.tx = shown[i].id || shown[i].ref || String(i); if (openIds.has(d.dataset.tx)) d.open = true; });
}
document.getElementById('view-process').addEventListener('click', e => {
  const v = e.target.closest('[data-bz-view]'); if (v) { ent.bzView = v.dataset.bzView; renderSystems(); return; }
  if (e.target.closest('[data-tx-more]')) { ent.txAll = true; renderSystems(); return; }
  const m = e.target.closest('[data-bz-more]'); if (m) { (ent.bzAll = ent.bzAll || new Set()).add(m.dataset.bzMore); renderSystems(); }
});
// 거래가 바꾼 행의 변경 전 · 후 — 바뀐 항목만. 기록이 없는 거래(before/after 둘 다 없음)는 표도 없다.
// 칸 이름은 화면 사전(hydWords.fieldName)의 말이고, 사전에 없는 업무 DB 칸(구매 요청 · 입고 · 정비 요청 표의 열)은 아래 표의 말이다. 값도 화면 말로(조치 방법 이름 · 사람 · 비율)
const TX_FIELD = { id: '번호', qty: '수량', part: '품목', part_no: '품번', amount: '금액 (만 원)', unit_price: '단가 (만 원)', status: '상태', supplier: '공급사 ID', supplier_name: '공급사', option_id: '조치 방법',
  decision_id: '판단 번호', created_at: '등록 시각', expected_at: '입고 예정', received_at: '입고 시각', cancelled_at: '취소 시각', completed_at: '완료 시각', requested_by: '요청한 사람', receipt_basis: '입고 근거', basis: '근거',
  lot: '로트', pr_id: '발주 번호', fail_rate: '견적 불량률', inspection: '검수', ordered_qty: '발주 수량', rejected_qty: '불합격 수량', task: '할 일', sop: '절차 번호', counted_qty: '기준 시각의 남은 수량', counted_at: '남은 수량을 센 시각', pm_read_at: '운전시간을 읽은 시각', window_id: '정비 시간 ID', window_label: '정비 시점', window_starts_at: '정비 시작 시각',
  scope_group: '함께 등록한 요청', package: '정비 내용', plan: '정비 계획', maintenance_plan: '정비 계획', orders: '등록한 정비 요청' };
// 보이는 차례: 무엇을(번호 · 상태 · 설비 · 품목) → 얼마에 · 누구에게 → 언제 → 그 밖의 것. 업무 DB의 열 차례는 사람이 읽는 차례가 아니다
const TX_ORDER = ['id', 'status', 'asset', 'option_id', 'task', 'sop', 'part', 'part_no', 'qty', 'ordered_qty', 'rejected_qty', 'fail_rate', 'inspection', 'lot', 'supplier_name', 'unit_price', 'amount', 'window_label', 'window_starts_at', 'expected_at', 'received_at', 'created_at', 'completed_at', 'cancelled_at', 'requested_by', 'pr_id', 'decision_id'];
const txRank = k => { const i = TX_ORDER.indexOf(k); return i < 0 ? TX_ORDER.length : i; };
const txField = k => { const w = window.hydWords.fieldName(k); return w !== String(k).replace(/_/g, ' ') ? w : TX_FIELD[k] || w; };
function txDiff(x) {
  const b = x.before || null, a = x.after || null;
  if (!b && !a) return '';
  // 이름이 함께 온 공급사의 ID(sup:…)는 보이지 않는다. 묶음 값은 사람이 읽을 것만(등록한 요청의 설비와 번호) 적고 나머지는 아래 원문에 있다
  const named = [b, a].some(r => r && r.supplier_name), skip = k => named && (k === 'supplier' || k === 'supplierName');
  const list = v => Array.isArray(v) && v.length && v.every(x => x && typeof x === 'object' && x.asset && x.ref) ? v.map(x => `${x.asset} ${x.ref}`).join(', ') : '아래 원문에 있습니다';
  const show = (v, k) => v == null || v === '' ? '–' : k === 'option_id' ? UI.names[v] || String(v) : k === 'requested_by' ? UI.who(v) : k === 'fail_rate' && typeof v === 'number' ? `${Math.round(v * 100)} %`
    : k === 'status' || k === 'inspection' ? UI.status(v) : k === 'window_label' ? whenText(v) : k === 'task' ? UI.words(v) : typeof v === 'boolean' ? UI.t(v ? 'yes' : 'no') : typeof v === 'number' ? v.toLocaleString('ko-KR') + (/\(/.test(txField(k)) ? '' : /(^|_)qty$/.test(k) ? '개' : UI.unitText(window.hydWords.unit(k))) : typeof v === 'object' ? list(v) : /^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(String(v)) ? UI.dateTime(v) : String(v);
  // 새로 만든 기록은 변경 전 값이 없다 — 「–」로 찬 칸을 세우지 않고 이름과 값만 보인다. 입고도 발주를 고친 것이 아니라 새로 생긴 기록이다(번호가 다르고, 서버는 받은 발주를 before 에 싣는다). 두 기록을
  // 변경 전 · 후로 견주면 스물한 줄 가운데 열네 줄이 빈칸이고 공급사 · 금액이 지워진 것처럼 읽혔다(2026-12-24 11회차 실습). 무엇을 누구에게서 받았는지(품목 · 공급사)만 그 발주에서 가져온다
  const from = b && a && b.id && a.id && b.id !== a.id ? b : null;
  if (a && (!b || from)) {
    const made = { ...(from ? { part: from.part, supplier_name: from.supplier_name } : {}), ...a }, keys = Object.keys(made).filter(k => made[k] != null && !skip(k)).sort((x, y) => txRank(x) - txRank(y));
    return `<p class="muted">${from ? `발주 ${esc(from.id)}의 물건을 받아 새로 만든 기록입니다.` : '새로 만든 기록이라 변경 전 값이 없습니다.'}</p><div class="table-container"><table class="table tx-new"><thead><tr><th>${esc(UI.t('tx.col.field'))}</th><th>값</th></tr></thead><tbody>` +
      keys.map(k => `<tr><td title="${esc(k)}">${esc(txField(k))}</td><td>${esc(show(made[k], k))}</td></tr>`).join('') + '</tbody></table></div>';
  }
  const keys = [...new Set([...Object.keys(b || {}), ...Object.keys(a || {})])].filter(k => JSON.stringify((b || {})[k] ?? null) !== JSON.stringify((a || {})[k] ?? null) && !skip(k)).sort((x, y) => txRank(x) - txRank(y));
  return !keys.length ? `<p class="muted">${esc(UI.t('tx.noDiff'))}</p>`
    : `<div class="table-container"><table class="table"><thead><tr><th>${esc(UI.t('tx.col.field'))}</th><th>${esc(UI.t('tx.col.before'))}</th><th>${esc(UI.t('tx.col.after'))}</th></tr></thead><tbody>` +
      keys.map(k => `<tr><td title="${esc(k)}">${esc(txField(k))}</td><td>${esc(show((b || {})[k], k))}</td><td>${esc(show((a || {})[k], k))}</td></tr>`).join('') + '</tbody></table></div>';
}

initOntology();
setInterval(() => { if (state.tab === 'process') refreshProcess(); }, 2500);
// kgMarks · kgEdgeMarks · kgRelGroups · kgGather · kgMakeRoom · kgPath · kgPathLay: 지식 지도의 상태 판정과 이웃을 모으고 비켜 주는 자리(DOM 없이 도는 부분 — 시험이 그대로 부른다). kg: 지금 그린 지도(kg.cy = Cytoscape)
window.hydEnt = { ent, withheldPanel, saidAlert, systemBoards, runDecision, loadGraph, refreshProcess, loadDecisionView, renderDecision, kgMarks, kgEdgeMarks, kgRelGroups, kgGather, kgMakeRoom, kgPath, kgPathLay, kgPlaceLabels, kgFold, KG, kg, RELATION_KO };
