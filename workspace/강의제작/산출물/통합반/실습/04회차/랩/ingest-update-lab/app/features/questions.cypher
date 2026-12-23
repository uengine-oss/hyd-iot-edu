// 보전팀 질문마다 「// 질문 1」 같은 줄 아래 쿼리 하나 — 쿼리 끝은 ;
// 질문 1 — 쿨러 냉각 성능이 떨어져 경보가 뜨면 바로 할 수 있는 조치: 그 고장의 완화 조치와 그 조건
MATCH (f:FailureMode)-[:MITIGATED_BY]->(p:Skill)
WHERE f.name CONTAINS '쿨러'
OPTIONAL MATCH (p)-[:HAS_PRECONDITION]->(k:Precondition)
RETURN p.sopId AS SOP, p.name AS 조치, collect(k.text) AS 작업_전제_조건, collect(k.evidence) AS 근거_문장, p.doc + ' ' + p.rev + '판' AS 출처;

// 질문 2 — 팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나
MATCH (p:Skill)-[:HAS_COMPLETION_CRITERION]->(k:CompletionCriterion)
WHERE p.name CONTAINS '팬 최대 운전'
RETURN p.sopId AS SOP, p.name AS 조치, k.text AS 완료_확인_기준, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;

// 질문 3 — 쿨러 핀 세척 전에 할 것과 세척할 때 하면 안 되는 것
MATCH (p:Skill)-[:HAS_SAFETY_CONDITION|HAS_PROHIBITION]->(k)
WHERE p.name CONTAINS '쿨러 핀 세척'
RETURN p.sopId AS SOP, p.name AS 조치, k.item AS 항목, k.text AS 내용, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;

// 질문 4 — 2,000시간 정기 점검에 드는 부품
MATCH (p:Skill)-[:NEEDS_PART]->(n:Part)
WHERE p.name CONTAINS '2,000 h'
RETURN p.sopId AS SOP, p.name AS 조치, n.name AS 부품, n.id AS 노드;

// 질문 5 — 주 펌프를 분해 점검하기 전에 확인할 것: 작업 단계에 분해 점검이 든 조치의 안전 조건
MATCH (p:Skill)-[:HAS_STEP]->(s:Step)
WHERE s.text CONTAINS '분해'
WITH DISTINCT p
MATCH (p)-[:HAS_SAFETY_CONDITION]->(k:SafetyCondition)
RETURN p.sopId AS SOP, p.name AS 조치, k.text AS 안전_조건, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;

// 질문 6 — 정기 점검을 마친 뒤 끝났다고 보는 기준: 고장을 미리 막는(예방) 조치의 완료 확인 기준
MATCH (:FailureMode)-[:PREVENTED_BY]->(p:Skill)-[:HAS_COMPLETION_CRITERION]->(k:CompletionCriterion)
RETURN p.sopId AS SOP, p.name AS 조치, k.text AS 완료_확인_기준, k.evidence AS 근거_문장, k.doc + ' ' + k.rev + '판 · ' + k.section AS 출처;
