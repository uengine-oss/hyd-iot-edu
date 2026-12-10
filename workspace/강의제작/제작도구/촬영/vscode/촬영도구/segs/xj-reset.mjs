// 실전반 3회차 06 덧붙임편(다음 경보에 같은 기능): 녹화 밖 상태 맞춤 — 통합 06편(LABS.cj) 녹화가 끝난 그 폴더에 덧붙임 ZIP의 next_alarm/(2호기 경보 자료)을 푼다.
// 부르기: 통합 06편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 XJ_ADDON=<judgement-lab_실전반덧붙임.zip> ./run.sh reset xj-reset.mjs
//   (덧붙임 ZIP 자리와 하는 일 · 멈추는 때는 xa-reset.mjs · addon3.mjs 머리말과 같다)
const {unpackAddon} = await import('./addon3.mjs');
await unpackAddon('cj', 'next_alarm', 'XJ_ADDON', 'xj');
