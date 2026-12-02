// 구간 모듈의 정적 검사 — 녹화 브라우저 · 웹 VS Code · Codex 없이, 구간 모듈(segs/<접두>-*.mjs)을 화면 없이 한 번 돌려 큐와 구절을 큐 파일과 견준다.
// 언제: 대본을 고쳐 큐 파일을 다시 만든 뒤 · 구간 모듈이나 쓰면서 말하기의 짝(ALONG)을 고친 뒤 · 리허설(run.sh dry) 앞에. 리허설을 대신하지 않는다 — 화면의 대상(줄 · 답 · 카드)이 실제로 있는지는 리허설만 본다.
// 사용(이 폴더에서): node 구간검사.mjs <접두 wo | wg | wv> [구간 이름 …]        예: node 구간검사.mjs wo      node 구간검사.mjs wg wg-04b.mjs
// 보는 것(하나라도 걸리면 그 구간 · 큐 id를 대고 종료 코드 1):
//  ① 큐 파일(LABS의 cues)의 구간마다 모듈 파일(segs/<구간>.mjs)이나 단계표의 그 구간(편 폴더 합성/*/단계표.md의 「### 구간 <구간>」 — 꼴은 단계실행.mjs 머리말)이 있고,
//     모듈이 부르는 큐가 그 구간의 큐와 차례까지 같다(빠진 큐 · 남는 큐 · 다른 구간의 큐). 단계표의 구간은 단계실행.mjs의 계획() · 정의풀기()로 본다(녹화 · 리허설이 쓰는 셈 그대로 —
//     단계 · 대상 꼴, 큐 차례, 구절 차례, 부탁 조각 · 말 안에 드는지, 표가 부르는 그림 · 글상자 정의와 그 칸 이름 · 줄 수). 모듈과 단계표가 둘 다 있으면 둘 다 본다.
//  ② 조작을 거는 구절(at · atPhrase · 명령을 치는 구절 · 기다림 말의 at)이 그 큐의 글에 차례대로 있다.
//  ③ 쓰면서 말하는 큐: 부탁 글이 대본 「부탁 글」에 있고 줄바꿈이 없으며, 짝의 끝 글이 부탁 글에 차례대로 있고(조각을 이은 글 = 부탁 글), 글이 말 안에 다 들어간다(음성이 있으면 그 길이 · 말 시각, 없으면 글자 수 어림 —
//     녹화는 말 없이 찍어 이것을 보지 않으므로 여기와 리허설이 미리 보고, 음성을 산 뒤에는 합칠 때 맞추기가 다시 판정한다).
//  ④ 모듈이 공용 모듈에 없는 이름을 부르지 않는다(오타).
//  ⑤ 녹화 제어(ctrl.mjs)는 큐 글을 촬영/vscode/의 모든 *_큐.json에서 id로 찾는다 — 모듈이 부르는 큐가 다른 큐 파일에 다른 글로 또 있으면(녹화가 그 큐에서 멈춘다) 그 파일을 댄다.
// 모듈이 `export const MANUAL = '까닭'`을 내면 이 도구로 찍지 않는 구간(작업자 화면 녹화)으로 적고 큐를 견주지 않는다.
// 하는 법: 구간 모듈이 불러오는 공용 모듈(<접두>-common.mjs · lab-common.mjs)을 기록만 하는 대역으로 바꿔 끼워 모듈을 돌린다. 화면을 재는 조작은 아무 일도 하지 않고, 큐 · 구절 · 부탁만 실제 값으로 적힌다.
// 쓰이지 않는 옛 모듈(큐 파일에 없는 구간 파일)은 목록으로 알린다 — 지울 것.
import fs from 'node:fs';
import path from 'node:path';
import {registerHooks} from 'node:module';
import {fileURLToPath, pathToFileURL} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)).replace(/\\/g, '/'), SEGS = HERE + '/segs/';
const [pre, ...only] = process.argv.slice(2);
if (!/^(wo|wg|wv)$/.test(pre ?? '')) { console.error('쓰는 법: node 구간검사.mjs <wo | wg | wv> [구간 파일 이름 …]'); process.exit(2); }
const REAL = {lab: await import(pathToFileURL(SEGS + 'lab-common.mjs').href), ep: await import(pathToFileURL(SEGS + pre + '-common.mjs').href)};
const STEP = await import(pathToFileURL(HERE + '/단계실행.mjs').href);   // 단계표 읽기 · 계획(대역을 끼우기 전에 진짜 공용 모듈로 불러 둔다)
const {LABS, cutPairs, alongFit, SAY_MS} = REAL.lab;
const cueFile = HERE + '/../' + LABS[pre].cues, CUES = JSON.parse(fs.readFileSync(cueFile, 'utf8')).cues, TEXT = Object.fromEntries(CUES.map(q => [q.id, q.text]));
// 녹화 제어가 큐 글을 찾는 자리(ctrl.mjs cueText와 같다): 촬영/vscode/의 모든 *_큐.json — id마다 [파일, 글] 목록
const ALL = new Map(); for (const f of fs.readdirSync(HERE + '/..').filter(f => f.endsWith('_큐.json'))) for (const q of JSON.parse(fs.readFileSync(HERE + '/../' + f, 'utf8')).cues ?? []) (ALL.get(q.id) ?? ALL.set(q.id, []).get(q.id)).push([f, q.text]);
const AUDIO = HERE + '/../음성/', MARKS = JSON.parse(fs.readFileSync(HERE + '/config.json', 'utf8')).work;

