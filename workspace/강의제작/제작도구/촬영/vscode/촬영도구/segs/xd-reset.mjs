// 실전반 2회차 06-2 덧붙임편(새 설비가 와도 버티나 · 새 질문으로 넓히기): 녹화 밖 상태 맞춤 — 그 편의 첫 화면을 만든다(녹화하지 않는다).
// 덧붙임편은 통합반 06-2편이 끝난 자리(질문 넷 · 설치일까지 넓힌 표)에서 시작한다(코딩랩 K-10 — 실전반 학생은 통합반 편을 보고 그 랩 끝에 얹은 단계만 이 편으로 본다).
// 부르기: XD_FROM=<통합 06-2 마지막 구간 take의 랩사본/app/features 폴더> ./run.sh reset xd-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일: lab-common.mjs의 resetLab(LABS.xd 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 · Codex 새 대화)이
//   Codex가 채우는 표 다섯과 python run.py add가 끝에 줄을 붙이는 원자료 셋을 ZIP에서 다시 꺼낸 뒤, 표 다섯을 XD_FROM의 판으로 바꿔 놓는다(녹화 밖 — 학생이 통합반 편에서 지은 표).
//   두 과정 랩은 이 단계의 입력 · 제공 코드 말고는 같으므로(코딩랩 K-10) 통합 랩에서 지은 표가 그대로 맞는다.
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다 — 이 폴더에서 연 대화가 보관되지 않고 남아 있다는 뜻이다(촬영준비 길 4).
import fs from 'node:fs';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const from = (process.env.XD_FROM ?? '').replace(/\\/g, '/');
const NAMES = ['classes.csv', 'properties.csv', 'relations.csv', 'questions.csv', 'expected.csv'];
if (!from || NAMES.some(n => !fs.existsSync(from + '/' + n))) throw Error('XD_FROM에 통합 06-2 끝의 표 다섯(' + NAMES.join(' · ') + ')이 든 폴더를 준다 — 지금 「' + from + '」 (segs/xd-reset.mjs)');
const FEATURES = NAMES.map(f => 'app/features/' + f), DATA = ['data/components.csv', 'data/equipment.csv', 'data/sensors.csv'];
await resetLab('xd', {reload: true, restore: [...FEATURES, ...DATA], top: [...FEATURES, ...DATA, 'data/new_unit/field_notes.md']});
for (const n of NAMES) fs.copyFileSync(from + '/' + n, LABS.xd.dir + '/app/features/' + n);
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(촬영준비 길 4) (segs/xd-reset.mjs)');
console.log('xd: 통합 06-2 끝 표를 ' + from + '에서 옮김');
