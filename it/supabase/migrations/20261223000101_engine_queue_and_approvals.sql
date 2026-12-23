-- 2026-12-23 처리 건 엔진: 승인 기록은 승인 단계마다 하나 · 사람이 기다리는 AI 일을 먼저 · 처리 건 목록을 이어서 읽기.
--
--  1. 승인 기록(process_approval_outbox)은 판단마다 하나였다(unique (tenant_id, decision_id)). 구매 담당이 승인한 안을 구매팀장이 한 번 더 승인하는
--     흐름에서 둘째 승인이 「이미 승인됐습니다」로 막혀 처리 건이 끝나지 않았다. 기록의 열쇠는 이미 승인 단계(todo_id)다 — 판단마다 하나라는 제약을
--     지우고, 판단으로 찾는 색인만 남긴다. 같은 단계를 두 번 승인하는 것은 기본 키가 막는다.
--  2. AI 워커는 한 번에 하나만 돈다. 집는 차례가 처리 건을 연 시각 하나라, 긴 문서를 구간마다 추출하는 동안(구간 하나에 몇 분 ~ 20분) 질문과 진짜
--     경보의 판단이 남은 구간이 모두 끝날 때까지 기다렸다. 사람이 기다리는 일을 먼저 집고, 문서 추출 · 문서 질문 점검 · 열 뜻 찾기는 그 뒤에 집는다.
--     이미 도는 일을 끊지는 않는다(지금 구간이 끝나면 다음 차례가 사람이 기다리는 일이다). 함수의 다른 동작은 021 그대로다.
--  3. 처리 건 목록은 가장 최근 50 ~ 500건만 읽을 수 있었다. 시각 + 번호로 이어 읽는 색인과, 사건 처리 건과 시스템 작업(질문 · 추출)을 가르는 함수를 둔다.
--     무엇이 시스템 작업인지는 이 두 함수가 정본이다(process 의 목록 · 워커의 집는 차례가 함께 쓴다).

alter table public.process_approval_outbox drop constraint if exists process_approval_outbox_tenant_id_decision_id_key;
create index if not exists ix_approval_decision on public.process_approval_outbox (tenant_id, decision_id);

-- 사람이 화면 앞에서 기다리지 않는 AI 일(문서 등록의 추출 · 문서 질문 점검 · 옛 DB 열 뜻 찾기)
create or replace function public.is_background_job(p_def text) returns boolean
language sql immutable as $$ select p_def in ('manual_source_extraction', 'manual_golden_check', 'legacy_column_meaning') $$;

-- 사건 처리 건이 아닌 것: 다른 화면(질문하기 · 문서 등록)이 여는 처리 건
create or replace function public.is_system_job(p_def text) returns boolean
language sql immutable as $$ select p_def = 'ask_agent' or public.is_background_job(p_def) $$;

create index if not exists ix_proc_inst_page on public.bpm_proc_inst (tenant_id, start_date desc, proc_inst_id desc) where not is_deleted;
-- 같은 질문을 다시 보낸 요청 id 찾기(procdb.find_event_instance) — 묶인 질문이 있는 처리 건만 훑는다
create index if not exists ix_proc_inst_coalesced on public.bpm_proc_inst (tenant_id, proc_def_id)
  where variables_data @> '[{"key":"_runtime_coalescing"}]'::jsonb;

create or replace function public.claim_process_workitems(
  p_consumer text, p_limit integer, p_tenant text, p_instance text,
  p_orch text, p_kind text
) returns setof public.todolist language plpgsql volatile as $$
begin
  if p_kind not in ('worker','engine') then raise exception 'invalid claim kind'; end if;
  if p_limit is null or p_limit < 1 then return; end if;
  return query
  with eligible as materialized (
    select w.id,w.proc_inst_id,w.start_date from public.todolist w
    where (p_tenant is null or w.tenant_id=p_tenant)
      and (p_instance is null or w.proc_inst_id=p_instance)
      and ((p_kind='worker' and w.status='IN_PROGRESS'
            and (p_orch is null or p_orch='' or w.agent_orch::text=p_orch)
            and ((w.agent_mode in ('DRAFT','COMPLETE') and w.draft is null and w.draft_status is null)
                 or w.draft_status='FB_REQUESTED'
                 or (w.draft_status='STARTED' and w.lease_until is not null and w.lease_until < now() and w.claim_count < 3)))
           or (p_kind='engine' and w.status='SUBMITTED' and w.consumer is null))
  ), parents as materialized (
    select i.proc_inst_id from public.bpm_proc_inst i
    where i.status='RUNNING' and not i.is_deleted
      and (p_tenant is null or i.tenant_id=p_tenant)
      and exists(select 1 from eligible e where e.proc_inst_id=i.proc_inst_id)
    -- 사람이 기다리는 일 먼저, 그 안에서는 먼저 열린 처리 건부터(엔진의 집기는 021 그대로 — 열린 차례)
    order by (p_kind='worker' and public.is_background_job(i.proc_def_id)), i.start_date, i.proc_inst_id
    limit p_limit for update of i skip locked
  ), picked as materialized (
    select w.id from public.todolist w join parents p using(proc_inst_id)
    join eligible e on e.id=w.id
    where ((p_kind='worker' and w.status='IN_PROGRESS'
            and ((w.agent_mode in ('DRAFT','COMPLETE') and w.draft is null and w.draft_status is null)
                 or w.draft_status='FB_REQUESTED'
                 or (w.draft_status='STARTED' and w.lease_until is not null and w.lease_until < now() and w.claim_count < 3)))
           or (p_kind='engine' and w.status='SUBMITTED' and w.consumer is null))
    order by w.start_date,w.id limit p_limit for update of w skip locked
  )
  update public.todolist w set consumer=p_consumer,
    draft_status=case when p_kind='worker' then 'STARTED'::public.draft_status else w.draft_status end,
    lease_until=case when p_kind='worker' then now()+interval '120 seconds' else w.lease_until end,
    -- reclaim (old draft_status STARTED) accumulates; a fresh claim or a re-claim after a person's answer starts at 1
    claim_count=case when p_kind='worker' and w.draft_status='STARTED' then w.claim_count+1
                     when p_kind='worker' then 1 else w.claim_count end,
    log=case when p_kind='worker' and w.draft_status='STARTED'
             then coalesce(w.log,'')||'[Lease expired: reclaimed by '||p_consumer||' (claim '||(w.claim_count+1)||')] ' else w.log end
  from picked where w.id=picked.id returning w.*;
end $$;
