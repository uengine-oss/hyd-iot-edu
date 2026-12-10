// 통합 5회차 VS Code 2편(원인 다음에 할 일까지 추천해 넘기게 키우기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(1장이 시작하는 화면 — VS Code 1 강사 판 · 새 빈 자리 둘 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset ha-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.ha 촬영 폴더 열기 · 신뢰 · 랩 DB 지우기 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기.
// restore: app/features 여섯(앞 편 강사 판 넷 + 새 빈 자리 둘 — Codex가 고치거나 채운다)을 ZIP에서 다시 꺼낸다(리허설은 시험이 남긴 판을 넣어 채우므로, 녹화 전에 반드시 돌린다).
//   .env는 녹화가 키를 넣는 장면을 찍으므로 지운다. Codex가 app/features에 새로 만든 파일(근거를 채우는 코드 같은)은 ZIP에 없어 남으면 resetLab이 파일 수로 멈추니, ZIP에 없는 것만 지운다.
// 실전반 덧붙임편(xh-reset)은 이 편이 끝난 폴더에 정비 표준 작업 표(data/business/task_standards.csv)를 더해 잇는다 — 이 편을 다시 찍을 때는 그 파일을 지워 통합반 ZIP과 같은 폴더로 돌린다.
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다 — 이 폴더에서 연 대화가 보관되지 않고 남아 있다는 뜻이다. 그 대화를 보관하고 다시 되돌린다(./run.sh archive).
import fs from 'node:fs';
const {resetLab, LABS, dropStrayFeatures} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['expected.csv', 'tools.py', 'instructions.md', 'agent.json', 'result_fields.json', 'value_limits.json'].map(f => 'app/features/' + f);
for (const extra of ['/data/business/task_standards.csv', '/.env']) {
 const at = LABS.ha.dir + extra;
 if (fs.existsSync(at)) { fs.rmSync(at); console.log('ha: 앞 녹화 · 리허설이 남긴 ' + at + '을 지움'); }
}
dropStrayFeatures('ha');
await resetLab('ha', {reload: true, restore: FEATURES, top: [...FEATURES, '.env.example', 'data/alarms.csv', 'data/notes/morning_memo.md']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/ha-reset.mjs)');
