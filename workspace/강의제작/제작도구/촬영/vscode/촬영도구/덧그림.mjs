// 덧그림.py의 그리는 쪽 — 펜 그림 · 글상자 · 강조를 녹화와 같은 화면 값(config.json viewport)의 headless Chromium에서 draw.mjs로 그려, 시각마다 투명 PNG로 남긴다.
// 녹화 브라우저 · 서버 없이 이 PC의 Playwright로 돈다(넘김그림.mjs와 같은 길). 덧그림.py가 일감 json을 써서 부르고, 사람이 직접 부르지 않는다.
//   node 덧그림.mjs <일감.json>          (node 덧그림.mjs --정의 <모듈>#<이름> → 정의의 id와 칸 id들)
// 일감 = {out: 폴더, fps, tracks: [{name, kind: 'pen' | 'note' | 'mark' | 'layer' | 'pointer', def?: '<segs/ 모듈>#<정의 이름>', ops: [{t, …}], frames: [ms …]}]}
// - 그리기: op마다 draw.mjs drawInPage를 녹화 때와 같은 인자로 부르고, 그 op가 만든 움직임(Web Animations — 판이 서서히 나타남 · 한 획씩 긋기 · 글이 왼쪽부터 드러남 · 고리 ·
//   걷힘 · 강조가 칠해짐 · 강조가 사라짐)을 멈춰 둔 채 한 시계에서 시각을 옮겨 가며 찍는다(움직임마다 「시각 − 그 op의 시각」에 둔다). 그래서 긋는 움직임까지 녹화와 같은 차례 · 시간으로 나오고,
//   앞 강조가 사라지는 동안 새 강조가 칠해지는 것처럼 겹친 움직임도 녹화처럼 함께 움직인다.
// - 찍는 때: op가 움직이는 동안은 1000/fps ms마다와 frames(원래 프레임 시각)마다, 움직임이 끝난 뒤는 「다 그림」 한 장. 펜 그림 · 글상자 op가 앞 펜 그림 · 글상자 op가 다 그려지기 전에 오면
//   멈춘다(녹화는 op마다 다 그려질 때까지 기다렸다 — 새 정의가 더 오래 그리면 녹화 시각에 놓을 수 없다). 강조 op는 겹쳐도 된다(녹화도 새 강조를 칠하며 앞 강조를 지웠다).
// - 나오는 것: <out>/<name>/NNNNN.png(실제 픽셀 — config.json viewport × 배율, 투명 바탕)와 <out>/<name>.json {samples: [{t, file}], durs, inner, dpr, marks, cores} — t부터 다음 sample까지 그 그림이 떠 있다.
//   marks = 대상으로 잰 강조의 상자({강조 id: [[x, y, w, h] CSS px …]}), cores = 펜 그림 판 · 글상자가 차지한 둘레({fig, note}: [x0, y0, x1, y1] 프레임 px — 모든 op 뒤의 합).
// - op 꼴(k가 없으면 갈래 kind로 본다 — layer 갈래는 op마다 k를 준다):
//   pen {t, op: draw | show | ring | trace | unmark | erase | hide, ids, keep} — 고리 여백은 정의의 ringPad(없으면 draw.mjs STYLE.ringPad),
//   note {t, lines, title, at, still}(lines가 없으면 걷기, still이면 서서히 나타나지 않고 바로),
//   mark {t, id, shape, rects: [[x, y, w, h]] 프레임 px(css: true면 CSS px — 녹화 기록 그대로) | target: {pen: 칸 id}, phrase, still} · unmark {t, id} (mark 갈래의 옛 꼴 {t, shape, rects}는 id 0),
//   pointer {at: [x, y] CSS px}(화살표 하나만 찍는다 — 덧그림.py가 몸통을 뜬다).
//   mark 갈래에 def를 주면 시작할 때 그 펜 그림을 안 보이게 띄워 target 대상을 잰 뒤 걷는다(펜 그림은 다른 갈래가 그린다 — 강조만 따로 그려 그 둘레에서만 얹는다).
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {playwright} from '../../포털/촬영도구/env.mjs';
import {measureInPage} from '../../포털/촬영도구/hl.mjs';
import {drawInPage, STYLE} from './draw.mjs';
import {installPointerInPage} from './ui.mjs';

