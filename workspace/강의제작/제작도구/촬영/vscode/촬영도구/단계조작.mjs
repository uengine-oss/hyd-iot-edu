// 단계 조작 — 단계 실행기(단계실행.mjs)가 부르는 화면 조작 가운데 segs/lab-common.mjs에 없는 것. 편 공용 모듈(segs/wo-common.mjs · segs/wg-common.mjs)에 그 편 전용 값
//   (랩 폴더 · 프롬프트 · FIND 표)과 섞여 있던 일을 값 없이 받아, 어느 랩의 단계표에서나 쓴다. 대상의 글 · 선택자는 단계표가 준다.
// 언제: 단계실행.mjs와 06-2 · 07 편 공용 모듈(segs/wo-common.mjs · segs/wg-common.mjs)이 불러 쓴다(혼자 돌리지 않는다). 그 모듈에는 편 전용 값(FIND 표 · 프롬프트 · 리허설 스위치)과
//   제 꼴로 부르는 얇은 감싸기만 두고, 조작은 여기 한 곳에 둔다.
// 대상이 없거나 여럿이면 큐 id를 대며 멈춘다(건너뛰지 않는다).
import fs from 'node:fs/promises';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {em, PAUSE, rest, segEnd, termLine, codexBoxes, codexScrollInto, codexScrollX, codexView, codexTop, noteSent, zoneInPage, edScrollX, palette, trustFolder, showCodex, focusedIn, faint} from './segs/lab-common.mjs';
import {folderUrl, NAV} from './page.mjs';

const stop = (ctx, why) => { throw Error((ctx.cueId ?? '(큐 밖)') + ': ' + why + ' (촬영도구/단계조작.mjs)'); };
const rep = (ctx, o) => ctx.report?.push({cue: ctx.cueId, fail: false, ...o});
const after = ctx => ctx.silent ? rest(ctx, PAUSE.result) : ctx.sleep(PAUSE.result);   // 결과 뒤 쉼(녹화는 자지 않고 닻 rest로)

// ── 녹화를 시작하기 전: 녹화가 다시 건 화면 크기 때문에 터미널 가운데에 「125 x 22」 같은 크기 표시가 잠깐 뜬다(촬영준비 「함정」) — 사라진 뒤 시작한다(첫 페이지 구간) ──
export async function 크기표시기다림(c, ctx) {
 await ctx.sleep(1200);
 for (let n = 0; n < 40; n++) {
  const shown = await c.serial(() => ctx.p.evaluate(() => [...document.querySelectorAll('.part.panel *')].some(e => !e.children.length && /^\s*\d+\s*x\s*\d+\s*$/.test(e.textContent) && e.getBoundingClientRect().width > 0 && getComputedStyle(e).opacity !== '0')));
  if (!shown) return;
  await ctx.sleep(250);
 }
 throw Error('터미널 크기 표시(「N x N」)가 10초 뒤에도 남아 있음 (촬영도구/단계조작.mjs)');
}

// ── 편집기 찾기: 앞에 있는 편집기에서 Ctrl+F 찾기 창에 값을 넣어 그 줄로 간다(학생이 Codex가 짚은 찾는 값 — 설비 코드 · 태그 — 으로 원자료 줄을 여는 길, 설계안 7절 「자료를 보는 법」).
// 커서를 그 파일 맨 앞에 두고 찾아 첫 걸림으로 가며, 걸림이 하나가 아니면 멈춘다(표에 한 줄만 가리키는 값을 적는다 — 여럿이 걸리는 것을 보이는 장면은 n에 그 수를 주고, 그때는 찾기 창의 「1 of n」이 읽히게 잠깐 둔다). 찾은 뒤 Esc로 찾기 창을 닫는다 — 찾은 글은 골라진 채 그 줄이 보인다.
// 편집기에 입력 초점이 없으면(Codex 칸 등) 편집기의 보이는 칸을 눌러 가져온다(누른 자리는 Ctrl+Home이 맨 앞으로 되돌린다). 글 전체 층(.view-lines)은 편집기를 굴린 만큼 위로 올라가
//   화면 밖에 있을 수 있으므로, 누를 자리는 보이는 칸(.editor-scrollable)에서 잡는다.
// 칸이 뜨고 글이 써지고 닫히기까지 1.5초라, 강사가 「컨트롤 F를 누르면 … HYD-04를 적고 … 여기 있네요」로 나눠 말하는 장면에서는 말할 때 칸이 이미 닫혀 있었다(2회차 06-1, 화면 대조 12-17).
//   그런 장면은 표에 `찾기 칸 열기` · `찾기 칸에 넣기 「조각」`(여러 줄) · `편집기 찾기 「값」`을 저마다의 구절에 건다 — 마지막 줄은 아직 안 넣은 글을 마저 넣고 셈을 본 뒤 칸을 닫는다. 나눠 말하지 않으면 `편집기 찾기` 한 줄이 다 한다.
export async function 찾기칸열기(c, ctx) {
 const zone = () => c.serial(() => ctx.p.evaluate(zoneInPage));
 if (await zone() !== 'editor') {
  const e = await c.serial(() => ctx.p.evaluate(() => { const v = [...document.querySelectorAll('.part.editor .editor-instance .editor-scrollable')].find(x => x.getBoundingClientRect().height > 0); if (!v) return null; const b = v.getBoundingClientRect(); return {x: b.x + Math.min(b.width - 40, 520), y: b.y + 30}; }));
  if (!e) stop(ctx, '찾기 칸: 열린 편집기가 없음 — 먼저 그 파일을 연다');
  await c.clickAt(e.x, e.y);
 }
 await c.key('Control+Home');
 await c.key('Control+f');
 await ctx.waitFor(찾기초점, 5000);
 await c.key('Control+a'); await c.key('Delete');   // 앞에 찾던 값 · 커서가 있던 낱말이 칸에 남아 뜬다 — 지워서 빈 칸으로 선다(남은 글이 강사 말과 상관없이 보였다, 2회차 06-1 8장 12-17)
 ctx.__find = '';
}
const 찾기초점 = '!!document.activeElement?.closest(".part.editor .find-widget")';
// ── 줄로 가기 「줄의 첫 글」 <파일>: 그 글로 시작하는 줄을 앞 편집기의 위쪽(맨 위에서 세 줄 안)에 세운다 ──
// 줄 번호로 굴리는 「줄로 가기 N」(lab-common editorShow)은 그 줄 번호가 보이기만 하면 멈추고, 줄 번호가 하나도 보이지 않는 자리를 지나가지 못한다. 「줄 꺾기」로 꺾인 한 줄이 편집기보다 길면
//   (4회차 05덧1 답안지 한 줄 2,100자 = 화면 35줄, 편집기 30줄) 그런 자리가 생기므로, 여기서는 굴린 양을 px로 재며 간다. 줄 번호는 그때의 파일에서 찾는다 — Codex가 쓴 파일은 줄 수가 녹화마다 다르다.
export async function 줄세우기(c, ctx, file, text) {
 const what = '줄로 가기 「' + text + '」: ', at = (await fs.readFile(file, 'utf8')).split(/\r?\n/).flatMap((l, i) => l.trimStart().startsWith(text) ? [i + 1] : []);
 if (at.length !== 1) stop(ctx, what + '그 글로 시작하는 줄이 ' + path.basename(file) + '에 ' + at.length + '개');
 const n = at[0], see = () => c.serial(() => ctx.p.evaluate(n => {
  const vis = e => { const b = e.getBoundingClientRect(); return b.height > 0 && b.width > 0; };
  const sc = [...document.querySelectorAll('.editor-instance .editor-scrollable')].find(vis); if (!sc) return null;
  const A = sc.getBoundingClientRect(), sw = [...document.querySelectorAll('.editor-instance .sticky-widget')].find(vis), top = sw ? Math.max(A.top, sw.getBoundingClientRect().bottom) : A.top;
  const nums = [...document.querySelectorAll('.editor-instance .margin-view-overlays .line-numbers')].filter(vis).map(e => ({k: Number(e.textContent.trim()), t: e.getBoundingClientRect().top})).filter(x => x.k > 0 && x.t >= top - 1 && x.t < A.bottom - 10).sort((a, b) => a.k - b.k);
  return {off: nums.find(x => x.k === n)?.t - top, first: nums[0]?.k, px: sc.querySelector('.view-lines').getBoundingClientRect().top, top0: sc.querySelector('.view-lines').getBoundingClientRect().top >= A.top - 1, h: A.bottom - top, x: A.x + A.width * 0.7, y: A.y + A.height * 0.5};
 }, n));
 let v = await see(), dir = 1, per = null; if (!v) stop(ctx, what + '보이는 편집기가 없음 — 먼저 그 파일을 연다');
 const there = () => v.off >= -1 && v.off <= 57;      // 줄 번호가 보이지 않으면 off는 NaN이라 거짓이다
 if (there()) return;
 await c.move(v.x, v.y); await c.gate();
 for (let k = 0; k < 15; k++) {
  if (v.first !== undefined) dir = n > v.first ? 1 : -1;      // 세 줄 폭의 가운데(28px)를 겨눈다. 줄 번호가 하나도 보이지 않으면(긴 줄 안) 가던 쪽으로 잇는다
  // 그 줄이 첫 줄 번호 바로 위(셋 안)에 있으면 맨 위에 붙는 제목 줄(sticky)에 막 가려진 것이다 — 화면만큼 되돌아가면 처음 자리로 가 같은 왕복을 되풀이하니 휠 한 번만 되올린다(2026-12-24 6회차 sv-06b)
  const 가려짐 = v.first !== undefined && v.first > n && v.first - n <= 3;
  const d = Number.isNaN(v.off) ? dir * (가려짐 ? per ?? 50 : v.h * 0.8) : v.off - 28, times = per ? Math.min(40, Math.max(1, Math.round(Math.abs(d) / per))) : 1, dy = Math.round(Math.sign(d) * Math.min(Math.abs(d), per ?? Infinity)), from = v.px;
  for (let i = 0; i < times; i++) { if (i) await ctx.sleep(40); await c.serial(() => ctx.p.mouse.wheel(0, dy)); }
  for (let t = 0, prev = from, same = 0; t < 40 && same < 3; t++) { await ctx.sleep(50); v = await see(); if (!v) stop(ctx, what + '굴리는 동안 편집기가 사라짐'); if (v.px !== prev) { prev = v.px; same = 0; } else if (v.px !== from) same++; }
  if (there()) return;
  if (v.px === from) stop(ctx, what + '편집기에 휠을 굴려도 움직이지 않음 — 파일 끝이거나 화살표 아래 다른 칸이 휠을 받음');
  if (!v.top0) per = Math.abs(v.px - from) / times;      // 휠 한 번이 실제로 간 px(요청과 상관없이 50px만 가기도 한다) — 파일 맨 위에서 잘린 이동은 재지 않는다
 }
 stop(ctx, what + '편집기를 열다섯 번 굴려도 그 줄이 위쪽에 서지 않음');
}
// 앞 편집기에서 글 하나(또는 글~글)를 짚을 자리 — 줄 첫 글이 아니라 줄 안의 글로 찾고, 꺾여 이어진 화면 줄도 이어 붙여 본다. 보이지 않으면 휠로 굴려 들인다(지금 자리에서 아래로, 끝에 닿으면 맨 위부터 한 번 더).
//   녹화 답을 보고서야 아는 글에 쓴다 — Codex가 새로 쓴 도구 설명, 지시에 더한 줄, 한 화면보다 긴 답안지 줄의 끝 값(5회차 — 파일만 열어서는 대본이 읽는 자리가 화면 밖이었다).
//   멀리 있으면 앞에 「줄로 가기」를 둔다(굴리는 시간이 준다). 보이는 칸에 그 글이 여럿이거나 한 화면에 다 들지 않으면 멈춘다. o.keep = 앞 강조를 남기므로 굴리지 않는다.
export async function 편집기글(c, ctx, from, to = null, o = {}) {
 const what = '편집기 글 「' + from + '」' + (to ? '~「' + to + '」' : '') + ': ';
 const see = () => c.serial(() => ctx.p.evaluate(({from, to}) => {
  const vis = e => { const b = e.getBoundingClientRect(); return b.height > 0 && b.width > 0; };
  const sc = [...document.querySelectorAll('.editor-instance .editor-scrollable')].find(vis); if (!sc) return null;
  const A = sc.getBoundingClientRect(), sw = [...document.querySelectorAll('.editor-instance .sticky-widget')].find(vis), top = sw ? Math.max(A.top, sw.getBoundingClientRect().bottom) : A.top;
  const all = sc.querySelector('.view-lines').getBoundingClientRect(), out = {px: all.top, x: A.x + A.width * 0.7, y: A.y + A.height * 0.5, h: A.bottom - top, top};
  const rows = [...sc.querySelectorAll('.view-lines .view-line')].map(e => ({e, b: e.getBoundingClientRect()})).filter(r => r.b.height > 0 && r.b.top >= top - 1 && r.b.bottom <= A.bottom + 1).sort((a, b) => a.b.top - b.b.top);
  let flat = ''; const map = [], norm = t => t.replace(/[\s\u00a0]+/g, '');      // 빈칸은 빼고 견준다 — 꺾인 줄은 들여쓰기 빈칸이 앞에 더 붙는다
  rows.forEach((r, k) => { for (let w = document.createTreeWalker(r.e, NodeFilter.SHOW_TEXT), n; (n = w.nextNode());) for (let i = 0; i < n.data.length; i++) if (!/[\s\u00a0]/.test(n.data[i])) { flat += n.data[i]; map.push([n, i, k]); } });
  const a = norm(from), i = flat.indexOf(a); if (i < 0) return out;
  if (flat.indexOf(a, i + 1) >= 0) return {...out, many: true};
  out.y0 = rows[map[i][2]].b.top; let j = i + a.length - 1;
  if (to != null) { const z = norm(to), q = flat.indexOf(z, i); if (q < 0) return {...out, half: true}; j = q + z.length - 1; }
  const rects = [];
  for (let k = map[i][2]; k <= map[j][2]; k++) {
   const m = map.slice(i, j + 1).filter(x => x[2] === k); if (!m.length) continue;
   const g = document.createRange(); g.setStart(m[0][0], m[0][1]); g.setEnd(m.at(-1)[0], m.at(-1)[1] + 1);
   const q = [...g.getClientRects()].filter(r => r.width > 0 && r.height > 0), l = Math.min(...q.map(r => r.left)), t = Math.min(...q.map(r => r.top)), r = Math.max(...q.map(r => r.right)), b = Math.max(...q.map(r => r.bottom));
   if (r > A.right - 14) return {...out, wide: true};
   rects.push([l, t, r - l, b - t]);
  }
  return {...out, rects};
 }, {from, to}));
 let v = await see(), up = false, per = null; if (!v) stop(ctx, what + '보이는 편집기가 없음 — 먼저 그 파일을 연다');
 for (let k = 0; ; k++) {
  if (v.many) stop(ctx, what + '보이는 칸에 그 글이 여럿 — 더 긴 글로 적는다');
  if (v.wide) stop(ctx, what + '줄이 칸 오른쪽을 넘음 — 앞에 「줄 꺾기」를 둔다');
  if (v.rects && (o.keep || !k || v.y0 <= v.top + v.h * 0.75 || v.end)) return {rects: v.rects};
  if (o.keep) stop(ctx, what + '「이어서」 짚을 글이 보이지 않음');
  if (v.half && v.y0 < v.top + 40) stop(ctx, what + '한 화면에 다 들지 않음 — 끝 글을 앞으로 당긴다');
  if (k > 60) stop(ctx, what + '편집기를 끝까지 굴려도 그 글이 없음');
  if (!k) { await c.clearEmph(); await c.move(v.x, v.y); await c.gate(); }
  const d = v.y0 != null ? v.y0 - v.top - (v.half ? 20 : v.h * 0.35) : v.h * 0.7, from0 = v.px, times = per ? Math.min(40, Math.max(1, Math.round(Math.abs(d) / per))) : 1;
  for (let i = 0; i < times; i++) { if (i) await ctx.sleep(40); await c.serial(() => ctx.p.mouse.wheel(0, Math.round(Math.sign(d) * Math.min(Math.abs(d), per ?? Infinity)))); }
  for (let t = 0, prev = from0, same = 0; t < 40 && same < 3; t++) { await ctx.sleep(50); v = await see(); if (!v) stop(ctx, what + '굴리는 동안 편집기가 사라짐'); if (v.px !== prev) { prev = v.px; same = 0; } else if (v.px !== from0) same++; }
  if (Math.abs(v.px - from0) >= 1) { per = Math.abs(v.px - from0) / times; continue; }
  if (v.y0 != null && !v.half) { v.end = true; continue; }      // 파일 끝이라 더 못 올라간다 — 보이는 자리에서 짚는다
  if (up) stop(ctx, what + '파일을 끝까지 굴려도 그 글이 없음');
  up = true; per = null;      // 끝까지 갔는데 없다 — 맨 위로 올라가 다시 내려온다
  for (let i = 0, last = null; i < 200 && last !== v.px; i++) { last = v.px; for (let j = 0; j < 10; j++) { await c.serial(() => ctx.p.mouse.wheel(0, -2400)); await ctx.sleep(30); } await ctx.sleep(600); v = await see(); }
 }
}
// ── 줄 번호로 가기 N: 앞 편집기에서 Ctrl+G 칸에 줄 번호를 넣고 Enter — Codex가 「940–963행」처럼 글자로만 답해 누를 링크가 없을 때 학생이 가는 길(5회차 04, 2026-12-23).
// 휠로 굴리는 「줄로 가기」는 먼 줄까지 30초씩 걸린다(1,500줄 파일의 947째 줄). VS Code가 그 줄을 편집기 가운데 세우고 커서를 둔다 — 그 줄 번호가 지금 줄로 켜지는지 본다.
export async function 줄번호로(c, ctx, n) {
 if (await c.serial(() => ctx.p.evaluate(zoneInPage)) !== 'editor') {
  const e = await c.serial(() => ctx.p.evaluate(() => { const v = [...document.querySelectorAll('.part.editor .editor-instance .editor-scrollable')].find(x => x.getBoundingClientRect().height > 0); if (!v) return null; const b = v.getBoundingClientRect(); return {x: b.x + Math.min(b.width - 40, 520), y: b.y + 30}; }));
  if (!e) stop(ctx, '줄 번호로 가기 ' + n + ': 열린 편집기가 없음 — 먼저 그 파일을 연다');
  await c.clickAt(e.x, e.y);
 }
 await c.key('Control+g');
 await ctx.waitFor('!!document.activeElement?.closest(".quick-input-widget")', 5000);
 for (const d of String(n)) { await c.key(d); await ctx.sleep(120); }      // c.type은 편집기에만 쓴다 — 줄 번호 칸은 숫자 키로 넣는다
 await ctx.sleep(600); await c.key('Enter');
 await ctx.waitFor('![...document.querySelectorAll(".quick-input-widget")].some(x => x.getBoundingClientRect().height > 0) && [...document.querySelectorAll(".part.editor .editor-instance .line-numbers.active-line-number")].some(x => x.textContent.trim() === "' + n + '")', 5000);
 rep(ctx, {op: 'key', target: '줄 번호로 가기(Ctrl+G) ' + n});
 return after(ctx);
}
export async function 찾기칸넣기(c, ctx, text) {
 if (ctx.__find == null) stop(ctx, '찾기 칸에 넣기 「' + text + '」: 앞에 「찾기 칸 열기」가 없음');
 await ctx.waitFor(찾기초점, 2000); await c.type(text); ctx.__find += text;
}
export async function 편집기찾기(c, ctx, text, n = 1) {
 if (ctx.__find == null) await 찾기칸열기(c, ctx);
 if (!text.startsWith(ctx.__find)) stop(ctx, '편집기 찾기 「' + text + '」: 찾기 칸에 먼저 넣은 「' + ctx.__find + '」로 시작하지 않음');
 if (ctx.__find !== text) await 찾기칸넣기(c, ctx, text.slice(ctx.__find.length));
 ctx.__find = null;
 const got = async () => c.serial(() => ctx.p.evaluate(() => document.querySelector('.part.editor .find-widget .matchesCount')?.textContent?.trim() ?? ''));
 let count = ''; for (let k = 0; k < 30 && !/^\d+ of \d+$|No results/.test(count = await got()); k++) await ctx.sleep(100);
 if (n === 0) {   // 그 파일에 없는 것을 보이는 장면(5회차 「코드에 세척이 하나도 없다」)
  if (count !== 'No results') stop(ctx, '편집기 찾기 「' + text + '」 0개: 걸림이 있음(' + (count || '셈 없음') + ')');
  await ctx.sleep(1500); await c.key('Escape'); await ctx.waitFor('!document.querySelector(".part.editor .find-widget.visible")', 5000);
  rep(ctx, {op: 'find', target: '편집기 찾기 ' + text + ' 0개'}); return after(ctx);
 }
 if (count !== '1 of ' + n) stop(ctx, '편집기 찾기 「' + text + '」: 걸림이 ' + (n === 1 ? '하나가' : n + '개가') + ' 아님(' + (count || '셈 없음') + ') — ' + (n === 1 ? '한 줄만 가리키는 값을 표에 적는다' : '표에 적은 수를 그 파일에서 다시 센다'));
 if (n > 1) await ctx.sleep(1500);
 await c.key('Escape');
 await ctx.waitFor('!document.querySelector(".part.editor .find-widget.visible")', 5000);
 // 긴 줄은 꺾여 찾은 글이 화면 줄 둘에 걸린다(마크다운은 처음부터 꺾여 있다 — 4회차 iu0513 「냉각 효율 CE가 조치 전보다」) — 이어진 화면 줄을 붙여 찾고, 그 줄이 모두 보이는지 본다
 const seen = await c.serial(() => ctx.p.evaluate(t => { const A = document.querySelector('.part.editor .editor-instance .editor-scrollable')?.getBoundingClientRect(); if (!A) return false;
  const L = [...document.querySelectorAll('.part.editor .editor-instance .view-line')].map(x => ({t: x.textContent.replace(/\u00a0/g, ' '), b: x.getBoundingClientRect()})).sort((x, y) => x.b.top - y.b.top);
  return L.some((_, i) => { for (let j = i, s = ''; j < L.length && j < i + 5; j++) { s += L[j].t; if (s.includes(t)) return L.slice(i, j + 1).every(l => l.b.top >= A.top - 1 && l.b.bottom <= A.bottom + 1); } return false; }); }, text));
 if (!seen) stop(ctx, '편집기 찾기 「' + text + '」: 찾은 줄이 편집기의 보이는 칸에 없음');
 rep(ctx, {op: 'find', target: '편집기 찾기 ' + text});
 return after(ctx);
}

