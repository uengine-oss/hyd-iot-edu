// 사람 손처럼 움직이는 마우스 · 자판. bpmn.io를 말대로 눌러 보던 조작(그림판.mjs · 토큰판.mjs)을 고치지 않고 그대로 녹화하려고, Playwright 페이지와 같은 모양의 껍데기를 만든다.
// - 누르지 않은 이동은 부드러운 이동 하나로 기록하고(합성 때 화살표를 그린다) 실제 마우스는 도착한 때 한 번 보낸다. 도구를 들고 있을 때(놓을 기호가 화살표를 따라올 때)와 끌 때는
//   실제 마우스도 같은 길을 잘게 따라가고, 그 자리와 시각을 path로 남긴다 — 끌리는 네모와 화살표가 같은 순간의 것이 된다(encode.py 「끌기」).
// - 리허설에서는 기다리지 않는다. 강조는 누르기 · 끌기 · 글쓰기 · 다른 곳으로 떠나기가 시작할 때 걷는다(portal map.mjs와 같은 규칙). 짚은 것을 누르러 그 안에서 조금 움직이는 것은 떠나기가 아니다.
const 부드럽게 = t => t * t * (3 - 2 * t);
export function 손(ctx) {
  const p = ctx.p, 쉼 = ms => (ctx.rehearsal ? Promise.resolve() : ctx.sleep(ms));
  let 자리 = ctx.virtualPointer, 누름 = false, 들고 = false, 길 = null;
  const 걷기 = 왜 => ctx.hl?.end(왜), 짚은안 = (x, y) => !!ctx.hl?.list.some(h => h.end === null && h.rects.some(([a, b, w, v]) => x >= a - 14 && x <= a + w + 14 && y >= b - 14 && y <= b + v + 14));
  const 담기 = (x, y) => { 자리 = ctx.virtualPointer = { x, y }; };
  const 이동시간 = d => Math.round(Math.max(260, Math.min(620, 200 + d * 0.4)));
  // 화살표만 옮긴다(누르지 않음). 도구를 들고 있으면 실제 마우스가 길을 따라간다
  async function 가기(x, y, { 강조 = false, ms = null } = {}) {
    const a = 자리, d = Math.hypot(x - a.x, y - a.y); if (d < 1) return;
    if (!강조 && !짚은안(x, y)) 걷기('커서 이동');
    const 걸림 = ms ?? 이동시간(d) * (들고 ? 1.4 : 1), t0 = Date.now();
    if (들고) { await 따라가기(x, y, 걸림, t0, a); return; }
    ctx.recordMotion({ start: t0, end: t0 + 걸림, x, y, from: a, planned_ms: 걸림, glide: t0 });
    await 쉼(걸림); await p.mouse.move(x, y, { steps: 1 }); 담기(x, y);
  }
  async function 따라가기(x, y, 걸림, t0, a) {
    const 점 = [[t0, a.x, a.y]], n = ctx.rehearsal ? 4 : Math.max(8, Math.round(걸림 / 16));
    for (let k = 1; k <= n; k++) {
      const u = 부드럽게(k / n), X = a.x + (x - a.x) * u, Y = a.y + (y - a.y) * u, w = t0 + 걸림 * k / n - Date.now();
      if (w > 0) await 쉼(w); await p.mouse.move(X, Y); 점.push([Date.now(), X, Y]);
    }
    const t1 = Math.max(Date.now(), 점.at(-1)[0]); 점[점.length - 1] = [점.at(-1)[0], x, y];
    ctx.recordMotion({ start: t0, end: t1, x, y, from: a, planned_ms: t1 - t0, glide: t0, path: 점 }); 담기(x, y);
  }
  // 화면 밖을 누르면 아무 일도 안 일어나는데 리허설은 통과로 나온다(오른쪽 끝 기호의 휴지통이 화면 밖에 걸려 지우기가 빗나갔다) — 멈춘다
  let 크기 = null; const 화면안인가 = async (x, y) => { 크기 ??= await p.evaluate(() => [innerWidth, innerHeight]); if (x < 0 || y < 0 || x > 크기[0] || y > 크기[1]) throw Error(`누를 자리가 화면 밖이다 (${Math.round(x)}, ${Math.round(y)}) — 화면은 ${크기.join('×')}`); };
  const 눌림적기 = () => ctx.recordClick({ x: 자리.x, y: 자리.y, target: '좌표' });
  const mouse = {
    async move(x, y) {
      if (!누름) return 가기(x, y);
      길.push({ x, y });        // 끄는 동안: 부르는 쪽이 잘게 나눈 자리를 모아 두었다가 놓을 때 한 번에 매끄럽게 따라간다
    },
    async down() { await 화면안인가(자리.x, 자리.y); 걷기('누르기'); await 쉼(140); await p.mouse.down(); 눌림적기(); 누름 = true; 길 = []; await 쉼(120); },
    async up() {
      if (길.length) { const 끝 = 길.at(-1), a = 자리, d = Math.hypot(끝.x - a.x, 끝.y - a.y); await 따라가기(끝.x, 끝.y, Math.max(700, Math.min(1500, 500 + d * 1.6)), Date.now(), a); }
      await 쉼(160); await p.mouse.up(); 누름 = false; 길 = null; 들고 = false;
    },
    async click(x, y) { await 화면안인가(x, y); await 가기(x, y); 걷기('누르기'); await 쉼(150); await p.mouse.click(x, y); 눌림적기(); 들고 = false; await 쉼(120); },
    async dblclick(x, y) { await 화면안인가(x, y); await 가기(x, y); 걷기('누르기'); await 쉼(150); await p.mouse.dblclick(x, y); 눌림적기(); 들고 = false; await 쉼(120); },
    async wheel(dx, dy) { 걷기('굴리기'); const n = ctx.rehearsal ? 1 : 8; for (let k = 0; k < n; k++) { await p.mouse.wheel(dx / n, dy / n); await 쉼(45); } },
  };
  const keyboard = {
    async type(글) { 걷기('입력'); let k = 0; for (const c of 글) { await p.keyboard.insertText(c); await 쉼([70, 90, 60, 95, 75][k++ % 5]); } },
    async press(키) { 걷기('입력'); await p.keyboard.press(키); await 쉼(120); },
    async down(키) { await p.keyboard.down(키); }, async up(키) { await p.keyboard.up(키); },
  };
  const 가운데 = b => ({ x: b.x + b.width / 2, y: b.y + b.height / 2 });
  const 감싸기 = L => new Proxy(L, { get: (o, k) => {
    if (k === 'click') return async 옵 => { await o.waitFor({ timeout: 옵?.timeout ?? 5000 }); const b = await o.boundingBox(); if (!b) throw Error('누를 것이 안 보인다: ' + o); const c = 가운데(b); await mouse.click(c.x, c.y); };
    if (['first', 'last', 'nth', 'filter', 'locator', 'getByText'].includes(k)) return (...a) => 감싸기(o[k](...a));
    const v = o[k]; return typeof v === 'function' ? v.bind(o) : v; } });
  const q = new Proxy(p, { get: (o, k) => {
    if (k === 'mouse') return mouse; if (k === 'keyboard') return keyboard;
    if (k === 'waitForTimeout') return ms => (ctx.rehearsal ? o.waitForTimeout(Math.min(ms, 400)) : ctx.sleep(ms));
    if (['locator', 'getByText', 'getByRole'].includes(k)) return (...a) => 감싸기(o[k](...a));
    const v = o[k]; return typeof v === 'function' ? v.bind(o) : v; } });
  // 누른 것처럼 보이기만 한다 — 화면이 사진일 때(밑에 있는 다른 페이지를 누르지 않게)
  const 누른척 = async (x, y) => { await 가기(x, y); 걷기('누르기'); await 쉼(150); 눌림적기(); await 쉼(120); };
  return { p: q, 진짜: p, 누른척, 가기, 쉼, 걷기, 들기: () => { 들고 = true; }, 놓기: () => { 들고 = false; }, 자리: () => 자리, 자리정하기: 담기 };
}
