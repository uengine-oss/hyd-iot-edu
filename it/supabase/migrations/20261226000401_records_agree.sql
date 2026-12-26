-- 2026-12-26 업무 DB 의 여러 자리가 같은 일을 다르게 말하던 것 — 정비 이름 · 예약한 설비 · 정비 시간. 교대 인계안을 쓰는 AI 가 이 세 곳을 모두 「기록이 서로 다르니
-- 먼저 확정해야 한다」고 적었다(11회차 2호기 인계안을 실제 AI 로 두 번 받음). 기록이 정말 어긋난 것이 아니라 업무 DB 가 다 말하지 않은 것이라, 말하는 쪽을 고친다.
--
--  1. 정기 정비 상태(ent.pm_status)의 정비 묶음이 늘 설정의 기본 묶음 「2,000 h 정기 점검」이었다. 2호기는 누적 12,000 h 의 여섯 번째 차례라 「4,000 h 정기 점검」을 등록했는데,
--     그 까닭은 정비 요청의 정비 계획 안에만 있었다. 이번 차례의 정비를 등록했으면 그 정비의 이름 · 절차 · 몇 번째 차례인지를 말한다. 등록 전에는 전과 같다.
--  2. 예비품 재고의 예약한 설비(reserved_for)가 처음에 적은 설비 하나뿐이라, 2호기 정비가 하나를 더 잡아 예약이 3개가 돼도 「HYD-03」이었다(예약이 없는 부품에도 설비가 적혀 있었다).
--     이제 어느 설비가 몇 개 잡았는지를 적고(「HYD-02 1개 · HYD-03 2개」), 정비 부품 예약이 생기거나 풀릴 때마다 다시 적는다. 전부터 잡혀 있던 예약의 설비는
--     base_reserved_for 에 둔다.
--  3. [되돌리기]와 시나리오 시작은 업무 시각의 기준을 지금으로 옮기는데(ent.reanchor_scenario_times), 정기 정비를 이미 등록한 설비의 정비 시간까지 옮겨 등록한 시각과 정비 일정이
--     어긋났다(23:06 에 등록한 뒤 다른 설비를 되돌리면 일정은 23:50). 등록해 둔 정비가 아직 시작하지 않은 설비의 정비 시간과 운전시간을 읽은 시각은 옮기지 않는다. 정비 요청이
--     풀리면(취소 · 초기화 · 완료) 다시 나머지 설비와 같은 기준으로 돌아간다.
--  4. 이미 쓰던 DB: 예약한 설비를 지금 예약대로 다시 적고, 이미 어긋난 정비 일정은 등록한 정비 시간에 맞춘다. 정비 요청 · 발주 · 재고 수량은 바꾸지 않는다.
--  5. 표 · 열 설명(도구 describe_* 와 「지식 › 데이터 원천」에 그대로 보인다). AI 는 두 기록이 달라 보일 때 이 설명을 먼저 읽는다.

-- ---------------------------------------------------------------- 1. 정기 정비 상태: 이번 차례에 등록한 정비
create or replace view ent.pm_status as
select c.asset, 'PM-' || c.asset || '-2000' as plan_id,
       coalesce((select format('%s (%s) — 누적 운전시간 %s h 차례, %s번째 정기 정비', planned.package->>'package_name', planned.package->>'package_sop',
                               to_char((planned.package->>'next_due_total_h')::numeric, 'FM999,999,999'), planned.package->>'service_position')
                   from ent.work_orders planned where planned.id = c.plan_wo and planned.package ? 'package_name'), st.package) as package,
       c.cycle,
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

-- 판단이 읽는 한 행은 전과 같다: package 는 설정의 기본 묶음이고(package_semantics 가 그렇다고 말한다), 이번 차례에 등록한 정비는 selected_service · existing_pm_order 에 있다
create or replace function ent.pm_scope_row(p_asset text) returns jsonb language sql stable as $$
  select to_jsonb(v)||jsonb_build_object('package',s.package,'service_position',c.service_position,'pm_cycle',c.cycle,
    'package_semantics','base_interval_configuration','configured_base_package',s.package,
    'selected_service',(select package from ent.work_orders where id=c.plan_wo and maintenance_plan is not null),
    'existing_pm_order',(select to_jsonb(w)||jsonb_build_object('reserved_parts',
      coalesce((select jsonb_agg(jsonb_build_object('part_no',r.part_no,'qty',r.qty)) from ent.pm_part_reservations r
        where r.work_order=w.id and r.released_at is null and r.stock_effect='reserve'),'[]'::jsonb))
      from ent.work_orders w where w.id=c.plan_wo and w.asset=c.asset))
  from ent.pm_status v join ent.pm_counters c on c.asset=v.asset cross join ent.pm_settings s where v.asset=p_asset;
$$;

-- ---------------------------------------------------------------- 2. 예비품 재고: 어느 설비가 몇 개 잡았나
alter table ent.spare_stock add column if not exists base_reserved_for text;
update ent.spare_stock set base_reserved_for = reserved_for where base_reserved > 0 and base_reserved_for is null;

