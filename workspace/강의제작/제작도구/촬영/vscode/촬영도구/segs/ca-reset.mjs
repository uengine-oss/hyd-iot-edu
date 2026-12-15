// 통합 3회차 05편(매뉴얼 한 부분을 SOP와 결정표로 옮기기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(1장이 시작하는 화면 — 빈 표 넷 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset ca-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.ca 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기 · Codex 새 대화.
// restore: Codex와 함께 채우는 표 넷(app/features의 답안지 · SOP 표 · 결정 · 규칙)을 ZIP에서 다시 꺼내 빈 틀로 돌린다(리허설은 시험이 남긴 판을 넣어 채우므로, 녹화 전에 반드시 돌린다).
// 실전반 추가 단계편(xa-reset)은 이 편이 끝난 그 폴더에서 잇는다 — 그 편이 쓰는 운전팀의 다음 요청은 두 반이 같은 실습 ZIP의 랩 맨 위 extra/에 처음부터 있다(2026-12-15 extra 짜임,
//   작업/2026-12-15_통합3-미리세팅). 그래서 extra/도 ZIP 판으로 돌린다(그 편이 바꾸는 파일은 아니지만, 시험이 남긴 것이 섞여 있으면 첫 화면 탐색기가 학생과 다르다).
// top: 편이 여는 파일을 맨 위로 올려 둔다(VS Code는 닫은 파일의 굴린 자리를 기억한다). 마지막 선택이 접힌 폴더 안에 숨게 data 안 파일을 나중에 연다.
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다 — 이 폴더에서 연 대화가 보관되지 않고 남아 있다는 뜻이다. 그 대화를 보관하고 다시 되돌린다(./run.sh archive).
import fs from 'node:fs';
const {resetLab, LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['expected_cases.csv', 'sop_table.csv', 'decisions.csv', 'rules.csv'].map(f => 'app/features/' + f);
const extra = extraAsZip('ca');      // ZIP에 extra/가 없으면(extra 짜임 앞의 옛 판) 까닭을 대며 멈춘다 — 생성기 --apply 뒤 새 ZIP을 새 폴더에 풀고 LABS를 고친다
for (const f of extra.wrong.filter(w => w.endsWith(' 더 생김'))) { fs.rmSync(LABS.ca.dir + '/' + f.replace(/ 더 생김$/, '')); console.log('ca: extra/에 더 생긴 ' + f.replace(/ 더 생김$/, '') + '을 지움'); }
await resetLab('ca', {reload: true, restore: [...FEATURES, ...extra.files], top: [...FEATURES, 'data/plant/components.csv', 'data/ops_request.md', 'data/manual_hm8_cooler.md']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/ca-reset.mjs)');
