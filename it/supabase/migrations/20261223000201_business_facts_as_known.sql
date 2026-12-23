-- 2026-12-23 업무 시스템이 정하지 않은 것을 정한 듯 채우지 않게 — 정비 요청의 절차 칸 · 생산 오더 잔량 · 정기 정비 운전시간 · 정비 인원 · 초기화한 사람.
--
--  1. 정비 요청(ent.work_orders)에 절차 번호 칸 sop. 전에는 할 일 글 첫머리에 「SOP-COOL-14 쿨러 핀 세척 → 정비 요청 SOP-COOL-14」로 적어, 사람은 번호를
--     두 번 읽고 성과 지표(정비비)는 그 글을 정규식으로 읽었다. 이제 할 일은 사람이 읽는 이름만, 번호는 칸에.
--     팬만 돌리고 남긴 점검 요청이 「팬 최대 운전 · 즉시」로 적혀 「지금 팬을 돌려라」로 읽히던 것도 「고장 원인 점검(팬 최대 운전 뒤) · 일정 미정」으로 바로잡는다.
--  2. 생산 오더 잔량: 납기까지 남은 시간은 흐르는데 잔량은 처음 값에 멈춰 있어, 고장을 내고 두 시간 뒤에는 생산을 줄이지 않는 조치에도 지연 위약금이
--     붙었다. 센 값(counted_qty)과 센 시각(counted_at)을 ent.production_order_base 에 두고, ent.production_orders(뷰)가 그 뒤 계획 속도로 만든 만큼 뺀
--     지금 잔량을 계산한다 — 읽는 곳(도구 · 화면 · 손익)은 이 뷰 하나만 본다. 기준 시각에는 전과 같은 값이다.
--  3. 정기 정비: 「정비 시간에 닿을 때의 운전시간」이 지금 값 + 지금부터 남은 시간이라 기다릴수록 줄었다(1,959 → 세 시간 뒤 1,956). 계수기를 읽은
--     시각(read_at)부터 센다 — 운전시간 1,950 은 그대로고 1,959 는 흐르지 않는다. 필요 인원 4명을 적어 둔 칸(bundle_crew_ok)은 지운다.
--  4. 정비 인원은 승인한 계획이 문서에서 읽어 온 필요 인원으로 검사한다(전에는 여기에 4명이 적혀 있어 문서를 고치면 승인한 뒤 거절됐다).
--  5. 초기화 기록의 적은 사람이 늘 instructor 였다 — 단추를 누른 담당자를 적는다. 「시나리오 B」 같은 작업자 말 · 반말 문장을 고친다.
--  6. 표 · 열 설명을 채운다(포털 「지식 › 데이터 원천」 · 도구 describe_* 에 그대로 보인다).
--  이미 적힌 거래 기록(ent.transactions)은 바꾸지 않는다. 이미 등록된 정기 정비 요청의 할 일 글도 그대로 둔다 — 함께 취소할 때 등록한 때의 기록과 견준다.

-- ---------------------------------------------------------------- 1. 정비 요청의 절차 칸
alter table ent.work_orders add column if not exists sop text;

update ent.work_orders set sop = package->>'package_sop' where sop is null and package->>'package_sop' is not null;
update ent.work_orders set sop = m[2], task = format('%s (%s)', m[1], m[2])
  from (select id as wid, regexp_match(task, '^SOP-[A-Za-z0-9-]+ (.+) → (?:정비 요청|작업지시) (SOP-[A-Za-z0-9-]+)$') as m from ent.work_orders) x
 where id = wid and m is not null and maintenance_plan is null;
update ent.work_orders set task = format('고장 원인 점검(%s 뒤)', m[1]), window_label = '일정 미정 — 정비 담당자가 정함'
  from (select id as wid, regexp_match(task, '선택한 조치 이후 정비 점검: (.+)$') as m from ent.work_orders) x
 where id = wid and m is not null;
update ent.maintenance_history h set task = w.task from ent.work_orders w where w.id = h.wo and h.task is distinct from w.task and w.maintenance_plan is null;

-- ---------------------------------------------------------------- 2. 생산 오더: 센 값과 센 시각 → 지금 잔량
alter table ent.production_orders rename to production_order_base;
alter table ent.production_order_base rename column remaining_qty to counted_qty;
alter table ent.production_order_base add column counted_at timestamptz not null default now();
-- 이미 쓰던 DB: 기준 시각 = 납기 − 기준점의 납기 시간(ent.reanchor_scenario_times 와 같은 값)
update ent.production_order_base o set counted_at = least(now(), o.due_at - make_interval(hours => s.due_h))
  from (values ('MO-0930-0412', 6), ('MO-0930-0415', 20), ('MO-0930-0419', 3)) s(order_id, due_h) where o.order_id = s.order_id;

create view ent.production_orders as
select b.order_id, b.asset, b.item, b.customer, b.due_at,
       case when b.status = 'RUNNING'
            then greatest(0, b.counted_qty - floor(greatest(0, extract(epoch from now() - b.counted_at)) / 3600 * b.rate_per_h))::integer
            else b.counted_qty end as remaining_qty,
       b.rate_per_h, b.hour_value, b.alt_asset, b.alt_free_at, b.alt_rate_per_h, b.changeover_h, b.status, b.moved_from, b.updated_at,
       b.counted_qty, b.counted_at
  from ent.production_order_base b;
grant select on ent.production_orders to anon, authenticated, service_role, hyd_enterprise_reader;
-- 읽는 곳은 뷰 하나다 — 센 값만 든 표를 잔량으로 잘못 읽지 않게 읽기 계정의 권한을 거둔다
revoke all on ent.production_order_base from anon, authenticated, hyd_enterprise_reader;


-- ---------------------------------------------------------------- 3. 정기 정비 운전시간: 계수기를 읽은 시각부터
alter table ent.pm_counters add column if not exists read_at timestamptz not null default now();
update ent.pm_counters c set read_at = least(now(), r.first_at - interval '9 hours') from ent.maintenance_window_rules r where r.asset = c.asset and r.kind = 'N';

drop view ent.pm_status;
create view ent.pm_status as
select c.asset, 'PM-' || c.asset || '-2000' as plan_id, st.package, c.cycle,
       c.since_pm_h as pm_since_h, c.total_h as pm_total_h, st.interval_h as pm_interval_h, st.tolerance_pct as pm_tolerance_pct,
       st.notice_h as pm_notice_h, st.interval_h - c.since_pm_h as pm_due_in_h,
       round(st.interval_h * (1 + st.tolerance_pct / 100) - c.since_pm_h, 2) as pm_limit_in_h,
       c.since_pm_h >= st.interval_h * (1 - st.tolerance_pct / 100) as pm_window_open,
       c.since_pm_h >= st.interval_h - st.notice_h as pm_due,
       c.since_pm_h > st.interval_h * (1 + st.tolerance_pct / 100) as pm_over_limit,
       n.id as night_window_id, n.starts_at as night_window_at, ent.hours_from_now(n.starts_at) as night_window_in_h,
       ent.hours_from_now(w.starts_at) as weekend_window_in_h, ent.hours_from_now(m.starts_at) as monthly_window_in_h,
       c.since_pm_h + extract(epoch from n.starts_at - c.read_at) / 3600 <= st.interval_h * (1 + st.tolerance_pct / 100) as night_within_limit,
       c.since_pm_h + extract(epoch from w.starts_at - c.read_at) / 3600 <= st.interval_h * (1 + st.tolerance_pct / 100) as weekend_within_limit,
       c.since_pm_h + extract(epoch from m.starts_at - c.read_at) / 3600 <= st.interval_h * (1 + st.tolerance_pct / 100) as monthly_within_limit,
       p.asset as bundle_peer, p.since_pm_h as bundle_peer_since_h,
       round(st.interval_h * (1 + st.tolerance_pct / 100) - p.since_pm_h, 2) as bundle_peer_limit_in_h,
       n.crew_size as night_crew_size,
       c.since_pm_h as hours_since_pm, round((c.since_pm_h + extract(epoch from n.starts_at - c.read_at) / 3600)::numeric, 2) as hours_at_next_window,
       round((c.since_pm_h + extract(epoch from m.starts_at - c.read_at) / 3600)::numeric, 2) as hours_at_following_window, n.crew_size as pm_crew_available,
       sp.on_hand - sp.reserved + sp.on_order as spare_available,
       st.kit_part_no, st.kit_qty,
       sp.on_hand - sp.reserved + sp.on_order - st.kit_qty - sp.reorder_point as spare_gap_after_pm,
       sp.on_hand - sp.reserved + sp.on_order - 2 * st.kit_qty - sp.reorder_point as spare_gap_after_bundle,
       c.last_done_at, c.due_since, c.updated_at, c.read_at as pm_read_at,
       m.id as following_window_id, m.starts_at as following_window_at,
       c.plan_wo as pm_planned_wo, c.plan_window as pm_planned_window, c.planned_at as pm_planned_at,
       (c.since_pm_h >= st.interval_h - st.notice_h and c.plan_wo is null) as pm_alert
  from ent.pm_counters c cross join ent.pm_settings st
  left join lateral (select * from ent.next_maintenance_windows(c.asset, 1) x where x.kind = 'N' order by x.starts_at limit 1) n on true
  left join lateral (select * from ent.next_maintenance_windows(c.asset, 1) x where x.kind = 'W' order by x.starts_at limit 1) w on true
  left join lateral (select * from ent.next_maintenance_windows(c.asset, 1) x where x.kind = 'M' order by x.starts_at limit 1) m on true
  left join lateral (select o.asset, o.since_pm_h from ent.pm_counters o
                      where o.asset <> c.asset and o.since_pm_h >= st.interval_h * (1 - st.tolerance_pct / 100)
                      order by o.since_pm_h desc, o.asset limit 1) p on true
  left join ent.spare_stock sp on sp.part_no = st.kit_part_no;
grant select on ent.pm_status to anon, authenticated, service_role, hyd_enterprise_reader;

create or replace function ent.reanchor_scenario_times() returns void language plpgsql as $$
begin
  -- 잔량은 기준 시각에 센 값에서 그 뒤 만든 만큼 줄어든다(뷰 ent.production_orders) — 납기를 지금으로 옮기면 센 시각도 함께 옮긴다
  update ent.production_order_base o set due_at = now() + make_interval(hours => s.due_h), alt_free_at = now() + make_interval(hours => s.alt_h), counted_at = now()
    from (values ('MO-0930-0412', 6, 8), ('MO-0930-0415', 20, 4), ('MO-0930-0419', 3, 2)) s(order_id, due_h, alt_h)
   where o.order_id = s.order_id;
  update ent.fg_inventory i set ship_at = now() + make_interval(hours => s.h)
    from (values ('HYD-01', 2), ('HYD-02', 10), ('HYD-03', 3)) s(asset, h) where i.asset = s.asset;
  update ent.maintenance_history h set performed_at = now() - make_interval(days => s.d)
    from (values ('WO-HIST-01-1', 21), ('WO-HIST-01-2', 38), ('WO-HIST-01-3', 55), ('WO-HIST-02-1', 21), ('WO-HIST-03-P', 80)) s(wo, d)
   where h.wo = s.wo;
  -- 운전시간 계수기를 읽은 시각도 같은 기준으로 — 정비 시간에 닿을 때의 운전시간(ent.pm_status)이 이 시각부터 센다
  update ent.pm_counters set read_at = now();
  -- 예정된 정비 시간 규칙의 첫 창 = 지금 + 9 h(야간) · + 105 h(주말) · + 280 h(월간). 「다음 야간 정비 시간」은 이 규칙 한 곳에서 나온다
  update ent.maintenance_window_rules set first_at = now() + make_interval(hours => case kind when 'N' then 9 when 'W' then 105 else 280 end);
end $$;

-- ---------------------------------------------------------------- 4. 정기 정비 계획 검사: 필요 인원은 승인한 계획의 값
CREATE OR REPLACE FUNCTION ent.pm_scope_check(p_plan jsonb, p_asset text, p_create boolean)
 RETURNS void
 LANGUAGE plpgsql
AS $function$
declare
  v_member jsonb;v_policy jsonb:=p_plan->'policy';v_contract_package jsonb;v_part jsonb;v_total jsonb;
  v_pm ent.pm_counters;v_stock ent.spare_stock;v_row jsonb;v_expected jsonb;
  v_interval numeric;v_tolerance numeric;v_previous numeric;v_position integer;v_period numeric;v_hours numeric;
  v_needed jsonb:='{}'::jsonb;v_crew numeric;v_prefix text;v_count integer;v_required numeric;v_code text;v_peer text;v_peers text[];
