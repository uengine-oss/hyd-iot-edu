// 살아 있는 포털 위에 메모장 창을 띄우고, 화면에서 본 값을 옮겨 적는 모습을 보인다. 창은 메모쓰기.py가 걸음마다 찍은 진짜 메모장이고(본보기 ../사진_11_03.py), 써지는 모습은 찍어 둔 글자 자리를 따라 사진을 드러낸 것이다.
//   const 답 = 메모(g, 둠, '답안지');
//   await 답.열기('아래', '시작')      그 걸음까지 적힌 창을 띄운다(걸음을 안 주면 지금 걸음 그대로). 자리: 크게 · 가운데 · 아래(위에 표를 두고 옮겨 적을 때) · 왼쪽(처리 건 · 스킬처럼 오른쪽 칸을 읽을 때) · 오른쪽 · 반 · 반아래(오른쪽 반이 ChatGPT일 때)
//   await 답.쓰기('답1')               다음 걸음의 사진으로 넘어가며 새로 적은 글이 한 글자씩 써진다. { 초 } = 다 쓰는 데 걸릴 시간의 한도(그보다 짧은 글은 사람 빠르기로), { 강조둠: true } = 포털에 그어 둔 강조를 남긴 채 쓴다(어디를 보고 적는지 보이게), { 한번에: true } = 저장 · 번호 고치기처럼 바로 바뀐다
//   await 답.짚기('근1번호', 구절)      그 조각(의 구절)이 보이게 굴린 뒤 강조한다. 여러 조각을 함께: 답.줄들(['답1', '답2']). 자리만 필요하면 await 답.곳('근1번호', 구절) → { 줄들 }
//   await 봄(g, 대상, 모양, 옵) · await 누름(g, 대상)    포털화면의 보며 · 포털판의 누르기와 같되, 메모장이 가리는 자리면 굴려서 비키고 그래도 가리면 멈춘다
// 걸음은 둠.메모에 남는다. 편 파일의 준비에서 await 메모차림(g, 둠, { 답안지: ['아래', '시작'] })으로 그 구간이 시작할 때의 창을 바로 놓으면, 가운데 구간부터 다시 찍어도 앞 구간 끝 화면과 같다(적지 않은 문서는 닫는다).
import fs from 'node:fs/promises'; import { 미리 } from './포털화면.mjs';
const 자리표 = {      // [판형, 프레임 px 자리] — 폭은 찍은 창의 폭 그대로다
  크게: ['넓게', { x: 372, y: 64, h: 980 }], 가운데: ['넓게', { x: 372, y: 150, h: 330 }], 아래: ['아래', { x: 640, y: 640, h: 424 }], 왼쪽: ['좁게', { x: 12, y: 84, h: 976 }], 오른쪽: ['좁게', { x: 1160, y: 84, h: 976 }], 반: ['반', { x: 0, y: 0, h: 1080 }], 반아래: ['반', { x: 0, y: 600, h: 480 }] };
