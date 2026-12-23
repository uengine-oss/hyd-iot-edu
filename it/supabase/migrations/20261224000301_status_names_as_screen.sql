-- 2026-12-24 정비 요청 · 발주의 상태를 화면과 같은 이름으로 적는다: 「배정됨」 → 「접수됨」, 「승인됨 → 발주」 → 「발주함 · 입고 대기」.
--
-- 전에는 업무 DB 에 옛 이름을 두고 화면만 새 이름을 덧씌웠다. 그래서 같은 상태를 사람은 화면에서 「접수됨」으로, AI 에이전트는 업무 DB 에서 「배정됨」으로 읽었다.
-- 11회차 실습에서 학생이 화면을 보고 적은 답안지(접수됨)로 에이전트의 인계안(배정됨)을 한 줄씩 맞춰 보면, 맞는 답을 틀렸다고 매기게 됐다. 이름은 업무 DB 한 곳이 갖는다.
--
--  1. 이 이름을 적거나 견주는 업무 함수(ent.exec_skill · exec_compensation · reset_pm_counters · reset_spare_stock)와 두 표의 기본값. 낱말만 바꾸고 동작은 그대로다.
--  2. 이미 쓰던 DB 의 줄. 거래 기록이 갖고 있는 그때의 사진(before · after)과 처리 건이 들고 있는 영수증 · 승인할 때 본 정비 요청(expected_order)의 status 칸도 함께
--     바꾼다 — 되돌리기와 일정 변경이 그 사진을 지금 줄과 통째로 견주므로, 한쪽만 바꾸면 「그 사이 바뀌었다」며 거절한다. AI 가 쓴 글과 일어난 일을 적은 문장은 그때 것
--     그대로다. 이름만 바뀐 것이라 처리 건의 고친 시각도, 지식 지도에 다시 실을 일도 만들지 않는다(그 표의 트리거를 잠깐 끈다).

do $$
declare f oid;
begin
  for f in select p.oid from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'ent' and p.prosrc ~ '배정됨|승인됨 → 발주' loop
    execute replace(replace(pg_get_functiondef(f), '배정됨', '접수됨'), '승인됨 → 발주', '발주함 · 입고 대기');
  end loop;
end $$;

alter table ent.work_orders alter column status set default '접수됨';
alter table ent.purchase_requests alter column status set default '발주함 · 입고 대기';
update ent.work_orders set status = '접수됨' where status = '배정됨';
update ent.purchase_requests set status = '발주함 · 입고 대기' where status = '승인됨 → 발주';

alter table public.todolist disable trigger user;
alter table public.bpm_proc_inst disable trigger user;
do $$
declare c record;
begin
  for c in select * from (values ('ent.transactions', 'before'), ('ent.transactions', 'after'), ('public.todolist', 'output'), ('public.bpm_proc_inst', 'variables_data')) as x(t, k) loop
    execute format('update %s set %I = replace(replace(%I::text, %L, %L), %L, %L)::jsonb where %I::text ~ %L', c.t, c.k, c.k,
                   '"status": "배정됨"', '"status": "접수됨"', '"status": "승인됨 → 발주"', '"status": "발주함 · 입고 대기"', c.k, '"status": "(배정됨|승인됨 → 발주)"');
  end loop;
end $$;
alter table public.todolist enable trigger user;
alter table public.bpm_proc_inst enable trigger user;
