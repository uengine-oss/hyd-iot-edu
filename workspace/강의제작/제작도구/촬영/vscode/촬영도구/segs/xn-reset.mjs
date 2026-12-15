// 실전반 5회차 VS Code 1 추가 단계편(에이전트가 다른 설비에도 통하는지 보기): 녹화 밖 확인 — 그 편의 첫 화면이 맞는지만 보고 아무것도 바꾸지 않는다(녹화하지 않는다).
// 추가 단계편은 통합 VS Code 1편(LABS.ag) 녹화가 끝난 그 촬영 폴더에서 잇는다. 두 반은 바이트까지 같은 실습 ZIP을 받고, 이 편이 쓰는 8호기 자료는 그 ZIP의
//   랩 맨 위 extra/new_unit/에 처음부터 들어 있다(2026-12-15 extra 짜임 — 사용자 「옮김 (2회차처럼)」, 작업/2026-12-15_통합3-미리세팅). 학생은 이 편 2장에서 extra를
//   처음 열고 python run.py add-unit으로 그 자료를 data/에 더한다. 그래서 이 모듈은 폴더를 되돌리지도 풀어 넣지도 않는다 — 탐색기 · 터미널 · 결과 화면 · Codex 대화는
//   통합 VS Code 1편 끝 그대로다. 3회차 xa-reset.mjs와 같은 꼴이다(앞 판은 덧붙임 ZIP을 촬영 폴더의 부모에 풀었다 — addon3.mjs).
// 부르기: 통합 VS Code 1편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xn-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · LABS.ag의 ZIP에 extra/가 없다(옛 판) · 그 폴더의 extra/가 ZIP과 다르다 ·
//   경보 파일에 8호기(HYD-08)가 이미 더해졌거나 답안지에 경보 6 줄이 이미 있다(이 편을 이미 찍은 폴더 — 통합 VS Code 1편부터 다시 찍는다. ag-reset이 data 세 파일과 답안지를 ZIP 판으로 돌린다).
import fs from 'node:fs';
const {LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.ag.dir, UNIT = 'HYD-08';
const stop = why => { throw Error('xn 되돌리기: ' + why + ' (segs/xn-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 VS Code 1편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 VS Code 1편을 끝까지 찍은 그 화면에서 부른다');
const {files, wrong} = extraAsZip('ag');
if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합 VS Code 1편부터 다시 찍는다)');
if (fs.readFileSync(lab + '/data/alarms.csv', 'utf8').includes(UNIT)) stop(lab + '/data/alarms.csv에 ' + UNIT + '가 이미 더해져 있음 — 이 편을 이미 찍은 폴더다. 통합 VS Code 1편부터 다시 찍는다(ag-reset이 data 세 파일을 ZIP 판으로 돌린다)');
const answers = lab + '/app/features/expected.csv';
if (fs.existsSync(answers) && /^"?6"?,/m.test(fs.readFileSync(answers, 'utf8'))) stop(answers + '에 경보 6 줄이 이미 있음 — 이 편을 이미 찍은 폴더다. 통합 VS Code 1편부터 다시 찍는다(ag-reset이 답안지를 ZIP 판으로 돌린다)');
console.log('xn: 통합 VS Code 1편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일이 받은 그대로이고 ' + UNIT + '가 아직 더해지지 않음(바꾼 것 없음)');
