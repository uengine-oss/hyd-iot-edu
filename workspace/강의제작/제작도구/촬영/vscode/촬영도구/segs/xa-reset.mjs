// 실전반 3회차 05 추가 단계편(원인이 다른 SOP 더하기): 녹화 밖 상태 맞춤 — 통합 05편 끝 화면에 실전반 몫을 얹는다(녹화하지 않는다).
// 실전반 영상은 통합 05편 영상(마무리 큐만 뺌)에 이 편을 이어 붙인 한 영상이다(강의 README 「이 강의」). 그래서 이 편은 통합 05편 녹화가 끝난 그 촬영 폴더(LABS.ca — 통합반 ZIP)와
//   끝 화면에서 잇고, 이 모듈이 그 폴더에 실전반 ZIP(LABS.ca.plus)에만 있는 파일 — 운전팀의 다음 요청(extra/next_request/)과 규칙 파일 끝 줄 — 을 얹는다(lab-common plusOverlay).
//   탐색기 · 터미널 · 결과 화면은 통합 05편 끝 그대로이고 탐색기에 extra가 새로 보인다. 학생은 이 편 1장에서 extra를 처음 연다. Codex 대화는 이 편 첫 부탁에서 새로 연다.
// 부르기: 통합 05편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xa-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · 실전반 몫이 app/features 안에 있다 · 답안지나 SOP 표에 팬 구동 불량의 SOP(SOP-FAN)가 이미 있다
//   (이 편을 이미 찍은 폴더 — 통합 05편부터 다시 찍는다. ca-reset이 표 넷과 규칙 파일을 통합반 판으로 돌리고 extra/를 걷는다).
import fs from 'node:fs';
const {LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.ca.dir, MARK = 'SOP-FAN';
const stop = why => { throw Error('xa 되돌리기: ' + why + ' (segs/xa-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 05편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 05편을 끝까지 찍은 그 화면에서 부른다');
for (const f of ['expected_cases.csv', 'sop_table.csv'].map(n => lab + '/app/features/' + n))
 if (fs.existsSync(f) && fs.readFileSync(f, 'utf8').includes(MARK)) stop(f + '에 ' + MARK + ' 줄이 이미 있음 — 이 편을 이미 찍은 폴더다. 통합 05편부터 다시 찍는다(ca-reset)');
const {put, same} = plusOverlay('ca');
if (!put.length && !same.length) stop('실전반 ZIP에 통합반 ZIP과 다른 파일이 없음 — LABS.ca.plus가 실전반 ZIP인지 본다');
console.log('xa: 통합 05편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음 — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · '));
