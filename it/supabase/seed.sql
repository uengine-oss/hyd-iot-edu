-- 교육용 가상 데이터. 회사 · 고객 · 금액은 모두 예시. 금액 만원, 시간 h.
-- `supabase start` / `supabase db reset` 이 마이그레이션 뒤에 실행한다(새 DB 에서만 — 이미 만든 DB 에는 다시 넣지 않는다). 멱등.
-- 수업 시작값이 있는 곳은 두 갈래다:
--   이 파일 — 설비 · 생산 오더 · 판매 계약 · 완제품 재고 · 정비 기준 · 품질 기준 · 공급사 원장(쿨러 코어 견적) · 전력 · 테넌트 · 사람 ·
--             에이전트 · 폼 · 업무분장 · 스킬.
--   마이그레이션 — 예비품 재고(045 → 047 · 057 · 062) · 부품별 견적(045) · 정기 정비 계수기 · 설정(045 → 047) · 예정된 정비 시간 규칙(045) ·
--             CMMS 표준 작업(037 → 069 · 070). 표를 만들 때 함께 넣은 값이라 이미 쓰던 DB 도 같은 값을 갖는다.
-- 시작값을 바꿀 때: 이 파일의 값이면 여기와 「옛 값일 때만 바꾸는」 새 데이터 마이그레이션(이미 만든 DB 용)을 함께, 마이그레이션의 값이면
-- 새 마이그레이션 하나로. 마이그레이션이 모든 DB 에 넣는 행은 여기에 다시 적지 않는다.

insert into ent.assets (code, name, line) values
  ('HYD-01', '유압 파워팩 1호기', '창원 1공장 A라인'),
  ('HYD-02', '유압 파워팩 2호기', '창원 1공장 A라인'),
  ('HYD-03', '유압 파워팩 3호기', '창원 1공장 B라인')
on conflict (code) do update set name = excluded.name, line = excluded.line;

-- 시각 열(due_at 등)은 아래 ent.reanchor_scenario_times()가 '지금' 기준 시나리오 값(납기 6 h 등)으로 맞춘다 (A086).
-- 잔량은 기준 시각에 센 값(counted_qty)만 넣는다 — 지금 잔량은 뷰 ent.production_orders 가 그 뒤 만든 만큼 빼서 낸다.
insert into ent.production_order_base (order_id, asset, item, customer, due_at, counted_qty, rate_per_h, hour_value, alt_asset, alt_free_at, alt_rate_per_h, changeover_h) values
  ('MO-0930-0412', 'HYD-01', 'FG-AUTO-7 (유압 브래킷)', '가나자동차 (OEM, 교육용 가상)', now(), 1500, 300, 50, 'HYD-02', now(), 270, 1),
  ('MO-0930-0415', 'HYD-02', 'FG-IND-3 (산업용 매니폴드)', '다라산업 (일반, 교육용 가상)', now(), 800, 250, 40, 'HYD-03', now(), 240, 1),
  ('MO-0930-0419', 'HYD-03', 'FG-AUTO-9 (실린더 블록)', '가나자동차 (OEM, 교육용 가상)', now(), 600, 300, 50, 'HYD-01', now(), 280, 1)
on conflict (order_id) do update set asset = excluded.asset, counted_qty = excluded.counted_qty, moved_from = null;

insert into ent.sales_contracts (sales_order, asset, order_id, customer, customer_tier, penalty_per_h, failure_cost, claim_cost) values
  ('SO-2609-118', 'HYD-01', 'MO-0930-0412', '가나자동차 (OEM, 교육용 가상)', 'OEM', 120, 900, 300),
  ('SO-2609-131', 'HYD-02', 'MO-0930-0415', '다라산업 (일반, 교육용 가상)', '일반', 20, 500, 80),
  ('SO-2609-140', 'HYD-03', 'MO-0930-0419', '가나자동차 (OEM, 교육용 가상)', 'OEM', 120, 900, 300)
on conflict (sales_order) do nothing;

insert into ent.fg_inventory (asset, fg_item, fg_stock, ship_at) values
  ('HYD-01', 'FG-AUTO-7', 900, now()), ('HYD-02', 'FG-IND-3', 100, now()), ('HYD-03', 'FG-AUTO-9', 200, now())