// ── 편집기 고치기 「줄의 글」 「옛 낱말」 「새 낱말」: 보이는 편집기에서 그 글이 든 줄 하나를 찾아 옛 낱말을 두 번 눌러 고르고 새로 친다(학생이 agent.json의 걸음 한도를 손으로 바꾸는 장면 — 5회차) ──
export async function 편집기고치기(c, ctx, line, old, neu) {
 const spot = () => c.serial(() => ctx.p.evaluate(([line, old]) => {
  const norm = t => t.replace(/\u00a0/g, ' '), ed = [...document.querySelectorAll('.part.editor .editor-instance .editor-scrollable')].find(e => e.getBoundingClientRect().height > 0);
  if (!ed) return {why: '열린 편집기가 없음'};
  const A = ed.getBoundingClientRect(), hits = [];
  for (const l of ed.querySelectorAll('.view-line')) {
   const map = []; let flat = '';
   for (let w = document.createTreeWalker(l, NodeFilter.SHOW_TEXT), n; (n = w.nextNode());) for (let i = 0; i < n.data.length; i++) { flat += norm(n.data[i]); map.push([n, i]); }
   const at = flat.indexOf(line); if (at < 0) continue;
   const k = at + line.lastIndexOf(old), g = document.createRange(); g.setStart(...map[k]); const z = map[k + old.length - 1]; g.setEnd(z[0], z[1] + 1);
   const b = g.getBoundingClientRect(); if (b.top >= A.top && b.bottom <= A.bottom) hits.push({x: b.x + b.width / 2, y: b.y + b.height / 2});
  }
  return hits.length === 1 ? hits[0] : {why: '「' + line + '」이 든 보이는 줄이 ' + hits.length + '개'};
 }, [line, old]));
 const r = await spot(); if (r.why) stop(ctx, '편집기 고치기: ' + r.why);
 await c.move(r.x, r.y); await c.gate();
 await c.serial(() => ctx.p.mouse.click(r.x, r.y, {clickCount: 2})); await ctx.sleep(500);
 await c.type(neu);   // c.typeKeys는 터미널 초점만 받는다
 const now = await c.serial(() => ctx.p.evaluate(want => [...document.querySelectorAll('.part.editor .view-line')].some(l => l.textContent.replace(/\u00a0/g, ' ').includes(want)), line.slice(0, line.lastIndexOf(old)) + neu));
 if (!now) stop(ctx, '편집기 고치기: 친 뒤 「' + line.slice(0, line.lastIndexOf(old)) + neu + '」이 편집기에 없음 — 두 번 누름이 낱말 ' + old + '을 고르지 못함');
 return after(ctx);
}

