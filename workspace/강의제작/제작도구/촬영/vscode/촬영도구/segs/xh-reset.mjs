// 실전반 5회차 VS Code 2 추가 단계편(원인을 없애는 정비를 언제 할지까지 추천하기): 녹화 밖 확인 — 그 편의 첫 화면이 맞는지만 보고 아무것도 바꾸지 않는다(녹화하지 않는다).
// 추가 단계편은 통합 VS Code 2편(LABS.ha) 녹화가 끝난 그 촬영 폴더에서 잇는다. 두 반은 바이트까지 같은 실습 ZIP을 받고, 이 편이 쓰는 정비 표준 작업 표는 그 ZIP의
//   랩 맨 위 extra/task_standards.csv에 처음부터 들어 있다(2026-12-15 extra 짜임 — 사용자 「옮김 (2회차처럼)」, 작업/2026-12-15_통합3-미리세팅). 학생은 이 편 2장에서
//   extra를 처음 연다. 그래서 이 모듈은 폴더를 되돌리지도 풀어 넣지도 않는다 — 탐색기 · 터미널 · 결과 화면 · Codex 대화는 통합 VS Code 2편 끝 그대로다.
//   3회차 xj-reset.mjs와 같은 꼴이다(앞 판은 덧붙임 ZIP의 표를 data/business/에 풀었다).
// 부르기: 통합 VS Code 2편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xh-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · LABS.ha의 ZIP에 extra/가 없다(옛 판) · 그 폴더의 extra/가 ZIP과 다르다 ·
//   app/features의 파일이 그 표(task_standards)를 이미 읽거나 적고 있다(이 편을 이미 찍은 폴더 — 통합 VS Code 2편부터 다시 찍는다. ha-reset이 app/features를 ZIP 판으로 돌린다).
import fs from 'node:fs';
const {LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.ha.dir, MARK = 'task_standards';
const stop = why => { throw Error('xh 되돌리기: ' + why + ' (segs/xh-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 VS Code 2편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 VS Code 2편을 끝까지 찍은 그 화면에서 부른다');
const {files, wrong} = extraAsZip('ha');
if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합 VS Code 2편부터 다시 찍는다)');
const feat = lab + '/app/features';
for (const f of fs.readdirSync(feat, {recursive: true, withFileTypes: true}).filter(e => e.isFile()))
 if (fs.readFileSync(f.parentPath + '/' + f.name, 'utf8').includes(MARK)) stop(f.parentPath + '/' + f.name + '에 ' + MARK + '가 이미 있음 — 이 편을 이미 찍은 폴더다. 통합 VS Code 2편부터 다시 찍는다(ha-reset이 app/features를 ZIP 판으로 돌린다)');
console.log('xh: 통합 VS Code 2편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일이 받은 그대로이고 app/features가 아직 그 표를 읽지 않음(바꾼 것 없음)');
