// bpmn.io 실습 한 편의 한 구간을 녹화기(포털 take.mjs)에서 돌린다. 편마다의 조작은 ../통합_NN_NN_이름.mjs가 갖는다(큐 id → 함수). 큐 글과 차례는 큐만들기.mjs가 대본에서 만든 큐 json이다.
// 편 파일의 모양:  export const 대본 = '09회차/대본/04_….md', 사진 = '사진 폴더 이름', 큐 = { na0107: async (g, 때, 둠) => { … }, na0305: null(말만) }
//   g    조작 묶음: g.판(그림판) · g.토큰(토큰판) · g.포털(포털판) · g.챗(ChatGPT) · g.층(사진 · 오른쪽 · 글상자 · 확대) · g.손(화살표) · g.짚기 · g.강조 · g.쉼 · g.파일(이름)(받은 .bpmn을 두는 자리)
//   때   await 때('대사 속 구절') — 그 구절을 말하기 0.3초 앞까지 기다린다. 산 음성의 글자 시각을 쓰고, 없으면 글자 수로 어림한다. 구절은 그 큐에 한 번만 나와야 하고 차례대로여야 한다
//   둠   구간 사이에 넘길 값(기호 id 같은 것) — 구간이 끝나면 파일로 남고 다음 구간이 읽는다. 앞 구간부터 다시 돌리면 새로 적힌다
import fs from 'node:fs/promises'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
import { 손 as 손만들기 } from './녹화손.mjs'; import { 그림판 } from './그림판.mjs'; import { 토큰판 } from './토큰판.mjs'; import { 층 as 층만들기 } from './층.mjs'; import { 포털판, 찾아재기 } from './포털판.mjs'; import { 깨우기 } from './깨움.mjs';
const 여기 = path.dirname(fileURLToPath(import.meta.url)), 앞당김 = 300;
const 설정 = JSON.parse(await fs.readFile(process.env.HYD_BROWSER_CONFIG || path.join(여기, 'config.json'), 'utf8')), 화면 = { 폭: 설정.viewport.width, 높이: 설정.viewport.height, 배: 설정.viewport.deviceScaleFactor }, 일터 = path.resolve(여기, 설정.work), 음성 = path.resolve(여기, 설정.audio), 끝화면 = (이름, n) => path.join(일터, '끝화면', `${이름}_${n}.png`);