// ── 편집기 글 바꾸기 「줄의 글」 「옛 글」 「새 글」: 옛 글의 처음에서 누르고 끝에서 Shift를 누른 채 눌러 고른 뒤 새로 친다(8회차 — 기준 표의 두 칸, 보고서의 까닭 한 줄).
//    꺾여서(줄 꺾기) 여러 화면 줄에 걸친 글도 고르고, 보이는 칸에 없으면 편집기 글처럼 굴려 들인다. 빈칸은 빼고 견준다 ──
export async function 편집기글바꾸기(c, ctx, line, old, neu) {
 const at = () => c.serial(() => ctx.p.evaluate(([line, old]) => {
  const norm = t => t.replace(/[\s\u00a0]+/g, ''), ed = [...document.querySelectorAll('.part.editor .editor-instance .editor-scrollable')].find(e => e.getBoundingClientRect().height > 0);
  if (!ed) return {why: '열린 편집기가 없음'};
  const A = ed.getBoundingClientRect(), map = [], hits = []; let flat = '';
  const rows = [...ed.querySelectorAll('.view-line')].map(e => ({e, b: e.getBoundingClientRect()})).filter(r => r.b.height > 0 && r.b.top >= A.top - 1 && r.b.bottom <= A.bottom + 1).sort((p, q) => p.b.top - q.b.top);
  for (const r of rows) for (let w = document.createTreeWalker(r.e, NodeFilter.SHOW_TEXT), n; (n = w.nextNode());) for (let i = 0; i < n.data.length; i++) if (!/[\s\u00a0]/.test(n.data[i])) { flat += n.data[i]; map.push([n, i]); }
  const a = norm(line), o = norm(old), from = a.lastIndexOf(o), box = i => { const g = document.createRange(); g.setStart(...map[i]); g.setEnd(map[i][0], map[i][1] + 1); return g.getBoundingClientRect(); };
  for (let k = flat.indexOf(a); k >= 0; k = flat.indexOf(a, k + 1)) {
   const p = box(k + from), z = box(k + from + o.length - 1);
   if (p.left >= A.left && z.right <= A.right) hits.push({x: p.left + 0.5, y: p.top + p.height / 2, x2: z.right - 0.5, y2: z.top + z.height / 2});
  }
  // 같은 글이 여럿 보이면 커서가 선 줄(앞의 「편집기 찾기」가 세운 자리)부터 아래로 첫째 — 「그 아래 정비 시간을 보시면」
  // (찾은 글이 골라져 있는 동안에는 커서 줄 바탕이 그려지지 않아, 줄 번호 칸의 켜진 번호로 본다)
  const cur = [...(ed.closest('.overflow-guard') ?? ed.parentElement).querySelectorAll('.margin .active-line-number')].map(e => e.getBoundingClientRect().top).filter(y => y >= A.top - 1)[0], pick = hits.length > 1 && cur != null ? hits.sort((p, q) => p.y - q.y).find(h => h.y >= cur) : hits.length === 1 ? hits[0] : null;
  return pick ?? {none: !hits.length, why: '「' + line + '」이 보이는 칸에 ' + hits.length + '번(줄이 칸보다 길면 먼저 줄 꺾기, 여럿이면 앞에 편집기 찾기)'};
 }, [line, old]));
 let r = await at(); if (r.none) { await 편집기글(c, ctx, line); r = await at(); } if (r.why) stop(ctx, '편집기 글 바꾸기: ' + r.why);
 await c.move(r.x, r.y); await c.gate(); await c.clickAt(r.x, r.y); await ctx.sleep(200);
 await c.move(r.x2, r.y2); await c.serial(async () => { await ctx.p.keyboard.down('Shift'); await ctx.p.mouse.click(r.x2, r.y2); await ctx.p.keyboard.up('Shift'); }); await ctx.sleep(500);
 await c.type(neu);
 const want = line.slice(0, line.lastIndexOf(old)) + neu, now = await c.serial(() => ctx.p.evaluate(w => { const n = t => t.replace(/\u00a0/g, ' ').replace(/\s/g, ''); return n([...document.querySelectorAll('.part.editor .view-line')].sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top).map(l => l.textContent).join('')).includes(n(w)); }, want));
 if (!now) stop(ctx, '편집기 글 바꾸기: 친 뒤 「' + want + '」이 편집기에 없음 — 옛 글이 다 골라지지 않음');
 return after(ctx);
}
// 앞 편집기에서 Ctrl+Z를 n번, n이 null이면 더 되돌릴 것이 없을 때까지(글자를 뭉치로 되돌려 몇 번이면 되는지 그때마다 다르다 — 보이는 줄과 커서 자리가 두 번 이어 그대로면 끝). 한 번씩 되돌아가는 것이 보이게 사이를 둔다. 초점이 편집기에 있어야 한다 — 부르기 앞에 그 파일을 연다
export async function 편집기되돌리기(c, ctx, n) {
 if (await c.serial(() => ctx.p.evaluate(() => !document.activeElement?.closest('.part.editor')))) stop(ctx, '편집기 되돌리기: 초점이 편집기에 없음 — 앞에 그 파일을 연다');
 const see = () => c.serial(() => ctx.p.evaluate(() => [...document.querySelectorAll('.part.editor .view-line')].map(l => [l.getBoundingClientRect().top, l.textContent]).sort((a, b) => a[0] - b[0]).map(l => l[1]).join('\n') + (document.querySelector('#status\\.editor\\.selection')?.textContent ?? '')));
 for (let i = 0, same = 0, was = await see(); n == null ? same < 2 : i < n; i++) {
  if (i >= 200) stop(ctx, '편집기 되돌리기: 200번을 눌러도 끝나지 않음');
  await c.gate(); await c.serial(() => ctx.p.keyboard.press('Control+z')); await ctx.sleep(260);
  const now = await see(); same = now === was ? same + 1 : 0; was = now;
 }
 return after(ctx);
}
// 터미널이 둘 이상이면 칸 오른쪽에 목록이 선다. n째(1부터) 줄을 눌러 앞으로 가져온다
const 터미널줄 = (c, ctx) => c.serial(() => ctx.p.evaluate(() => [...document.querySelectorAll('.terminal-tabs-entry')].map(e => { const b = e.getBoundingClientRect(); return {w: b.width, x: b.x + Math.min(60, b.width / 2), y: b.y + b.height / 2, on: !!e.closest('.monaco-list-row')?.classList.contains('selected')}; }).filter(r => r.w > 0).sort((a, b) => a.y - b.y)));
export async function 터미널고르기(c, ctx, n) {
 const rows = await 터미널줄(c, ctx); if (rows.length < n) stop(ctx, '터미널 고르기: 목록에 터미널이 ' + rows.length + '개');
 await c.move(rows[n - 1].x, rows[n - 1].y); await c.gate(); await c.clickAt(rows[n - 1].x, rows[n - 1].y); await ctx.sleep(500);
}
// 지금 앞에 있는 터미널만 닫는다 — 목록에서 그 줄에 올렸을 때 뜨는 휴지통(Kill)을 누른다. 다른 터미널은 그대로다
export async function 터미널닫기(c, ctx) {
 const before = await 터미널줄(c, ctx), me = before.find(r => r.on); if (!me) stop(ctx, '터미널 닫기: 목록에서 고른 터미널이 없음(터미널이 하나뿐이면 목록이 없다)');
 await c.move(me.x, me.y); await ctx.sleep(400);
 const bin = await c.serial(() => ctx.p.evaluate(() => { const e = [...document.querySelectorAll('.monaco-list-row.selected .terminal-tabs-entry .action-label.codicon-trashcan')].find(x => x.getBoundingClientRect().width > 0); if (!e) return null; const b = e.getBoundingClientRect(); return {x: b.x + b.width / 2, y: b.y + b.height / 2}; }));
 if (!bin) stop(ctx, '터미널 닫기: 고른 줄에 휴지통이 보이지 않음');
 await c.move(bin.x, bin.y); await c.gate(); await c.clickAt(bin.x, bin.y); await ctx.sleep(900);
 const left = await 터미널줄(c, ctx); if (left.length >= before.length) stop(ctx, '터미널 닫기: 누른 뒤에도 터미널이 ' + left.length + '개');
}
// 위 화살표로 앞 명령을 불러와 글자만 바꾼다. 바꿀 글의 뒤로 화살표를 옮겨 지우고 새로 친다 → 엔터는 다음 줄이 누른다
//   was = 불러온 명령(단계실행 계획이 표의 바로 앞 명령에서 셈한다) — 화면의 줄이 그 명령인지 본 뒤 고친다
export async function 명령되부르기(c, ctx, prompt, was, pairs) {
 const q = await termLine(c, ctx, prompt); await c.clickAt(q.x + 300, q.y); await c.gate();
 await c.serial(() => ctx.p.keyboard.press('ArrowUp')); await ctx.sleep(600);
 await 친글확인(c, ctx, prompt, was); let cmd = was;
 for (const [old, neu] of pairs) {
  const end = old === '(끝)', at = end ? cmd.length : cmd.indexOf(old);
  await c.serial(() => ctx.p.keyboard.press('End'));
  for (let k = cmd.length - at - (end ? 0 : old.length); k > 0; k--) await c.serial(() => ctx.p.keyboard.press('ArrowLeft'));
  if (!end) for (let k = 0; k < old.length; k++) await c.serial(() => ctx.p.keyboard.press('Backspace'));
  await c.typeKeys(neu); cmd = end ? cmd + neu : cmd.slice(0, at) + neu + cmd.slice(at + old.length);
 }
 await c.serial(() => ctx.p.keyboard.press('End')); await 친글확인(c, ctx, prompt, cmd);
}

// ── 둘째 페이지 하나를 결과 화면과 Neo4j Browser가 번갈아 쓰는 편(5회차 VS Code 1의 12장) ── 학생은 탭 둘을 오가지만 녹화 브라우저의 둘째 페이지는 하나다.
// 옛결과두기: Browser로 바꾸기 앞에 지금 결과 파일을 둔다. 옛결과화면: 결과 화면으로 돌아오는 구간에서 그 파일을 잠깐 끼워 열고 지금 파일로 되돌린다(그 구간의 F5가 새 결과를 읽는다).
const 옛결과자리 = labDir => labDir + '/../_옛결과';
export async function 옛결과두기(ctx, labDir) {
 await fs.rm(옛결과자리(labDir), {recursive: true, force: true}); await fs.mkdir(옛결과자리(labDir) + '/output', {recursive: true});
 for (const f of ['result.html', 'result.json']) if (await fs.stat(labDir + '/output/' + f).then(() => true, () => false)) await fs.copyFile(labDir + '/output/' + f, 옛결과자리(labDir) + '/output/' + f);
}
export async function 옛결과화면(ctx, labDir, open) {
 const old = 옛결과자리(labDir); if (!(await fs.stat(old + '/output/result.html').then(() => true, () => false))) stop(ctx, '「- 결과 화면: 옛 …」: 앞에 「- Browser 화면: 이어서」 구간이 둔 옛 결과가 없음 — ' + old);
 const keep = old + '/지금'; await fs.rm(keep, {recursive: true, force: true}); await fs.mkdir(keep + '/output', {recursive: true});
 for (const f of ['result.html', 'result.json']) if (await fs.stat(labDir + '/output/' + f).then(() => true, () => false)) await fs.copyFile(labDir + '/output/' + f, keep + '/output/' + f);
 try { await 파일넣기(labDir, old, ['result.html', 'result.json']); return await open(); } finally { await 파일넣기(labDir, keep, ['result.html', 'result.json']); }
}

