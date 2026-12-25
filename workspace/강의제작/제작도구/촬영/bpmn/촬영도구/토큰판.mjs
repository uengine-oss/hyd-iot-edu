// 토큰을 움직여 보는 페이지(bpmn-io.github.io/bpmn-js-token-simulation)를 다룬다. 기호는 이름으로 찾고, 토큰이 멈춘 것과 끝난 것은 화면의 단추와 Finished 글로 안다.
import fs from 'node:fs'; import path from 'node:path';
export const 토큰주소 = 'https://bpmn-io.github.io/bpmn-js-token-simulation/modeler.html';
export class 토큰판 {
  constructor(손) { this.손 = 손; this.p = 손.p; }
  쉼(ms = 300) { return this.p.waitForTimeout(ms); }
  // 토큰 색은 페이지가 뜰 때 아무렇게나 골라진다 — 빨강이 나오면 강조 선과 섞이고 잘못된 것처럼 보여, 이 페이지에서만 늘 남보라 · 하늘 · 남색 · 보라 · 분홍 · 청록이 차례로 나오게 고른다(씨앗 a가 정한다)
  async 열기() {
    await this.손.진짜.addInitScript(() => { if (!location.href.includes('token-simulation')) return; let a = 52; Math.random = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; });
    await this.손.진짜.goto(토큰주소, { waitUntil: 'load', timeout: 60000 }); await this.손.진짜.waitForSelector('.djs-shape'); await this.쉼(1200); }
  // 파일을 화면 위에 끌어다 놓는다(탐색기 창은 사진으로 보이고, 놓는 일은 페이지에 파일을 건넨다)
  async 놓기(f) {
    const h = await this.손.진짜.evaluateHandle(([t, n]) => { const d = new DataTransfer(); d.items.add(new File([t], n, { type: 'application/xml' })); return d; }, [fs.readFileSync(f, 'utf8'), path.basename(f)]);
    for (const e of ['dragenter', 'dragover', 'drop']) { await this.손.진짜.dispatchEvent('body', e, { dataTransfer: h }); await this.손.진짜.waitForTimeout(80); } await this.쉼(1200);
  }
  async 내리기(dy = 140, x = 700, y = 660, dx = 0) { await this.p.mouse.move(x, y); await this.p.mouse.down(); await this.p.mouse.move(x + dx, y + dy); await this.p.mouse.up(); await this.쉼(350); }
  async 켜고끄기() { await this.p.locator('.bts-toggle-mode').first().click(); await this.쉼(500); }
  async 찾기(글, 앞 = '') { const r = await this.p.evaluate(([g, a]) => { const 같게 = t => t.replace(/\s/g, ''); for (const e of document.querySelectorAll('.djs-shape[data-element-id]')) { const v = e.querySelector(':scope > .djs-visual'); if (e.dataset.elementId.startsWith(a) && v && 같게(v.textContent) === 같게(g)) return e.dataset.elementId.replace(/_label$/, ''); } return null; }, [글, 앞]); if (!r) throw Error('이름이 없다 ' + 글); return r; }
  자리(id) { return this.p.evaluate(i => { const b = document.querySelector(`.djs-element[data-element-id="${i}"] > .djs-visual`).getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; }, id); }
  async 가운데(id) { const r = await this.자리(id); return { x: r.x + r.w / 2, y: r.y + r.h / 2 }; }
  단추자리(id, 제목) { return this.p.locator(`.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]`).first(); }
  // 그 네모에 마우스를 올린다(올려야 나오는 단추가 있다)
  async 올리기(id) { const c = await this.가운데(id); await this.p.mouse.move(c.x, c.y); await this.쉼(200); }
  async 단추(id, 제목, { 올림 = true } = {}) { if (올림) await this.올리기(id); await this.단추자리(id, 제목).click(); await this.쉼(300); }
  // 네모 테두리에 붙은 시계(여럿이면 붙은 네모의 이름으로)
  시계(붙은곳 = '') {
    return this.p.evaluate(b => {
      const 네모 = [...document.querySelectorAll('.djs-shape[data-element-id^="Activity"]')].map(y => y.querySelector(':scope > .djs-visual')).filter(v => v && (!b || v.textContent.replace(/\s/g, '') === b.replace(/\s/g, '')));
      const L = [...document.querySelectorAll('.djs-shape[data-element-id^="Event"]')].filter(x => { const r = x.querySelector(':scope > .djs-visual').getBoundingClientRect(), cx = r.x + r.width / 2, cy = r.y + r.height / 2; return 네모.some(v => { const q = v.getBoundingClientRect(); return cx > q.x - 4 && cx < q.right + 4 && Math.abs(cy - q.bottom) < 8; }); });
      return L[0] ? L[0].dataset.elementId.replace(/_label$/, '') : null; }, 붙은곳);
  }
  선들() { return this.p.evaluate(() => [...document.querySelectorAll('.djs-connection[data-element-id]')].map(x => { const q = [...x.querySelectorAll('.djs-visual path')].find(y => !y.closest('defs') && y.getTotalLength() > 1); if (!q) return null; const m = q.getScreenCTM(), P = t => { const n = q.getPointAtLength(q.getTotalLength() * t); return { x: n.x * m.a + m.e, y: n.y * m.d + m.f }; }; return { id: x.dataset.elementId, a: P(0), z: P(1), 가운데: P(.5), 흐림: /144, 144, 144/.test(q.getAttribute('style') || '') }; }).filter(Boolean)); }
  async 선(a, c) { const A = await this.자리(a), C = await this.자리(c), 안 = (q, r) => q.x > r.x - 14 && q.x < r.x + r.w + 14 && q.y > r.y - 14 && q.y < r.y + r.h + 14; const f = (await this.선들()).find(l => 안(l.a, A) && 안(l.z, C)); if (!f) throw Error('화살표를 못 찾음'); return f; }
  async 진한가(g, c) { return !(await this.선(g, c)).흐림; }
  // 마름모의 단추를 눌러 그 길이 진해질 때까지 바꾼다
  async 길(g, c) { for (let k = 0; k < 4; k++) { if (await this.진한가(g, c)) return; await this.단추(g, 'Set Sequence Flow'); } throw Error('길이 안 바뀐다'); }
  // 토큰이 그 기호에 와서 멈출 때까지 · 그 기호 위에 Finished가 뜰 때까지
  async 멈춤(id, ms = 20000) { await this.손.진짜.waitForFunction(i => { const e = [...document.querySelectorAll(`.djs-overlays[data-container-id="${i}"] .bts-context-pad`)].find(x => x.title === 'Trigger Event'); return e && e.getBoundingClientRect().width > 0; }, id, { timeout: ms }); await this.쉼(300); }
  async 끝남(id, ms = 40000) { await this.손.진짜.waitForFunction(i => [...document.querySelectorAll(`.djs-overlays[data-container-id="${i}"] .bts-element-notification`)].some(x => /Finished/.test(x.textContent)), id, { timeout: ms }); await this.쉼(200); }
}
