// 실전반 2회차 06-2 덧붙임편(설비가 늘 때와 질문이 늘 때): 녹화 밖 확인 — 그 편의 첫 화면이 맞는지만 보고 아무것도 바꾸지 않는다(녹화하지 않는다).
// 덧붙임편은 통합반 06-2편 녹화가 끝난 그 촬영 폴더(LABS.wd)에서 잇는다. 두 반은 바이트까지 같은 실습 ZIP을 받고, 덧붙임편이 쓰는 8호기 자료는 그 ZIP의
//   랩 맨 위 extra/new_unit/에 처음부터 들어 있다(2026-12-15 사용자 「이 짜임으로」 — 덧붙임 ZIP을 따로 받아 풀어 넣던 판을 갈음). 학생은 덧붙임편 1장에서 extra를 처음 연다.
//   그래서 이 모듈은 폴더를 되돌리지도 풀어 넣지도 않는다 — Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합 06-2편 끝(wd-09) 그대로이고, 09 · 10 부탁은 06-2에서 연 그 대화에 잇는다.
// 부르기: 통합 06-2편 마지막 구간(wd-09)을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xd-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · LABS.wd의 ZIP에 extra/가 없다(옛 판) · 그 폴더의 extra/가 ZIP과 다르다 ·
//   답안지에 8호기(HYD-08) 줄이 이미 있다(덧붙임편을 이미 찍은 폴더 — 통합 06-2편부터 다시 찍는다. wd-reset이 답안지 · 질문 목록을 ZIP 판으로 돌린다).
// 06-2편을 끝까지 찍었는지는 보지 않는다 — 그 판단은 Codex가 쓴 파일의 꼴에 기대게 되어 맞는 폴더에서도 멈출 수 있다. 06-2편 끝 화면에서 부르는 것은 부르는 사람이 지킨다.
import fs from 'node:fs';
const {LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.wd.dir, NEW_UNIT = 'HYD-08';
const stop = why => { throw Error('xd 되돌리기: ' + why + ' (segs/xd-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 06-2편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 06-2편을 끝까지 찍은 그 화면에서 부른다');
const {files, wrong} = extraAsZip('wd');
if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합 06-2편부터 다시 찍는다)');
const expected = lab + '/app/features/expected.csv';
if (fs.existsSync(expected) && fs.readFileSync(expected, 'utf8').includes(NEW_UNIT)) stop('답안지에 ' + NEW_UNIT + ' 줄이 이미 있음 — 덧붙임편을 이미 찍은 폴더다. 통합 06-2편부터 다시 찍는다(wd-reset이 답안지를 ZIP 판으로 돌린다)');
console.log('xd: 통합 06-2편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일이 받은 그대로이고 답안지에 ' + NEW_UNIT + ' 줄이 없음(바꾼 것 없음)');
