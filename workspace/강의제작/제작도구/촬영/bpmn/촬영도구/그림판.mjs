// demo.bpmn.io의 그림판을 대본의 말 그대로 다룬다. 기호는 이름으로 찾고, 누를 자리는 그때 화면에서 다시 잰다(고정 좌표로 누르지 않는다).
// 대본의 말과 같은 뜻으로 나눠 두었다 — 말과 화면이 어긋나면 그 자리에서 멈춘다.
//   옆(id, 동작)      「○○ 옆에 나온 …」: 옆 그림이 이미 떠 있어야 한다(없으면 멈춤)
//   누르고(id, 동작)  「○○을 누르고 …」: 한 번 누른 뒤 옆 그림이 떠 있어야 한다(골라진 것을 또 누르면 사라진다 — 그러면 멈춤)
// 동작 이름: 작업 · 끝 · 마름모(옆에 붙이기), 잇기, 지우기, 스패너. 도구 줄 이름은 도구들 표.
import path from 'node:path';
export const 붙임 = { 작업: 'append.append-task', 끝: 'append.end-event', 마름모: 'append.gateway', 잇기: 'connect', 지우기: 'delete', 바꾸기: 'replace', 세줄로: 'lane-divide-three', 아래줄: 'lane-insert-below' };
export const 도구들 = { 벌리기: 'space-tool', 끝: 'create.end-event', 두줄동그라미: 'create.intermediate-event', 마름모: 'create.exclusive-gateway', 작업: 'create.task', 상자: 'create.participant-expanded' };
const 옆그림 = 동작 => `.djs-context-pad .entry[data-action="${붙임[동작] || 동작}"]`;
const 가운데 = r => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 });

export class 그림판 {
  constructor(손, 임시폴더) { this.손 = 손; this.p = 손.p; this.임시 = 임시폴더; }
  쉼(ms = 250) { return this.p.waitForTimeout(ms); }

  // ── 재기 ──
  도형들() { return this.p.evaluate(() => [...document.querySelectorAll('.djs-shape[data-element-id]')].map(x => x.dataset.elementId).filter(i => !i.endsWith('_label'))); }
  선들() { return this.p.evaluate(() => [...document.querySelectorAll('.djs-connection[data-element-id]')].map(x => x.dataset.elementId).filter(i => !i.endsWith('_label'))); }
  async 자리(id) {
    const r = await this.p.evaluate(i => { const e = document.querySelector(`.djs-element[data-element-id="${i}"] > .djs-visual`); if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; }, id);
    if (!r) throw Error('도형이 없다 ' + id); return r;
  }
  async 가운데(id) { return 가운데(await this.자리(id)); }
  async 찾기(글, 앞 = '') {
    const r = await this.p.evaluate(([g, a]) => {
      const 같게 = t => t.replace(/\s/g, '');
      for (const e of document.querySelectorAll('.djs-shape[data-element-id]')) { const v = e.querySelector(':scope > .djs-visual'); if (e.dataset.elementId.startsWith(a) && v && 같게(v.textContent) === 같게(g)) return e.dataset.elementId.replace(/_label$/, ''); }
      return null; }, [글, 앞]);
    if (!r) throw Error('이름이 없다 ' + 글); return r;
  }
  // 도형 밖에 붙은 이름 글자의 자리. 같은 글이 여럿이면 몇째인지
  async 글자(글, 째 = 0) {
    const r = await this.p.evaluate(([g, k]) => { const L = [...document.querySelectorAll('[data-element-id$="_label"]')].filter(x => x.textContent.replace(/\s/g, '') === g.replace(/\s/g, '')); if (!L[k]) return null; const v = L[k].querySelector('.djs-visual').getBoundingClientRect(); return { x: v.x, y: v.y, w: v.width, h: v.height }; }, [글, 째]);
    if (!r) throw Error('글자가 없다 ' + 글); return r;
  }
  async 줄들() {
    const L = await this.p.evaluate(() => [...document.querySelectorAll('.djs-shape[data-element-id^="Lane"]')].filter(x => !x.dataset.elementId.endsWith('_label')).map(x => { const b = x.querySelector(':scope > .djs-visual').getBoundingClientRect(); return { id: x.dataset.elementId, x: b.x, y: b.y, w: b.width, h: b.height }; }));
    return L.sort((a, b) => a.y - b.y);
  }
  async 상자() { const i = (await this.도형들()).find(i => i.startsWith('Participant')); if (!i) throw Error('큰 상자가 없다'); return i; }
  async 선가운데(id, 몫 = .5) {
    const r = await this.p.evaluate(([i, t]) => { const q = [...document.querySelectorAll(`.djs-connection[data-element-id="${i}"] > .djs-visual path`)].find(x => !x.closest('defs') && x.getTotalLength() > 1); if (!q) return null; const n = q.getPointAtLength(q.getTotalLength() * t), m = q.getScreenCTM(); return { x: n.x * m.a + m.e, y: n.y * m.d + m.f }; }, [id, 몫]);
    if (!r) throw Error('화살표가 없다 ' + id); return r;
  }
  // 화살표가 지나는 자리를 두르는 상자
  async 선상자(id) { const r = await this.p.evaluate(i => { const q = [...document.querySelectorAll(`.djs-connection[data-element-id="${i}"] > .djs-visual path`)].find(x => !x.closest('defs') && x.getTotalLength() > 1); if (!q) return null; const b = q.getBoundingClientRect(); return { x: b.x, y: b.y, w: Math.max(b.width, 1), h: Math.max(b.height, 1) }; }, id); if (!r) throw Error('화살표가 없다 ' + id); return r; }
  // 도형 a에서 c로 가는 화살표
  async 선찾기(a, c) {
    const A = await this.자리(a), C = await this.자리(c), 안 = (q, r) => q.x > r.x - 14 && q.x < r.x + r.w + 14 && q.y > r.y - 14 && q.y < r.y + r.h + 14;
    for (const i of await this.선들()) if (안(await this.선가운데(i, 0), A) && 안(await this.선가운데(i, 1), C)) return i;
    throw Error('화살표를 못 찾음');
  }
  떠있나(id) { return this.p.evaluate(i => { const e = document.querySelector(`.djs-element[data-element-id="${i}"]`); return !!e && e.classList.contains('selected') && [...document.querySelectorAll('.djs-context-pad')].some(x => x.getBoundingClientRect().width > 0); }, id); }