const loadDef = async ref => { const [file, name] = (ref ?? '').split('#');
 return (await import(path.isAbsolute(file) ? pathToFileURL(file).href : new URL('segs/' + file, import.meta.url).href))[name]; };
if (process.argv[2] === '--정의') {   // 덧그림.py가 그리기 전에 묻는다: 정의의 id와 칸 id들(녹화 기록의 ids가 다 있는지 먼저 본다)
 const def = await loadDef(process.argv[3]);
 console.log(JSON.stringify(def?.items ? {id: def.id, ids: def.items.map(i => i.id)} : null)); process.exit(0);
}
const job = JSON.parse(await fs.readFile(process.argv[2], 'utf8'));
const cfg = JSON.parse(await fs.readFile(new URL('config.json', import.meta.url), 'utf8'));
const fail = m => { console.error('덧그림 그리기 멈춤: ' + m); process.exit(2); };
if (!(job.fps > 0)) fail('일감에 fps가 없다');
const step = 1000 / job.fps;
// 녹화 브라우저(포털 browser.mjs)와 같은 띄우기 값 · 같은 화면 값 걸기(ctrl.mjs metrics) — 글자 모양(힌팅)과 innerWidth(1844)가 녹화와 같아야 그림이 같은 자리 · 같은 꼴로 나온다
const V = cfg.viewport, DSF = V.deviceScaleFactor;
const browser = await playwright().chromium.launch({args: [`--force-device-scale-factor=${DSF}`, '--hide-scrollbars', '--font-render-hinting=none']});
try {
 for (const tr of job.tracks) {
  const p = await browser.newPage({viewport: {width: V.width, height: V.height}, deviceScaleFactor: DSF});
  await (await p.context().newCDPSession(p)).send('Emulation.setDeviceMetricsOverride', {width: V.width, height: V.height, deviceScaleFactor: DSF, mobile: false});
  await p.setContent('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;background:transparent"></body></html>');
  const inner = await p.evaluate(() => [innerWidth, innerHeight, devicePixelRatio]);
  const dir = path.join(job.out, tr.name); await fs.mkdir(dir, {recursive: true});
  let n = 0; const samples = [], durs = [], marks = {}, cores = {};
  const shot = async t => { const file = path.join(dir, String(n++).padStart(5, '0') + '.png'); await p.screenshot({path: file, omitBackground: true}); samples.push({t, file: path.relative(job.out, file).replaceAll('\\', '/')}); };
  if (tr.kind === 'pointer') {
   await p.evaluate(installPointerInPage, {x: tr.at[0], y: tr.at[1]}); await shot(0);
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
   const ops = [...tr.ops].sort((a, b) => a.t - b.t), frames = [...(tr.frames || [])].sort((a, b) => a - b);
   const groups = [];  // op마다 그 op가 만든 움직임 묶음 {t, done} — 「다 그림」을 찍을 때까지는 시각만 옮기고(끝을 넘어도 멈춘 채), 그때 끝낸다(앞 판과 같은 그림)
   const queue = [];   // 찍을 시각 [{t, g, done}] — done = 그 op를 「다 그림」(다음 op가 같은 시각이면 그 op 앞에 찍는다)
   const setAll = t => p.evaluate(({t, gs}) => gs.forEach(([i, t0]) => window.__groups[i].forEach(a => { a.currentTime = Math.max(0, t - t0); })),
    {t, gs: groups.map((g, i) => [i, g.t, g.done]).filter(x => !x[2] && x[1] <= t).map(x => [x[0], x[1]])});
   const flush = async limit => {   // limit 앞의 찍을 시각을 차례로 찍는다
    queue.sort((a, b) => a.t - b.t || b.done - a.done);
    while (queue.length && (queue[0].t < limit || (queue[0].done && queue[0].t === limit))) {
     const q = queue.shift();
     if (q.done && !groups[q.g].done) { await p.evaluate(i => window.__groups[i].forEach(a => a.finish()), q.g); groups[q.g].done = true; }
     await setAll(q.t); await shot(q.t);
    }
   };
   const box = (o, kd) => p.evaluate(({kd}) => { const e = kd === 'note' ? document.querySelector('[data-note]') : document.querySelector('[data-fig] > div');
    const b = e?.getBoundingClientRect(); return b && b.width ? [b.x, b.y, b.right, b.bottom].map(v => v * 1920 / innerWidth) : null; }, {kd});
   for (let i = 0; i < ops.length; i++) {
    const o = ops[i], kd = kindOf(o), drawn = kd === 'pen' || kd === 'note';
    await flush(o.t);
    const r = await p.evaluate(drawInPage, await arg(o));
    if (r?.error) fail(`${tr.name} ${o.t}ms ${o.op ?? kd}: ${r.error}`);
    if (i === 0) await p.evaluate(() => document.fonts.ready.then(() => 0));
    // 이 op가 만든 움직임을 멈추고 시계에 올린다(앞 op의 것은 「다 그림」에서 끝냈거나, 겹친 강조면 찍을 때마다 제 시각에 둔다)
    const fresh = await p.evaluate(still => { const seen = window.__seen ??= new Set(); const fresh = document.getAnimations().filter(a => !seen.has(a));
     fresh.forEach(a => { seen.add(a); a.pause(); a.currentTime = 0; if (still) a.finish(); }); (window.__groups ??= []).push(fresh); return fresh.map(a => a.effect.getComputedTiming().endTime); }, !!o.still);
    const g = groups.push({t: o.t, done: !!o.still}) - 1;
    const dur = o.still ? 0 : (r?.dur != null ? Math.max(0, r.dur) : Math.max(0, ...fresh)) + 20;   // drawInPage가 돌려준 「다 그려질 때까지」(강조는 움직임 길이) + 한 프레임 여유
    durs.push(dur);
    if (drawn) {
     const next = ops.slice(i + 1).find(x => ['pen', 'note'].includes(kindOf(x)))?.t ?? Infinity;
     if (o.t + dur > next) fail(`${tr.name}: ${o.t}ms의 ${o.op ?? '글상자'}가 ${dur}ms 동안 그려지는데 다음 op가 ${next}ms에 온다 — 녹화 시각에 놓을 수 없다(새 정의를 줄이거나 op 시각을 옮긴다)`);
     const b = await box(o, kd); if (b) { const c = cores[kd === 'note' ? 'note' : 'fig']; cores[kd === 'note' ? 'note' : 'fig'] = c ? [Math.min(c[0], b[0]), Math.min(c[1], b[1]), Math.max(c[2], b[2]), Math.max(c[3], b[3])] : b; }
    }
    if (fresh.length && dur) {
     const ts = new Set();
     for (let u = 0; u < dur; u += step) ts.add(Math.round((o.t + u) * 10) / 10);
     for (const x of frames) if (x >= o.t && x < o.t + dur) ts.add(x);
     for (const t of ts) queue.push({t, g, done: false});
    }
    queue.push({t: o.t + dur, g, done: true});   // 다 그린 모습 — 다음 op까지
   }
   await flush(Infinity);
  }
  await fs.writeFile(path.join(job.out, tr.name + '.json'), JSON.stringify({samples, durs, inner: inner.slice(0, 2), dpr: inner[2], marks, cores}));
  await p.close();
 }
} finally { await browser.close(); }
process.exit(0);
