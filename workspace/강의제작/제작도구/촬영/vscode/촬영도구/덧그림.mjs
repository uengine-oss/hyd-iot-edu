// 그리는 쪽 — 펜 그림 · 글상자 · 강조를 녹화와 같은 화면 값(config.json viewport)의 headless Chromium에서 draw.mjs로 그려, 시각마다 투명 PNG로 남긴다.
// 녹화 브라우저 · 서버 없이 이 PC의 Playwright로 돈다(넘김그림.mjs와 같은 길). 얹기.py(말 없이 찍은 take에 그림 얹기)와 덧그림.py(이미 낸 take의 그림 고치기)가 일감 json을 써서 부르고, 사람이 직접 부르지 않는다.
//   node 덧그림.mjs <일감.json>
//   node 덧그림.mjs --정의 <모듈>#<이름>   → 정의의 id · 칸 id들 · 정의 전체(def)
//   node 덧그림.mjs --지문                 → 그림을 정하는 코드만, 몫마다: 페이지에 넣는 함수(drawInPage · measureInPage · installPointerInPage)와 replayOps의 글, STYLE,
//                                          replay 갈래 replaySteps, 이 파일의 나머지 주석 뺀 글 self(draw.mjs · ui.mjs · hl.mjs의 다른 곳 — 녹화 제어 — 을 고쳐도 지문이 그대로다.
//                                          얹기.py는 모두, 덧그림.py는 replay 몫을 빼고 입력 지문에 넣는다 — 얹기.py page_digest)
// 일감 = {out: 폴더, fps, store: 그림 보관함 폴더, par?: 함께 띄울 브라우저 수, tracks: [{name, kind: 'pen' | 'note' | 'mark' | 'layer' | 'replay' | 'pointer', def?: '<segs/ 모듈>#<정의 이름>', ops: [{t, …}], frames: [ms …]}]}
//   replay 갈래(얹기.py) = {timing: take의 timing.json, replay: 그 기록을 다시 그릴지, extra: [{t, id, shape, rects(프레임 px)} | {t, id, unmark: true} | {t, clear: [강조 번호 …]}]}
//   — 기록은 draw.mjs replayOps(timing)가 drawInPage 인자로 바꾼 것을 그대로 부른다(그림 한 장은 arg.file을 timing.json 폴더 기준으로 읽어 arg.src = data URL). 녹화 전에 띄운 그림(날짜 시각)은
//   start를 빼 음수 시각으로 둔다. extra는 짚기(편 폴더 짚기.json — 얹기.py가 글 지도로 찾은 상자)의 강조이고, clear는 짚기가 시작하며 걷는 녹화 강조(timing.json highlights 번호)다 —
//   걷은 강조의 기록된 끝은 건너뛴다.
// - 그리기: op마다 draw.mjs drawInPage를 녹화 때와 같은 인자로 부르고, 그 op가 만든 움직임(Web Animations — 판이 서서히 나타남 · 한 획씩 긋기 · 글이 왼쪽부터 드러남 · 고리 ·
//   걷힘 · 강조가 칠해짐 · 강조가 사라짐)을 멈춰 둔 채 한 시계에서 시각을 옮겨 가며 찍는다(움직임마다 「시각 − 그 op의 시각」에 둔다 — 1µs 단위로 맞춘다). 그래서 긋는 움직임까지 녹화와 같은
//   차례 · 시간으로 나오고, 앞 강조가 사라지는 동안 새 강조가 칠해지는 것처럼 겹친 움직임도 녹화처럼 함께 움직인다.
// - 찍는 때: op가 움직이는 동안은 1000/fps ms마다와 frames(원래 프레임 시각)마다, 움직임이 끝난 뒤는 「다 그림」 한 장. 펜 그림 · 글상자 op가 앞 펜 그림 · 글상자 op가 다 그려지기 전에 오면
//   멈춘다(녹화는 op마다 다 그려질 때까지 기다렸다 — 새 정의가 더 오래 그리면 녹화 시각에 놓을 수 없다). 강조 op는 겹쳐도 된다(녹화도 새 강조를 칠하며 앞 강조를 지웠다).
// - 그림 상태와 보관함(store): 찍는 때마다 그 때의 그림 상태를 지문(key)으로 센다 — [그리는 코드 · 화면 값 · 브라우저 판 · 찍는 법, 그 갈래에서 지금까지 부른 op 인자의 차례,
//   아직 「다 그림」이 아닌 op마다 (op 차례, 시각 − op 시각)]. 시각 자체는 들지 않으므로, 말 길이가 바뀌어 op · 찍는 때가 같은 만큼 밀리면 지문이 그대로다. 같은 지문의 그림이
//   <store>/<key 앞 2자>/<key>.png에 있으면 찍지 않고 그것을 쓴다(입력이 같으면 같은 그림 — 같은 페이지 상태를 같은 브라우저로 찍는다). 없으면 찍어 임시 파일에 쓴 뒤 그 이름으로 옮긴다
//   (다른 프로세스와 함께 써도 반쯤 쓴 그림이 보이지 않는다). 보관함 그림의 바이트 검사(sha256)는 읽는 쪽(얹기.py Render)이 한다.
//   움직이는 op가 하나도 없는 때의 지문은 「다 그림」뿐이어야 한다. 찍는 때를 0.1ms로 반올림하다 op보다 앞서면(빠르게를 건 take는 op 시각이 5493.941처럼 잘다) 그리기 앞의 그림이
//   그 지문으로 먼저 들어가, 다 칠한 강조가 말하는 동안 사라졌다(4회차 세 편 스무 곳). 그래서 찍는 때는 op보다 앞서지 않고, 그때 잘못 들어간 그림을 다시 쓰지 않게 「다 그림」 지문에 「2」를 단다.
// - 함께 찍기: par개의 브라우저가 한 갈래의 op 차례를 똑같이 밟고(op를 부르고 시각을 옮기는 것은 모두 하고), 그림 상태 지문을 par로 나눈 나머지 번째 브라우저만 찍는다(같은 상태는 한 브라우저가 한 번만). 갈래마다 모든 브라우저의
//   찍는 때 · 지문 · marks · cores · boxes · durs가 같아야 한다(다르면 멈춘다). pointer 갈래는 하나만 찍는다.
// - 나오는 것: <out>/<name>.json {samples: [{t, key, file}], durs, inner, dpr, marks, cores, boxes, shot: {새로 찍음, 보관함}} — file은 보관함 그림의 절대 경로(실제 픽셀 — config.json viewport ×
//   배율, 투명 바탕), t부터 다음 sample까지 그 그림이 떠 있다.
//   marks = 대상으로 잰 강조의 상자({강조 id: [[x, y, w, h] CSS px …]}), cores = 펜 그림 판 · 글상자가 차지한 둘레({fig, note}: [x0, y0, x1, y1] 프레임 px — 모든 op 뒤의 합),
//   boxes = 펜 그림 · 글상자 · 그림 한 장 op마다 그 op 뒤의 둘레 [{t, k: 'fig' | 'note' | 'image', box: [x0, y0, x1, y1] 프레임 px | null(걷음)}].
// - op 꼴(k가 없으면 갈래 kind로 본다 — layer 갈래는 op마다 k를 준다):
//   pen {t, op: draw | show | ring | trace | unmark | erase | hide, ids, keep} — 고리 여백은 정의의 ringPad(없으면 draw.mjs STYLE.ringPad),
//   note {t, lines, title, at, still}(lines가 없으면 걷기, still이면 서서히 나타나지 않고 바로),
//   mark {t, id, shape, rects: [[x, y, w, h]] 프레임 px(css: true면 CSS px — 녹화 기록 그대로) | target: {pen: 칸 id}, phrase, still} · unmark {t, id} (mark 갈래의 옛 꼴 {t, shape, rects}는 id 0),
//   pointer {at: [x, y] CSS px}(화살표 하나만 찍는다 — 덧그림.py가 몸통을 뜬다).
//   mark 갈래에 def를 주면 시작할 때 그 펜 그림을 안 보이게 띄워 target 대상을 잰 뒤 걷는다(펜 그림은 다른 갈래가 그린다 — 강조만 따로 그려 그 둘레에서만 얹는다).
import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {playwright} from '../../포털/촬영도구/env.mjs';
import {measureInPage} from '../../포털/촬영도구/hl.mjs';
import {drawInPage, replayOps, STYLE} from './draw.mjs';
import {installPointerInPage} from './ui.mjs';

