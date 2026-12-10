// 실전반 3회차 05 덧붙임편(원인이 다른 SOP 더하기): 녹화 밖 상태 맞춤 — 통합 05편(LABS.ca) 녹화가 끝난 그 폴더에 덧붙임 ZIP의 next_request/(운전팀의 다음 요청)를 푼다.
// 부르기: 통합 05편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 XA_ADDON=<action-criteria-lab_실전반덧붙임.zip> ./run.sh reset xa-reset.mjs
//   (덧붙임 ZIP 자리는 산출물 실전반/실습/03회차/ 또는 build_session3_projects --dest 사본의 덧붙임/ — 녹화할 판은 부르는 사람이 고른다. 하는 일과 멈추는 때는 addon3.mjs 머리말)
const {unpackAddon} = await import('./addon3.mjs');
await unpackAddon('ca', 'next_request', 'XA_ADDON', 'xa');
