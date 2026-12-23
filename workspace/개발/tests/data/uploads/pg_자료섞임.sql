-- MES: 생산 지시
create table work_orders ( -- MES: 생산 지시
  id bigint primary key, -- 번호
  equipment text references assets(code), -- 설비 코드
  due_at timestamptz, -- 납기
  qty numeric(10,2) -- 수량
);
comment on column work_orders.qty is '주문 수량(개)';
COPY public.work_orders (id, equipment, due_at, qty) FROM stdin;
1	HYD-01	2026-12-01 00:00:00+09	3.5
2	It's "ok" (가	\N	1
\.

create table extra ( id int primary key, note text );