// replay 갈래(얹기.py — 말 없이 찍은 take에 그림 얹기): 기록(draw.mjs replayOps) + 짚기 강조 → 그릴 차례. k = 프레임 px → CSS px. 덧그림.py는 이 갈래를 쓰지 않으므로
// --지문이 이 함수를 self와 따로 내고, 덧그림.py는 그 몫을 빼고 지문을 센다(얹기 쪽을 고쳐도 덧그림 take가 다시 만들어지지 않게).
async function replaySteps(tr, k, fail) {
 const kdOf = op => op.startsWith('pen') ? 'pen' : op.startsWith('image') ? 'image' : op;   // replay 인자의 op → 종류(note · mark · unmark는 그대로)
 const t = JSON.parse(await fs.readFile(tr.timing, 'utf8')), out = [];
 const recT = x => x > t.duration ? x - t.start : x;
 const cleared = new Map();   // 짚기가 시작하며 걷은 녹화 강조(번호 → 걷은 때) — 그 강조의 기록된 끝은 건너뛴다(이미 화면에 없다)
 for (const m of tr.extra ?? []) for (const i of m.clear ?? []) cleared.set(i, m.t);
 const dropped = new Set((tr.extra ?? []).flatMap(m => m.drop ?? []));   // 짚기(대신)가 바꿔 그리는 녹화 강조 — 그리지도 지우지도 않는다(얹기.py 머리말 「짚기」)
 if (tr.replay) for (const x of replayOps(t)) {
  const a = {...x.arg};
  if (a.op === 'unmark' && a.ids.every(i => cleared.has(i) && cleared.get(i) <= recT(x.t))) continue;
  if ((a.op === 'mark' && dropped.has(a.id)) || (a.op === 'unmark' && a.ids.every(i => dropped.has(i)))) continue;
  if (a.op === 'image') { const f = path.join(path.dirname(tr.timing), a.file); try { a.src = 'data:image/png;base64,' + (await fs.readFile(f)).toString('base64'); } catch { fail(`${tr.name} ${x.t}ms 그림 한 장 ${a.id}: 그림 파일이 없다 ${f}`); } }
  out.push({t: recT(x.t), arg: a, kd: kdOf(a.op), label: `${x.cue ?? ''} ${a.op}`});
 }
 for (const m of tr.extra ?? []) if (!m.drop) out.push(m.clear ? {t: m.t, kd: 'unmark', label: `짚기 앞 녹화 강조 ${m.clear} 걷기`, arg: {op: 'unmark', ids: m.clear, style: STYLE}}
  : {t: m.t, kd: m.unmark ? 'unmark' : 'mark', label: `짚기 ${m.id}`,
     arg: m.unmark ? {op: 'unmark', ids: [m.id], style: STYLE} : {op: 'mark', id: m.id, shape: m.shape, rects: m.rects.map(r => r.map(v => v * k)), style: STYLE}});
 return out.map((s, i) => [s, i]).sort((a, b) => a[0].t - b[0].t || a[1] - b[1]).map(x => x[0]);
}

