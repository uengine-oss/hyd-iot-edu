// 언제: 앱 안 브라우저의 지메일 · 드라이브 · 구글 문서 · 캘린더 · 노션을 웹사진.py의 재료로 찍기 앞에, 그 탭에서 이 글을 통째로 한 번 돌린다(javascript_tool). 탭은 resize_window 1280 × 720.
// 왜: 화면을 키우면(transform) 지메일 같은 앱이 제 크기를 다시 재서(getBoundingClientRect) 줄을 새로 나눠 네 조각이 어긋난다 → 키운 동안에는 원래 크기로 답하게 한다.
//     계정의 로고 · 사진 · 상태처럼 학생 화면과 다르거나 강사를 드러내는 것도 여기서 보이지 않게 한다(단추를 누르는 것이 아니라 모양만 숨긴다 — 새로 고치면 돌아온다).
// 찍기: hyd.t(0) → computer zoom [0,0,1280,720] → hyd.t(1) → zoom → hyd.t(2) → zoom → hyd.t(3) → zoom → hyd.off(). 그다음 웹사진.py <출력.png> --최근 <도구 결과 폴더>가 넷을 잇는다.
// 지메일: hyd.clean(/남길 줄에 든 글/, /숨길 라벨 이름/) — 그 글이 든 메일 줄만 남긴다 · hyd.tidy() — 위쪽의 「1,163개 중 3」을 숨긴다. 노션: hyd.side() — 왼쪽 아래 「멤버 초대」 카드를 숨긴다.
// 같은 1280 × 720이어도 1.25배로 크게 찍히는 탭이 있다 — 웹사진.py의 「겹침 다름」이 0.12를 넘으면 그림을 보고, 잘 찍히던 다른 탭에서 연다. 구글 문서는 문서마다 새 탭으로 연다.
(() => {
 const css = '.gb_lb.gb_dg, [aria-label^="상태:"], .XU, .XS, .bsU, [aria-label="Studio"], .ar5 {visibility:hidden !important}';
 let s = document.getElementById('hyd-css'); if (!s) { s = document.createElement('style'); s.id = 'hyd-css'; document.head.append(s) } s.textContent = css;
 if (!window.hyd) {
  const E = Element.prototype, gb = E.getBoundingClientRect, gc = E.getClientRects, h = window.hyd = {on: null};
  const fix = r => h.on ? new DOMRect((r.x - h.on[0]) / 1.5, (r.y - h.on[1]) / 1.5, r.width / 1.5, r.height / 1.5) : r;
  E.getBoundingClientRect = function () { return fix(gb.call(this)) };
  E.getClientRects = function () { const a = gc.call(this); return h.on ? Array.from(a, fix) : a };
 }
 const root = document.documentElement, all = q => [...document.querySelectorAll(q)];
 hyd.t = i => { const p = [[0, 0], [-640, 0], [0, -360], [-640, -360]][i]; hyd.on = p; Object.assign(root.style, {transformOrigin: '0 0', transform: `translate(${p[0]}px, ${p[1]}px) scale(1.5)`}); return i };
 hyd.off = () => { root.style.transform = ''; root.style.transformOrigin = ''; hyd.on = null; return 'off' };      // 노션은 제 값을 html의 style에 두니 통째로 지우지 않는다
 hyd.clean = (keep, label) => { let n = 0; for (const r of all('tr.zA')) { const ok = keep.test(r.innerText); r.style.display = ok ? '' : 'none'; n += ok } if (label) for (const a of all('a[href*="#label/"]')) if (label.test(a.textContent)) a.closest('.aim').style.display = 'none'; return n };
 const count = /^[\d,]+개 중 [\d,]+(–[\d,]+)?개?$/;      // 가장 안쪽 글만 숨긴다(바깥을 숨기면 단추 줄까지 사라진다)
 hyd.tidy = () => { let n = 0; for (const e of all('span, div')) if (count.test(e.textContent.trim())) { if ([...e.children].some(c => count.test(c.textContent.trim()))) { e.style.visibility = ''; continue } e.style.visibility = 'hidden'; n++ } return n };
 hyd.side = () => { let n = 0; for (const e of all('div')) if (e.childElementCount && /^멤버 초대/.test(e.innerText || '')) { const r = e.getBoundingClientRect(); if (r.width < 260 && r.height < 80) { e.style.visibility = 'hidden'; n++ } } return n };
 return Object.keys(window.hyd).join(' ');
})()