begin
  if jsonb_typeof(p_plan) is distinct from 'object' or jsonb_typeof(v_policy) is distinct from 'object'
     or coalesce(p_plan->>'source_id','')='' or v_policy->'anchor'->>'source_id' is distinct from p_plan->>'source_id'
     or v_policy->'model_anchor'->>'source_id' is distinct from p_plan->>'source_id'
     or v_policy->>'scope' is distinct from p_plan->>'scope' then
    raise exception '승인한 정비 계획에 문서의 정비 규정이 없습니다' using errcode='22023';
  end if;
  if p_plan->>'stock_effect' is distinct from v_policy->>'stock_effect'
     or (p_create and p_plan->>'stock_effect' not in ('reserve','issue'))
     or (not p_create and p_plan->>'stock_effect' is distinct from 'preserve') then
    raise exception '정비 계획에 부품을 예약할지 · 출고할지가 적혀 있지 않습니다' using errcode='22023';end if;
  v_interval:=(v_policy->>'interval_h')::numeric;v_tolerance:=(v_policy->>'tolerance_pct')::numeric;
  if v_interval<=0 or v_tolerance<0 or v_tolerance>=100 then raise exception '정비 계획의 정기 정비 주기 · 허용 오차 값이 올바르지 않습니다' using errcode='22023'; end if;
  v_count:=jsonb_array_length(p_plan->'assets');
  if v_count <> (case when p_plan->>'scope'='bundle' then 2 else 1 end)
     or (select count(distinct x->>'asset') from jsonb_array_elements(p_plan->'assets') x)<>v_count
     or p_plan->'assets'->0->>'asset' is distinct from p_asset then
    raise exception '정비 계획의 설비는 한 대이거나 두 대여야 합니다' using errcode='22023';
  end if;
  if (select count(*) from ent.assets a where (v_policy->'model_assets') ? a.code)<>jsonb_array_length(v_policy->'model_assets') then
    raise exception '정비 계획의 같은 기종 설비 목록이 등록된 설비와 다릅니다' using errcode='22023';
  end if;
  -- Stable global lock order. Every verification completes before any write.
  perform 1 from ent.pm_counters c where c.asset in(select x->>'asset' from jsonb_array_elements(p_plan->'assets') x) order by c.asset for update;
  perform 1 from ent.spare_stock s where s.part_no in(select x->>'part_no' from jsonb_array_elements(p_plan->'parts_totals') x) order by s.part_no for update;
  if v_count=2 then
    select array_agg(v.asset order by v.asset) into v_peers from ent.pm_status v
      where v.asset<>p_asset and (v_policy->'model_assets') ? v.asset
        and v.pm_since_h>=v_interval*(1-v_tolerance/100)
        and v.night_window_at=(p_plan->'window'->>'starts_at')::timestamptz;
    if array_length(v_peers,1) is distinct from 1 then
      raise exception '함께 정비할 같은 기종 설비가 없거나 하나로 정해지지 않습니다' using errcode='22023';end if;
    v_peer:=v_peers[1];
  end if;
  for v_member in select x from jsonb_array_elements(p_plan->'assets') x loop
    v_code:=v_member->>'asset';
    if not (v_policy->'model_assets') ? v_code or (v_code<>p_asset and v_code is distinct from v_peer) then
      raise exception '함께 정비할 설비가 같은 기종의 정비 대상이 아닙니다' using errcode='22023';
    end if;
    select * into v_pm from ent.pm_counters where asset=v_code;
    if not found then raise exception '설비의 운전시간 계수기가 없습니다' using errcode='22023'; end if;
    v_row:=ent.pm_scope_row(v_code);
    v_expected:=jsonb_build_object('cycle',v_pm.cycle,'pm_since_h',v_pm.since_pm_h,'pm_total_h',v_pm.total_h,
      'pm_planned_wo',v_pm.plan_wo,'service_position',v_pm.service_position);
    if v_expected is distinct from v_member->'expected_counter' or (p_create and v_pm.plan_wo is not null)
       or (v_row->>'pm_interval_h')::numeric is distinct from v_interval
       or (v_row->>'pm_tolerance_pct')::numeric is distinct from v_tolerance
       or v_pm.since_pm_h<v_interval*(1-v_tolerance/100) then
      raise exception '승인한 뒤 운전시간 · 정비 요청 · 정비 규정이 바뀌었거나, 함께 정비할 설비가 아직 허용 하한에 이르지 않았습니다 — 다시 판단하세요' using errcode='22023';
    end if;
    if coalesce((p_plan->'window'->>'immediate')::boolean,false) then
      if v_count<>1 then raise exception '두 대를 함께 정비하려면 두 설비가 함께 쓰는 예정된 정비 시간이 있어야 합니다' using errcode='22023'; end if;
      v_hours:=v_pm.since_pm_h;
    else
      v_prefix:=case when p_plan->'window'->>'basis'='hours_at_following_window' then 'following' else 'night' end;
      if coalesce(v_member->'window'->>'id','')='' or v_member->'window'->>'id' is distinct from v_row->>(v_prefix||'_window_id')
         or (v_member->'window'->>'starts_at')::timestamptz is distinct from (v_row->>(v_prefix||'_window_at'))::timestamptz
         or (p_plan->'window'->>'starts_at')::timestamptz is distinct from (v_row->>(v_prefix||'_window_at'))::timestamptz then
        raise exception '함께 쓰려던 예정된 정비 시간이 바뀌었거나 없습니다 — 다시 판단하세요' using errcode='22023';
      end if;
      v_hours:=(v_row->>(case when v_prefix='following' then 'hours_at_following_window' else 'hours_at_next_window' end))::numeric;
    end if;
    if v_hours is null or v_hours>v_interval*(1+v_tolerance/100) then
      raise exception '정비할 때의 운전시간이 정기 정비 허용 한계를 넘습니다' using errcode='22023';
    end if;
    v_previous:=v_pm.total_h-v_pm.since_pm_h;
    if v_previous<0 then raise exception '누적 운전시간과 정비 뒤 운전시간이 서로 맞지 않습니다' using errcode='22023'; end if;
    if v_pm.service_position is not null then v_position:=v_pm.service_position+1;
    elsif mod(v_previous,v_interval)=0 then v_position:=(v_previous/v_interval)::integer+1;
    else raise exception '지난 정비 차례(몇 번째 정비인지)를 확인할 수 없습니다' using errcode='22023'; end if;
    select x into v_contract_package from jsonb_array_elements(v_policy->'packages') x
      where mod(v_position::numeric,(x->>'interval_h')::numeric/v_interval)=0 order by (x->>'interval_h')::numeric desc limit 1;
    v_period:=(v_contract_package->>'interval_h')::numeric;
    if v_period is null or (v_member->'service'->>'service_position')::integer is distinct from v_position
       or (v_member->'service'->>'next_due_total_h')::numeric is distinct from v_previous+v_interval
       or (v_member->'service'->>'package_interval_h')::numeric is distinct from v_period
       or v_member->'service'->>'package_sop' is distinct from v_contract_package->>'sop'
       or jsonb_array_length(v_member->'parts')<>jsonb_array_length(v_contract_package->'parts') then
      raise exception '이번 정비 차례나 정비 패키지가 문서의 규정과 다릅니다' using errcode='22023';
    end if;
    if v_member->'service' is distinct from jsonb_build_object('interval_h',v_interval,'since_pm_h',v_pm.since_pm_h,
       'total_h',v_pm.total_h,'last_service_total_h',v_previous,'next_due_total_h',v_previous+v_interval,
       'service_position',v_position,'package_interval_h',v_period,'package_sop',v_contract_package->>'sop',
       'package_name',v_contract_package->>'name') then
      raise exception '정비 패키지의 이름 · 운전시간이 문서의 규정이나 지금 값과 다릅니다' using errcode='22023';end if;
    for v_part in select x from jsonb_array_elements(v_contract_package->'parts') x loop
      select * into v_stock from ent.spare_stock where part_no=v_part->>'part_no';
      if not found or v_part->>'qty' is null or (v_part->>'qty')::numeric<=0 then
        raise exception '정비 패키지의 부품 수량이나 재고를 확인할 수 없습니다' using errcode='22023';
      end if;
      if not exists(select 1 from jsonb_array_elements(v_member->'parts') x where x->>'part_no'=v_stock.part_no
         and (x->>'qty')::numeric=(v_part->>'qty')::numeric and (x->>'available')::numeric=v_stock.on_hand-v_stock.reserved+v_stock.on_order
         and x->'verified'='true'::jsonb) then
        raise exception '승인한 뒤 정비 패키지의 부품 재고가 바뀌었습니다 — 다시 판단하세요' using errcode='22023';
      end if;
      if p_plan->>'stock_effect'='preserve' and not exists(select 1 from ent.pm_part_reservations r
         where r.work_order=v_pm.plan_wo and r.part_no=v_stock.part_no and r.qty>=(v_part->>'qty')::numeric
           and r.released_at is null and r.stock_effect='reserve'
           and exists(select 1 from jsonb_array_elements(v_member->'parts') x
             where x->>'part_no'=r.part_no and (x->>'owned_qty')::numeric=r.qty)) then
        raise exception '기존 정기 정비 요청이 예약한 부품을 찾을 수 없습니다' using errcode='22023';end if;
      v_needed:=jsonb_set(v_needed,array[v_stock.part_no],to_jsonb(coalesce((v_needed->>v_stock.part_no)::numeric,0)+(v_part->>'qty')::numeric));
    end loop;
    v_crew:=least(v_crew,(v_row->>'pm_crew_available')::numeric);
    if v_row->>'pm_crew_available' is null then raise exception '정비 시간의 정비 인원을 확인할 수 없습니다' using errcode='22023'; end if;
  end loop;
  if (select count(*) from jsonb_object_keys(v_needed))<>jsonb_array_length(p_plan->'parts_totals') then
    raise exception '부품 합계가 설비별 부품과 맞지 않습니다' using errcode='22023';
  end if;
  for v_total in select x from jsonb_array_elements(p_plan->'parts_totals') x loop
    select * into v_stock from ent.spare_stock where part_no=v_total->>'part_no';
    if not found or (v_total->>'qty')::numeric is distinct from (v_needed->>v_stock.part_no)::numeric
       or (v_total->>'available')::numeric is distinct from v_stock.on_hand-v_stock.reserved+v_stock.on_order
       or (p_plan->>'stock_effect'='reserve' and v_stock.on_hand-v_stock.reserved+v_stock.on_order<(v_total->>'qty')::numeric)
       or (p_plan->>'stock_effect'='issue' and v_stock.on_hand-v_stock.reserved<(v_total->>'qty')::numeric) then
      raise exception '정비에 필요한 부품의 가용 재고가 모자라거나 승인한 뒤 바뀌었습니다' using errcode='22023';
    end if;
  end loop;
  -- 필요한 인원은 승인한 계획이 문서의 규칙에서 읽어 온 수다(maintenance_policy.crew_required). 여기에 수를 적어 두지 않는다 — 문서의 「두 대는 4명」을
  -- 3명으로 고쳐 적재하면 판단은 3명으로 계산해 승인까지 됐는데 등록에서 거절됐다
  v_required:=(p_plan->'staffing'->>'required')::numeric;
  if v_count=2 and coalesce(v_required,0)<=0 then
    raise exception '승인한 정비 계획에 두 대를 함께 정비할 때 필요한 인원이 없습니다 — 다시 판단하세요' using errcode='22023';
  end if;
  if (p_plan->'staffing'->>'available')::numeric is distinct from v_crew or p_plan->'staffing'->'confirmed' is distinct from 'false'::jsonb
     or (v_count=2 and ((p_plan->'staffing'->>'shortfall')::numeric is distinct from greatest(v_required-v_crew,0)
       or (p_plan->'staffing'->>'arrangement_required')::boolean is distinct from (v_crew<v_required))) then
    raise exception '승인한 뒤 정비 인원이 바뀌었습니다(지금 %명) — 다시 판단하세요',v_crew using errcode='22023';
  end if;
end $function$;

-- ---------------------------------------------------------------- 5. 업무 데이터 초기화: 누른 사람을 적는다
drop function if exists ent.reset_spare_stock(text);
CREATE OR REPLACE FUNCTION ent.reset_spare_stock(p_part text, p_by text)
 RETURNS jsonb
 LANGUAGE plpgsql