const loadDef = async ref => { const [file, name] = (ref ?? '').split('#');
 return (await import(path.isAbsolute(file) ? pathToFileURL(file).href : new URL('segs/' + file, import.meta.url).href))[name]; };
if (process.argv[2] === '--정의') {   // 덧그림.py가 그리기 전에 묻는다: 정의의 id와 칸 id들(녹화 기록의 ids가 다 있는지 먼저 본다)과 정의 전체(입력 지문 — 모듈의 다른 정의를 고쳐도 그대로다)
 const def = await loadDef(process.argv[3]);
 console.log(JSON.stringify(def?.items ? {id: def.id, ids: def.items.map(i => i.id), def} : null)); process.exit(0);
}
if (process.argv[2] === '--지문') {   // 그림을 정하는 코드만 — 페이지에 넣어 도는 함수는 그 함수 글 그대로가 그림을 정한다
 const raw = await fs.readFile(new URL(import.meta.url), 'utf8'), rs = replaySteps.toString();
 const strip = x => x.split('\n').filter(l => !l.trimStart().startsWith('//')).join('\n');
 if (raw.split(rs).length !== 2) { console.error('덧그림 지문: replaySteps 글을 이 파일에서 한 번 찾지 못했다'); process.exit(2); }
 console.log(JSON.stringify({drawInPage: drawInPage.toString(), replayOps: replayOps.toString(), STYLE, measureInPage: measureInPage.toString(), installPointerInPage: installPointerInPage.toString(),
  replaySteps: strip(rs), self: strip(raw.replace(rs, ''))})); process.exit(0);
}
const job = JSON.parse(await fs.readFile(process.argv[2], 'utf8'));
const cfg = JSON.parse(await fs.readFile(new URL('config.json', import.meta.url), 'utf8'));
const fail = m => { console.error('덧그림 그리기 멈춤: ' + m); process.exit(2); };
if (!(job.fps > 0)) fail('일감에 fps가 없다');
if (!job.store) fail('일감에 store(그림 보관함 폴더)가 없다');
const PAR = job.par ?? 1;
if (!(Number.isInteger(PAR) && PAR >= 1)) fail(`일감의 par(함께 띄울 브라우저 수)는 1 이상의 정수다: ${job.par}`);
const step = 1000 / job.fps;
const H = s => crypto.createHash('sha256').update(s).digest('hex');
const us = x => Math.round(x * 1000) / 1000;   // 움직임 시각은 1µs 단위로 둔다 — 같은 만큼 밀린 시각 차가 소수 끝자리에서 달라 지문이 갈리지 않게
// 녹화 브라우저(포털 browser.mjs)와 같은 띄우기 값 · 같은 화면 값 걸기(ctrl.mjs metrics) — 글자 모양(힌팅)과 innerWidth(1844)가 녹화와 같아야 그림이 같은 자리 · 같은 꼴로 나온다
const V = cfg.viewport, DSF = V.deviceScaleFactor;
const ARGS = [`--force-device-scale-factor=${DSF}`, '--hide-scrollbars', '--font-render-hinting=none'];
const browsers = await Promise.all(Array.from({length: PAR}, () => playwright().chromium.launch({args: ARGS})));
const BASE = H(JSON.stringify({그림: '그림 상태 1 — page.screenshot omitBackground', drawInPage: drawInPage.toString(), measureInPage: measureInPage.toString(),
 installPointerInPage: installPointerInPage.toString(), STYLE, V, ARGS, browser: browsers[0].version()}));

