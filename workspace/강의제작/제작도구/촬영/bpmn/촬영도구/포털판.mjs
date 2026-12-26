// 포털 화면을 다룬다(그리기와 포털을 오가는 편, 포털만 쓰는 편이 함께 쓴다). 대상은 늘 보이는 요소 하나로 찾고, 화면 밖이면 부드럽게 굴려 들인 뒤 누른다.
// 화면마다 되풀이되는 일은 포털화면.mjs의 묶음으로 한다: g.포털.흐름(흐름 화면) · 창(단계 창) · 그림(흐름 그림) · 건(처리 건) · 설비(결함 시뮬레이션). 쓰는 모습은 ../통합_09_07_내그림으로돌리기.mjs를 본다.
// 대상 = { css, 글(이 글이 든 것), 꼭(글이 정확히 이것), 제목([css, 글] — 그 안의 이 요소가 바로 이 글인 줄), 째(같은 것이 여럿일 때 몇 번째 · 0부터), 안(이 css가 두르는 칸 안에서만), 안글 · 안제목 · 안째(그 칸을 고르는 법), 구절(그 요소 안의 이 구절만) }
//   구절을 주면 상자는 그 구절의 글자 자리다(강조 · 짚기에 쓴다). 누를 때는 요소 가운데를 누른다.
// 처리 건 화면은 2초마다 다시 그려지며 줄이 생겨 아래가 밀린다. 그래서 누르기는 화살표가 닿은 뒤 대상을 다시 재고, 그 자리에 정말 그 대상이 있는지 보고 누른다. 앞서 잰 자리를 말 사이에 들고 다니지 않는다.
// 고르는 목록(select)과 파일 고르는 창은 윈도우의 창이라 녹화에 찍히지 않는다 — 누른 뒤 고른 결과만 보인다.
import fs from 'node:fs'; import path from 'node:path'; import { 흐름화면, 단계창, 흐름그림, 처리건, 설비 } from './포털화면.mjs';
export const 포털주소 = process.env.HYD_PORTAL || 'http://127.0.0.1:18088/', 시험포털 = /:181[89]\d\//.test(포털주소);      // 시험포털 = 메모리포털 · 되감기 포털(지식 · 설비가 없다)
export const 찾아재기 = t => {      // 페이지 안에서 돈다 → { x, y, w, h } 또는 { 탈 }
  const 보임 = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.checkVisibility({ checkVisibilityCSS: true }); }, 다듬 = e => (e.textContent || '').trim().replace(/\s+/g, ' '), 제목맞나 = (e, [css, 글]) => [...e.querySelectorAll(css)].some(x => 다듬(x).replace(/\s/g, '') === 글.replace(/\s/g, ''));
  let 뿌리 = [document]; if (t.안) { 뿌리 = [...document.querySelectorAll(t.안)].filter(보임).filter(e => (!t.안글 || 다듬(e).includes(t.안글)) && (!t.안제목 || 제목맞나(e, t.안제목))); 뿌리 = 뿌리.slice(t.안째 || 0, (t.안째 || 0) + 1); if (!뿌리.length) return { 탈: `칸이 없다 ${t.안} ${t.안글 || t.안제목?.[1] || ''}` }; }
  let L = 뿌리.flatMap(r => [...r.querySelectorAll(t.css)]).filter(보임); if (t.글) L = L.filter(e => 다듬(e).includes(t.글)); if (t.꼭) L = L.filter(e => 다듬(e) === t.꼭); if (t.제목) L = L.filter(e => 제목맞나(e, t.제목)); if (t.구절) L = L.filter(e => e.textContent.includes(t.구절));
  if (t.구절 || t.글) L = L.filter(e => !L.some(o => o !== e && e.contains(o)));      // 가장 안쪽 것
  if (t.째 !== undefined) L = L.slice(t.째, t.째 + 1); if (L.length !== 1) return { 탈: `보이는 것이 ${L.length}개: ${JSON.stringify(t)}` };
  const e = L[0]; window.__hydTarget = e; let 상자 = e.getBoundingClientRect(), 줄 = null;
  if (t.구절) { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), 마디 = []; let 온 = ''; for (let n; (n = w.nextNode());) { 마디.push([n, 온.length]); 온 += n.data; } const i = 온.indexOf(t.구절), 자리 = k => { const [n, o] = [...마디].reverse().find(([, o]) => o <= k); return [n, k - o]; }, g = document.createRange(), a = 자리(i), z = 자리(i + t.구절.length - 1); g.setStart(...a); g.setEnd(z[0], z[1] + 1); 줄 = [...g.getClientRects()].filter(r => r.width > 0).map(r => ({ x: r.x, y: r.y, w: r.width, h: r.height })); 상자 = g.getBoundingClientRect(); }
  return { x: 상자.x, y: 상자.y, w: 상자.width, h: 상자.height, 줄 };
};
export class 포털판 {
  constructor(손, ctx) { this.손 = 손; this.p = 손.p; this.ctx = ctx; this.흐름 = new 흐름화면(this); this.창 = new 단계창(this); this.그림 = new 흐름그림(this); this.건 = new 처리건(this); this.설비 = new 설비(this); }
  쉼(ms = 300) { return this.p.waitForTimeout(ms); }
  async 자리(대상) { const r = await this.손.진짜.evaluate(찾아재기, 대상); if (r.탈) throw Error(r.탈); return r; }
  보이나(대상) { return this.손.진짜.evaluate(찾아재기, { 째: 0, ...대상 }).then(r => !r.탈); }
  // 처음 온 학생의 화면으로 연다(「나」 · 접은 메뉴 같은 저장값을 비운다). 경로를 주면 그 화면으로('#/flows' · '#/instances' · '#/scenario'). 앞 절에서 이어지는 절은 비움: false
  async 열기(경로 = '', { 비움 = true } = {}) {
    const p = this.손.진짜, 가기 = 주소 => p.goto(주소, { waitUntil: 'domcontentloaded', timeout: 30000 }); if (비움) { await 가기(포털주소); await p.evaluate(() => { localStorage.clear(); sessionStorage.clear(); }); } await p.goto('about:blank');      // 빈 쪽을 거쳐야 #만 다른 주소도 새로 읽는다
    await 가기(포털주소 + 경로); await p.waitForFunction(() => { const m = /서비스\s*(\d+)\/(\d+)/.exec(document.body.innerText); return m && m[1] === m[2]; }, null, { timeout: 60000 }); await p.waitForTimeout(1500);
    if (!경로 && !시험포털) await this.될때까지(() => { const t = document.querySelector('#mainStages')?.innerText || ''; return !t.includes('읽기 실패') && /\d\s*개 지식 항목/.test(t) && /\d\s*건 (진행 중|내가 할 일)/.test(t) && /\d\s*건 처리 완료/.test(t); }, null, 100, '홈의 카드에 숫자가 다 나오기(「읽기 실패」가 남아 있다)');      // 지식 수를 한 번 못 읽으면 빨간 「읽기 실패」가 30초 남는다 — 그대로 찍으면 편의 첫 화면이 실패로 보인다
  }
  // 처음부터 찍는 편의 1절 준비에서 부른다: 앞에 돌린 것이 남아 있으면 무엇을 되돌려야 하는지 말하고 멈춘다(되돌리기 어려운 것이라 도구가 지우지 않는다)
  async 비었나(흐름이름, 설비 = 'HYD-01') {
    const 묻기 = 길 => this.손.진짜.evaluate(async 길 => { const r = await fetch(API.process + 길); if (!r.ok) throw Error(길 + ' ' + r.status); return r.json(); }, 길), 흐름 = await 묻기('/api/flows'), 건 = await 묻기('/api/instances?limit=100');
    const 남은 = [...(흐름.drafts || []), ...(흐름.versions || [])].some(x => (x.name || x.mapping?.name) === 흐름이름) ? [`흐름 「${흐름이름}」이 남아 있다 — 흐름 화면의 「…」에서 [경보에서 내리기] 뒤 [이 흐름 지우기]`] : [];
    for (const x of 건) if (x.status === 'RUNNING' && String(x.proc_inst_name).endsWith(설비)) 남은.push(`${설비}의 처리 건 「${x.proc_inst_name}」이 열려 있다 — 승인이나 반려로 끝내고 [쿨러 복구]`); if (남은.length) throw Error('시작 상태가 아니다: ' + 남은.join(' / '));
  }
  async 기다림(대상, 초 = 15) { const t0 = Date.now(); for (;;) { const r = await this.손.진짜.evaluate(찾아재기, { 째: 0, ...대상 }); if (!r.탈) return r; if (Date.now() - t0 > 초 * 1000) throw Error(`${초}초 안에 안 나타남 — ${r.탈}`); await this.손.진짜.waitForTimeout(200); } }
  // 사라질 때까지
  async 사라짐(대상, 초 = 30) { const t0 = Date.now(); for (;;) { const r = await this.손.진짜.evaluate(찾아재기, { 째: 0, ...대상 }); if (r.탈) return; if (Date.now() - t0 > 초 * 1000) throw Error(`${초}초 안에 안 사라짐 ${JSON.stringify(대상)}`); await this.손.진짜.waitForTimeout(200); } }
  // 페이지 안의 함수가 참을 낼 때까지 → 그 값. 말 = 무엇을 기다리는지(시간이 지나면 그 말로 멈춘다)
  async 될때까지(함수, 값, 초, 말) { const t0 = Date.now(); for (;;) { const r = await this.손.진짜.evaluate(함수, 값); if (r) return r; if (Date.now() - t0 > 초 * 1000) throw Error(`${초}초를 기다려도 안 됐다: ${말}`); await this.손.진짜.waitForTimeout(150); } }
  // 화면 안으로 굴려 들인다. 높이 = 화면 위에서 몇 할 자리에 둘지. 이미 잘 보이면 굴리지 않는다(꼭이면 보여도 그 높이로 맞춘다)
  async 보이기(대상, 높이 = .4, { 꼭 = false } = {}) {
    for (let k = 0; k < 6; k++) {
      const r = await this.자리(대상); const 일 = await this.손.진짜.evaluate(([r, 높이, 꼭]) => {
        const e = window.__hydTarget; for (let a = e.parentElement; a; a = a.parentElement) {
          const s = getComputedStyle(a), 문서 = a === document.documentElement, 칸 = 문서 ? { top: 0, bottom: innerHeight } : a.getBoundingClientRect(); if (!문서 && !(/(auto|scroll)/.test(s.overflowY) && a.scrollHeight > a.clientHeight + 2)) continue; if (문서 && (document.scrollingElement.scrollHeight <= innerHeight + 2 || e.closest('dialog:modal'))) continue;
          const 위 = Math.max(칸.top, 62), 밑 = Math.min(칸.bottom, innerHeight) - 18; if (!꼭 && r.y >= 위 + 4 && r.y + Math.min(r.h, (밑 - 위) * .8) <= 밑) continue;
          const el = 문서 ? document.scrollingElement : a, dy = r.y - (위 + (밑 - 위 - Math.min(r.h, 밑 - 위)) * 높이); let 갈 = Math.max(-el.scrollTop, Math.min(el.scrollHeight - el.clientHeight - el.scrollTop, dy)); if (문서 && !꼭 && el.scrollTop + 갈 < 100 && r.y + el.scrollTop + r.h <= 밑) 갈 = -el.scrollTop;      // 조금만 남기고 올라가면 맨 위 제목이 반쯤 잘린다 — 맨 위까지 간다
          if (Math.abs(갈) < 3) continue; window.__hydScroll = el; return { dy: 갈 }; }
        return null; }, [r, 높이, 꼭]);
      if (!일) return r; await this.#굴림(일.dy, '찾은칸'); 꼭 = false;
    }
    return this.자리(대상);
  }
  // 화면(칸을 주면 그 css 칸)을 dy만큼 굴린다. 포털은 문서 전체가 구른다
  굴리기(dy, 칸 = null) { return this.#굴림(dy, 칸); }
  async 맨위로() { const y = await this.손.진짜.evaluate(() => document.scrollingElement.scrollTop); if (y > 2) await this.#굴림(-y, null); }
  async #굴림(dy, 칸) { this.손.걷기('굴리기'); const ms = this.ctx.rehearsal ? 0 : Math.round(Math.max(400, Math.min(1500, 260 + Math.abs(dy) * .6))); await this.손.진짜.evaluate(([dy, ms, 칸]) => { const e = 칸 === '찾은칸' ? window.__hydScroll : 칸 ? document.querySelector(칸) : document.scrollingElement, a = e.scrollTop, t0 = performance.now(); e.style.scrollBehavior = 'auto'; if (!ms) { e.scrollTop = a + dy; return; } return new Promise(끝 => { const f = n => { const u = Math.min(1, (n - t0) / ms); e.scrollTop = a + dy * u * u * (3 - 2 * u); u < 1 ? requestAnimationFrame(f) : 끝(); }; requestAnimationFrame(f); }); }, [dy, ms, 칸]); await this.손.쉼(120); }
  async 누르기(대상, { dx = 0, dy = 0 } = {}) {
    const 온 = { ...대상 }; delete 온.구절; await this.보이기(대상); let q = await this.자리(온);
    for (let k = 0; ; k++) {      // 가는 사이 화면이 밀렸으면 다시 간다
      const x = q.x + q.w / 2 + dx, y = q.y + q.h / 2 + dy; await this.p.mouse.move(x, y); const r = await this.자리(온);
      if (Math.hypot(r.x + r.w / 2 - q.x - q.w / 2, r.y + r.h / 2 - q.y - q.h / 2) > 3) { if (k > 4) throw Error('누를 것이 자꾸 움직인다 ' + JSON.stringify(대상)); await this.보이기(온); q = await this.자리(온); continue; }
      const 막음 = await this.손.진짜.evaluate(([x, y]) => { const e = window.__hydTarget, o = document.elementFromPoint(x, y), 판 = n => n.closest?.('.djs-element') || n; return !o || 판(e) === 판(o) || e.contains(o) || o.contains(e) ? '' : `${o.tagName.toLowerCase()}.${String(o.className?.baseVal ?? o.className).slice(0, 60)}`; }, [x, y]); if (막음) throw Error(`누를 자리를 다른 것이 덮고 있다(${막음}): ${JSON.stringify(대상)}`);
      await this.p.mouse.click(x, y); await this.쉼(250); return;
    }
  }
  // 고르는 칸: 오른쪽 끝의 꺾쇠를 누른 뒤 그 글의 항목으로 바꾼다(펼친 목록은 녹화에 찍히지 않는다)
  async 고르기(대상, 글) {
    const r = await this.보이기(대상); await this.누르기(대상, { dx: r.w / 2 - 20 }); await this.손.쉼(420); this.손.걷기('입력'); let ok = '떨어짐';
    // 포털이 답을 받아 창을 다시 그리는 순간이면 방금 찾은 칸이 화면에서 떨어진다 — 거기에 고르면 아무 일도 없이 지나가므로 다시 찾는다
    for (let k = 0; k < 6 && ok === '떨어짐'; k++) { await this.자리(대상); ok = await this.손.진짜.evaluate(글 => { const s = window.__hydTarget; if (!s.isConnected) return '떨어짐'; const L = [...s.options], 맞 = L.filter(o => o.textContent.includes(글)), o = L.find(o => o.textContent.trim() === 글) || (맞.length === 1 ? 맞[0] : null); if (!o) return L.map(o => o.textContent.trim()); s.value = o.value; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); if (s.isConnected) s.blur(); return true; }, 글); }
    if (ok === '떨어짐') throw Error(`「${글}」을 고르는 동안 창이 자꾸 다시 그려진다`); if (ok !== true) throw Error(`고를 것에 「${글}」이 하나로 없다: ${ok.join(' · ')}`); await this.쉼(300);
  }
  목록글(대상) { return this.자리(대상).then(() => this.손.진짜.evaluate(() => [...window.__hydTarget.options].filter(o => o.value).map(o => o.textContent.trim()))); }      // 고르는 칸에 든 것(펼친 목록 대신 글상자로 보일 때)
  // 글 칸: 누르고 글을 넣는다. 긴 글은 덩이로 붙여 넣는다
  async 쓰기(대상, 글, { 지움 = false } = {}) { const r = await this.보이기(대상); await this.누르기(대상, { dx: Math.min(r.w / 2, 160) - r.w / 2, dy: Math.min(r.h / 2, 26) - r.h / 2 }); if (지움) await this.p.keyboard.press('Control+a'); if (글.length <= 40) await this.p.keyboard.type(글); else { this.손.걷기('입력'); for (const 줄 of 글.match(/[^\n]*\n?/g).filter(Boolean)) { await this.손.진짜.keyboard.insertText(줄); await this.손.쉼(110); } } await this.쉼(200); const 든 = await this.손.진짜.evaluate(() => document.activeElement?.value ?? document.activeElement?.textContent ?? ''); if (!든.includes(글)) throw Error(`글 칸에 「${글.slice(0, 30)}」이 들어가지 않았다(지금 「${든.slice(0, 30)}」)`); }
  // 끌어서 값을 정하는 막대(input range)를 잡아 끈다. 끌어 놓은 값이 조금 어긋나면 화살표 키로 맞춘다
  async 막대(대상, 값) {
    const r = await this.보이기(대상), z = await this.손.진짜.evaluate(() => { const e = window.__hydTarget; return { v: +e.value, a: +e.min, b: +e.max }; }), 곳 = v => r.x + 8 + (r.w - 16) * (v - z.a) / (z.b - z.a), y = r.y + r.h / 2, 지금 = async () => { await this.자리(대상); return this.손.진짜.evaluate(() => +window.__hydTarget.value); };
    await this.p.mouse.move(곳(z.v), y); await this.p.mouse.down(); await this.p.mouse.move(곳(값), y); await this.p.mouse.up(); await this.쉼(300);
    for (let k = 0, v; k < 12; k++) { v = await 지금(); if (v === 값) return; await this.손.진짜.evaluate(() => window.__hydTarget.focus({ preventScroll: true })); await this.p.keyboard.press(v > 값 ? 'ArrowLeft' : 'ArrowRight'); } throw Error(`막대가 ${값}에 맞지 않는다(지금 ${await 지금()})`);
  }
  // 파일 칸을 누르고 파일을 넣는다(고르는 창은 찍히지 않는다)
  async 파일넣기(대상, 파일) { const 글 = fs.readFileSync(파일), [fc] = await Promise.all([this.손.진짜.waitForEvent('filechooser', { timeout: 15000 }), this.누르기(대상)]); await fc.setFiles({ name: path.basename(파일), mimeType: 'application/octet-stream', buffer: 글 }); await this.쉼(500); }
  // 왼쪽 메뉴: 묶음을 펴고 그 화면을 연다(묶음 이름은 대본의 말, 탭은 data-tab 값). 묶음이 없는 메뉴(홈 main · 처리 건 instances · 흐름 flows)는 묶음에 null
  메뉴줄(탭) { return { css: `#menuList a[data-tab="${탭}"]` }; }
  메뉴묶음(묶음) { return { css: '#menuList summary', 글: 묶음 }; }
  async 메뉴(묶음, 탭) { if (묶음 && !await this.보이나(this.메뉴줄(탭))) { await this.누르기(this.메뉴묶음(묶음)); await this.기다림(this.메뉴줄(탭), 5); await this.쉼(300); } await this.누르기(this.메뉴줄(탭)); await this.될때까지(t => !!document.querySelector(`#view-${t}.active`), 탭, 10, `화면 ${탭}이 열리기`); await this.쉼(500); }
}
