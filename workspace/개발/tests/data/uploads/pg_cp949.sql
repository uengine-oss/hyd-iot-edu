-- MES: 생산 지시
create table work_orders ( -- MES: 생산 지시
  id bigint primary key, -- 번호
  equipment text references assets(code), -- 설비 코드
  due_at timestamptz, -- 납기
  qty numeric(10,2) -- 수량
);
comment on column work_orders.qty is '주문 수량(개)';