// 갈래 하나를 브라우저 하나로 끝까지 밟는다 — 지문 % parts === part인 때만 찍는다(보관함에 없으면). 돌려주는 것은 모든 브라우저에서 같아야 하는 값과 찍은 수.
async function drawTrack(tr, browser, part, parts) {
 const p = await browser.newPage({viewport: {width: V.width, height: V.height}, deviceScaleFactor: DSF});
 await (await p.context().newCDPSession(p)).send('Emulation.setDeviceMetricsOverride', {width: V.width, height: V.height, deviceScaleFactor: DSF, mobile: false});
 await p.setContent('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;background:transparent"></body></html>');
 await p.evaluate(src => { window.__draw = (0, eval)('(' + src + ')'); }, drawInPage.toString());   // 그리기 · 멈추기를 한 차례로 부르려고 페이지에 둔다(아래 op 차례)
 const inner = await p.evaluate(() => [innerWidth, innerHeight, devicePixelRatio]);
 const seq = [], durs = [], marks = {}, cores = {}, boxes = [], shot = {새로: 0, 보관함: 0};
 let prefix = H(BASE + tr.kind);
 const take = async (t, key) => {   // 이 때의 그림(지문 key)을 맡았으면 보관함에 둔다 — 지문으로 나눠 맡아, 같은 상태는 한 브라우저가 한 번만 찍는다
  seq.push({t, key});
  if (parseInt(key.slice(0, 8), 16) % parts !== part) return;
  const file = path.join(job.store, key.slice(0, 2), key + '.png');
  if (await fs.access(file).then(() => true, () => false)) { shot.보관함++; return; }
  await fs.mkdir(path.dirname(file), {recursive: true});
  const tmp = `${file}.${process.pid}-${part}.tmp`;
  await fs.writeFile(tmp, await p.screenshot({omitBackground: true}));
  try { await fs.rename(tmp, file); await fs.rm(file.replace(/\.png$/, '.json'), {force: true}); }   // 그림이 없던 자리의 둘레 기록(얹기.py 그림둘레)은 낡은 것이다 — 걷는다
  catch (e) { if (!await fs.access(file).then(() => true, () => false)) throw e; await fs.unlink(tmp); }   // 같은 상태를 다른 브라우저 · 프로세스가 먼저 둘 수 있다(Windows는 그때 EPERM) — 그 그림이 이미 있으면 내 것은 버린다
  shot.새로++;
 };
 if (tr.kind === 'pointer') {
  await p.evaluate(installPointerInPage, {x: tr.at[0], y: tr.at[1]}); await take(0, H(prefix + JSON.stringify(tr.at)));
 } else {
  let def = null;
  if (tr.def) {
   def = await loadDef(tr.def);
   if (!def?.items) fail(`${tr.name}: 펜 그림 정의 ${tr.def}가 없다(segs/ 기준이나 절대 경로 <모듈>#<이름>)`);
  } else if (tr.kind === 'pen' || tr.kind === 'layer') fail(`${tr.name}: 펜 그림 갈래에 def가 없다`);
  const k = inner[0] / 1920;
  const kindOf = o => o.k ?? (tr.kind === 'mark' ? (o.unmark ? 'unmark' : 'mark') : tr.kind);
  const measure = async o => {   // 강조 대상(펜 그림의 칸 · 그 칸 글의 구절)을 지금 페이지에서 잰다 — draw.mjs target + hl.mjs measureInPage(녹화의 c.emph와 같은 셈)
   const t = await p.evaluate(drawInPage, {op: 'target', spec: o.target, phrase: o.phrase, style: STYLE});
   if (t?.error) fail(`${tr.name} ${o.t}ms 강조 ${o.id} 대상 ${JSON.stringify(o.target)}: ${t.error}`);
   const m = await p.evaluate(measureInPage, {shape: o.shape, phrase: t.phrase ?? undefined});
   if (m?.error || !m?.rects?.length) fail(`${tr.name} ${o.t}ms 강조 ${o.id} 대상 ${JSON.stringify(o.target)} ${o.phrase ?? ''}: ${m?.error ?? '상자 없음'}`);
   return m.rects;
  };
  if (tr.kind === 'mark' && def) {   // 강조 대상만 재려고 펜 그림을 안 보이게 띄운다
   const r = await p.evaluate(drawInPage, {fig: def.id, style: STYLE, op: 'pen', board: def.board, items: def.items, ids: def.items.map(i => i.id), animate: false});
   if (r?.error) fail(`${tr.name}: 대상을 재려고 띄운 펜 그림 — ${r.error}`);
   await p.evaluate(() => document.fonts.ready.then(() => 0));
   for (const o of tr.ops) if (o.target) marks[o.id] = await measure(o);
   await p.evaluate(drawInPage, {op: 'reset'});
   await p.evaluate(() => { for (const a of document.getAnimations()) a.cancel(); });
  }
  const arg = async o => {   // 녹화 때 drawLayer가 drawInPage에 준 것과 같은 인자
   const kd = kindOf(o);
   if (kd === 'pen') {
    const base = {fig: def.id, style: STYLE};
    if (o.op === 'draw' || o.op === 'show') return {...base, op: 'pen', board: def.board, items: def.items, ids: o.ids?.length ? o.ids : def.items.map(i => i.id), animate: o.op === 'draw'};
    if (o.op === 'ring' || o.op === 'trace') return {...base, op: 'pen-mark', kind: o.op, id: o.ids[0], keep: !!o.keep, pad: def.ringPad};
    if (o.op === 'unmark') return {...base, op: 'pen-erase', marks: true};
    if (o.op === 'erase') return {...base, op: 'pen-erase', ids: o.ids};
    if (o.op === 'hide') return {...base, op: 'pen-hide'};
    fail(`${tr.name} ${o.t}ms: 모르는 펜 그림 op ${o.op}`);
   }
   if (kd === 'note') return {op: 'note', lines: o.lines ?? undefined, title: o.title, at: o.at, style: STYLE};
   if (kd === 'unmark') return {op: 'unmark', ids: [o.id ?? 0], style: STYLE};
   if (kd === 'mark') {
    const rects = o.target ? (marks[o.id] ??= await measure(o)) : o.css ? o.rects : o.rects.map(r => r.map(v => v * k));
    return {op: 'mark', id: o.id ?? 0, shape: o.shape, rects, style: STYLE};
   }
   fail(`${tr.name}: 모르는 종류 ${kd}`);
  };
  const ops = tr.kind === 'replay' ? await replaySteps(tr, k, fail) : [...tr.ops].sort((a, b) => a.t - b.t).map(o => ({t: o.t, o, kd: kindOf(o), still: !!o.still, label: o.op ?? kindOf(o)}));
  const frames = [...(tr.frames || [])].sort((a, b) => a - b);
  const groups = [];  // op마다 그 op가 만든 움직임 묶음 {t, done} — 「다 그림」을 찍을 때까지는 시각만 옮기고(끝을 넘어도 멈춘 채), 그때 끝낸다(앞 판과 같은 그림)
  const queue = [];   // 찍을 시각 [{t, g, done}] — done = 그 op를 「다 그림」(다음 op가 같은 시각이면 그 op 앞에 찍는다)
  const moving = t => groups.map((g, i) => [i, g]).filter(([, g]) => !g.done && g.t <= t).map(([i, g]) => [i, us(t - g.t)]);   // 아직 움직이는 op와 그 시각(그림 상태의 지문에 든다)
  const 상태 = m => H(prefix + JSON.stringify(m) + (m.length ? '' : '다 그림 2'));
  const setAll = t => p.evaluate(gs => gs.forEach(([i, u]) => window.__groups[i].forEach(a => { a.currentTime = Math.max(0, u); })), moving(t));
  const flush = async limit => {   // limit 앞의 찍을 시각을 차례로 찍는다
   queue.sort((a, b) => a.t - b.t || b.done - a.done);
   while (queue.length && (queue[0].t < limit || (queue[0].done && queue[0].t === limit))) {
    const q = queue.shift();
    if (q.done && !groups[q.g].done) { await p.evaluate(i => window.__groups[i].forEach(a => a.finish()), q.g); groups[q.g].done = true; }
    await setAll(q.t); await take(q.t, 상태(moving(q.t)));
   }
  };
  const box = kd => p.evaluate(({kd}) => { const e = kd === 'note' ? document.querySelector('[data-note]') : kd === 'image' ? document.querySelector('[data-image]') : document.querySelector('[data-fig] > div');
   const b = e?.getBoundingClientRect(); return b && b.width ? [b.x, b.y, b.right, b.bottom].map(v => v * 1920 / innerWidth) : null; }, {kd});
  for (let i = 0; i < ops.length; i++) {
   const o = ops[i], kd = o.kd, drawn = ['pen', 'note', 'image'].includes(kd);
   await flush(o.t);
   const a = o.arg ?? await arg(o.o);
   // 그리기와 그 움직임 멈추기를 페이지 안 한 차례로 한다 — 한 차례 안에서는 문서 시계가 가지 않아, 새 움직임은 늘 0ms에서 멈춘다. 둘을 따로 부르면 그 사이 실제 시간이 흘러,
   // 바쁜 PC에서는 짧은 움직임(강조 지우기 150ms — 끝나며 요소도 걷는다)이 멈추기 전에 끝나 목록에서 사라졌고, 브라우저마다 잡힌 움직임이 달라 찍는 때가 갈렸다(2026-12-17 2회차 굽기).
   // 앞 op의 것은 「다 그림」에서 끝냈거나, 겹친 강조면 찍을 때마다 제 시각에 둔다. 글꼴 기다림도 멈춘 뒤에 한다.
   const {r, fresh} = await p.evaluate(({a, still}) => { const r = window.__draw(a); const seen = window.__seen ??= new Set(); const fresh = document.getAnimations().filter(x => !seen.has(x));
    fresh.forEach(x => { seen.add(x); x.pause(); x.currentTime = 0; if (still) x.finish(); }); (window.__groups ??= []).push(fresh); return {r, fresh: fresh.map(x => x.effect.getComputedTiming().endTime)}; }, {a, still: !!o.still});
   if (r?.error) fail(`${tr.name} ${o.t}ms ${o.label}: ${r.error}`);
   prefix = H(prefix + H(JSON.stringify(a)));   // 이 op까지 부른 차례 — 그림 상태의 지문
   if (i === 0) await p.evaluate(() => document.fonts.ready.then(() => 0));
   const g = groups.push({t: o.t, done: !!o.still}) - 1;
   const dur = o.still ? 0 : (r?.dur != null ? Math.max(0, r.dur) : Math.max(0, ...fresh)) + 20;   // drawInPage가 돌려준 「다 그려질 때까지」(강조는 움직임 길이) + 한 프레임 여유
   durs.push(dur);
   if (drawn) {
    const next = ops.slice(i + 1).find(x => ['pen', 'note', 'image'].includes(x.kd))?.t ?? Infinity;
    if (o.t + dur > next) fail(`${tr.name}: ${o.t}ms의 ${o.label}가 ${dur}ms 동안 그려지는데 다음 op가 ${next}ms에 온다 — 녹화 시각에 놓을 수 없다(새 정의를 줄이거나 op 시각을 옮긴다)`);
    const b = await box(kd), ck = kd === 'pen' ? 'fig' : kd;
    const gone = kd === 'note' ? !a.lines : a.op === 'pen-hide' || a.op === 'image-hide';   // 걷는 op — 서서히 사라지는 동안은 아직 잡히지만, 그 뒤로는 없다
    boxes.push({t: o.t, k: ck, box: gone ? null : b});
    if (b) { const c = cores[ck]; cores[ck] = c ? [Math.min(c[0], b[0]), Math.min(c[1], b[1]), Math.max(c[2], b[2]), Math.max(c[3], b[3])] : b; }
   }
   if (fresh.length && dur) {
    const ts = new Set();
    for (let u = 0; u < dur; u += step) ts.add(Math.max(o.t, Math.round((o.t + u) * 10) / 10));
    for (const x of frames) if (x >= o.t && x < o.t + dur) ts.add(x);
    for (const t of ts) queue.push({t, g, done: false});
   }
   queue.push({t: o.t + dur, g, done: true});   // 다 그린 모습 — 다음 op까지
  }
  await flush(Infinity);
 }
 await p.close();
 return {same: {seq, durs, inner: inner.slice(0, 2), dpr: inner[2], marks, cores, boxes}, shot};
}