AS $function$
declare r ent.spare_stock; v_pr record; v_held_reserved integer; v_held_issued integer; v_open integer; v_closed jsonb; v_x jsonb; v_after ent.spare_stock;
begin
  if coalesce(p_by, '') = '' then raise exception '업무 데이터를 누가 초기화하는지(by)가 없습니다' using errcode = '22023'; end if;
  perform 1 from ent.purchase_requests where status = '승인됨 → 발주' and qty is not null and part_no is not null
     and (p_part is null or part_no = p_part) order by id for update;
  for r in select * from ent.spare_stock where p_part is null or part_no = p_part order by part_no for update loop
    select coalesce(sum(x.qty) filter (where x.stock_effect = 'reserve'), 0)::integer, coalesce(sum(x.qty) filter (where x.stock_effect = 'issue'), 0)::integer
      into v_held_reserved, v_held_issued
      from ent.pm_part_reservations x join ent.work_orders w on w.id = x.work_order
     where x.part_no = r.part_no and x.released_at is null and w.status = '배정됨';
    if r.base_on_hand - v_held_issued < 0 then
      raise exception '%의 실물 %개가 진행 중인 정기 정비 요청에 출고돼 있습니다 — 「결함 시뮬레이션」에서 정기 정비의 [업무 데이터 초기화]를 먼저 누르세요', r.part_no, v_held_issued using errcode = '22023';
    end if;
    with closed as (
      update ent.purchase_requests set status = '취소', cancelled_at = now()
       where part_no = r.part_no and status = '승인됨 → 발주' and qty is not null
      returning id, qty, asset)
    select coalesce(jsonb_agg(jsonb_build_object('id', id, 'qty', qty, 'asset', asset) order by id), '[]'::jsonb) into v_closed from closed;
    select coalesce(sum(qty), 0)::integer into v_open from ent.purchase_requests
     where part_no = r.part_no and status = '승인됨 → 발주' and qty is not null;
    update ent.spare_stock set on_hand = base_on_hand - v_held_issued, reserved = base_reserved + v_held_reserved, on_order = v_open,
           below_since = null, updated_at = now()
     where part_no = r.part_no;
    perform ent.refresh_spare_flag(r.part_no);
    select * into v_after from ent.spare_stock where part_no = r.part_no;
    for v_x in select x from jsonb_array_elements(v_closed) x loop
      insert into ent.stock_movements (part_no, kind, qty, asset, ref, by_whom, reason, on_hand_after, available_after)
      values (r.part_no, 'CANCEL', (v_x->>'qty')::integer, v_x->>'asset', v_x->>'id', p_by, format('업무 데이터 초기화 · 발주 %s 취소', v_x->>'id'),
              v_after.on_hand, v_after.on_hand - v_after.reserved + v_after.on_order);
    end loop;
    insert into ent.stock_movements (part_no, kind, qty, ref, by_whom, reason, on_hand_after, available_after)
    values (r.part_no, 'RESET', v_after.on_hand - r.on_hand, 'RESET', p_by, '업무 데이터 초기화', v_after.on_hand,
            v_after.on_hand - v_after.reserved + v_after.on_order);
  end loop;
  return ent.spare_stock_read(p_part);
end $function$;

drop function if exists ent.reset_pm_counters(text);
CREATE OR REPLACE FUNCTION ent.reset_pm_counters(p_asset text, p_by text)
 RETURNS jsonb
 LANGUAGE plpgsql
AS $function$
declare r ent.pm_counters; v_rel jsonb; v_x jsonb; v_stock ent.spare_stock; v_qty integer;
begin
  if coalesce(p_by, '') = '' then raise exception '업무 데이터를 누가 초기화하는지(by)가 없습니다' using errcode = '22023'; end if;
  perform 1 from ent.pm_counters where p_asset is null or asset = p_asset order by asset for update;
  with open_orders as (
    update ent.work_orders w set status = '취소', cancelled_at = now()
     where w.status = '배정됨' and (p_asset is null or w.asset = p_asset)
       and exists (select 1 from ent.pm_part_reservations x where x.work_order = w.id and x.released_at is null)
    returning w.id),
  released as (
    update ent.pm_part_reservations x set released_at = now()
     where x.released_at is null and x.work_order in (select id from open_orders)
    returning x.work_order, x.part_no, x.qty, x.stock_effect)
  select coalesce(jsonb_agg(jsonb_build_object('part_no', part_no, 'stock_effect', stock_effect, 'qty', qty, 'orders', orders)
                            order by part_no, stock_effect), '[]'::jsonb)
    into v_rel
    from (select part_no, stock_effect, sum(qty) qty, string_agg(work_order, ', ' order by work_order) orders
            from released group by part_no, stock_effect) g;
  for v_x in select x from jsonb_array_elements(v_rel) x loop
    v_qty := (v_x->>'qty')::numeric::integer;
    select * into v_stock from ent.spare_stock where part_no = v_x->>'part_no' for update;
    if not found then
      raise exception '%는 관리 예비품이 아닙니다', v_x->>'part_no' using errcode = '22023';
    end if;
    if v_x->>'stock_effect' = 'reserve' then
      if v_stock.reserved < v_qty then
        raise exception '%의 예약 %개가 진행 중인 정기 정비 요청이 예약한 %개보다 적습니다 — 재고 이동 기록을 확인하세요',
          v_stock.part_no, v_stock.reserved, v_qty using errcode = '22023';
      end if;
      update ent.spare_stock set reserved = reserved - v_qty, updated_at = now() where part_no = v_stock.part_no;
    else
      update ent.spare_stock set on_hand = on_hand + v_qty, updated_at = now() where part_no = v_stock.part_no;
    end if;
    perform ent.refresh_spare_flag(v_stock.part_no);
    select * into v_stock from ent.spare_stock where part_no = v_stock.part_no;
    insert into ent.stock_movements (part_no, kind, qty, ref, by_whom, reason, on_hand_after, available_after)
    values (v_stock.part_no, 'RESET', case when v_x->>'stock_effect' = 'issue' then v_qty else 0 end, 'RESET', p_by,
            format('업무 데이터 초기화 · 정비 요청 %s %s', v_x->>'orders', case when v_x->>'stock_effect' = 'issue' then '출고 반납' else '예약 해제' end),
            v_stock.on_hand, v_stock.on_hand - v_stock.reserved + v_stock.on_order);
  end loop;
  for r in select * from ent.pm_counters where p_asset is null or asset = p_asset order by asset loop
    update ent.pm_counters set since_pm_h = base_since_pm_h, total_h = base_total_h, cycle = 1, last_done_at = null, due_since = null, read_at = now(),
           plan_wo = null, plan_window = null, planned_at = null, updated_at = now() where asset = r.asset;
    perform ent.refresh_pm_flag(r.asset);
    insert into ent.pm_counter_log (asset, kind, delta_h, since_after, total_after, cycle, ref, by_whom, reason)
    values (r.asset, 'BASE', r.base_since_pm_h - r.since_pm_h, r.base_since_pm_h, r.base_total_h, 1, 'RESET', p_by, '업무 데이터 초기화');
  end loop;
  return ent.pm_status_read(p_asset);
end $function$;

revoke execute on function ent.reset_spare_stock(text, text), ent.reset_pm_counters(text, text) from public, anon, authenticated;
grant execute on function ent.reset_spare_stock(text, text), ent.reset_pm_counters(text, text) to service_role;

-- ---------------------------------------------------------------- 6. 업무 거래: 되돌리기 계약의 까닭 · 등록 · 되돌리기
create or replace view ent.skill_contracts as
select * from (values
  ('skill:schedule-maintenance',        'sys:cmms', 'forward', 'skill:cancel-work-order',         null),
  ('skill:schedule-maintenance-scoped', 'sys:cmms', 'forward', 'skill:cancel-maintenance-scoped', null),
  ('skill:procure-part',                'sys:erp',  'forward', 'skill:cancel-purchase-request',   null),
  ('skill:reschedule-maintenance',      'sys:cmms', 'forward', null, '바꾼 정비 일정은 되돌리지 않습니다. 정비 요청의 지금 상태와 기한을 다시 보고 일정을 새로 바꿉니다'),
  ('skill:complete-maintenance',        'sys:cmms', 'forward', null, '정비는 현장에서 이미 했으므로 되돌릴 수 없습니다'),
  ('skill:receive-goods',               'sys:erp',  'forward', null, '물건이 이미 창고에 들어와 되돌릴 수 없습니다. 반품은 따로 처리합니다'),
  ('skill:delay-delivery',              'sys:scm',  'forward', null, '공급사가 알린 납기 변경이라 되돌리지 않습니다'),
  ('skill:cancel-work-order',           'sys:cmms', 'inverse', null, null),
  ('skill:cancel-purchase-request',     'sys:erp',  'inverse', null, null),
  ('skill:cancel-maintenance-scoped',   'sys:cmms', 'inverse', null, null)
) c(skill, system, kind, inverse, irreversible_reason);

create or replace function ent.exec_skill(p jsonb) returns jsonb
language plpgsql
as $$
declare
  v_skill text := p->>'skill';
  v_asset text := p->>'asset';
  v_decision text := p->>'decision';
  v_params jsonb := coalesce(p->'params', '{}'::jsonb);
  v_plan jsonb := p->'params'->'plan';
  v_fp text;
  v_prior ent.transactions; v_row ent.transactions;
  v_system text; v_ref text; v_detail text; v_before jsonb; v_after jsonb;
  v_sup text; v_sup_name text; v_part text; v_lot text;
  v_part_no text; v_qty integer; v_quote record; v_window record; v_window_label text; v_window_id text; v_window_at timestamptz;
  v_pr ent.purchase_requests; v_wo ent.work_orders; v_stock ent.spare_stock; v_std ent.task_standards;
  v_pm ent.pm_counters; v_status record; v_days numeric;
  v_member jsonb; v_item jsonb; v_group text; v_first text;
  v_accepted integer; v_rejected integer;
