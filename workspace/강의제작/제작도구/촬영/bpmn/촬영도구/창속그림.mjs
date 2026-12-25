// 떠 있는 크롬 창(창찍기.py가 포트를 열어 띄운 것)의 demo.bpmn.io를 다룬다 — 창 사진에 빈 종이나 연 그림을 담을 때.
//   node 창속그림.mjs <포트> 새그림                 쿠키를 거절하고 create를 누른다
//   node 창속그림.mjs <포트> 열기 <파일.bpmn>        폴더 단추로 그 파일을 연다(처음 화면이면 먼저 새 종이를 연다)
//   node 창속그림.mjs <포트> 옮기기 <dx> <dy>        종이를 그만큼(CSS px) 옮긴다
//   node 창속그림.mjs <포트> 크기 <번>               +면 그만큼 키우고 -면 줄인다(오른쪽 아래 단추)
//   node 창속그림.mjs <포트> 처음                    쿠키만 거절한 첫 화면
// 끝에 늘 한 줄 JSON을 찍는다: {안: [페이지 폭, 높이](CSS px), 배, 기호: {이름: [x, y, w, h]}, 폴더: […]} — 자리는 페이지 안 CSS px. 창 그림에서는 배를 곱하고 (창 높이 − 페이지 높이 × 배)만큼 내린다.
import path from 'node:path'; import { playwright } from '../../포털/촬영도구/env.mjs';
const [, , 포트, 일, ...값] = process.argv, b = await playwright().chromium.connectOverCDP(`http://127.0.0.1:${포트}`), p = b.contexts()[0].pages().find(x => /bpmn\.io/.test(x.url())); if (!p) { console.log('bpmn.io 창이 없다'); process.exit(1); }
const 쉼 = ms => p.waitForTimeout(ms), 거절 = async () => { const r = p.getByText('Reject Non-Essential').first(); if (await r.count() && await r.isVisible()) { await r.click(); await 쉼(500); } }, 새 = async () => { await 거절(); if (!await p.locator('.djs-palette').count()) { await p.getByText('create', { exact: true }).first().click(); await p.waitForSelector('.djs-palette'); await 쉼(700); } };
if (일 === '처음') await 거절(); else if (일 === '새그림') await 새();
else if (일 === '열기') { await 새(); const [fc] = await Promise.all([p.waitForEvent('filechooser'), p.locator('[title="open BPMN diagram from local file system"]').first().click()]); await fc.setFiles(path.resolve(값[0])); await p.waitForSelector('.djs-shape'); await 쉼(1000); }
else if (일 === '옮기기') { const v = await p.evaluate(() => [innerWidth, innerHeight]); await p.mouse.move(v[0] / 2, v[1] / 2); await p.mouse.wheel(-값[0], -값[1]); await 쉼(400); }
else if (일 === '크기') { const n = +값[0], e = p.locator(n > 0 ? '[title*="oom in" i]' : '[title*="oom out" i]').first(); for (let k = 0; k < Math.abs(n); k++) { await e.click(); await 쉼(250); } }
else { console.log('모르는 일 ' + 일); process.exit(2); }
await p.mouse.move(4, 4); await 쉼(200);
console.log(JSON.stringify(await p.evaluate(() => {
  const 칸 = e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(v => Math.round(v * 10) / 10); }, 기호 = {};
  for (const e of document.querySelectorAll('.djs-shape[data-element-id]')) { const v = e.querySelector(':scope > .djs-visual'), t = v?.textContent.replace(/\s+/g, ' ').trim(); if (!t || /_label$/.test(e.dataset.elementId)) continue; 기호[t] = 칸(v); }
  for (const e of document.querySelectorAll('.djs-shape[data-element-id$="_label"]')) { const t = e.textContent.replace(/\s+/g, ' ').trim(), 몸 = document.querySelector(`.djs-element[data-element-id="${e.dataset.elementId.replace(/_label$/, '')}"] > .djs-visual`); if (t && 몸) { 기호[t] = 칸(몸); 기호[t + '(글)'] = 칸(e.querySelector('.djs-visual')); } }
  const f = document.querySelector('[title="open BPMN diagram from local file system"]'); return { 안: [innerWidth, innerHeight], 배: devicePixelRatio, 기호, 폴더: f ? 칸(f) : null }; })));
process.exit(0);