// ── Codex 답 안의 요소: f = {css, has, nth: 0부터 | 'last' | null, src?: 그 값을 적은 자리(멈출 때 「녹화한 답을 보고 그 자리를 고친다」로 댄다 — 예 FIND.a1T)} — 하나여야 한다(nth가 없으면 정확히 하나) ──
export async function 답상자(c, ctx, f) {
 let l = await codexBoxes(c, ctx, f.css, f.has); const what = '「' + f.has + '」이 든 ' + f.css, fix = f.src ? ' — 녹화한 답을 보고 ' + f.src + '를 고친다' : '';
 if (f.same && l.length > 1) { const e = l.filter(x => x.text.trim() === f.has); if (e.length === 1) l = e; }   // 답 링크 「extract.py」와 바뀐 파일 줄 「app/features/extract.py」가 함께 있을 때
 if (f.nth === 'last') { if (!l.length) stop(ctx, 'Codex 답에 ' + what + '이 없음' + fix); return l.at(-1); }
 if (f.nth != null) { if (!l[f.nth]) stop(ctx, 'Codex 답에 ' + what + '이 ' + l.length + '개 — ' + (f.nth + 1) + '번째가 없음' + fix); return l[f.nth]; }
 if (l.length !== 1) stop(ctx, 'Codex 답에 ' + what + '이 ' + l.length + '개 — 하나여야 한다' + (fix || '(여럿이면 단계표에 N번째 · 마지막을 적는다)'));
 return l[0];
}
// 답 안 요소를 짚는다. 기본은 보이는 칸의 위에서 o.frac(0.3) 높이쯤에 들인 뒤(lab-common codexScrollInto), o.scroll === false면 그 자리 그대로
export async function 답짚기(c, ctx, f, shape, o = {}) {
 const b = o.scroll === false ? await 답상자(c, ctx, f) : await codexScrollInto(c, ctx, () => 답상자(c, ctx, f), o.frac ?? 0.3);
 await c.emph(em.box(b), {shape, ...(o.keep ? {keep: true} : {}), ...(o.point === false ? {point: false} : {})});
}
// 답의 파일 링크(줄 링크 span.break-words — 촬영준비 길 6)를 눌러 그 파일을 편집기에 연다(영상_실습 V-15 — 코드의 가치 있는 자리를 Codex에 물어 답의 링크로 찾아간다).
// 링크를 보이는 칸에 들인 뒤 첫 줄 앞쪽을 눌러, 앞 탭이 그 파일(tab)이 될 때까지(6초) 본다. 링크가 없거나 여럿이면, 눌러도 앞 탭이 바뀌지 않으면 멈춘다.
export async function 답링크누르기(c, ctx, text, tab) {
 const b = await codexScrollInto(c, ctx, () => 답상자(c, ctx, {css: 'span.break-words', has: text, same: true}), 0.3);
 await c.clickAt(b.x + Math.min(b.w / 2, 60), b.y + Math.min(b.h / 2, 10));
 for (let k = 0; k < 30; k++) {
  if (await c.serial(() => ctx.p.evaluate(() => document.querySelector('.tabs-container .tab.active .label-name')?.textContent ?? null)) === tab) { await ctx.sleep(400); return; }
  await ctx.sleep(200);
 }
 stop(ctx, 'Codex 답의 링크 「' + text + '」를 눌렀는데 앞 탭이 「' + tab + '」가 되지 않음');
}
// 답의 넓은 표(답 칸보다 넓어 오른쪽이 잘린 표)를 옆으로 굴려 f의 칸이 보이는 폭에 오게 한다. 표는 옆으로 굴러가는 칸 안에 있어 화살표를 over(그 표) 위에 두고 옆 휠을 보낸다.
// 굴리는 것은 말하지 않는다(영상 V-14). 굴리면 그려 둔 강조가 글과 어긋나므로 먼저 지운다. 다 보이면 굴리지 않는다.
const 휠자리 = async (c, ctx, over) => { const a = await c.codexArea(), right = a.x + a.w - 10, o = await 답상자(c, ctx, over); return {x: Math.max(a.x + 20, Math.min(right - 20, o.x + Math.min(o.w, right - o.x) / 2)), y: o.y + o.h / 2, a}; };
export async function 옆굴리기(c, ctx, f, over) {
 const a = await c.codexArea();
 const seen = async () => { const b = await 답상자(c, ctx, f); return b.x >= a.x && b.w >= Math.min(160, b.text.length * 6) && (!b.cut || b.w >= a.w * 0.8); };   // 잘린 칸은 다 보일 때까지(칸이 답 칸보다 넓으면 폭의 8할)
 if (await seen()) return;
 const q = await 휠자리(c, ctx, over); await c.move(q.x, q.y); await c.gate(); await ctx.draw.end('굴리기');
 for (let k = 0; k < 8; k++) { await c.serial(() => ctx.p.mouse.wheel(160, 0)); await ctx.sleep(250); if (await seen()) { await ctx.sleep(300); rep(ctx, {op: 'scroll', target: 'Codex 답 옆으로 ' + f.has}); return; } }
 stop(ctx, 'Codex 답의 표를 옆으로 굴려도 「' + f.has + '」이 든 ' + f.css + '이 보이는 폭에 오지 않음');
}
// 옆으로 굴린 표를 왼쪽 끝으로 돌려놓는다(구간 끝 화면은 늘 옆 굴림 0 — 되돌리기가 0으로 맞춘다). 굴린 표가 없으면 화살표를 옮기지 않는다(옮기면 그려 둔 강조가 까닭 없이 지워진다).
export async function 옆되돌리기(c, ctx, over) {
 if (!(await c.serial(() => codexScrollX(ctx.p))).length) return;
 const q = await 휠자리(c, ctx, over); await c.move(q.x, q.y); await c.gate(); await ctx.draw.end('굴리기');
 for (let k = 0; k < 8; k++) { await c.serial(() => ctx.p.mouse.wheel(-160, 0)); await ctx.sleep(250); if (!(await c.serial(() => codexScrollX(ctx.p))).length) { rep(ctx, {op: 'scroll', target: 'Codex 답 왼쪽 끝으로'}); return; } }
 stop(ctx, 'Codex 답의 표를 왼쪽 끝으로 돌려놓지 못함');
}

// 부탁을 보낸 뒤(보내지 않은 리허설도) 답 칸을 맨 아래까지 굴린다 — 앞 답을 짚느라 위로 굴려 둔 채 보내면 패널이 새 부탁 · 진행 표시 · 답을 따라 내려가지 않아, 기다리는 동안 진행 표시가
// 화면에 없었다(06-2 wo02b-r1). 화살표를 답 칸 가운데로 옮긴 뒤 휠 — 굴리는 것은 말하지 않는다.
export async function 답끝으로(c, ctx) {
 const v = await codexView(c, ctx); await c.move(v.x, (v.top + v.bottom) / 2);
 for (let k = 0; k < 6; k++) { await c.serial(() => ctx.p.mouse.wheel(0, 3000)); await ctx.sleep(150); }
 await ctx.sleep(300);
}