// ── 기록: 모듈이 부른 큐와 구절 ──
let log = [], bad = [];
const cue = (id, kind = 'say') => { const q = {id, kind, phrases: []}; log.push(q); return q; };
const phrase = p => { if (typeof p === 'string') (log.at(-1) ?? cue('(큐 밖)')).phrases.push(p); };
const atPh = p => { if (typeof p === 'string') { phrase(p); log.at(-1).atFirst = log.at(-1).phrases.length === 1; } };   // 큐의 at 구절 — 녹화 제어처럼 그 구절의 머리부터 다음 구절을 찾는다(같은 구절로 시작하는 쓰면서 말하기가 그 자리를 다시 쓴다)
// 무엇을 불러도 받아 주는 값(화면에서 잰 상자 · 줄 번호 대신) — 속성 · 부르기 · 펼치기 · 셈 모두 된다
const any = () => new Proxy(function () {}, {
 get: (_, k) => k === 'then' ? undefined : k === Symbol.toPrimitive ? () => 1 : k === Symbol.iterator ? function* () { yield any(); yield any(); yield any(); } : k === 'length' ? 3 : k === 'at' || k === 'map' || k === 'filter' || k === 'slice' ? () => any() : any(),
 apply: () => any(),
});
const ctxOf = () => ({rehearsal: true, silent: false, cueId: null, prev: null, out: MARKS, audio: AUDIO, sleep: async () => {}, serial: async () => any(), p: any(), draw: any(), fs: any(), begin: async () => {}, waitFor: async () => {},
 cueText: async id => ({text: TEXT[id] ?? ''}), anchor: () => ({}), settle: async () => null, rec: () => 0,
 async say(id, fn, opt = {}) { cue(id); this.cueId = id; if (opt.at != null) atPh(opt.at); if (fn) await fn(); }});
const runSay = async (ctx, id, fn, at, kind) => { cue(id, kind); ctx.cueId = id; if (at != null) atPh(at); if (fn) await fn(); };

