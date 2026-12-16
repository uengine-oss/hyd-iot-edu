// 실전반 2회차 06-2 추가 단계편(설비가 늘 때와 질문이 늘 때): 녹화 밖 상태 맞춤 — 통합 06-2편 끝 화면에 실전반 몫을 얹는다(녹화하지 않는다).
// 실전반 영상은 통합 06-2편 영상(마무리 큐만 뺌)에 이 편을 이어 붙인 한 영상이다(강의 README 「이 강의」). 그래서 이 편은 통합 06-2편 녹화가 끝난 그 촬영 폴더(LABS.wd — 통합반 ZIP)와
//   끝 화면에서 잇고, 이 모듈이 그 폴더에 실전반 ZIP(LABS.wd.plus)에만 있는 파일 — 8호기 자료(extra/new_unit/)와 규칙 파일 끝 줄 — 을 얹는다(lab-common plusOverlay).
//   Codex 대화 · 터미널 · 편집기 · 결과 화면은 통합 06-2편 끝 그대로이고 탐색기에 extra가 새로 보인다. 학생은 이 편 1장에서 extra를 처음 연다. 09 · 10 부탁은 06-2에서 연 그 대화에 잇는다.
// 부르기: 통합 06-2편 마지막 구간(wd-09)을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xd-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · 실전반 몫이 app/features 안에 있다 · 답안지에 8호기(HYD-08) 줄이 이미 있다
//   (이 편을 이미 찍은 폴더 — 통합 06-2편부터 다시 찍는다. wd-reset이 학생 파일 넷과 규칙 파일을 통합반 판으로 돌리고 extra/를 걷는다).
// 06-2편을 끝까지 찍었는지는 보지 않는다 — 그 판단은 Codex가 쓴 파일의 꼴에 기대게 되어 맞는 폴더에서도 멈출 수 있다. 06-2편 끝 화면에서 부르는 것은 부르는 사람이 지킨다.
import fs from 'node:fs';
const {LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.wd.dir, NEW_UNIT = 'HYD-08';
const stop = why => { throw Error('xd 되돌리기: ' + why + ' (segs/xd-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 06-2편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 06-2편을 끝까지 찍은 그 화면에서 부른다');
const expected = lab + '/app/features/expected.csv';
if (fs.existsSync(expected) && fs.readFileSync(expected, 'utf8').includes(NEW_UNIT)) stop('답안지에 ' + NEW_UNIT + ' 줄이 이미 있음 — 이 편을 이미 찍은 폴더다. 통합 06-2편부터 다시 찍는다(wd-reset)');
const {put, same} = plusOverlay('wd');
if (!put.length && !same.length) stop('실전반 ZIP에 통합반 ZIP과 다른 파일이 없음 — LABS.wd.plus가 실전반 ZIP인지 본다');
console.log('xd: 통합 06-2편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음 — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · '));