export function 묶음(ctx, 편, 이름) {
  const 손 = 손만들기(ctx), 층 = 층만들기(손, ctx, path.join(일터, '사진', 편.사진 || 이름), n => 끝화면(이름, n), 화면), 판 = new 그림판(손), 토큰 = new 토큰판(손), 포털 = new 포털판(손, ctx), 배 = 층.배;
  const 페이지에서 = (f, a) => 손.진짜.evaluate(f, a);
  for (const k of ['멈춤', '끝남']) { const 기다리기 = 토큰[k].bind(토큰); 토큰[k] = async (...a) => { const start = Date.now(); await 기다리기(...a); ctx.recordWait?.({ label: '토큰', start, end: Date.now() }); }; }      // 토큰이 가는 동안 — 끊김.py가 이 동안의 프레임을 잰다
  const 상자로 = async 대상 => {      // CSS px 상자
    if (typeof 대상 === 'string') return 판.자리(대상);
    if (대상.프레임) { const b = 대상.프레임; return { x: b.x / 배, y: b.y / 배, w: b.w / 배, h: b.h / 배 }; }
    if (대상.css && !대상.글 && !대상.꼭 && !대상.구절 && !대상.안 && !대상.제목) { const b = await 손.진짜.locator(대상.css).nth(대상.째 || 0).boundingBox(); if (!b) throw Error('안 보인다 ' + 대상.css); return { x: b.x, y: b.y, w: b.width, h: b.height }; }
    if (대상.css) return 포털.자리(대상);      // 포털 화면의 글로 찾는 대상(포털판.mjs 머리말)
    if (대상.이름까지) { const b = await 상자로(대상.이름까지), l = await 페이지에서(i => { const e = document.querySelector(`.djs-element[data-element-id="${i}_label"] > .djs-visual`); if (!e) return null; const q = e.getBoundingClientRect(); return { x: q.x, y: q.y, w: q.width, h: q.height }; }, 대상.이름까지); return l ? 상자로({ 묶음: [b, l] }) : b; }      // 기호와 그 밑 이름을 함께
    if (대상.모두) { const L = await 페이지에서(s => [...document.querySelectorAll(s)].map(e => e.getBoundingClientRect()).filter(b => b.width > 0).map(b => ({ x: b.x, y: b.y, w: b.width, h: b.height })), 대상.모두); if (!L.length) throw Error('안 보인다 ' + 대상.모두); return 상자로({ 묶음: L }); }      // 그 꼴의 것을 모두 감싼다
    if (대상.묶음) { const L = await Promise.all(대상.묶음.map(상자로)), x = Math.min(...L.map(b => b.x)), y = Math.min(...L.map(b => b.y)); return { x, y, w: Math.max(...L.map(b => b.x + b.w)) - x, h: Math.max(...L.map(b => b.y + b.h)) - y }; }
    if ('x' in 대상 && 'w' in 대상) return 대상; throw Error('모르는 대상 ' + JSON.stringify(대상)); };
  // 도구 줄처럼 화면 끝에 붙은 것도 선이 다 보이게 그린다(강조 선은 상자 밖으로 8px까지 나간다)
  const 화면안 = ([x, y, w, h]) => { const x0 = Math.max(9, x), y0 = Math.max(9, y); return [x0, y0, Math.min(화면.폭 - 9, x + w) - x0, Math.min(화면.높이 - 9, y + h) - y0]; };
  // 짚는 자리: 작은 기호는 오른쪽 아래, 글이 든 큰 네모는 글 밑, 긴 글줄은 글 끝 바로 뒤
  const 짚을곳 = b => (b.w > 260 && b.h < 60 ? { x: Math.min(b.x + b.w + 8, 화면.폭 - 30), y: b.y + b.h / 2 } : b.w < 60 ? { x: b.x + b.w * .62, y: b.y + b.h * .72 } : { x: b.x + b.w * .74, y: b.y + b.h * .8 });
  const 쓴 = {}, 챗글 = async k => JSON.parse(await fs.readFile(path.join(일터, '사진', 편.사진 || 이름, `${k}_쓰기.json`), 'utf8'));
  const g = { 손, 층, 판, 토큰, 포털, ctx, 쉼: 손.쉼, 파일: n => path.join(일터, '받은파일', n),
    상자: 상자로,
    짚기: async (대상, { dx = 0, dy = 0 } = {}) => { const q = 짚을곳(await 상자로(대상)); await 손.가기(q.x + dx, q.y + dy); },
    // 강조: 대상을 두르거나(box · circle) 줄에 긋는다(band · underline). 대상이 { 줄들: [...] }이면 저마다 따로 두른다(boxes). 함께 = 앞 강조를 둔다. 짚지않음 = 화살표는 그대로 둔다
    강조: async (대상, 모양 = 'box', { 함께 = false, 둘레 = 모양 === 'box' ? 5 : 2, 짚지않음 = false, dx = 0, dy = 0 } = {}) => {
      let L = 대상.줄들 || [대상]; if (대상.구절) { const q = await 포털.자리(대상); L = q.줄; } const bs = []; for (const x of L) { const b = await 상자로(x); bs.push(화면안([b.x - 둘레, b.y - 둘레, b.w + 둘레 * 2, b.h + 둘레 * 2])); }
      const 꼴 = 모양 === 'box' && bs.length > 1 ? 'boxes' : 모양, 재기 = () => 페이지에서(v => { window.__hlTarget = v; }, bs.length > 1 ? { rects: bs } : { box: bs[0] }), 달리기 = (f, a) => 페이지에서(f, a);
      await 재기(); const 앞 = await ctx.hl.read(달리기, { shape: 꼴 }); if (!짚지않음) { const l = bs.at(-1), q = 짚을곳({ x: l[0], y: l[1], w: l[2], h: l[3] }); await 손.가기(q.x + dx, q.y + dy, { 강조: true }); }
      await 재기(); await ctx.hl.mark(달리기, ctx.sleep, { shape: 꼴, keep: 함께 }, 앞); },
    강조끄기: () => ctx.hl.end('말이 넘어감'), 멈춘화면: () => 층.멈추기(),
    // 토큰이 끝에 닿아 「Finished」가 뜨면 그 자리를 재고 화면을 멈춰 둔다. 표시는 몇 초 뒤 저절로 사라져, 말하는 때에 찾으면 없을 수 있다. 돌려준 상자를 그대로 g.강조에 준다
    끝본: async id => { await 토큰.끝남(id); const b = await 상자로({ css: `.djs-overlays[data-container-id="${id}"] .bts-element-notification` }); await 층.멈추기(); return b; },
    오른쪽강조: async (글, 모양 = 'band', 옵 = {}) => { const L = await 층.오른쪽줄(글); if (L.some(z => z.y < 8 || z.y + z.h > 1072)) throw Error('오른쪽 답의 「' + 글 + '」이 화면 밖이다 — 먼저 굴린다'); await g.강조({ 줄들: L.map(z => ({ 프레임: z })) }, 모양, 옵); },
    // ChatGPT(촬영도구/챗찍기.mjs가 찍은 그림들). k = 몇 번째 부탁. 글을 써 가는 모습 · 보내기 · 답이 오는 모습을 찍은 그대로 오른쪽 반에 틀고, 다 온 뒤에는 긴 그림으로 바꿔 굴리고 짚는다
    챗: {
      누르기: async (k, 무엇 = '칸') => { const j = await 챗글(k), b = j[무엇]; await 손.p.mouse.click((960 + b.x + (무엇 === '칸' ? Math.min(b.w * .3, 220) : b.w / 2)) / 배, (b.y + b.h / 2) / 배); },
      // 부탁 글의 그 구절까지 써진다(없으면 끝까지). 두 글자에 0.17초
      쓰기: async (k, 까지) => { const j = await 챗글(k), 끝 = 까지 ? j.글.indexOf(까지) + 까지.length : j.글.length; if (까지 && j.글.indexOf(까지) < 0) throw Error('부탁 글에 「' + 까지 + '」이 없다'); const 장들 = []; for (let i = 쓴[k] ?? 0; i < j.장.length && (j.장[i - 1] ?? -1) < 끝; i++) { 쓴[k] = i + 1; const 새 = j.장[i] - (j.장[i - 1] ?? 0); 장들.push([`${k}_쓰기_${String(i).padStart(3, '0')}`, 새 > 12 ? 500 : 새 * 85]); } 손.걷기('입력'); await 층.오른쪽차례(장들); },
      보내기: async k => { await g.챗.누르기(k, '보내기'); const 때 = JSON.parse(await fs.readFile(path.join(일터, '사진', 편.사진 || 이름, `${k}_답.json`), 'utf8')); await 층.오른쪽차례(때.map((ms, i) => [`${k}_답_${String(i).padStart(3, '0')}`, ms - (때[i - 1] ?? 0)])); },
      다온: async k => { const j = JSON.parse(await fs.readFile(path.join(일터, '사진', 편.사진 || 이름, `${k}_온.json`), 'utf8')); await 층.오른쪽(`${k}_온`, { y: j.처음 }); } },
    // 녹화에 남기지 않고 화면을 바꾼다(사진이 화면을 덮고 있는 동안 종이를 옮겨 두는 것 같은 일). 진짜 마우스는 제자리로 돌려놓는다
    몰래: async 하기 => { const q = 손.자리(); await 하기(손.진짜); await 손.진짜.mouse.move(q.x, q.y); },
    // 그림을 그 배율까지 키운다(녹화에 남기지 않는다 — 준비에서, 또는 사진이 덮고 있을 때). x · y(CSS px)가 제자리에 남는다. 화면 전체에 작은 그림 하나만 있을 때 글자가 보이게
    키우기: (배율, x = 4, y = 4) => g.몰래(async p => { const 지금 = () => p.evaluate(() => document.querySelector('.djs-container .viewport').getCTM().a); await p.mouse.move(x, y); await p.keyboard.down('Control'); for (let k = 0; k < 30 && await 지금() < 배율 - .04; k++) { await p.mouse.wheel(0, -40); await p.waitForTimeout(40); } await p.keyboard.up('Control'); await p.waitForTimeout(250); }),
    // 그 줄이 화면 위에서 top px쯤에 오게 굴린다
    오른쪽보이기: async (글, top = 420, ms) => { const L = await 층.오른쪽줄(글), y0 = await 층.오른쪽자리(); await 층.오른쪽굴리기(Math.max(0, y0 + L[0].y - top), ms); } };
  return g;
}