on conflict (asset) do update set fg_stock = excluded.fg_stock;

insert into ent.maintenance_profiles (asset, clean_h, clean_cost, oil_risk_per_h, mtbf_h, standby_ready) values
  ('HYD-01', 3, 40, 5, 1400, true), ('HYD-02', 3, 40, 5, 2600, true), ('HYD-03', 3, 40, 5, 3100, true)
on conflict (asset) do nothing;

delete from ent.maintenance_history;
-- 마지막 세척·60일 세척 횟수는 이 이력에서 계산한다(cmms_history). 수행 일시는 reanchor_scenario_times()가 맞춘다.
insert into ent.maintenance_history (asset, wo, task, performed_at) values
  ('HYD-01', 'WO-HIST-01-1', '쿨러 핀 세척', now()), ('HYD-01', 'WO-HIST-01-2', '쿨러 핀 세척', now()), ('HYD-01', 'WO-HIST-01-3', '쿨러 핀 세척', now()),
  ('HYD-02', 'WO-HIST-02-1', '쿨러 핀 세척', now()), ('HYD-03', 'WO-HIST-03-P', '쿨러 핀 세척', now());

insert into ent.quality_profiles (asset, hot_min, auto_lot, auto_qty, gen_lot, gen_qty, inspect_h, inspect_cost, sample_cost, gen_defect_p, gen_claim, auto_defect_p, auto_claim) values
  ('HYD-01', 12, 'L-0930-A17', 800, 'L-0930-G05', 600, 4, 60, 10, 0.03, 400, 0.05, 3000),
  ('HYD-02', 0, '-', 0, 'L-0930-G09', 500, 3, 40, 8, 0.01, 200, 0.0, 0),
  ('HYD-03', 5, 'L-0930-A21', 400, '-', 0, 3, 35, 0, 0.0, 0, 0.04, 3000)
on conflict (asset) do nothing;

insert into ent.parts (part_no, name, std_price) values ('P-CLR-CORE', '쿨러 코어', 250) on conflict (part_no) do nothing;
insert into ent.suppliers (id, key, name, part_no, price, fail_rate, lead_d, avl, oem, quality_score) values
  ('sup:a', 'a', 'A정밀 (저가)', 'P-CLR-CORE', 180, 0.12, 3, true, false, 0.78),
  ('sup:b', 'b', 'B-OEM (순정)', 'P-CLR-CORE', 260, 0.02, 5, true, true, 0.97),
  ('sup:c', 'c', 'C트레이딩 (최저가)', 'P-CLR-CORE', 120, 0.20, 2, false, false, 0.61)
on conflict (id) do nothing;

insert into ent.energy_demand (site, contract_kw, demand_kw, fan_boost_kw, basic_rate, peak_h, peak_window, outdoor_c, energy_rate) values
  ('창원 1공장 (교육용 가상)', 450, 438, 6, 0.8, 3, '14:00-17:00', 35, 0.015)
on conflict (site) do nothing;

-- ============================================================================
-- 프로세스 엔진 시드 (public) — 테넌트 MCP · 사람과 에이전트 · 폼 계약. ProcessGPT 는 화면에서 등록하는 것들이다.
-- 수업 MCP 서버 다섯은 모두 HTTP 다. neo4j 조회 도구는 dmn-mcp 컨테이너가 같은 프로세스에서 /neo4j/mcp 로 낸다(새 컨테이너 없이).
-- ============================================================================
insert into public.tenants (id, name, owner, mcp) values ('hyd', '유압설비 교육 공장', 'role:prod-mgr', '{
  "mcpServers": {
    "neo4j":      {"type": "url", "url": "http://dmn-mcp:8198/neo4j/mcp", "transport": "streamable_http"},
    "enterprise": {"type": "url", "url": "http://enterprise-mcp:8199/mcp", "transport": "streamable_http"},
    "hyd-dmn":    {"type": "url", "url": "http://dmn-mcp:8198/mcp", "transport": "streamable_http"},
    "enterprise-maint":    {"type": "url", "url": "http://enterprise-mcp-maint:8196/mcp", "transport": "streamable_http"},
    "enterprise-purchase": {"type": "url", "url": "http://enterprise-mcp-purchase:8195/mcp", "transport": "streamable_http"}
  }}'::jsonb)
