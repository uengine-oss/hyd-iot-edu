// 통합 4회차 VS Code 실습 두 편의 랩 폴더 셋(ie · ib · iu — 합성/통합_04_04-1 · 04-2 · 05-1 · 05-2)과 실전반 덧 셋(xe · xl · xu — 합성/실전_04_04-1덧 · 05-1덧 · 05-2덧)의 녹화 밖 되돌리기가 함께 쓰는 것.
// 반마다 실습 ZIP이 다르다 — 촬영 폴더는 통합반 ZIP(LABS 줄 extra: false)이고, 추가 단계편이 쓰는 자료(랩 맨 위 extra/)와 그것을 가리키는 규칙 파일 · 명령은 실전반 ZIP(LABS 줄 plus)에만 있다.
//   extra/ 안의 자리는 data/ 안의 같은 자리이고, 추가 단계편 첫 부탁이 Codex에게 data/의 그 자리에 넣게 한다(규칙 파일 끝 줄).
// resetIngest(key, top): 통합반 편의 첫 화면 — 촬영 폴더를 통합반 ZIP 그대로 돌리고(ZIP에 없는 파일은 지우고, ZIP과 바이트가 다르거나 없는 파일은 다시 꺼낸다 — Codex가 채우거나 새로 만든 파일,
//   추가 단계편이 얹은 실전반 몫과 data/에 넣은 매뉴얼 · 그래프 파일, 키 넣는 장면이 만든 .env), resetLab(폴더 열기 · 신뢰 · 랩 DB 지우기 · 터미널 닫기 ·
//   편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기 · 새 대화)을 한다. 끝에 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보이면 멈춘다(./run.sh archive로 보관하고 다시).
// overlayExtra4(key, who): 추가 단계편 — 통합반 편 녹화가 끝난 그 촬영 폴더에 실전반 몫을 얹는다(lab-common plusOverlay). Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합반 편 끝 그대로이고
//   탐색기에 extra가 새로 보인다. 학생은 이 편 1장에서 extra를 처음 연다. 3회차 xa-reset과 같은 꼴이다.
//   멈추는 때(까닭을 댄다): 녹화 브라우저에 그 촬영 폴더가 열려 있지 않음 · 실전반 ZIP에 extra/가 없음 ·
//   extra/의 파일이 data/의 같은 자리에 같은 바이트로 이미 있음(이 편을 이미 찍은 폴더 — 통합반 편부터 다시 찍는다, <key>-reset이 폴더를 ZIP 판으로 돌린다).
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {resetLab, LABS, plusOverlay} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다 — Git의 GNU tar는 D:를 원격 주소로 읽고 zip을 못 푼다(lab-common resetLab과 같다)
const filesIn = (zip, root) => execFileSync(TAR, ['-tf', zip], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/') && e.startsWith(root + '/')).map(e => e.slice(root.length + 1));
const bytesIn = (zip, root, f) => execFileSync(TAR, ['-xOf', zip, root + '/' + f], {maxBuffer: 1 << 26});

export async function resetIngest(key, top) {
 const {dir: lab, zip} = LABS[key], root = path.basename(lab), who = key + '-reset';
 const inZip = new Set(filesIn(zip, root));
 const own = f => /^(output\/|\.lab_connection\.json$)/.test(f) || f.includes('__pycache__');   // 실행이 남긴 것과 랩 DB 연결 파일은 resetLab이 다룬다
 for (const e of fs.readdirSync(lab, {recursive: true, withFileTypes: true})) {
  if (!e.isFile()) continue;
  const f = path.relative(lab, path.join(e.parentPath, e.name)).replace(/\\/g, '/');
  if (!inZip.has(f) && !own(f)) { fs.rmSync(lab + '/' + f); console.log(who + ': ZIP에 없는 ' + f + '을 지움'); }
 }
 const dirs = new Set([...inZip].flatMap(f => f.split('/').slice(0, -1).map((_, i, a) => a.slice(0, i + 1).join('/'))));
 for (const d of fs.readdirSync(lab, {recursive: true, withFileTypes: true}).filter(e => e.isDirectory()).map(e => path.relative(lab, path.join(e.parentPath, e.name)).replace(/\\/g, '/')).sort((a, b) => b.length - a.length))
  if (!dirs.has(d) && d !== 'output' && !own(d + '/') && fs.existsSync(lab + '/' + d) && !fs.readdirSync(lab + '/' + d).length) fs.rmdirSync(lab + '/' + d);   // 비워진 extra/ 같은 폴더
 const restore = [...inZip].filter(f => !fs.existsSync(lab + '/' + f) || !fs.readFileSync(lab + '/' + f).equals(bytesIn(zip, root, f)));
 if (restore.length) console.log(who + ': ZIP 판으로 돌림 — ' + restore.join(' · '));
 await resetLab(key, {reload: true, restore, top});
 const {p, close} = await openPage(0);
 const text = await p.text();
 await close();
 if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/' + who + '.mjs)');
}

export async function overlayExtra4(key, who) {
 const {dir: lab, plus} = LABS[key], root = path.basename(lab);
 const stop = why => { throw Error(who + ' 되돌리기: ' + why + ' (segs/' + who + '-reset.mjs)'); };
 const {p, close} = await openPage(0);
 const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
 await close();
 if (open !== '/' + lab) stop('녹화 브라우저에 통합반 편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합반 편을 끝까지 찍은 그 화면에서 부른다');
 const extra = filesIn(plus, root).filter(f => f.startsWith('extra/'));
 if (!extra.length) stop(plus + ' 안에 ' + root + '/extra/가 없음 — LABS 줄 plus가 실전반 ZIP인지 본다');
 const placed = extra.filter(f => { const d = lab + '/data/' + f.slice('extra/'.length); return fs.existsSync(d) && fs.readFileSync(d).equals(bytesIn(plus, root, f)); });
 if (placed.length) stop('extra/의 ' + placed.join(' · ') + '이 data/의 같은 자리에 같은 바이트로 이미 있음 — 이 편을 이미 찍은 폴더다. 통합반 편부터 다시 찍는다(' + key + '-reset이 폴더를 ZIP 판으로 돌린다)');
 const {put, same} = plusOverlay(key);
 console.log(who + ': 통합반 편 촬영 폴더 ' + lab + '에 실전반 몫을 얹음 — ' + [...put, ...same.map(f => f + '(이미 그 판)')].join(' · '));
}
