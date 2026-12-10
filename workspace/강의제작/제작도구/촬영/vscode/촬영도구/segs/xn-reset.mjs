// 실전반 5회차 VS Code 1 덧붙임편(에이전트가 다른 설비에도 통하는지 보기): 녹화 밖 상태 맞춤 — 통합 VS Code 1편(LABS.ag) 녹화가 끝난 그 폴더에 덧붙임 ZIP의 new_unit/(8호기 자료)을 푼다.
// 부르기: 통합 VS Code 1편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 XN_ADDON=<cause-agent-lab_실전반덧붙임.zip> ./run.sh reset xn-reset.mjs
//   (덧붙임 ZIP 자리는 산출물 실전반/실습/05회차/덧붙임/ 또는 build_session5_projects --dest 사본의 덧붙임/ — 녹화할 판은 부르는 사람이 고른다. 하는 일과 멈추는 때는 addon3.mjs 머리말)
const {unpackAddon} = await import('./addon3.mjs');
await unpackAddon('ag', 'new_unit', 'XN_ADDON', 'xn');