begin
  select c.system into v_system from ent.skill_contracts c where c.skill = v_skill and c.kind = 'forward';
  if v_system is null then
    raise exception '업무 시스템에 없는 거래입니다: % (되돌리기 거래는 원거래 id compensates 와 함께 보냅니다)', coalesce(v_skill, '스킬 없음')
      using errcode = '22023';
  end if;
  if coalesce(v_asset, '') = '' then
    raise exception '거래 대상 설비(asset)가 없습니다 — 승인한 판단의 설비를 함께 보내야 합니다' using errcode = '22023';
  end if;
  if not exists (select 1 from ent.assets where code = v_asset) then
    raise exception '등록되지 않은 설비입니다: %', v_asset using errcode = '22023';
  end if;
  if v_skill = 'skill:complete-maintenance' and exists (select 1 from ent.work_orders where id = v_params->>'ref' and maintenance_plan is not null) then
    raise exception '정비 요청 %는 부품을 예약해 둔 정기 정비 요청이라 여기서 완료로 바꾸지 않습니다. 이 업무 시스템은 예약한 부품을 출고하지 않아 완료로 바꾸면 재고가 틀어집니다 — 정기 정비 흐름은 정비 요청 등록과 공지까지입니다',
      v_params->>'ref' using errcode = '22023';
  end if;

  -- ---- 기존 정기 정비 요청 일정 변경 (054 · 058)
  if v_skill = 'skill:reschedule-maintenance' then
    if coalesce(v_decision, '') = '' or coalesce(p->>'by', '') = '' or coalesce(p->>'option', '') = '' or coalesce(v_params->>'ref', '') = ''
       or coalesce(v_params->>'window_id', '') = '' or jsonb_typeof(v_params->'expected_order') is distinct from 'object' then
      raise exception '정비 일정을 바꾸려면 승인한 사람, 승인할 때 본 정비 요청(expected_order), 새 정비 시간(window_id)이 있어야 합니다' using errcode = '22023';
    end if;
    if v_plan is not null then
      perform ent.pm_scope_check(v_plan, v_asset, false);
      p := jsonb_set(p, array['params', 'expected_order'], (p->'params'->'expected_order') - 'reserved_parts');
      v_params := p->'params';
    end if;
    v_fp := md5(jsonb_build_object('decision', p->'decision', 'option', p->'option', 'skill', p->'skill', 'asset', p->'asset', 'params', p->'params')::text);
    perform pg_advisory_xact_lock(hashtextextended('ent.exec_skill:' || v_decision || ':' || v_skill, 0));
    select * into v_prior from ent.transactions where decision_id = v_decision and skill = v_skill and compensates is null;
    if found then
      if v_prior.fingerprint is distinct from v_fp then
        raise exception '같은 판단의 같은 거래가 다른 입력으로 이미 실행됐습니다(멱등 충돌)' using errcode = '23505';
      end if;
      return ent.tx_response(v_prior);
    end if;
    select * into v_pm from ent.pm_counters where asset = v_asset for update;
    if not found or v_pm.plan_wo is distinct from v_params->>'ref' or v_pm.cycle is distinct from (v_params->>'cycle')::integer then
      raise exception '정비 요청 %는 이번 정기 정비 차례의 정비 요청이 아닙니다', v_params->>'ref' using errcode = '22023';
    end if;
    select * into v_wo from ent.work_orders where id = v_pm.plan_wo and asset = v_asset for update;
    if not found or v_wo.status <> '배정됨' or v_wo.completed_at is not null or (to_jsonb(v_wo) - 'sop') is distinct from ((v_params->'expected_order') - 'sop') then      -- 절차 칸(sop)이 생기기 전에 낸 판단에는 그 칸이 없다
      raise exception '승인한 뒤 정비 요청 %가 바뀌었거나 일정을 바꿀 수 없는 상태입니다', v_params->>'ref' using errcode = '22023';
    end if;
    select * into v_status from ent.pm_status where asset = v_asset;
    if v_status.following_window_id is distinct from v_params->>'window_id'
       or v_status.hours_at_following_window is null
       or v_status.hours_at_following_window > v_status.pm_interval_h * (1 + v_status.pm_tolerance_pct / 100) then
      raise exception '목표 정비 시간 %가 그다음 예정된 정비 시간이 아니거나 정기 정비 허용 한계를 넘습니다', v_params->>'window_id' using errcode = '22023';
    end if;
    select * into v_window from ent.next_maintenance_windows(v_asset, 14) where id = v_params->>'window_id';
    if not found then
      raise exception '목표 정비 시간 %가 정비 일정에 없습니다', v_params->>'window_id' using errcode = '22023';
    end if;
    v_before := to_jsonb(v_wo);
    update ent.work_orders set window_id = v_window.id, window_starts_at = v_window.starts_at,
           window_label = v_window.label || ' ' || to_char(v_window.starts_at at time zone 'Asia/Seoul', 'MM-DD HH24:MI') where id = v_wo.id;
    update ent.pm_counters set plan_window = v_window.label, planned_at = now(), updated_at = now() where asset = v_asset;
    select to_jsonb(w) into v_after from ent.work_orders w where id = v_wo.id;
    insert into ent.transactions (id, system, skill, ref, detail, asset, decision_id, option_id, requested_by, fingerprint, before, after)
    values (ent.new_ref('TX'), v_system, v_skill, v_wo.id,
            format('%s 정기 정비 요청 %s 일정 변경 · %s %s', v_asset, v_wo.id, v_window.label,
                   to_char(v_window.starts_at at time zone 'Asia/Seoul', 'MM-DD HH24:MI')),
            v_asset, v_decision, p->>'option', p->>'by', v_fp, v_before, v_after)
    returning * into v_row;
    return ent.tx_response(v_row);
  end if;

  v_fp := md5(jsonb_build_object('decision', p->'decision', 'option', p->'option', 'skill', p->'skill', 'asset', p->'asset', 'params', p->'params')::text);

  -- ---- 정기 정비: 승인한 정비 계획의 설비마다 정비 요청 하나 (056 · 058)
  if v_skill = 'skill:schedule-maintenance-scoped' then
    if coalesce(v_decision, '') = '' or coalesce(p->>'by', '') = '' or coalesce(p->>'option', '') = '' or v_plan->>'code' is distinct from 'WO_CREATE' then
      raise exception '정기 정비 요청을 등록하려면 승인한 정비 계획이 있어야 합니다' using errcode = '22023';
    end if;
    perform pg_advisory_xact_lock(hashtextextended('ent.exec_skill:' || v_decision || ':' || v_skill, 0));
    select * into v_prior from ent.transactions where decision_id = v_decision and skill = v_skill and compensates is null;
    if found then
      if v_prior.fingerprint is distinct from v_fp then
        raise exception '같은 판단의 같은 거래가 다른 입력으로 이미 실행됐습니다(멱등 충돌)' using errcode = '23505';
      end if;
      return ent.tx_response(v_prior);
    end if;
    perform ent.pm_scope_check(v_plan, v_asset, true);
    v_group := 'PM-SCOPE-' || md5(v_decision || ':' || (p->>'option'));
    for v_member in select x from jsonb_array_elements(v_plan->'assets') x loop
      v_ref := ent.new_ref('WO');
      if v_first is null then v_first := v_ref; end if;
      -- 때: 지금 세우고 하면 「즉시」, 아니면 승인한 정비 시간의 이름과 시작 시각. 둘 다 아니면 말을 채우지 않고 거절한다
      if (v_member->'window'->>'immediate')::boolean then
        v_window_label := '즉시';
      else
        select w.label || ' ' || to_char(w.starts_at at time zone 'Asia/Seoul', 'MM-DD HH24:MI') into v_window_label
          from ent.next_maintenance_windows(v_member->>'asset', 14) w where w.id = v_member->'window'->>'id';
        if v_window_label is null then
          raise exception '%의 정비 일정에 없는 정비 시간입니다: %', v_member->>'asset', coalesce(v_member->'window'->>'id', '없음') using errcode = '22023';
        end if;
      end if;
      insert into ent.work_orders (id, asset, task, sop, window_label, decision_id, option_id, requested_by, window_id, window_starts_at, scope_group, maintenance_plan, package)
      values (v_ref, v_member->>'asset', format('%s (%s)', v_member->'service'->>'package_name', v_member->'service'->>'package_sop'),
              v_member->'service'->>'package_sop', v_window_label, v_decision, p->>'option', p->>'by',
              case when (v_member->'window'->>'immediate')::boolean then null else v_member->'window'->>'id' end,
              (v_member->'window'->>'starts_at')::timestamptz, v_group, v_plan, v_member->'service');
      update ent.pm_counters set plan_wo = v_ref, plan_window = v_window_label, planned_at = now(), updated_at = now()
       where asset = v_member->>'asset';
      for v_item in select x from jsonb_array_elements(v_member->'parts') x loop
        insert into ent.pm_part_reservations (work_order, part_no, qty, stock_effect)
        values (v_ref, v_item->>'part_no', (v_item->>'qty')::numeric, v_plan->>'stock_effect');
      end loop;
    end loop;
    for v_item in select x from jsonb_array_elements(v_plan->'parts_totals') x loop
      if v_plan->>'stock_effect' = 'reserve' then
        update ent.spare_stock set reserved = reserved + (v_item->>'qty')::numeric, updated_at = now() where part_no = v_item->>'part_no';
      else
        update ent.spare_stock set on_hand = on_hand - (v_item->>'qty')::numeric, updated_at = now() where part_no = v_item->>'part_no';
      end if;
      perform ent.refresh_spare_flag(v_item->>'part_no');
    end loop;
    select jsonb_build_object('plan', v_plan, 'orders', jsonb_agg(to_jsonb(w) || jsonb_build_object('ref', w.id) order by w.asset)) into v_after
      from ent.work_orders w where scope_group = v_group;
    insert into ent.transactions (id, system, skill, ref, detail, asset, decision_id, option_id, requested_by, fingerprint, before, after)
    values (ent.new_ref('TX'), v_system, v_skill, v_first,
            (select string_agg((x->>'asset') || ' ' || (x->'service'->>'package_name'), ', ' order by ord)
               from jsonb_array_elements(v_plan->'assets') with ordinality as a(x, ord)) || ' · ' || v_window_label,
            v_asset, v_decision, p->>'option', p->>'by', v_fp, null, v_after)
    returning * into v_row;
    return ent.tx_response(v_row);
  end if;

  -- ---- 나머지 거래(045 본문 · 060 번호): 결정이 있으면 결정 · 스킬마다 한 번
  if v_decision is not null then
    perform pg_advisory_xact_lock(hashtextextended('ent.exec_skill:' || v_decision || ':' || v_skill, 0));
    select * into v_prior from ent.transactions where decision_id = v_decision and skill = v_skill and compensates is null;
    if found then
      if v_prior.fingerprint <> v_fp then
        raise exception '같은 판단의 같은 거래가 다른 입력으로 이미 실행됐습니다(멱등 충돌)' using errcode = '23505';
      end if;
      return ent.tx_response(v_prior);
    end if;
  end if;

  if v_skill = 'skill:schedule-maintenance' then
    if coalesce(v_params->>'task', '') = '' then
      raise exception '정비 요청에 할 일(task)이 없습니다' using errcode = '22023';
    end if;
    v_window_label := nullif(v_params->>'window', '');
    if v_params ? 'window_id' then                       -- 승인된 예정된 정비 시간 id → 라벨 · 시작 시각 (설비가 다르거나 없는 창은 거절)
      select * into v_window from ent.next_maintenance_windows(v_asset, 14) w where w.id = v_params->>'window_id';
      if not found then
        raise exception '%의 정비 일정에 없는 정비 시간입니다: %', v_asset, v_params->>'window_id' using errcode = '22023';
      end if;
      v_window_id := v_window.id; v_window_at := v_window.starts_at;
      v_window_label := coalesce(v_window_label, v_window.label || ' ' || to_char(v_window.starts_at at time zone 'Asia/Seoul', 'MM-DD HH24:MI'));
    elsif v_params ? 'window_starts_at' then
      v_window_at := (v_params->>'window_starts_at')::timestamptz;
      v_window_label := coalesce(v_window_label, '예정된 정비 시간 ' || to_char(v_window_at at time zone 'Asia/Seoul', 'MM-DD HH24:MI'));
    end if;
    if v_window_label is null then
      raise exception '정비 요청에 언제 할지(window)가 없습니다. 정하지 않았으면 그렇다고 적어 보내야 합니다 — 여기서 때를 채우지 않습니다' using errcode = '22023';
    end if;
    v_ref := ent.new_ref('WO');
    insert into ent.work_orders (id, asset, task, sop, window_label, decision_id, option_id, requested_by, window_id, window_starts_at)
    values (v_ref, v_asset, v_params->>'task', nullif(v_params->>'sop', ''), v_window_label, v_decision, p->>'option', p->>'by', v_window_id, v_window_at);
    v_detail := format('%s %s · %s', v_asset, v_params->>'task', v_window_label);
    select to_jsonb(w) into v_after from ent.work_orders w where w.id = v_ref;

  elsif v_skill = 'skill:procure-part' then
    v_sup := nullif(v_params->>'supplier', '');
    if v_sup is null then
      raise exception '구매 요청에 승인한 공급사(supplier)가 없습니다 — 다른 공급사로 대신 발주하지 않습니다' using errcode = '22023';
    end if;
    select name into v_sup_name from ent.suppliers where id = v_sup;
    if not found then
      raise exception '등록되지 않은 공급사입니다: %', v_sup using errcode = '22023';
    end if;
    v_ref := ent.new_ref('PR');
    if v_params ? 'part_no' then                         -- 부품 번호 · 수량이 있는 발주 — 견적 · AVL · 금액을 ERP 가 다시 확인한다
      v_part_no := v_params->>'part_no';
      v_qty := (v_params->>'qty')::integer;
      if v_qty is null or v_qty <= 0 then
        raise exception '발주 수량은 1 이상이어야 합니다' using errcode = '22023';
      end if;
      select name into v_part from ent.parts where part_no = v_part_no;
      if not found then
        raise exception '등록되지 않은 부품 번호입니다: %', v_part_no using errcode = '22023';
      end if;
      select * into v_quote from ent.quote_rows(v_part_no) q where q.supplier_id = v_sup;
      if not found then
        raise exception '공급사 %에는 %의 견적이 없습니다', v_sup, v_part_no using errcode = '22023';
      end if;
      if not v_quote.avl then
        raise exception '공급사 %는 승인 공급사 목록(AVL)에 없어 발주하지 않습니다', v_sup using errcode = '22023';
      end if;
      if v_params ? 'amount' and (v_params->>'amount')::numeric <> v_quote.price * v_qty then
        raise exception '승인한 금액 %만 원이 견적 %개 × %만 원과 다릅니다', v_params->>'amount', v_qty, v_quote.price using errcode = '22023';
      end if;
      insert into ent.purchase_requests (id, part, supplier, supplier_name, asset, decision_id, option_id, requested_by,
                                         part_no, qty, unit_price, amount, lead_d, expected_at)
      values (v_ref, v_part, v_sup, v_sup_name, v_asset, v_decision, p->>'option', p->>'by',
              v_part_no, v_qty, v_quote.price, v_quote.price * v_qty, v_quote.lead_d, now() + make_interval(days => v_quote.lead_d));
      update ent.spare_stock set on_order = on_order + v_qty, updated_at = now() where part_no = v_part_no returning * into v_stock;
      if v_stock.part_no is not null then
        perform ent.refresh_spare_flag(v_part_no);
        insert into ent.stock_movements (part_no, kind, qty, asset, ref, by_whom, reason, on_hand_after, available_after)
        values (v_part_no, 'ORDER', v_qty, v_asset, v_ref, p->>'by', format('발주 %s 입고 예정', v_ref), v_stock.on_hand,
                v_stock.on_hand - v_stock.reserved + v_stock.on_order);
      end if;
      v_detail := format('%s %s개 발주 · %s · %s만 원 · 리드타임 %s일', v_part, v_qty, v_sup_name, v_quote.price * v_qty, v_quote.lead_d);
    else                                                 -- 부품 번호 없는 구매 요청(쿨러 코어 교체 조치): 품목 이름이 있어야 한다
      v_part := nullif(v_params->>'part', '');
      if v_part is null then
        raise exception '구매 요청에 품목(part 또는 part_no)이 없습니다' using errcode = '22023';
      end if;
      insert into ent.purchase_requests (id, part, supplier, supplier_name, asset, decision_id, option_id, requested_by)
      values (v_ref, v_part, v_sup, v_sup_name, v_asset, v_decision, p->>'option', p->>'by');
      v_detail := format('%s 구매 요청 · %s', v_part, v_sup_name);
    end if;
    select to_jsonb(r) into v_after from ent.purchase_requests r where r.id = v_ref;

  elsif v_skill = 'skill:receive-goods' then              -- 발주 한 건의 입고 · 검수 (모의 공급사의 납품 · 입고 검사 포함 — 머리말의 규칙)
    if length(v_params->>'basis') > 300 then
      raise exception '입고 시간 근거(basis)는 300자까지입니다' using errcode = '22023';
    end if;
    if v_params ? 'inspection' or v_params ? 'lot' then
      raise exception '입고 검사 결과와 로트 번호는 부르는 쪽이 정하지 않습니다 — 업무 시스템이 발주와 공급사 견적으로 정합니다' using errcode = '22023';
    end if;
    select * into v_pr from ent.purchase_requests where id = v_params->>'ref' for update;
    if not found then raise exception '없는 발주입니다: %', v_params->>'ref' using errcode = '22023'; end if;
    if v_pr.qty is null then raise exception '발주 %에는 입고할 수량이 없습니다', v_pr.id using errcode = '22023'; end if;
    if v_pr.status <> '승인됨 → 발주' then
      raise exception '발주 %는 지금 상태(%)에서 입고할 수 없습니다', v_pr.id, v_pr.status using errcode = '22023';
    end if;
    select * into v_quote from ent.quote_rows(v_pr.part_no) q where q.supplier_id = v_pr.supplier;
    if not found then
      raise exception '발주 %의 공급사 % 견적(불량률)이 없어 입고 검사 결과를 정할 수 없습니다', v_pr.id, v_pr.supplier using errcode = '22023';
    end if;
    v_before := to_jsonb(v_pr);
    v_ref := ent.new_ref('GR');
    v_lot := 'LOT-' || v_pr.id;                                   -- 모의 공급사의 로트 = 발주 번호에서 만든다(난수로 짓지 않는다)
    v_rejected := least(v_pr.qty, round(v_pr.qty * v_quote.fail_rate)::integer);   -- 기대 불량(수량 × 불량률)을 반올림
    v_accepted := v_pr.qty - v_rejected;
    insert into ent.goods_receipts (id, pr_id, part_no, qty, lot, inspection, decision_id, basis, ordered_qty, rejected_qty, fail_rate)
    values (v_ref, v_pr.id, v_pr.part_no, v_accepted, v_lot,
            case when v_rejected = 0 then '합격' else format('%s개 불합격 · 반품', v_rejected) end,
            v_decision, nullif(v_params->>'basis', ''), v_pr.qty, v_rejected, v_quote.fail_rate);
    update ent.purchase_requests set status = case when v_rejected = 0 then '입고 완료' else '부분 입고' end, received_at = now(),
           receipt_basis = nullif(v_params->>'basis', '') where id = v_pr.id;
    -- 반품한 수량은 다시 들어오지 않는다(재납품은 새 발주) — 입고 예정에서 발주 수량 전부를 빼고, 실물은 합격분만 올린다
    update ent.spare_stock set on_hand = on_hand + v_accepted, on_order = greatest(on_order - v_pr.qty, 0) where part_no = v_pr.part_no
      returning * into v_stock;
    if v_stock.part_no is not null then
      perform ent.refresh_spare_flag(v_pr.part_no);
      if v_accepted > 0 then
        insert into ent.stock_movements (part_no, kind, qty, asset, ref, by_whom, reason, on_hand_after, available_after)
        values (v_pr.part_no, 'RECEIPT', v_accepted, v_asset, v_ref, p->>'by',
                format('발주 %s 입고', v_pr.id) || case when v_rejected > 0 then format(' (검수 불합격 %s개 반품)', v_rejected) else '' end,
                v_stock.on_hand, v_stock.on_hand - v_stock.reserved + v_stock.on_order);
      end if;
    end if;
    v_detail := case when v_rejected = 0
        then format('%s %s개 입고 · 검수 합격 (발주 %s, 로트 %s)', v_pr.part, v_pr.qty, v_pr.id, v_lot)
        else format('%s 발주 %s개 중 %s개 입고 · %s개 검수 불합격 반품 (발주 %s, 로트 %s, %s 불량률 %s %% × %s개 = 기대 불량 %s개)',
                    v_pr.part, v_pr.qty, v_accepted, v_rejected, v_pr.id, v_lot, v_pr.supplier_name,
                    trim_scale(v_quote.fail_rate * 100), v_pr.qty, trim_scale(v_pr.qty * v_quote.fail_rate)) end
      || coalesce(' — ' || nullif(v_params->>'basis', ''), '');
    select to_jsonb(g) into v_after from ent.goods_receipts g where g.id = v_ref;

  elsif v_skill = 'skill:complete-maintenance' then       -- 작업지시 완료 + SOP 표준 부품 소모
    select * into v_wo from ent.work_orders where id = v_params->>'ref' for update;
    if not found then raise exception '없는 정비 요청입니다: %', v_params->>'ref' using errcode = '22023'; end if;
    if v_wo.status <> '배정됨' then
      raise exception '정비 요청 %는 지금 상태(%)에서 완료할 수 없습니다', v_wo.id, v_wo.status using errcode = '22023';
    end if;
    v_before := to_jsonb(v_wo);
    select * into v_std from ent.task_standards where sop = v_params->>'sop';
    if found and v_std.part_no is not null and v_std.part_qty > 0 then
      select * into v_stock from ent.spare_stock where part_no = v_std.part_no for update;
      if found and v_stock.on_hand < v_std.part_qty then
        raise exception '%는 실물 %개뿐이라 정비 소모 %개를 기록할 수 없습니다', v_std.part_no, v_stock.on_hand, v_std.part_qty using errcode = '22023';
      end if;
    end if;
    update ent.work_orders set status = '완료', completed_at = now() where id = v_wo.id;
    insert into ent.maintenance_history (asset, wo, task, performed_at) values (v_wo.asset, v_wo.id, v_wo.task, now());
    if v_std.part_no is not null and v_std.part_qty > 0 then
      update ent.spare_stock set on_hand = on_hand - v_std.part_qty where part_no = v_std.part_no returning * into v_stock;
      if v_stock.part_no is not null then
        perform ent.refresh_spare_flag(v_std.part_no);
        insert into ent.stock_movements (part_no, kind, qty, asset, ref, by_whom, reason, on_hand_after, available_after)
        values (v_std.part_no, 'CONSUME', v_std.part_qty, v_wo.asset, v_wo.id, p->>'by', format('%s 정비 소모', v_params->>'sop'),
                v_stock.on_hand, v_stock.on_hand - v_stock.reserved + v_stock.on_order);
      end if;
    end if;
    v_ref := v_wo.id;
    v_detail := format('%s 정비 요청 %s 완료 · %s%s', v_wo.asset, v_wo.id, v_wo.task,
                       case when v_std.part_no is not null then format(' · %s %s개 소모', v_std.part_no, v_std.part_qty) else '' end);
    select to_jsonb(w) into v_after from ent.work_orders w where w.id = v_wo.id;

  elsif v_skill = 'skill:delay-delivery' then             -- 공급사가 알린 납기 지연
    v_days := (v_params->>'days')::numeric;
    if v_days is null or v_days <= 0 or v_days > 60 then
      raise exception '지연 일수(days)는 0 초과 60 이하여야 합니다' using errcode = '22023';
    end if;
    select * into v_pr from ent.purchase_requests r
     where r.status = '승인됨 → 발주' and r.qty is not null
       and (not v_params ? 'ref' or r.id = v_params->>'ref') and (not v_params ? 'part_no' or r.part_no = v_params->>'part_no')
     order by r.created_at desc limit 1 for update;
    if not found then raise exception '납기를 늦출 열린 발주가 없습니다' using errcode = '22023'; end if;
    v_before := to_jsonb(v_pr);
    update ent.purchase_requests set delay_d = delay_d + v_days, expected_at = expected_at + make_interval(secs => v_days * 86400)
     where id = v_pr.id returning * into v_pr;
    v_ref := v_pr.id;
    v_detail := format('발주 %s 납기 %s일 지연 통보 · 리드타임 %s일 + 지연 %s일', v_pr.id, v_days, v_pr.lead_d, v_pr.delay_d);
    v_after := to_jsonb(v_pr);
  end if;

  insert into ent.transactions (id, system, skill, ref, detail, asset, decision_id, option_id, requested_by, fingerprint, before, after)
  values (ent.new_ref('TX'), v_system, v_skill, v_ref, v_detail, v_asset, v_decision, p->>'option', p->>'by', v_fp, v_before, v_after)
  returning * into v_row;
  return ent.tx_response(v_row);
