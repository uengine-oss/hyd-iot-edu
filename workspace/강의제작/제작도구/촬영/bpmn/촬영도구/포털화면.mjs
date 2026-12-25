// 포털에서 되풀이되는 일(흐름 가져오기 · 단계 정하기 · 등록 · 배포 · 고장 내기 · 승인 · 진행 상황 읽기)을 묶은 도우미. 처음이면 이 머리말을 읽고 본보기 ../통합_09_07_내그림으로돌리기.mjs의 3 · 4절(단계 정하기)과 7 · 8절(고장 · 승인)을 대본과 나란히 본다.
//
// 편 파일에서는 이렇게 쓴다. 이름은 모두 화면에 보이는 글 그대로 주고(띄어쓰기는 달라도 된다), 그 글이 화면에 없으면 그 자리에서 멈춘다.
//   import { 보며 } from './촬영도구/포털화면.mjs';
//   nd0309: async (g, 때) => { const { 창 } = g.포털; await 때('‘조치 후보 승인 · 반려’를'); await 창.하는일('조치 후보 승인 · 반려'); await 때('‘운전원’으로 정합니다'); await 창.고르기('role', '운전원'); await g.강조(창.칸('role')); },
//   하는 것(다음 · 누가 · 하는일 · 고르기 · 가져오기 · 등록 · 배포 · 승인 …)은 누르고 그 결과가 화면에 나올 때까지 기다린다. 메뉴고르기 · 복구는 누르기만 하니 뒤에 g.포털.기다림을 붙인다.
//   가리키는 것(단추 · 칸 · 물음 · 줄 · 알림 …)은 자리만 말한다 — 보며 · g.강조 · g.포털.누르기에 준다. 그림의 기호 · 둘레 · 화살표 · 지금표만은 그때 자리를 재어 오므로 await를 붙인다: g.강조(await 그림.기호('운전원 승인'))
//   보며(g, 대상, 모양, 옵) = 화면 밖이면 굴려 들인 뒤 강조. 모양을 안 주면 구절은 형광띠, 나머지는 네모. 이미 보이는 것은 g.강조로 충분하다.
//
//   g.포털.흐름  흐름 화면   파일고르기(파일) → 가져오기() · 줄(이름) · 정할것() · 정할줄(이름) · 알림(구절) · 고칠곳(구절) · 단추('등록') · 등록() · 배포창() → 배포() · 메뉴열기('점셋', '고친 그림 가져오기') → 메뉴고르기(같은 것) · 경보줄(이름) · 경보판닫기()
//   g.포털.창    단계 창     다음('냉각 명령') → 누가('AI') → 하는일('판단 · 제안') → 고르기('agent', '냉각 긴급 대응 에이전트') → 닫기(). 짚을 때는 제목(이름) · 물음(글) · 고른일(글) · 칸(이름) · 안내(구절) · 길(이름)
//   g.포털.그림  흐름 그림   지금 화면에 보이는 것(흐름 화면 · 처리 건 · [전체 흐름] 창)에서 찾는다: 기호('운전원 승인') · 화살표('승인?', '냉각 명령')는 강조에 'band'로 · 상태기다림('냉각 명령', ['지금', '끝남'])
//   g.포털.건    처리 건     할일기다림() → 승인() · 값칸('유온') · 보기('흐름 그림' | '목록') · 줄(이름) · 줄글(이름, 구절) · 끝나기() → 결과표() · 결과글(구절)
//   g.포털.설비  결함 시뮬레이션   고장넣기() → 건열림() → 건보기() · 복구() → 복구됨() · 단추('시작' | '초기화' | '사건' …) · 카드(설비)
//   여기에 없는 대상은 { css, 글, 구절, … }로 바로 준다(꼴은 포털판.mjs 머리말). 두 편 넘게 쓸 것이면 여기에 더한다.
//
// 리허설에서 실제로 걸렸던 것
//   - 단계 창이 떠 있는 동안에는 뒤 화면을 굴릴 수 없다. 창을 띄운 채 뒤의 그림을 짚으려면 창을 열기 전에 g.포털.맨위로()를 하고, 그림은 { 그대로: true }로 잰다. 창에 가린 오른쪽 네모는 짚어도 보이지 않는다.
//   - 값을 넣으면 맨 위에 안내가 끼어들며 칸이 아래로 밀린다. g.포털.기다림(창.안내(…))으로 안내가 나온 것을 본 뒤에 강조를 건다 — 먼저 걸면 네모가 옛 자리에 남는다.
//   - 고르는 목록의 펼친 모습은 녹화에 없다. 무엇이 있는지 말로 읽는 자리는 g.포털.목록글(칸)을 g.층.글상자로 띄운다(본보기 nd0402).
//
// 포털이 아직 비지 않았으면 메모리포털.py로 흐름 화면 절(가져오기 ~ 배포)을 먼저 리허설한다. 띄우는 명령은 그 파일 머리말에 있다. 고장 · 승인 · 처리 건 절은 진짜 포털에서만 돈다.
import { 선길 } from './선길.mjs';
const 같게 = t => t.replace(/\s/g, '');
export async function 보며(g, 대상, 모양 = 대상.구절 ? 'band' : 'box', 옵 = {}) {
  const L = (대상.줄들 || 대상.묶음 || [대상]).filter(x => x.css); if (L.length) { await g.포털.보이기(L.at(-1)); if (L.length > 1) await g.포털.보이기(L[0]); }
  await g.강조(대상, 모양, 옵);
}

