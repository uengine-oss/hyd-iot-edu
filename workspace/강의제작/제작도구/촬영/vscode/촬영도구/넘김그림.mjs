// 장 넘김의 길잡이 그림(영상 V-5) — 구간 모듈이 쓰는 펜 그림 정의를 draw.mjs로 그려, 다음 칸에 동그라미를 친 1920×1080 투명 PNG로 남긴다. encode.py의 TURNS가 이 그림을 쓴다.
// 화면 속 길잡이와 같은 정의 · 같은 그리기라 모양이 같고, 녹화 브라우저 · 서버 없이 이 PC의 Playwright로 돌아 이미 찍은 take에도 쓴다.
//   node 넘김그림.mjs <정의 모듈(segs/ 기준)>#<정의 이름> <출력 폴더> <칸[:함께 보일 것,…]> …      예: node 넘김그림.mjs wo-common.mjs#FLOW <폴더> f2 f3:f1,f2,f3,a12,a23
//   칸 = 동그라미를 칠 칸의 id. 「:」 뒤에 id를 적으면 그것만 보이고, 없으면 정의 전부를 보인다. 파일 이름은 <칸>.png다.
import fs from 'node:fs/promises';
import path from 'node:path';
import {playwright} from '../../포털/촬영도구/env.mjs';
import {drawLayer} from './draw.mjs';

const [src, out, ...cells] = process.argv.slice(2), [file, name] = (src ?? '').split('#');
if (!name || !out || !cells.length) { console.error('쓰는 법: node 넘김그림.mjs <정의 모듈>#<정의 이름> <출력 폴더> <칸[:함께 보일 것,…]> …'); process.exit(2); }
const def = (await import(new URL('segs/' + file, import.meta.url).href))[name];
if (!def?.items) { console.error(file + '에 펜 그림 정의 「' + name + '」이 없음 (넘김그림.mjs)'); process.exit(2); }
const browser = await playwright().chromium.launch();
try {
 await fs.mkdir(out, {recursive: true});
 for (const cell of cells) {
  const [id, only] = cell.split(':'), p = await browser.newPage({viewport: {width: 1920, height: 1080}, deviceScaleFactor: 1});
  const fig = drawLayer({p, serial: fn => fn(), sleep: ms => p.waitForTimeout(ms), clock: () => 0, cue: () => '넘김그림 ' + cell}).pen(def, async () => {});
  await fig.show(...(only ? only.split(',') : [])); await fig.ring(id); await p.waitForTimeout(400);
  const f = path.join(out, id + '.png'); await p.screenshot({path: f, omitBackground: true}); await p.close(); console.log(f);
 }
} finally { await browser.close(); }
process.exit(0);
