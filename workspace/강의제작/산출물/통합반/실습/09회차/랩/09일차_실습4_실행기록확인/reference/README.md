# 제공 참조

수업 시나리오 A 「냉각 긴급 대응」의 제공 기준 BPMN(`cooling-emergency.bpmn`)과 연결 값(`mapping.json`)입니다. BPMN·매핑은 포털에 등록된 수업 흐름 「냉각 긴급 대응」의 정의(시스템 저장소 `it/process/procsvc/course_flows.json`의 `c3_cooling`)를 그대로 옮긴 사본이라, 포털의 흐름과 모양·연결 값이 같습니다. 내 그림과 견주는 대조용이며 고치거나 내 결과 대신 쓰지 않습니다.

BPMN 그림 파일에는 요소·선·레인과 이름만 있습니다. 승인·회복 분기의 실행 조건, 승인 지연 기한 `PT10M`, 작업마다 붙는 실행 기능(부품)·에이전트·역할은 `mapping.json`의 `tasks`·`flows`·`timers`에 있습니다. 선 이름만으로 실행 조건이 생기지 않습니다.
