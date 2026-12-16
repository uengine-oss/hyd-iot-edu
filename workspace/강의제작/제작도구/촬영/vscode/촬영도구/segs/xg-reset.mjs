// 실전반 2회차 07 추가 단계편(돌아가는 그래프에 새 설비 더하기): 녹화 밖 상태 맞춤 — 통합 07편 끝 화면에 실전반 몫을 얹는다(녹화하지 않는다).
// 실전반 영상은 통합 07편 영상(마무리 큐만 뺌)에 이 편을 이어 붙인 한 영상이다(강의 README 「이 강의」). 그래서 이 편은 통합 07편 녹화가 끝난 그 촬영 폴더(LABS.wn — 통합반 ZIP)와
//   끝 화면에서 잇고, 이 모듈이 그 폴더에 실전반 ZIP(LABS.wn.plus)에만 있거나 다른 파일 — 랩 맨 위 extra/(8호기 자료 new_unit/ · 넓힌 스키마 표 model/ · 질문 목록 · 답안지) · 규칙 파일 끝 줄 ·
//   python run.py add(run.py 설명과 app/utils/actions.py) — 을 얹는다(lab-common plusOverlay). 랩 DB는 건드리지 않는다 — 07에서 넣은 그래프에 새 설비를 더하는 편이다.
//   Codex 대화 · 터미널 · Neo4j Browser는 통합 07편 끝(wn-07b) 그대로이고, 넓힌 판을 지금 쓰는 자리(data/model/ · app/features/)로 바꾸는 일은 2장의 부탁(09-1)이 07에서 연 그 대화에 맡긴다.
// 부르기: 통합 07편 마지막 구간(wn-07b)을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xg-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · 실전반 몫이 app/features 안에 있다 · 09-1이 바꿀 파일이 통합반 ZIP 판이 아니다
//   (이 편을 이미 찍은 폴더 — 통합 07편부터 다시 찍는다. wn-reset이 그 파일들과 실전반 몫을 통합반 판으로 돌린다).
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
const {LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다(lab-common resetLab과 같다)
const lab = LABS.wn.dir, root = lab.split('/').pop();
const stop = why => { throw Error('xg 되돌리기: ' + why + ' (segs/xg-reset.mjs)'); };
// extra/의 넓힌 판이 들어갈 자리 — 규칙 파일 끝 줄(session2_design_lab.EXTRA_RULE)의 「data/와 app/features/의 같은 이름 파일」
const place = f => f.startsWith('extra/model/') ? 'data/model/' + f.slice('extra/model/'.length) : f.startsWith('extra/') && !f.startsWith('extra/new_unit/') ? 'app/features/' + f.slice('extra/'.length) : null;

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 07편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 07편을 끝까지 찍은 그 화면에서 부른다');
const wider = execFileSync(TAR, ['-tf', LABS.wn.plus], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e.startsWith(root + '/extra/') && !e.endsWith('/')).map(e => place(e.slice(root.length + 1))).filter(Boolean);
if (!wider.length) stop('실전반 ZIP에 extra/의 넓힌 판이 없음 — LABS.wn.plus가 실전반 ZIP인지 본다');
const moved = wider.filter(t => !fs.existsSync(lab + '/' + t) || !fs.readFileSync(lab + '/' + t).equals(execFileSync(TAR, ['-xOf', LABS.wn.zip, root + '/' + t], {maxBuffer: 1 << 26})));
if (moved.length) stop('09-1이 바꿀 파일이 통합반 ZIP 판이 아님 — ' + moved.join(' · ') + ' (이 편을 이미 찍은 폴더다. 통합 07편부터 다시 찍는다 — wn-reset)');
const {put, same} = plusOverlay('wn');
if (!put.length && !same.length) stop('실전반 ZIP에 통합반 ZIP과 다른 파일이 없음 — LABS.wn.plus가 실전반 ZIP인지 본다');
console.log('xg: 통합 07편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음 — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · ') + ' · 09-1이 바꿀 파일 ' + wider.length + '개는 통합반 ZIP 판');