create or replace function ent.spare_reserved_for(p_part text) returns text language sql stable as $$
  select string_agg(format('%s %s개', held.asset, held.qty), ' · ' order by held.asset)
    from (select h.asset, sum(h.qty)::integer as qty
            from (select coalesce(s.base_reserved_for, '설비가 적히지 않음') as asset, s.base_reserved::numeric as qty
                    from ent.spare_stock s where s.part_no = p_part and s.base_reserved > 0
                  union all
                  select w.asset, r.qty from ent.pm_part_reservations r join ent.work_orders w on w.id = r.work_order
                   where r.part_no = p_part and r.stock_effect = 'reserve' and r.released_at is null) h
           group by h.asset) held
$$;
revoke execute on function ent.spare_reserved_for(text) from public, anon, authenticated;
grant execute on function ent.spare_reserved_for(text) to service_role;

-- 정비 부품 예약이 생기거나 풀릴 때마다(등록 · 함께 등록한 요청 취소 · 정기 정비 초기화) 예약한 설비가 달라진 재고 줄만 다시 적는다. 거래마다 적게 하면 차례를 탄다 —
-- 취소는 재고를 먼저 고치고 예약을 나중에 풀어, 그 자리에서 적으면 취소한 정비의 설비가 남는다. 잠금은 다른 거래와 같이 부품 번호 차례로 잡는다
create or replace function ent.write_spare_reserved_for() returns trigger language plpgsql as $$
begin
  perform 1 from ent.spare_stock s where s.reserved_for is distinct from ent.spare_reserved_for(s.part_no) order by s.part_no for update;
  update ent.spare_stock s set reserved_for = ent.spare_reserved_for(s.part_no), updated_at = now() where s.reserved_for is distinct from ent.spare_reserved_for(s.part_no);
  return null;
end $$;
revoke execute on function ent.write_spare_reserved_for() from public, anon, authenticated;
drop trigger if exists pm_part_reservations_reserved_for on ent.pm_part_reservations;
create trigger pm_part_reservations_reserved_for after insert or update or delete on ent.pm_part_reservations
  for each statement execute function ent.write_spare_reserved_for();

-- ---------------------------------------------------------------- 3. 업무 시각의 기준을 지금으로: 등록해 둔 정비의 일정은 그대로
create or replace function ent.reanchor_scenario_times() returns void language plpgsql as $$
declare v_planned text[];      -- 정기 정비를 등록했고 그 정비 시간이 아직 오지 않은 설비
begin
  select coalesce(array_agg(c.asset), '{}') into v_planned from ent.pm_counters c join ent.work_orders w on w.id = c.plan_wo
   where w.status = '접수됨' and w.completed_at is null and w.window_starts_at > now();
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
  update ent.pm_counters set read_at = now() where asset <> all (v_planned);
  -- 예정된 정비 시간 규칙의 첫 창 = 지금 + 9 h(야간) · + 105 h(주말) · + 280 h(월간). 「다음 야간 정비 시간」은 이 규칙 한 곳에서 나온다
  update ent.maintenance_window_rules set first_at = now() + make_interval(hours => case kind when 'N' then 9 when 'W' then 105 else 280 end) where asset <> all (v_planned);
end $$;

-- 정비 요청이 풀린 설비(취소 · 초기화 · 완료)는 다시 나머지 설비와 같은 기준을 쓴다. 등록한 동안 붙잡아 둔 정비 시간이 혼자 앞서 있으면, 두 대를 함께 정비할 때 쓰는 「같은 정비 시간」이
-- 없어진다 — 다른 처리 건이 진행 중이면 기준을 옮기지 않으므로(scenario_buttons.may_reanchor) 초기화해도 갈라진 채 남는다. 이름은 pm_counters_clear_plan(완료 때 표시를 지움) 뒤에 돌게 짓는다
create or replace function ent.rejoin_scenario_times() returns trigger language plpgsql as $$
begin
  update ent.maintenance_window_rules r set first_at = o.first_at
    from (select w.kind, max(w.first_at) as first_at from ent.maintenance_window_rules w join ent.pm_counters c on c.asset = w.asset
           where w.asset <> new.asset and c.plan_wo is null group by w.kind) o
   where r.asset = new.asset and r.kind = o.kind and r.first_at < o.first_at;
  new.read_at := greatest(new.read_at, (select max(c.read_at) from ent.pm_counters c where c.asset <> new.asset and c.plan_wo is null));
  return new;
end $$;
revoke execute on function ent.rejoin_scenario_times() from public, anon, authenticated;
drop trigger if exists pm_counters_rejoin_times on ent.pm_counters;
create trigger pm_counters_rejoin_times before update on ent.pm_counters for each row
  when (old.plan_wo is not null and new.plan_wo is null) execute function ent.rejoin_scenario_times();

-- ---------------------------------------------------------------- 4. 이미 쓰던 DB
update ent.spare_stock set reserved_for = ent.spare_reserved_for(part_no) where reserved_for is distinct from ent.spare_reserved_for(part_no);

