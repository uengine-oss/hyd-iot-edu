// 실전반 3회차 06 추가 단계편(다음 경보에 같은 기능): 녹화 밖 확인 — 그 편의 첫 화면이 맞는지만 보고 아무것도 바꾸지 않는다(녹화하지 않는다).
// 추가 단계편은 통합 06편(LABS.cj) 녹화가 끝난 그 촬영 폴더에서 잇는다. 이 편이 쓰는 2호기 경보 자료는 두 반이 같이 받는 실습 ZIP의 랩 맨 위 extra/next_alarm/에
//   처음부터 들어 있다(2026-12-15 extra 짜임 — xa-reset.mjs 머리말과 같다). 2호기는 python run.py --alarm extra/next_alarm으로 돌린다.
// 부르기: 통합 06편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xj-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · LABS.cj의 ZIP에 extra/가 없다(옛 판) · 그 폴더의 extra/가 ZIP과 다르다 ·
//   결과 화면에 2호기(HYD-02)가 이미 나와 있다(이 편을 이미 찍은 폴더 — 통합 06편부터 다시 찍는다. cj-reset이 output/을 지우고 표를 ZIP 판으로 돌린다).
import fs from 'node:fs';
const {LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const lab = LABS.cj.dir, MARK = 'HYD-02';
const stop = why => { throw Error('xj 되돌리기: ' + why + ' (segs/xj-reset.mjs)'); };

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 06편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 06편을 끝까지 찍은 그 화면에서 부른다');
const {files, wrong} = extraAsZip('cj');
if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합 06편부터 다시 찍는다)');
const result = lab + '/output/result.html';
if (fs.existsSync(result) && fs.readFileSync(result, 'utf8').includes(MARK)) stop('결과 화면에 ' + MARK + '가 이미 나와 있음 — 이 편을 이미 찍은 폴더다. 통합 06편부터 다시 찍는다(cj-reset이 output/을 지운다)');
console.log('xj: 통합 06편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일이 받은 그대로이고 결과 화면에 ' + MARK + '가 없음(바꾼 것 없음)');