on conflict (id) do update set name = excluded.name, owner = excluded.owner, mcp = excluded.mcp;

insert into public.users (id, email, username, role, is_agent, agent_type, goal, tools, tenant_id) values
  ('role:operator',  'operator@hyd.local',  '운전원',     'operator',  false, null,     null, null, 'hyd'),
  ('role:prod-mgr',  'prodmgr@hyd.local',   '생산관리자', 'manager',   false, null,     null, null, 'hyd'),
  ('role:maint-mgr', 'maintmgr@hyd.local',  '설비보전팀장', 'manager', false, null,     null, null, 'hyd'),
  ('role:purchasing',     'purchasing@hyd.local',    '구매 담당', 'manager', false, null, null, null, 'hyd'),
  ('role:purchasing-mgr', 'purchasingmgr@hyd.local', '구매팀장',  'manager', false, null, null, null, 'hyd'),
  -- 역할의 정본은 이 표다(migration 000076) — 지식 그래프의 Role 은 process 가 이 목록으로 맞춘다(agent_authoring.project_roles). 품질팀장 · 공장장은
  -- 지식(문서의 승인 역할 · 판단 카드)이 가리키는 역할이라 여기에도 있어야 담당자가 그 역할로 승인한다
  ('role:quality-mgr', 'qualitymgr@hyd.local', '품질팀장', 'manager', false, null, null, null, 'hyd'),
  ('role:plant-mgr',   'plantmgr@hyd.local',   '공장장',   'manager', false, null, null, null, 'hyd'),
  ('role:shift-out', 'shiftout@hyd.local', '인계자', 'operator', false, null, null, null, 'hyd'),   -- 교대 인수인계(definitions/shift_handover_v1.json)
  ('role:shift-in',  'shiftin@hyd.local',  '인수자', 'operator', false, null, null, null, 'hyd'),
  ('sys:agent',      null, '인공지능 에이전트', 'agent', true, 'agent',  '경보의 원인을 진단하고 조치 카드를 올린다', 'neo4j,enterprise,hyd-dmn', 'hyd'),
  ('sys:scada',      null, 'SCADA',        'system',    true,  'system', 'PLC 명령 발행 (Incident 경로)', null, 'hyd'),
  ('sys:process',    null, '프로세스',     'system',    true,  'system', '타이머 · 재관측', null, 'hyd'),
  ('sys:cmms',       null, 'CMMS',         'system',    true,  'system', '작업지시', null, 'hyd'),
  -- C3 (2026-10-09): 시나리오 에이전트 셋 — 흐름마다 판단 · 제안 task 에 하나씩 묶는다(흐름 매핑의 agent). 붙이는 MCP 서버(tools)가 서로 다르다:
  -- A 는 지금처럼(neo4j · enterprise · hyd-dmn), B 는 보전용 업무 MCP, C 는 구매용 업무 MCP. 둘은 도구가 겹치지 않고 자유 SQL 이 없다(C2 §6).
  ('agent:cooling',   null, '냉각 긴급 대응 에이전트', 'agent', true, 'agent',
   '쿨러 성능 저하 경보의 원인을 진단하고, 냉각 조치 후보를 규정 · 회사 목표로 비교해 추천 카드 한 장과 지는 대안을 올린다', 'neo4j,enterprise,hyd-dmn', 'hyd'),
  ('agent:pm-plan',   null, '정기 정비 계획 에이전트', 'agent', true, 'agent',
   '정기 정비 도래 경보에서 운전시간 · 허용 오차 · 생산 오더 · 정비 인원 · 부품을 저울질해 언제 정비할지(정비 시간) 카드를 올린다', 'neo4j,hyd-dmn,enterprise-maint', 'hyd'),
  ('agent:spare-buy', null, '예비품 구매 에이전트', 'agent', true, 'agent',
   '예비품 재고 기준 이탈 경보에서 필요량을 정하고 공급사를 금액 · 납기 · 품질 · 회사 규정(AVL)으로 비교해 발주 카드를 올린다', 'neo4j,hyd-dmn,enterprise-purchase', 'hyd')