  // ── 누르기 · 이름 적기 ──
  // 종이의 빈 데(정하지 않으면 화면 오른쪽 아래)
  async 빈곳(x, y) { const v = await this.p.evaluate(() => [innerWidth, innerHeight]); await this.p.mouse.click(x ?? v[0] * .74, y ?? v[1] * .84); await this.쉼(200); }
  async 두번(id) { const c = await this.가운데(id); await this.p.mouse.dblclick(c.x, c.y); await this.쉼(300); }
  async 이름칸() { await this.p.locator('.djs-direct-editing-content').waitFor({ timeout: 4000 }); }
  async 쓰기(글) { await this.이름칸(); await this.p.keyboard.type(글); await this.쉼(120); }
  async 엔터() { await this.p.keyboard.press('Enter'); await this.쉼(250); }
  async 되돌리기() { await this.p.keyboard.press('Control+z'); await this.쉼(400); }
  // 있던 이름은 두 번 눌러도 남으므로 모두 고른 뒤 적는다
  async 이름(id, 글) { await this.두번(id); await this.이름칸(); await this.p.keyboard.press('Control+a'); await this.쓰기(글); await this.엔터(); }
  async 띠이름(r, 글) { await this.p.mouse.dblclick(r.x + 14, r.y + r.h / 2); await this.쉼(350); await this.이름칸(); await this.p.keyboard.press('Control+a'); await this.쓰기(글); await this.엔터(); }
  async 선이름(id, 글, 몫) { const r = await this.선가운데(id, 몫); await this.p.mouse.dblclick(r.x, r.y); await this.쉼(300); await this.쓰기(글); await this.엔터(); }

  // ── 끌기 ──
  async 잡아끌기(a, dx, dy) { await this.p.mouse.move(a.x, a.y); await this.p.mouse.down(); await this.p.mouse.move(a.x + dx, a.y + dy); await this.p.mouse.up(); await this.쉼(350); }
  async 끌기(id, dx, dy) { await this.잡아끌기(await this.가운데(id), dx, dy); }
  async 옮겨놓기(id, x, y) { const c = await this.가운데(id); await this.끌기(id, x - c.x, y - c.y); }
  async 글자옮기기(글, dx, dy, 째) { await this.잡아끌기(가운데(await this.글자(글, 째)), dx, dy); }
  async 종이옮기기(dx, dy, 잡는곳) { const v = await this.p.evaluate(() => [innerWidth, innerHeight]); await this.잡아끌기(잡는곳 || { x: v[0] * .55, y: v[1] * .84 }, dx, dy); }
  // 사이 벌리기: 도구 줄에서 누르고, 그 자리에서 잡아 끈다
  async 벌리기(x, y, dx) { await this.도구('벌리기'); await this.잡아끌기({ x, y }, dx, 0); }
  async 세로벌리기(x, y, dy) { await this.도구('벌리기'); await this.잡아끌기({ x, y }, 0, dy); }
  // 골라진 상자의 파란 점(s · e · se)을 잡고 끈다
  async 점(쪽, dx, dy) {
    const h = this.p.locator(`.djs-resizer-${쪽} .djs-resizer-hit`); await this.쉼(300); if (!await h.count()) throw Error('파란 점이 안 보인다(' + 쪽 + ')');
    const b = await h.first().boundingBox(); await this.잡아끌기({ x: b.x + b.width / 2, y: b.y + b.height / 2 }, dx, dy);
  }
  // 화살표가 안 보이는 데서 겹쳐 있을 때: 가로선을 눌러 고른 뒤 세로선을 잡고 옮긴다
  async 선누르기점(x, y) { await this.p.mouse.click(x, y); await this.쉼(400); }

