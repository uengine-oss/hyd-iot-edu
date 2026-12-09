// 통합 2회차 06-2편(질문에 답하는 스키마 짓기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(1장이 시작하는 화면 — 빈 표 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset wd-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.wd 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기 · Codex 새 대화.
// restore: Codex와 함께 채우는 파일 넷(app/features의 답안지 · 질문 목록 · 기준 · 스키마 초안 기능)을 ZIP에서 다시 꺼내 빈 틀로 돌린다(리허설은 Codex에 보내지 않아 파일을 바꾸지 않지만, 편을 처음부터 다시 찍을 때를 위해).
// 실전반 덧붙임편(xd-reset)은 이 편이 끝난 폴더에 new_unit/을 더해 잇는다 — 이 편을 다시 찍을 때는 그 new_unit/을 지워 통합반 ZIP과 같은 폴더로 돌린다(통합반 학생 폴더에는 없다).
// top: 편이 여는 파일을 맨 위로 올려 둔다(VS Code는 닫은 파일의 굴린 자리를 기억한다 — 리허설이 굴린 자리로 녹화가 시작되지 않게). 마지막 선택이 접힌 폴더 안에 숨게 data 안 파일을 나중에 연다.
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다 — 이 폴더에서 연 대화가 보관되지 않고 남아 있다는 뜻이다(새 06-2는 깨끗한 새 대화로 연다 — 설계안 7절). 그 대화를 보관하고 다시 되돌린다(촬영준비 길 4).
import fs from 'node:fs';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['expected.csv', 'questions.md', 'criteria.md', 'draft_schema.py'].map(f => 'app/features/' + f);
const unit = LABS.wd.dir + '/new_unit';
if (fs.existsSync(unit)) { fs.rmSync(unit, {recursive: true}); console.log('wd: 실전반 덧붙임편이 더한 ' + unit + '을 지움'); }
await resetLab('wd', {reload: true, restore: FEATURES, top: [...FEATURES, 'data/spare_parts.csv', 'data/sensors.csv', 'data/components.csv', 'data/equipment.csv', 'data/field_notes.md']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(촬영준비 길 4) (segs/wd-reset.mjs)');
