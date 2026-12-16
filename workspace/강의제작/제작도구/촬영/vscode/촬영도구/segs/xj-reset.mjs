// 실전반 3회차 06 추가 단계편(다음 경보에 같은 기능): 녹화 밖 상태 맞춤 — 통합 06편 끝 화면에 실전반 몫을 얹는다(녹화하지 않는다).
// 실전반 영상은 통합 06편 영상(마무리 큐만 뺌)에 이 편을 이어 붙인 한 영상이다. 그래서 이 편은 통합 06편 녹화가 끝난 그 촬영 폴더(LABS.cj — 통합반 ZIP)와 끝 화면에서 잇고,
//   이 모듈이 실전반 ZIP(LABS.cj.plus)에만 있는 파일 — 2호기 경보 자료(extra/next_alarm/)와 규칙 파일 끝 줄 — 을 얹는다(xa-reset.mjs 머리말과 같다).
//   2호기는 python run.py --alarm extra/next_alarm으로 돌린다.
// 부르기: 통합 06편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xj-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · 실전반 몫이 app/features 안에 있다 · 결과 화면에 2호기(HYD-02)가 이미 나와 있다
//   (이 편을 이미 찍은 폴더 — 통합 06편부터 다시 찍는다. cj-reset이 output/을 지우고 표와 규칙 파일을 통합반 판으로 돌린다).
import fs from 'node:fs';
const {LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.cj.dir, MARK = 'HYD-02';
const stop = why => { throw Error('xj 되돌리기: ' + why + ' (segs/xj-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 06편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 06편을 끝까지 찍은 그 화면에서 부른다');
const result = lab + '/output/result.html';
if (fs.existsSync(result) && fs.readFileSync(result, 'utf8').includes(MARK)) stop('결과 화면에 ' + MARK + '가 이미 나와 있음 — 이 편을 이미 찍은 폴더다. 통합 06편부터 다시 찍는다(cj-reset)');
const {put, same} = plusOverlay('cj');
if (!put.length && !same.length) stop('실전반 ZIP에 통합반 ZIP과 다른 파일이 없음 — LABS.cj.plus가 실전반 ZIP인지 본다');
console.log('xj: 통합 06편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음 — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · '));