  // ── 도구 줄 ──
  도구자리(이름) { return `.djs-palette .entry[data-action="${도구들[이름] || 이름}"]`; }
  async 도구(이름) { await this.p.locator(this.도구자리(이름)).first().click(); this.손.들기(); await this.쉼(200); }
  async 새것(하기) { const 전 = new Set(await this.도형들()); await 하기(); await this.쉼(250); const 새 = (await this.도형들()).filter(i => !전.has(i)); if (새.length !== 1) throw Error('새 도형이 하나가 아니다: ' + 새); return 새[0]; }
  // 도구를 든 채 그 자리로 가서 누른다(도구는 미리 눌러 두었을 수도 있다)
  놓기(이름, x, y, 들었나 = false) { return this.새것(async () => { if (!들었나) await this.도구(이름); await this.p.mouse.move(x, y); await this.쉼(150); await this.p.mouse.click(x, y); }); }
  async 놓아적기(이름, x, y, 글) { const n = await this.놓기(이름, x, y); await this.쓰기(글); await this.엔터(); return n; }

  // ── 옆에 나온 그림 ──
  async 옆누르기(동작) { await this.p.locator(옆그림(동작)).first().click(); if (동작 === '잇기') this.손.들기(); await this.쉼(300); }
  async 옆(id, 동작) { await this.쉼(300); if (!await this.떠있나(id)) throw Error('「옆에 나온」인데 떠 있지 않다'); await this.옆누르기(동작); }
  async 누르고(id, 동작) {
    await this.쉼(550); const r = await this.자리(id), 띠 = id.startsWith('Participant');
    await this.p.mouse.click(띠 ? r.x + 7 : r.x + r.w / 2, 띠 ? r.y + r.h - 30 : r.y + r.h / 2); await this.쉼(300);
    if (!await this.떠있나(id)) throw Error('「누르고」 했더니 옆 그림이 사라졌다'); if (동작) await this.옆누르기(동작);
  }
  async 선누르고(id, 몫) { await this.쉼(550); const r = await this.선가운데(id, 몫); await this.p.mouse.click(r.x, r.y); await this.쉼(300); if (!await this.떠있나(id)) throw Error('화살표를 「누르고」 했더니 스패너가 사라졌다'); }
  // 기호 옆에서 다음 기호를 붙인다. 작업 · 끝은 이름 칸이 바로 열린다(마름모는 안 열린다)
  async 붙여(id, 동작, 글, { 누름 = false } = {}) { const n = await this.새것(() => (누름 ? this.누르고(id, 동작) : this.옆(id, 동작))); if (글) { await this.쓰기(글); await this.엔터(); } return n; }
  async 이을곳(닿을) {
    const 전 = new Set(await this.선들()), c = await this.가운데(닿을); await this.p.mouse.move(c.x, c.y); await this.쉼(150); await this.p.mouse.click(c.x, c.y); await this.쉼(350);
    const n = (await this.선들()).filter(i => !전.has(i)); if (n.length !== 1) throw Error('화살표가 안 생김 ' + n); return n[0];
  }
  async 스패너열기(id) { await this.쉼(300); if (!await this.떠있나(id)) throw Error('「옆에 나온 스패너」인데 떠 있지 않다'); await this.옆누르기('바꾸기'); await this.p.locator('.djs-popup').waitFor({ timeout: 4000 }); }
  // 찾기 칸은 자판을 뗄 때(keyup) 목록을 거르므로, 글자만 넣지 않고 진짜 자판으로 친다
  async 찾기칸(글) { const i = this.p.locator('.djs-popup-search input').first(); await i.click(); for (const c of 글) { await this.손.진짜.keyboard.type(c); await this.손.쉼(110); } await this.쉼(300); }
  async 목록줄(글) { const e = this.손.진짜.locator('.djs-popup .entry', { hasText: 글 }), n = await e.count(); for (let k = 0; k < n; k++) if ((await e.nth(k).innerText()).trim() === 글) return e.nth(k); throw Error(`목록에 「${글}」이 없다: ` + (await this.손.진짜.locator('.djs-popup .entry').allInnerTexts()).join(' · ')); }
  // 목록이 길어 그 줄이 창 밖에 있으면 엉뚱한 데가 눌리므로 멈춘다
  async 고르기(글) {
    const e = await this.목록줄(글), b = await e.boundingBox(), x = b.x + Math.min(b.width / 2, 120), y = b.y + b.height / 2;
    if (!await e.evaluate((n, q) => n.contains(document.elementFromPoint(q.x, q.y)), { x, y })) throw Error(`목록의 「${글}」이 보이지 않는 자리에 있다(찾기 칸에 적어 거르거나 굴린다)`);
    await this.p.mouse.click(x, y); await this.쉼(350);
  }
  async 스패너(id, 글, 찾을) { await this.스패너열기(id); if (찾을) await this.찾기칸(찾을); await this.고르기(글); }
  // 큰 상자를 놓고 이름을 적는다(놓으면 이름 칸이 바로 열린다)
  async 상자놓기(글, x, y) { await this.도구('상자'); await this.p.mouse.move(x, y); await this.쉼(150); await this.p.mouse.click(x, y); await this.쉼(400); const P = await this.상자(); if (글) { await this.쓰기(글); await this.엔터(); } return P; }

