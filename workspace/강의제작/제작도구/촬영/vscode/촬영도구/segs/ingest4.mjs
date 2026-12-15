// 통합 4회차 VS Code 세 편(ie · ib · iu — 합성/통합_04_05 · 06 · 07)과 실전반 추가 단계편(xe · xl · xu — 합성/실전_04_05덧 · 06덧 · 07덧)의 녹화 밖 되돌리기가 함께 쓰는 것.
// 두 반은 바이트까지 같은 실습 ZIP을 받고, 추가 단계편이 쓰는 자료는 그 ZIP의 랩 맨 위 extra/에 처음부터 든다(2026-12-15 extra 짜임 — 2회차 사용자 결정 「이 짜임으로」를
//   4회차로 넓힘, 작업/2026-12-15_통합3-미리세팅). extra/ 안의 자리는 data/ 안의 같은 자리이고, 추가 단계편 첫 부탁이 Codex에게 data/의 그 자리에 넣게 한다(규칙 파일 끝 줄).
// resetIngest(key, top): 통합반 편의 첫 화면 — 촬영 폴더의 app/features · data · extra를 ZIP 그대로 돌리고(ZIP의 그 파일을 다시 꺼내고, ZIP에 없는 파일은 지운다 — Codex가 새로 만든 파일,
//   추가 단계편이 data/에 넣은 매뉴얼 · 그래프 파일), 맨 위의 ZIP에 없는 파일(키 넣는 장면이 만든 .env · 붙여 넣다 멈춘 사본)을 지운 뒤 resetLab(폴더 열기 · 신뢰 · 랩 DB 지우기 · 터미널 닫기 ·
//   편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기 · 새 대화)을 한다. 끝에 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보이면 멈춘다(./run.sh archive로 보관하고 다시).
//   LABS의 ZIP에 extra/가 없으면(extra 짜임 앞의 옛 판) 까닭을 대며 멈춘다 — 생성기 --apply 뒤 새 ZIP을 새 폴더에 풀고 LABS를 고친다.
// checkExtra4(key, who): 추가 단계편 — 통합반 편 녹화가 끝난 그 촬영 폴더를 바꾸지 않고, 이 편의 첫 화면이 맞는지만 본다(녹화하지 않는다).
//   폴더를 되돌리지도 풀어 넣지도 않는다 — Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합반 편 끝 그대로이고, 학생은 이 편 1장에서 extra를 처음 연다. 2회차 xd-reset · 3회차 xa-reset과 같은 꼴이다.
//   멈추는 때(까닭을 댄다): 녹화 브라우저에 그 촬영 폴더가 열려 있지 않음 · LABS의 ZIP에 extra/가 없음(옛 판) · 그 폴더의 extra/가 ZIP과 다름 ·
//   extra/의 파일이 data/의 같은 자리에 같은 바이트로 이미 있음(이 편을 이미 찍은 폴더 — 통합반 편부터 다시 찍는다, <key>-reset이 data를 ZIP 판으로 돌린다).
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {resetLab, LABS, extraAsZip} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다 — Git의 GNU tar는 D:를 원격 주소로 읽고 zip을 못 푼다(lab-common resetLab과 같다)
const filesIn = (zip, root) => execFileSync(TAR, ['-tf', zip], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/') && e.startsWith(root + '/')).map(e => e.slice(root.length + 1));

export async function resetIngest(key, top) {
 const {dir: lab, zip} = LABS[key], root = path.basename(lab), who = key + '-reset';
 const extra = extraAsZip(key);      // ZIP에 extra/가 없으면(extra 짜임 앞의 옛 판) 까닭을 대며 멈춘다
 const inZip = new Set(filesIn(zip, root));
 const walk = d => fs.existsSync(lab + '/' + d) ? fs.readdirSync(lab + '/' + d, {recursive: true, withFileTypes: true}).filter(e => e.isFile()).map(e => path.relative(lab, path.join(e.parentPath, e.name)).replace(/\\/g, '/')) : [];
 for (const f of [...walk('app/features'), ...walk('data'), ...walk('extra')]) if (!inZip.has(f) && !f.includes('__pycache__')) { fs.rmSync(lab + '/' + f); console.log(who + ': ZIP에 없는 ' + f + '을 지움'); }
 for (const e of fs.readdirSync(lab, {withFileTypes: true})) {   // 맨 위: ZIP에 없는 것(.env · 「.env copy.example」 · Codex가 만든 폴더) — output/과 랩 DB 연결 파일은 resetLab이 다룬다
  if (['output', '.lab_connection.json'].includes(e.name) || inZip.has(e.name) || [...inZip].some(f => f.startsWith(e.name + '/'))) continue;
  fs.rmSync(lab + '/' + e.name, {recursive: true}); console.log(who + ': ZIP에 없는 ' + e.name + '을 지움');
 }
 const restore = [...inZip].filter(f => f.startsWith('app/features/') || f.startsWith('data/') || extra.files.includes(f));
 await resetLab(key, {reload: true, restore, top});
 const {p, close} = await openPage(0);
 const text = await p.text();
 await close();
 if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/' + who + '.mjs)');
}

// 추가 단계편 첫 화면의 파일 쪽(브라우저 없이 잴 수 있는 몫) → {files: ZIP의 extra/ 파일, wrong: extra/가 ZIP과 다른 것, placed: data/의 같은 자리에 같은 바이트로 이미 든 extra 파일}.
export function extraState(key) {
 const lab = LABS[key].dir;
 const {files, wrong} = extraAsZip(key);
 const placed = files.filter(f => { const d = lab + '/data/' + f.slice('extra/'.length); return fs.existsSync(d) && fs.readFileSync(d).equals(fs.readFileSync(lab + '/' + f)); });
 return {files, wrong, placed};
}

export async function checkExtra4(key, who) {
 const lab = LABS[key].dir;
 const stop = why => { throw Error(who + ' 되돌리기: ' + why + ' (segs/' + who + '-reset.mjs)'); };
 const {p, close} = await openPage(0);
 const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
 await close();
 if (open !== '/' + lab) stop('녹화 브라우저에 통합반 편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합반 편을 끝까지 찍은 그 화면에서 부른다');
 const {files, wrong, placed} = extraState(key);
 if (wrong.length) stop(lab + '/extra/가 받은 ZIP과 다름 — ' + wrong.join(' · ') + ' (통합반 편부터 다시 찍는다)');
 if (placed.length) stop('extra/의 ' + placed.join(' · ') + '이 data/의 같은 자리에 같은 바이트로 이미 있음 — 이 편을 이미 찍은 폴더다. 통합반 편부터 다시 찍는다(' + key + '-reset이 data를 ZIP 판으로 돌린다)');
 console.log(who + ': 통합반 편 촬영 폴더 ' + lab + ' 그대로 — extra/ ' + files.length + '개 파일(' + files.join(' · ') + ')이 받은 그대로이고 data/에 아직 넣지 않음(바꾼 것 없음)');
}
