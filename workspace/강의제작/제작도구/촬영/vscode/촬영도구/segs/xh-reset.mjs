// 실전반 5회차 VS Code 2 추가 단계편(원인을 없애는 정비를 언제 할지까지 추천하기): 녹화 밖 상태 맞춤 — 통합 VS Code 2편 끝 화면에 실전반 몫을 얹는다(녹화하지 않는다).
// 추가 단계편은 통합 VS Code 2편(LABS.ha — 통합반 ZIP) 녹화가 끝난 그 촬영 폴더와 끝 화면에서 잇고, 이 모듈이 실전반 ZIP(LABS.ha.plus)에만 있는 몫 — 정비 표준 작업 표
//   extra/task_standards.csv · 규칙 파일 끝 줄 — 을 얹는다(lab-common plusOverlay, 두 반은 반마다 ZIP을 받는다 — 2026-12-16). 학생은 이 편 2장에서 extra를 처음 연다.
//   탐색기 · 터미널 · 결과 화면 · Codex 대화는 통합 VS Code 2편 끝 그대로이고 탐색기에 extra가 새로 보인다. 3회차 xa-reset.mjs와 같은 꼴이다.
// 부르기: 통합 VS Code 2편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xh-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · 실전반 ZIP에 통합반 ZIP과 다른 파일이 없다(plus가 실전반 ZIP이 아님) · 실전반 몫이 app/features 안에 있다 ·
//   app/features의 파일이 그 표(task_standards)를 이미 읽거나 적고 있다(이 편을 이미 찍은 폴더 — 통합 VS Code 2편부터 다시 찍는다. ha-reset이 app/features를 ZIP 판으로 돌린다).
import fs from 'node:fs';
const {LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.ha.dir, MARK = 'task_standards';
const stop = why => { throw Error('xh 되돌리기: ' + why + ' (segs/xh-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 VS Code 2편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 VS Code 2편을 끝까지 찍은 그 화면에서 부른다');
const feat = lab + '/app/features';
for (const f of fs.readdirSync(feat, {recursive: true, withFileTypes: true}).filter(e => e.isFile()))
 if (fs.readFileSync(f.parentPath + '/' + f.name, 'utf8').includes(MARK)) stop(f.parentPath + '/' + f.name + '에 ' + MARK + '가 이미 있음 — 이 편을 이미 찍은 폴더다. 통합 VS Code 2편부터 다시 찍는다(ha-reset이 app/features를 ZIP 판으로 돌린다)');
const {put, same} = plusOverlay('ha');
if (!put.length && !same.length) stop('실전반 ZIP에 통합반 ZIP과 다른 파일이 없음 — LABS.ha.plus가 실전반 ZIP인지 본다');
console.log('xh: 통합 VS Code 2편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음(app/features는 아직 그 표를 읽지 않음) — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · '));
