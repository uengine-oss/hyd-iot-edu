// 통합 3회차 06편(결정표로 판정하는 기능을 만들고 남은 조치를 성과로 견주기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(빈 판정 기능 · 빈 견줄 성과 표 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset cj-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab(ca-reset.mjs 머리말과 같다). restore: Codex와 함께 채우거나 고치는 app/features 여섯(판정 기능 · 견줄 성과 표 · 답안지 · SOP 표 · 결정 · 규칙)을
//   ZIP에서 다시 꺼내 시작본으로 돌린다. 실전반 덧붙임편(xj-reset)이 더한 next_alarm/이 있으면 지운다(통합반 학생 폴더에는 없다).
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다(ca-reset.mjs와 같다).
import fs from 'node:fs';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['judge.py', 'compare_measures.csv', 'expected_cases.csv', 'sop_table.csv', 'decisions.csv', 'rules.csv'].map(f => 'app/features/' + f);
const unit = LABS.cj.dir + '/next_alarm';
if (fs.existsSync(unit)) { fs.rmSync(unit, {recursive: true}); console.log('cj: 실전반 덧붙임편이 더한 ' + unit + '을 지움'); }
await resetLab('cj', {reload: true, restore: FEATURES, top: [...FEATURES, 'data/action_settings.csv', 'data/business_values.csv', 'data/alarm_case.json']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/cj-reset.mjs)');
