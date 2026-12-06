# 결과 파일의 꼴

`python run.py write`가 `output/judgement.json`을 씁니다.

- `criteria`: 쓴 조치 기준의 자리
- `decisions`: 정한 것(1순위로 내줄 기준)과 비교 기준 문장
- `events`: 경보마다
  - `id` · `asset`
  - `candidates`: 조치 후보마다 `sop` · `status`(허용 · 제외) · `hits`(맞은 규칙 — `rule_id` · `result` · `reason` · `source` · `conditions`) ·
    `unknown`(확인되지 않은 조건이 있는 규칙 — `missing`에 값이 빈 입력) · `comparison`(비용 · 생산 · 품질 · 에너지 · 감점 · 비교값, 견주지 않았으면 null) ·
    `not_compared`(값이 없어 견주지 못한 까닭) · `rank`(비교값 순위) · `held_back`(1순위로 내주지 않고 뒤에 보이는 까닭)
  - `not_candidates`: 후보가 아닌 SOP와 까닭
  - `order`: 내줄 차례 · `top`: 1순위로 내줄 후보

## 내 조치 기준을 쓸 때

조치 기준 만들기 실습의 `output/sop.json`과 `output/decision_table.csv`를 `app/features/criteria/`에 함께 복사하면 그 기준으로 판정합니다. 제공 기준 `data/criteria/`는 그대로 둡니다.

## output/action_review.json · output/action_review.md

`python run.py review`가 고른 경보 하나의 판정을 받는 사람이 읽는 한 장으로 씁니다. `.md`는 같은 내용을 사람이 읽는 글로 쓴 것입니다.

- `alarm` · `asset` · `reader`(받는 사람) · `top`(1순위) · `decision`(1순위로 내준 기준) · `note`(1순위는 실행 승인이 아니라는 안내)
- `candidates`: 후보마다 `sop` · `name` · `status`(허용 · 제외) · `place`(내줄 차례) · `reasons`(걸린 규칙과 확인되지 않은 조건) · `sources`(규칙의 출처와 SOP의 절) ·
  `comparison`(비교값) · `held_back`(1순위로 내주지 않고 뒤에 둔 까닭) · `not_compared`(비교값을 내지 못한 까닭) · `role`(담당 역할) · `check`(추가로 확인할 것) · `evidence`(그 근거 줄)
