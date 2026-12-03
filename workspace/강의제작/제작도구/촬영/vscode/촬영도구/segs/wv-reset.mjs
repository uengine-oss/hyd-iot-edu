// 통합 2회차 06-1편(VS Code 랩 시작하기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(3장이 시작하는 화면)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset wv-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.wv 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기(README.md가 없는 랩) · 폴더 접기 · output/ · 실행 캐시 지우기 · Codex 새 대화.
// reload: 리허설이 남긴 Codex 화면 대신 새 대화 화면으로 돌아오게 창을 새로 고친다.
// top: 편이 여는 파일을 맨 위로 올려 둔다 — VS Code는 닫은 파일의 굴린 자리를 기억해 다음에 그 자리로 연다(리허설이 굴린 자리로 녹화가 시작되지 않게).
//   차례: 연 파일은 탐색기에서 선택된 채 남으므로, 폴더 밖 AGENTS.md를 먼저 열고 data 안 파일을 나중에 열어 마지막 선택이 접힌 data 안에 숨게 한다(3장 첫 화면에 선택 표시가 없어야 한다).
// 끝에 Codex 칸에 이 편의 부탁 글(학생 가이드 02-1 · 02-2의 첫머리)이 보이면 멈춘다 — 앞 녹화의 대화가 보관되지 않고 새 대화 화면의 작업 목록에 떠 있다는 뜻이다.
//   그때는 ./run.sh down 뒤 촬영준비 길 4대로 그 대화를 보관하고 다시 되돌린다.
const {resetLab} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
await resetLab('wv', {reload: true, top: ['AGENTS.md', 'data/part_aliases.csv', 'data/spare_parts.csv', 'data/sensors.csv', 'data/components.csv', 'data/equipment.csv', 'data/field_notes.md']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
const seen = ['현장 메모 정리해 줘', '보전팀이 자주 묻는 것에'].filter(s => text.includes(s));
if (seen.length) throw Error('Codex 칸에 앞 녹화의 대화가 보임(「' + seen.join('」 · 「') + '」) — ./run.sh down 뒤 그 대화를 보관하고 다시 되돌린다 (segs/wv-reset.mjs)');