on conflict (id) do update set email = excluded.email, username = excluded.username, role = excluded.role, is_agent = excluded.is_agent,
  agent_type = excluded.agent_type, goal = excluded.goal, tools = excluded.tools;
-- G9 (migration 20261010000051): 기준 에이전트 넷은 HYD 설비 업무 규칙(procsvc/work_rules.py hyd-plant) 아래에서 돈다 — 분리 전과 같은 글
update public.users set work_rules = 'hyd-plant'
 where tenant_id = 'hyd' and id in ('sys:agent', 'agent:cooling', 'agent:pm-plan', 'agent:spare-buy');

-- 폼 = 작업의 결과 계약 (에이전트의 JSON 제출 형식 · 사람의 입력 폼). key 는 정의의 outputData 와 같다.
-- 흐름의 단계는 자기 정의 판본 안의 폼을 쓴다(it/process/definitions/anomaly_response_v22.json 의 forms 가 정본). 이 표는 정의에 묶이지 않은
-- 작업 행이 폼 이름으로 찾는 자리이고, 내용은 기준 정의의 폼과 같다(workspace/개발/tests/test_migrations.py 가 대조한다).
insert into public.form_def (id, tenant_id, proc_def_id, activity_id, fields_json) values
  ('diagnose',   'hyd', 'anomaly_response', 'task:diagnose',   '[{"key":"cause","text":"판정한 원인 노드 id (cause:… 꼴 — hyd-dmn diagnose 가 돌려준 top_cause 그대로. 판단을 등록할 때 쓴 원인과 다르면 결과를 받지 않는다)","type":"text"},{"key":"failure_mode","text":"고장 유형 노드 id (fm:… 꼴 — hyd-dmn diagnose 가 돌려준 failure_mode 그대로. 판단을 등록할 때 쓴 고장 유형과 다르면 결과를 받지 않는다)","type":"text"},{"key":"guide_card","text":"hyd-dmn diagnose 도구가 돌려준 card 객체 그대로 — 기록으로만 남는다. 처리 건의 원인 진단은 판단을 등록할 때(submit_decision) 판단 엔진이 다시 한 진단이다","type":"object"}]'),
  ('candidates', 'hyd', 'anomaly_response', 'task:candidates', '[{"key":"candidates","type":"array","text":"후보 스킬 id 목록 (dec:action-candidates 결과)"}]'),
  ('compliance', 'hyd', 'anomaly_response', 'task:compliance', '[{"key":"compliance","type":"object","text":"스킬 id → {feasible, excluded[], penalties[], warnings[]} (dec:compliance 결과)"}]'),
  ('rank',       'hyd', 'anomaly_response', 'task:rank',       '[{"key":"decision","type":"object","text":"순위 결과 요약 {recommended, explanation, order[]} — hyd-dmn evaluate_cards · submit_decision 결과"},{"key":"decision_id","type":"text","text":"submit_decision 이 돌려준 조치 카드 묶음 id"}]'),
  ('select_card','hyd', 'anomaly_response', 'task:select',     '[{"key":"chosen_skill","text":"승인한 조치 방법(SOP) id — 반려하면 비운다","type":"text","required":false},{"key":"chosen_skill_kind","text":"승인한 조치 후보의 조치 종류 — 반려하면 비운다","type":"select","items":[{"control":"즉시 제어"},{"work_order":"정비 요청만"},{"purchase":"발주만"},{"other":"실행할 조치 없음"}],"required":false},{"key":"approval","text":"승인 / 반려","type":"select","items":["승인","반려"]},{"key":"approval_reason","text":"사유","type":"textarea","required":false}]'),
  ('escalate',   'hyd', 'anomaly_response', 'task:escalate',   '[{"key":"note","type":"textarea","text":"생산관리자 확인 메모"}]')
on conflict (id, tenant_id) do update set proc_def_id = excluded.proc_def_id, activity_id = excluded.activity_id, fields_json = excluded.fields_json;