-- 등록한 정비 시간(번호 MW-<설비>-<종류>-<시작 시각>)이 정비 일정에 없는 설비: 등록한 뒤 기준이 옮겨 간 만큼 그 설비의 정비 시간과 운전시간을 읽은 시각을 함께 되돌린다
with moved as (
  select c.asset, w.window_starts_at - r.first_at as gap
    from ent.pm_counters c
    join ent.work_orders w on w.id = c.plan_wo and w.status = '접수됨' and w.completed_at is null and w.window_starts_at > now()
    join ent.maintenance_window_rules r on r.asset = c.asset and w.window_id like 'MW-' || r.asset || '-' || r.kind || '-%'
   where not exists (select 1 from ent.next_maintenance_windows(c.asset, 60) x where x.id = w.window_id)),
 windows as (update ent.maintenance_window_rules r set first_at = r.first_at + m.gap from moved m where r.asset = m.asset)
update ent.pm_counters c set read_at = least(now(), c.read_at + m.gap) from moved m where c.asset = m.asset;

-- ---------------------------------------------------------------- 5. 설명 (「짧은 이름 — 설명」. 화면의 표 머리글은 줄표 앞의 이름만 쓴다)
comment on column ent.pm_status.package is '정비 묶음 — 정비 요청을 등록했으면 이번 정비의 이름(누적 운전시간의 차례에 따라 2,000 h · 4,000 h · 8,000 h 점검), 아직이면 설정의 기본 묶음';
comment on column ent.pm_status.plan_id is '정비 계획 번호 — 끝의 2000은 기본 주기이지 이번 정비의 종류가 아니다';
comment on column ent.pm_status.cycle is '정기 정비 차례 — 이 시스템에서 센 것이라 처음이 1이다. 누적 운전시간으로 몇 번째 정비인지는 package 에 있다';
comment on column ent.pm_counters.cycle is '정기 정비 차례 — 이 시스템에서 센 것이라 처음이 1이다. 누적 운전시간으로 몇 번째 정비인지는 ent.pm_status.package 에 있다';
comment on column ent.pm_counters.service_position is '마지막으로 한 정기 정비의 차례 — 비어 있으면 누적 운전시간을 정비 주기로 나눠 센다';
comment on column ent.pm_settings.package is '정비 묶음 — 기본 주기(2,000 h)마다 하는 것. 차례에 따라 4,000 h · 8,000 h 점검으로 바뀌므로 정비 요청의 이름과 달라도 어긋난 것이 아니다. 이번 차례의 정비는 ent.pm_status.package 에 있다';
comment on column ent.spare_stock.reserved is '예정된 정비가 잡아 둔 수량(개) — 어느 설비가 몇 개 잡았는지는 reserved_for 에 있다';
comment on column ent.spare_stock.reserved_for is '예약한 설비 — 설비마다 잡아 둔 수량이며, 합치면 reserved 와 같다. 정비 요청이 잡은 것은 ent.pm_part_reservations 에도 한 줄씩 있고, 거기 없는 것은 정비 요청 없이 전부터 잡혀 있던 예약이다';
comment on column ent.spare_stock.base_reserved_for is '업무 데이터를 초기화할 때 돌아갈 예약의 설비 — 정비 요청 없이 전부터 잡혀 있던 것';
comment on table ent.pm_part_reservations is '정비 부품 예약 — 정비 요청이 잡아 둔 부품. 정비 요청 없이 전부터 잡혀 있던 예약은 여기 없고, 둘을 합친 것은 예비품 재고(ent.spare_stock)의 reserved_for 에 있다 (CMMS)';
comment on column ent.work_orders.option_id is '승인한 조치 방법 — 언제 · 어떻게 할지를 고른 것이다. 할 작업의 절차는 sop 에 있다';
comment on column ent.work_orders.package is '정비 묶음 — 정기 정비면 이번 정비의 이름 · 절차 · 누적 운전시간의 몇 번째 차례인지';
comment on column ent.work_orders.maintenance_plan is '승인한 정비 계획 — 승인할 때의 재고 · 인원 · 정비 시간을 적어 둔 것이라 지금 값과 다를 수 있다. 지금 값은 각 표에서 읽는다';
comment on column ent.purchase_requests.asset is '쓸 설비 — 들어온 부품은 예비품 재고에 함께 쌓이므로 다른 설비의 정비에도 쓴다';
comment on column ent.stock_movements.kind is '종류(ISSUE 출고 · CONSUME 소모 · ORDER 발주 · RECEIPT 입고 · CANCEL 발주 취소 · RESET 초기화) — RESET 은 업무 데이터를 처음 값으로 되돌린 기록이라, 지금 재고는 그 줄의 on_hand_after 부터 이어진다';
comment on column ent.suppliers.part_no is '견적한 부품 — 이 표의 견적은 쿨러 코어뿐이고, 다른 부품의 견적은 ent.part_quotes 에 있다';
comment on column ent.suppliers.avl is '승인 공급사(AVL)인가 — 부품마다가 아니라 공급사마다 하나다';
