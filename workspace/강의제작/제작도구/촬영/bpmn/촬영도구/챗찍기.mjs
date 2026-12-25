// 진짜 ChatGPT에 부탁을 보내며 화면을 찍는다 — 층.mjs 「오른쪽」(화면의 오른쪽 반, 폭 960 프레임 px)의 재료. 로그인하지 않은 보통 크롬을 새 프로필로 화면 밖에 띄운다.
// 사람 확인 창이 뜨면 누르지 않고 멈춘다. 쿠키는 꼭 필요한 것만 받고, 로그인을 권하는 칸은 감춘다(대본 「광고와 추천 글은 가린다」).
//   node 챗찍기.mjs <부탁.json> <나갈 폴더> [답만]
//   부탁.json = { "부탁": [ "첫 부탁", "같은 채팅에 이어 보낼 부탁", … ] }     부탁 하나를 [{"쓰기": "…"}, {"붙임": "…"}, …]로 나누면 「붙임」은 한 번에 들어간다(복사해 붙이는 글)
// 나오는 것(k = 몇 번째 부탁, 자리는 모두 그림 px):
//   빈화면.png                         첫 화면
//   k_쓰기_000.png … + k_쓰기.json     부탁이 써지는 동안(두 글자마다 한 장). json = { 글, 장: [장마다 써진 글자 수], 칸: 입력칸 자리, 보내기: 단추 자리 }
//   k_답_000.png … + k_답.json         보낸 뒤 답이 다 올 때까지(바뀐 것만). json = [장마다 보낸 뒤 ms]
//   k_온.png + k_온_머리.png + k_온_꼬리.png + k_온.json    다 온 대화 전체(긴 그림)와 위 · 아래에 늘 붙어 있는 줄. json = { 줄: [{누, 글, x, y, w, h, 자(글자마다 왼쪽 · 오른쪽)}], 꼬리, 처음: 답이 다 온 순간 화면 맨 위의 y }
//   k_글.txt                           답의 글
// 「답만」이면 쓰는 모습 없이 붙여 넣고 답과 긴 그림만 남긴다(어떤 답이 오나 볼 때).
import fs from 'node:fs'; import path from 'node:path'; import { playwright } from '../../포털/촬영도구/env.mjs';
const [, , 부탁길, 나갈, 옵] = process.argv, 틀 = JSON.parse(fs.readFileSync(부탁길, 'utf8')), 답만 = 옵 === '답만', 폭 = 768, 높 = 864, 배 = 1.25; fs.mkdirSync(나갈, { recursive: true });
const c = await playwright().chromium.launchPersistentContext('', { channel: 'chrome', headless: false, viewport: { width: 폭, height: 높 }, deviceScaleFactor: 배, locale: 'ko-KR', timezoneId: 'Asia/Seoul', args: ['--window-position=-4200,60', '--window-size=800,1000', '--disable-features=CalculateNativeWinOcclusion', '--disable-backgrounding-occluded-windows'] });
const p = c.pages()[0] || await c.newPage(), 쉼 = ms => p.waitForTimeout(ms), 길 = f => path.join(나갈, f), 찍 = f => p.screenshot({ path: 길(f) }), 적 = (f, o) => fs.writeFileSync(길(f), JSON.stringify(o) + '\n'), 끝내기 = async (말, 코드 = 1) => { console.log(말); await c.close(); process.exit(코드); }; p.setDefaultTimeout(15000);
await p.goto('https://chatgpt.com/', { waitUntil: 'domcontentloaded', timeout: 60000 }); await 쉼(3500);
const 막힘 = async () => /just a moment|사람인지|verify you are human|unusual activity/i.test(await p.title() + (await p.evaluate(() => document.body.innerText)).slice(0, 600)); if (await 막힘()) await 끝내기('멈춤: 사람 확인 창이 떴다 — 누르지 않는다');
const 쿠키 = p.locator('dialog#cookie-consent[open]'); if (await 쿠키.waitFor({ timeout: 9000 }).then(() => true, () => false)) { await 찍('쿠키창.png'); await 쿠키.locator('button', { hasText: '거부' }).first().click(); await 쉼(900); }
await p.addStyleTag({ content: '[data-conversation-inline-beacon]{display:none!important}' });
const 칸 = () => p.locator('textarea, [contenteditable="true"]').filter({ visible: true }).first(); await 칸().waitFor(); await 찍('빈화면.png');
const 답들 = () => p.locator('li[data-message-role="assistant"] [data-assistant-markdown]');
const 도는중 = () => p.evaluate(() => [...document.querySelectorAll('button')].some(b => /생성 중단|중지|Stop/.test(b.getAttribute('aria-label') || b.textContent) && b.getBoundingClientRect().width > 0));
const 맨아래 = () => p.evaluate(() => window.scrollTo(0, document.scrollingElement.scrollHeight)), 네모 = b => b && { x: Math.round(b.x * 배), y: Math.round(b.y * 배), w: Math.round(b.width * 배), h: Math.round(b.height * 배) };
const 보내기 = () => p.locator('button[aria-label="메시지 보내기"], button[aria-label*="Send"]').filter({ visible: true }).first();
for (const [i, 부탁] of 틀.부탁.entries()) {
  const k = i + 1, 토막 = typeof 부탁 === 'string' ? [{ 쓰기: 부탁 }] : 부탁, 온글 = 토막.map(z => z.쓰기 ?? z.붙임).join(''); await 칸().click(); await 쉼(400);
  if (답만) await p.keyboard.insertText(온글);
  else {
    const 장 = []; let 쓴 = 0; const 한장 = async () => { await 찍(`${k}_쓰기_${String(장.length).padStart(3, '0')}.png`); 장.push(쓴); }; await 한장();
    for (const z of 토막) { const t = z.쓰기 ?? z.붙임, n = z.쓰기 ? 2 : t.length; for (let j = 0; j < t.length; j += n) { const 조각 = t.slice(j, j + n); await p.keyboard.insertText(조각); 쓴 += 조각.length; await 쉼(z.쓰기 ? 25 : 250); await 한장(); } }
    적(`${k}_쓰기.json`, { 글: 온글, 장, 칸: 네모(await 칸().boundingBox()), 보내기: 네모(await 보내기().boundingBox()) });
  }
  await 쉼(500); const 전 = await 답들().count(); await 보내기().click(); await p.mouse.move(40, 420); const t0 = Date.now(), 때 = []; let 앞 = null, 고요 = 0;
  while (Date.now() - t0 < 100000) {
    const b = await p.screenshot(); if (!앞 || !b.equals(앞)) { 앞 = b; if (!답만) { fs.writeFileSync(길(`${k}_답_${String(때.length).padStart(3, '0')}.png`), b); 때.push(Date.now() - t0); } 고요 = 0; } else 고요++;
    if (await 답들().count() > 전 && !(await 도는중()) && 고요 >= 5) break; await 쉼(120);
  }
  if (await 막힘() || await 답들().count() <= 전) { await 찍(`${k}_탈.png`); await 끝내기(`멈춤: 부탁 ${k}의 답이 오지 않았다 — ${k}_탈.png`); }
  if (!답만) 적(`${k}_답.json`, 때);
  const 답 = await 답들().last().innerText(); fs.writeFileSync(길(`${k}_글.txt`), 답 + '\n'); console.log(`── 부탁 ${k}의 답 (${Math.round((Date.now() - t0) / 1000)}초)\n${답.replace(/\n+/g, '\n')}\n`);
  // 다 온 대화를 길게 찍는다: 위 단추 줄과 아래 글 칸을 따로 찍고, 창을 대화만큼 늘려 한 장으로 찍은 뒤 줄마다의 자리를 잰다
  const 처음 = Math.round(await p.evaluate(() => window.scrollY) * 배), 칸위 = await p.evaluate(() => { const c = document.querySelector('textarea, [contenteditable="true"]').closest('form') || document.querySelector('textarea').parentElement.parentElement; return Math.floor(c.getBoundingClientRect().top) - 14; });
  await p.screenshot({ path: 길(`${k}_온_꼬리.png`), clip: { x: 0, y: 칸위, width: 폭, height: 높 - 칸위 } }); await p.screenshot({ path: 길(`${k}_온_머리.png`), clip: { x: 0, y: 0, width: 폭, height: 66 } });
  await p.setViewportSize({ width: 폭, height: Math.min(9000, await p.evaluate(() => document.scrollingElement.scrollHeight) + 200) }); await p.evaluate(() => window.scrollTo(0, 0)); await 쉼(900);
  const 줄 = await p.evaluate(D => {
    const 합 = []; for (const m of document.querySelectorAll('li[data-message-role] p[data-user-message-copy], li[data-message-role="assistant"] [data-assistant-markdown]')) {
      const 누 = m.closest('li').dataset.messageRole, w = document.createTreeWalker(m, NodeFilter.SHOW_TEXT), 조각 = []; for (let n; (n = w.nextNode());) { const g = document.createRange(); let 앞 = null; for (let i = 0; i < n.data.length; i++) { g.setStart(n, i); g.setEnd(n, i + 1); const r = g.getClientRects()[0]; if (!r || (!r.width && n.data[i] !== ' ')) continue; if (앞 && Math.abs(r.top - 앞.t) < 4) { 앞.글 += n.data[i]; 앞.자.push([r.left, r.right]); 앞.r = Math.max(앞.r, r.right); } else { 앞 = { 글: n.data[i], 자: [[r.left, r.right]], l: r.left, t: r.top, r: r.right, b: r.bottom }; 조각.push(앞); } } }
      for (const z of 조각) { const q = 합.at(-1); if (q && q.m === m && Math.abs(q.t - z.t) < 7) { q.글 += z.글; q.자.push(...z.자); q.l = Math.min(q.l, z.l); q.r = Math.max(q.r, z.r); q.b = Math.max(q.b, z.b); } else 합.push({ ...z, 누, m }); } }
    return 합.filter(z => z.글.trim()).map(z => ({ 누: z.누, 글: z.글, x: Math.round(z.l * D), y: Math.round(z.t * D), w: Math.round((z.r - z.l) * D), h: Math.round((z.b - z.t) * D), 자: z.자.map(v => v.map(x => Math.round(x * D))) })); }, 배);
  await p.screenshot({ path: 길(`${k}_온.png`), clip: { x: 0, y: 0, width: 폭, height: Math.ceil(Math.max(...줄.map(z => z.y + z.h)) / 배 + 48) } });      // 답 아래 단추 줄까지만 — 더 아래에는 ChatGPT가 덧붙이는 글이 올 때가 있다
  적(`${k}_온.json`, { 줄, 꼬리: Math.round((높 - 칸위) * 배), 처음 }); await p.setViewportSize({ width: 폭, height: 높 }); await 쉼(500); await 맨아래(); await 쉼(300);
}
await 끝내기('끝', 0);
