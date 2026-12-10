// 통합 4회차 VS Code 세 편(ie · ib · iu — 합성/통합_04_05 · 06 · 07)과 실전반 덧붙임 편(xe · xl · xu — 합성/실전_04_05덧 · 06덧 · 07덧)의 녹화 밖 되돌리기가 함께 쓰는 것.
// resetIngest(key, top): 통합반 편의 첫 화면 — 촬영 폴더의 app/features · data를 ZIP 그대로 돌리고(ZIP의 그 파일을 다시 꺼내고, ZIP에 없는 파일은 지운다 — Codex가 새로 만든 파일,
//   덧붙임편이 더한 매뉴얼 · 그래프 파일), 맨 위의 ZIP에 없는 파일(키 넣는 장면이 만든 .env · 붙여 넣다 멈춘 사본)을 지운 뒤 resetLab(폴더 열기 · 신뢰 · 랩 DB 지우기 · 터미널 닫기 ·
//   편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기 · 새 대화)을 한다. 끝에 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보이면 멈춘다(./run.sh archive로 보관하고 다시).
// unpackAddon4(key, envName, who): 덧붙임 편 — 통합반 편 녹화가 끝난 그 촬영 폴더에 실전반 덧붙임 ZIP을 겹쳐 푼다(녹화하지 않는다). 4회차 덧붙임 ZIP은 3 · 5회차(addon3.mjs — 새 폴더 하나)와 달리
//   랩 폴더 이름부터 시작하는 data/의 파일(문서 목록 · 새 매뉴얼 · 새 설비 그래프)을 덮어쓰고 더한다 — 학생이 실습 ZIP을 풀었던 자리에 덧붙임 ZIP을 풀면 그렇게 합쳐진다(코딩랩 「실전반 덧붙임」).
//   그래서 폴더를 되돌리지 않는다(Codex 대화 · 터미널 · 결과 화면 · 탐색기는 통합반 편 끝 그대로).
//   멈추는 때(까닭을 댄다): 덧붙임 ZIP 자리가 없음 · 녹화 브라우저에 그 촬영 폴더가 열려 있지 않음 · ZIP 안에 랩 폴더 밖 파일(가이드 html 말고)이 있음 ·
//   덧붙임 파일이 이미 모두 같은 바이트로 들어 있음(덧붙임편을 이미 찍은 폴더 — 통합반 편부터 다시 찍는다, <key>-reset이 되돌린다).
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const TAR = 'C:/Windows/System32/tar.exe';   // Windows tar(bsdtar)가 zip을 푼다 — Git의 GNU tar는 D:를 원격 주소로 읽고 zip을 못 푼다(lab-common resetLab과 같다)
const filesIn = (zip, root) => execFileSync(TAR, ['-tf', zip], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/') && e.startsWith(root + '/')).map(e => e.slice(root.length + 1));

export async function resetIngest(key, top) {
 const {dir: lab, zip} = LABS[key], root = path.basename(lab), who = key + '-reset';
 const inZip = new Set(filesIn(zip, root));
 const walk = d => fs.existsSync(lab + '/' + d) ? fs.readdirSync(lab + '/' + d, {recursive: true, withFileTypes: true}).filter(e => e.isFile()).map(e => path.relative(lab, path.join(e.parentPath, e.name)).replace(/\\/g, '/')) : [];
 for (const f of [...walk('app/features'), ...walk('data')]) if (!inZip.has(f) && !f.includes('__pycache__')) { fs.rmSync(lab + '/' + f); console.log(who + ': ZIP에 없는 ' + f + '을 지움'); }
 for (const e of fs.readdirSync(lab, {withFileTypes: true})) {   // 맨 위: ZIP에 없는 것(.env · 「.env copy.example」 · Codex가 만든 폴더) — output/과 랩 DB 연결 파일은 resetLab이 다룬다
  if (['output', '.lab_connection.json'].includes(e.name) || inZip.has(e.name) || [...inZip].some(f => f.startsWith(e.name + '/'))) continue;
  fs.rmSync(lab + '/' + e.name, {recursive: true}); console.log(who + ': ZIP에 없는 ' + e.name + '을 지움');
 }
 const restore = [...inZip].filter(f => f.startsWith('app/features/') || f.startsWith('data/'));
 await resetLab(key, {reload: true, restore, top});
 const {p, close} = await openPage(0);
 const text = await p.text();
 await close();
 if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/' + who + '.mjs)');
}

export async function unpackAddon4(key, envName, who) {
 const lab = LABS[key].dir, root = path.basename(lab);
 const stop = why => { throw Error(who + ' 되돌리기: ' + why + ' (segs/' + who + '-reset.mjs)'); };
 const addon = (process.env[envName] ?? '').replace(/\\/g, '/');
 if (!addon || !fs.statSync(addon, {throwIfNoEntry: false})?.isFile()) stop(envName + '에 실전반 덧붙임 ZIP(' + root + '_실전반덧붙임.zip)을 준다 — 지금 「' + addon + '」');
 const {p, close} = await openPage(0);
 const open = URL.canParse(p.url()) ? new URL(p.url()).searchParams.get('folder') : null;   // 같은 이름의 랩 폴더가 여럿이라 주소의 folder 값으로 가린다(resetLab과 같다)
 await close();
 if (open !== '/' + lab) stop('녹화 브라우저에 통합반 편 촬영 폴더 ' + lab + '가 열려 있지 않음(지금 ' + open + ') — 통합반 편을 끝까지 찍은 그 화면에서 부른다');
 const all = execFileSync(TAR, ['-tf', addon], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e && !e.endsWith('/'));
 const inLab = all.filter(e => e.startsWith(root + '/')), stray = all.filter(e => !e.startsWith(root + '/') && !e.endsWith('_guide.html'));
 if (!inLab.length || stray.length) stop(addon + ' 안이 ' + root + '/로 시작하는 덧붙임이 아님 — 랩 밖 ' + (stray.join(' · ') || '없음'));
 const same = inLab.every(e => { const f = path.dirname(lab) + '/' + e; return fs.existsSync(f) && Buffer.compare(fs.readFileSync(f), execFileSync(TAR, ['-xOf', addon, e])) === 0; });
 if (same) stop('덧붙임 파일(' + inLab.map(e => e.slice(root.length + 1)).join(' · ') + ')이 이미 모두 같은 바이트로 있음 — 덧붙임편을 이미 찍은 폴더다. 통합반 편부터 다시 찍는다(' + key + '-reset이 되돌린다)');
 execFileSync(TAR, ['-xf', addon, '-C', path.dirname(lab), ...inLab], {encoding: 'utf8'});
 console.log(who + ': 통합반 편 촬영 폴더 ' + lab + '에 덧붙임 ' + inLab.length + '개 파일(' + inLab.map(e => e.slice(root.length + 1)).join(' · ') + ')을 ' + addon + '에서 겹쳐 풂');
}
