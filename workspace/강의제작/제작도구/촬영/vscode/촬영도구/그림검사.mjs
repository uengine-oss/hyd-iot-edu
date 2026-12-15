// 그림검사 — 웹 VS Code 실습 영상의 펜 그림 · 글상자를 녹화 전에 기계로 잰다(정적 검사). 사람 눈 판정을 대신하지 않고, 확실한 어긋남과 먼저 볼 곳을 낸다.
// 녹화 브라우저 · 웹 VS Code 서버 · Codex를 건드리지 않는다. 구간 모듈은 「기록만 하는 대역」(구간검사.mjs와 같은 방법을 새로 짬)으로 화면 없이 돌리고,
// 글자 폭은 이 PC의 Playwright로 따로 띄운 헤드리스 Chromium에서 녹화와 같은 화면 값(config.json viewport)으로 draw.mjs를 그려 잰다(덧그림.mjs와 같은 길).
// 언제: 정의를 고친 뒤 녹화 · 합치기 전에. 합성.py가 얹을 그림이 있는 편을 합칠 때 검사 단계로 부른다(--쓰인구간 · 어긋남이면 합치지 않는다).
//
// 쓰는 법(Git Bash, 이 폴더에서):
//   node 그림검사.mjs wb wd wo wg                                지금 판(workspace/강의제작/제작도구/촬영/vscode)의 편들(wb · wd는 단계표로만 찍어 --단계표를 함께 준다)
//   node 그림검사.mjs wb@<뿌리> wo@<뿌리>                         편마다 다른 뿌리(vscode/ 짜임 — git 이력의 옛 판을 꺼낸 폴더)
//   선택: --설정 <json>(기본 이 폴더 그림검사_설정.json) · --출력 <폴더>(기본 <work>/그림검사/<이름>) · --이름 <이름>(기본 지금판 | 옛판) · --그림판 없음
//         --쓰인구간 <접두>=<takes.txt>(녹화 뒤에만 — 합성 편 폴더의 take 차례. take마다 녹화 원본 <work>/<take>/timing.json의 조작 기록에서 큐 id를 읽어
//         (「<take>:<ms>」로 자른 take는 그 앞 기록만), 영상에 들어간 큐의 부름만 쓰임으로 친다. take의 구간 이름은 보지 않는다 — 큐를 다른 구간으로 옮기면
//         옛 구간 이름으로 찍힌 take가 남는다. 녹화 전에는 주지 않는다 — 큐 파일(대본 전 단계표면 그 표)의 구간이 곧 쓰일 구간이다)
//         --부분(--쓰인구간과 함께 — 아직 다 찍지 않은 편, 합성.py --부분): 편이 다 있어야 판정되는 죽은 정의 · 죽은 칸 · 죽은 글상자 · 안 쓰는 구간 파일은 내지 않고 나머지만 본다
//         --단계표 <접두>=<단계표.md>(합성 편 폴더의 단계표 — 단계실행.mjs 머리말): 구간 모듈 파일이 없는 구간은 그 표의 「### 구간」에서 그림 단계 · 녹화 전 그림 · 글상자 ·
//         녹화 전 글상자 · 그림 칸 짚기를 쓰임으로 읽는다(표를 푸는 것은 그 뿌리의 단계실행.mjs 계획 · 정의풀기). 「### 그림 · 글상자」의 정의 주소만으로는 쓰임이 아니다.
//         표의 구간이 모두 대본 전(큐 칸이 빔)이면 구간 목록과 큐(자리 큐 <구간>-s<번호>)도 큐 파일이 아니라 표에서 읽는다 — 대본을 쓰기 전의 큐 파일은 옛 판이라 구간이 다르다
// 나오는 것: 화면 글(편마다 어긋남 · 볼 곳) · <출력>/그림검사.json(모든 결과와 잰 값) · <출력>/그림판_<편>.png(편마다 펜 그림 정의를 다 그린 모습과 글상자를 한 장에 —
//   걸린 칸은 분홍 점선 + 결과 번호, 배경 격자는 100px).
// 종료 코드: 0 = 어긋남 없음(볼 곳은 있을 수 있음), 1 = 어긋남 있음, 2 = 쓰는 법이 틀림 · 돌리지 못함(구간 · 조작 하나라도 대역에서 돌리지 못했으면 — 그 뒤의 쓰임이 빠져 판정을 믿을 수 없다).
//
// 보는 것(갈래 — 어긋남은 확실한 것, 볼 곳은 사람이 먼저 볼 후보):
//  무리 크기 · 무리 글자 크기 · 무리 줄 맞춤(무리검사.py): 한 정의 안 같은 줄(y)·같은 열(x)·같은 글·group으로 묶인 칸.
//  같은 이름 그림 다름: 같은 id의 정의끼리(한 편 안 · 편 사이 — 길잡이) 칸 높이 · 글자 크기 · 판 높이.
//    줄 · 열은 근접_맞춤_px 안에서 묶어, 조금 어긋난 칸은 줄 맞춤으로 걸린다. 줄과 열이 함께 짜인 표(INSTEAD처럼)는 줄에서 높이, 열에서 폭 · 글자 크기만 본다.
//    속을 채운 칸(fill)은 따로 묶는다. 쓰이지 않는 칸은 「죽은 칸」으로만 내고 견주지 않는다. 판정이 괜찮다고 한 차이는 설정 무리_예외의 칸을 무리에서 빼고 견준다(뺀 것을 적는다).
//  칸 글 넘침 · 뜻밖 줄바꿈 · 줄 끝 가운뎃점 · 칸 글이 가운데가 아님: draw.mjs가 그린 칸 글을 글자마다 재어 줄을 나눈다.
//  따로 붙인 글 치우침 · 글이 칸 글과 겹침 · 글이 칸 테두리에 걸침 · 이름표 맞춤: 글(text)이 빈 칸 안에 있으면 가운데, 글 있는 칸 안이면 겹침, 걸치면 걸침,
//    한 칸의 위 · 아래 · 옆에 붙으면(글 폭 8할이 그 칸 폭 안 · 화살표 이름표는 빼고) 그 칸 가운데에 맞는지.
//  글자 너무 작음(설정 글자_최소_px와 그 근거) · 헷갈리는 기호(설정 낱말 목록) · 굽은 화살표 얕음(drop < 띄움 8 + 모서리 18).
//  판 빈자리 · 판 밖으로 나감 · 판 끝에 붙음: 쓰이는 칸 · 글 · 화살표 · 고리를 합친 둘레와 판의 맞선 여백.
//  고리가 옆 칸을 가로지름: 구간이 고리(ring)를 치는 칸마다 draw.mjs로 고리를 그려 옆 칸과 겹치는지.
//  죽은 정의 · 죽은 칸 · 죽은 글상자 · 안 쓰는 구간 파일: 큐 파일의 구간 모듈을 대역으로 돌려(모듈이 없는 구간은 --단계표의 표에서) 펜 그림 · 글상자 · 강조 부름을 모은다.
//  글상자 자리 · 글상자 머리 줄: 편 안 · 편 사이 글상자 왼쪽 위(무리검사.py 줄 맞춤)와 머리 줄 있음 · 없음.
//  글상자와 판 겹침 · 나란한 판 어긋남 · 펜 그림 둘이 겹쳐 뜸: 구간 안에서 함께 떠 있는 펜 그림 판과 글상자(나란한 두 판의 위 · 아래끝이 근접_맞춤_px 안에서 어긋남).
//  칸 글자만 두름: 펜 그림 칸에 테두리 강조(c.emph({pen}, {shape: 'box'}))를 건 곳 — 칸이 아니라 칸 안 글자만 두른다(칸 둘레는 ring).
//  그리지 못함: draw.mjs가 멈춘 칸(화면 밖 등).
// 대역으로 돌리다 멈춘 조작은 「돌리지 못한 조작」으로 세어 낸다 — 그 뒤의 부름이 빠지므로 죽은 정의 결과를 그만큼 덜 믿는다.
// 정의만으로 볼 수 없는 것(말과 그림이 맞는지, 녹화 화면의 대상 · 툴팁, 시각 · 머무는 시간, 강조 화살표 자리, 판 · 글상자 아래의 화면 글)은 보지 않는다 — 합칠 때 시각 검사
//   (얹기.py 검사 — 판 끝이 글 지도의 글을 자름 · 판 아래 글을 짚음 · 강조가 다음 말까지 남음 …) · 사람 눈 몫이다.
// 검사가 잡는지는 그림검사_자가시험.mjs(갈래마다 결함을 심은 사본)로 본다.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {registerHooks} from 'node:module';
import {fileURLToPath, pathToFileURL} from 'node:url';

const DOGU = path.dirname(fileURLToPath(import.meta.url));   // 촬영도구
const REPO = path.resolve(DOGU, '../../../../../..');
const slash = p => p.replace(/\\/g, '/');
const REAL = slash(path.resolve(DOGU, '..'));
const WORK = path.resolve(DOGU, JSON.parse(fs.readFileSync(path.join(DOGU, 'config.json'), 'utf8')).work);   // 녹화 원본 자리 — 출력도 여기(저장소 git 밖)
const die = m => { console.error('그림검사 멈춤: ' + m); process.exit(2); };
for (const ev of ['uncaughtException', 'unhandledRejection']) process.on(ev, e => { console.error('그림검사가 돌다 멈춤: ' + (e?.stack ?? e)); process.exit(2); });   // 종료 코드 1(어긋남)과 갈리게

// ── 인자 ──
const opt = {설정: path.join(DOGU, '그림검사_설정.json'), 출력: null, 이름: null, 그림판: true, 쓰인구간: {}, 부분: false, 단계표: {}};
const 편들 = [];
{
 const a = process.argv.slice(2);
 for (let i = 0; i < a.length; i++) {
  const x = a[i];
  if (x === '--설정') opt.설정 = a[++i]; else if (x === '--출력') opt.출력 = a[++i]; else if (x === '--이름') opt.이름 = a[++i];
  else if (x === '--그림판') { if (a[++i] !== '없음') die('--그림판 뒤에는 「없음」만'); opt.그림판 = false; }
  else if (x === '--부분') opt.부분 = true;
  else if (x === '--단계표') { const m = (a[++i] ?? '').match(/^(wb|wd|wo|wg)=(.+)$/); if (!m) die('--단계표 <wb | wd | wo | wg>=<단계표.md>'); opt.단계표[m[1]] = path.resolve(m[2]); }
  else if (x === '--쓰인구간') { const m = (a[++i] ?? '').match(/^(wb|wd|wo|wg)=(.+)$/); if (!m) die('--쓰인구간 <wb | wd | wo | wg>=<takes.txt>'); opt.쓰인구간[m[1]] = path.resolve(m[2]); }
  else if (/^(wb|wd|wo|wg)(@.+)?$/.test(x)) { const at = x.indexOf('@'); const pre = at < 0 ? x : x.slice(0, at); const root = slash(path.resolve(at < 0 ? REAL : x.slice(at + 1))); if (편들.some(p => p.pre === pre)) die('같은 편을 두 번 줌: ' + pre); 편들.push({pre, root}); }
  else die('모르는 인자 「' + x + '」 — 쓰는 법: node 그림검사.mjs <wb | wd | wo | wg>[@뿌리] … [--설정 json] [--출력 폴더] [--이름 이름] [--그림판 없음]');
 }
 if (!편들.length) die('편 접두가 없음 — 예: node 그림검사.mjs wb wd wo wg');
 if (opt.부분 && !Object.keys(opt.쓰인구간).length) die('--부분은 --쓰인구간과 함께 준다(아직 다 찍지 않은 편의 take 차례)');
 for (const k of Object.keys(opt.쓰인구간)) if (!편들.some(p => p.pre === k)) die('--쓰인구간 ' + k + ': 그 편을 검사하지 않음');
}
const 설정 = JSON.parse(fs.readFileSync(opt.설정, 'utf8'));
for (const k of ['허용차_px', '근접_맞춤_px', '가운데_허용_px', '이름표_허용_px', '테두리_여유_px', '겹침_px', '고리_겹침_px', '판_치우침', '글자_최소_px', '헷갈리는_기호', '무리_예외'])
 if (설정[k] == null) die(`설정 ${opt.설정}에 「${k}」가 없음`);
