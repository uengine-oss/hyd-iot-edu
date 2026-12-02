// 덧그림.py의 그리는 쪽 — 펜 그림 · 글상자 · 강조를 녹화와 같은 화면 값(config.json viewport)의 headless Chromium에서 draw.mjs로 그려, 시각마다 투명 PNG로 남긴다.
// 녹화 브라우저 · 서버 없이 이 PC의 Playwright로 돈다(넘김그림.mjs와 같은 길). 덧그림.py가 일감 json을 써서 부르고, 사람이 직접 부르지 않는다.
//   node 덧그림.mjs <일감.json>          (node 덧그림.mjs --정의 <모듈>#<이름> → 정의의 id와 칸 id들)
// 일감 = {out: 폴더, fps, tracks: [{name, kind: 'pen' | 'note' | 'mark' | 'pointer', def?: '<segs/ 모듈>#<정의 이름>', ops: [{t, …}], frames: [ms …]}]}
// - 그리기: op마다 draw.mjs drawInPage를 녹화 때와 같은 인자로 부르고, 그 op가 만든 움직임(Web Animations — 판이 서서히 나타남 · 한 획씩 긋기 · 글이 왼쪽부터 드러남 · 고리 ·
//   걷힘)을 멈춰 둔 채 시각(op 시작부터 ms)을 옮겨 가며 찍는다. 그래서 긋는 움직임까지 녹화와 같은 차례 · 같은 시간으로 나온다.
// - 찍는 때: op가 움직이는 동안은 1000/fps ms마다와 frames(원래 프레임 시각)마다, 움직임이 끝난 뒤는 「다 그림」 한 장. 다음 op가 앞 op가 다 그려지기 전에 오면 멈춘다
//   (녹화는 op마다 다 그려질 때까지 기다렸다 — 새 정의가 더 오래 그리면 녹화 시각에 놓을 수 없다).
// - 나오는 것: <out>/<name>/NNNNN.png(실제 픽셀 — config.json viewport × 배율, 투명 바탕)와 <out>/<name>.json {samples: [{t, file}], durs, inner, dpr} — t부터 다음 sample까지 그 그림이 떠 있다.
// - op 꼴: pen {t, op: draw | show | ring | trace | unmark | erase | hide, ids, keep}, note {t, lines, title, at, still}(lines가 없으면 걷기, still이면 서서히 나타나지 않고 바로),
//   mark {t, shape, rects: [[x, y, w, h] 프레임 px]} · {t, unmark: true}, pointer {at: [x, y] CSS px}(화살표 하나만 찍는다 — 덧그림.py가 몸통을 뜬다).
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {playwright} from '../../포털/촬영도구/env.mjs';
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
  let n = 0; const samples = [], durs = [];
  const shot = async t => { const file = path.join(dir, String(n++).padStart(5, '0') + '.png'); await p.screenshot({path: file, omitBackground: true}); samples.push({t, file: path.relative(job.out, file).replaceAll('\\', '/')}); };
  if (tr.kind === 'pointer') {
   await p.evaluate(installPointerInPage, {x: tr.at[0], y: tr.at[1]}); await shot(0);
  } else {
   let def = null;
   if (tr.kind === 'pen') {
    def = await loadDef(tr.def);
    if (!def?.items) fail(`${tr.name}: 펜 그림 정의 ${tr.def}가 없다(segs/ 기준이나 절대 경로 <모듈>#<이름>)`);
   }
   const k = inner[0] / 1920;
   const arg = o => {   // 녹화 때 drawLayer가 drawInPage에 준 것과 같은 인자
    if (tr.kind === 'pen') {
     const base = {fig: def.id, style: STYLE};
     if (o.op === 'draw' || o.op === 'show') return {...base, op: 'pen', board: def.board, items: def.items, ids: o.ids?.length ? o.ids : def.items.map(i => i.id), animate: o.op === 'draw'};
     if (o.op === 'ring' || o.op === 'trace') return {...base, op: 'pen-mark', kind: o.op, id: o.ids[0], keep: !!o.keep};
     if (o.op === 'unmark') return {...base, op: 'pen-erase', marks: true};
     if (o.op === 'erase') return {...base, op: 'pen-erase', ids: o.ids};
     if (o.op === 'hide') return {...base, op: 'pen-hide'};
     fail(`${tr.name} ${o.t}ms: 모르는 펜 그림 op ${o.op}`);
    }
    if (tr.kind === 'note') return {op: 'note', lines: o.lines ?? undefined, title: o.title, at: o.at, style: STYLE};
    if (tr.kind === 'mark') return o.unmark ? {op: 'unmark', ids: [0], style: STYLE} : {op: 'mark', id: 0, shape: o.shape, rects: o.rects.map(r => r.map(v => v * k)), style: STYLE};
    fail(`${tr.name}: 모르는 종류 ${tr.kind}`);
   };
   const ops = [...tr.ops].sort((a, b) => a.t - b.t), frames = [...(tr.frames || [])].sort((a, b) => a - b);
   for (let i = 0; i < ops.length; i++) {
    const o = ops[i], next = i + 1 < ops.length ? ops[i + 1].t : Infinity;
    const r = await p.evaluate(drawInPage, arg(o));
    if (r?.error) fail(`${tr.name} ${o.t}ms ${o.op ?? (o.lines ? '글상자' : '걷기')}: ${r.error}`);
    if (i === 0) await p.evaluate(() => document.fonts.ready.then(() => 0));
    // 이 op가 만든 움직임만 멈춘다(앞 op의 것은 아래에서 끝냈다)
    const cnt = await p.evaluate(still => { const seen = window.__seen ??= new Set(); const fresh = document.getAnimations().filter(a => !seen.has(a));
     fresh.forEach(a => { seen.add(a); a.pause(); a.currentTime = 0; if (still) a.finish(); }); window.__op = still ? [] : fresh; return fresh.length; }, !!o.still);
    const dur = o.still ? 0 : Math.max(0, r?.dur ?? 0) + 20;   // drawInPage가 돌려준 「다 그려질 때까지」(+ 한 프레임 여유)
    durs.push(dur);
    if (o.t + dur > next) fail(`${tr.name}: ${o.t}ms의 ${o.op ?? '글상자'}가 ${dur}ms 동안 그려지는데 다음 op가 ${next}ms에 온다 — 녹화 시각에 놓을 수 없다(새 정의를 줄인다)`);
    if (cnt && dur) {
     const ts = new Set();
     for (let u = 0; u < dur; u += step) ts.add(Math.round((o.t + u) * 10) / 10);
     for (const x of frames) if (x >= o.t && x < o.t + dur) ts.add(x);
     for (const t of [...ts].sort((a, b) => a - b)) { await p.evaluate(u => window.__op.forEach(a => { a.currentTime = u; }), t - o.t); await shot(t); }
    }
    await p.evaluate(() => window.__op.forEach(a => a.finish()));
    await shot(o.t + dur);   // 다 그린 모습 — 다음 op까지
   }
  }
  await fs.writeFile(path.join(job.out, tr.name + '.json'), JSON.stringify({samples, durs, inner: inner.slice(0, 2), dpr: inner[2]}));
  await p.close();
 }
} finally { await browser.close(); }
process.exit(0);
