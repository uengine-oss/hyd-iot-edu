// 페이지 위에 얹는 층: 실제 화면 사진(크롬 창 · 탐색기 · 교재 장), 오른쪽 반에 두는 ChatGPT 화면, 글상자, 확대 창. 모두 페이지 안에 그려져 녹화 프레임에 그대로 찍힌다(누르기는 막지 않는다).
// - 좌표는 프레임 px(1920×1080)로 받는다. 사진도 1920×1080이다. 오른쪽 화면의 그림은 폭 960이고 길 수 있다(굴린다).
// - 오른쪽 화면은 진짜 ChatGPT를 폭 절반의 창에서 찍은 그림과, 찍을 때 잰 줄마다의 자리(json)다. 왼쪽 반에는 bpmn.io가 그대로 살아 있다.
// - 글상자는 웹 VS Code 녹화의 글상자와 같은 모양이다(흰 글 · 맑은 고딕 27px · 머리 줄 흐림 .82). 판만 더 진하고(.97) 밝은 테두리가 있다 — 포털 홈의 어두운 그림 위에서 상자가 그림에 묻혔다(2026-12-26).
import fs from 'node:fs/promises'; import path from 'node:path';
const 종류 = f => (/\.jpe?g$/.test(f) ? 'image/jpeg' : 'image/png');
export function 층(손, ctx, 사진폴더, 끝화면길, 화면) {
  const p = 손.진짜, 배 = 화면.배;      // 프레임 px = CSS px × 배
  const 주소 = new Map(); const 글로 = async f => { if (!주소.has(f)) 주소.set(f, `data:${종류(f)};base64,` + (await fs.readFile(f)).toString('base64')); return 주소.get(f); };
  const 그리기 = (일, 값 = {}) => p.evaluate(([일, 값]) => {
    const k = innerWidth / 1920; let r = document.getElementById('hyd-layer');
    if (!r) { r = document.createElement('div'); r.id = 'hyd-layer'; r.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;overflow:hidden;font-family:"Malgun Gothic",sans-serif'; document.documentElement.append(r); } else if (r !== document.documentElement.lastElementChild) document.documentElement.append(r);      // 쿠키 창보다 위에 둔다
    // 포털의 옆 판 · 창(dialog.showModal)은 브라우저의 맨 위 층에 그려져 z-index로는 이기지 못한다. 그런 창이 떠 있을 때만 이 층도 맨 위 층(popover)으로 올린다
    if (document.querySelector('dialog:modal')) { r.popover = 'manual'; Object.assign(r.style, { width: 'auto', height: 'auto', margin: '0', border: '0', padding: '0', background: 'transparent' }); if (r.matches(':popover-open')) r.hidePopover(); r.showPopover(); } else if (r.popover) r.removeAttribute('popover');
    const 칸 = (id, css, 앞) => { let e = r.querySelector('#hyd-' + id); if (!e) { e = document.createElement('div'); e.id = 'hyd-' + id; e.style.cssText = css; 앞 ? r.prepend(e) : r.append(e); } return e; };
    if (일 === '사진') {      // 사진이 다 풀린 뒤에 칸을 붙이고, 칸에는 바탕을 칠하지 않는다 — 흰 칸을 먼저 깔았더니 풀리는 0.01 ~ 0.06초가 온통 하얗게 찍히고, 첫 사진의 녹임이 앞 화면이 아니라 흰색에서 떠올랐다(2026-12-26, 열두 편에 45곳)
      const i = new Image(); i.src = 값.src; i.style.cssText = 'position:absolute;inset:0;width:100%;height:100%';
      return i.decode().then(() => { const e = 칸('photo', 'position:absolute;inset:0;z-index:3'); if (값.녹임) { i.style.opacity = 0; e.append(i); i.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 값.녹임, fill: 'forwards' }); setTimeout(() => { [...e.children].forEach(c => c !== i && c.remove()); i.style.opacity = 1; }, 값.녹임 + 40); } else { e.replaceChildren(i); } return true; });
    }
    if (일 === '사진끄기') { r.querySelector('#hyd-photo')?.remove(); return true; }
    if (일 === '오른쪽') {      // 그림 밑의 빈 칸은 바탕색을 직접 칠한다(굴린 자리의 바탕을 크롬이 다시 칠하지 않아 밑의 페이지가 비쳤다)
      if (!document.getElementById('hyd-half')) { const s = document.createElement('style'); s.id = 'hyd-half'; s.textContent = 'html,body{width:50vw!important;max-width:50vw!important;min-width:0!important}body{position:relative!important;overflow:hidden!important}.io-alerts{display:none!important}.io-zoom-controls{right:calc(50vw + 10px)!important}.io-editing-tools{right:calc(50vw + 5px)!important}'; document.head.append(s); window.dispatchEvent(new Event('resize')); }
      const e = 칸('right', 'position:absolute;left:50%;top:0;width:50%;height:100%;background:#fff;border-left:2px solid #c3cad4;box-sizing:border-box;overflow:hidden;z-index:1', true); const i = new Image(); i.src = 값.src;
      return i.decode().then(() => { i.style.cssText = `display:block;width:${960 * k}px;height:auto`; const y = 값.그대로 ? e.scrollTop : (값.y || 0) * k; e.dataset.name = 값.이름 || ''; { const c = document.createElement('canvas').getContext('2d'); c.drawImage(i, 4, i.naturalHeight - 3, 1, 1, 0, 0, 1, 1); const [R, G, B] = c.getImageData(0, 0, 1, 1).data; e.style.background = `rgb(${R},${G},${B})`; } e.replaceChildren(i); if (값.꼬리높이) { const 빈 = document.createElement('div'); 빈.style.height = Math.max(값.꼬리높이, (값.y || 0) + 1080 - i.naturalHeight) * k + 'px'; 빈.style.background = e.style.background; e.append(빈); } e.scrollTop = y;
        for (const [id, 자리] of [['머리', 'top'], ['꼬리', 'bottom']]) { r.querySelector('#hyd-r' + 자리)?.remove(); if (!값[id]) continue; const h = 칸('r' + 자리, `position:absolute;left:calc(50% + 2px);width:calc(50% - 2px);${자리}:0;z-index:2`), g = new Image(); g.src = 값[id]; g.style.cssText = 'display:block;width:100%'; h.append(g); } return true; });
    }
    if (일 === '오른쪽끄기') { ['right', 'rtop', 'rbottom'].forEach(i => r.querySelector('#hyd-' + i)?.remove()); document.getElementById('hyd-half')?.remove(); window.dispatchEvent(new Event('resize')); return true; }
    if (일 === '오른쪽굴리기') { const e = r.querySelector('#hyd-right'), a = e.scrollTop, z = Math.max(0, Math.min(e.scrollHeight - e.clientHeight, 값.y * k)), t0 = performance.now(); if (값.ms < 2) { e.scrollTop = z; return true; } return new Promise(끝 => { const f = n => { const u = Math.min(1, (n - t0) / 값.ms); e.scrollTop = a + (z - a) * u * u * (3 - 2 * u); u < 1 ? requestAnimationFrame(f) : 끝(true); }; requestAnimationFrame(f); }); }
    if (일 === '오른쪽이름') return r.querySelector('#hyd-right')?.dataset.name || null;
    if (일 === '오른쪽자리') { const e = r.querySelector('#hyd-right'); return e ? e.scrollTop / k : null; }
    if (일 === '글상자') {
      const e = 칸('note', '', false); const n = 값.줄.length; e.style.cssText = `position:absolute;left:${값.x * k}px;top:${값.y * k}px;background:rgba(17,24,39,.97);color:#fff;border-radius:${12 * k}px;padding:${16 * k}px ${28 * k}px;outline:${1.5 * k}px solid rgba(255,255,255,.42);box-shadow:0 ${10 * k}px ${40 * k}px rgba(0,0,0,.28);font-size:${(값.크기 || 27) * k}px;line-height:1.55;font-weight:600;z-index:5;white-space:pre`;
      e.innerHTML = ''; if (값.제목) { const h = document.createElement('div'); h.textContent = 값.제목; h.style.cssText = `opacity:.82;margin-bottom:${6 * k}px`; e.append(h); } for (const [i, t] of 값.줄.entries()) { const d = document.createElement('div'); d.textContent = t; d.dataset.n = i; e.append(d); if (값.새줄 != null && i >= 값.새줄) d.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 220 }); } if (값.새로) e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 220 }); return n;
    }
    if (일 === '글상자끄기') { r.querySelector('#hyd-note')?.remove(); return true; }
    if (일 === '확대') {   // 그림판의 한 자리를 크게 — 그 자리의 그림(SVG)을 그대로 베껴 키운다
      const svg = [...document.querySelectorAll('.djs-container > svg')].at(-1), q = svg.getBoundingClientRect(), c = svg.cloneNode(true), a = 값.칸; c.querySelectorAll('.djs-outline,.djs-hit,.djs-selection-outline,.djs-resizer,.djs-bendpoints,.djs-segment-dragger,.djs-connect-preview').forEach(x => x.remove());
      const e = 칸('zoom', '', false); e.style.cssText = `position:absolute;left:${값.x * k}px;top:${값.y * k}px;width:${a.w * 값.배}px;height:${a.h * 값.배}px;background:#fff;border:${4 * k}px solid #1A6FC4;border-radius:${14 * k}px;overflow:hidden;box-shadow:0 ${10 * k}px ${40 * k}px rgba(0,0,0,.25);z-index:4`;
      c.setAttribute('viewBox', `${a.x - q.x} ${a.y - q.y} ${a.w} ${a.h}`); c.setAttribute('width', a.w * 값.배); c.setAttribute('height', a.h * 값.배); c.style.cssText = 'display:block;width:100%;height:100%'; e.replaceChildren(c); e.animate([{ opacity: 0, transform: 'scale(.92)' }, { opacity: 1, transform: 'none' }], { duration: 240 }); return true;
    }
    if (일 === '칸확대') {   // 포털 화면의 한 칸을 크게 — 바로 앞에 g.포털.자리(대상)로 찾은 요소를 지금 모습 그대로 베껴 키운다(글자가 흐려지지 않는다)
      const o = window.__hydTarget, q = o.getBoundingClientRect(), 베끼기 = n => { if (n.nodeType !== 1) return n.cloneNode(true); const c = n.cloneNode(false), s = getComputedStyle(n); for (const 이름 of s) c.style.setProperty(이름, s.getPropertyValue(이름)); c.removeAttribute('id'); for (const z of n.childNodes) c.append(베끼기(z)); return c; }, c = 베끼기(o), 안 = document.createElement('div');
      Object.assign(c.style, { margin: '0', position: 'static', width: q.width + 'px', height: q.height + 'px' }); 안.style.cssText = `zoom:${값.배};padding:${값.둘레}px`; 안.append(c); const e = 칸('zoom', '', false); e.style.cssText = `position:absolute;left:${값.x * k}px;top:${값.y * k}px;background:#fff;border:${4 * k}px solid #1A6FC4;border-radius:${14 * k}px;overflow:hidden;box-shadow:0 ${10 * k}px ${40 * k}px rgba(0,0,0,.25);z-index:4`; e.replaceChildren(안); e.animate([{ opacity: 0, transform: 'scale(.92)' }, { opacity: 1, transform: 'none' }], { duration: 240 }); return true;
    }
    if (일 === '확대끄기') { r.querySelector('#hyd-zoom')?.remove(); return true; }
    if (일 === '비우기') { r.remove(); document.getElementById('hyd-half')?.remove(); window.dispatchEvent(new Event('resize')); return true; }
    throw Error('모르는 일 ' + 일);
  }, [일, 값]);
  const 파일 = 이름 => path.join(사진폴더, /\.\w+$/.test(이름) ? 이름 : 이름 + '.png');
  let 줄표 = null;
  return {
    사진: async (이름, { 녹임 = 0 } = {}) => { 손.걷기('사진'); await 그리기('사진', { src: await 글로(파일(이름)), 녹임: ctx.rehearsal ? 0 : 녹임 }); if (녹임) await 손.쉼(녹임 + 60); },
    사진끄기: () => { 손.걷기('사진'); return 그리기('사진끄기'); },
    // 앞 구간이 끝난 화면을 덮는다 — 페이지를 새로 연 구간도 앞 구간에서 이어진 것처럼 시작한다
    끝화면: async n => { 주소.delete(끝화면길(n)); await 그리기('사진', { src: await 글로(끝화면길(n)) }); },
    // 지금 화면을 그대로 멈춰 둔다(곧 사라지는 Finished 표시를 말하는 동안 붙들 때). 풀 때는 사진끄기
    멈추기: async () => { const b = await p.screenshot({ type: 'png' }); await 그리기('사진', { src: 'data:image/png;base64,' + b.toString('base64') }); },
    // 오른쪽 화면: 이름.png와 이름.json({줄: [{글, x, y, w, h}]} — 그림 px)
    오른쪽: async (이름, { y = 0, 그대로 = false } = {}) => { const 잰 = JSON.parse(await fs.readFile(파일(이름).replace(/\.\w+$/, '.json'), 'utf8').catch(() => '{"줄":[]}')), 끝줄 = 잰.꼬리 ? { 머리: await 글로(파일(이름 + '_머리')), 꼬리: await 글로(파일(이름 + '_꼬리')), 꼬리높이: 잰.꼬리 } : {}; await 그리기('오른쪽', { src: await 글로(파일(이름)), y, 그대로, 이름, ...끝줄 }); 줄표 = 잰.줄 || []; },
    // 여러 장을 차례로 바꿔 보인다(글이 써지는 모습 · 답이 오는 모습). 장들 = [[이름, 앞 장 뒤 쉴 ms], …]
    오른쪽차례: async 장들 => { for (const [이름, ms] of ctx.rehearsal ? 장들.slice(-1) : 장들) { if (ms) await 손.쉼(ms); await 그리기('오른쪽', { src: await 글로(파일(이름)) }); } 줄표 = []; },
    오른쪽끄기: () => { 줄표 = null; return 그리기('오른쪽끄기'); },
    오른쪽굴리기: async (y, ms = 900) => { 손.걷기('굴리기'); await 그리기('오른쪽굴리기', { y, ms: ctx.rehearsal ? 0 : ms }); },
    // 오른쪽 답에서 그 구절의 자리(여러 줄로 꺾이면 줄마다). 프레임 px로 돌려준다. 온줄이면 그 구절이 든 줄 전체
    오른쪽줄: async (글, { 온줄 = false } = {}) => {
      if (!줄표) 줄표 = JSON.parse(await fs.readFile(파일(await 그리기('오른쪽이름')).replace(/\.\w+$/, '.json'), 'utf8')).줄;      // 앞 절에서 올려 둔 화면을 이어 쓸 때
      const 같게 = t => t.replace(/\s/g, ''); let 모은 = ''; const 어디 = []; 줄표.forEach((z, i) => [...z.글].forEach((c, j) => { if (/\s/.test(c)) return; 모은 += c; 어디.push([i, j]); }));
      const a = 모은.indexOf(같게(글)); if (a < 0) throw Error('오른쪽 답에 「' + 글 + '」이 없다'); if (모은.indexOf(같게(글), a + 1) >= 0) throw Error('오른쪽 답에 「' + 글 + '」이 둘 이상이다');
      const y0 = await 그리기('오른쪽자리'); const 든 = 어디.slice(a, a + 같게(글).length); return [...new Set(든.map(([i]) => i))].map(i => { const z = 줄표[i], j = 든.filter(q => q[0] === i).map(q => q[1]); if (온줄 || !z.자) return { x: 960 + z.x, y: z.y - y0, w: z.w, h: z.h }; const l = z.자[j[0]][0], r = z.자[j.at(-1)][1]; return { x: 960 + l, y: z.y - y0, w: r - l, h: z.h }; });
    },
    오른쪽자리: () => 그리기('오른쪽자리'),
    글상자: (제목, 줄, { x = 610, y = 780, 크기, 새줄 = null } = {}) => 그리기('글상자', { 제목, 줄, x, y, 크기, 새줄, 새로: 새줄 == null }),
    글상자끄기: () => 그리기('글상자끄기'),
    // 확대: 칸은 CSS px {x, y, w, h}(그림판.자리와 같은 좌표), 놓을 자리 x · y는 프레임 px
    확대: (칸, { 배 = 3.2, x = 1180, y = 620 } = {}) => 그리기('확대', { 칸, 배, x, y }),
    // 포털 화면의 한 칸을 크게: await g.포털.자리(대상); await g.층.칸확대({ 배: 4, x, y }). 걷기는 확대끄기
    칸확대: ({ 배 = 3, x = 1180, y = 620, 둘레 = 10 } = {}) => 그리기('칸확대', { 배, x, y, 둘레 }),
    확대끄기: () => 그리기('확대끄기'), 비우기: () => 그리기('비우기'), 배,
  };
}