  // ── 페이지 ──
  async 열기(주소 = 'https://demo.bpmn.io') { await this.손.진짜.goto(주소, { waitUntil: 'load', timeout: 60000 }); await this.쉼(1500); }
  // 처음 온 사람의 화면으로 연다(쿠키를 물어보는 창이 다시 뜬다 — 거절한 기록은 osano 쪽 저장 자리에도 남아 함께 지운다)
  async 처음열기() { const p = this.손.진짜; await p.goto('about:blank'); await p.cdp('Network.clearBrowserCookies'); for (const o of ['https://demo.bpmn.io', 'https://cmp.osano.com', 'https://consent.api.osano.com']) await p.cdp('Storage.clearDataForOrigin', { origin: o, storageTypes: 'all' }); await p.cdp('Network.clearBrowserCache'); await this.열기(); await p.getByText('Reject Non-Essential').first().waitFor({ timeout: 15000 }); }
  // 녹화 밖에서: 쿠키를 물어보는 창이 떠 있으면 닫는다
  async 쿠키걷기() { const r = this.손.진짜.getByText('Reject Non-Essential').first(); if (await r.waitFor({ timeout: 2500 }).then(() => true, () => false)) { await r.click(); await this.손.진짜.waitForTimeout(500); } }
  async 쿠키거절() { const r = this.p.getByText('Reject Non-Essential').first(); await r.click(); await this.쉼(400); }
  async 새그림() { await this.p.getByText('create', { exact: true }).first().click(); await this.손.진짜.waitForSelector('.djs-palette'); await this.쉼(600); }
  아래단추(이름) { return this.p.locator({ 폴더: '[title="open BPMN diagram from local file system"]', 새로: '[title="create new BPMN diagram"]', 내려받기: '[title="Download as BPMN 2.0 file"]', 이미지: '[title="Download as SVG image"]' }[이름]).first(); }
  // 파일 고르는 창은 윈도우의 창이라 녹화에 찍히지 않는다. 한글 이름은 그대로 넣는다
  async 파일열기(f) { const [fc] = await Promise.all([this.손.진짜.waitForEvent('filechooser'), this.아래단추('폴더').click()]); await fc.setFiles(path.resolve(f)); await this.손.진짜.waitForSelector('.djs-shape'); await this.쉼(900); }
  async 내려받기(둘곳) { const [d] = await Promise.all([this.손.진짜.waitForEvent('download'), this.아래단추('내려받기').click()]); await d.saveAs(둘곳); return d.suggestedFilename(); }
  async 크기단추(무엇, 번 = 1) { const b = this.p.locator({ 키움: '[title*="oom in" i]', 줄임: '[title*="oom out" i]', 과녁: '[title*="reset zoom" i]' }[무엇]).first(); for (let k = 0; k < 번; k++) { await b.click(); await this.쉼(250); } }
}