// ── 대역: 이름마다 기록하는 것만 손으로 정하고, 나머지 함수는 아무 일도 하지 않는다. 값(표 · 그림 정의)은 진짜를 그대로 준다 ──
const PURE = new Set(['runSteps', 'node', 'edgeText', 'verdict', 'verdictSub', 'h3', 'label', 'termRow', 'guideDef', 'askNo', 'asksIn', 'cutPairs', 'alongFit', 'cueKey', 'labOf', 'P', 'PE', 'E', 'N', 'all', 'pause', 'TOPS', 'predFig']);
const along = (id, no, text, pairs) => { log.at(-1).along = {no, text, pairs}; for (const [p] of pairs) phrase(p); };
const OVER = {
 lab: {
  atPhrase: async (ctx, p) => phrase(p),
  askAlong: async (c, ctx, text, pairs, send) => { along(ctx.cueId, null, text, pairs); return send ? null : null; },
  waitLines: async (ctx, since, ids) => { for (const id of ids) cue(id, 'wait'); return []; },
  pre: async () => {},   // 녹화 전 시작 상태 확인 · 맞춤(큐 밖)은 화면이 있어야 해서 돌리지 않는다
 },
 wo: {
  seg: (name, o, body) => async ctx => { await body(any(), ctx, any()); return {segment: 'wo-' + name}; },
  say: async (ctx, id) => { cue(id); },
  along: async (c, ctx, id) => { const spec = REAL.ep.ALONG[id]; cue(id); if (!spec) { bad.push(id + ': ALONG 표에 없는 큐'); return null; } const text = REAL.ep.askNo(spec[0]); along(id, spec[0], text, cutPairs(id, text, spec[1])); return null; },
  always: (c, ctx, id, fn = null, at = null) => runSay(ctx, id, fn, at, 'always'),
  waitSay: async (c, ctx, since, id, fn = null, at = null) => { await runSay(ctx, id, fn, at, 'wait'); return true; },
  waitFor: async (c, ctx, since, waits = [], lines = []) => { for (const [id, fn, at] of waits) await runSay(ctx, id, fn ?? null, at ?? null, 'always'); for (const id of lines) cue(id, 'wait'); return {}; },
  py: async (c, ctx, name, p = null, enter = null) => { phrase(p); phrase(enter); if (!REAL.ep.TITLE[name]) bad.push(ctx.cueId + ': TITLE 표에 없는 명령 python run.py ' + name); },
  command: async (c, ctx, cmd, p = null, enter = null) => { phrase(p); phrase(enter); },
  send: async (c, ctx, p = null) => { phrase(p); return null; },
  sentAt: async (ctx, id) => { if (!TEXT[id]) bad.push('sentAt: 큐 파일에 없는 큐 ' + id); return null; },
  noteUp: async (c, key) => { if (!REAL.ep.NOTE[key]) bad.push('NOTE 표에 없는 글상자 ' + key); },
  noteIn: async (ctx, key) => { if (!REAL.ep.NOTE[key]) bad.push('NOTE 표에 없는 글상자 ' + key); },
  note: async (c, key) => { if (!REAL.ep.NOTE?.[key]) bad.push('NOTE 표에 없는 글상자 ' + key); },
  cx: async (c, ctx, key) => { if (!REAL.ep.FIND[key]) bad.push((ctx.cueId ?? '(시작 확인)') + ': FIND 표에 없는 ' + key); return any(); },
  cxMark: async (c, ctx, key) => { if (!REAL.ep.FIND[key]) bad.push(ctx.cueId + ': FIND 표에 없는 ' + key); return any(); },
  cxRows: async (c, ctx, key) => { if (!REAL.ep.FIND[key]) bad.push(ctx.cueId + ': FIND 표에 없는 ' + key); },
  linesHas: async (ctx, rel, pred) => { const r = await REAL.ep.linesHas(ctx, rel, pred).catch(() => []); return r.length ? r : [1]; },
  dataRows: async rel => REAL.ep.dataRows(rel).catch(() => ({head: 1, first: 2, last: 2})),
 },
 // 07 · 06-1의 구간 틀은 표(spec)라서 조작을 돌리지 않고 표만 읽는다(아래 walk)
 wg: {seg: spec => async ctx => walk(ctx, spec), along: (no, cuts) => ({__along: [no, cuts]})},
 // 06-1은 구간마다 손으로 짠 모듈이다(ctx.say를 바로 부른다). 시작 확인(lab-common pre)과 구간 끝(seam) · 녹화 전 화면 맞춤(settle)은 화면이 있어야 해서 돌리지 않는다
 wv: {seam: async () => null, settle: async () => {}},
};
// 표로 적은 구간(wg · wv): cues의 한 칸 = {id} · {id, at, steps: [[구절 | null | END, 조작], …]} · {id, wait: true}(답이 늦을 때만 하는 말) · {hold: {lines: [큐 …]}} · {do}
async function walk(ctx, spec) {
 for (const q of spec.cues ?? []) {
  if (q.hold) { for (const id of q.hold.lines ?? []) cue(id, 'wait'); continue; }
  if (!q.id) continue;
  cue(q.id, q.wait ? 'wait' : q.always ? 'always' : 'say'); if (q.at != null) atPh(q.at);
  for (const [p, op] of q.steps ?? []) {
   if (typeof p === 'string') phrase(p);
   if (op?.__along) { const [no, cuts] = op.__along, text = REAL.ep.askNo(no); if (typeof p === 'string') bad.push(q.id + ': 쓰면서 말하기 걸음에는 구절을 주지 않는다([null, along(…)]) — askAlong이 첫 구절을 스스로 기다린다'); along(q.id, no, text, cutPairs(q.id, text, cuts)); }
  }
 }
 return {segment: spec.name};
}
const KEYS = {lab: Object.keys(REAL.lab), ep: Object.keys(REAL.ep)};
globalThis.__segcheck = (which, name) => {
 const real = REAL[which][name], over = (which === 'lab' ? OVER.lab : OVER[pre])[name];
 if (over) return over;
 if (typeof real !== 'function' || PURE.has(name)) return real;
 return (...a) => Promise.resolve(any());
};
const STUB = which => KEYS[which].map(k => k === 'default' ? '' : `export const ${k} = globalThis.__segcheck('${which}', '${k}');`).join('\n');
registerHooks({
 resolve(spec, context, next) {
  const from = context.parentURL ?? '';
  if (from.includes('/segs/') && !/-common\.mjs|lab-common\.mjs|-state\.mjs/.test(from)) {
   if (spec === './lab-common.mjs') return {url: 'segcheck:lab', shortCircuit: true};
   if (spec === './' + pre + '-common.mjs') return {url: 'segcheck:ep', shortCircuit: true};
  }
  return next(spec, context);
 },
 load(url, context, next) { return url.startsWith('segcheck:') ? {format: 'module', source: STUB(url.slice(9)), shortCircuit: true} : next(url, context); },
});

