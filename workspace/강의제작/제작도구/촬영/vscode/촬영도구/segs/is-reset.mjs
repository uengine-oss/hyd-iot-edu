// 보기 영상 「매뉴얼 열아홉 편으로 돌려 보기」(합성/통합_04_08): 녹화 밖 상태 맞춤 — 촬영 폴더의 첫 화면(닫힌 폴더 · 터미널 닫힘 · output 없음 · 랩 DB 없음 · 키 없음)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset is-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up). 하는 일과 멈추는 때는 ingest4.mjs resetIngest 머리말. 자리는 촬영도구/segs/다.
// 이 폴더의 ZIP은 학생에게 내지 않는 것이라 산출물에 없다(LABS의 is 줄). 되돌린 뒤 첫 구간의 결과 화면을 놓는다(합성/통합_04_08/시연/놓기.py is-01a).
const {resetIngest} = await import('./ingest4.mjs');
await resetIngest('is', ['data/manuals/cl92_cooler_core_r1.md']);