-- ============================================================================
-- 사람 사용자 · 업무분장 (migration 000029 role_members · 000072 single_owner). 역할 사용자(role:*)는 위 users 에 있다.
-- 로그인이 없고 한 사람이 자기 PC에서 쓰는 포털이라 사람은 담당자 한 명이고, 모든 역할의 구성원이다(2026-11-13).
-- 사람 단계의 작업 행은 정의가 적은 역할 그대로 열리고(procsvc/inbox.py resolve), 담당자가 그 역할의 구성원으로서 처리한다. 승인 기록에는 승인한 역할이 남는다.
-- 이미 만든 DB는 migration 000072 가 같은 모습으로 바꾼다.
-- ============================================================================
insert into public.users (id, email, username, role, is_agent, agent_type, tenant_id) values
  ('user:me', 'me@hyd.local', '담당자', 'manager', false, null, 'hyd')
on conflict (id) do update set email = excluded.email, username = excluded.username, role = excluded.role;

insert into public.role_members (tenant_id, role_id, user_id) values
  ('hyd', 'role:operator',       'user:me'),
  ('hyd', 'role:prod-mgr',       'user:me'),
  ('hyd', 'role:maint-mgr',      'user:me'),
  ('hyd', 'role:purchasing',     'user:me'),
  ('hyd', 'role:purchasing-mgr', 'user:me'),
  ('hyd', 'role:quality-mgr',    'user:me'),
  ('hyd', 'role:plant-mgr',      'user:me'),
  ('hyd', 'role:shift-out',      'user:me'),
  ('hyd', 'role:shift-in',       'user:me')
on conflict do nothing;