const 이름 = opt.이름 ?? (편들.every(p => p.root === REAL) ? '지금판' : '옛판');
const OUT = slash(path.resolve(opt.출력 ?? path.join(WORK, '그림검사', 이름)));
fs.mkdirSync(OUT, {recursive: true});
for (const p of 편들) { p.tools = p.root + '/촬영도구/'; p.segs = p.tools + 'segs/'; if (!fs.existsSync(p.segs + p.pre + '-common.mjs')) die(`${p.pre}: ${p.segs}${p.pre}-common.mjs가 없음`); }
const ROOTS = [...new Set(편들.map(p => p.root))];

// ── 대역 끼우기: 구간 모듈이 부르는 공용 모듈(lab-common · <접두>-common)을 기록만 하는 대역으로 바꾼다. 옛 뿌리에서 못 찾는 바깥 파일(포털 촬영도구)은 지금 판 자리로 잇는다 ──
const REALMOD = {};   // 'lab:<ri>' | 'ep:<ri>:<pre>' → 진짜 모듈
registerHooks({
 resolve(spec, context, next) {
  const pu = context.parentURL;
  if (pu?.startsWith('file:')) {
   const from = slash(fileURLToPath(pu));
   const ri = ROOTS.findIndex(r => from.startsWith(r + '/촬영도구/segs/'));
   if (ri >= 0 && !/-common\.mjs$|-state\.mjs$/.test(from)) {
    if (spec === './lab-common.mjs') return {url: `grimcheck:lab:${ri}`, shortCircuit: true};
    const m = spec.match(/^\.\/(wb|wd|wo|wg)-common\.mjs$/);
    if (m) return {url: `grimcheck:ep:${ri}:${m[1]}`, shortCircuit: true};
   }
   try { return next(spec, context); } catch (e) {
    const rr = ROOTS.find(r => from.startsWith(r + '/'));
    if (rr && rr !== REAL && spec.startsWith('.')) return next(spec, {...context, parentURL: pathToFileURL(REAL + from.slice(rr.length)).href});
    throw e;
   }
  }
  return next(spec, context);
 },
 load(url, context, next) {
  if (!url.startsWith('grimcheck:')) return next(url, context);
  const key = url.slice('grimcheck:'.length), mod = REALMOD[key];
  if (!mod) throw Error('대역을 만들 진짜 모듈이 없음: ' + key);
  return {format: 'module', shortCircuit: true, source: Object.keys(mod).filter(k => k !== 'default').map(k => `export const ${k} = globalThis.__그림검사(${JSON.stringify(key)}, ${JSON.stringify(k)});`).join('\n')};
 },
});

// ── 기록 ──
const REC = {편: null, seg: null, cue: null, ev: [], errs: [], keyNext: null};
const err = m => REC.errs.push({편: REC.편, m});
const anyV = () => new Proxy(function () {}, {
 get: (_, k) => k === 'then' ? undefined : k === Symbol.toPrimitive ? () => 1 : k === Symbol.iterator ? function* () { yield anyV(); yield anyV(); yield anyV(); } : k === 'length' ? 3 : k === 'at' || k === 'map' || k === 'filter' || k === 'slice' ? () => anyV() : anyV(),
 apply: () => anyV(),
});
const isDef = v => !!v && typeof v === 'object' && !Array.isArray(v) && typeof v.id === 'string' && Array.isArray(v.board) && v.board.length === 4 && Array.isArray(v.items);
const keyOf = d => d.id + ' ' + JSON.stringify(d.board);
const where = () => ({편: REC.편, seg: REC.seg, cue: REC.cue});
function recPen(def, before = false) {
 if (!isDef(def)) { err(`${REC.seg} ${REC.cue}: 펜 그림 정의가 아닌 것을 pen()에 줌`); return anyV(); }
 const op = name => async (...a) => {
  const ids = ['ring', 'trace', 'point'].includes(name) ? [a[0]] : a.filter(x => typeof x === 'string');
  REC.ev.push({t: 'pen', ...where(), before, def, key: keyOf(def), op: name, ids, keep: ['ring', 'trace'].includes(name) ? !!a[1]?.keep : undefined});
 };
 return {draw: op('draw'), show: op('show'), ring: op('ring'), trace: op('trace'), unmark: op('unmark'), erase: op('erase'), point: op('point'), hide: op('hide')};
}
function recNote(lines, o, before = false) {
 const key = REC.keyNext; REC.keyNext = null;
 if (lines == null) { REC.ev.push({t: 'note', ...where(), before, lines: null}); return; }
 if (!Array.isArray(lines) || lines.some(s => typeof s !== 'string')) { err(`${REC.seg} ${REC.cue}: 글상자 줄이 글 목록이 아님(대역 값) — 기록하지 못함`); return; }
 REC.ev.push({t: 'note', ...where(), before, lines: [...lines], title: o?.title, at: o?.at, key});
}
function recEmph(target, o) {
 if (target && typeof target === 'object' && typeof target.pen === 'string') REC.ev.push({t: 'emph', ...where(), pen: target.pen, shape: o?.shape ?? 'band', phrase: o?.phrase});
}
const C = new Proxy({}, {get: (_, k) => k === 'then' ? undefined : k === 'pen' ? def => recPen(def) : k === 'note' ? async (l, o) => recNote(l, o) : k === 'emph' ? async (t, o) => recEmph(t, o) : anyV()});
const ctxOf = () => ({rehearsal: true, cueId: null, prev: null, out: OUT, audio: OUT, report: [], sleep: async () => {}, serial: async () => anyV(), p: anyV(), fs: anyV(), begin: async () => {}, waitFor: async () => {}, __cue: null,
 draw: {pen: def => recPen(def, true), note: async (l, o) => recNote(l, o, true), marks: [], log: [], left: () => [], end: async () => false, emph: async () => {}, reset: async () => {}},
 async say(id, fn) { REC.cue = id; this.cueId = id; if (fn) await fn(); }});
