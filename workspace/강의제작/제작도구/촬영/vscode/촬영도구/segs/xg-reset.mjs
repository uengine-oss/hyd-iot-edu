// 실전반 2회차 07 덧붙임편(돌아가는 그래프에 새 설비 더하기): 녹화 밖 확인 — 그 편의 첫 화면이 맞는지만 보고 아무것도 바꾸지 않는다(녹화하지 않는다).
// 덧붙임편은 통합반 07편 녹화가 끝난 그 촬영 폴더(LABS.wn)에서 잇는다. 두 반은 바이트까지 같은 실습 ZIP을 받고, 덧붙임편이 쓰는 자료(8호기 new_unit/, 넓힌 스키마 표 model/,
//   질문 목록 · 답안지)는 그 ZIP의 랩 맨 위 extra/에 처음부터 들어 있다(2026-12-15 사용자 「이 짜임으로」 — 덧붙임 ZIP을 덮어 풀던 판을 갈음). 넓힌 판을 지금 쓰는 자리
//   (data/model/ · app/features/)로 바꾸는 일은 덧붙임편 2장의 부탁(09-1)이 Codex에게 맡긴다. 그래서 이 모듈은 폴더도 랩 DB도 바꾸지 않는다 — Codex 대화 · 터미널 ·
//   랩 DB(07에서 넣은 그래프) · Neo4j Browser는 통합 07편 끝(wn-07) 그대로이고, 덧붙임편의 부탁은 07에서 연 그 대화에 잇는다.
// 부르기: 통합 07편 마지막 구간(wn-07)을 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xg-reset.mjs
// 멈추는 때(까닭을 댄다): 녹화 브라우저에 그 폴더가 열려 있지 않다 · LABS.wn의 ZIP에 extra/가 없다(옛 판) · 그 폴더의 extra/가 ZIP과 다르다 ·
//   09-1이 바꿀 파일(extra/의 model/ 표 · 질문 목록 · 답안지와 같은 이름의 data/model/ · app/features/ 파일)이 실습 ZIP 판이 아니다
//   (덧붙임편을 이미 찍은 폴더 — 통합 07편부터 다시 찍는다. wn-reset이 되돌린다).
const {LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const {execFileSync} = await import('node:child_process');
const fs = await import('node:fs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다(lab-common resetLab과 같다)
const lab = LABS.wn.dir, root = lab.split('/').pop();
const stop = why => { throw Error('xg 되돌리기: ' + why + ' (segs/xg-reset.mjs)'); };
// extra/의 넓힌 판이 들어갈 자리 — 규칙 파일 끝 줄(session2_design_lab.EXTRA_RULE)의 「data/와 app/features/의 같은 이름 파일」
const place = f => f.startsWith('extra/model/') ? 'data/model/' + f.slice('extra/model/'.length) : f.startsWith('extra/new_unit/') ? null : 'app/features/' + f.slice('extra/'.length);

const {p, close} = await openPage(0);
const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
await close();
if (open !== '/' + lab) stop('녹화 브라우저에 통합 07편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합 07편을 끝까지 찍은 그 화면에서 부른다');
const {files, wrong} = extraAsZip('wn');
if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합 07편부터 다시 찍는다)');
const targets = files.map(place).filter(Boolean);
const moved = targets.filter(t => !fs.existsSync(lab + '/' + t) || !fs.readFileSync(lab + '/' + t).equals(execFileSync(TAR, ['-xOf', LABS.wn.zip, root + '/' + t], {maxBuffer: 1 << 26})));
if (moved.length) stop('09-1이 바꿀 파일이 실습 ZIP 판이 아님 — ' + moved.join(' · ') + ' (덧붙임편을 이미 찍은 폴더다. 통합 07편부터 다시 찍는다 — wn-reset이 되돌린다)');
console.log('xg: 통합 07편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일이 받은 그대로이고 바꿀 파일 ' + targets.length + '개(' + targets.join(' · ') + ')가 실습 ZIP 판(바꾼 것 없음)');