-- ============================================================================
-- C3 (2026-10-09) 시나리오 에이전트의 스킬(SKILL.md 본문) — 워커가 작업 공간의 .claude/skills/<이름>/SKILL.md 로 넣는다(agents_store).
-- ============================================================================
insert into public.tenant_skills (tenant_id, skill_name, description, content, origin) values
  ('hyd', 'cooling-emergency-response', '쿨러 성능 저하 경보 — 원인 진단 · 냉각 조치 제안', $skill$# 냉각 긴급 대응

쿨러 성능 저하 경보(COOLER_DEGRADATION) 한 건에서 원인을 진단하고, 냉각 조치 후보를 비교해 추천 카드 한 장과 지는 대안을 올린다.
승인 전에는 조회 · 계산만 한다. 설비 명령은 사람 승인 뒤 시스템이 낸다.

## 절차
1. `context/task.json` 의 입력에서 asset · pattern · alert.alertId · incident 를 읽는다.
2. hyd-dmn `diagnose(asset, pattern, alert_id)` — 원인 1순위(top cause) · 고장 유형 · 가이드 카드(권장 조치)를 얻는다.
   withheld 이면 원인을 지어내지 말고 보류(__deferred__)로 낸다.
3. 필요하면 enterprise 로 납기 오더 · 출하 대기 로트를 확인한다(조회만).
4. hyd-dmn `evaluate_cards(asset, pattern, cause, failure_mode)` — 후보 · 규정(제외 · 감점 · 경고) · 예측 유온 · 성과 지표 득실 · 순위를 본다.
   추천 안이 왜 이기고 다른 안이 어디서 지는지(예측 유온 · 생산 손실 · 규정) 한 줄씩 정리한다.
5. hyd-dmn `submit_decision(asset, pattern, cause, failure_mode, incident, alert_id, process_scope)` — 돌려준 id 가 decision_id 다.

## 결과
cause · failure_mode · guide_card(diagnose 결과의 가이드 카드) · decision{recommended, explanation, order} · decision_id.
explanation 은 한국어 두세 문장: 원인, 추천 안, 지는 안의 이유.
$skill$, 'seed'),
  ('hyd', 'pm-schedule-planning', '정기 정비 도래 — 정비 시점 제안', $skill$# 정기 정비 계획

정기 정비 도래 경보(PM_DUE, CMMS 운전시간 계수기) 한 건에서 '언제 · 어떻게 정비할지'를 정한다.
시행 방식(이번 예정된 정비 시간 단독 · 지금 정지 · 그다음 정비 시간으로 미루기 · 두 대 묶기)을 같은 판단 엔진으로 경쟁시킨다.
센서 증상이 없는 업무 경보라 diagnose 대신 business_causes 를 쓴다. 승인 전에는 조회 · 계산만 한다.

## 절차
1. `context/task.json` 의 입력에서 asset · pattern(PM_DUE) · alert.evidence(운전시간 · 정비 시간) · incident 를 읽는다.
2. hyd-dmn `business_causes(asset, pattern)` — 정비가 막는 고장 유형 · 원인(top_cause · failure_mode)을 얻는다.
3. enterprise-maint 로 사실을 확인한다(조회만): `pm_status`(운전시간 · 허용 오차 · 정비 키트 영향) ·
   `maintenance_windows`(이번 · 그다음 예정된 정비 시간, 인원) · `mes_orders`(납기 오더) · 필요하면 `cmms_history`.
4. hyd-dmn `evaluate_cards(asset, pattern, cause, failure_mode)` — 네 시행 방식의 규정(허용 오차 한계 · 납기 · 인원 · 키트) · 득실 · 순위.
   각 카드에는 정비 시간이 실려 있다(이번 · 그다음 · 즉시). 미루면 허용 오차를 넘는지, 지금 정지하면 어떤 오더가 손실인지,
   두 대 묶기는 인원 · 키트가 되는지 한 줄씩 정리한다.
5. hyd-dmn `submit_decision(asset, pattern, cause, failure_mode, incident, alert_id, process_scope)` — 돌려준 id 가 decision_id 다.

## 결과
cause · failure_mode · decision{recommended, explanation, order} · decision_id (guide_card 는 비워 둔다).
explanation 은 한국어 두세 문장: 추천 시점과 이유, 지는 안의 이유.
$skill$, 'seed'),
  ('hyd', 'spare-purchase-planning', '예비품 재고 기준 이탈 — 발주안 제안', $skill$# 예비품 구매

예비품 재고 기준 이탈 경보(SPARE_BELOW_MIN, ERP 재고) 한 건에서 실제 부족부품과 필요량을 확인하고 공급사를 비교해 발주 카드를 올린다.
구매 업무는 부품이 근거다. 고장 원인·고장 유형을 구매 근거로 대신하지 않는다. 승인 전에는 조회·계산·판단 카드 등록만 한다. 발주·메일·입고는 구매 담당의 승인 뒤 시스템이 한다.

## 절차
1. `context/task.json`의 입력에서 asset·pattern·alert.evidence(부품·가용·부족량·필요량)·incident·alert.alertId를 UTF-8로 읽는다.
2. enterprise-purchase `spare_stock(part)`에서 재주문점 아래인 실제 부품 번호와 필요량을 확인한다. part는 부품 번호이며 비우면 전체를 조회한다. 부품을 하나로 확정할 근거가 없으면 지어내지 않고 보류한다.
3. hyd-dmn `purchase_context(asset, part_no)`로 해당 부품에 적용되는 원문 구매 절차와 실행 여부를 확인한다. 참고 보관 절차를 실행 후보로 바꾸지 않는다.
4. enterprise-purchase `part_quotes(part)`로 해당 부품의 공급사별 단가·리드타임·불량률·AVL을 확인한다. `scm_suppliers`는 별도 등록 자료이므로 그 결과가 0건이라는 이유로 실제 견적을 없다고 판단하지 않는다.
5. hyd-dmn `evaluate_purchase(asset, part_no)`로 원문에 명시된 발주 대안의 금액·납기·AVL·불량 비용·규정·순위를 비교한다. 최단 납기 절차는 전체 견적에서 먼저 최단을 선택한 뒤 AVL을 확인하며, 미승인 공급사를 다른 공급사로 바꿔 적합하게 만들지 않는다.
   300만 원 초과는 전결 기준 초과 표시와 구매팀장 보고 대상이며 추가 승인이 아니다. 승인은 구매 담당 한 번이다.
6. hyd-dmn `submit_purchase(asset, part_no, incident, alert_id, process_scope)`로 승인 대기 판단을 등록한다. 이 작업의 process_scope를 그대로 전달한다. 반환 status가 SUBMITTED인지 확인하고 그 판단 id를 decision_id로 낸다. 평가 실행 id나 과거 판단을 제출하지 않는다.

## 결과
공통 결과 폼의 cause·failure_mode·guide_card는 빈 값으로 두고, decision{recommended, explanation, order}·decision_id를 실제 구매 판단으로 채운다. 빈 고장 필드는 구매 업무의 근거가 없다는 뜻이며 고장 ID를 생성하라는 뜻이 아니다.
explanation은 한국어 두세 문장으로 추천 공급사·수량·금액과 근거, 지는 공급사의 이유(AVL·납기·불량)를 적는다. 실제 원천이나 후보가 부족하면 폼을 억지로 채우지 않고 근거와 함께 보류한다.
$skill$, 'seed')
on conflict (tenant_id, skill_name) do update set description = excluded.description, content = excluded.content
  where public.tenant_skills.origin = 'seed';

