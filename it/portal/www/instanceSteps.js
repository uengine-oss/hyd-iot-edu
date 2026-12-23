/* 처리 건의 단계 상태와 설비 명령의 결과 — 여러 화면이 함께 쓰는 판정과 이름 하나(window.hydSteps).
   stepStateOf 는 process-gpt-vue3/src/shared/instanceSteps.js(uengine-oss)의 규칙 그대로다: 엔진이 예정(TODO) 단계를 미리 만들어 두므로 TODO 는 「진행 중」이 아니다. */
(function () {
  /** 이미 시작됐지만 아직 끝나지 않은 작업 행의 상태 — 엔진(procsvc/engine.py)의 살아 있는 상태와 같다 */
  const LIVE_STATUSES = new Set(['IN_PROGRESS', 'SUBMITTED', 'PENDING']);
  /** 작업 행의 상태 → 단계 상태('done' | 'current' | 'skipped' | 'todo') */
  function stepStateOf(status) {
    if (status === 'DONE') return 'done';
    if (status === 'CANCELLED') return 'skipped';
    return LIVE_STATUSES.has(status) ? 'current' : 'todo';
  }
  /* 설비 명령이 어떻게 됐나(설비 응답 incident.ack.result, 냉각 명령 단계의 결과 output.command.result).
     설비가 받지 않은 것은 「거절」이다 — 「반려」는 사람이 돌려보낸 것에만 쓰는 말이라 상태 이름표(UI.states 의 REJECTED)를 쓰지 않는다 */
  const COMMAND = { DONE: ['실행 완료', 'success'], REJECTED: ['거절', 'danger'], BLOCKED: ['명령 관문이 막음', 'danger'], NO_ANSWER: ['응답 없음', 'danger'], NOT_SENT: ['보내지 않음', 'danger'] };
  const commandText = result => (COMMAND[result] || [UI.status(result)])[0];
  const commandChip = result => { const [label, tone] = COMMAND[result] || [UI.status(result), 'neutral']; return UI.chipText(label, tone); };
  window.hydSteps = { stepStateOf, commandText, commandChip };
})();
