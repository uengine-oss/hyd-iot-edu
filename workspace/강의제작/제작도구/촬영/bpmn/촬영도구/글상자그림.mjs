// 글상자그림.mjs <일감.json> <낼 폴더> — 글상자얹기.py가 부른다. 녹화할 때와 같은 함수(층.mjs)로 글상자를 흰 바탕과 검은 바탕에 한 번씩 그려 w.png · b.png로 낸다(둘의 차이로 비치는 정도를 셈한다)
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { 층 as 층만들기 } from './층.mjs';
const 뿌리 = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../../..'), { chromium } = createRequire(path.join(뿌리, '작업/촬영/도구/package.json'))('playwright');
const [일감길, 낼] = process.argv.slice(2), x = JSON.parse(fs.readFileSync(일감길, 'utf8')), k = x.배율;
const b = await chromium.launch({ headless: true, args: ['--hide-scrollbars', '--font-render-hinting=none'] }), p = await (await b.newContext({ viewport: { width: 1920 / k, height: 1080 / k }, deviceScaleFactor: k, bypassCSP: true, locale: 'ko-KR' })).newPage();
await p.setContent('<!doctype html><html><head><style>html,body{margin:0}</style></head><body></body></html>');
const 층 = 층만들기({ 진짜: p, 걷기() {}, 쉼: ms => new Promise(z => setTimeout(z, ms)) }, { rehearsal: true }, '', () => '', { 배: k, 폭: 1920 / k, 높이: 1080 / k });
await 층.글상자(x.제목, x.줄, x.옵션); await p.waitForTimeout(400);
for (const [이름, 색] of [['w', '#fff'], ['b', '#000']]) { await p.evaluate(c => { document.documentElement.style.background = c; document.body.style.background = c; }, 색); await p.waitForTimeout(80); await p.screenshot({ path: path.join(낼, 이름 + '.png') }); }
await b.close();