// ── 결과 화면(output/result.html — 랩 run.py가 쓰는 꼴: main > header · main > section의 h3 · .cards .card의 .ch b · tbody tr, 새꼴은 main > h2 묶음 · .lead · .card의 h3) ──
// s = 범위 top(맨 위 머리) | sec(제목 h3 · 새꼴은 h2에 든 글 — 그 칸, 「자세히 보기」 안 표 포함) · 그 안에서 card(카드 제목 글 — cardHas면 든 글) · cmp(대조 표의 둘째 칸 「물은 값 → 볼_열」) ·
//   row(표의 첫 칸 글 — card를 주면 그 카드 안) · other(그 줄의 다른 칸 하나가 같은 글) · td(그 줄의 몇째 칸, 0부터) · leaf(그 글을 품은 가장 작은 요소) · bar(막대 이름, col a | b) · barcol(막대 한 줄 a | b — 머리와 그 칸의 막대 모두를 상자 하나로) · css(그 안의 요소) · has(든 글) · exact(같은 글) ·
//   nth(여럿 가운데 몇째 — 음수는 끝에서) · phrase(그 요소 안의 구절). 밑줄 · 띠는 글자 자리(구절이 있으면 구절), 테두리 · 동그라미는 요소 상자에 그린다.
export const 결과찾기 = s => {
 const norm = t => (t ?? '').replace(/ /g, ' ').replace(/\s+/g, ' ').trim();
 const vis = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.checkVisibility({checkVisibilityCSS: true}); };
 // 2회차 새 랩(v90부터 — 지금은 실습시작/session2_feature/render.py)의 결과 화면은 칸을 section으로 싸지 않고 main 바로 아래 h2와 그 뒤 형제들로 쓴다 — 그 꼴에서 칸은 h2부터 다음 h2 앞까지의 묶음이고
 // 맨 위 머리는 결론 띠(.lead)다. 묶음은 요소처럼 재고(querySelectorAll · 상자 · 보임 · 글), 글자 범위는 첫 요소 앞부터 끝 요소 뒤까지다.
 const 묶음칸 = h => { const els = [h]; for (let n = h.nextElementSibling; n && n.tagName !== 'H2'; n = n.nextElementSibling) els.push(n);
  return {els, querySelectorAll: q => els.flatMap(x => [...(x.matches(q) ? [x] : []), ...x.querySelectorAll(q)]), checkVisibility: o => els.some(x => x.checkVisibility(o)),
   get textContent() { return els.map(x => x.textContent).join(' '); },
   getBoundingClientRect() { const rs = els.map(x => x.getBoundingClientRect()).filter(r => r.width > 0 && r.height > 0), x = Math.min(...rs.map(r => r.left)), y = Math.min(...rs.map(r => r.top));
    return {x, y, width: Math.max(...rs.map(r => r.right)) - x, height: Math.max(...rs.map(r => r.bottom)) - y}; }}; };
 const 새꼴 = !document.querySelector('main > section, main > header');
 let scopes = [document];
 if (s.top) scopes = [document.querySelector(새꼴 ? 'main > .lead' : 'main > header')];
 else if (s.sec != null) scopes = 새꼴 ? [...document.querySelectorAll('main > h2')].filter(h => norm(h.textContent).includes(s.sec)).map(묶음칸)
  : [...document.querySelectorAll('main > section, details.more .in')].filter(x => norm(x.querySelector('h3')?.textContent).includes(s.sec));
 let es = [];
 for (const sc of scopes) {
  if (!sc) continue;
  let base = [sc];
  // 카드: 2회차 꼴은 .cards .card의 .ch b, 3회차 꼴(실습시작/session3_shared/render.py)은 .card의 h3 · summary b 제목이다 — 3회차 제목은 「SOP-COOL-11 팬 최대 운전」 · 「지금 해도 되나 — 물음」처럼
  //   길어서 앞머리만 적어도 되게(같은 글이거나 그 글 + 빈칸으로 시작) 찾는다
  if (s.card != null) base = [...sc.querySelectorAll('.card')].filter(cd => {
   const old = cd.matches('.cards .card') ? cd.querySelector('.ch b') : null;
   if (old) { const t = norm(old.textContent); return s.cardHas ? t.includes(s.card) : t === s.card; }
   // 제목 옆 배지(.tag — 5회차 결과 화면의 「종료 조건 — …」)는 제목 글에서 뺀다 — 빈칸 없이 붙어 「경보 1종료 조건 …」이 되어 카드를 못 찾았다(2026-12-18)
   const h = cd.querySelector(':scope > h3, :scope > summary b');
   const t = norm(h ? [...h.childNodes].filter(n => !(n.nodeType === 1 && n.classList.contains('tag'))).map(n => n.textContent).join('') : '');
   // 카드 이름 끝의 「…」는 앞머리로 찾는다 — 제목에 돌린 시각처럼 실행마다 바뀌는 글이 빈칸 없이 붙을 때(5회차 「경보 1 — 도구 다 붙임(12월 … 돌린 기록)」, 2026-12-18)
   const pre = s.card.endsWith('…') ? s.card.slice(0, -1) : null;
   return !!t && (pre != null ? t.startsWith(pre) : t === s.card || t.startsWith(s.card + ' ')); });
  if (s.cmp != null) base = [...sc.querySelectorAll('.tbl.cmp tbody tr')].filter(tr => norm(tr.cells[1]?.textContent) === s.cmp);
  if (s.row != null) base = base.flatMap(b => [...b.querySelectorAll('tbody tr')]).filter(tr => norm(tr.cells[0]?.textContent) === s.row);   // 카드를 주면 그 카드 안의 줄만
  if (s.other != null) base = base.filter(tr => [...tr.cells].slice(1).some(x => norm(x.textContent) === s.other));   // 첫 칸이 같은 줄이 여럿일 때 다른 칸 하나의 글로 가린다
  if (s.leaf != null) base = base.flatMap(b => [...b.querySelectorAll('main *')]).filter(e => norm(e.textContent).includes(s.leaf) && ![...e.children].some(k => norm(k.textContent).includes(s.leaf)));   // 그 글을 품은 가장 작은 요소
  if (s.td != null) base = base.map(tr => tr.cells?.[s.td]).filter(Boolean);
  if (s.barcol != null) { const k = s.barcol === 'a' ? 0 : 1; base = [...sc.querySelectorAll('.bars')].map(bs => [bs.querySelectorAll('.bh')[k], ...[...bs.querySelectorAll('.bn')].map(n => k ? n.nextElementSibling?.nextElementSibling : n.nextElementSibling)].filter(Boolean)); }
  if (s.bar != null) base = [...sc.querySelectorAll('.bars .bn')].filter(b => norm(b.textContent) === s.bar).map(b => s.col === 'a' ? b.nextElementSibling : s.col === 'b' ? b.nextElementSibling?.nextElementSibling : b).map(x => s.col ? x?.querySelector('em') : x).filter(Boolean);
  if (s.barcol != null) { es.push(...base); continue; }
  for (const b of base) es.push(...(s.css ? b.querySelectorAll(s.css) : [b]));
 }
 if (s.barcol != null) {   // 막대 한 줄(머리와 그 칸의 막대 모두) — 묶음 하나의 상자
  const col = es.find(Array.isArray); if (!col || es.length !== 1) return {n: es.length};
  const rs = col.map(e => e.getBoundingClientRect()), x = Math.min(...rs.map(r => r.left)), y = Math.min(...rs.map(r => r.top)), box = [x, y, Math.max(...rs.map(r => r.right)) - x, Math.max(...rs.map(r => r.bottom)) - y];
  return {n: 1, box, rects: [box], vh: innerHeight, top: scrollY};
 }
 es = [...new Set(es)].filter(vis);
 if (s.has != null) es = es.filter(e => norm(e.textContent).includes(s.has));
 if (s.exact != null) es = es.filter(e => norm(e.textContent) === s.exact);
 if (s.nth != null) es = es.length ? [es.at(s.nth)].filter(Boolean) : [];
 if (es.length !== 1) return {n: es.length};
 const e = es[0], b = e.getBoundingClientRect(), g = document.createRange();
 if (s.phrase != null) {
  const map = []; let flat = '', sp = true;
  for (const root of e.els ?? [e]) for (let w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n; (n = w.nextNode());) for (let i = 0; i < n.data.length; i++) { const ch = n.data[i].replace(/ /, ' '); if (/\s/.test(ch)) { if (sp) continue; sp = true; flat += ' '; map.push([n, i]); } else { sp = false; flat += ch; map.push([n, i]); } }
  const want = norm(s.phrase), at = flat.indexOf(want);
  if (at < 0 || flat.indexOf(want, at + 1) >= 0) return {n: -1, why: '구절 「' + s.phrase + '」이 대상 안에 ' + (at < 0 ? 0 : '여러') + '번'};
  g.setStart(map[at][0], map[at][1]); const z = map[at + want.length - 1]; g.setEnd(z[0], z[1] + 1);
 } else if (e.els) { g.setStartBefore(e.els[0]); g.setEndAfter(e.els.at(-1)); } else g.selectNodeContents(e);
 const ls = [];   // 글자 상자를 줄마다 하나로
 for (const q of g.getClientRects()) { if (q.width <= 0 || q.height <= 0) continue; const m = q.top + q.height / 2, l = ls.find(l => m > l[1] && m < l[3]); if (l) { l[0] = Math.min(l[0], q.left); l[1] = Math.min(l[1], q.top); l[2] = Math.max(l[2], q.right); l[3] = Math.max(l[3], q.bottom); } else ls.push([q.left, q.top, q.right, q.bottom]); }
 let inner = null;      // 안쪽에 따로 스크롤이 있는 상자(실행 기록의 긴 pre) — 그 안에서 가려진 글인지 결과보이기가 본다
 for (let a = e.els ? e.els[0] : e; a && a !== document.body && !inner; a = a.parentElement) if (a.scrollHeight > a.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(a).overflowY)) { const q = a.getBoundingClientRect(); inner = [q.x, q.y, q.width, q.height]; }
 return {n: 1, inner, box: [b.x, b.y, b.width, b.height], rects: ls.map(l => [l[0], l[1], l[2] - l[0], l[3] - l[1]]), vh: innerHeight, top: scrollY};
};
const 결과지금 = (c, ctx, s) => c.serial(() => ctx.p.evaluate(결과찾기, s));
const 묶음 = rs => { const x = Math.min(...rs.map(r => r[0])), y = Math.min(...rs.map(r => r[1])); return {x, y, w: Math.max(...rs.map(r => r[0] + r[2])) - x, h: Math.max(...rs.map(r => r[1] + r[3])) - y}; };
// 대상이 화면 안(위 · 아래 70px 여백)에 다 들어올 때까지 휠로 굴린다(말하지 않는 스크롤 — 영상 V-14). o.box = 요소 상자로 잰다(테두리 · 동그라미), o.at === 'top'이면 화면 위쪽(70px)에 둔다.
// o.group = 뒤이어 「이어서」로 짚을 결과 화면 대상들 — 있으면 대상과 그 무리를 한 덩어리로 재어, 그 덩어리의 맨 위를 화면 위쪽에 둔다(한 화면에 못 들면 멈춘다).
// 돌려주는 값 = 자리 잡은 대상의 잼(결과찾기).
export async function 결과보이기(c, ctx, s, o = {}) {
 let last = null, forced = false, 안쪽 = 0;
 for (let n = 0; n < 40; n++) {
  const r = await 결과지금(c, ctx, s);
  if (r.n !== 1) stop(ctx, '결과 화면에 보이는 대상이 ' + r.n + '개' + (r.why ? '(' + r.why + ')' : '') + ' — ' + JSON.stringify(s));
  const u = 묶음(r.rects.length ? r.rects : [r.box]);
  let H = o.box ? r.box[3] : u.h, Y = o.box ? r.box[1] : u.y;
  if (o.group?.length) {
   let top = Y, bottom = Y + H;
   for (const g of o.group) {
    const q = await 결과지금(c, ctx, g);
    if (q.n !== 1) stop(ctx, '「이어서」로 함께 짚을 결과 화면 대상이 ' + q.n + '개' + (q.why ? '(' + q.why + ')' : '') + ' — ' + JSON.stringify(g));
    const w = 묶음(q.rects.length ? q.rects : [q.box]);
    top = Math.min(top, w.y); bottom = Math.max(bottom, w.y + w.h);
   }
   if (bottom - top > r.vh - 140) stop(ctx, '「맨 위로」와 그 뒤 「이어서」 대상들이 한 화면(' + Math.round(r.vh) + 'px)에 들지 않음(높이 ' + Math.round(bottom - top) + 'px) — 무리를 나눠 짚는다 — ' + JSON.stringify(s));
   Y = top; H = bottom - top;
  }
  // 대상이 안쪽 스크롤 상자에 가려졌으면 먼저 그 상자를 화면에 들이고, 상자 위에서 휠을 굴려 대상을 상자의 보이는 칸 위쪽에 세운다(6회차 VS Code 2 덧붙임 — 그래프가 돌려준 긴 JSON)
  const hid = r.inner && (Y < r.inner[1] - 1 || Y + H > r.inner[1] + r.inner[3] + 1);
  if (hid) {
   const [ix, iy, iw, ih] = r.inner;
   if (iy >= 60 && iy + Math.min(ih, r.vh - 140) <= r.vh - 60) {
    if (++안쪽 > 12) stop(ctx, '안쪽 스크롤 상자를 굴려도 대상이 보이지 않음 — ' + JSON.stringify(s));
    await c.clearEmph(); await c.move(ix + iw * 0.5, iy + Math.min(ih, r.vh - iy - 70) * 0.5); await c.gate();
    await c.serial(() => ctx.p.mouse.wheel(0, Math.max(-600, Math.min(600, Y - iy - ih * 0.3)))); await ctx.sleep(600); last = null; continue;
   }
   Y = iy; H = Math.min(ih, r.vh - 140);
  }
  const lo = 70, hi = Math.max(lo, r.vh - H - 70), want = o.at === 'top' ? lo : Math.min(hi, r.vh * 0.3), stuck = last !== null && Math.abs(r.top - last) < 1;
  if (!hid && ((o.at === 'top' ? Math.abs(Y - lo) < 30 : Y >= lo && Y <= hi) || (stuck && Y >= 0 && Y + H <= r.vh))) return r;
  // 휠이 페이지를 못 움직였으면 마우스 아래의 긴 글 상자(실행 기록의 pre — overflow)가 휠을 받아 그 안만 구른 것이다(5회차 결과 화면, 2026-12-18) — 한 번만 페이지 자체를 굴리고, 그래도 안 들어오면 멈춘다
  if (stuck && forced) stop(ctx, '결과 화면을 굴려도 대상이 화면 안에 다 들어오지 않음(높이 ' + Math.round(H) + 'px) — ' + JSON.stringify(s));
  last = r.top; await c.clearEmph();
  if (stuck) { forced = true; await c.serial(() => ctx.p.evaluate(d => scrollBy(0, d), Y - want)); }
  // 아주 먼 대상은 크게 굴린다 — 600px씩이면 423줄 표의 아래쪽 줄(4회차 is0202)에 마흔 번으로도 닿지 못하고, 닿아도 스무 초 넘게 굴러가는 화면만 찍힌다
  else { const 폭 = Math.abs(Y - want) > 3600 ? 2400 : 600; await c.serial(() => ctx.p.mouse.wheel(0, Math.max(-폭, Math.min(폭, Y - want)))); }
  // 휠이 화면을 굴리기까지 0.3~0.6초 걸린다(2026-12-08 실측 — 바쁘면 더). 정해 둔 시간만 기다리면 아직 안 굴러간 것을 「더 안 굴러감」으로 본다 — 움직일 때까지(2초까지) 보고, 움직였으면 멎은 뒤 잰다
  for (let t = 0, prev = r.top; t < 40; t++) {
   await ctx.sleep(50);
   const y = await c.serial(() => ctx.p.evaluate(() => scrollY));
   if (Math.abs(y - r.top) >= 1 && Math.abs(y - prev) < 1) break;   // 움직였고 50ms 동안 그대로
   prev = y;
  }
 }
 stop(ctx, '결과 화면에서 대상이 자리를 잡지 못함 — ' + JSON.stringify(s));
}
// 결과 화면 대상을 짚는다. o = {keep(앞 강조를 남긴다 — 이미 들인 대상이라 굴리지 않는다), scroll: false(굴리지 않고 그 자리), point: false(화살표를 옮기지 않는다), at(화살표 자리), faint(흐리게 — lab-common faint)}
export async function 결과짚기(c, ctx, s, shape, o = {}) {
 const boxy = (shape === 'box' || shape === 'circle') && s.phrase == null;
 if (!o.keep && o.scroll !== false) await 결과보이기(c, ctx, s, {box: boxy, ...(o.top ? {at: 'top', group: o.group} : {})});   // o.top: 표의 모양 칸 「맨 위로」 — 대상과 뒤 「이어서」 무리(o.group)를 화면 위(70px)부터 둔다
 const r = await 결과지금(c, ctx, s); if (r.n !== 1) stop(ctx, '결과 화면 대상이 ' + r.n + '개 — ' + JSON.stringify(s));
 const target = boxy ? {box: r.box} : {rects: r.rects}, opt = {shape, ...(o.keep ? {keep: true} : {}), ...(o.point === false ? {point: false} : {}), ...(o.at ? {at: o.at} : {})};
 await (o.faint ? faint(c, ctx, target, opt) : c.emph(target, opt));
}
// 결과 화면의 요소 하나를 누른다(접힌 실행 기록 상자를 펼치기 · 「모두 펼치기」 단추) — 화면 안으로 들인 뒤 그 상자 가운데를 누르고, 화면이 다시 설 때까지 잠깐 둔다.
//   누른 뒤 대상이 하나가 아니게 되면(눌러도 그대로인 요소가 아니라 사라지거나 늘어나면) 그것은 학생 화면의 일이라 막지 않는다.
export async function 결과누르기(c, ctx, s) {
 const r = await 결과보이기(c, ctx, s, {box: true});
 const x = r.box[0] + Math.min(r.box[2] / 2, 160), y = r.box[1] + Math.min(r.box[3] / 2, 14);
 await c.clearEmph(); await c.move(x, y);
 const at = await c.serial(() => ctx.p.evaluate(() => { const b = document.getElementById('recording-pointer').getBoundingClientRect(); return {x: b.x, y: b.y}; }));
 await c.clickAt(x, y);
 await ctx.sleep(400);
 // 누른 것이 다른 화면으로 가는 링크면(8회차 화면 맨 위의 단계 줄) 새 화면에는 녹화 화살표가 없다 — 다 읽힌 뒤 누른 자리에 다시 놓는다(F5와 같다)
 for (let n = 0; ; n++) {
  const now = await c.serial(() => ctx.p.evaluate(() => ({read: document.readyState === 'complete', pointer: !!document.getElementById('recording-pointer')}))).catch(e => { if (/destroyed|navigat|detached/i.test(String(e?.message ?? e))) return null; throw e; });
  if (now?.pointer) break;
  if (now?.read) { await c.installPointer(at); await ctx.sleep(500); break; }
  if (n > 80) stop(ctx, '결과 누르기: 누른 뒤 새 화면이 읽히지 않음');
  await ctx.sleep(100);
 }
 rep(ctx, {op: 'click', target: '결과 화면 ' + JSON.stringify(s)});
}