end $$;

create or replace function ent.exec_compensation(p jsonb) returns jsonb
language plpgsql
as $$
declare
  v_skill text := p->>'skill';
  v_ref text := p->'params'->>'ref';
  v_decision text := p->>'decision';
  v_compensates text := p->>'compensates';
  v_fp text := md5(jsonb_build_object('decision', p->'decision', 'option', p->'option', 'skill', p->'skill', 'asset', p->'asset', 'params', p->'params')::text);
  v_forward_skill text;
  v_prior ent.transactions; v_row ent.transactions; v_forward ent.transactions;
  v_system text; v_detail text; v_asset text; v_before jsonb; v_after jsonb;
  v_wo ent.work_orders; v_pr ent.purchase_requests; v_stock ent.spare_stock;
  v_order ent.work_orders; v_counter ent.pm_counters; v_group text; v_part record;
begin
  -- 되돌리기 계약(ent.skill_contracts): 이 되돌리기 스킬이 되돌리는 원거래 스킬. 다른 거래는 되돌리기가 없다(실물 · 외부가 움직였거나 새 기록으로 바로잡는다)
  select c.system, f.skill into v_system, v_forward_skill
    from ent.skill_contracts c join ent.skill_contracts f on f.inverse = c.skill
   where c.skill = v_skill and c.kind = 'inverse';
  if v_system is null then
    raise exception '되돌리기 거래가 아닙니다: %', coalesce(v_skill, '스킬 없음') using errcode = '22023';
  end if;
  if coalesce(v_ref, '') = '' then
    raise exception '%에는 되돌릴 기록 번호(params.ref)가 필요합니다', v_skill using errcode = '22023';
  end if;
  if coalesce(v_compensates, '') = '' then
    raise exception '%에는 되돌릴 원거래 id(compensates)가 필요합니다', v_skill using errcode = '22023';
  end if;
  if p->>'asset' is not null and not exists (select 1 from ent.assets where code = p->>'asset') then
    raise exception '등록되지 않은 설비입니다: %', p->>'asset' using errcode = '22023';
  end if;
  select * into v_forward from ent.transactions where id = v_compensates and compensates is null;
  if not found or v_forward.ref is distinct from v_ref or v_forward.skill is distinct from v_forward_skill then
    raise exception '원거래 %는 기록 %의 %가 아니라 %로 되돌릴 수 없습니다', v_compensates, v_ref, v_forward_skill, v_skill using errcode = '22023';
  end if;

  if v_skill = 'skill:cancel-maintenance-scoped' then          -- 정기 정비: 함께 등록한 정비 요청을 모두 취소 (056)
    if coalesce(v_decision, '') = '' or coalesce(p->>'by', '') = '' then
      raise exception '함께 등록한 정비 요청을 취소하려면 그 판단과 승인한 사람이 있어야 합니다' using errcode = '22023';
    end if;
    perform pg_advisory_xact_lock(hashtextextended('ent.pm_scope.cancel:' || v_ref, 0));
    select * into v_prior from ent.transactions where decision_id = v_decision and skill = v_skill and ref = v_ref and compensates is not null;
    if found then
      if v_prior.fingerprint is distinct from v_fp then
        raise exception '같은 판단의 같은 되돌리기가 다른 입력으로 이미 실행됐습니다(멱등 충돌)' using errcode = '23505';
      end if;
      return ent.tx_response(v_prior);
    end if;
    select scope_group into v_group from ent.work_orders where id = v_ref;
    if v_group is null then raise exception '함께 등록한 정비 요청을 찾을 수 없습니다: %', v_ref using errcode = '22023'; end if;
    if v_forward.after->'plan'->>'stock_effect' = 'issue' then
      raise exception '이미 출고한 부품이 있어 되돌리지 않습니다 — 반납을 확인한 뒤에만 되돌립니다' using errcode = '22023';
    end if;
    perform 1 from ent.pm_counters c where c.asset in (select asset from ent.work_orders where scope_group = v_group) order by c.asset for update;
    perform 1 from ent.work_orders w where scope_group = v_group order by w.asset for update;
    perform 1 from ent.spare_stock s where s.part_no in (select part_no from ent.pm_part_reservations
       where work_order in (select id from ent.work_orders where scope_group = v_group)) order by s.part_no for update;
    if (select count(*) from ent.work_orders where scope_group = v_group) <> jsonb_array_length(v_forward.after->'orders') then
      raise exception '함께 등록한 정비 요청이 등록할 때와 달라 되돌리지 않습니다' using errcode = '22023';
    end if;
    for v_order in select * from ent.work_orders where scope_group = v_group order by asset loop
      select * into v_counter from ent.pm_counters where asset = v_order.asset;
      if v_order.status <> '배정됨' or v_counter.plan_wo is distinct from v_order.id
         or not exists (select 1 from jsonb_array_elements(v_forward.after->'plan'->'assets') x
                         where x->>'asset' = v_order.asset and (x->'expected_counter'->>'cycle')::integer = v_counter.cycle)
         or not exists (select 1 from jsonb_array_elements(v_forward.after->'orders') x where x - 'sop' = (to_jsonb(v_order) || jsonb_build_object('ref', v_order.id)) - 'sop')
         or exists (select 1 from ent.pm_part_reservations where work_order = v_order.id and released_at is not null)
         or (select count(*) from ent.pm_part_reservations where work_order = v_order.id) is distinct from
            (select jsonb_array_length(x->'parts') from jsonb_array_elements(v_forward.after->'plan'->'assets') x where x->>'asset' = v_order.asset)
         or exists (select 1 from jsonb_array_elements(v_forward.after->'plan'->'assets') x,
                    lateral jsonb_array_elements(x->'parts') required where x->>'asset' = v_order.asset and not exists
                    (select 1 from ent.pm_part_reservations r where r.work_order = v_order.id and r.part_no = required->>'part_no'
                      and r.qty = (required->>'qty')::numeric and r.released_at is null)) then
        raise exception '%의 정비 요청이 그 뒤로 바뀌어 함께 등록한 요청을 모두 취소할 수 없습니다', v_order.asset using errcode = '22023';
      end if;
    end loop;
    select jsonb_build_object('plan', v_forward.after->'plan', 'orders', jsonb_agg(to_jsonb(w) || jsonb_build_object('ref', w.id) order by w.asset)) into v_before
      from ent.work_orders w where scope_group = v_group;
    for v_part in select r.part_no, sum(r.qty) qty from ent.pm_part_reservations r join ent.work_orders w on w.id = r.work_order
       where w.scope_group = v_group and r.released_at is null group by r.part_no loop
      if not exists (select 1 from ent.spare_stock where part_no = v_part.part_no and reserved >= v_part.qty) then
        raise exception '%의 예약 수량이 등록할 때와 달라 함께 등록한 요청을 모두 취소할 수 없습니다', v_part.part_no using errcode = '22023';
      end if;
      update ent.spare_stock set reserved = reserved - v_part.qty, updated_at = now() where part_no = v_part.part_no;
      perform ent.refresh_spare_flag(v_part.part_no);
    end loop;
    update ent.work_orders set status = '취소', cancelled_at = now() where scope_group = v_group;
    update ent.pm_part_reservations set released_at = now() where work_order in (select id from ent.work_orders where scope_group = v_group);
    update ent.pm_counters set plan_wo = null, plan_window = null, planned_at = null, updated_at = now()
     where plan_wo in (select id from ent.work_orders where scope_group = v_group);
    select jsonb_build_object('plan', v_forward.after->'plan', 'orders', jsonb_agg(to_jsonb(w) || jsonb_build_object('ref', w.id) order by w.asset)) into v_after
      from ent.work_orders w where scope_group = v_group;
    insert into ent.transactions (id, system, skill, ref, detail, asset, decision_id, option_id, requested_by, fingerprint, compensates, before, after)
    values (ent.new_ref('TX'), v_system, v_skill, v_ref,
            (select string_agg(x->>'asset', ', ' order by x->>'asset') from jsonb_array_elements(v_forward.after->'plan'->'assets') x) || ' 정기 정비 요청 취소',
            p->>'asset', v_decision, p->>'option', p->>'by', v_fp, v_forward.id, v_before, v_after)
    returning * into v_row;
    return ent.tx_response(v_row);
  end if;

  if v_skill = 'skill:cancel-work-order' and exists (select 1 from ent.work_orders where id = v_ref and scope_group is not null) then
    raise exception '함께 등록한 정기 정비 요청은 하나만 취소할 수 없습니다 — 모두 취소하는 거래(skill:cancel-maintenance-scoped)로 취소합니다' using errcode = '22023';
  end if;
  if v_decision is not null then
    perform pg_advisory_xact_lock(hashtextextended('ent.exec_compensation:' || v_decision || ':' || v_skill || ':' || v_ref, 0));
    select * into v_prior from ent.transactions where decision_id = v_decision and skill = v_skill and ref = v_ref and compensates is not null;
    if found then
      if v_prior.fingerprint <> v_fp then
        raise exception '같은 판단의 같은 되돌리기가 다른 입력으로 이미 실행됐습니다(멱등 충돌)' using errcode = '23505';
      end if;
      return ent.tx_response(v_prior);
    end if;
  end if;

  if v_skill = 'skill:cancel-work-order' then
    -- 잠금 순서: 계수기 → 정비 요청 (함께 등록한 요청 취소 · 정기 정비 초기화와 같은 순서)
    perform 1 from ent.pm_counters where plan_wo = v_ref order by asset for update;
    select * into v_wo from ent.work_orders where id = v_ref for update;
    if not found then raise exception '없는 정비 요청입니다: %', v_ref using errcode = '22023'; end if;
    if v_wo.status <> '배정됨' then
      raise exception '정비 요청 %는 지금 상태(%)에서 취소할 수 없습니다', v_ref, v_wo.status using errcode = '22023';
    end if;
    v_before := to_jsonb(v_wo);
    update ent.work_orders set status = '취소', cancelled_at = now() where id = v_ref;
    -- 이 정비 요청이 이번 차례의 정기 정비 요청이었으면 표시를 지운다 — 남기면 「정기 점검 도래」가 꺼진 채 다시 시작할 수 없다
    update ent.pm_counters set plan_wo = null, plan_window = null, planned_at = null, updated_at = now() where plan_wo = v_ref;
    select to_jsonb(w) into v_after from ent.work_orders w where w.id = v_ref;
    v_asset := v_wo.asset; v_detail := format('%s 정비 요청 %s 취소 · %s', v_wo.asset, v_ref, v_wo.task);
  else                                                         -- skill:cancel-purchase-request
    select * into v_pr from ent.purchase_requests where id = v_ref for update;
    if not found then raise exception '없는 구매 요청입니다: %', v_ref using errcode = '22023'; end if;
    if v_pr.status <> '승인됨 → 발주' then
      raise exception '구매 요청 %는 지금 상태(%)에서 취소할 수 없습니다', v_ref, v_pr.status using errcode = '22023';
    end if;
    v_before := to_jsonb(v_pr);
    update ent.purchase_requests set status = '취소', cancelled_at = now() where id = v_ref;
    -- 수량 발주면 재고의 입고 예정을 되돌린다 — 남기면 취소한 발주가 가용을 부풀려 '재고 보충 필요'가 꺼진 채였다
    if v_pr.qty is not null and v_pr.part_no is not null then
      select * into v_stock from ent.spare_stock where part_no = v_pr.part_no for update;
      if found then
        if v_stock.on_order < v_pr.qty then
          raise exception '%의 입고 예정 %개가 구매 요청 %의 %개보다 적어 되돌릴 수 없습니다', v_pr.part_no, v_stock.on_order, v_ref, v_pr.qty
            using errcode = '22023';
        end if;
        update ent.spare_stock set on_order = on_order - v_pr.qty, updated_at = now() where part_no = v_pr.part_no returning * into v_stock;
        perform ent.refresh_spare_flag(v_pr.part_no);
        insert into ent.stock_movements (part_no, kind, qty, asset, ref, by_whom, reason, on_hand_after, available_after)
        values (v_pr.part_no, 'CANCEL', v_pr.qty, v_pr.asset, v_ref, p->>'by', format('발주 %s 취소', v_ref), v_stock.on_hand,
                v_stock.on_hand - v_stock.reserved + v_stock.on_order);
      end if;
    end if;
    select to_jsonb(r) into v_after from ent.purchase_requests r where r.id = v_ref;
    v_asset := v_pr.asset; v_detail := format('구매 요청 %s 취소 · %s · %s', v_ref, v_pr.part, v_pr.supplier_name);
  end if;

  insert into ent.transactions (id, system, skill, ref, detail, asset, decision_id, option_id, requested_by, fingerprint, compensates, before, after)
  values (ent.new_ref('TX'), v_system, v_skill, v_ref, v_detail, coalesce(p->>'asset', v_asset), v_decision, p->>'option', p->>'by', v_fp,
          v_compensates, v_before, v_after)
  returning * into v_row;
  return ent.tx_response(v_row);
