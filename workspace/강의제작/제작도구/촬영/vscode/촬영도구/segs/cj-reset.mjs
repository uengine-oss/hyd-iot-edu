// 통합 3회차 06편(결정표로 판정하는 기능을 만들고 남은 조치를 성과로 견주기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(빈 판단 기능 · 빈 견줄 성과 표 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset cj-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab(ca-reset.mjs 머리말과 같다). restore: Codex와 함께 채우거나 고치는 app/features 여섯(판단 기능 · 견줄 성과 표 · 답안지 · SOP 표 · 결정 · 규칙)을
//   ZIP에서 다시 꺼내 시작본으로 돌린다. 실전반 추가 단계편(xj-reset)이 쓰는 2호기 경보 자료는 두 반이 같은 실습 ZIP의 랩 맨 위 extra/에 처음부터 있어(2026-12-15 extra 짜임),
//   extra/도 ZIP 판으로 돌린다(ca-reset.mjs와 같다).
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다(ca-reset.mjs와 같다).
import fs from 'node:fs';
const {resetLab, LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['judge.py', 'compare_measures.csv', 'expected_cases.csv', 'sop_table.csv', 'decisions.csv', 'rules.csv'].map(f => 'app/features/' + f);
const extra = extraAsZip('cj');      // ZIP에 extra/가 없으면(extra 짜임 앞의 옛 판) 까닭을 대며 멈춘다 — 생성기 --apply 뒤 새 ZIP을 새 폴더에 풀고 LABS를 고친다
for (const f of extra.wrong.filter(w => w.endsWith(' 더 생김'))) { fs.rmSync(LABS.cj.dir + '/' + f.replace(/ 더 생김$/, '')); console.log('cj: extra/에 더 생긴 ' + f.replace(/ 더 생김$/, '') + '을 지움'); }
await resetLab('cj', {reload: true, restore: [...FEATURES, ...extra.files], top: [...FEATURES, 'data/action_settings.csv', 'data/business_values.csv', 'data/alarm_case.json']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/cj-reset.mjs)');