// ── 단계표: 편 폴더(촬영/vscode/합성/*/단계표.md)의 구간 → [표 파일] (표를 읽지 못하면 그 파일:줄을 대며 걸린다) ──
const TABLES = new Map(), tableBad = [], COMP = HERE + '/../합성';
for (const d of fs.existsSync(COMP) ? fs.readdirSync(COMP) : []) {
 const f = COMP + '/' + d + '/단계표.md'; if (!fs.existsSync(f)) continue;
 try { const t = STEP.표읽기(f); for (const name of t.segs.keys()) (TABLES.get(name) ?? TABLES.set(name, []).get(name)).push({f, t, rel: '합성/' + d + '/단계표.md'}); }
 catch (e) { if (!(e instanceof STEP.표오류)) throw e; tableBad.push('✗ 합성/' + d + '/단계표.md: ' + e.message.split('\n').join(' / ')); }
}
// 녹화 · 리허설과 같은 셈: 계획()(단계 · 대상 · 큐 · 구절 · 부탁) 뒤 정의풀기()(표가 부르는 그림 · 글상자 정의가 모듈에 있는지, 칸 이름 · 줄 수가 정의에 맞는지)
const tableCheck = name => Promise.all((TABLES.get(name) ?? []).map(async ({t, rel}) => {
 try { const P = await STEP.정의풀기(STEP.계획(t, name)); return {ok: true, line: `단계표 ${rel} — ${P.mode} · 줄 ${P.rows.length} · 말 덩이 ${P.groups.filter(g => g.kind === 'say').length} · 부탁 ${P.aiRequests} · 그림 ${Object.keys(P.pens).length} · 글상자 ${Object.keys(P.notes).length}`}; }
 catch (e) { if (!(e instanceof STEP.표오류)) throw e; return {ok: false, line: `단계표 ${rel}: ` + e.message.split('\n').join('\n      ')}; }
}));