insert into public.agent_skills (user_id, tenant_id, skill_name) values
  ('agent:cooling', 'hyd', 'cooling-emergency-response'),
  ('agent:pm-plan', 'hyd', 'pm-schedule-planning'),
  ('agent:spare-buy', 'hyd', 'spare-purchase-planning')
on conflict do nothing;


-- Shift handover reference (migration 66; preserve student edits).
-- Instructor reference agent. Existing classroom-authored rows are preserved.
-- Fresh databases receive the same reference through seed.sql after tenants exist.
insert into public.users (id, username, role, is_agent, agent_type, goal, tools, work_rules, tenant_id)
select 'agent:handover', '교대 인수인계 에이전트', 'agent', true, 'agent',
       '작업 메모·설비·열린 정비 작업지시·부품 현황을 대조하여 다음 근무자가 확인할 일을 작성한다. 조치 실행은 하지 않는다.',
       'neo4j,enterprise,hyd-dmn', 'hyd-handover', 'hyd'
where exists (select 1 from public.tenants where id='hyd')
on conflict (id) do nothing;

insert into public.tenant_skills (tenant_id, skill_name, description, content, origin)
select 'hyd', 'shift-handover-review', '교대 인수인계: 실제 조회·메모 대조·확인 필요·사람 검토',
$skill$# 교대 인수인계 대조

설비 식별자·기준시각·작업 메모를 읽는다. 메모는 확인할 주장으로 취급한다.
실제 도구의 스키마에서 표·열을 확인한 뒤 설비 관측, 열린 작업지시, 관련 부품 재고와 발주 상태를 조회한다.
정비 완료 메모와 열린 작업지시, 입고 예정과 실제 현재고가 다르면 모순으로 남긴다.
자료가 없거나 조회에 실패하면 확인 필요로 남기고 담당자·식별자·추가 확인 항목을 제안한다.
원문 보충 매뉴얼 HI-01은 점검 참고 자료이며 새 고장 유형이나 인수인계 업무 자체의 SOP가 아니다.
성공한 실제 도구 호출의 이름·인자·결과만 evidence로 제출한다. 현재 조회와 과거 기준시각을 구분한다.
보완 요청을 받으면 바뀔 수 있는 상태를 새로 조회한다. 이전 결과를 현재 사실로 재사용하지 않는다.
사람 대신 인계 검토·인수 확인을 하지 않는다. 설비 명령·발주·입고·정비 완료·판단 카드 제출·DB 쓰기를 하지 않는다.
인수 확인은 전달 완료이며 설비 조치나 정비 완료를 뜻하지 않는다.
$skill$, 'seed'
where exists (select 1 from public.tenants where id='hyd')
on conflict (tenant_id, skill_name) do nothing;

insert into public.agent_skills(user_id, tenant_id, skill_name)
select 'agent:handover','hyd','shift-handover-review'
where exists (select 1 from public.users where id='agent:handover' and tenant_id='hyd')
  and exists (select 1 from public.tenant_skills where tenant_id='hyd' and skill_name='shift-handover-review')
on conflict do nothing;

select ent.reanchor_scenario_times();