export async function seg(ctx, n) {
  const 큐글 = JSON.parse(await fs.readFile(ctx.cueFile, 'utf8')), 이름 = 큐글.편, 편 = await import(pathToFileURL(path.join(여기, '..', 큐글.편 + '.mjs')).href + '?' + Date.now());
  ctx.hl?.end('다음 구간');      // 마지막 말의 강조는 말이 끝날 때까지 둔다 — 조작이 끝나자마자 걷었더니 0.7초만 번쩍이고 말은 몇 초 더 이어졌다(2026-12-26)
  const 큐들 = 큐글.cues.filter(q => q.segment === n); if (!큐들.length) throw Error(`${ctx.cueFile}: 구간 ${n} 큐 없음`);
  const 둠파일 = path.join(일터, '둠', 이름 + '.json'); await fs.mkdir(path.dirname(둠파일), { recursive: true }); await fs.mkdir(path.join(일터, '받은파일'), { recursive: true });
  const 둠 = n === 큐글.cues[0].segment && !ctx.resuming ? {} : JSON.parse(await fs.readFile(둠파일, 'utf8').catch(() => '{}')), g = 묶음(ctx, 편, 이름);
  await 깨우기(g.손.진짜);      // 좁은 자리만 바뀐 화면도 끝까지 찍히게(깨움.mjs 머리말)
  // 녹화 밖에서 화면을 만든다(첫 구간의 페이지 열기 같은 것). 여기서 누르고 끈 것은 영상에 없으므로 화살표 기록에 남기지 않고, 화살표는 녹화가 시작할 자리로 되돌린다
  if (편.준비?.[n] && !ctx.resuming) {
    const { recordMotion, recordClick, virtualPointer: 시작 } = ctx; ctx.recordMotion = ctx.recordClick = () => {};
    try { await 편.준비[n](g, 둠); } finally { Object.assign(ctx, { recordMotion, recordClick }); } await ctx.p.mouse.move(시작.x, 시작.y); g.손.자리정하기(시작.x, 시작.y);
  }
  await ctx.begin();
  for (const q of 큐들) {
    const fn = 편.큐[q.id]; if (fn === undefined) throw Error(`${이름}: 큐 ${q.id}의 조작이 없다(말만 하는 큐는 null)`);
    const 길이 = JSON.parse(await fs.readFile(`${ctx.audio}/${q.id}.json`, 'utf8')).duration_ms, 산 = await fs.readFile(path.join(음성, q.id + '.json'), 'utf8').then(JSON.parse).catch(() => null), al = 산?.text === q.text ? 산.alignment : null; let 앞 = -1;
    await ctx.say(q.id, fn ? async () => {
      const t0 = Date.now();
      const 때 = async 구절 => {
        const i = q.text.indexOf(구절); if (i < 0) throw Error(`대사에 없는 구절 — ${구절}`); if (q.text.indexOf(구절, i + 1) >= 0) throw Error(`대사에 두 번 나오는 구절 — ${구절}`); if (i <= 앞) throw Error(`구절의 차례가 거꾸로다 — ${구절}`); 앞 = i;
        if (ctx.rehearsal) return; let ms = 길이 * i / q.text.length;
        if (al) { const s = al.characters.join(''); let 찾을 = 구절; for (const [a, b] of Object.entries(큐글.read_as || {})) 찾을 = 찾을.replaceAll(a, b); const k = s.indexOf(찾을); if (k >= 0) ms = al.character_start_times_seconds[k] * 1000; }
        const w = t0 + ms - 앞당김 - Date.now(); if (w > 0) await ctx.sleep(w); else ctx.늦음?.(q.id, 구절, -w); };      // 늦음: 시간재기.mjs가 받아 적는다
      await fn(g, 때, 둠);
    } : null, { pointDelay: 0, gap: Math.round((q.gap ?? 1.3) * 1000) });
    await fs.writeFile(둠파일, JSON.stringify(둠, null, 1));
  }
  if (!ctx.rehearsal) await ctx.sleep(700);
  await fs.mkdir(path.join(일터, '끝화면'), { recursive: true }); await ctx.p.screenshot({ path: 끝화면(이름, n) }); return { 구간: n };
}