// ── 명령: 친 글이 터미널 끝에 그대로 있을 때만 Enter를 누른다(촬영준비 길 9 — 긴 줄은 화면에서 꺾이므로 끝 세 줄을 빈칸 없이 이어 본다) ──
const termRows = (c, ctx) => c.serial(() => ctx.p.evaluate(() => [...([...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0)?.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div') ?? [])].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd()).filter(Boolean)));
export async function 친글확인(c, ctx, prompt, cmd) {
 const bare = s => s.replace(/\s/g, '');
 for (let k = 0; ; k++) {
  const tail = bare((await termRows(c, ctx)).slice(-3).join(''));
  if (tail.endsWith(bare(prompt + cmd))) return;
  if (k >= 10) stop(ctx, '터미널에 친 글이 「' + cmd + '」과 다름 — Enter를 누르지 않고 멈춤(보이는 끝: ' + tail.slice(-60) + ')');
  await ctx.sleep(100);
 }
}

// ── 실행 기다림(짧은 명령): 친 명령이 끝날 때까지 — 터미널에 text가 있고 맨 끝 줄이 빈 프롬프트(「<랩>>」로 끝남)로 돌아왔을 때.
//   글만 보면 같은 명령을 다시 친 자리(06-2의 build · ask 되풀이)에서 앞 실행이 남긴 「결과: …」에 속아 새 실행을 기다리지 않는다.
//   엔터 직후에는 맨 끝 줄이 「<랩>> <명령>」이라 빈 프롬프트가 아니므로, 빈 프롬프트가 맨 끝에 서면 새 실행이 끝난 것이다.
export async function 실행끝기다림(c, ctx, ran, prompt, text, timeout) {
 if (!ran) stop(ctx, '실행 기다림 앞에 엔터가 없음 — 기다릴 실행이 없다');
 for (const t0 = Date.now(); ;) {
  const rows = await termRows(c, ctx);
  if (rows.some(r => r.includes(text)) && rows.at(-1)?.endsWith(prompt)) break;
  if (Date.now() - t0 > timeout) stop(ctx, '실행이 ' + timeout / 1000 + '초 안에 끝나지 않음 — 터미널에 「' + text + '」이 없거나 맨 끝 줄이 프롬프트로 돌아오지 않음(보이는 끝: ' + (rows.at(-1) ?? '').slice(-60) + ')');
  await ctx.sleep(100);
 }
 rep(ctx, {op: 'wait', target: '터미널 ' + text});
}

// ── 터미널 기다림(큐 밖): 명령을 친 뒤(엔터) 터미널에 text가 뜰 때까지. 녹화는 기다림 말을 하지 않고 닻 wait_start {lines, term}에 남기고, 끝나면 answer_done {term}을 남긴다
//   (합칠 때 기다린 때와 말 길이로 넣을 말을 정하고, 기다린 시간은 그대로 둔다 — 닻셈). 리허설은 기다림 말을 말로 센다. ran = 엔터를 친 때. 끝난 뒤 결과 뒤 쉼.
//   같은 명령을 다시 친 자리(06-2 · 06-2덧의 두 번째 draft)에서는 앞 실행이 남긴 같은 글(「결과 화면: …」)이 위에 남아 있어, 글만 보면 새 실행을 기다리지 않고 바로 끝났다
//   (2026-12-16 06-2 wd-08b 녹화가 LLM 답이 오기 전에 구간을 끝냄). 그래서 보이는 줄 가운데 마지막 「<랩>> 명령」 줄(엔터로 친 줄) 뒤에 뜬 글만 센다 —
//   출력이 길어 그 줄이 위로 밀려 안 보이면 보이는 줄은 모두 새 출력이다. 맨 끝의 빈 프롬프트 줄은 명령 줄이 아니다.
const termHas = async (c, ctx, text, prompt) => {
 const rows = await termRows(c, ctx);
 const cmd = prompt ? rows.findLastIndex((r, i) => r.includes(prompt) && r.trimEnd().length > r.indexOf(prompt) + prompt.length && !(i === rows.length - 1 && r.trimEnd().endsWith(prompt))) : -1;
 return rows.slice(cmd + 1).some(r => r.includes(text));
};
export async function 터미널기다림(c, ctx, ran, text, lines, timeout, prompt) {
 if (!ran) stop(ctx, '터미널 기다림 앞에 엔터가 없음 — 기다림을 셀 처음(명령을 친 때)이 없다');
 if (ctx.silent) ctx.anchor('wait_start', {lines: [...lines], term: text, since: ctx.rec(ran)});
 else for (const id of lines) await ctx.say(id, null);
 for (const t0 = Date.now(); !(await termHas(c, ctx, text, prompt));) {
  if (Date.now() - t0 > timeout) stop(ctx, '터미널에 「' + text + '」이 ' + timeout / 1000 + '초 안에 뜨지 않음');
  await ctx.sleep(1000);
 }
 if (ctx.silent) ctx.anchor('answer_done', {term: text, seen: ctx.rec(), since: ctx.rec(ran), ms: Date.now() - ran});
 rep(ctx, {op: 'wait', target: '터미널 ' + text});
 await after(ctx);
}

// ── 대화 답을 문제에 맞춰 고르기: 에이전트가 내는 문제는 녹화할 때마다 주제가 달라, 편 폴더의 답 표(JSON — {"주제 낱말": {"맞게": "…", "모자라게": "…"}, …})에서 지금 선 문제에 든 낱말의 답을 고른다.
//   지금 선 문제 = 터미널에 보이는 마지막 「[문제 」 줄부터 끝까지. 낱말이 여럿 들었으면 문제에서 먼저 나온 것을 고르고, 하나도 없으면 문제 글을 대며 멈춘다(준비하지 않은 주제의 답을 지어 치지 않는다).
export const 답넘김 = '(시간 초과)';   // 답 표의 이 값은 답을 치지 않고 시계가 다 가게 둔다는 뜻이다
export async function 시간초과확인(c, ctx) {
 const rows = await termRows(c, ctx), i = rows.findLastIndex(r => r.includes('[문제 '));
 if (i < 0 || !rows.slice(i).some(r => r.includes('시간 초과'))) stop(ctx, '대화 답 — 기다렸는데 마지막 문제 밑에 「시간 초과」가 뜨지 않음');
}
export async function 문제답(c, ctx, file, how) {
 const table = JSON.parse(await fs.readFile(file, 'utf8')), rows = await termRows(c, ctx), i = rows.findLastIndex(r => r.includes('[문제 '));
 if (i < 0) stop(ctx, '대화 답 — 터미널에 「[문제 」로 시작하는 줄이 보이지 않음');
 const q = rows.slice(i).map(r => r.trim()).join(' '), hit = Object.keys(table).map(k => ({k, n: q.indexOf(k)})).filter(x => x.n >= 0).sort((a, b) => a.n - b.n)[0];
 if (!hit) stop(ctx, '대화 답 — 답 표(' + path.basename(file) + ')에 이 문제의 주제가 없음: ' + q.slice(0, 160));
 if (!table[hit.k][how]) stop(ctx, '대화 답 — 답 표의 「' + hit.k + '」에 「' + how + '」 답이 없음');
 return table[hit.k][how];
}

// ── 대화 기다림(큐 밖): 랩의 대화 실행(python run.py chat)에서 맨 끝 줄이 빈 「나 >」 · 「답 >」로 설 때까지 — 말을 보낸 뒤 에이전트가 답을 마치고 다음 말을 받을 자리가 선 때다.
//   그 줄에 친 글이 있으면 빈 줄이 아니라 엔터 직후의 옛 줄에 속지 않는다. 기다리는 동안 대화가 멈춰 셸 프롬프트로 돌아오면 그 글을 대며 멈춘다. 기다림 말 · 닻은 터미널 기다림과 같다.
export async function 대화기다림(c, ctx, ran, chat, lines, timeout, prompt) {
 if (!ran) stop(ctx, '대화 기다림 앞에 엔터가 없음 — 기다림을 셀 처음(말을 보낸 때)이 없다');
 if (ctx.silent) ctx.anchor('wait_start', {lines: [...lines], term: chat, since: ctx.rec(ran)});
 else for (const id of lines) await ctx.say(id, null);
 for (const t0 = Date.now(); ;) {
  const last = ((await termRows(c, ctx)).at(-1) ?? '').trim();
  if (last === chat) break;
  if (last.endsWith(prompt)) stop(ctx, '대화 기다림 — 대화가 이미 끝나 셸 프롬프트로 돌아옴');
  if (Date.now() - t0 > timeout) stop(ctx, '터미널 맨 끝 줄이 ' + timeout / 1000 + '초 안에 빈 「' + chat + '」로 서지 않음(보이는 끝: ' + last.slice(-60) + ')');
  await ctx.sleep(300);
 }
 if (ctx.silent) ctx.anchor('answer_done', {term: chat, seen: ctx.rec(), since: ctx.rec(ran), ms: Date.now() - ran});
 rep(ctx, {op: 'wait', target: '대화 ' + chat});
 await after(ctx);
}

// ── 구간 끝: 말 끝과 구간 끝을 적고(lab-common segEnd) 남은 강조 · 펜 그림 · 글상자를 걷는다. 돌려주는 값 = 합칠 때 자를 자리(걷기 직전) ──
// 다음 구간이 녹화 전에 같은 그림을 다시 띄우면(단계표 「녹화 전 그림」) 잘라 낸 합본에서 그림이 이음새를 넘어 그대로 떠 있다.
export async function 끝맺기(c, ctx, pens) {
 const cut = await segEnd(ctx), left = ctx.draw.left();
 await c.clearEmph();
 if (left.some(x => x.includes('펜 그림'))) for (const p of pens) await p.hide();
 if (left.includes('글상자')) await c.note(null);
 return cut;
}

// ── 보낸 부탁의 기록: <work>/_단계/보냄.json = {since, cue, head, 표, 구간} | {nosend: true, cue, 표, 구간} — 보낸 뒤의 구간(「- 앞 부탁:」)과 보낸 뒤 멈춘 take를 잇는 녹화(STEPS_SINCE=last)가 읽는다 ──
const 보냄자리 = work => work + '/_단계/보냄.json';
export async function 보냄적기(ctx, work, o) {
 await fs.mkdir(work + '/_단계', {recursive: true});
 for (const f of [보냄자리(work), ctx.out + '/보냄.json']) await fs.writeFile(f, JSON.stringify(o));
}
// 큐 cue가 보낸 부탁을 받는다: 보낸 시각(또는 'nosend' — 리허설에서 보내지 않음). 그 글이 든 대화 기록만 읽게 보낸 머리 글을 되살린다(lab-common noteSent).
export async function 보냄읽기(ctx, work, cue, where) {
 const s = await fs.readFile(보냄자리(work), 'utf8').then(JSON.parse, () => null);
 if (s?.cue !== cue) stop(ctx, '마지막으로 보낸 부탁이 ' + cue + '가 아니라 ' + (s?.cue ?? '없음') + ' — ' + where + '(보낸 구간을 먼저 찍는다)');
 if (s.nosend) { if (!ctx.rehearsal) stop(ctx, cue + '의 부탁은 리허설이라 보내지 않았다 — 녹화는 보낸 구간부터 찍는다'); return 'nosend'; }
 if (s.head) noteSent(s.since, s.head);
 return s.since;
}

// ── 구간 끝 화면: 적기 · 되살리기(06-2 keepEnd + wo-reset.mjs, 07 wg-state.mjs가 따로 하던 일을 하나로) ──
// 적기: 구간이 끝날 때마다 <take>/끝화면.json = {표, 구간, 장, page, take, rehearsal, at, 화면}과 랩 파일 사본 <take>/랩사본/(app/features · output)을 남기고, 녹화(리허설이 아닌 take)면
//   <work>/_단계/끝화면/<구간>.json에도 같은 것(사본 자리 포함)을 적는다 — 되살리기는 이것만 읽는다(리허설이 남긴 화면으로 되살리지 않는다).
// 화면(첫 페이지) = 주소 · 탭(차례) · 앞 탭 · 앞 탭 첫 줄과 굴린 px · 탭 줄 옆 굴림 · 탐색기에서 고른 행 · 펼친 폴더 · 터미널(열림 · 보이는 줄 · 마지막 명령) · Codex 대화 칸 굴린 값 · 입력 초점,
//   (둘째 페이지) = 주소 · 결과 화면 제목 · 세로 굴림. 구간 끝 화면은 늘 옆 굴림 0이다(Codex 답의 표 · 편집기 — 되살리기가 0으로 맞추므로 남으면 이음새에서 튄다).
const trimRows = r => { const x = [...(r ?? [])]; while (x.length && !x.at(-1)) x.pop(); return x; };
const 첫페이지읽기 = () => {
 const ed = [...document.querySelectorAll('.part.editor .editor-instance')].find(x => x.getBoundingClientRect().width > 0);
 let top = null, scroll = null, scrollX = 0;
 if (ed) {
  const A = ed.querySelector('.editor-scrollable').getBoundingClientRect(), lc = ed.querySelector('.lines-content');
  top = [...ed.querySelectorAll('.margin-view-overlays .line-numbers')].map(e => ({k: Number(e.textContent.trim()), t: e.getBoundingClientRect().top})).filter(x => x.k && x.t >= A.top - 1).sort((a, b) => a.t - b.t)[0]?.k ?? null;
  scroll = -parseFloat(lc.style.top); scrollX = -parseFloat(lc.style.left || '0') || 0;
 }
 const path = [], open = []; let selected = null;
 for (const e of [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].sort((a, b) => a.dataset.index - b.dataset.index)) { const l = Number(e.getAttribute('aria-level')); path.length = l - 1; path[l - 1] = e.querySelector('.label-name')?.textContent.trim(); if (e.getAttribute('aria-expanded') === 'true') open.push(path.slice(0, l).join('/')); if (e.classList.contains('selected')) selected = path.slice(0, l).join('/'); }
 const wrap = [...document.querySelectorAll('.terminal-wrapper')].find(w => w.getBoundingClientRect().height > 0);
 const 탭 = [...document.querySelectorAll('.tabs-container .tab')], 뿌리 = (new URL(location.href).searchParams.get('folder') ?? '').replace(/^\//, '') + '/';   // 이름이 같은 파일(스킬마다 있는 SKILL.md)이 여럿 열려 있어도 되살리게 탭마다 랩 폴더 안의 자리까지 적는다
 return {url: location.href.replace(/tkn=[^&]+/, 'tkn=REDACTED'), tabs: [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent), active: document.querySelector('.tabs-container .tab.active .label-name')?.textContent ?? null,
  tabPaths: 탭.map(t => { const a = (t.querySelector('.monaco-icon-label')?.getAttribute('aria-label') ?? '').replace(/\\/g, '/'); return a.toLowerCase().startsWith(뿌리.toLowerCase()) ? a.slice(뿌리.length) : null; }), activeAt: 탭.findIndex(t => t.classList.contains('active')),
  top, scroll, scrollX, tabsX: document.querySelector('.part.editor .tabs-container')?.scrollLeft ?? null, selected, open, term: !!wrap?.checkVisibility(),
  termRows: [...(wrap?.querySelectorAll('.xterm-rows:not(.terminal-sticky-scroll *) > div') ?? [])].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd()),
  aux: (e => e ? (e.querySelector('.action-label')?.getAttribute('aria-label') || e.textContent || '').trim() : null)(document.querySelector('.part.auxiliarybar .composite-bar .action-item.checked'))};
};
export async function 화면읽기(c, ctx, page, prompt) {
 if (page === 1) return c.serial(() => ctx.p.evaluate(() => ({url: location.href, title: document.title, scrollY})));
 const s = await c.serial(() => ctx.p.evaluate(첫페이지읽기)), tops = await c.serial(() => codexTop(ctx.p));
 s.cmd = s.termRows.map(l => { const i = l.indexOf(prompt); return i >= 0 ? l.slice(i + prompt.length).trim() : ''; }).filter(Boolean).pop() ?? null;
 s.cxTop = tops[0] ?? null; s.focus = await c.serial(() => ctx.p.evaluate(zoneInPage));
 return s;
}
const 기록자리 = ctx => path.dirname(ctx.out.replace(/\\/g, '/')) + '/_단계/끝화면';
const 있음 = f => fs.stat(f).then(() => true, () => false);
// 랩이 쓰는 자리(구현 파일 · run.py 결과) — data · AGENTS.md · run.py는 학생 ZIP 그대로라 되살리지 않는다. run.py가 없는 폴더(7회차 문서 스킬 — 학생이 스킬을 고치고 Codex가 폴더 맨 위에 문서를 만든다)는
// 폴더 안 전부다. 사본을 주면 그 사본에 든 것(지울 때는 지금 폴더의 것, 넣을 때는 사본의 것)을 센다
const 랩쪽 = async (labDir, 사본 = null) => await 있음(labDir + '/run.py') ? ['app/features', 'output'] : fs.readdir(사본 ?? labDir);
export async function 끝화면적기(c, ctx, o) {
 if (o.page === 0) {
  if ((await c.serial(() => codexScrollX(ctx.p))).length) stop(ctx, '구간 끝에 Codex 답의 표가 옆으로 굴려진 채 남음 — 그 구간 안에서 옆 되돌리기로 돌려놓는다');
  if (await c.serial(() => ctx.p.evaluate(edScrollX)) > 0.5) stop(ctx, '구간 끝에 편집기가 옆으로 굴려진 채 남음 — 그 구간 안에서 왼쪽 끝으로 돌려놓는다');
 }
 const 화면 = await 화면읽기(c, ctx, o.page, o.prompt), take = path.basename(ctx.out), 사본 = ctx.out.replace(/\\/g, '/') + '/랩사본';
 await fs.rm(사본, {recursive: true, force: true});
 for (const d of await 랩쪽(o.labDir)) if (await 있음(o.labDir + '/' + d)) await fs.cp(o.labDir + '/' + d, 사본 + '/' + d, {recursive: true});
 const rec = {표: o.표, 구간: o.구간, 장: o.장, page: o.page, take, rehearsal: !!ctx.rehearsal, at: new Date().toISOString(), 사본, 화면, ...(o.랩DB !== undefined ? {랩DB: o.랩DB} : {})};
 await fs.writeFile(ctx.out + '/끝화면.json', JSON.stringify(rec, null, 1));
 if (!ctx.rehearsal) { await fs.mkdir(기록자리(ctx), {recursive: true}); await fs.writeFile(기록자리(ctx) + '/' + o.구간 + '.json', JSON.stringify(rec, null, 1)); }
 return rec;
}
export const 끝기록읽기 = async (dir, name) => fs.readFile(dir + '/' + name + '.json', 'utf8').then(JSON.parse, () => null);
export const 끝기록폴더 = 기록자리;
// 되살릴 화면과 지금 화면의 다른 곳(되살리기가 끝난 뒤의 판정과 계획이 같이 쓴다)
export function 화면다름(want, got) {
 const bad = [], same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
 const folder = u => u ? new URL(u).searchParams.get('folder') : null;
 if (want.url && got.url && folder(got.url) !== folder(want.url)) bad.push('열린 폴더 ' + folder(got.url));
 if (got.aux != null && !String(got.aux).startsWith('Codex')) bad.push('오른쪽 칸 앞 탭 ' + got.aux + '(Codex여야 한다)');
 if (!same(got.tabs, want.tabs) || got.active !== want.active) bad.push('탭 ' + (got.tabs ?? []).join(', ') + ' · 앞 ' + got.active);
 else if (want.tabPaths && got.tabPaths && (!same(got.tabPaths, want.tabPaths) || got.activeAt !== want.activeAt)) bad.push('탭의 파일 ' + got.tabPaths.join(', ') + ' · 앞 ' + got.tabPaths[got.activeAt]);
 if (want.active && Math.abs((got.scroll ?? 0) - want.scroll) >= 0.5) bad.push('앞 탭 굴린 자리 ' + got.scroll + 'px(끝 화면 ' + want.scroll + 'px)');
 if (Number.isFinite(want.tabsX) && Math.abs((got.tabsX ?? 0) - want.tabsX) >= 1) bad.push('탭 줄 옆 굴림 ' + Math.round(got.tabsX ?? 0) + 'px(끝 화면 ' + Math.round(want.tabsX) + 'px)');
 if (!same(got.open, want.open)) bad.push('펼친 폴더 ' + (got.open ?? []).join(' · ') + '(끝 화면 ' + (want.open ?? []).join(' · ') + ')');
 if ((got.scrollX ?? 0) > 0.5) bad.push('앞 탭 옆 굴림 ' + got.scrollX + 'px');
 if ((got.selected ?? null) !== (want.selected ?? null)) bad.push('탐색기에서 고른 행 ' + got.selected + '(끝 화면 ' + want.selected + ')');
 const wc = want.cxTop === undefined ? 0 : want.cxTop;   // cxTop이 없는 옛 기록은 0
 if (wc === null ? got.cxTop != null : got.cxTop == null || Math.abs(got.cxTop - wc) > 0.1) bad.push('Codex 대화 칸 굴린 값 ' + got.cxTop + '(끝 화면 ' + wc + ')');
 if (want.focus && got.focus !== want.focus) bad.push('입력 초점 ' + got.focus + '(끝 화면 ' + want.focus + ')');
 if (got.term !== want.term) bad.push('터미널 ' + (got.term ? '열림' : '닫힘'));
 else if (want.term && trimRows(got.termRows).join('\n') !== trimRows(want.termRows).join('\n')) bad.push('터미널의 보이는 줄 — 처음 다른 줄: ' + JSON.stringify(trimRows(got.termRows).find((r, i) => r !== trimRows(want.termRows)[i]) ?? '(줄 수)'));
 return bad;
}
// 랩 DB(07 wg-state.mjs dbRemove · dbBuild를 옮김): 랩 폴더의 .lab_connection.json과 그 컨테이너(라벨 hyd.practice.id = 연결 파일의 id — 랩 app/utils/db.py가 만든다)를 지우고,
// 앞 구간이 끝난 단계까지 python run.py <할 일> --no-open을 녹화 밖에서 이 PC의 파이썬으로 차례대로 친다(학생 화면이 아니다 — 기능 파일은 앞 구간 사본으로 되돌린 뒤라 그때와 같은 쿼리가 돈다).
// 다시 만들지 않는 때: 이 구간이 단계를 바꾸지 않고(표로 셈), 앞 단계가 「없음」이 아니면 컨테이너가 살아 있을 때 — 리허설이 같은 단계 안에서 넣은 것은 남는다(07과 같다, 의심되면 STEPS_REBUILD=1).
const PY = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../../../.venv314/Scripts/python.exe');   // 이 PC의 개발 파이썬(CLAUDE.md 6절)
const docker = (...a) => execFileSync('docker', a, {encoding: 'utf8'}).trim();
async function 랩DB맞추기(labDir, db, rebuild) {
 const conn = await fs.readFile(labDir + '/.lab_connection.json', 'utf8').then(JSON.parse, () => null);
 const alive = !!conn && docker('ps', '-q', '--filter', 'name=^/' + conn.container + '$') !== '';
 if (!db.바뀜 && !rebuild && (db.앞 === '없음' ? !conn : alive)) return false;
 if (conn) {
  if (docker('ps', '-a', '-q', '--filter', 'name=^/' + conn.container + '$')) {
   const label = docker('inspect', '--format', '{{index .Config.Labels "hyd.practice.id"}}', conn.container);
   if (label !== conn.id) throw Error('되살리기: 연결 파일과 랩 DB 컨테이너 라벨이 다름 — 지우지 않음: ' + conn.container + ' (촬영도구/단계조작.mjs)');
   docker('rm', '-f', '-v', conn.container);   // 익명 볼륨까지(CLAUDE.md 4절)
   if (docker('ps', '-a', '-q', '--filter', 'name=^/' + conn.container + '$')) throw Error('되살리기: 랩 DB 컨테이너가 지워지지 않음: ' + conn.container + ' (촬영도구/단계조작.mjs)');
  }
  await fs.rm(labDir + '/.lab_connection.json');
 }
 if (db.칠것.length && !(await fs.stat(PY).then(() => true, () => false))) throw Error('되살리기: 랩 DB를 다시 만들 파이썬이 없음 — ' + PY + ' (촬영도구/단계조작.mjs)');
 for (const cmd of db.칠것) {
  try { execFileSync(PY, ['run.py', cmd, '--no-open'], {cwd: labDir, env: {...process.env, PYTHONUTF8: '1'}, encoding: 'utf8', timeout: 180000}); }
  catch (e) { throw Error('되살리기: 녹화 밖 명령 python run.py ' + cmd + ' 실패(종료 ' + e.status + '): ' + String(e.stdout ?? '').slice(-300) + String(e.stderr ?? '').slice(-300) + ' (촬영도구/단계조작.mjs)'); }
 }
 return true;
}
const 파일넣기 = async (labDir, 사본, only = null) => {
 // only = 결과 파일만 사본과 같게 — 사본에 없는 파일(결과 화면이 없는 그래프 랩)은 다시 만든 명령이 새로 썼으면 지워 사본과 같게 둔다
 if (only) { for (const f of only) { const s = 사본 + '/output/' + f, d = labDir + '/output/' + f; if (await fs.stat(s).then(() => true, () => false)) await fs.copyFile(s, d); else await fs.rm(d, {force: true}); } return; }
 for (const d of await 랩쪽(labDir)) await fs.rm(labDir + '/' + d, {recursive: true, force: true});
 for (const d of await 랩쪽(labDir, 사본)) if (await 있음(사본 + '/' + d)) await fs.cp(사본 + '/' + d, labDir + '/' + d, {recursive: true});
};
// 되살리기(녹화 밖 — 녹화 시작 앞에 부른다). 계획 = 단계실행.mjs 되살림계획: {파일: {사본}, 화면: {화면} | null, 옛결과: {사본} | null}. 녹화 브라우저의 지금 페이지(ctx.p)에서 직접 하고 조작 기록에 남기지 않는다.
// 첫 페이지: 06-2 wo-reset.mjs의 차례 그대로 — 탭마다 왼쪽 끝으로 → 폴더 접고 끝 화면의 펼친 폴더를 얕은 것부터 → 편집기 모두 닫고 끝 화면 차례로 열고 앞 탭을 한 번 더 →
//   (STEPS_RETYPE=1이면) 터미널을 새로 열어 끝 화면의 명령을 학생 글자로 다시 친다 → 앞 탭을 끝 화면 px로 → 탭 줄 옆 굴림 값 → Codex를 앞 탭으로 → 입력 초점 → Codex 답을 끝까지 · 옆 굴림 0 · 대화 칸 값 → 견주기.
// 터미널은 기본으로 되살리지 않는다(지우고 다시 치면 줄이 어긋나게 그려졌다 — 06-2 2026-11-28) — 보이는 줄이 끝 화면과 다르면 멈추고, 다시 칠 때만 STEPS_RETYPE=1.
// 둘째 페이지(F5 앞 옛 결과 화면): 옛 화면을 낸 사본의 result.html · result.json으로 잠깐 바꿔 끼워 다시 읽고, 지금 파일로 되돌린다(그 구간의 F5가 새 결과를 읽는다).
// 랩 DB는 랩 파일을 되돌린 뒤 랩DB맞추기(위)로 앞 구간이 끝난 단계에 맞추고, 다시 만든 명령이 덮은 결과 파일은 사본으로 되돌린다.
// Codex 대화는 되살릴 수 없다(대화 하나로 이어진다) — 입력칸에 남은 글만 본다.
// 탐색기에서 고른 행 — 위 펼치기는 접기 화살표 쪽(x+30)을 눌러 폴더를 펴기만 하고 행을 고르지 않는다. 끝 화면에서 폴더 행이 골라져 있었으면 그 행의 이름을 눌러 고르고,
//   누르면 펴짐이 바뀌므로 끝 화면과 다르면 한 번 더 누른다(하위 폴더의 펴짐은 VS Code가 기억한다). 파일 행은 누르면 탭이 열리므로 맞추지 않는다(견주기가 다름으로 낸다).
async function 고른폴더맞추기(p, st) {
 const want = st.selected ?? null;
 const row = () => p.evaluate(want => { const path = []; let hit = null, now = null;
  for (const e of [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].sort((a, b) => a.dataset.index - b.dataset.index)) { const l = Number(e.getAttribute('aria-level')); path.length = l - 1; path[l - 1] = e.querySelector('.label-name')?.textContent.trim(); const k = path.slice(0, l).join('/');
   if (e.classList.contains('selected')) now = k;
   if (k === want) { const b = e.querySelector('.label-name').getBoundingClientRect(); hit = {x: b.x + b.width / 2, y: b.y + b.height / 2, folder: e.hasAttribute('aria-expanded'), open: e.getAttribute('aria-expanded') === 'true'}; } }
  return {hit, now}; }, want);
 let r = await row();
 if (!want || r.now === want) return;
 if (!r.hit) throw Error('되살리기: 끝 화면에서 고른 행 ' + want + '이 탐색기에 없음 (촬영도구/단계조작.mjs)');
 if (!r.hit.folder) return;
 const open = (st.open ?? []).includes(want);
 for (let k = 0; k < 2; k++) { await p.mouse.click(r.hit.x, r.hit.y); await p.waitForTimeout(500); r = await row(); if (r.hit?.open === open) break; }
 if (r.now !== want || r.hit?.open !== open) throw Error('되살리기: 탐색기에서 ' + want + '을 고르고 펴짐을 끝 화면대로 두지 못함 (촬영도구/단계조작.mjs)');
}
export async function 되살리기(ctx, plan, o) {
 const p = ctx.p, wait = ms => p.waitForTimeout(ms);
 await 파일넣기(o.labDir, plan.파일.사본);
 if (plan.랩DB && !plan.랩DB.쓰지않음) await 랩DB맞추기(o.labDir, plan.랩DB, o.rebuild) && await 파일넣기(o.labDir, plan.파일.사본, ['result.html', 'result.json']);   // 다시 만든 명령이 결과 파일을 덮었으니 사본으로
 if (plan.옛결과) {
  await 파일넣기(o.labDir, plan.옛결과.사본, ['result.html', 'result.json']);
  await p.reload({waitUntil: 'load'}); await p.evaluate(y => scrollTo(0, y), plan.옛결과.화면?.scrollY ?? 0); await wait(500);
  await 파일넣기(o.labDir, plan.파일.사본, ['result.html', 'result.json']);
  return {옛결과: await p.title()};
 }
 if (!plan.화면) return {};
 const st = plan.화면.화면;
 if (new URL(p.url()).searchParams.get('folder') !== new URL(st.url).searchParams.get('folder')) { await p.goto(await folderUrl(o.labDir), NAV); await p.waitForSelector('.monaco-workbench', {timeout: 60000}); await wait(6000); }
 await trustFolder(p); await showCodex(p);
 const all = (await fs.readdir(o.labDir, {recursive: true})).map(f => f.replace(/\\/g, '/')).filter(f => !f.includes('__pycache__'));
 const rel = (name, i) => { if (st.tabPaths?.[i]) return st.tabPaths[i]; const h = all.filter(f => f.split('/').pop() === name); if (h.length !== 1) throw Error('되살리기: 탭 「' + name + '」의 파일이 ' + h.length + '개 (촬영도구/단계조작.mjs)'); return h[0]; };
 for (const [i, name] of (await p.evaluate(() => [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent))).entries()) {   // 닫기 전에 옆으로 굴린 탭은 왼쪽 끝으로(VS Code는 닫은 파일의 굴린 자리를 기억한다)
  const t = await p.evaluate(n => { const e = document.querySelectorAll('.tabs-container .tab')[n]; e?.scrollIntoView({inline: 'center', block: 'nearest'}); const b = e?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height / 2}; }, i);
  if (!t) continue; await p.mouse.click(t.x, t.y); await wait(400);
  if (await p.evaluate(edScrollX) <= 0.5) continue;
  const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.part.editor .editor-instance')].map(x => x.querySelector('.editor-scrollable').getBoundingClientRect()).find(r => r.width > 0); return {x: b.x + 200, y: b.y + 40}; });
  await p.mouse.click(e.x, e.y); await p.keyboard.press('Home'); await wait(400);
  if (await p.evaluate(edScrollX) > 0.5) throw Error('되살리기: 탭 ' + name + '을 왼쪽 끝으로 되돌리지 못함 (촬영도구/단계조작.mjs)');
 }
 await palette(p, 'File: Collapse Folders in Explorer');   // 펼친 폴더를 먼저 — 탭을 연 뒤에 접으면 앞 탭 행이 골라진 표시가 사라진다
 const 폴더펴기 = async () => {
  for (const f of st.open ?? []) {
   const parts = f.split('/'), r = await p.evaluate(({name, level}) => { const e = [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].find(x => x.getAttribute('aria-level') === String(level) && x.querySelector('.label-name')?.textContent.trim() === name); if (!e) return null; const b = e.getBoundingClientRect(); return {x: b.x + 30, y: b.y + b.height / 2, open: e.getAttribute('aria-expanded') === 'true'}; }, {name: parts.at(-1), level: parts.length});
   if (!r) throw Error('되살리기: 탐색기에 폴더 ' + f + '가 없음 (촬영도구/단계조작.mjs)');
   if (!r.open) { await p.mouse.click(r.x, r.y); await wait(500); }
  }
 };
 await 폴더펴기();
 await palette(p, 'View: Close All Editors');
 for (const [i, name] of st.tabs.entries()) await palette(p, rel(name, i), true);
 if (st.active) await palette(p, rel(st.active, st.activeAt), true);   // 앞 탭을 한 번 더 불러 앞에 둔다(마지막에 새로 열면 탭 차례가 바뀐다)
 if ((await p.evaluate(첫페이지읽기)).open.some(f => !(st.open ?? []).includes(f))) {   // 파일을 열면 탐색기가 그 파일의 폴더를 저절로 편다 — 끝 화면에서 접혀 있던 폴더를 도로 접고, 앞 탭 파일을 다시 고른다(6회차 sd-03a, 2026-12-24)
  await palette(p, 'File: Collapse Folders in Explorer'); await 폴더펴기(); await palette(p, 'File: Reveal Active File in Explorer View');
 }
 if (o.retype && st.term) {   // 터미널을 닫고 새로 열어 끝 화면에 보이던 명령을 차례대로 다시 친다. 첫 실행 꼴(「결과: output/result.html」만)이면 output/을 지우고 친 뒤 파일을 사본으로 되돌린다
  const rows = () => p.evaluate(() => [...document.querySelectorAll('.terminal-wrapper .xterm-rows:not(.terminal-sticky-scroll *) > div')].map(d => d.textContent.replace(/\u00a0/g, ' ').trimEnd()).filter(Boolean));
  const idle = r => r.length > 0 && r.at(-1).endsWith(o.prompt);
  const cmds = (st.termRows ?? []).map(l => { const i = l.indexOf(o.prompt); return i >= 0 ? l.slice(i + o.prompt.length).trim() : ''; }).filter(Boolean);
  if (!cmds.length && st.cmd) cmds.push(st.cmd);   // 출력이 길어 친 명령이 화면 밖으로 밀린 끝 화면 — 끝화면.json의 cmd에 적힌 명령을 친다(5회차 ha-08d, 2026-12-23)
  if (!cmds.length && (st.termRows ?? []).length > 1) throw Error('되살리기: 끝 화면의 터미널에 출력은 있는데 친 명령이 보이지 않음 — ' + '_단계/끝화면/<구간>.json의 「cmd」에 그 명령을 적고 다시 부른다 (촬영도구/단계조작.mjs)');
  await palette(p, 'Terminal: Kill All Terminals'); await wait(1200); await palette(p, 'Terminal: Create New Terminal');
  for (let k = 0; !idle(await rows()); k++) { if (k >= 40) throw Error('되살리기: 새 터미널의 프롬프트가 뜨지 않음 (촬영도구/단계조작.mjs)'); await wait(500); }
  if ((st.termRows ?? []).some(l => l.trimEnd() === '결과: output/result.html')) await fs.rm(o.labDir + '/output', {recursive: true, force: true});
  for (const cmd of cmds) {
   const t = await p.evaluate(() => { const b = document.querySelector('.terminal-wrapper .xterm-screen')?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height - 8}; });
   await p.mouse.click(t.x, t.y); await wait(300); await focusedIn(p, 'terminal', '되살리기 ' + cmd);
   const n0 = (await rows()).length; await p.keyboard.type(cmd, {delay: 30}); await wait(300); await focusedIn(p, 'terminal', '되살리기 Enter'); await p.keyboard.press('Enter');
   for (let k = 0; ; k++) { const r = await rows(); if (idle(r) && r.length > n0) break; if (k >= 120) throw Error('되살리기: ' + cmd + '이 60초 안에 끝나지 않음 (촬영도구/단계조작.mjs)'); await wait(500); }
  }
  await 파일넣기(o.labDir, plan.파일.사본);
 }
 if (st.active) {   // 앞 탭을 끝 화면 px로 — 편집기는 휠 한 번에 50px씩 굴러 맨 위에서 휠 10씩 맞춘다
  const e = await p.evaluate(() => { const b = [...document.querySelectorAll('.editor-instance')].map(x => x.getBoundingClientRect()).find(r => r.width > 0); return {x: b.x + 300, y: b.y + 200}; });
  await p.mouse.click(e.x, e.y); await focusedIn(p, 'editor', '되살리기 앞 탭 맨 위로'); await p.keyboard.press('Control+Home'); await wait(300);
  const now = () => p.evaluate(() => -parseFloat([...document.querySelectorAll('.part.editor .editor-instance')].find(x => x.getBoundingClientRect().width > 0).querySelector('.lines-content').style.top));
  for (let k = 0; k < 80; k++) { const d = st.scroll - await now(); if (Math.abs(d) < 0.5) break; await p.mouse.wheel(0, Math.sign(d) * 10); await wait(250); }
 }
 if (Number.isFinite(st.tabsX)) { await p.evaluate(v => { document.querySelector('.part.editor .tabs-container').scrollLeft = v; }, st.tabsX); await wait(500); }   // 탭 줄 위 휠은 50px씩이라 값을 넣는다
 await 고른폴더맞추기(p, st);
 await showCodex(p);
 if (st.focus === 'codex') {   // 초점 먼저(Codex 입력칸을 누르면 대화 칸이 1px 내려간다), 그다음 대화 칸 값
  for (const f of p.frames()) { if (f === p.mainFrame()) continue; try { const l = f.locator('[contenteditable=true]'); if (await l.count() && await l.first().isVisible()) { await l.first().click(); break; } } catch (e) { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; } }
  await wait(400);
 } else if (st.focus === 'terminal') {
  const t = await p.evaluate(() => { const b = document.querySelector('.terminal-wrapper .xterm-screen')?.getBoundingClientRect(); return b && {x: b.x + b.width / 2, y: b.y + b.height - 8}; });
  if (!t) throw Error('되살리기: 끝 화면의 초점이 터미널인데 터미널이 없음 (촬영도구/단계조작.mjs)'); await p.mouse.click(t.x, t.y); await wait(300);
 }
 const a = await p.evaluate(() => { const b = document.querySelector('.part.auxiliarybar').getBoundingClientRect(); return {x: b.x + b.width / 2, y: b.y + b.height * 0.5}; });
 await p.mouse.move(a.x, a.y); for (let k = 0; k < 12; k++) { await p.mouse.wheel(0, 3000); await wait(150); }
 for (const f of p.frames()) if (f !== p.mainFrame()) await f.evaluate(v => { for (const e of document.querySelectorAll('*')) { if (e.scrollLeft > 0) e.scrollLeft = 0; if (v !== null && getComputedStyle(e).flexDirection === 'column-reverse' && e.scrollHeight > e.clientHeight + 2) e.scrollTop = v; } }, st.cxTop ?? null).catch(e => { if (!/detached|destroyed|closed|navigat/i.test(String(e?.message ?? e))) throw e; });
 await wait(300);
 return {};
}