// ── 구간마다 돌리고 견준다 ──
const bySeg = new Map(); for (const q of CUES) (bySeg.get(q.segment) ?? bySeg.set(q.segment, []).get(q.segment)).push(q.id);
const audioOf = id => REAL.lab.말시각읽기(MARKS, AUDIO, id, TEXT[id]);
let fails = tableBad.length, alongN = 0, cueN = 0, manual = 0, tabled = 0; const lines = [...tableBad];
for (const [seg, want] of bySeg) {
 if (only.length && !only.includes(seg)) continue;
 const errs = []; log = []; bad = [];
 const tc = await tableCheck(seg.replace(/\.mjs$/, '')); tabled += tc.length ? 1 : 0;
 if (!fs.existsSync(SEGS + seg)) {   // 모듈이 없으면 단계표로 찍는 구간이다
  if (!tc.length) { fails++; lines.push(`✗ ${seg}: 모듈 파일도 단계표의 구간도 없음 — 큐 ${want.join(' ')}`); continue; }
  if (tc.some(x => !x.ok)) fails++;
  lines.push(...tc.map(x => (x.ok ? '✓ ' : '✗ ') + seg + '  ' + x.line)); continue;
 }
 const tail = tc.map(x => (x.ok ? '  ✓ ' : '  ✗ ') + seg + '  ' + x.line), tableFail = tc.some(x => !x.ok);   // 모듈 줄 뒤에 찍는다
 try {
  const m = await import(pathToFileURL(SEGS + seg).href + '?check');
  if (typeof m.MANUAL === 'string') { manual++; lines.push(`⊘ ${seg}  ${want.join(' ')} — 이 도구로 찍지 않는 구간: ${m.MANUAL}`, ...tail); if (tableFail) fails++; continue; }
  if (typeof m.default !== 'function') throw Error('export default가 구간 함수가 아님');
  await m.default(ctxOf());
 } catch (e) { errs.push('모듈이 돌다 멈춤 — ' + String(e?.message ?? e).split('\n')[0]); }
 errs.push(...bad);
 const got = log.filter(q => q.id !== '(큐 밖)').map(q => q.id);
 if (log.some(q => q.id === '(큐 밖)' && q.phrases.length)) errs.push('큐 밖에서 구절을 씀: ' + log.find(q => q.id === '(큐 밖)').phrases.join(' / '));
 if (got.join(' ') !== want.join(' ')) errs.push('큐가 큐 파일과 다름 — 큐 파일: ' + want.join(' ') + ' / 모듈: ' + (got.join(' ') || '(없음)'));
 for (const q of log) {
  const text = TEXT[q.id]; if (!text) { if (q.id !== '(큐 밖)') errs.push(q.id + ': 큐 파일에 없는 큐'); continue; }
  const other = (ALL.get(q.id) ?? []).filter(([, t]) => t !== text); if (other.length) errs.push(q.id + ': 다른 큐 파일에 다른 글로 또 있음(녹화가 이 큐에서 멈춘다) — ' + other.map(([f]) => f).join(' · '));
  cueN++; let from = 0;
  for (const [k, p] of q.phrases.entries()) { const i = text.indexOf(p, from); if (i < 0) { errs.push(q.id + ': ' + (text.includes(p) ? '앞 구절보다 앞에 있는 구절' : '큐 글에 없는 구절') + ' — 「' + p + '」'); break; } from = k === 0 && q.atFirst ? i : i + p.length; }
  if (q.along) {
   alongN++; const {text: ask, pairs, no} = q.along;
   if (/[\r\n]/.test(ask)) errs.push(q.id + ': 부탁 ' + (no ?? '') + ' 글에 줄바꿈이 있음 — Codex 입력칸이 Enter로 읽어 보낸다');
   if (pairs.map(x => x[1]).join('') !== ask) errs.push(q.id + ': 조각을 이은 글이 부탁 글과 다름');
   const a = audioOf(q.id), dur = a?.dur ?? text.length * SAY_MS, fit = alongFit({text, dur, marks: a?.marks ?? null, from: 0}, pairs);
   if (fit.error) errs.push(q.id + ': ' + fit.error);
   else if (fit.spare < 0) errs.push(q.id + ': 글이 말 끝까지 다 들어가지 못함 — 말 ' + (dur / 1000).toFixed(1) + '초' + (a ? '' : '(어림)') + ', 글이 끝나는 때 ' + (fit.end / 1000).toFixed(1) + '초');
   else lines.push(`    ${q.id} 부탁 ${no ?? ''} ${[...ask].length}자 · 조각 ${pairs.length} · 말 ${(dur / 1000).toFixed(1)}초${a ? (a.marks ? '(음성 · 말 시각)' : '(음성 — 말 시각 없음, 글자 비율로 셈)') : '(어림 — 음성 없음)'} · 가장 늦는 조각 ${(Math.max(0, fit.late) / 1000).toFixed(1)}초 · 다 쓴 뒤 남는 말 ${(fit.spare / 1000).toFixed(1)}초`);
  }
 }
 if (errs.length) { fails++; lines.push(`✗ ${seg}`, ...errs.map(e => '    ' + e)); } else lines.push(`✓ ${seg}  ${want.join(' ')}`);
 if (tableFail && !errs.length) fails++;
 lines.push(...tail);
}
const stale = fs.readdirSync(SEGS).filter(f => new RegExp('^' + pre + '-\\d').test(f) && !bySeg.has(f));
console.log(lines.join('\n'));
if (stale.length) console.log('큐 파일에 없는 옛 구간 파일(지울 것): ' + stale.join(' '));
console.log(`${path.basename(cueFile)} — 구간 ${only.length || bySeg.size} · 본 큐 ${cueN}/${CUES.length} · 쓰면서 말하는 큐 ${alongN} · 손 녹화 구간 ${manual} · 단계표로 본 구간 ${tabled} · 걸린 구간 ${fails}`);
process.exit(fails || (stale.length && !only.length) ? 1 : 0);
