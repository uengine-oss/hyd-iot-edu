// 통합 2회차 06-1편(VS Code 랩 시작하기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset wv-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.wv 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기(README.md가 없는 랩) · 폴더 접기 · output/ · 실행 캐시 지우기 · Codex 새 대화.
// reload: 리허설이 남긴 Codex 대화 대신 새 대화 화면으로 돌아오게 창을 새로 고친다(지난 대화는 녹화 전에 따로 보관한다 — 촬영준비 길 4).
// top: 새 장이 여는 파일을 맨 위로 올려 둔다 — 이 폴더는 11-28 녹화가 메모를 8행부터 굴린 채 끝나, VS Code가 그 자리로 다시 열었다(d1201-wv03 리허설이 wv0353 「받는 사람:」 줄을 못 찾고 멈춤, 2026-12-01).
// 끝에 Codex 칸에 8장 부탁 글이 보이면 멈춘다 — 8장 대화(9장이 띄울 대화)의 보관이 풀려 있으면 새 대화 화면에 「Tasks」 목록으로 떠, 3 · 4장과 wv0651 화면에 뒤 장의 부탁 글이 미리 보인다(찍어 둔 wv05-r1 · wv06a-b1의 Codex 칸은 빈 새 대화다).
const {resetLab} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
// 차례: 연 파일은 탐색기에서 선택된 채 남는다 — 폴더 밖 AGENTS.md를 먼저 열고 data 안 파일을 나중에 열어, 마지막 선택이 접힌 data 안에 숨게 한다(찍어 둔 3장 첫 화면에는 선택 표시가 없다).
await resetLab('wv', {reload: true, top: ['AGENTS.md', 'data/sensors.csv', 'data/equipment.csv', 'data/field_notes.md']});
const {p, close} = await openPage(0);
const listed = (await p.text()).includes('보전팀이 자주 묻는 것에');
await close();
if (listed) throw Error('Codex 칸의 작업 목록에 8장 대화가 보임 — 3 · 4장과 wv0651은 그 대화를 보관한 채 찍는다: CODEX_HOME=<녹화 계정> <엔진 codex.exe> archive 01a2221c-f3b8-7313-833d-34d047d60ba6 뒤 다시 되돌린다 (segs/wv-reset.mjs)');