end $$;

revoke execute on function ent.exec_skill(jsonb), ent.exec_compensation(jsonb) from public, anon, authenticated;
grant execute on function ent.exec_skill(jsonb), ent.exec_compensation(jsonb) to service_role;

-- ---------------------------------------------------------------- 7. 표 · 열 설명
--  포털 「지식 › 데이터 원천」에 그대로 보인다. 꼴: 표는 「이름 — 설명」, 열은 뜻(단위는 괄호). 뜻을 확인하지 못한 칸(energy_demand.basic_rate ·
--  maintenance_profiles.oil_risk_per_h · suppliers.key)과 시스템이 쓰는 확인값(transactions.fingerprint)은 비워 둔다.
comment on table ent.assets is '설비 대장 — 설비 코드 · 이름 · 놓인 라인';
comment on column ent.assets.code is '설비 코드';
comment on column ent.assets.name is '설비 이름';
comment on column ent.assets.line is '놓인 공장과 라인';
comment on view ent.production_orders is '생산오더 — 설비마다 지금 돌리는 오더의 납기와 남은 수량 (MES)';
comment on column ent.production_orders.order_id is '생산오더 번호';
comment on column ent.production_orders.asset is '만드는 설비';
comment on column ent.production_orders.item is '만드는 제품';
comment on column ent.production_orders.customer is '고객';
comment on column ent.production_orders.due_at is '납기 일시';
comment on column ent.production_orders.remaining_qty is '지금 남은 수량(개) = 기준 시각에 센 수량 − 그 뒤 계획 속도로 만든 수량. 생산 중(RUNNING)이 아니면 센 수량 그대로';
comment on column ent.production_orders.rate_per_h is '시간당 생산 수량(개)';
comment on column ent.production_orders.hour_value is '시간당 생산 가치(만 원)';
comment on column ent.production_orders.alt_asset is '대신 만들 수 있는 설비';
comment on column ent.production_orders.alt_free_at is '대신할 설비가 비는 일시';
comment on column ent.production_orders.alt_rate_per_h is '대신할 설비의 시간당 생산 수량(개)';
comment on column ent.production_orders.changeover_h is '다른 설비로 옮길 때 드는 전환 시간(시간)';
comment on column ent.production_orders.status is '오더 상태';
comment on column ent.production_orders.moved_from is '옮겨 온 경우 원래 설비';
comment on column ent.production_orders.updated_at is '바뀐 시각';
comment on column ent.production_orders.counted_qty is '기준 시각에 센 남은 수량(개)';
comment on column ent.production_orders.counted_at is '남은 수량을 센 시각(기준 시각)';
comment on table ent.sales_contracts is '판매 계약 — 생산오더에 걸린 고객 등급과 납기 지연 보상 (ERP)';
comment on column ent.sales_contracts.sales_order is '판매 계약 번호';
comment on column ent.sales_contracts.asset is '만드는 설비';
comment on column ent.sales_contracts.order_id is '이어진 생산오더';
comment on column ent.sales_contracts.customer is '고객';
comment on column ent.sales_contracts.customer_tier is '고객 등급(OEM · 일반)';
comment on column ent.sales_contracts.penalty_per_h is '납기를 넘겼을 때 시간당 보상(만 원)';
comment on column ent.sales_contracts.failure_cost is '계획에 없던 고장 한 번의 비용(만 원)';
comment on column ent.sales_contracts.claim_cost is '클레임 한 건의 비용(만 원)';
comment on table ent.fg_inventory is '완제품 재고 — 설비가 만드는 완제품의 재고와 다음 출하 (ERP)';
comment on column ent.fg_inventory.asset is '만드는 설비';
comment on column ent.fg_inventory.fg_item is '완제품';
comment on column ent.fg_inventory.fg_stock is '완제품 재고(개)';
comment on column ent.fg_inventory.ship_at is '다음 출하 일시';
comment on column ent.fg_inventory.warehouse is '창고';
comment on table ent.maintenance_profiles is '설비별 정비 기준 — 쿨러 핀 세척 시간 · 비용, 평균 고장 간격 (CMMS)';
comment on column ent.maintenance_profiles.asset is '설비';
comment on column ent.maintenance_profiles.clean_h is '쿨러 핀 세척에 드는 시간(시간)';
comment on column ent.maintenance_profiles.clean_cost is '쿨러 핀 세척 비용(만 원)';
comment on column ent.maintenance_profiles.mtbf_h is '평균 고장 간격(시간)';
comment on column ent.maintenance_profiles.standby_ready is '예비 펌프로 바로 바꿀 수 있는가(기록이 없으면 바꿀 수 있는 것으로 본다)';
comment on table ent.maintenance_history is '정비 이력 — 지난 정비 작업과 수행 일시 (CMMS)';
comment on column ent.maintenance_history.id is '번호';
comment on column ent.maintenance_history.asset is '설비';
comment on column ent.maintenance_history.wo is '정비 요청 번호';
comment on column ent.maintenance_history.task is '한 일';
comment on column ent.maintenance_history.performed_at is '수행 일시';
comment on table ent.quality_profiles is '고온 구간 로트 — 지난 근무 때 유온이 높은 동안 만든 것으로 기록된 제품과 검사 · 불량 · 클레임 값 (QMS)';
comment on column ent.quality_profiles.asset is '설비';
comment on column ent.quality_profiles.hot_min is '고온으로 기록된 시간(분). 지난 근무 때의 기록이라 지금 유온과 이어지지 않는다';
comment on column ent.quality_profiles.auto_lot is '전수 검사할 로트 번호';
comment on column ent.quality_profiles.auto_qty is '전수 검사할 로트의 수량(개)';
comment on column ent.quality_profiles.auto_defect_p is '전수 검사할 로트의 불량 확률';
comment on column ent.quality_profiles.auto_claim is '전수 검사할 로트의 클레임 금액(만 원)';
comment on column ent.quality_profiles.gen_lot is '샘플 검사할 로트 번호';
comment on column ent.quality_profiles.gen_qty is '샘플 검사할 로트의 수량(개)';
comment on column ent.quality_profiles.gen_defect_p is '샘플 검사할 로트의 불량 확률';
comment on column ent.quality_profiles.gen_claim is '샘플 검사할 로트의 클레임 금액(만 원)';
comment on column ent.quality_profiles.inspect_h is '전수 검사 시간(시간)';
comment on column ent.quality_profiles.inspect_cost is '전수 검사 비용(만 원)';
comment on column ent.quality_profiles.sample_cost is '샘플 검사 비용(만 원)';
comment on table ent.parts is '부품 — 부품 번호 · 이름 · 표준단가 (SCM)';
comment on column ent.parts.part_no is '부품 번호';
comment on column ent.parts.name is '부품 이름';
comment on column ent.parts.std_price is '표준단가(만 원)';
comment on table ent.suppliers is '공급사 — 승인 여부 · 순정 여부 · 품질 점수와 쿨러 코어 견적 (SCM)';
comment on column ent.suppliers.id is '공급사 식별자(지식 지도의 공급사와 같다)';
comment on column ent.suppliers.name is '공급사 이름';
comment on column ent.suppliers.part_no is '견적한 부품';
comment on column ent.suppliers.price is '견적 단가(만 원)';
comment on column ent.suppliers.fail_rate is '불량률';
comment on column ent.suppliers.lead_d is '리드타임(일)';
comment on column ent.suppliers.avl is '승인 공급사(AVL)인가';
comment on column ent.suppliers.oem is '설비 제조사의 순정품 공급사인가';
comment on column ent.suppliers.quality_score is '품질 점수(0 ~ 1)';
comment on table ent.part_quotes is '부품 견적 — 부품마다 공급사의 단가 · 불량률 · 납기 (SCM)';
comment on column ent.part_quotes.part_no is '부품 번호';
comment on column ent.part_quotes.supplier_id is '공급사';
comment on column ent.part_quotes.price is '단가(만 원)';
comment on column ent.part_quotes.fail_rate is '불량률';
comment on column ent.part_quotes.lead_d is '리드타임(일)';
comment on table ent.energy_demand is '전력 수요 — 공장의 계약 전력과 피크 시간 수요 (EMS)';
comment on column ent.energy_demand.site is '공장';
comment on column ent.energy_demand.contract_kw is '계약 전력(kW)';
comment on column ent.energy_demand.demand_kw is '예상 수요(kW)';
comment on column ent.energy_demand.fan_boost_kw is '팬을 최대로 돌릴 때 더 드는 전력(kW)';
comment on column ent.energy_demand.peak_h is '피크 시간의 길이(시간)';
comment on column ent.energy_demand.peak_window is '피크 시간대';
comment on column ent.energy_demand.outdoor_c is '바깥 기온(℃)';
comment on column ent.energy_demand.energy_rate is '전력 단가(만 원/kWh)';
comment on table ent.spare_stock is '예비품 재고 — 가용 재고(현재고 − 정비 예약 + 입고 예정)가 재주문점보다 작으면 예비품 구매 사건이 열린다 (ERP)';
comment on column ent.spare_stock.part_no is '부품 번호';
comment on column ent.spare_stock.on_hand is '현재고(개)';
comment on column ent.spare_stock.reserved is '예정된 정비가 잡아 둔 수량(개)';
comment on column ent.spare_stock.on_order is '발주해 입고를 기다리는 수량(개)';
comment on column ent.spare_stock.reorder_point is '재주문점(개) — 가용 재고가 이보다 작으면 보충할 때다';
comment on column ent.spare_stock.target_stock is '보충해서 맞출 재고(개)';
comment on column ent.spare_stock.reserved_for is '예약한 설비';
comment on column ent.spare_stock.base_on_hand is '업무 데이터를 초기화할 때 돌아갈 현재고(개)';
comment on column ent.spare_stock.base_reserved is '업무 데이터를 초기화할 때 돌아갈 예약 수량(개)';
comment on column ent.spare_stock.below_since is '재주문점 아래로 내려간 시각(회복하면 비움)';
comment on column ent.spare_stock.need_by_days is '재고가 떨어지기까지 남은 날(일)';
comment on column ent.spare_stock.updated_at is '바뀐 시각';
comment on table ent.stock_movements is '재고 이동 — 출고 · 소모 · 발주 · 입고로 재고가 바뀐 기록 (ERP)';
comment on column ent.stock_movements.id is '번호';
comment on column ent.stock_movements.part_no is '부품 번호';
comment on column ent.stock_movements.kind is '종류(ISSUE 출고 · CONSUME 소모 · ORDER 발주 · RECEIPT 입고 · RESET 초기화)';
comment on column ent.stock_movements.qty is '바뀐 수량(개)';
comment on column ent.stock_movements.asset is '설비';
comment on column ent.stock_movements.ref is '이 이동을 낳은 번호(출고 · 정비 요청 · 입고)';
comment on column ent.stock_movements.by_whom is '한 사람';
comment on column ent.stock_movements.reason is '까닭';
comment on column ent.stock_movements.on_hand_after is '바뀐 뒤 현재고(개)';
comment on column ent.stock_movements.available_after is '바뀐 뒤 가용 재고(개)';
comment on column ent.stock_movements.at is '시각';
comment on table ent.purchase_requests is '구매 요청 — 승인한 발주와 입고 예정 (ERP)';
comment on column ent.purchase_requests.id is '발주 번호';
comment on column ent.purchase_requests.part is '품목';
comment on column ent.purchase_requests.part_no is '부품 번호';
comment on column ent.purchase_requests.supplier is '공급사 식별자';
comment on column ent.purchase_requests.supplier_name is '공급사 이름';
comment on column ent.purchase_requests.asset is '쓸 설비';
comment on column ent.purchase_requests.qty is '수량(개)';
comment on column ent.purchase_requests.unit_price is '단가(만 원)';
comment on column ent.purchase_requests.amount is '발주 금액(만 원) — 수량 × 단가';
comment on column ent.purchase_requests.lead_d is '리드타임(일)';
comment on column ent.purchase_requests.delay_d is '공급사가 알린 납기 지연(일)';
comment on column ent.purchase_requests.status is '상태';
comment on column ent.purchase_requests.decision_id is '이 발주를 낸 판단';
comment on column ent.purchase_requests.option_id is '승인한 조치 방법';
comment on column ent.purchase_requests.requested_by is '요청한 사람';
comment on column ent.purchase_requests.created_at is '등록 시각';
comment on column ent.purchase_requests.expected_at is '입고 예정 시각(발주 시각 + 리드타임). 모의 업무 시스템이라 실제로는 몇 분 뒤 입고된다';
comment on column ent.purchase_requests.received_at is '입고 시각';
comment on column ent.purchase_requests.receipt_basis is '입고 시각의 근거(기다림을 줄여 입고했을 때 그 까닭)';
comment on column ent.purchase_requests.cancelled_at is '취소 시각';
comment on table ent.goods_receipts is '입고 — 도착한 부품의 검사 결과와 수량 (ERP)';
comment on column ent.goods_receipts.id is '입고 번호';
comment on column ent.goods_receipts.pr_id is '발주 번호';
comment on column ent.goods_receipts.part_no is '부품 번호';
comment on column ent.goods_receipts.ordered_qty is '발주 수량(개)';
comment on column ent.goods_receipts.qty is '재고에 올린 수량(개) — 검사에 합격한 것';
comment on column ent.goods_receipts.rejected_qty is '불합격 · 반품 수량(개)';
comment on column ent.goods_receipts.fail_rate is '검사 때 읽은 그 공급사의 불량률';
comment on column ent.goods_receipts.lot is '로트 번호';
comment on column ent.goods_receipts.inspection is '검사 결과';
comment on column ent.goods_receipts.decision_id is '이 발주를 낸 판단';
comment on column ent.goods_receipts.received_at is '입고 시각';
comment on column ent.goods_receipts.created_at is '등록 시각';
comment on column ent.goods_receipts.basis is '입고 시각의 근거(기다림을 줄여 입고했을 때 그 까닭). 없으면 실제 시각이다';
comment on table ent.work_orders is '정비 요청 — 승인한 조치로 등록한 정비 (CMMS)';
comment on column ent.work_orders.id is '정비 요청 번호';
comment on column ent.work_orders.asset is '설비';
comment on column ent.work_orders.task is '할 일';
comment on column ent.work_orders.window_label is '언제 할지 — 즉시 · 예정된 정비 시간의 이름과 시작 시각 · 일정 미정';
comment on column ent.work_orders.window_id is '정비 시간 번호';
comment on column ent.work_orders.window_starts_at is '정비 시작 시각';
comment on column ent.work_orders.status is '상태';
comment on column ent.work_orders.decision_id is '이 요청을 낸 판단';
comment on column ent.work_orders.option_id is '승인한 조치 방법';
comment on column ent.work_orders.requested_by is '요청한 사람';
comment on column ent.work_orders.created_at is '등록 시각';
comment on column ent.work_orders.completed_at is '완료 시각';
comment on column ent.work_orders.cancelled_at is '취소 시각';
comment on column ent.work_orders.scope_group is '함께 등록한 요청의 묶음';
comment on column ent.work_orders.maintenance_plan is '승인한 정비 계획';
comment on column ent.work_orders.package is '정비 묶음';
comment on column ent.work_orders.sop is '할 작업의 절차 번호(SOP). 아직 정하지 않았으면 비어 있다';
comment on table ent.task_standards is '표준 작업 — 조치 방법(SOP)마다 설비를 세우는 시간 · 작업비 · 쓰는 부품 (CMMS)';
comment on column ent.task_standards.sop is '조치 방법 번호(SOP)';
comment on column ent.task_standards.name is '작업 이름';
comment on column ent.task_standards.from_profile is '시간과 비용을 「설비별 정비 기준」에서 읽는가';
comment on column ent.task_standards.stop_h is '설비를 세우는 시간(시간)';
comment on column ent.task_standards.labor_cost is '작업비(만 원)';
comment on column ent.task_standards.part_no is '쓰는 부품';
comment on column ent.task_standards.part_qty is '쓰는 수량(개)';
comment on table ent.maintenance_window_rules is '정비 시간 규칙 — 되풀이되는 야간 · 주말 · 월간 정비 시간 (CMMS)';
comment on column ent.maintenance_window_rules.asset is '설비';
comment on column ent.maintenance_window_rules.kind is '종류(N 야간 · W 주말 · M 월간)';
comment on column ent.maintenance_window_rules.label is '이름';
comment on column ent.maintenance_window_rules.first_at is '첫 정비 시간의 시작';
comment on column ent.maintenance_window_rules.period_h is '되풀이 간격(시간)';
comment on column ent.maintenance_window_rules.duration_h is '길이(시간)';
comment on column ent.maintenance_window_rules.crew_size is '그때 일할 수 있는 인원(명)';
comment on table ent.pm_settings is '정기 정비 설정 — 정비 주기 · 허용 오차 · 미리 알릴 시간 (CMMS)';
comment on column ent.pm_settings.id is '번호(한 줄뿐이다)';
comment on column ent.pm_settings.interval_h is '정비 주기(운전시간)';
comment on column ent.pm_settings.tolerance_pct is '허용 오차(%)';
comment on column ent.pm_settings.notice_h is '미리 알리는 시간(운전시간)';
comment on column ent.pm_settings.package is '정비 묶음';
comment on column ent.pm_settings.kit_part_no is '쓰는 부품';
comment on column ent.pm_settings.kit_qty is '쓰는 수량(개)';
comment on table ent.pm_counters is '운전시간 — 설비마다 마지막 정기 정비 뒤의 운전시간 (CMMS)';
comment on column ent.pm_counters.asset is '설비';
comment on column ent.pm_counters.since_pm_h is '마지막 정기 정비 뒤 운전시간(시간)';
comment on column ent.pm_counters.total_h is '누적 운전시간(시간)';
comment on column ent.pm_counters.cycle is '정기 정비 차례';
comment on column ent.pm_counters.last_done_at is '마지막 정기 정비 시각';
comment on column ent.pm_counters.due_since is '정비할 때가 된 시각';
comment on column ent.pm_counters.plan_wo is '이번 차례의 정비 요청';
comment on column ent.pm_counters.plan_window is '이번 차례의 정비 시간';
comment on column ent.pm_counters.planned_at is '정비 요청을 등록한 시각';
comment on column ent.pm_counters.base_since_pm_h is '업무 데이터를 초기화할 때 돌아갈 운전시간(시간)';
comment on column ent.pm_counters.base_total_h is '업무 데이터를 초기화할 때 돌아갈 누적 운전시간(시간)';
comment on column ent.pm_counters.service_position is '정비 주기 안의 차례';
comment on column ent.pm_counters.updated_at is '바뀐 시각';
comment on column ent.pm_counters.read_at is '운전시간을 읽은 시각';
comment on table ent.pm_counter_log is '운전시간 기록 — 운전시간이 바뀐 까닭과 값 (CMMS)';
comment on column ent.pm_counter_log.id is '번호';
comment on column ent.pm_counter_log.asset is '설비';
comment on column ent.pm_counter_log.kind is '종류(ADVANCE 운전시간 더하기 · RESET 정비 완료 · BASE 초기화)';
comment on column ent.pm_counter_log.delta_h is '바뀐 운전시간(시간)';
comment on column ent.pm_counter_log.since_after is '바뀐 뒤, 마지막 정기 정비 뒤 운전시간(시간)';
comment on column ent.pm_counter_log.total_after is '바뀐 뒤 누적 운전시간(시간)';
comment on column ent.pm_counter_log.cycle is '정기 정비 차례';
comment on column ent.pm_counter_log.ref is '이 변화를 낳은 번호';
comment on column ent.pm_counter_log.by_whom is '한 사람';
comment on column ent.pm_counter_log.reason is '까닭';
comment on column ent.pm_counter_log.at is '시각';
comment on view ent.pm_status is '정기 정비 상태 — 정비까지 남은 운전시간 · 다가오는 정비 시간 · 함께 정비할 설비 · 부품 (CMMS)';
comment on column ent.pm_status.asset is '설비';
comment on column ent.pm_status.plan_id is '정비 계획 번호';
comment on column ent.pm_status.package is '정비 묶음';
comment on column ent.pm_status.cycle is '정기 정비 차례';
comment on column ent.pm_status.pm_since_h is '마지막 정기 정비 뒤 운전시간(시간)';
comment on column ent.pm_status.pm_total_h is '누적 운전시간(시간)';
comment on column ent.pm_status.pm_interval_h is '정비 주기(운전시간)';
comment on column ent.pm_status.pm_tolerance_pct is '허용 오차(%)';
comment on column ent.pm_status.pm_notice_h is '미리 알리는 시간(운전시간)';
comment on column ent.pm_status.pm_due_in_h is '정비 주기까지 남은 운전시간(시간)';
comment on column ent.pm_status.pm_limit_in_h is '허용 한계까지 남은 운전시간(시간)';
comment on column ent.pm_status.pm_window_open is '정비해도 되는 때인가(주기에서 허용 오차를 뺀 때부터)';
comment on column ent.pm_status.pm_due is '정비를 알릴 때가 됐는가';
comment on column ent.pm_status.pm_over_limit is '허용 한계를 넘었는가';
comment on column ent.pm_status.pm_alert is '정비할 때가 됐는데 이번 차례의 정비 요청이 없는가';
comment on column ent.pm_status.night_window_id is '다음 야간 정비 시간 번호';
comment on column ent.pm_status.night_window_at is '다음 야간 정비 시작 시각';
comment on column ent.pm_status.night_window_in_h is '다음 야간 정비까지(시간)';
comment on column ent.pm_status.weekend_window_in_h is '다음 주말 정비까지(시간)';
comment on column ent.pm_status.monthly_window_in_h is '다음 월간 정비까지(시간)';
comment on column ent.pm_status.night_within_limit is '다음 야간 정비가 허용 한계 안인가';
comment on column ent.pm_status.weekend_within_limit is '다음 주말 정비가 허용 한계 안인가';
comment on column ent.pm_status.monthly_within_limit is '다음 월간 정비가 허용 한계 안인가';
comment on column ent.pm_status.night_crew_size is '다음 야간 정비 때 인원(명)';
comment on column ent.pm_status.bundle_peer is '함께 정비할 수 있는 설비';
comment on column ent.pm_status.bundle_peer_since_h is '그 설비의 마지막 정기 정비 뒤 운전시간(시간)';
comment on column ent.pm_status.bundle_peer_limit_in_h is '그 설비의 허용 한계까지 남은 운전시간(시간)';
comment on column ent.pm_status.hours_since_pm is '마지막 정기 정비 뒤 운전시간(시간)';
comment on column ent.pm_status.hours_at_next_window is '다음 야간 정비 때의 운전시간(시간) = 읽은 운전시간 + 읽은 시각부터 그때까지';
comment on column ent.pm_status.hours_at_following_window is '다음 월간 정비 때의 운전시간(시간) = 읽은 운전시간 + 읽은 시각부터 그때까지';
comment on column ent.pm_status.pm_crew_available is '다음 야간 정비 때 인원(명)';
comment on column ent.pm_status.spare_available is '정비에 쓸 부품의 가용 재고(개)';
comment on column ent.pm_status.kit_part_no is '정비에 쓰는 부품';
comment on column ent.pm_status.kit_qty is '정비에 쓰는 수량(개)';
comment on column ent.pm_status.spare_gap_after_pm is '한 대를 정비한 뒤 가용 재고에서 재주문점을 뺀 수(개)';
comment on column ent.pm_status.spare_gap_after_bundle is '두 대를 정비한 뒤 가용 재고에서 재주문점을 뺀 수(개)';
comment on column ent.pm_status.last_done_at is '마지막 정기 정비 시각';
comment on column ent.pm_status.due_since is '정비할 때가 된 시각';
comment on column ent.pm_status.following_window_id is '다음 월간 정비 시간 번호';
comment on column ent.pm_status.following_window_at is '다음 월간 정비 시작 시각';
comment on column ent.pm_status.pm_planned_wo is '이번 차례의 정비 요청';
comment on column ent.pm_status.pm_planned_window is '이번 차례의 정비 시간';
comment on column ent.pm_status.pm_planned_at is '정비 요청을 등록한 시각';
comment on column ent.pm_status.updated_at is '바뀐 시각';
comment on column ent.pm_status.pm_read_at is '운전시간을 읽은 시각';
comment on table ent.pm_part_reservations is '정비 부품 예약 — 정비 요청이 잡아 둔 부품 (CMMS)';
comment on column ent.pm_part_reservations.work_order is '정비 요청 번호';
comment on column ent.pm_part_reservations.part_no is '부품 번호';
comment on column ent.pm_part_reservations.qty is '수량(개)';
comment on column ent.pm_part_reservations.released_at is '예약을 푼 시각';
comment on column ent.pm_part_reservations.stock_effect is '부품을 다루는 법(reserve 예약 · issue 창고에서 출고)';
comment on table ent.transactions is '거래 기록 — 승인한 조치가 업무 시스템에 남긴 모든 거래';
comment on column ent.transactions.id is '거래 번호';
comment on column ent.transactions.t is '거래 시각';
comment on column ent.transactions.system is '업무 시스템';
comment on column ent.transactions.skill is '거래 종류';
comment on column ent.transactions.ref is '만들거나 바꾼 기록의 번호';
comment on column ent.transactions.detail is '내용';
comment on column ent.transactions.asset is '설비';
comment on column ent.transactions.decision_id is '이 거래를 낸 판단';
comment on column ent.transactions.option_id is '승인한 조치 방법';
comment on column ent.transactions.requested_by is '요청한 사람';
comment on column ent.transactions.compensates is '이 거래가 되돌린 거래';
comment on column ent.transactions.before is '거래 전의 기록(새로 만든 거래는 비어 있다)';
comment on column ent.transactions.after is '거래 뒤의 기록';
comment on view ent.skill_contracts is '거래의 되돌리기 규칙 — 거래마다 되돌리는 거래와, 되돌릴 수 없는 까닭';
comment on column ent.skill_contracts.skill is '거래 종류';
comment on column ent.skill_contracts.system is '업무 시스템';
comment on column ent.skill_contracts.kind is 'forward 거래 · inverse 되돌리는 거래';
comment on column ent.skill_contracts.inverse is '이 거래를 되돌리는 거래';
comment on column ent.skill_contracts.irreversible_reason is '되돌릴 수 없는 까닭';
comment on table ent.production_order_base is '생산오더의 기준 기록 — 기준 시각에 센 남은 수량. 지금 남은 수량은 production_orders가 계산한다 (MES)';
comment on column ent.production_order_base.counted_qty is '기준 시각에 센 남은 수량(개)';
comment on column ent.production_order_base.counted_at is '남은 수량을 센 시각(기준 시각)';
