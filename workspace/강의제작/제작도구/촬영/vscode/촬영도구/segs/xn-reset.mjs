// 실전반 5회차 VS Code 1 추가 단계편(에이전트가 다른 설비에도 통하는지 보기): 녹화 밖 상태 맞춤 — 통합 VS Code 1편 끝 화면에 실전반 몫을 얹는다(녹화하지 않는다).
// 추가 단계편은 통합 VS Code 1편(LABS.ag — 통합반 ZIP) 녹화가 끝난 그 촬영 폴더와 끝 화면에서 잇고, 이 모듈이 실전반 ZIP(LABS.ag.plus)에만 있는 몫 — 8호기 자료 extra/new_unit/ ·
//   규칙 파일 끝 줄 · add-unit 명령(run.py · app/utils/new_unit.py) — 을 얹는다(lab-common plusOverlay, 두 반은 반마다 ZIP을 받는다 — 2026-12-16). 학생은 이 편 2장에서 extra를 처음 열고
//   python run.py add-unit으로 그 자료를 data/에 더한다. 탐색기 · 터미널 · 결과 화면 · Codex 대화는 통합 VS Code 1편 끝 그대로이고 탐색기에 extra가 새로 보인다. 3회차 xa-reset.mjs와 같은 꼴이다.
// 부르기: 통합 VS Code 1편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xn-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · 실전반 ZIP에 통합반 ZIP과 다른 파일이 없다(plus가 실전반 ZIP이 아님) · 실전반 몫이 app/features 안에 있다 ·
//   경보 파일에 8호기(HYD-08)가 이미 더해졌거나 답안지에 경보 6 줄이 이미 있다(이 편을 이미 찍은 폴더 — 통합 VS Code 1편부터 다시 찍는다. ag-reset이 data 세 파일과 답안지를 ZIP 판으로 돌린다).
import fs from 'node:fs';
const {LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.ag.dir, UNIT = 'HYD-08';
const stop = why => { throw Error('xn 되돌리기: ' + why + ' (segs/xn-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 VS Code 1편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 VS Code 1편을 끝까지 찍은 그 화면에서 부른다');
if (fs.readFileSync(lab + '/data/alarms.csv', 'utf8').includes(UNIT)) stop(lab + '/data/alarms.csv에 ' + UNIT + '가 이미 더해져 있음 — 이 편을 이미 찍은 폴더다. 통합 VS Code 1편부터 다시 찍는다(ag-reset이 data 세 파일을 ZIP 판으로 돌린다)');
const answers = lab + '/app/features/expected.csv';
if (fs.existsSync(answers) && /^"?6"?,/m.test(fs.readFileSync(answers, 'utf8'))) stop(answers + '에 경보 6 줄이 이미 있음 — 이 편을 이미 찍은 폴더다. 통합 VS Code 1편부터 다시 찍는다(ag-reset이 답안지를 ZIP 판으로 돌린다)');
const {put, same} = plusOverlay('ag');
if (!put.length && !same.length) stop('실전반 ZIP에 통합반 ZIP과 다른 파일이 없음 — LABS.ag.plus가 실전반 ZIP인지 본다');
console.log('xn: 통합 VS Code 1편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음(' + UNIT + '는 아직 더해지지 않음) — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · '));
