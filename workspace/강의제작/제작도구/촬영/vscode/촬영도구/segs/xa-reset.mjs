// 실전반 3회차 05 추가 단계편(원인이 다른 SOP 더하기): 녹화 밖 확인 — 그 편의 첫 화면이 맞는지만 보고 아무것도 바꾸지 않는다(녹화하지 않는다).
// 추가 단계편은 통합 05편(LABS.ca) 녹화가 끝난 그 촬영 폴더에서 잇는다. 두 반은 바이트까지 같은 실습 ZIP을 받고, 이 편이 쓰는 운전팀의 다음 요청은 그 ZIP의
//   랩 맨 위 extra/next_request/에 처음부터 들어 있다(2026-12-15 extra 짜임 — 2회차 사용자 결정 「이 짜임으로」을 3회차로 넓힘, 작업/2026-12-15_통합3-미리세팅).
//   학생은 이 편 1장에서 extra를 처음 연다. 그래서 이 모듈은 폴더를 되돌리지도 풀어 넣지도 않는다 — 탐색기 · 터미널 · 결과 화면은 통합 05편 끝 그대로이고,
//   Codex 대화는 이 편 첫 부탁에서 새로 연다. 2회차 xd-reset.mjs와 같은 꼴이다.
// 부르기: 통합 05편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xa-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · LABS.ca의 ZIP에 extra/가 없다(옛 판) · 그 폴더의 extra/가 ZIP과 다르다 ·
//   답안지나 SOP 표에 팬 구동 불량의 SOP(SOP-FAN)가 이미 있다(이 편을 이미 찍은 폴더 — 통합 05편부터 다시 찍는다. ca-reset이 표 넷을 ZIP 판으로 돌린다).
import fs from 'node:fs';
const {LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.ca.dir, MARK = 'SOP-FAN';
const stop = why => { throw Error('xa 되돌리기: ' + why + ' (segs/xa-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 05편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 05편을 끝까지 찍은 그 화면에서 부른다');
const {files, wrong} = extraAsZip('ca');
if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합 05편부터 다시 찍는다)');
for (const f of ['expected_cases.csv', 'sop_table.csv'].map(n => lab + '/app/features/' + n))
 if (fs.existsSync(f) && fs.readFileSync(f, 'utf8').includes(MARK)) stop(f + '에 ' + MARK + ' 줄이 이미 있음 — 이 편을 이미 찍은 폴더다. 통합 05편부터 다시 찍는다(ca-reset이 표 넷을 ZIP 판으로 돌린다)');
console.log('xa: 통합 05편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일이 받은 그대로이고 답안지 · SOP 표에 ' + MARK + ' 줄이 없음(바꾼 것 없음)');