const 그리기 = (g, 일, 값) => g.손.진짜.evaluate(([일, 값]) => {      // 메모창: 페이지 안에서 돈다
  const k = innerWidth / 1920, r = document.getElementById('hyd-layer'), id = 'hyd-memo-' + 값.문서; let e = document.getElementById(id);
  const 방치우기 = () => { const s = document.getElementById('hyd-memo-room'), z = document.scrollingElement; if (s && !document.querySelector('[data-hyd-memo][data-room]') && z.scrollTop + innerHeight <= z.scrollHeight - innerHeight * .62) s.remove(); };      // 굴린 자리가 빈자리까지 내려가 있으면 화면이 튀지 않게 두었다가 다음에 치운다
  if (일 === '닫기') { e?.remove(); 방치우기(); return true; }
  const 몸 = () => e.querySelector('[data-memo-body]'), 바탕 = (n, dy) => { n.style.background = `#fff url(${e._src}) 0 ${dy * k}px / ${e._p.폭 * k}px ${e._p.높이 * k}px no-repeat`; };
  const 입히기 = () => { const p = e._p; 바탕(e.children[0], 0); 바탕(몸().firstChild, -p.머리); 바탕(e.children[2], -(p.높이 - p.꼬리)); Object.assign(몸().firstChild.style, { height: (p.높이 - p.머리 - p.꼬리) * k + 'px' }); e.children[0].style.height = p.머리 * k + 'px'; e.children[2].style.height = p.꼬리 * k + 'px'; };
  if (일 === '놓기') return (async () => {
    const i = new Image(); i.src = 값.src; await i.decode(); const 새 = !e; if (새) { e = document.createElement('div'); e.id = id; e.dataset.hydMemo = 값.문서; e.style.cssText = 'position:absolute;z-index:2;display:flex;flex-direction:column;overflow:hidden;background:#fff'; e.innerHTML = '<div style="flex:none"></div><div data-memo-body style="flex:1;min-height:0;overflow:hidden;position:relative"><div style="position:relative;will-change:transform"></div></div><div style="flex:none"></div>'; }
    if (e !== r.lastElementChild) r.append(e); e._src = 값.src; e._p = 값.판; Object.assign(e.style, { left: 값.자리.x * k + 'px', top: 값.자리.y * k + 'px', width: 값.판.폭 * k + 'px', height: 값.자리.h * k + 'px', borderRadius: 7 * k + 'px', boxShadow: `0 ${12 * k}px ${44 * k}px rgba(20,30,50,.34)` }); 입히기(); 몸().scrollTop = 값.굴린 * k;
    if (값.방) e.dataset.room = ''; else { delete e.dataset.room; 방치우기(); } if (값.방 && !document.getElementById('hyd-memo-room')) { const s = document.createElement('style'); s.id = 'hyd-memo-room'; s.textContent = '#content .page{padding-bottom:62vh!important}'; document.head.append(s); }      // 표의 끝줄도 창 위로 굴려 올릴 수 있게 쪽 아래에 빈자리를 둔다
    if (새 && 값.보임) e.animate([{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], { duration: 190 }); return true; })();
  if (!e) throw Error('메모장 창이 열려 있지 않다: ' + 값.문서);
  if (일 === '굴리기') { const b = 몸(), a = b.scrollTop, dy = 값.y * k - a, t0 = performance.now(); if (!값.ms) { b.scrollTop = 값.y * k; return true; } return new Promise(끝 => { const f = n => { const u = Math.min(1, (n - t0) / 값.ms); b.scrollTop = a + dy * u * u * (3 - 2 * u); u < 1 ? requestAnimationFrame(f) : 끝(true); }; requestAnimationFrame(f); }); }
  const 그려질때 = () => new Promise(q => requestAnimationFrame(() => requestAnimationFrame(q)));      // 사진을 바꾸거나 굴린 바로 뒤에는 새로 드러난 곳이 한순간 비어 보인다
  if (일 === '쓰기') return (async () => {      // 새 사진을 깔고, 아직 안 쓴 글자는 흰 종이로 가렸다가 글자 자리를 따라 걷는다
    const i = new Image(); i.src = 값.src; await i.decode(); e._src = 값.src; e._p = 값.판; const 속 = 몸().firstChild, 덮 = 값.줄.map(z => { const d = document.createElement('div'); d.style.cssText = `position:absolute;background:#fff;left:${z.x * k}px;top:${(z.y - 값.판.머리) * k}px;width:${(z.r - z.x + 3) * k}px;height:${z.h * k}px`; 속.append(d); return d; }), 커 = document.createElement('div'); 커.style.cssText = `position:absolute;width:${2 * k}px;background:#111`; 속.append(커); 입히기(); await 그려질때();
    const t0 = performance.now(); let n = 0; for (const [j, z] of 값.줄.entries()) { Object.assign(커.style, { top: (z.y - 값.판.머리) * k + 'px', height: z.h * k + 'px' }); const 밑 = (z.y + z.h - 값.판.머리) * k - 몸().clientHeight + 6 * k; if (밑 > 몸().scrollTop) 몸().scrollTop = 밑; for (const x of z.끝들) { n++; 덮[j].style.left = x * k + 'px'; 덮[j].style.width = Math.max(0, z.r - x + 3) * k + 'px'; 커.style.left = x * k + 'px'; const w = t0 + 값.ms * n - performance.now(); if (w > 0) await new Promise(q => setTimeout(q, w)); } 덮[j].remove(); }
    커.remove(); await 그려질때(); return 몸().scrollTop / k; })();
  throw Error('메모창: 모르는 일 ' + 일);
}, [일, 값]);
export const 메모집 = { 이름: '' };      // 사진 폴더 이름(편 파일의 사진). 편 파일 머리에서 메모집.이름 = 사진
const 표들 = new Map(), 그림들 = new Map(), 집 = () => { if (!메모집.이름) throw Error('메모집.이름을 정하지 않았다(편 파일의 사진 폴더 이름)'); return 메모집.이름; };
class 메모창 {
  constructor(g, 둠, 문서) { this.g = g; this.둠 = 둠; this.문서 = 문서; this.m = (둠.메모 ||= {})[문서] ||= { 걸음: null, 자리: null, 굴린: 0 }; }
  async #표() { const f = this.g.파일(`../사진/${집()}/메모.json`); if (!표들.has(f)) 표들.set(f, JSON.parse(await fs.readFile(f, 'utf8'))); const t = 표들.get(f)[this.문서]; if (!t) throw Error(`메모.json에 「${this.문서}」가 없다`); return t; }
  async #판(걸음 = this.m.걸음, 자리 = this.m.자리) { const t = (await this.#표()).걸음[걸음], 판형 = 자리표[자리]?.[0], p = t?.판형[판형]; if (!p) throw Error(`메모장 사진이 없다: ${this.문서} · ${걸음} · ${자리}(${판형}) — 사진 스크립트의 판형을 본다`); return { ...t, ...p, 판형, 놓을: 자리표[자리][1], 보임높: 자리표[자리][1].h - p.머리 - p.꼬리 }; }
  async #src(걸음, 판형) { const f = this.g.파일(`../사진/${집()}/메모_${this.문서}_${걸음}_${판형}.png`); if (!그림들.has(f)) 그림들.set(f, 'data:image/png;base64,' + (await fs.readFile(f)).toString('base64')); return 그림들.get(f); }
  // 조각(의 구절)이 차지하는 글자들을 눈에 보이는 줄마다: { x, y, r(오른쪽 끝), h, 끝들(글자마다의 오른쪽 끝) } — 창 그림 px
  #줄(p, 조각, 구절) { let i = 0; for (const [n, 글] of p.조각) { if (n !== 조각) { i += 글.length; continue; } const s = 구절 ? 글.indexOf(구절) : 글.search(/\S/), 끝 = 구절 ? s + 구절.length : 글.trimEnd().length; if (s < 0) throw Error(`메모장 「${this.문서}」의 「${조각}」에 「${구절}」이 없다`); if (구절 && 글.indexOf(구절, s + 1) >= 0) throw Error(`메모장 「${this.문서}」의 「${조각}」에 「${구절}」이 두 번`); const L = [];
    for (let j = i + s; j < i + 끝; j++) { const q = p.점[j]; if (!q) continue; const 다 = p.점[j + 1], r = 다 && 다[1] === q[1] && 다[0] > q[0] ? 다[0] : q[0] + (/[ -~]/.test(p.글[j]) ? .5 : .82) * p.줄높, 앞 = L.at(-1); if (앞 && 앞.y === q[1]) { 앞.r = r; 앞.끝들.push(r); } else L.push({ x: q[0], y: q[1], r, h: p.줄높, 끝들: [r] }); } return L; } throw Error(`메모장 「${this.문서}」 ${this.m.걸음}에 조각 「${조각}」이 없다`); }
  async 글() { return (await this.#표()).걸음[this.m.걸음].글; }
  async 열기(자리 = this.m.자리, 걸음 = this.m.걸음, { 바로 = false } = {}) {
    if (!걸음) throw Error('처음 여는 메모장은 걸음을 준다: ' + this.문서); const g = this.g, p = await this.#판(걸음, 자리), 넘침 = Math.max(0, Math.max(0, ...p.점.filter(Boolean).map(q => q[1])) + p.줄높 - p.머리 - p.보임높 + 8);
    g.손.걷기('창'); await g.층.오른쪽자리();      // 층의 바탕(#hyd-layer)이 없으면 이것이 만들고, 모달이 떠 있으면 그 위로 올린다
    if (this.m.자리 !== 자리) this.m.굴린 = 0; this.m.굴린 = Math.min(this.m.굴린, 넘침); Object.assign(this.m, { 자리, 걸음 }); await 그리기(g, '놓기', { 문서: this.문서, src: await this.#src(걸음, p.판형), 판: { 폭: p.폭, 높이: p.높이, 머리: p.머리, 꼬리: p.꼬리 }, 자리: p.놓을, 굴린: this.m.굴린, 방: ['아래', '반아래'].includes(자리), 보임: !바로 && !g.ctx.rehearsal }); if (!바로) await g.손.쉼(230);
  }
  async 닫기() { this.m.자리 = null; this.g.손.걷기('창'); await 그리기(this.g, '닫기', { 문서: this.문서 }); }
  async 쓰기(걸음, { 초 = 6, 강조둠 = false, 한번에 = false } = {}) {
    const g = this.g, p = await this.#판(걸음), 줄 = 한번에 ? [] : p.새.filter(n => p.조각.some(z => z[0] === n && z[1].trim())).sort((a, b) => p.조각.findIndex(z => z[0] === a) - p.조각.findIndex(z => z[0] === b)).flatMap(n => this.#줄(p, n)), n = 줄.reduce((s, z) => s + z.끝들.length, 0);
    if (!강조둠) g.손.걷기('입력'); if (줄.length) await this.#들이기(p, 줄, 0); this.m.걸음 = 걸음; const r = await 그리기(g, '쓰기', { 문서: this.문서, src: await this.#src(걸음, p.판형), 판: { 폭: p.폭, 높이: p.높이, 머리: p.머리, 꼬리: p.꼬리 }, 줄, ms: g.ctx.rehearsal ? 0 : Math.min(74, 초 * 1000 / Math.max(1, n)) }); if (typeof r === 'number') this.m.굴린 = r; await g.손.쉼(120);
  }
  // 그 줄들이 창 안에 다 보이게 굴린다(첫 줄이 우선)
  async #들이기(p, 줄, ms) { const 위 = Math.min(...줄.map(z => z.y)) - p.머리, 밑 = Math.max(...줄.map(z => z.y + z.h)) - p.머리, a = this.m.굴린; if (밑 - 위 > p.보임높 - 8) throw Error(`메모장 「${this.문서}」의 짚을 줄들이 멀어 「${this.m.자리}」 창에 함께 보이지 않는다 — 따로 짚거나 큰 자리로 연다`); if (위 >= a + 4 && 밑 <= a + p.보임높 - 4) return; const y = Math.max(0, Math.min(위 - 6, 위 < a + 4 ? 위 - p.줄높 : 밑 - p.보임높 + p.줄높)); this.m.굴린 = y; await 그리기(this.g, '굴리기', { 문서: this.문서, y, ms: this.g.ctx.rehearsal ? 0 : ms }); }
  #틀로(p, 줄) { return 줄.map(z => ({ 프레임: { x: p.놓을.x + z.x, y: p.놓을.y + z.y - this.m.굴린, w: z.r - z.x, h: z.h - 2 } })); }
  async 곳(조각들, 구절) { const p = await this.#판(), L = [].concat(조각들).flatMap(n => this.#줄(p, n, 구절)); await this.#들이기(p, L, 320); return { 줄들: this.#틀로(p, L) }; }
  async 짚기(조각, 구절, 모양 = 'band', 옵 = {}) { const 곳 = await this.곳(조각, 구절); await this.g.강조(모양 === 'box' && 곳.줄들.length > 1 ? { 묶음: 곳.줄들 } : 곳, 모양, 옵); }
  줄들(조각들, 모양 = 'band', 옵 = {}) { return this.짚기(조각들, undefined, 모양, 옵); }
  // 창 제목(저장한 이름)을 두른다
  async 제목짚기(옵 = {}) { const p = await this.#판(); await this.g.강조({ 프레임: { x: p.놓을.x + 14, y: p.놓을.y + 6, w: 250, h: 23 } }, 'box', { 둘레: 0, ...옵 }); }
}
export const 메모 = (g, 둠, 문서) => new 메모창(g, 둠, 문서);
export async function 메모차림(g, 둠, 연 = {}) { for (const 문서 of new Set([...Object.keys(둠.메모 || {}), ...Object.keys(연)])) { const m = 메모(g, 둠, 문서); if (!연[문서]) { m.m.자리 = null; await g.층.오른쪽자리(); await 그리기(g, '닫기', { 문서 }); } } for (const [문서, [자리, 걸음]] of Object.entries(연)) { const m = 메모(g, 둠, 문서); if (m.m.자리 !== 자리 || m.m.걸음 !== 걸음) m.m.굴린 = 0; await m.열기(자리, 걸음, { 바로: true }); } }

const 가림 = (g, r) => g.손.진짜.evaluate(b => { for (const e of document.querySelectorAll('[data-hyd-memo]')) { const q = e.getBoundingClientRect(); if (b.x < q.right && b.x + b.w > q.left && b.y < q.bottom && b.y + b.h > q.top) return e.dataset.hydMemo; } return ''; }, r);
async function 들이기(g, 대상) { let r = await g.포털.보이기(대상); if (!await 가림(g, r)) return; await g.포털.보이기(대상, .12, { 꼭: true }); r = await g.포털.자리(대상); const 왜 = await 가림(g, r); if (왜) throw Error(`메모장 「${왜}」이 가린다: ${JSON.stringify(대상)}`); }
// 표의 칸은 옆 칸까지 넓어서, 칸을 두르면 네모가 옆 칸의 첫 글자를 긋는다. 대상에 글만: true가 있으면 그 안의 글만 두른다(줄이 촘촘하면 위아래: -2처럼 더 바짝)
const 차례로 = async (L, f) => { const R = []; for (const x of L) R.push(await f(x)); return R; };
const 글자리 = async (g, x) => { if (!x.글만 || x.구절) return x; await g.포털.자리(x); return g.손.진짜.evaluate(위 => { const r = document.createRange(); r.selectNodeContents(window.__hydTarget); const b = r.getBoundingClientRect(); return { x: b.x - 4, y: b.y - 위, w: b.width + 8, h: b.height + 위 * 2 }; }, x.위아래 ?? 3); };
export async function 봄(g, 대상, 모양 = 대상.구절 ? 'band' : 'box', 옵 = {}) { const L = (대상.줄들 || 대상.묶음 || [대상]).filter(x => x.css); if (L.length) { await 들이기(g, L.at(-1)); if (L.length > 1) await 들이기(g, L[0]); } if (모양 === 'box' && L.some(x => x.글만)) 대상 = 대상.줄들 ? { 줄들: await 차례로(대상.줄들, x => 글자리(g, x)) } : await 글자리(g, 대상); await (await 미리(g, 대상, 모양, 옵))(); }
export async function 누름(g, 대상, 옵) { await 들이기(g, 대상); await g.포털.누르기(대상, 옵); }
// 사진을 찍을 때 쓴 값(정비 요청 번호 · 유온 …)
export const 메모값 = async g => JSON.parse(await fs.readFile(g.파일(`../사진/${집()}/메모.json`), 'utf8')).값;
