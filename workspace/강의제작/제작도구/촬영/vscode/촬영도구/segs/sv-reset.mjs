// 통합 6회차 VS Code 1편(일하는 방법을 스킬로 나누고 점검 스킬 더하기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(5회차 강사 판 에이전트 · 스킬 자리 · 정비팀 에이전트 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset sv-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.sv 촬영 폴더 열기 · 신뢰 · 랩 DB 지우기 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기.
// restore: app/features의 ZIP 파일 모두를 ZIP에서 다시 꺼낸다 — 이 편에서 Codex가 지시를 줄이고, 결과의 형식 · 결과 코드를 스킬 폴더로 옮기고(app/features에서 지운다), 답안지를 채운다.
//   리허설은 시험이 남긴 판을 넣어 채우므로 녹화 전에 반드시 돌린다. Codex가 skills/ 아래에 만든 새 스킬 폴더와 app/features에 새로 만든 파일은 ZIP에 없어
//   dropStrayFeatures가 지운다(남으면 resetLab이 파일 수로 멈춘다). .env는 녹화가 키를 넣는 장면을 찍으므로 지운다.
// 실전반 덧붙임편(sd-reset)은 이 편이 끝난 폴더에 아침 담당이 덧붙인 메모(data/notes/followup_memo_overdue.md)를 더해 잇는다 — 이 편을 다시 찍을 때는 그 파일을 지운다
//   (통합반 학생 폴더에는 없다).
// top: 편이 여는 파일을 맨 위로 올려 둔다(VS Code는 닫은 파일의 굴린 자리를 기억한다).
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다 — 이 폴더에서 연 대화가 보관되지 않고 남아 있다는 뜻이다. 그 대화를 보관하고 다시 되돌린다(./run.sh archive).
import fs from 'node:fs';
const {resetLab, LABS, dropStrayFeatures} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['agent.json', 'expected.csv', 'inspection_expected.csv', 'instructions.md', 'maintenance_team/agent.json', 'maintenance_team/instructions.md',
 'result.py', 'result_fields.json', 'skills/pm-schedule-planning/SKILL.md', 'skills/spare-purchase-planning/SKILL.md', 'tools.py', 'value_limits.json'].map(f => 'app/features/' + f);
for (const extra of ['/data/notes/followup_memo_overdue.md', '/.env']) {
 const at = LABS.sv.dir + extra;
 if (fs.existsSync(at)) { fs.rmSync(at); console.log('sv: 앞 녹화 · 리허설이 남긴 ' + at + '을 지움'); }
}
dropStrayFeatures('sv');
await resetLab('sv', {reload: true, restore: FEATURES, top: ['.env.example', 'app/features/instructions.md', 'app/features/inspection_expected.csv', 'app/features/skills/pm-schedule-planning/SKILL.md',
 'app/features/maintenance_team/instructions.md', 'data/inspections/HYD-01_2026-11-10.md', 'data/notes/followup_memo.md']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/sv-reset.mjs)');