const runSay = async (ctx, id, fn) => { REC.cue = id; ctx.cueId = id; if (typeof fn === 'function') await fn(); };
// 단계표로만 찍는 구간(구간 모듈 파일이 없고 --단계표의 표에 그 구간이 있음): 표를 푸는 길은 그 뿌리의 단계실행.mjs 계획 · 정의풀기 한 곳이다. 푼 줄의 그림 단계 · 녹화 전 그림 · 글상자 ·
//   녹화 전 글상자 · 그림 칸 짚기를 대역 기록과 같은 꼴로 남긴다. 표의 「### 그림 · 글상자」 정의 주소는 표 이름을 정의로 풀 뿐 쓰임이 아니다(그리지 않으면 죽은 정의).
const 그림op = {'그림 그리기': 'draw', '그림 띄우기': 'show', '그림 고리': 'ring', '그림 덧긋기': 'trace', '그림 지우기': 'erase', '그림 걷기': 'hide'};   // 단계실행.mjs 그림일과 같은 차림
async function 표구간(p, name) {
 let P;
 try { P = await p.STEP.정의풀기(p.STEP.계획(p.table, name)); } catch (e) { err(`${name}.mjs: 단계표 ${path.basename(p.table.file)}의 구간을 풀지 못함 — ${String(e?.message ?? e).split('\n')[0]}`); return false; }
 const cueOf = new Map();
 for (const g of P.groups) for (const r of [...(g.before ?? []), ...g.rows]) cueOf.set(r, g.cue ?? '(큐 밖)');
 const noteKey = nm => { const m = /^([a-z]+)-common\.mjs#NOTE\.([\w$]+)$/.exec(p.table.notes[nm]?.ref?.v ?? ''); return m && m[1] === p.pre ? m[2] : null; };
 const pen = (def, op, ids, keep, before) => REC.ev.push({t: 'pen', ...where(), before, def, key: keyOf(def), op, ids, keep});
 const note = (nm, n, before) => { const d = P.notes[nm]; REC.ev.push({t: 'note', ...where(), before, lines: [...(n == null ? d.lines : d.lines.slice(0, n))], title: d.title ?? undefined, at: d.at ?? undefined, key: noteKey(nm)}); };
 REC.cue = '(녹화 전)';
 if (P.prePen) { const d = P.pens[P.prePen.pen]; pen(d, 'show', P.prePen.ids, undefined, true); if (P.prePen.ring) pen(d, 'ring', [P.prePen.ring], false, true); if (P.prePen.trace) pen(d, 'trace', [P.prePen.trace], false, true); }
 if (P.preNote) note(P.preNote, null, true);
 for (const r of P.s.rows) {
  REC.cue = cueOf.get(r) ?? '(큐 밖)';
  if (그림op[r.kind]) pen(P.pens[r.arg.pen], 그림op[r.kind], r.arg.ids, ['ring', 'trace'].includes(그림op[r.kind]) ? !!r.keep : undefined, false);
  else if (r.kind.startsWith('그림 ')) err(`${name}.mjs: 단계표 ${path.basename(p.table.file)}:${r.no} 그림검사가 모르는 그림 단계 「${r.kind}」 — 그림op 차림을 단계실행.mjs 그림일과 맞춘다`);
  else if (r.kind === '글상자') note(r.arg.note, r.arg.n, false);
  else if (r.kind === '글상자 걷기') REC.ev.push({t: 'note', ...where(), before: false, lines: null});
  else if (r.kind === '짚기' && r.arg.where === '그림 칸') REC.ev.push({t: 'emph', ...where(), pen: r.arg.id, shape: r.how.shape, phrase: r.how.phrase});
 }
 return true;
}
const tryAct = async (act, ctx) => { if (typeof act !== 'function') return; try { await act(C, ctx); } catch (e) { err(`${REC.seg} ${REC.cue}: 조작이 대역에서 멈춤 — ${String(e?.message ?? e).split('\n')[0]}`); } };

// 이름마다: 덮어쓴 대역(OVER) → 그대로 쓰는 것(값 · PURE) → 아무 일도 하지 않는 함수
const PURE = {
 lab: [],
 wb: [],
 wd: [],
 wo: ['guideDef', 'guideIn', 'guideHide', 'guideShow', 'guideRing', 'guideAdd', 'guideErase'],
 wg: ['P', 'PE', 'E', 'N', 'all', 'pause', 'note', 'noteOff', 'clr', 'emph'],
};
const OVER = {
 lab: () => ({labUi: async () => C, atPhrase: async () => {}, askAlong: async () => null, waitLines: async () => [], imageView: async () => {}}),
 wb: () => ({}),   // 새 06-1 · 06-2는 단계표로만 찍는다 — 구간 모듈이 없어 덮어쓸 것이 없다
 wd: () => ({}),
 wo: R => ({
  seg: (name, o, body) => async ctx => {
   const S = R.SEGS?.find(x => x.name === name); if (!S) throw Error('SEGS 표에 없는 구간: ' + name);
   REC.cue = '(녹화 전)';
   const G = o.guide === false ? {where: 'vs', items: [], ring: null, def: R.guideDef('vs'), g: C.pen(R.guideDef('vs')), shown: false, ctx}
    : await R.guideIn(C, ctx, S.page ? 'res' : 'vs', {items: o.items ?? [], ring: o.ring ?? null, trace: o.trace ?? null});
   if (o.note) { REC.keyNext = o.note; recNote(R.NOTE[o.note].lines, {title: R.NOTE[o.note].title, at: R.NOTE[o.note].at}, true); }
   await body(C, ctx, G);
   return {segment: 'wo-' + name};
  },
  say: async (ctx, id) => runSay(ctx, id, null),
  along: async (c, ctx, id) => runSay(ctx, id, null),
  always: (c, ctx, id, fn = null) => runSay(ctx, id, fn),
  waitSay: async (c, ctx, since, id, fn = null) => { await runSay(ctx, id, fn); return true; },
  waitFor: async (c, ctx, since, waits = []) => { for (const [id, fn] of waits) await runSay(ctx, id, fn ?? null); return {}; },
  note: (c, key, lines = null) => { REC.keyNext = key; return R.note(c, key, lines); },
  noteUp: (c, key, n) => { REC.keyNext = key; return R.noteUp(c, key, n); },
  noteIn: (ctx, key) => { REC.keyNext = key; return R.noteIn(ctx, key); },
  keepEnd: async () => {},
  // 랩 폴더의 파일에서 줄을 찾는 것은 진짜로 부른다(구간검사.mjs와 같다) — 대역 값(길이 3)으로는 구간이 「대본은 열세 줄」처럼 스스로 멈춘다
  linesHas: async (ctx, rel, pred) => { const r = await R.linesHas(ctx, rel, pred).catch(() => []); return r.length ? r : [1]; },
  dataRows: async rel => R.dataRows(rel).catch(() => ({head: 1, first: 2, last: 2})),
 }),
 wg: R => ({
  seg: spec => { const run = async ctx => {
   ctx.__wg = {pens: new Map(), since: 0, ran: 0, ans: null, asks: 0, waited: [], nosend: false, nocmd: false};
   REC.cue = '(녹화 전)';
   if (spec.guide !== undefined) { const g = recPen(R.GUIDE, true); await g.show('g1', 'g2', 'g3'); if (spec.guide) await g.ring(spec.guide); }
   if (spec.note) recNote(spec.note.lines, {title: spec.note.title, at: spec.note.at}, true);
   for (const q of spec.cues ?? []) {
    if (q.do) { await tryAct(q.do, ctx); continue; }
    if (q.hold || !q.id) continue;
    REC.cue = q.id; ctx.cueId = q.id;
    if (q.before) await tryAct(q.before, ctx);
    for (const [, act] of q.steps ?? []) await tryAct(act, ctx);
   }
   return {segment: spec.name};
  }; run.spec = spec; return run; },
  along: () => anyV(),
 }),
};
const OVERS = {};
globalThis.__그림검사 = (key, name) => {
 const [which, ri, pre] = key.split(':'), real = REALMOD[key][name];
 const ov = (OVERS[key] ??= (which === 'lab' ? OVER.lab() : OVER[pre](REALMOD[key])))[name];
 if (ov) return ov;
 if (typeof real !== 'function' || PURE[which === 'lab' ? 'lab' : pre].includes(name)) return real;
 return () => anyV();
};

// ── 편마다 진짜 모듈 · 큐 파일 · 구간 돌리기 ──
for (const [i, p] of 편들.entries()) {
 const ri = ROOTS.indexOf(p.root);
 p.lab = REALMOD['lab:' + ri] ??= await import(pathToFileURL(p.segs + 'lab-common.mjs').href);
 p.ep = REALMOD[`ep:${ri}:${p.pre}`] = await import(pathToFileURL(p.segs + p.pre + '-common.mjs').href);
 p.draw = await import(pathToFileURL(p.tools + 'draw.mjs').href);
 p.cfg = JSON.parse(fs.readFileSync(p.tools + 'config.json', 'utf8'));
 const cueName = p.lab.LABS?.[p.pre]?.cues; if (!cueName) die(`${p.pre}: lab-common.mjs LABS에 큐 파일 이름이 없음`);
 p.cueFile = p.root + '/' + cueName;
 // 새 편의 큐 파일은 대본을 쓴 뒤 생긴다 — 아직 없으면 단계표가 대본 전일 때만 받는다(구간 · 자리 큐는 아래에서 표가 정한다. 단계실행.mjs 큐파일과 같은 약속)
 if (!fs.existsSync(p.cueFile) && !opt.단계표[p.pre]) die(`${p.pre}: 큐 파일이 없음 — ${p.cueFile} (대본 전 편이면 --단계표 ${p.pre}=<단계표.md>를 준다)`);
 let cues = fs.existsSync(p.cueFile) ? JSON.parse(fs.readFileSync(p.cueFile, 'utf8')).cues : [];
 p.segList = [...new Set(cues.map(q => q.segment))];
 p.manual = []; p.ran = []; p.photo = [];
 // 사진으로 엮은 장면(takes.txt 「=<엮기 json>」 — 첫 랩의 데스크톱 장면, 촬영_웹VSCode)의 큐는 웹 VS Code 구간이 아니라 펜 그림 · 글상자가 없다 — 그 구간은 돌리지 않는다
 const photoCues = new Set();
 if (opt.쓰인구간[p.pre]) for (const raw of fs.readFileSync(opt.쓰인구간[p.pre], 'utf8').split(/\r?\n/)) {
  const l = raw.replace(/#.*/, '').trim(); if (!l.startsWith('=')) continue;
  const jf = path.resolve(path.dirname(opt.쓰인구간[p.pre]), l.slice(1)); if (!fs.existsSync(jf)) die(`--쓰인구간 ${p.pre}: 엮기 ${jf}가 없음`);
  for (const a of JSON.parse(fs.readFileSync(jf, 'utf8')).anchors ?? []) photoCues.add(a.cue);
 }
 const photoSegs = new Set(p.segList.filter(sg => cues.some(q => q.segment === sg) && cues.filter(q => q.segment === sg).every(q => photoCues.has(q.id))));
 REC.편 = p.pre;
 if (opt.단계표[p.pre]) {   // 표로만 찍는 구간은 그 뿌리의 단계실행.mjs가 표를 푼다(표 이름 → 정의 · 줄 차례)
  if (!fs.existsSync(p.tools + '단계실행.mjs')) die(`--단계표 ${p.pre}: ${p.tools}단계실행.mjs가 없음`);
  p.STEP = await import(pathToFileURL(p.tools + '단계실행.mjs').href);
  try { p.table = p.STEP.표읽기(opt.단계표[p.pre]); } catch (e) { die(`--단계표 ${p.pre}: ${e.message}`); }
  if (p.table.meta['랩']?.v !== p.pre) die(`--단계표 ${p.pre}: 표 머리 「- 랩:」이 ${p.table.meta['랩']?.v ?? '(없음)'} — 이 편(${p.pre})의 표가 아님`);
  if (!fs.existsSync(p.cueFile) && !p.STEP.대본전표(p.table)) die(`${p.pre}: 큐 파일이 없음 — ${p.cueFile} (단계표의 큐 칸이 차 있다 — 대본에서 큐만들기.py로 만든다)`);
  // 표의 구간이 모두 대본 전이면 큐 파일은 옛 판이다(대본을 쓴 뒤 큐만들기.py가 새로 만든다) — 구간 목록과 큐는 표가 정한다. 풀지 못한 구간은 표구간이 그 까닭을 낸다
  const names = [...p.table.segs.keys()], plans = new Map(names.map(n => { try { return [n, p.STEP.계획(p.table, n)]; } catch { return [n, null]; } }));
  if (names.length && names.every(n => plans.get(n)?.mode !== '대본 뒤')) {
   p.segList = names.map(n => n + '.mjs');
   cues = names.flatMap(n => (plans.get(n)?.groups ?? []).filter(g => g.cue).map(g => ({id: g.cue, segment: n + '.mjs'})));
  }
 }
 for (const seg of p.segList) {
  REC.seg = seg; REC.cue = null;
  if (!fs.existsSync(p.segs + seg)) {
   if (p.table?.segs.has(seg.replace(/\.mjs$/, ''))) { if (await 표구간(p, seg.replace(/\.mjs$/, ''))) p.ran.push(seg); continue; }
   if (photoSegs.has(seg)) { p.photo.push(seg); continue; }
   err(`${seg}: 큐 파일에 있는 구간 모듈 파일이 없음${p.table ? ' · 단계표 ' + path.basename(p.table.file) + '에도 그 구간이 없음' : ''}`); continue;
  }
  try {
   const m = await import(pathToFileURL(p.segs + seg).href + '?grimcheck=' + i);
   if (typeof m.MANUAL === 'string') { p.manual.push(seg); continue; }
   if (typeof m.default !== 'function') throw Error('export default가 구간 함수가 아님');
   await m.default(ctxOf()); p.ran.push(seg);
  } catch (e) { err(`${seg} ${REC.cue ?? ''}: 구간 모듈이 대역에서 멈춤 — ${String(e?.message ?? e).split('\n')[0]}`); }
 }
 p.stale = fs.readdirSync(p.segs).filter(f => new RegExp('^' + p.pre + '-\\d').test(f) && !p.segList.includes(f));
 p.video = null; p.unvideo = []; p.cueSeg = new Map(cues.map(q => [q.id, q.segment]));
 if (opt.쓰인구간[p.pre]) {   // take 차례 → 영상에 들어간 큐
  const realCfg = JSON.parse(fs.readFileSync(REAL + '/촬영도구/config.json', 'utf8')), work = path.resolve(REAL + '/촬영도구', realCfg.work);
  p.video = new Set();
  for (const raw of fs.readFileSync(opt.쓰인구간[p.pre], 'utf8').split(/\r?\n/)) {
   const l = raw.replace(/#.*/, '').trim(); if (!l || l.startsWith('=')) continue;
   const [take, cutS] = l.split(':').map(x => x.trim()), cut = cutS ? Number(cutS) : Infinity, tf = path.join(work, take, 'timing.json');
   if (!fs.existsSync(tf)) die(`--쓰인구간 ${p.pre}: take ${take}의 ${tf}가 없음`);
   const t = JSON.parse(fs.readFileSync(tf, 'utf8'));
   const got = [...(t.actions ?? []).map(a => [a.id, a.time]), ...[...(t.drawings ?? []), ...(t.highlights ?? [])].map(a => [a.cue, a.time ?? a.start])].filter(([id, tm]) => typeof id === 'string' && !(tm >= cut));
   if (!got.length) die(`--쓰인구간 ${p.pre}: ${tf}의 조작 기록(actions · drawings · highlights)에 큐 id가 없음`);
   for (const [id] of got) p.video.add(id);
  }
  p.unvideo = p.ran.filter(sg => !cues.some(q => q.segment === sg && p.video.has(q.id)));
 }
}

// ── 정의 모으기 ──
for (const p of 편들) {
 p.defs = new Map();   // key → {name, def, names}
 const add = (name, d) => { if (!isDef(d)) return; const k = keyOf(d); if (p.defs.has(k)) p.defs.get(k).names.push(name); else p.defs.set(k, {name, def: d, names: [name]}); };
 for (const [n, v] of Object.entries(p.ep)) add(n, v);
 for (const [fn, argsList] of Object.entries(설정.정의_함수?.[p.pre] ?? {})) if (typeof p.ep[fn] === 'function') for (const args of argsList) {
  try { add(`${fn}(${args.map(a => JSON.stringify(a)).join(', ')})`, p.ep[fn](...args)); } catch (e) { REC.errs.push({편: p.pre, m: `정의 함수 ${fn}을 부르지 못함 — ${e.message}`}); }
 }
 for (const e of REC.ev) if (e.편 === p.pre && e.t === 'pen' && !p.defs.has(e.key)) add('(구간 안 정의) ' + e.def.id, e.def);
 p.ev = REC.ev.filter(e => e.편 === p.pre && !p.unvideo.includes(e.seg) && (!p.video || !p.cueSeg.has(e.cue) || p.video.has(e.cue)));   // 녹화 뒤: 영상에 들어간 큐의 부름만
 // 쓰임: 정의마다 부른 칸
 p.use = new Map();
 for (const e of p.ev) {
  if (e.t !== 'pen') continue;
  const u = p.use.get(e.key) ?? p.use.set(e.key, {ids: new Set(), drawn: new Set(), rings: new Set(), segs: new Set()}).get(e.key);
  const all = (e.op === 'draw' || e.op === 'show') && !e.ids.length ? e.def.items.map(i => i.id) : e.ids;
  for (const id of all) u.ids.add(id);
  if (e.op === 'draw' || e.op === 'show') for (const id of all) u.drawn.add(id);
  if (e.op === 'ring') u.rings.add(e.ids[0]);
  u.segs.add(e.seg);
 }
 for (const e of p.ev) if (e.t === 'emph') for (const [k, u] of p.use) if (p.defs.get(k)?.def.items.some(i => i.id === e.pen) && u.drawn.size) u.ids.add(e.pen);
 // 글상자: 구간이 띄운 것(서로 다른 자리 · 글마다 하나 — 줄을 늘려 가며 켠 것은 가장 긴 것)
 const notes = new Map();
 const exportArrays = Object.entries(p.ep).filter(([, v]) => Array.isArray(v) && v.length && v.every(s => typeof s === 'string'));
 for (const e of p.ev) {
  if (e.t !== 'note' || !e.lines) continue;
  const arr = exportArrays.find(([, v]) => v.includes(e.lines[0])) ?? exportArrays.find(([, v]) => v.some(s => e.lines[0].startsWith(s)));
  const nm = e.key ? 'NOTE.' + e.key : arr ? arr[0] : '「' + e.lines[0] + '」';
  const id = nm + ' @' + JSON.stringify(e.at ?? 'tr');
  const old = notes.get(id);
  if (!old || e.lines.length > old.lines.length) notes.set(id, {id, name: nm, key: e.key, lines: e.lines, title: e.title, at: e.at, segs: new Set([...(old?.segs ?? []), e.seg])});
  else old.segs.add(e.seg);
 }
 p.notes = [...notes.values()];
 p.errs = REC.errs.filter(e => e.편 === p.pre).map(e => e.m);
}

// ── 재기: 녹화와 같은 화면 값의 헤드리스 Chromium ──
const env = await import(pathToFileURL(REAL + '/../포털/촬영도구/env.mjs').href);
const V = 편들[0].cfg.viewport;
const browser = await env.playwright().chromium.launch({args: [`--force-device-scale-factor=${V.deviceScaleFactor}`, '--hide-scrollbars', '--font-render-hinting=none']});
const page = await browser.newPage({viewport: {width: V.width, height: V.height}, deviceScaleFactor: V.deviceScaleFactor});
await (await page.context().newCDPSession(page)).send('Emulation.setDeviceMetricsOverride', {width: V.width, height: V.height, deviceScaleFactor: V.deviceScaleFactor, mobile: false});
await page.setContent('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;background:#8a8f98"><div id="bg" style="position:fixed;inset:0"></div></body></html>');
const inner = await page.evaluate(() => [innerWidth, innerHeight]);
const K = inner[0] / 1920;
await page.evaluate(k => { document.getElementById('bg').style.background = `repeating-linear-gradient(0deg, transparent 0 ${100 * k - 1}px, rgba(255,255,255,.12) ${100 * k - 1}px ${100 * k}px), repeating-linear-gradient(90deg, transparent 0 ${100 * k - 1}px, rgba(255,255,255,.12) ${100 * k - 1}px ${100 * k}px)`; }, K);

// 펜 그림 하나를 다 그린 뒤 칸마다 잰다(프레임 px). 글은 글자마다 재어 줄로 나눈다.
const measureFig = fig => {
 const sc = 1920 / innerWidth, R = r => [r.left * sc, r.top * sc, r.right * sc, r.bottom * sc].map(v => Math.round(v * 10) / 10);
 const f = document.querySelector(`[data-fig="${CSS.escape(fig)}"]`); if (!f) return null;
 const linesOf = sp => {
  const node = sp?.firstChild; if (!node || !node.data) return [];
  const t = node.data, rg = document.createRange(), ls = [];
  for (let i = 0; i < t.length; i++) {
   if (t[i] === '\n') continue;
   rg.setStart(node, i); rg.setEnd(node, i + 1);
   const r = [...rg.getClientRects()].find(q => q.height > 0); if (!r) continue;
   let l = ls.find(l => Math.abs((l.top + l.bottom) / 2 - (r.top + r.bottom) / 2) < r.height / 2);
   if (!l) { l = {top: r.top, bottom: r.bottom, left: r.left, right: r.right, s: ''}; ls.push(l); }
   l.s += t[i]; if (r.width > 0) { l.left = Math.min(l.left, r.left); l.right = Math.max(l.right, r.right); } l.top = Math.min(l.top, r.top); l.bottom = Math.max(l.bottom, r.bottom);
  }
  return ls.sort((a, b) => a.top - b.top).map(l => ({s: l.s, box: R(l)}));
 };
 const out = {board: R(f.querySelector(':scope > div').getBoundingClientRect()), items: {}};
 for (const e of f.querySelectorAll('[data-pen]')) out.items[e.dataset.pen] = {el: R(e.getBoundingClientRect()), lines: linesOf(e.querySelector('.pen-text'))};
 for (const g of f.querySelectorAll('[data-stroke]')) (out.items[g.dataset.stroke] ??= {}).stroke = R(g.getBoundingClientRect());
 return out;
};
const ringBox = id => { const sc = 1920 / innerWidth, g = document.querySelector(`[data-penmark="${CSS.escape(id)}"]`); if (!g) return null; const r = g.getBoundingClientRect(); return [r.left * sc, r.top * sc, r.right * sc, r.bottom * sc].map(v => Math.round(v * 10) / 10); };
const noteBox = () => { const sc = 1920 / innerWidth, n = document.querySelector('[data-note]'); if (!n) return null; const r = n.getBoundingClientRect(); return [r.left * sc, r.top * sc, r.right * sc, r.bottom * sc].map(v => Math.round(v * 10) / 10); };
const fontsReady = () => page.evaluate(() => document.fonts.ready.then(() => 0));
async function drawDef(p, def) {   // 정의 전부를 그린다(칸 하나씩 — 멈춘 칸은 건너뛰고 적는다)
 const S = p.draw.STYLE, errs = [];
 await page.evaluate(p.draw.drawInPage, {op: 'reset'});
 await page.evaluate(() => { for (const a of document.getAnimations()) a.cancel(); });
 for (const it of def.items) {
  const r = await page.evaluate(p.draw.drawInPage, {op: 'pen', fig: def.id, board: def.board, items: def.items, ids: [it.id], animate: false, style: S});
  if (r?.error) errs.push({id: it.id, error: r.error});
 }
 await fontsReady();
 await page.evaluate(() => { for (const a of document.getAnimations()) a.finish(); });
 return errs;
}
for (const p of 편들) {
 p.meas = new Map();
 for (const [k, d] of p.defs) {
  const errs = await drawDef(p, d.def);
  const m = await page.evaluate(measureFig, d.def.id);
  const rings = {};
  for (const id of p.use.get(k)?.rings ?? []) {
   const r = await page.evaluate(p.draw.drawInPage, {op: 'pen-mark', fig: d.def.id, kind: 'ring', id, keep: false, pad: d.def.ringPad, style: p.draw.STYLE});
   if (r?.error) errs.push({id, error: '고리 — ' + r.error}); else rings[id] = await page.evaluate(ringBox, id);
   await page.evaluate(p.draw.drawInPage, {op: 'pen-erase', fig: d.def.id, marks: true, style: p.draw.STYLE});
  }
  p.meas.set(k, {...(m ?? {board: null, items: {}}), errs, rings});
 }
 for (const n of p.notes) {
  await page.evaluate(p.draw.drawInPage, {op: 'reset'});
  const r = await page.evaluate(p.draw.drawInPage, {op: 'note', lines: n.lines, title: n.title, at: n.at, style: p.draw.STYLE});
  await fontsReady();
  n.error = r?.error ?? null; n.box = r?.error ? null : await page.evaluate(noteBox);
 }
}

// ── 결과 ──
const 결과 = [];
const 넘김 = [];
const R1 = v => Math.round(v * 10) / 10;
const WHOLE = ['죽은 정의', '죽은 칸', '죽은 글상자', '안 쓰는 구간 파일'];   // 편이 다 있어야 판정되는 갈래 — --부분(아직 다 찍지 않은 편)이면 내지 않는다
const add = (p, 등급, 갈래, 정의, 말, extra = {}) => { if (!(opt.부분 && WHOLE.includes(갈래))) 결과.push({편: p ? p.pre : '편 사이', 등급, 갈래, 정의, 말, ...extra}); };
const w = b => b[2] - b[0], h = b => b[3] - b[1], cx = b => (b[0] + b[2]) / 2, cy = b => (b[1] + b[3]) / 2;
const inter = (a, b) => [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])];
const ov = (a, b) => { const i = inter(a, b); return [Math.max(0, i[2] - i[0]), Math.max(0, i[3] - i[1])]; };
const union = bs => bs.length ? [Math.min(...bs.map(b => b[0])), Math.min(...bs.map(b => b[1])), Math.max(...bs.map(b => b[2])), Math.max(...bs.map(b => b[3]))] : null;
const at4 = it => [it.at[0], it.at[1], it.at[0] + it.at[2], it.at[1] + it.at[3]];
const fontPx = (p, it) => R1(p.draw.STYLE.penText * (it.size || 1));
const PY = process.env.PYTHON || (process.platform === 'win32' ? path.join(REPO, '.venv314/Scripts/python.exe') : 'python3');
function 무리(것들, 허용차, 볼것, 근접 = 설정.근접_맞춤_px) {   // 무리검사.py — 근접: 줄 맞춤에서 이만큼 안의 어긋남만(자리 견주기는 크게)
 if (!것들.length) return [];
 const out = execFileSync(PY, [path.join(REPO, 'workspace/강의제작/제작도구/기존제작/tools/video/무리검사.py'), '--json'], {input: Buffer.from(JSON.stringify({것들, 허용차, 근접, 볼것}), 'utf8'), env: {...process.env, PYTHONUTF8: '1'}, maxBuffer: 64 << 20});
 return JSON.parse(out.toString('utf8'));
}
const 예외 = (p, 정의, ids) => 설정.무리_예외.find(x => x.편 === p.pre && x.정의 === 정의 && ids.every(i => x.칸.includes(i)));   // 그 칸을 무리에서 뺀다
const clusters = (items, f, slack) => {   // f(item) 값으로 slack 안에 이어지는 무리
 const s = [...items].sort((a, b) => f(a) - f(b)), out = [];
 for (const it of s) { const g = out.at(-1); if (g && f(it) - f(g.at(-1)) <= slack) g.push(it); else out.push([it]); }
 return out.filter(g => g.length > 1);
};

// 1) 무리(한 정의 안): 줄 · 열 · 같은 글 · group / 글(text)의 줄 · 열은 글자 크기만
const 무리입력 = {all: [], rowHW: [], colW: [], size: [], align: []};
const 무리자리 = new Map();   // 무리 이름 → {p, name, kind}
for (const p of 편들) for (const [k, d] of p.defs) {
 if (!p.use.has(k)) continue;   // 죽은 정의는 「죽은 정의」 하나로만 낸다
 const boxes = d.def.items.filter(i => i.kind === 'box'), texts = d.def.items.filter(i => i.kind === 'text');
 const sl = 설정.근접_맞춤_px;
 const fillKey = i => i.fill ?? '';
 const rows = [], cols = [];
 for (const fk of new Set(boxes.map(fillKey))) {
  const bs = boxes.filter(i => fillKey(i) === fk);
  rows.push(...clusters(bs, i => i.at[1], sl)); cols.push(...clusters(bs, i => i.at[0], sl));
 }
 const colOf = new Map(); cols.forEach((g, n) => g.forEach(i => colOf.set(i.id, n)));
 const rowOf = new Map(); rows.forEach((g, n) => g.forEach(i => rowOf.set(i.id, n)));
 const grid = g => new Set(g.map(i => colOf.get(i.id)).filter(x => x != null)).size >= 2 && g.every(i => colOf.has(i.id));
 const gridC = g => new Set(g.map(i => rowOf.get(i.id)).filter(x => x != null)).size >= 2 && g.every(i => rowOf.has(i.id));
 const put = (buckets, 무리이름, its, kind) => {
  const ex = its.filter(i => 예외(p, d.name, [i.id]));   // 설정 무리_예외의 칸은 무리에서 빼고(넘긴 것으로 적는다) 나머지로 견준다
  for (const i of ex) 넘김.push(`${p.pre} ${d.name} ${무리이름}: ${i.id}를 빼고 견줌 — ${예외(p, d.name, [i.id]).까닭}`);
  its = its.filter(i => !ex.includes(i) && p.use.get(k).ids.has(i.id)); if (its.length < 2) return;   // 죽은 칸은 「죽은 칸」으로만 낸다
  const g = `${p.pre} ${d.name} · ${무리이름}`;
  무리자리.set(g, {p, name: d.name, kind});
  for (const b of buckets) for (const i of its) 무리입력[b].push({이름: i.id, 무리: g, 상자: i.kind === 'box' ? at4(i) : (p.meas.get(k).items[i.id]?.el ?? [i.at[0], i.at[1], i.at[0], i.at[1]]), 굵기: fontPx(p, i)});
 };
 // 줄 · 열은 근접_맞춤_px 안에서 묶으므로, 조금 어긋난 칸은 같은 무리에 들어와 줄 맞춤으로 걸린다
 rows.forEach(g => put([grid(g) ? 'rowHW' : 'all', 'align'], `줄 y${g[0].at[1]}`, g, grid(g) ? '표의 줄' : '줄'));
 cols.forEach(g => put([gridC(g) ? 'colW' : 'all', 'align'], `열 x${g[0].at[0]}`, g, gridC(g) ? '표의 열' : '열'));
 const byText = new Map(); for (const i of boxes) if (i.text) (byText.get(i.text) ?? byText.set(i.text, []).get(i.text)).push(i);
 for (const [t, g] of byText) if (g.length > 1) put(['all'], `같은 글 「${t.replace(/\n/g, ' ')}」`, g, '같은 글');
 const byGroup = new Map(); for (const i of d.def.items) if (i.group != null) (byGroup.get(i.group) ?? byGroup.set(i.group, []).get(i.group)).push(i);
 for (const [t, g] of byGroup) if (g.length > 1) put(['all', 'align'], `group ${t}`, g, 'group');
 for (const g of [...clusters(texts, i => i.at[1], 2), ...clusters(texts, i => i.at[0], 2)]) put(['size'], `글 ${g.map(i => i.id).join(' · ')}`, g, '글 무리');
}
const 무리결과 = [
 ...무리(무리입력.all, 설정.허용차_px, ['폭', '높이', '굵기']),
 ...무리(무리입력.rowHW, 설정.허용차_px, ['높이']),   // 표의 줄: 폭 · 글자 크기는 열이 정한다
 ...무리(무리입력.colW, 설정.허용차_px, ['폭', '굵기']),
 ...무리(무리입력.size, 설정.허용차_px, ['굵기']),
 ...무리(무리입력.align, 설정.허용차_px, ['줄 맞춤']),
];
{
 const by = new Map();
 for (const r of 무리결과) { const k = r.무리; (by.get(k) ?? by.set(k, []).get(k)).push(r); }
 for (const [g, rs] of by) {
  const z = 무리자리.get(g), p = z.p, d = [...p.defs.values()].find(x => x.name === z.name);
  const 갈래 = rs.every(r => r.무엇 === '굵기') ? '무리 글자 크기' : rs.every(r => r.무엇 === '줄 맞춤') ? '무리 줄 맞춤' : '무리 크기';
  const 말 = rs.map(r => `${r.이름} ${r.무엇}${r.선 ? '(' + r.선 + ')' : ''} ${r.얼마나 > 0 ? '+' : ''}${r.얼마나}px(${r.기준 == null ? '대부분 없음 — 무리 가운데값과의 차' : '기준 ' + r.기준}${r.무엇 === '굵기' ? ' — 글자 px' : ''})`).join(' · ');
  const ids = [...new Set(rs.map(r => r.이름))];
  add(p, '어긋남', 갈래, z.name, `${g.slice(p.pre.length + 1)}(${z.kind}): ${말}`, {칸: ids, 자리: ids.map(id => { const it = d.def.items.find(i => i.id === id); return it.kind === 'box' ? at4(it) : p.meas.get(keyOf(d.def)).items[id]?.el; }).filter(Boolean)});
 }
}

// 2) 칸 · 글 하나하나
for (const p of 편들) for (const [k, d] of p.defs) {
 const m = p.meas.get(k), S = p.draw.STYLE, used = p.use.get(k), dead = !used;
 for (const e of m.errs) add(p, '어긋남', '그리지 못함', d.name, `${e.id}: draw.mjs가 멈춤 — ${e.error}`, {칸: [e.id]});
 if (dead) continue;   // 죽은 정의는 「죽은 정의」 하나로만 낸다
 const boxes = d.def.items.filter(i => i.kind === 'box' && used.ids.has(i.id));
 for (const it of d.def.items) {
  const mi = m.items[it.id]; if (!mi || !used.ids.has(it.id)) continue;   // 죽은 칸은 「죽은 칸」으로만 낸다
  const txt = it.text ?? '';
  // 글자 크기
  if ((it.kind === 'box' && txt) || it.kind === 'text') {
   const fp = fontPx(p, it);
   if (fp < 설정.글자_최소_px) add(p, '어긋남', '글자 너무 작음', d.name, `${it.id} 「${txt.replace(/\n/g, ' ')}」 글 ${fp}px(size ${it.size}) < ${설정.글자_최소_px}px — 720p에서 ${R1(fp * 2 / 3)}px`, {칸: [it.id], 자리: [it.kind === 'box' ? at4(it) : mi.el]});
  }
  // 헷갈리는 기호
  for (const [s, why] of Object.entries(설정.헷갈리는_기호)) if (txt.includes(s)) add(p, '어긋남', '헷갈리는 기호', d.name, `${it.id} 「${txt.replace(/\n/g, ' ')}」에 「${s}」 — ${why}`, {칸: [it.id], 자리: [it.kind === 'box' ? at4(it) : mi.el]});
  // 줄 끝 · 줄 머리 가운뎃점
  for (const l of mi.lines ?? []) { const s = l.s.trim(); if (s.length > 1 && (s.endsWith('·') || s.startsWith('·'))) add(p, '어긋남', '줄 끝 가운뎃점', d.name, `${it.id}의 줄 「${s}」이 가운뎃점으로 ${s.endsWith('·') ? '끝남' : '시작함'} — 덜 쓴 글처럼 보인다`, {칸: [it.id], 자리: [l.box]}); }
  if (it.kind === 'box' && txt && mi.lines?.length) {
   const want = txt.split('\n').length, got = mi.lines.length;
   if (got > want) add(p, '어긋남', '뜻밖 줄바꿈', d.name, `${it.id} 칸 ${it.at[2]}×${it.at[3]}에서 「${txt.replace(/\n/g, '⏎')}」이 ${want}줄이 아니라 ${got}줄(${mi.lines.map(l => '「' + l.s.trim() + '」').join(' / ')}) — 칸 안 폭 ${it.at[2] - 24}px`, {칸: [it.id], 자리: [at4(it)]});
   const tb = union(mi.lines.map(l => l.box)), b = at4(it), half = S.penLine / 2, room = 설정.테두리_여유_px;
   const gaps = {왼: tb[0] - (b[0] + half), 오른: (b[2] - half) - tb[2], 위: tb[1] - (b[1] + half), 아래: (b[3] - half) - tb[3]};
   const bad = Object.entries(gaps).filter(([, v]) => v < room);
   if (bad.length) add(p, '어긋남', '칸 글 넘침', d.name, `${it.id} 「${txt.replace(/\n/g, '⏎')}」이 칸 테두리에 ${bad.map(([s, v]) => `${s} ${v < 0 ? R1(-v) + 'px 넘침' : R1(v) + 'px만 띔'}`).join(' · ')}(글 ${R1(w(tb))}×${R1(h(tb))} · 칸 ${it.at[2]}×${it.at[3]})`, {칸: [it.id], 자리: [b]});
   const dx = cx(tb) - cx(b), dy = cy(tb) - cy(b);
   if (Math.abs(dx) > 설정.가운데_허용_px || Math.abs(dy) > 설정.가운데_허용_px) add(p, '어긋남', '칸 글이 가운데가 아님', d.name, `${it.id} 글 가운데가 칸 가운데에서 가로 ${R1(dx)} · 세로 ${R1(dy)}px`, {칸: [it.id], 자리: [b]});
  }
  if (it.kind === 'text' && mi.el) {
   const t = mi.el, ta = w(t) * h(t);
   const hits = boxes.map(b => ({b, o: ov(t, at4(b))})).filter(x => x.o[0] * x.o[1] > 0);
   const inside = hits.filter(x => x.o[0] * x.o[1] >= 0.9 * ta), partial = hits.filter(x => x.o[0] * x.o[1] < 0.9 * ta && x.o[0] * x.o[1] > 0.02 * ta);
   for (const {b} of inside) {
    const bb = at4(b);
    if (b.text) add(p, '어긋남', '글이 칸 글과 겹침', d.name, `${it.id} 「${it.text}」이 글이 있는 칸 ${b.id} 안에 놓임`, {칸: [it.id, b.id], 자리: [t]});
    else { const dx = cx(t) - cx(bb), dy = cy(t) - cy(bb); if (Math.abs(dx) > 설정.가운데_허용_px || Math.abs(dy) > 설정.가운데_허용_px) add(p, '어긋남', '따로 붙인 글 치우침', d.name, `${it.id} 「${it.text}」(칸 ${b.id} 안에 따로 붙인 글)의 가운데가 칸 가운데에서 가로 ${R1(dx)} · 세로 ${R1(dy)}px — 칸 ${b.at[2]}×${b.at[3]}, 글 ${R1(w(t))}px`, {칸: [it.id, b.id], 자리: [bb, t]}); }
    const g = Math.min(t[0] - bb[0], bb[2] - t[2], t[1] - bb[1], bb[3] - t[3]) - S.penLine / 2;
    if (g < 설정.테두리_여유_px) add(p, '어긋남', '글이 칸 테두리에 걸침', d.name, `${it.id} 「${it.text}」이 칸 ${b.id} 테두리에서 ${R1(g)}px`, {칸: [it.id, b.id], 자리: [t]});
   }
   for (const {b, o} of partial) add(p, '어긋남', '글이 칸 테두리에 걸침', d.name, `${it.id} 「${it.text}」이 칸 ${b.id} 테두리에 걸침(겹친 곳 ${R1(o[0])}×${R1(o[1])}px)`, {칸: [it.id, b.id], 자리: [t]});
   if (!hits.length) {   // 한 칸의 위 · 아래(가로 가운데) 또는 옆(세로 가운데)에 붙은 이름표
    // 화살표 이름표(굽은 화살표 옆 「막히면 고친다」처럼 획에 30px 안으로 붙은 글)는 칸 이름표가 아니다. 칸 이름표 = 글 폭의 8할 넘게 한 칸의 폭 안에 든 글
    const arrowLabel = d.def.items.some(a => a.kind === 'arrow' && m.items[a.id]?.stroke && ov(t, [m.items[a.id].stroke[0] - 30, m.items[a.id].stroke[1] - 30, m.items[a.id].stroke[2] + 30, m.items[a.id].stroke[3] + 30]).every(v => v > 0));
    const above = arrowLabel ? [] : boxes.filter(b => { const bb = at4(b), gx = ov(t, bb)[0]; const gy = t[1] >= bb[3] ? t[1] - bb[3] : bb[1] >= t[3] ? bb[1] - t[3] : -1; return gx >= 0.8 * w(t) && gy >= 0 && gy <= 80; });
    const side = arrowLabel ? [] : boxes.filter(b => { const bb = at4(b), gy = ov(t, bb)[1]; const gx = t[0] >= bb[2] ? t[0] - bb[2] : bb[0] >= t[2] ? bb[0] - t[2] : -1; return gy >= 0.5 * h(t) && gx >= 0 && gx <= 160; });
    if (above.length === 1) { const bb = at4(above[0]), dx = cx(t) - cx(bb); if (Math.abs(dx) > 설정.이름표_허용_px) add(p, '볼 곳', '이름표 맞춤', d.name, `${it.id} 「${it.text.replace(/\n/g, ' ')}」(칸 ${above[0].id}의 ${t[1] >= bb[3] ? '아래' : '위'})의 가운데가 칸 가운데에서 가로 ${R1(dx)}px`, {칸: [it.id, above[0].id], 자리: [t]}); }
    else if (side.length === 1) { const bb = at4(side[0]), dy = cy(t) - cy(bb); if (Math.abs(dy) > 설정.이름표_허용_px) add(p, '볼 곳', '이름표 맞춤', d.name, `${it.id} 「${it.text.replace(/\n/g, ' ')}」(칸 ${side[0].id}의 옆)의 세로 가운데가 칸 가운데에서 ${R1(dy)}px`, {칸: [it.id, side[0].id], 자리: [t]}); }
   }
  }
  if (it.kind === 'arrow' && (it.route === 'under' || it.route === 'over')) {
   const drop = it.drop ?? 70; if (drop < 26) add(p, '어긋남', '굽은 화살표 얕음', d.name, `${it.id} drop ${drop} < 26(칸에서 띄움 8 + 모서리 18) — 머리(16)가 가로줄 ${it.route === 'under' ? '아래' : '위'}로 늘어진다`, {칸: [it.id], 자리: [m.items[it.id]?.stroke].filter(Boolean)});
  }
 }
 // 판: 쓰이는 칸(죽은 정의면 전부) · 고리를 합친 둘레와 맞선 여백
 const live = d.def.items.filter(i => dead || used.drawn.has(i.id));
 const parts = live.map(i => { const mi = m.items[i.id]; if (!mi) return null; if (i.kind === 'box') { const b = at4(i); return [b[0] - S.penLine / 2, b[1] - S.penLine / 2, b[2] + S.penLine / 2, b[3] + S.penLine / 2]; } if (i.kind === 'arrow') return mi.stroke ? [mi.stroke[0] - 2, mi.stroke[1] - 2, mi.stroke[2] + 2, mi.stroke[3] + 2] : null; return mi.el; }).filter(Boolean);
 const ringParts = Object.values(m.rings).filter(Boolean).map(r => [r[0] - S.line / 2, r[1] - S.line / 2, r[2] + S.line / 2, r[3] + S.line / 2]);
 const cb = union([...parts, ...ringParts]), B = [d.def.board[0], d.def.board[1], d.def.board[0] + d.def.board[2], d.def.board[1] + d.def.board[3]];
 if (cb) {
  const mg = {왼: cb[0] - B[0], 오른: B[2] - cb[2], 위: cb[1] - B[1], 아래: B[3] - cb[3]};
  const out = Object.entries(mg).filter(([, v]) => v < -1);   // 1px 안은 고리의 손 떨림(wob)이라 붙음으로 본다
  if (out.length) add(p, '어긋남', '판 밖으로 나감', d.name, `그림(${ringParts.length ? '고리 포함' : '칸 · 글'})이 판 ${out.map(([s, v]) => `${s} ${R1(-v)}px`).join(' · ')} 밖으로 나감 — 판 [${d.def.board.join(', ')}]`, {자리: [B]});
  const tight = Object.entries(mg).filter(([, v]) => v >= -1 && v < 설정.판_치우침.붙음_px);
  if (tight.length) add(p, '볼 곳', '판 끝에 붙음', d.name, `그림이 판 ${tight.map(([s, v]) => `${s} 끝에서 ${R1(v)}px`).join(' · ')}`, {자리: [B]});
  for (const [a, b] of [['왼', '오른'], ['위', '아래']]) {
   const x = Math.max(mg[a], 0), y = Math.max(mg[b], 0), big = Math.max(x, y), small = Math.max(Math.min(x, y), 10);
   if (big - Math.min(x, y) > 설정.판_치우침.차_px && big > 설정.판_치우침.배 * small) add(p, '볼 곳', '판 빈자리', d.name, `판 안 그림이 한쪽으로 치우침 — 여백 ${a} ${R1(mg[a])} · ${b} ${R1(mg[b])}px(판 [${d.def.board.join(', ')}], 그림 둘레 x ${R1(cb[0])}~${R1(cb[2])} · y ${R1(cb[1])}~${R1(cb[3])}${dead ? ', 죽은 정의라 칸 전부' : ''})`, {자리: [B, cb]});
  }
 }
 // 고리가 옆 칸을 가로지름
 for (const [id, r] of Object.entries(m.rings)) {
  if (!r) continue;
  const rr = [r[0] - S.line / 2, r[1] - S.line / 2, r[2] + S.line / 2, r[3] + S.line / 2];
  for (const b of boxes) { if (b.id === id || !(dead || used.drawn.has(b.id))) continue; const o = ov(rr, at4(b)); if (o[0] > 설정.고리_겹침_px && o[1] > 설정.고리_겹침_px) add(p, '어긋남', '고리가 옆 칸을 가로지름', d.name, `${id}에 친 고리(여백 ${d.def.ringPad ?? S.ringPad})가 옆 칸 ${b.id}에 ${R1(o[0])}×${R1(o[1])}px 들어감`, {칸: [id, b.id], 자리: [rr]}); }
 }
}

// 3) 글상자: 글 · 자리 · 머리 줄
const 글상자자리 = [];
for (const p of 편들) {
 for (const n of p.notes) {
  if (n.error) { add(p, '어긋남', '그리지 못함', '글상자', `${n.name}: draw.mjs가 멈춤 — ${n.error}`); continue; }
  for (const [s, why] of Object.entries(설정.헷갈리는_기호)) for (const l of [n.title ?? '', ...n.lines]) if (l.includes(s)) add(p, '어긋남', '헷갈리는 기호', '글상자', `${n.name} 줄 「${l}」에 「${s}」 — ${why}`, {자리: [n.box], 글상자: n.name});
  글상자자리.push({이름: `${p.pre} ${n.name} @${JSON.stringify(n.at ?? 'tr')}`, 무리: `${p.pre} 글상자 왼쪽 위`, 상자: [n.box[0], n.box[1], n.box[0], n.box[1]], p, n});
 }
 const t = p.notes.filter(n => !n.error), withT = t.filter(n => n.title), noT = t.filter(n => !n.title);
 if (withT.length && noT.length && withT.length !== noT.length) { const few = withT.length < noT.length ? withT : noT; for (const n of few) add(p, '볼 곳', '글상자 머리 줄', '글상자', `${n.name}: 머리 줄이 ${n.title ? '있음' : '없음'} — 이 편 글상자는 ${withT.length < noT.length ? '없는' : '있는'} 것이 대부분(있음 ${withT.length} · 없음 ${noT.length})`, {자리: [n.box], 글상자: n.name}); }
}
{
 const rs = 무리(글상자자리.map(({이름, 무리, 상자}) => ({이름, 무리, 상자})), 설정.허용차_px, ['줄 맞춤'], 1e6);   // 글상자는 자리가 크게 달라도 낸다
 for (const r of rs) { const x = 글상자자리.find(z => z.이름 === r.이름); add(x.p, '볼 곳', '글상자 자리', '글상자', `${x.n.name}(구간 ${[...x.n.segs].join(' · ')}) 왼쪽 위 [${R1(x.n.box[0])}, ${R1(x.n.box[1])}] — ${r.선} ${r.얼마나 > 0 ? '+' : ''}${r.얼마나}px(${r.기준 == null ? '대부분 없음' : '이 편 글상자 대부분 ' + r.기준})`, {자리: [x.n.box], 글상자: x.n.name}); }
 if (편들.length > 1) {   // 편 사이: 편마다 가장 많이 쓴 왼쪽 위
  const most = vs => { const c = new Map(); for (const v of vs) c.set(v, (c.get(v) ?? 0) + 1); return [...c].sort((a, b) => b[1] - a[1])[0]?.[0]; };
  const rows = 편들.filter(p => p.notes.some(n => n.box)).map(p => { const bs = p.notes.filter(n => n.box).map(n => n.box); return {이름: p.pre, 무리: '편 사이 글상자 왼쪽 위', 상자: [most(bs.map(b => R1(b[0]))), most(bs.map(b => R1(b[1]))), most(bs.map(b => R1(b[0]))), most(bs.map(b => R1(b[1])))]}; });
  const rr = 무리(rows, 설정.허용차_px, ['줄 맞춤'], 1e6);
  if (rr.length) add(null, '볼 곳', '글상자 자리', '글상자', `편마다 가장 많이 쓴 글상자 왼쪽 위가 다름: ${rows.map(r => `${r.이름} [${r.상자[0]}, ${r.상자[1]}]`).join(' · ')} — ${rr.map(r => `${r.이름} ${r.선} ${r.얼마나 > 0 ? '+' : ''}${r.얼마나}`).join(' · ')}`);
 }
}

// 4) 같은 이름(id)의 정의끼리 — 칸 높이 · 글자 크기, 판 높이
{
 const byId = new Map();
 for (const p of 편들) for (const [, d] of p.defs) (byId.get(d.def.id) ?? byId.set(d.def.id, []).get(d.def.id)).push({p, d});
 const 칸 = [], 판 = [];
 for (const [id, ds] of byId) {
  if (ds.length < 2) continue;
  for (const {p, d} of ds) {
   const bs = d.def.items.filter(i => i.kind === 'box'); if (!bs.length) continue;
   const most = f => { const c = new Map(); for (const b of bs) c.set(f(b), (c.get(f(b)) ?? 0) + 1); return +[...c].sort((a, b) => b[1] - a[1])[0][0]; };
   const H = most(b => b.at[3]), Wd = most(b => b.at[2]), F = most(b => fontPx(p, b));
   칸.push({이름: `${p.pre} ${d.name}`, 무리: `같은 이름 그림 「${id}」의 칸`, 상자: [0, 0, Wd, H], 굵기: F});
   판.push({이름: `${p.pre} ${d.name}`, 무리: `같은 이름 그림 「${id}」의 판`, 상자: [0, 0, d.def.board[2], d.def.board[3]]});
  }
 }
 const rs = [...무리(칸, 설정.허용차_px, ['높이', '굵기']), ...무리(판, {폭: 15, 높이: 15, '줄 맞춤': 15, 굵기: 15}, ['높이'])];
 const by = new Map(); for (const r of rs) (by.get(r.무리) ?? by.set(r.무리, []).get(r.무리)).push(r);
 for (const [g, rr] of by) add(null, '볼 곳', '같은 이름 그림 다름', g.match(/「(.+)」/)[1], `${g}: ${rr.map(r => `${r.이름} ${r.무엇}${r.무엇 === '굵기' ? '(글자 px)' : ''} ${r.얼마나 > 0 ? '+' : ''}${r.얼마나}(${r.기준 == null ? '대부분 없음' : '기준 ' + r.기준})`).join(' · ')}`);
}

// 5) 죽은 것 · 6) 구간 안에서 함께 뜬 것 · 칸 글자만 두름
for (const p of 편들) {
 const idLists = Object.entries(p.ep).filter(([, v]) => Array.isArray(v) && v.length && v.every(s => typeof s === 'string'));
 const listsFor = (d, ids) => idLists.filter(([, v]) => v.every(s => ids.includes(s))).map(([n]) => n);
 for (const [k, d] of p.defs) {
  const u = p.use.get(k), ids = d.def.items.map(i => i.id);
  if (!u) { const ls = listsFor(d, ids); add(p, '어긋남', '죽은 정의', d.name, `펜 그림 「${d.def.id}」(칸 ${ids.length})을 ${p.video ? '영상에 쓰인' : '큐 파일의'} 어느 구간도 부르지 않음${ls.length ? ' — 함께 쓰는 목록 ' + ls.join(' · ') : ''}`, {칸: ids}); continue; }
  const deadIds = ids.filter(i => !u.ids.has(i));
  if (deadIds.length) { const ls = listsFor(d, deadIds); add(p, '어긋남', '죽은 칸', d.name, `어느 구간도 그리지 않는 칸 ${deadIds.length}: ${deadIds.join(' · ')}${ls.length ? ' — 그 칸만 든 목록 ' + ls.join(' · ') : ''}`, {칸: deadIds, 자리: deadIds.map(i => { const it = d.def.items.find(x => x.id === i); return it.kind === 'box' ? at4(it) : p.meas.get(k).items[i]?.el ?? p.meas.get(k).items[i]?.stroke; }).filter(Boolean)}); }
 }
 // 글상자 표(NOTE) · 글 목록과 자리(<이름>_AT)
 const usedKeys = new Set(p.ev.filter(e => e.t === 'note' && e.key).map(e => e.key));
 if (p.ep.NOTE && typeof p.ep.NOTE === 'object') for (const [key, v] of Object.entries(p.ep.NOTE)) if (!usedKeys.has(key)) add(p, '어긋남', '죽은 글상자', 'NOTE.' + key, `글상자 NOTE.${key}(${Array.isArray(v?.lines) && v.lines.length ? '「' + v.lines[0] + '」 …' : '줄 없음'})를 ${p.video ? '영상에 쓰인' : '큐 파일의'} 어느 구간도 띄우지 않음`);
 const noteEv = p.ev.filter(e => e.t === 'note' && e.lines);
 for (const [n, v] of Object.entries(p.ep)) {
  if (/(_AT|_CORNER)$/.test(n) && Array.isArray(v) && v.length === 2 && v.every(x => typeof x === 'number')) {
   if (!noteEv.some(e => JSON.stringify(e.at) === JSON.stringify(v))) add(p, '어긋남', '죽은 글상자', n, `글상자 자리 ${n} [${v.join(', ')}]에 띄우는 글상자가 없음`);
   const base = n.replace(/(_AT|_CORNER)$/, ''), arr = p.ep[base];
   if (Array.isArray(arr) && arr.every(s => typeof s === 'string') && !noteEv.some(e => e.lines.some(l => arr.includes(l) || arr.some(s => l.startsWith(s))))) add(p, '어긋남', '죽은 글상자', base, `글상자 글 ${base}(「${arr[0]}」 …)를 띄우는 구간이 없음`);
  }
 }
 if (p.stale.length) add(p, '어긋남', '안 쓰는 구간 파일', '구간', `큐 파일(${path.basename(p.cueFile)})에 없는 구간 파일: ${p.stale.join(' · ')} — 이 파일만 부르는 정의는 죽은 것으로 셈`);
 if (p.unvideo.length) add(p, '어긋남', '안 쓰는 구간 파일', '구간', `큐 파일에는 있으나 영상 take 차례(${path.basename(opt.쓰인구간[p.pre])})에 들어간 큐가 하나도 없는 구간: ${p.unvideo.join(' · ')} — 그 구간의 부름은 쓰임으로 치지 않음`);
 // 구간 안: 함께 떠 있는 펜 그림 판과 글상자, 칸 글자만 두름
 const noteBoxOf = e => p.notes.find(n => n.lines.length >= e.lines.length && e.lines.every((l, i) => n.lines[i] === l) && JSON.stringify(n.at) === JSON.stringify(e.at) && n.title === e.title)?.box ?? null;
 const seen = new Set();
 for (const seg of p.segList) {
  let fig = null, note = null;
  const check = e => {
   if (!fig || !note?.box) return;
   const d = p.defs.get(fig), B = [d.def.board[0], d.def.board[1], d.def.board[0] + d.def.board[2], d.def.board[1] + d.def.board[3]];
   const o = ov(B, note.box), id = d.name + '|' + note.name;
   if (o[0] > 설정.겹침_px && o[1] > 설정.겹침_px && !seen.has('o' + id)) { seen.add('o' + id); add(p, '어긋남', '글상자와 판 겹침', d.name, `${seg} ${e.cue}: 글상자 ${note.name}(y ${R1(note.box[1])}~${R1(note.box[3])} · x ${R1(note.box[0])}~${R1(note.box[2])})와 펜 그림 「${d.def.id}」 판이 ${R1(o[0])}×${R1(o[1])}px 겹침`, {자리: [inter(B, note.box)], 글상자: note.name}); }
   for (const [s, a, b] of [['위끝', B[1], note.box[1]], ['아래끝', B[3], note.box[3]]]) { const dd = Math.abs(a - b); if (dd > 설정.허용차_px && dd <= 설정.근접_맞춤_px && !seen.has(s + id)) { seen.add(s + id); add(p, '볼 곳', '나란한 판 어긋남', d.name, `${seg} ${e.cue}: 함께 뜬 글상자 ${note.name}와 「${d.def.id}」 판의 ${s}이 ${R1(dd)}px 어긋남(${R1(a)} ↔ ${R1(b)})`, {자리: [B], 글상자: note.name}); } }
  };
  for (const e of p.ev.filter(x => x.seg === seg)) {
   if (e.t === 'pen') { if (e.op === 'draw' || e.op === 'show') { if (fig && fig !== e.key) add(p, '어긋남', '펜 그림 둘이 겹쳐 뜸', p.defs.get(e.key)?.name, `${seg} ${e.cue}: 「${p.defs.get(fig).def.id}」을 걷기 전에 「${e.def.id}」을 띄움(draw.mjs가 멈춘다)`); fig = e.key; check(e); } else if (e.op === 'hide') fig = null; }
   else if (e.t === 'note') { note = e.lines ? {box: noteBoxOf(e), name: p.notes.find(n => n.box && n.box === noteBoxOf(e))?.name ?? '「' + e.lines[0] + '」'} : null; check(e); }
   else if (e.t === 'emph' && e.shape === 'box' && fig) { const d = p.defs.get(fig), it = d.def.items.find(i => i.id === e.pen); if (it?.kind === 'box' && !seen.has('e' + seg + e.cue + e.pen)) { seen.add('e' + seg + e.cue + e.pen); add(p, '어긋남', '칸 글자만 두름', d.name, `${seg} ${e.cue}: c.emph({pen: '${e.pen}'}, {shape: 'box'})는 칸이 아니라 칸 안 글자만 두른다(칸 속 작은 상자) — 칸 둘레는 ring`, {칸: [e.pen], 자리: [at4(it)]}); } }
  }
 }
}

// ── 번호 · 출력 ──
const order = {'어긋남': 0, '볼 곳': 1};
결과.sort((a, b) => (편들.findIndex(p => p.pre === a.편) + 1 || 99) - (편들.findIndex(p => p.pre === b.편) + 1 || 99) || order[a.등급] - order[b.등급]);
결과.forEach((r, i) => { r.번호 = i + 1; });
const lines = [];
for (const p of 편들) {
 const rs = 결과.filter(r => r.편 === p.pre);
 lines.push(`== ${p.pre} (뿌리 ${slash(path.relative(REPO, p.root)) || '.'}) — 펜 그림 정의 ${p.defs.size} · 글상자 ${p.notes.length} · 구간 ${p.ran.length}/${p.segList.length}(손 녹화 ${p.manual.length}) · 돌리지 못한 조작 ${p.errs.length}`);
 for (const e of p.errs.slice(0, 8)) lines.push('   ! ' + e);
 if (p.errs.length > 8) lines.push(`   ! … 그 밖 ${p.errs.length - 8}`);
 for (const 등급 of ['어긋남', '볼 곳']) { const g = rs.filter(r => r.등급 === 등급); lines.push(` ${등급} ${g.length}`); for (const r of g) lines.push(`  ${r.번호}. [${r.갈래}] ${r.정의}: ${r.말}`); }
}
const cross = 결과.filter(r => r.편 === '편 사이');
if (cross.length) { lines.push('== 편 사이'); for (const r of cross) lines.push(`  ${r.번호}. [${r.등급} · ${r.갈래}] ${r.정의}: ${r.말}`); }
if (넘김.length) { lines.push(`== 설정 무리_예외로 넘긴 무리 ${넘김.length}`); for (const x of 넘김) lines.push('  - ' + x); }
const 어긋남 = 결과.filter(r => r.등급 === '어긋남').length;

// ── 그림판: 편마다 정의를 다 그린 모습 + 글상자 ──
const 그림판 = [];
if (opt.그림판) {
 const overlay = ({marks}) => {
  const sc = innerWidth / 1920, root = document.createElement('div'); root.id = 'grim-overlay'; root.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647';
  for (const m of marks) for (const b of m.b) { const e = document.createElement('div'); e.style.cssText = `position:absolute;left:${b[0] * sc - 3}px;top:${b[1] * sc - 3}px;width:${(b[2] - b[0]) * sc + 6}px;height:${(b[3] - b[1]) * sc + 6}px;border:3px dashed #ff2bd6;box-sizing:border-box`; const t = document.createElement('div'); t.textContent = m.n; t.style.cssText = 'position:absolute;right:-3px;top:-22px;font:700 15px sans-serif;color:#fff;background:#d6008f;padding:0 5px;border-radius:3px'; e.append(t); root.append(e); }
  document.body.append(root);
 };
 const shot = async () => (await page.screenshot({type: 'jpeg', quality: 82, scale: 'css'})).toString('base64');
 // 작은 판(폭 700 · 높이 300 아래 — 길잡이처럼)은 판 둘레를 잘라 크게 한 칸을 더 둔다: 한 장 모음에서는 1/3로 줄어 칸 글 줄바꿈 · 고리가 안 보인다
 const zoom = async b => { const m = 40, x = Math.max(0, (b[0] - m) * K), y = Math.max(0, (b[1] - m) * K); return (await page.screenshot({type: 'jpeg', quality: 90, clip: {x, y, width: Math.min(inner[0] - x, (b[2] + 2 * m) * K), height: Math.min(inner[1] - y, (b[3] + 2 * m) * K)}})).toString('base64'); };
 const clear = () => page.evaluate(() => document.getElementById('grim-overlay')?.remove());
 for (const p of 편들) {
  const cards = [];
  for (const [k, d] of p.defs) {
   await drawDef(p, d.def);
   const rs = 결과.filter(r => r.편 === p.pre && r.정의 === d.name);
   await page.evaluate(overlay, {marks: rs.filter(r => r.자리?.length).map(r => ({n: r.번호, b: r.자리}))});
   cards.push({t: `${d.name}${d.names.length > 1 ? ' (= ' + d.names.slice(1).join(', ') + ')' : ''} — 「${d.def.id}」${p.use.has(k) ? '' : ' · 죽은 정의'}`, s: rs.length ? `걸린 것 ${rs.map(r => r.번호).join(' · ')}` : '걸린 것 없음', img: await shot()});
   if (d.def.board[2] < 700 || d.def.board[3] < 300) cards.push({t: `${d.name} — 판 둘레 확대`, s: rs.length ? `걸린 것 ${rs.map(r => r.번호).join(' · ')}` : '걸린 것 없음', img: await zoom(d.def.board)});
   await clear();
  }
  for (const n of p.notes) {
   await page.evaluate(p.draw.drawInPage, {op: 'reset'});
   if (n.error) continue;
   await page.evaluate(p.draw.drawInPage, {op: 'note', lines: n.lines, title: n.title, at: n.at, style: p.draw.STYLE});
   await fontsReady(); await page.evaluate(() => { for (const a of document.getAnimations()) a.finish(); });
   const rs = 결과.filter(r => r.편 === p.pre && r.글상자 === n.name);
   await page.evaluate(overlay, {marks: rs.map(r => ({n: r.번호, b: [n.box]}))});
   cards.push({t: `글상자 ${n.name} @${JSON.stringify(n.at ?? 'tr')}`, s: `구간 ${[...n.segs].join(' · ')}${rs.length ? ' — 걸린 것 ' + rs.map(r => r.번호).join(' · ') : ''}`, img: await shot()});
   await clear();
  }
  await page.evaluate(p.draw.drawInPage, {op: 'reset'});
  const sheet = await browser.newPage({viewport: {width: 1980, height: 800}, deviceScaleFactor: 1});
  const esc = s => s.replace(/[&<>]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;'})[c]);
  await sheet.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;padding:16px;background:#20242b;color:#eee;font:15px 'Malgun Gothic',sans-serif}h1{font-size:22px;margin:0 0 12px}.g{display:grid;grid-template-columns:repeat(3,640px);gap:14px}figure{margin:0;background:#2c313a;padding:6px}img{width:640px;display:block}figcaption{padding:6px 2px 2px}b{display:block;font-size:14px}span{color:#ffb3ec;font-size:13px}</style></head><body><h1>그림판 — ${p.pre} (${esc(slash(path.relative(REPO, p.root)) || '.')}) · 정의 ${p.defs.size} · 글상자 ${p.notes.length} · 분홍 점선 = 걸린 칸(번호는 그림검사 결과 번호) · 격자 100px</h1><div class="g">${cards.map(c => `<figure><img src="data:image/jpeg;base64,${c.img}"><figcaption><b>${esc(c.t)}</b><span>${esc(c.s)}</span></figcaption></figure>`).join('')}</div></body></html>`);
  await sheet.evaluate(() => Promise.all([...document.images].map(i => i.decode())));
  const f = `${OUT}/그림판_${p.pre}.png`; await sheet.screenshot({path: f, fullPage: true}); await sheet.close(); 그림판.push(f);
 }
}
await browser.close();

fs.writeFileSync(OUT + '/그림검사.json', JSON.stringify({때: new Date().toISOString(), 이름, 설정: path.resolve(opt.설정), 편: 편들.map(p => ({pre: p.pre, 뿌리: p.root, 큐파일: p.cueFile, 구간: p.segList, 돌린구간: p.ran, 손녹화: p.manual, 안쓰는구간파일: p.stale, 돌리지못함: p.errs,
 정의: [...p.defs].map(([k, d]) => ({이름: d.name, 다른이름: d.names.slice(1), id: d.def.id, board: d.def.board, 쓰임: p.use.has(k) ? {칸: [...p.use.get(k).ids], 그림: [...p.use.get(k).drawn], 고리: [...p.use.get(k).rings], 구간: [...p.use.get(k).segs]} : null, 잰값: p.meas.get(k)})),
 글상자: p.notes.map(n => ({이름: n.name, 줄: n.lines, title: n.title ?? null, at: n.at ?? null, 상자: n.box, 구간: [...n.segs]}))})), 넘김, 결과, 그림판}, null, 1));
console.log(lines.join('\n'));
console.log(`\n합계: 어긋남 ${어긋남} · 볼 곳 ${결과.length - 어긋남}${opt.부분 ? '(부분 — ' + WHOLE.join(' · ') + '은 보지 않음)' : ''} · 결과 ${OUT}/그림검사.json${그림판.length ? '\n그림판: ' + 그림판.join(' · ') : ''}`);
const 못돌림 = 편들.reduce((n, p) => n + p.errs.length, 0);   // 돌리지 못한 구간 · 조작 — 쓰임이 빠진 판정이라 통과로 끝내지 않는다
if (못돌림) console.error(`그림검사: 돌리지 못한 구간 · 조작 ${못돌림} — 위 「!」 줄을 고친 뒤 다시 돈다`);
process.exit(못돌림 ? 2 : 어긋남 ? 1 : 0);