// ───────── 흐름(왼쪽 목록 · 고른 흐름의 머리와 정할 것 · 가져오기 · 등록 · 배포)
export class 흐름화면 {
  constructor(포) { this.포 = 포; }
  줄(이름) { return { css: '#flowList .row', 글: 이름, 제목: ['.row-title', 이름] }; }
  줄표(이름) { return { css: '.tag', 안: '#flowList .row', 안제목: ['.row-title', 이름] }; }      // 「운영 중」 같은 알약
  이름(글) { return { css: '#flowHead .pane-title h2', 구절: 글 }; }
  상태() { return { css: '#flowHead .pane-title h2 > .tag' }; }
  정할것() { return { css: '#flowPlan > h3' }; }      // 「정할 것 9 / 9」 — 아홉 줄이 이 아래에 있다
  정할줄(이름) { return { css: '#flowPlan .row', 글: 이름, 제목: ['.row-title', 이름] }; }
  정할표(이름) { return { css: '.tag', 안: '#flowPlan .row', 안제목: ['.row-title', 이름] }; }
  알림(구절) { return { css: '#flowNote .alert', ...(구절 ? { 구절 } : {}) }; }
  고칠곳(구절) { return { css: '#flowFix .alert[data-variant="destructive"]', ...(구절 ? { 구절 } : {}) }; }
  단추(무엇) { return { css: { 가져오기: '#flowImportOpen', 다음: '#flowHead #flowNext', 등록: '#flowHead #flowRegister', 배포: '#flowHead #flowDeployGo', 고친그림: '#flowHead #flowRedraw', 점셋: '#flowMore-trigger', 화면점셋: '#flowsHeadMore-trigger', 전체흐름: '#flowPicture [data-flow-all]' }[무엇] }; }
  // 왼쪽 목록에서 흐름 하나를 연다
  async 열기(이름) { await this.포.기다림(this.줄(이름), 15); await this.포.누르기(this.줄(이름)); await this.포.될때까지(t => { const e = document.querySelector('#flowList .row[aria-current="true"] .row-title'), h = document.querySelector('#flowHead h2'); return !!e && e.textContent.trim() === t && !!h && h.textContent.includes(t); }, 이름, 15, `흐름 「${이름}」이 열리기`); await this.포.그림.그려짐(); }
  // 점 세 개 메뉴: 열어 두고(무엇이 있는지 보이게), 그 안의 줄을 누른다. 어느 = '점셋'(고른 흐름) | '화면점셋'(화면 맨 위)
  메뉴줄(어느, 글) { return { css: `${{ 점셋: '#flowMore-menu', 화면점셋: '#flowsHeadMore-menu' }[어느]} [role="menuitem"]`, 글 }; }
  async 메뉴열기(어느, 글) { await this.포.누르기(this.단추(어느)); await this.포.기다림(this.메뉴줄(어느, 글), 5); }
  async 메뉴고르기(어느, 글) { await this.포.누르기(this.메뉴줄(어느, 글)); }
  파일칸() { return { css: '.flow-import .file-picker' }; }      // [파일 선택] 단추와 그 옆의 파일 이름
  // 가져오기 폼이 열려 있을 때: 파일을 고르고, [가져오기]를 누르고, 그림이 그려질 때까지. 묻는 창이나 못 가져온 까닭이 나오면 그 글로 멈춘다
  async 파일고르기(파일) { await this.포.파일넣기(this.파일칸(), 파일); await this.포.될때까지(() => /\.(bpmn|xml)$/.test(document.querySelector('.flow-import .file-name')?.textContent.trim() || ''), null, 5, '고른 파일의 이름이 보이기'); }
  async 가져오기() {
    await this.포.누르기({ css: '#flowImport' });
    const r = await this.포.될때까지(() => { const m = document.querySelector('#flowImportMsg .alert'); if (m) return { 탈: m.textContent.replace(/\s+/g, ' ').trim() }; return !document.querySelector('#flowImport') && document.querySelector('#flowNote .alert') && document.querySelector('#flowPlan .row') ? { 됨: true } : null; }, null, 30, '그림을 가져오기');
    if (r.탈) throw Error('그림을 가져오지 못했다 — ' + r.탈); await this.포.그림.그려짐();
  }
  async 등록() { await this.포.누르기({ css: '#flowHead #flowRegister:not([disabled])' }); await this.#알림글('등록했습니다', '등록하지 못했습니다'); await this.포.기다림(this.단추('배포'), 15); }
  // 배포 창을 열고 무엇이 달라지는지 다 읽힐 때까지. 창글(구절)로 그 줄을 짚는다
  async 배포창() { await this.포.누르기(this.단추('배포')); await this.창기다림(); }
  창기다림() { return this.포.될때까지(() => { const b = document.querySelector('#flowDeploy[open] #flowDeployDo'); return !!b && !b.disabled && !!document.querySelector('#deployEffects p'); }, null, 20, '배포 창이 열리기'); }      // 「…」 › [경보에서 내리기]도 이 창이 열린다
  창글(구절) { return { css: '#deployEffects', 구절 }; }
  사유칸() { return { css: '#deployReason' }; }
  배포단추() { return { css: '#flowDeployDo' }; }
  // 배포 창의 마지막 단추([배포] · [내리기])를 누르고 끝난 글이 나올 때까지. 끝글 = '배포했습니다' | '내렸습니다'
  async 배포(끝글 = '배포했습니다') { await this.포.누르기(this.배포단추()); const r = await this.포.될때까지(() => { const m = document.querySelector('#deployError .alert'); return m ? { 탈: m.textContent.trim() } : !document.querySelector('#flowDeploy[open]') ? { 됨: true } : null; }, null, 30, '배포가 끝나기'); if (r.탈) throw Error('배포하지 못했다 — ' + r.탈); await this.#알림글(끝글, '못했습니다'); }
  경보줄(이름) { return { css: '#deployRoutes tbody tr', 글: 이름 }; }      // 「경보별 운영 흐름」 판
  async 경보판닫기() { await this.포.누르기({ css: '#deployRoutesBox [data-routes-close]' }); await this.포.될때까지(() => !document.querySelector('#deployRoutesBox[open]'), null, 5, '경보별 운영 흐름이 닫히기'); }
  async #알림글(됨, 안됨) { const r = await this.포.될때까지(([a, b]) => { const t = document.querySelector('#flowNote')?.textContent || ''; return t.includes(b) ? { 탈: t.trim() } : t.includes(a) ? { 됨: true } : null; }, [됨, 안됨], 30, `「${됨}」이 나오기`); if (r.탈) throw Error(r.탈); }
}

// ───────── 단계 창(「정할 것」의 줄이나 [다음: …]이 여는 옆 판). 고른 것은 저절로 저장되고, 서버의 답이 오면 [다음]의 이름과 맨 위 안내가 바뀐다
export class 단계창 {
  constructor(포) { this.포 = 포; }
  제목(글) { return { css: '#flowStepTitle', ...(글 ? { 구절: 글 } : {}) }; }      // 단계 이름을 주면 글 너비만큼만 두른다
  밑글(구절) { return { css: '#flowStepSub', 구절 }; }      // 「사람이 하는 단계 · 레인 「담당자」」
  칸(이름) { return { css: `#flowStepBody [data-f="${이름}"]` }; }      // 이름: agent · role · timer.n · timer.u · fork.var · cfg.outcome · cfg.title · cfg.summary · cfg.notify.0.role · cfg.mail.to …
  물음(글) { return { css: '#flowStepBody .flow-ask', 글 }; }
  고른일(글) { return { css: '#flowStepBody .flow-opt[data-on]', 글, 제목: ['b', 글] }; }
  안내(구절) { return { css: '#flowStepBody [data-step-alert] .alert', 구절 }; }      // 창 맨 위의 「미리 알아 둘 것」
  길(이름) { return { css: '#flowStepBody .flow-road', 글: 이름, 제목: ['.flow-road-to b', 이름] }; }      // 갈림에서 그 단계로 가는 길 한 줄
  길칸(이름) { return { css: 'select[data-f$=".when"]', 안: '#flowStepBody .flow-road', 안제목: ['.flow-road-to b', 이름] }; }
  다음단추() { return { css: '#flowStepFoot button[data-step-go]:not([data-variant])' }; }
  닫기단추(어디 = '아래') { return { css: 어디 === '아래' ? '#flowStepFoot [data-step-close]' : '#flowStep header [data-step-close]' }; }      // 아래 [닫기]는 마지막 단계에만 있고, 오른쪽 위 ×는 늘 있다
  열렸나() { return this.포.손.진짜.evaluate(() => !!document.querySelector('#flowStep')?.open); }
  async 열림(제목) { await this.포.될때까지(t => { const h = document.querySelector('#flowStep[open] #flowStepTitle'); return !!h && h.textContent.replace(/\s/g, '') === t; }, 같게(제목), 10, `단계 창 「${제목}」이 열리기`); await this.포.쉼(250); }
  // [다음: 이름]을 누른다 — 창이 닫혀 있으면 머리의 단추, 열려 있으면 창 아래 단추. 단추의 이름과 창의 제목이 다른 단계는 제목을 따로 준다(시계: 다음('운전원 승인 기한', '「운전원 승인」이 늦으면'))
  async 다음(이름, 제목 = 이름) { const 대상 = await this.열렸나() ? this.다음단추() : { css: '#flowHead #flowNext' }; await this.포.기다림({ ...대상, 글: '다음: ' + 이름 }, 10); await this.포.누르기(대상); await this.열림(제목); }
  // 「정할 것」의 줄을 눌러 그 단계를 연다
  async 줄로(이름) { await this.포.누르기(this.포.흐름.정할줄(이름)); await this.열림(이름); }
  async 누가(글) { await this.포.누르기({ css: '#flowStepBody [data-who]', 꼭: 글 }); await this.포.기다림({ css: '#flowStepBody [data-who][aria-checked="true"]', 꼭: 글 }, 5); }
  // 「이 단계에서 무엇을 하나요?」에서 하나를 고른다. 고르면 그 하나만 남는다. 처음 보이는 것에 없으면 「다른 종류 보기」를 편다
  async 하는일(글) {
    if (await this.포.보이나(this.고른일(글))) return; if (await this.포.보이나({ css: '#flowStepBody [data-kinds-open]' })) await this.포.누르기({ css: '#flowStepBody [data-kinds-open]' });
    const 카드 = { css: '#flowStepBody .flow-opt', 글, 제목: ['b', 글] }; if (!await this.포.보이나(카드)) await this.포.누르기({ css: '#flowStepBody .flow-more > summary' }); await this.포.누르기(카드); await this.포.기다림(this.고른일(글), 5);
  }
  async 고르기(칸, 글) { await this.포.고르기(this.칸(칸), 글); }
  async 길고르기(이름, 글) { await this.포.고르기(this.길칸(이름), 글); }
  // 「더 알릴 사람」에 역할 한 줄을 더하고 고른다
  더하기단추() { return { css: '#flowStepBody [data-cfg-add="notify"]' }; }
  async 역할더하기() { const n = await this.포.손.진짜.evaluate(() => document.querySelectorAll('#flowStepBody [data-f^="cfg.notify."][data-f$=".role"]').length); await this.포.누르기(this.더하기단추()); await this.포.기다림(this.칸(`cfg.notify.${n}.role`), 5); return n; }
  async 닫기(어디 = '아래') { await this.포.누르기(this.닫기단추(어디)); await this.포.될때까지(() => !document.querySelector('#flowStep[open]'), null, 5, '단계 창이 닫히기'); await this.저장됨(); }
  저장됨() { return this.포.될때까지(() => /^저장됨/.test(document.querySelector('#flowHead [data-flow-saved]')?.textContent || ''), null, 20, '고친 것이 저장되기'); }
}

// ───────── 흐름 그림. 포털은 bpmn-js로 그리므로 네모 · 동그라미 · 마름모 · 화살표가 저마다 요소다. 이름으로 찾아 그때 화면의 자리를 잰다
const 상태이름 = { 'is-done': '끝남', 'is-now': '지금', 'is-hold': '보류', 'is-fail': '멈춤', 'is-todo': '남음', 'plan-done': '정함', 'plan-now': '지금 정할 것', 'plan-bad': '고칠 것' };
const 그림재기 = ({ 이름, 곁, 째, 닿을, 상태이름 }) => {      // 페이지 안에서 돈다
  const 보임 = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.checkVisibility({ checkVisibilityCSS: true }); }, 같게 = t => (t || '').replace(/\s/g, ''), 재 = e => { const b = e.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
  const 뿌리 = ['dialog.flow-dialog[open]', '#flowPicture', '#casePath'].find(s => { const e = document.querySelector(s + ' .djs-container'); return e && 보임(e); }); if (!뿌리) return { 탈: '화면에 보이는 흐름 그림이 없다' };
  const 판 = document.querySelector(뿌리 + ' .djs-container'), 도형 = [...판.querySelectorAll('.djs-shape')], 몸 = id => 도형.find(e => e.dataset.elementId === id), 속 = id => 몸(id).querySelector(':scope > .djs-visual'), 가운데 = id => { const b = 재(속(id)); return [b.x + b.w / 2, b.y + b.h / 2]; };
  if (!이름) return { 뿌리, 칸: 재(판), 수: 도형.length };
  const 찾기 = (글, 옆, k) => { let L = [...new Set(도형.filter(e => { const v = e.querySelector(':scope > .djs-visual'); return v && 같게(v.textContent) === 같게(글); }).map(e => e.dataset.elementId.replace(/_label$/, '')))].filter(몸);
    if (L.length > 1 && 옆) { const o = 찾기(옆); if (o.탈) return o; const [x, y] = 가운데(o.id); L.sort((a, b) => { const [p, q] = 가운데(a), [r, s] = 가운데(b); return Math.hypot(p - x, q - y) - Math.hypot(r - x, s - y); }); return { id: L[0] }; }
    if (k !== undefined && L[k]) return { id: L[k] }; return L.length === 1 ? { id: L[0] } : { 탈: `흐름 그림에 「${글}」이 ${L.length}개` }; };
  const a = 찾기(이름, 곁, 째); if (a.탈) return a; const g = 몸(a.id), 이름표 = 몸(a.id + '_label')?.querySelector(':scope > .djs-visual'), 표 = [...판.querySelectorAll('.djs-overlays')].find(e => e.dataset.containerId === a.id)?.querySelector('.bpmn-tip');
  const 온 = { 뿌리, 칸: 재(판), id: a.id, 상자: 재(속(a.id)), 이름표: 이름표 && 재(이름표).w ? 재(이름표) : null, 상태: Object.entries(상태이름).filter(([k]) => g.classList.contains(k)).map(([, v]) => v)[0] || '', 지금표: 표 && 보임(표) ? { ...재(표), 글: 표.textContent.trim() } : null };
  if (!닿을) return 온; const c = 찾기(닿을, 이름); if (c.탈) return c;
  const A = 온.상자, C = 재(속(c.id)), 안 = ([x, y], r) => x > r.x - 16 && x < r.x + r.w + 16 && y > r.y - 16 && y < r.y + r.h + 16;
  for (const e of 판.querySelectorAll('.djs-connection')) { const q = [...e.querySelectorAll(':scope > .djs-visual path')].find(x => !x.closest('defs') && x.getTotalLength() > 1); if (!q) continue; const m = q.getScreenCTM(), P = t => { const z = q.getPointAtLength(t); return [z.x * m.a + m.e, z.y * m.d + m.f]; }; if (안(P(0), A) && 안(P(q.getTotalLength()), C)) return { ...온, 닿은: C, 선: e.dataset.elementId, 선상태: e.classList.contains('is-done') ? '끝남' : '' }; }
  return { 탈: `「${이름}」에서 「${닿을}」으로 가는 화살표가 없다` };
};
const 안에 = (b, 칸) => b.x >= 칸.x - 2 && b.y >= 칸.y - 2 && b.x + b.w <= 칸.x + 칸.w + 2 && b.y + b.h <= 칸.y + 칸.h + 2, 감싸 = L => { const x = Math.min(...L.map(b => b.x)), y = Math.min(...L.map(b => b.y)); return { x, y, w: Math.max(...L.map(b => b.x + b.w)) - x, h: Math.max(...L.map(b => b.y + b.h)) - y }; };
export class 흐름그림 {
  constructor(포) { this.포 = 포; }
  async 재기(물음 = {}) { const r = await this.포.손.진짜.evaluate(그림재기, { ...물음, 상태이름 }); if (r.탈) throw Error(r.탈); return r; }
  그려짐(초 = 20) { return this.포.될때까지(() => ['dialog.flow-dialog[open]', '#flowPicture', '#casePath'].some(s => { const c = document.querySelector(s + ' .djs-container'), b = c?.getBoundingClientRect(); return !!b && b.width > 0 && c.querySelectorAll('.djs-shape').length > 1 && !document.querySelector(s + ' .flow-wait'); }), null, 초, '흐름 그림이 그려지기').then(() => this.포.쉼(300)); }
  // 그림 칸을 화면 안으로 굴리고, 그래도 칸 밖에 있는 네모는 그림을 잡아 끌어 들인다(처리 건의 그림은 지금 단계 둘레만 보인다)
  async #들이기(물음들) {
    for (let k = 0; k < 4; k++) {
      let L = await Promise.all(물음들.map(q => this.재기(q))); if (!L[0].뿌리.startsWith('dialog')) { await this.포.보이기({ css: L[0].뿌리 + ' .flow-canvas' }, .5); L = await Promise.all(물음들.map(q => this.재기(q))); }
      const 칸 = L[0].칸, u = 감싸(L.flatMap(r => [r.상자, r.닿은, r.이름표].filter(Boolean))); if (안에(u, 칸)) return L; if (u.w > 칸.w - 12 || u.h > 칸.h - 12) throw Error('한 번에 보이기에는 그림 칸보다 넓다: ' + 물음들.map(q => q.이름).join(' · '));
      const 갈 = (a, w, c, W) => (a < c ? c - a + 14 : a + w > c + W ? c + W - a - w - 14 : 0), dx = 갈(u.x, u.w, 칸.x, 칸.w), dy = 갈(u.y, u.h, 칸.y, 칸.h), x = 칸.x + (dx < 0 ? 칸.w - 30 : 30), y = 칸.y + (dy < 0 ? 칸.h - 46 : 30);
      await this.포.p.mouse.move(x, y); await this.포.p.mouse.down(); await this.포.p.mouse.move(Math.max(칸.x + 6, Math.min(칸.x + 칸.w - 6, x + dx)), Math.max(칸.y + 6, Math.min(칸.y + 칸.h - 6, y + dy))); await this.포.p.mouse.up(); await this.포.쉼(250);
    }
    throw Error('그림을 끌어도 칸 안에 들어오지 않는다: ' + 물음들.map(q => q.이름).join(' · '));
  }
  // 네모 · 동그라미 · 마름모의 자리(강조 · 짚기에 그대로 준다). 밑이름 = 밑에 적힌 이름까지, 곁 = 같은 이름이 여럿일 때 그 단계에 가까운 것, 그대로 = 굴리거나 끌지 않고 지금 보이는 자리만(옆 판이 떠 있을 때)
  async 기호(이름, { 밑이름 = false, 그대로 = false, ...물음 } = {}) { const q = { 이름, ...물음 }, r = 그대로 ? await this.재기(q) : (await this.#들이기([q]))[0]; return 밑이름 && r.이름표 ? 감싸([r.상자, r.이름표]) : r.상자; }
  // 여럿을 한 화면에 들인 뒤 감싸는 상자 하나로(따로 두르려면 기호를 줄들로 준다)
  async 둘레(...이름들) { return 감싸((await this.#들이기(이름들.map(이름 => ({ 이름 })))).map(r => r.상자)); }
  // 화살표가 지나는 길을 꺾이는 데마다 나눈 띠: g.강조(await g.포털.그림.화살표('승인?', '냉각 명령'), 'band')
  async 화살표(이름, 닿을, { 그대로 = false } = {}) { const q = { 이름, 닿을 }, r = 그대로 ? await this.재기(q) : (await this.#들이기([q]))[0]; return { 줄들: await 선길({ 손: this.포.손 }, r.선, 9, r.뿌리) }; }
  // 「지금 · 내가 할 일」 꼬리표
  async 지금표(이름) { const r = (await this.#들이기([{ 이름 }]))[0]; if (!r.지금표) throw Error(`「${이름}」에 「지금」 표시가 없다(상태: ${r.상태})`); return r.지금표; }
  상태(이름) { return this.재기({ 이름 }).then(r => r.상태); }
  // 그 단계의 상태가 바뀔 때까지 기다린다 → 그때 상태. 상태들: '지금' · '끝남' · '남음' · '멈춤'. 멈춤이 되면(기다리던 것이 아니면) 바로 멈춘다
  async 상태기다림(이름, 상태들, 초 = 30) { const 끝 = Date.now() + 초 * 1000; for (let s = ''; ; ) { s = await this.재기({ 이름 }).then(r => r.상태, e => e.message); if (상태들.includes(s)) return s; if (s === '멈춤') throw Error(`「${이름}」 단계가 멈췄다`); if (Date.now() > 끝) throw Error(`${초}초 안에 「${이름}」이 ${상태들.join(' · ')}이 되지 않았다(지금 ${s})`); await this.포.손.진짜.waitForTimeout(200); } }
  // [전체 흐름]을 눌러 큰 창으로 편다 · 닫는다
  async 전체() { const { 뿌리 } = await this.재기(); await this.포.누르기({ css: 뿌리 + ' [data-flow-all]' }); await this.포.될때까지(() => document.querySelectorAll('dialog.flow-dialog[open] .djs-shape').length > 1 && !document.querySelector('dialog.flow-dialog .flow-wait'), null, 15, '전체 흐름이 그려지기'); await this.포.쉼(500); }
  async 전체닫기() { await this.포.누르기({ css: 'dialog.flow-dialog [data-fd-close]' }); await this.포.될때까지(() => !document.querySelector('dialog.flow-dialog'), null, 5, '전체 흐름이 닫히기'); }
}

// ───────── 처리 건(왼쪽 목록 · 내가 할 일 · 결과 · 진행 상황)
export class 처리건 {
  constructor(포) { this.포 = 포; }
  이름(구절) { return { css: '#instDetail .case-title', 구절 }; }
  목록줄(이름, 째 = 0) { return { css: '#instList .row', 글: 이름, 제목: ['.row-title', 이름], 째 }; }      // 0 = 맨 위(가장 최근)
  목록표(이름, 째 = 0) { return { css: '.tag', 안: '#instList .row', 안제목: ['.row-title', 이름], 안째: 째 }; }
  async 고르기(이름, 째 = 0) { await this.포.누르기(this.목록줄(이름, 째)); await this.포.될때까지(() => { const I = window.hydInstances?.I; return !!I && !I.loading && !!I.view && I.view.instance.proc_inst_id === I.sel && !!document.querySelector('#instDetail #casePath'); }, null, 15, '처리 건이 열리기'); await this.포.쉼(400); }
  // 내가 할 일(승인 카드)
  할일(구절) { return { css: '#todoPanel section.turn', ...(구절 ? { 구절 } : {}) }; }
  AI판단(구절) { return { css: '#todoPanel .turn-ai p', ...(구절 ? { 구절 } : {}) }; }
  값칸(글) { return { css: '#todoPanel .turn-facts > div', 글 }; }
  승인단추() { return { css: '#tdGo' }; }
  할일기다림(초 = 60) { return this.포.될때까지(() => !!document.querySelector('#todoPanel [data-ai-slot] p') && !!document.querySelector('#tdGo') && !document.querySelector('#tdGo').disabled, null, 초, '승인 카드가 다 나오기'); }
  // [승인]을 누르고, 판이 사라지고 화면이 맨 위로 올라갈 때까지
  async 승인() { await this.포.누르기(this.승인단추()); const r = await this.포.될때까지(() => { const m = document.querySelector('#todoPanel .turn-msg[data-tone="danger"]'); return m ? { 탈: m.textContent.trim() } : !document.querySelector('#todoPanel section.turn #tdGo') && scrollY < 2 ? { 됨: true } : null; }, null, 30, '승인이 넘어가기'); if (r.탈) throw Error('승인하지 못했다 — ' + r.탈); }
  // 진행 상황
  async 진행으로() { await this.포.보이기({ css: '#instDetail .case-progress > header' }, .02, { 꼭: true }); }
  보기단추(무엇) { return { css: '#instDetail [data-case-view]', 꼭: 무엇 }; }
  async 보기(무엇) { await this.포.누르기(this.보기단추(무엇)); if (무엇 === '흐름 그림') await this.포.그림.그려짐(); else await this.포.쉼(300); }
  줄(이름) { return { css: '#instRecord .step', 글: 이름, 제목: ['.step-title', 이름] }; }
  줄글(이름, 구절) { return { css: '.step-sub', 안: '#instRecord .step', 안제목: ['.step-title', 이름], 구절 }; }
  // 결과 카드(끝난 건)
  결과표() { return { css: '#caseTop .case-result > header .tag' }; }      // 「정상」 · 「미달」
  결과글(구절) { return { css: '#caseTop .case-result .result-main', 구절 }; }
  지금값(구절) { return { css: '#caseTop .case-result [data-result-now]', ...(구절 ? { 구절 } : {}) }; }      // 「지금 HYD-01의 유온은 …」 — 경보가 꺼지면 줄째 사라진다
  결과값(이름) { return { css: '#caseTop .case-result dl.kv dd', 째: 0, 안: '#caseTop .case-result', 안글: 이름 }; }      // 표의 첫 값(유온)
  끝나기(초 = 180) { return this.포.될때까지(() => !!document.querySelector('#caseTop .case-result'), null, 초, '처리 건이 끝나기'); }
}

// ───────── 결함 시뮬레이션(가상 설비). 설비 = 'HYD-01'이 1호기
export class 설비 {
  constructor(포) { this.포 = 포; }
  카드(설비 = 'HYD-01') { return { css: `#units .unit[data-asset="${설비}"]` }; }
  단추(일, 설비 = 'HYD-01') { return { css: `#units .unit[data-asset="${설비}"] [data-act="${{ 고장: 'degrade', 복구: 'restore', 시작: 'biz-start', 초기화: 'biz-reset', 사건: 'biz-event' }[일]}"]` }; }
  값줄(설비 = 'HYD-01') { return { css: `#units .unit[data-asset="${설비}"] [data-f="fact"]` }; }      // 「유온 … ℃ · 쿨러 성능 … %」
  상태(설비 = 'HYD-01') { return { css: `#units .unit[data-asset="${설비}"] [data-f="state"]` }; }      // 「운전 중」 · 「경보 발생」
  과정() { return { css: '#labFollowPanel' }; }
  과정줄(이름) { return { css: '#labFollow .lv-step', 글: 이름 }; }
  건으로() { return { css: '#labFollow .lv-step.ok .lv-go' }; }      // 과정 맨 아래의 「처리 건에서 보기」
  // [쿨러 열화 주입]. 앞에 돌린 과정이 화면에 남아 있어도 새 과정이 뜬 것을 본 뒤에 넘어간다
  async 고장넣기() { await this.포.누르기(this.단추('고장')); await this.포.될때까지(() => { const m = document.querySelector('#scenarioMsg[data-tone="danger"]'); if (m && m.textContent.trim()) throw Error(m.textContent.trim()); return !!document.querySelector('#labFollow .lv-step[data-step="case"]:not(.ok)'); }, null, 20, '고장이 들어가기'); }
  건열림(초 = 150) { return this.포.될때까지(() => { const f = document.querySelector('#labFollow .lv-step.fail'); if (f) throw Error('경보까지 가지 못했다 — ' + f.textContent.trim()); return !!document.querySelector('#labFollow .lv-step.ok[data-step="case"] .lv-go'); }, null, 초, '처리 건이 열리기'); }
  // 누르고 처리 건 화면으로 넘어간 것까지
  async 건보기() { await this.포.누르기(this.건으로()); await this.포.될때까지(() => !!document.querySelector('#view-instances.active #instDetail #casePath'), null, 15, '처리 건 화면이 열리기'); await this.포.쉼(400); }
  async 복구() { await this.포.누르기(this.단추('복구')); }
  // 다시 고장을 넣을 수 있을 때까지(쿨러 성능 100 % · 「운전 중」 · 주입 단추가 켜짐). 경보가 꺼지는 시간까지 1분 안팎이다
  복구됨(초 = 240) { return this.포.될때까지(() => { const u = document.querySelector('#units .unit[data-asset="HYD-01"]'); return !!u && /쿨러 성능 100 %$/.test(u.querySelector('[data-f="fact"]').textContent.trim()) && u.querySelector('[data-f="state"]').textContent.trim() === '운전 중' && u.querySelector('[data-act="degrade"]').getAttribute('aria-disabled') !== 'true'; }, null, 초, '1호기가 운전 중으로 돌아오기'); }
}
