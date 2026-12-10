---
name: cooler-alarm-response
description: 유압 파워팩의 쿨러 경보(COOLER_DEGRADATION) 한 건을 받아 원인 후보를 좁히고, 지금 할 조치와 사람이 정할 것까지 아침 담당에게 넘긴다. 밤사이 온 쿨러 경보를 맡았을 때 쓴다.
---
# 쿨러 경보 대응

쿨러 경보 한 건을 받아, 원인 후보를 좁히고 아침 담당이 「그래서 무엇을 하면 되나」까지 받게 정해 둔 형식으로 넘긴다.

## 받은 그래프의 스키마
노드 종류와 주요 속성:
- Asset(id 예: HYD-01, name, model) — 설비
- Component(id 예: HYD-01:fan, name, group) — 설비의 구성 요소
- Sensor(id 예: HYD-01:VS1, tag, unit) — 센서
- Quantity, Part — 재는 양, 부품
- FailureMode(id, name) — 고장 유형
- Symptom(id, name) — 증상
- Cause(id, name, prior) — 원인(prior는 사전 확률)
- Evidence(id, name, tag, windowSeconds, expect, threshold, rule) — 원인을 확인하는 증거
- Skill(id 예: SOP-FAN-11, name, actionType) — 조치 방법(SOP)과 그 조치 종류(원격 조치 · 정비 요청), Step(id, order, text) — 그 단계

관계:
- (Asset)-[:HAS_COMPONENT]->(Component), (Component)-[:MONITORED_BY]->(Sensor), (Asset)-[:MONITORED_BY]->(Sensor), (Sensor)-[:OBSERVES]->(Quantity), (Component)-[:USES_PART]->(Part)
- (Symptom)-[:INDICATES]->(FailureMode), (Cause)-[:CAUSES]->(FailureMode), (Cause)-[:EVIDENCED_BY]->(Evidence), (FailureMode)-[:OCCURS_IN]->(Component)
- (FailureMode)-[:MITIGATED_BY]->(Skill), (FailureMode)-[:REMEDIED_BY]->(Skill), (Skill)-[:ADDRESSES]->(Cause), (Skill)-[:HAS_STEP]->(Step)

## 확인하는 차례(매뉴얼의 원인 확인 절)
1. 경보의 증상에서 고장 유형을 찾고, 그 고장 유형을 일으키는 원인 후보를 모두 그래프에서 읽는다.
2. 원인 후보마다 그 원인의 증거를 그래프에서 읽고, 증거마다 값 도구(compare_evidence)로 견준다. 기준 숫자는 도구가 그래프에서 읽는다.
3. '확인하지 못했다'가 나온 증거는 그 값을 짐작해서 채우지 말고, 남은 후보를 마저 본 뒤 무엇을 확인하지 못했는지 적는다.

## 다 견준 뒤에 더 읽을 것
- 흔적이 있는 원인에 매뉴얼이 넘어가라는 절차가 있으면(증거의 rule에 「… 점검으로」처럼 적혀 있다), 그 절차를 그래프에서 찾아(그 원인을 다루는 조치 방법과 그 단계) 함께 넘긴다.
- 읽지 못했거나 믿을 수 없는 값이 있으면, 그 값을 재는 센서가 어느 구성 요소에 달렸는지 그래프에서 찾아 '무엇부터 확인'으로 넘긴다.
- 당장 할 수 있는 조치마다 지금 해도 되는지와 그 순위는 판단 기능 도구(judge_actions)로 받는다. 판정과 순위는 따지거나 바꾸지 말고 받은 그대로 쓴다.
- 지금 돌고 있는 생산 오더와 그 납기까지 남은 시간은 납기 도구(read_deadlines)로 읽는다.

## 값을 믿을 수 없어 원인을 가를 수 없을 때
값 도구가 품질이 나쁘거나 남은 값이 적어 '확인하지 못했다'를 돌려준 값으로는 원인을 정하지 않는다. 원인은 「가를 수 없음」으로 두고, 확인하지 못한 것에 그 값과 마지막으로 제대로 잰 시각을, 추천 조치에 그 값을 재는 곳(센서가 달린 구성 요소)부터 확인하라는 것을 적는다. 그래도 경보는 와 있으니, 당장 할 수 있는 조치의 판정과 순위는 판단 기능 도구로 받아 함께 넘긴다.

## 끝내는 때와 넘기는 꼴
아래 결과의 형식을 다 채울 수 있을 때 끝낸다. 마지막 답은 결과의 형식에 적힌 이름을 담은 JSON 객체 하나로만 쓴다(근거는 코드가 실행 기록의 도구 결과에서 채우니 쓰지 않는다). 칸 안의 글은 짧게 쓴다.
- 원인: 무엇 때문인지. 그 밤 값으로 가를 수 없으면 「가를 수 없음」과 그때의 1순위 후보.
- 추천 조치: 지금 하면 되는 것 하나. 흔적이 있는 원인에 매뉴얼이 넘어가라는 절차가 있으면 그 절차를, 아니면 판단 기능 순위 1의 조치를 판정 그대로 적고, 그 조치에 따로 볼 것이 붙었으면 함께 적는다.
- 다른 선택지와 고른 이유: 할 수 있던 다른 조치마다 판단 기능의 판정 · 순위와 고르지 않은 까닭, 지금 오더의 납기까지 남은 시간.
- 사람이 정할 것: 아침 담당이 승인하거나 골라야 하는 것.
- 확인하지 못한 것: 읽지 못했거나 믿을 수 없던 값과 그 까닭. 없으면 「없음」.