try {
 for (const tr of job.tracks) {
  const parts = tr.kind === 'pointer' ? 1 : PAR;
  const res = await Promise.all(browsers.slice(0, parts).map((b, part) => drawTrack(tr, b, part, parts)));
  const one = JSON.stringify(res[0].same);
  const odd = res.findIndex(r => JSON.stringify(r.same) !== one);
  if (odd > 0) {   // 어느 값이 갈렸는지 함께 댄다(원인을 좇을 관측 — 판정은 그대로 멈춤)
   const a = res[0].same, b = res[odd].same, k = Object.keys(a).find(x => JSON.stringify(a[x]) !== JSON.stringify(b[x]));
   const at = Array.isArray(a[k]) ? a[k].findIndex((x, i) => JSON.stringify(x) !== JSON.stringify(b[k][i])) : -1;
   const show = v => JSON.stringify(v)?.slice(0, 300);
   fail(`${tr.name}: 함께 그린 브라우저 ${odd}번이 0번과 다른 찍는 때 · 그림 상태를 냈다 — 같은 일감이 같은 차례를 밟지 않았다. 갈린 값 ${k}` +
        (at >= 0 ? `[${at}] (길이 ${a[k].length} · ${b[k]?.length}): 0번 ${show(a[k][at])} / ${odd}번 ${show(b[k][at])}` : `: 0번 ${show(a[k])} / ${odd}번 ${show(b[k])}`));
  }
  const {seq, ...rest} = res[0].same;
  const samples = seq.map(({t, key}) => ({t, key, file: path.join(job.store, key.slice(0, 2), key + '.png').replaceAll(path.sep, '/')}));
  for (const s of samples) if (!await fs.access(s.file).then(() => true, () => false)) fail(`${tr.name} ${s.t}ms: 그림 ${s.file}이 보관함에 없다 — 그린 뒤 누가 지웠다`);
  const shot = {새로: res.reduce((a, r) => a + r.shot.새로, 0), 보관함: res.reduce((a, r) => a + r.shot.보관함, 0)};
  await fs.mkdir(job.out, {recursive: true});
  await fs.writeFile(path.join(job.out, tr.name + '.json'), JSON.stringify({samples, ...rest, shot}));
 }
} finally { await Promise.all(browsers.map(b => b.close())); }
process.exit(0);
