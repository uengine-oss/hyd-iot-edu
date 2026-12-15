// 실전반 4회차 VS Code 1편 추가 단계(처음 보는 매뉴얼에도 통하나 — 합성/실전_04_05덧): 녹화 밖 확인 — 통합반 편(LABS.ie) 녹화가 끝난 그 촬영 폴더에서 이 편의 첫 화면이 맞는지만 보고 아무것도 바꾸지 않는다(녹화하지 않는다).
// 이 편이 쓰는 자료는 두 반 같은 실습 ZIP의 랩 맨 위 extra/에 처음부터 있고, 학생은 이 편 1장에서 extra를 처음 연다(2026-12-15 extra 짜임 — 앞 판은 덧붙임 ZIP을 겹쳐 풀었다).
// 부르기: 통합 05편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xe-reset.mjs
// 하는 일과 멈추는 때는 ingest4.mjs checkExtra4 머리말.
const {checkExtra4} = await import('./ingest4.mjs');
await checkExtra4('ie', 'xe');
