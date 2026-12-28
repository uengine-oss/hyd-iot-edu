// demo.bpmn.io를 사람처럼 마우스와 글자로 눌러 보며 큐마다 화면을 찍는다. 쓰는 법: 시나리오(09_04.mjs 같은 것)가 불러 쓴다.
// 도형은 새로 생긴 id로 붙들고, 누를 자리는 그때 화면에서 다시 잰다. 안 되면 그 큐에서 멈춘다(어느 말이 틀렸는지 보려고).
import fs from 'fs'; import path from 'path'; import { playwright } from '../../../포털/촬영도구/env.mjs';
const { chromium } = playwright();
export async function 열기(폴더, { 너비 = 1600, 높이 = 900 } = {}) {
  const b = await chromium.launch(), c = await b.newContext({ viewport: { width: 너비, height: 높이 }, locale: 'ko-KR', acceptDownloads: true }), p = await c.newPage();
  fs.mkdirSync(폴더, { recursive: true }); return new 판(b, c, p, 폴더);
}
class 판 {
  constructor(b, c, p, d) { Object.assign(this, { b, c, p, d, 찍음: [] }); }
  쉼(ms = 250) { return this.p.waitForTimeout(ms); }
  async 찍기(큐) { await this.쉼(150); await this.p.screenshot({ path: path.join(this.d, 큐 + '.png') }); this.찍음.push(큐); }
  async 첫화면() { await this.p.goto('https://demo.bpmn.io', { waitUntil: 'load', timeout: 60000 }); await this.쉼(1500); }
  async 쿠키() { const r = this.p.getByText('Reject Non-Essential'); if (await r.count()) { await r.first().click(); await this.쉼(400); } }
  async 새그림() { await this.p.getByText('create', { exact: true }).first().click(); await this.p.waitForSelector('.djs-palette'); await this.쉼(600); }
  async 파일열기(f) { if (!(await this.p.locator('.djs-palette').count()) ) { } const [fc] = await Promise.all([this.p.waitForEvent('filechooser'), this.p.locator('[title="open BPMN diagram from local file system"]').first().click()]); await fc.setFiles(f); await this.p.waitForSelector('.djs-shape'); await this.쉼(900); }
  도형들() { return this.p.evaluate(() => [...document.querySelectorAll('.djs-shape[data-element-id]')].map(x => x.dataset.elementId).filter(i => !i.endsWith('_label'))); }
  선들() { return this.p.evaluate(() => [...document.querySelectorAll('.djs-connection[data-element-id]')].map(x => x.dataset.elementId).filter(i => !i.endsWith('_label'))); }
  async 자리(id) { const r = await this.p.evaluate(i => { const e = document.querySelector(`.djs-element[data-element-id="${i}"] > .djs-visual`); if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; }, id); if (!r) throw Error('도형이 없다 ' + id); return r; }
  async 선가운데(id, 몫 = .5) { const r = await this.p.evaluate(([i, t]) => { const q = [...document.querySelectorAll(`.djs-connection[data-element-id="${i}"] > .djs-visual path`)].find(x => !x.closest("defs") && x.getTotalLength() > 1); if (!q) return null; const n = q.getPointAtLength(q.getTotalLength() * t), m = q.getScreenCTM(); return { x: n.x * m.a + m.e, y: n.y * m.d + m.f }; }, [id, 몫]); if (!r) throw Error('선이 없다 ' + id); return r; }
  // 도형 a에서 c로 가는 화살표의 id
  async 선찾기(a, c) { const A = await this.자리(a), C = await this.자리(c), 안 = (q, r) => q.x > r.x - 14 && q.x < r.x + r.w + 14 && q.y > r.y - 14 && q.y < r.y + r.h + 14; for (const i of await this.선들()) if (안(await this.선가운데(i, 0), A) && 안(await this.선가운데(i, 1), C)) return i; throw Error('화살표를 못 찾음'); }
  // 고른 상자의 오른쪽 아래 점을 잡고 끈다
  async 크기(id, dx, dy) { await this.누르기(id); const h = await this.p.locator('.djs-resizer-se .djs-resizer-hit').first().boundingBox(); const x = h.x + h.width / 2, y = h.y + h.height / 2; await this.p.mouse.move(x, y); await this.p.mouse.down(); for (let k = 1; k <= 10; k++) await this.p.mouse.move(x + dx * k / 10, y + dy * k / 10); await this.쉼(150); await this.p.mouse.up(); await this.쉼(400); }
  // 고른 상자의 점(s · e · se …)을 잡고 끈다
  async 점끌기(id, 쪽, dx, dy) { if (!await this.p.locator(`.djs-resizer-${쪽} .djs-resizer-hit`).count()) { if (id.startsWith('Participant')) await this.상자고르기(id); else await this.누르기(id); } const h = await this.p.locator(`.djs-resizer-${쪽} .djs-resizer-hit`).first().boundingBox(); const x = h.x + h.width / 2, y = h.y + h.height / 2; await this.p.mouse.move(x, y); await this.p.mouse.down(); for (let k = 1; k <= 10; k++) await this.p.mouse.move(x + dx * k / 10, y + dy * k / 10); await this.쉼(150); await this.p.mouse.up(); await this.쉼(400); }
  // 화살표를 한 번 눌러 고른 뒤, 그 자리의 줄을 잡고 끈다
  async 선끌기(id, 몫, dx, dy) { const r = await this.선가운데(id, 몫); await this.p.mouse.click(r.x, r.y); await this.쉼(500); await this.p.mouse.move(r.x, r.y); await this.p.mouse.down(); for (let k = 1; k <= 10; k++) await this.p.mouse.move(r.x + dx * k / 10, r.y + dy * k / 10); await this.쉼(150); await this.p.mouse.up(); await this.쉼(400); }
  // 화면의 한 점에서 맨 위에 있는 줄을 한 번 누르고, 그대로 잡아 끈다(어느 화살표가 잡히는지는 bpmn.io가 정한다)
  async 점에서끌기(a, dx, dy) { await this.p.mouse.click(a.x, a.y); await this.쉼(500); await this.p.mouse.move(a.x, a.y); await this.p.mouse.down(); for (let k = 1; k <= 10; k++) await this.p.mouse.move(a.x + dx * k / 10, a.y + dy * k / 10); await this.쉼(150); await this.p.mouse.up(); await this.쉼(400); }
  async 선누르기점(x, y) { await this.p.mouse.click(x, y); await this.쉼(500); }
  async 잡아끌기(a, dx, dy) { await this.p.mouse.move(a.x, a.y); await this.p.mouse.down(); for (let k = 1; k <= 10; k++) await this.p.mouse.move(a.x + dx * k / 10, a.y + dy * k / 10); await this.쉼(150); await this.p.mouse.up(); await this.쉼(400); }
  async 선이름_찾아(_, a, c, 글) { await this.선이름(await this.선찾기(a, c), 글); }
  async 세로벌리기(x, y, dy) { await this.도구('space-tool'); await this.p.mouse.move(x, y, { steps: 4 }); await this.p.mouse.down(); for (let k = 1; k <= 10; k++) await this.p.mouse.move(x, y + dy * k / 10); await this.쉼(150); await this.p.mouse.up(); await this.쉼(400); }
  async 줄들() { const L = await this.p.evaluate(() => [...document.querySelectorAll('.djs-shape[data-element-id^="Lane"]')].map(x => { const b = x.querySelector(':scope > .djs-visual').getBoundingClientRect(); return { id: x.dataset.elementId, x: b.x, y: b.y, w: b.width, h: b.height }; }).filter(o => !o.id.endsWith('_label'))); return L.sort((a, b) => a.y - b.y); }
  // 줄이나 큰 상자의 왼쪽 띠를 두 번 눌러 이름을 적는다
  async 띠이름(r, 글) { await this.p.mouse.dblclick(r.x + 14, r.y + r.h / 2); await this.쉼(350); await this.p.keyboard.press('Control+a'); await this.쓰기(글); await this.엔터(); }
  async 옆누르기(제목) { await this.p.locator(`.djs-context-pad .entry[title="${제목}"], .djs-context-pad .entry[aria-label="${제목}"]`).first().click(); await this.쉼(400); }
  async 빈곳(x = 1150, y = 700) { await this.p.mouse.click(x, y); await this.쉼(250); }
  async 비우기() { await this.p.keyboard.press('Escape'); await this.쉼(80); }
  // 골라져 있는 도형을 또 누르면 옆 단추가 사라진다(bpmn-js가 고르기를 푼다) — 사람처럼 이미 나와 있으면 누르지 않는다
  async 누르기(id) { if (await this.p.evaluate(i => { const e = document.querySelector(`.djs-element[data-element-id="${i}"]`); return !!e && e.classList.contains('selected') && [...document.querySelectorAll('.djs-context-pad')].some(x => x.offsetParent !== null || x.getBoundingClientRect().width > 0); }, id)) return; await this.쉼(550); const r = await this.자리(id); await this.p.mouse.click(r.x + r.w / 2, r.y + r.h / 2); await this.쉼(300); }
  async 선누르기(id, 몫) { const r = await this.선가운데(id, 몫); await this.p.mouse.click(r.x, r.y); await this.쉼(300); }
  async 옆(동작) { const e = this.p.locator(`.djs-context-pad.open .entry[data-action="${동작}"], .djs-context-pad .entry[data-action="${동작}"]`).first(); await e.waitFor({ timeout: 4000 }); await e.click(); await this.쉼(350); }
  async 새것(하기, 선도 = false) { const 전 = new Set(await this.도형들()); await 하기(); await this.쉼(250); const 새 = (await this.도형들()).filter(i => !전.has(i)); if (새.length !== 1) throw Error('새 도형이 하나가 아니다: ' + 새); return 새[0]; }
  async 붙이기(id, 동작) { return this.새것(async () => { await this.누르기(id); await this.옆(동작); }); }
  async 쓰기(글) { await this.p.locator('.djs-direct-editing-content').waitFor({ timeout: 4000 }); await this.p.keyboard.type(글, { delay: 5 }); await this.쉼(120); }
  async 엔터() { await this.p.keyboard.press('Enter'); await this.쉼(250); }
  async 두번(id) { const r = await this.자리(id); await this.p.mouse.dblclick(r.x + r.w / 2, r.y + r.h / 2); await this.쉼(300); }
  // 이미 있는 이름은 두 번 눌러도 그대로 남으므로 Ctrl+A로 다 고른 뒤 적는다
  async 이름(id, 글) { await this.두번(id); await this.p.keyboard.press('Control+a'); await this.쓰기(글); await this.엔터(); }
  async 선이름(id, 글, 몫) { const r = await this.선가운데(id, 몫); await this.p.mouse.dblclick(r.x, r.y); await this.쉼(300); await this.쓰기(글); await this.엔터(); }
  async 끌기(id, dx, dy, 잡는곳) { const r = await this.자리(id), a = 잡는곳 || { x: r.x + r.w / 2, y: r.y + r.h / 2 }; await this.p.mouse.move(a.x, a.y); await this.p.mouse.down(); for (let k = 1; k <= 8; k++) await this.p.mouse.move(a.x + dx * k / 8, a.y + dy * k / 8); await this.쉼(150); await this.p.mouse.up(); await this.쉼(350); }
  // 붙이면 이름 칸이 바로 열린다(마름모만 빼고) — 적고 엔터
  async 붙여적기(id, 동작, 글) { const n = await this.붙이기(id, 동작); await this.쓰기(글); await this.엔터(); return n; }
  async 놓아적기(동작, x, y, 글) { const n = await this.놓기(동작, x, y); await this.쓰기(글); await this.엔터(); return n; }
  // 도형 밖에 붙은 이름 글자의 자리(종류를 바꾸면 id가 달라져 글로 찾는다). 같은 글이 여럿이면 몇째인지
  async 글자(글, n = 0) { const r = await this.p.evaluate(([g, k]) => { const L = [...document.querySelectorAll('[data-element-id$="_label"]')].filter(x => x.textContent.replace(/\s/g, '') === g.replace(/\s/g, '')); if (!L[k]) return null; const v = L[k].querySelector('.djs-visual').getBoundingClientRect(); return { x: v.x + v.width / 2, y: v.y + v.height / 2, w: v.width, h: v.height }; }, [글, n]); if (!r) throw Error('글자가 없다 ' + 글); return r; }
  async 글자옮기기(글, dx, dy, n) { const a = await this.글자(글, n); await this.p.mouse.move(a.x, a.y); await this.p.mouse.down(); for (let k = 1; k <= 8; k++) await this.p.mouse.move(a.x + dx * k / 8, a.y + dy * k / 8); await this.쉼(150); await this.p.mouse.up(); await this.쉼(350); }
  // 큰 상자는 왼쪽 띠를 눌러 고른다(가운데를 누르면 안의 도형이 잡힌다)
  async 상자고르기(id) { await this.쉼(550); const r = await this.자리(id); await this.p.mouse.click(r.x + 14, r.y + r.h - 30); await this.쉼(350); }
  // 종이의 빈 곳을 잡고 끌면 종이가 통째로 움직인다
  async 종이옮기기(dx, dy, 잡는곳 = { x: 700, y: 820 }) { const a = 잡는곳; await this.p.mouse.move(a.x, a.y); await this.p.mouse.down(); for (let k = 1; k <= 10; k++) await this.p.mouse.move(a.x + dx * k / 10, a.y + dy * k / 10); await this.p.mouse.up(); await this.쉼(400); }
  async 줄찾기(글) { const i = await this.찾기(글, 'Lane'); return this.자리(i); }
  async 찾기(글, 앞 = '') { const r = await this.p.evaluate(([g, a]) => { for (const e of document.querySelectorAll('.djs-shape[data-element-id]')) { const v = e.querySelector(':scope > .djs-visual'); if (e.dataset.elementId.startsWith(a) && v && v.textContent.replace(/\s/g, '') === g.replace(/\s/g, '')) return e.dataset.elementId.replace(/_label$/, ''); } return null; }, [글, 앞]); if (!r) throw Error('이름이 없다 ' + 글); return r; }
  async 휴지통(id) { await this.누르기(id); await this.옆('delete'); await this.쉼(300); }
  // 휠: 위아래 · Ctrl은 크기
  async 휠(dx, dy, 컨트롤 = false) { await this.p.mouse.move(800, 450); if (컨트롤) await this.p.keyboard.down('Control'); await this.p.mouse.wheel(dx, dy); if (컨트롤) await this.p.keyboard.up('Control'); await this.쉼(400); }
  async 옮겨놓기(id, x, y) { const r = await this.자리(id); await this.끌기(id, x - r.x - r.w / 2, y - r.y - r.h / 2); }
  async 도구(동작) { await this.p.locator(`.djs-palette .entry[data-action="${동작}"]`).click(); await this.쉼(200); }
  async 놓기(동작, x, y) { return this.새것(async () => { await this.도구(동작); await this.p.mouse.move(x - 40, y - 20); await this.p.mouse.move(x, y, { steps: 6 }); await this.쉼(200); await this.p.mouse.click(x, y); }); }
  async 벌리기(x, y, dx) { await this.도구('space-tool'); await this.p.mouse.move(x, y, { steps: 4 }); await this.p.mouse.down(); await this.p.mouse.move(x + dx, y, { steps: 10 }); await this.쉼(150); await this.p.mouse.up(); await this.쉼(400); }
  async 잇기(a, c) { const 전 = new Set(await this.선들()); await this.누르기(a); await this.옆('connect'); const r = await this.자리(c); await this.p.mouse.move(r.x + r.w / 2, r.y + r.h / 2, { steps: 6 }); await this.쉼(200); await this.p.mouse.click(r.x + r.w / 2, r.y + r.h / 2); await this.쉼(350); const 새 = (await this.선들()).filter(i => !전.has(i)); if (새.length !== 1) throw Error('새 선이 하나가 아니다: ' + 새); return 새[0]; }
  async 목록열기() { await this.옆('replace'); await this.p.locator('.djs-popup').waitFor({ timeout: 4000 }); }
  async 고르기(글, 찾기) { if (찾기) { const i = this.p.locator('.djs-popup-search input'); if (await i.count()) { await i.click(); await this.p.keyboard.type(찾기, { delay: 60 }); await this.쉼(350); } } const e = this.p.locator('.djs-popup .entry', { hasText: 글 }); const n = await e.count(); for (let k = 0; k < n; k++) if ((await e.nth(k).innerText()).trim() === 글) { await e.nth(k).click(); await this.쉼(400); return; } throw Error(`목록에 「${글}」이 없다: ` + (await this.p.locator('.djs-popup .entry').allInnerTexts()).join(' · ')); }
  async 바꾸기(id, 글, 찾기) { await this.누르기(id); await this.목록열기(); await this.고르기(글, 찾기); }
  async 내려받기(이름) { const [d] = await Promise.all([this.p.waitForEvent('download'), this.p.locator('[title="Download as BPMN 2.0 file"]').first().click()]); const 받은이름 = d.suggestedFilename(), f = path.join(this.d, 이름); await d.saveAs(f); return { 받은이름, f }; }
  async 끝() { fs.writeFileSync(path.join(this.d, '찍음.json'), JSON.stringify(this.찍음)); await this.b.close(); console.log(this.d, this.찍음.length + '장'); }
}
