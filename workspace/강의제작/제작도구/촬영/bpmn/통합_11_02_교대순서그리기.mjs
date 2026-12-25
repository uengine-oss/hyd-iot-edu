// 11회차 실습 1 「bpmn.io에서 두 사람이 확인하는 순서 그리기」의 조작. 쓰는 법은 촬영도구/구간.mjs 머리말, 큐 파일은 `node 촬영도구/큐만들기.mjs 통합_11_02_교대순서그리기`로 만든다.
// 사진은 사진_11_02.py가 찍는다(메모장에 다섯 줄이 써지는 모습 · 다운로드 폴더 · 토큰 페이지와 나란히). 그린 파일 교대인수인계.bpmn은 7절에서 받은파일/에 받고, 실습 2의 뒤 편(11_03_2)과 학생에게 줄 완성본이 이 파일을 쓴다.
import fs from 'node:fs'; import { 선길 } from './촬영도구/선길.mjs';
export const 대본 = '11회차/대본/02_실습_교대순서그리기.md', 사진 = '통합_11_02';
export const 쉼 = { ua0202: '결과 뒤', ua0206: '결과 뒤', ua0301: '결과 뒤', ua0302: '결과 뒤', ua0304: '결과 뒤', ua0402: '결과 뒤', ua0403: '결과 뒤', ua0405: '결과 뒤', ua0409: '결과 뒤', ua0412: '결과 뒤', ua0507: '결과 뒤', ua0603: '결과 뒤', ua0702: '결과 뒤', ua0703: '결과 뒤', ua0704: '결과 뒤', ua0705: '결과 뒤', ua0706: '결과 뒤' };
const 파일 = '교대인수인계.bpmn', 중 = r => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 });
const 프 = (x, y, w, h) => ({ 프레임: { x, y, w, h } });
const 아이콘 = 이름 => ({ css: `.djs-palette .entry[data-action="${이름}"]` }), 옆 = 이름 => ({ css: `.djs-context-pad .entry[data-action="${이름}"]` });
const 토큰단추 = (id, 제목) => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-context-pad[title="${제목}"]` }), 끝표시 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-element-notification` }), 토큰수 = id => ({ css: `.djs-overlays[data-container-id="${id}"] .bts-token-count` });
// 사진마다 잰 자리(프레임 px)와 줄마다의 사진 장수 — 사진_11_02.py가 사진 옆 자리.json에 적어 둔다
const 자리표 = g => JSON.parse(fs.readFileSync(g.파일('../사진/' + 사진 + '/자리.json'), 'utf8')), 자리 = (g, 이름) => { const r = 자리표(g)[이름]; if (!r) throw Error('자리표에 없다 ' + 이름); return 프(...r); };
// 메모장에 그 줄이 써지는 모습(사진 여러 장)
const 써지기 = async (g, 이름) => { const n = 자리표(g).장수[이름]; if (!n) throw Error('자리표에 없는 줄 ' + 이름); for (let k = 1; k <= n; k++) { await g.층.사진(`메모_${이름}_${String(k).padStart(2, '0')}`); await g.쉼(110); } };
const 줄띠 = r => ({ x: r.x, y: r.y, w: 30, h: r.h });      // 줄 이름이 적힌 왼쪽 띠
const 띠열기 = async (g, r) => { await g.손.p.mouse.dblclick(r.x + 14, r.y + r.h / 2); await g.판.이름칸(); };
// 되돌아가는 화살표의 가로줄을 잡고 「인계안 작성」보다 위로 올린다(그 화살표가 골라져 있어야 한다 — 고르지 않은 화살표는 뒤이어 두 번 눌러 이름을 적을 때 고름이 풀려 스패너가 안 나온다)
const 올리기 = async (g, 둠, x) => { const rt = await g.판.자리(둠.t), y = 중(rt).y; await g.판.잡아끌기({ x, y }, 0, rt.y - 18 - y); };
// 목록에서 그 줄을 두른 뒤 고른다
const 골라 = async (g, 글) => { const b = await (await g.판.목록줄(글)).boundingBox(); await g.강조({ x: b.x, y: b.y, w: b.width, h: b.height }, 'box', { 둘레: 2 }); await g.쉼(500); await g.판.고르기(글); };
// 화살표에 이름 칸을 연다
const 선두번 = async (g, id, 몫) => { const m = await g.판.선가운데(id, 몫); await g.손.p.mouse.dblclick(m.x, m.y); await g.판.이름칸(); };
// 화살표가 지나는 길을 따라 칠한다
const 길칠 = async (g, id, 옵) => g.강조({ 줄들: await 선길(g, id) }, 'band', 옵), 토큰길칠 = async (g, a, c, 옵) => 길칠(g, (await g.토큰.선(a, c)).id, 옵);

// Finished 표시는 몇 초 뒤 사라진다 — 뜨자마자 그 자리를 재고 화면을 붙들어, 말이 늦게 와도 두를 수 있게 한다
const 끝본 = async (g, id) => { await g.토큰.끝남(id); const r = await g.상자(끝표시(id)); await g.멈춘화면(); return r; };

// 페이지를 바꾸는 구간은 녹화 밖에서 열고, 앞 구간의 끝 화면을 사진으로 덮어 이어 보이게 한다
export const 준비 = {
  1: async g => { await g.판.처음열기(); await g.판.쿠키거절(); },
  2: async g => { await g.판.열기(); await g.층.끝화면(1); },
  // 7절의 첫 큐는 bpmn.io에서 파일을 받고 토큰 페이지로 건너간다. 받는 일과 페이지 열기는 여기서 하고, 화면은 6절 끝 그림 위에서 이어 간다(7절만 다시 돌릴 때는 이미 받은 파일을 쓴다)
  7: async (g, 둠) => { if (/demo\.bpmn\.io/.test(await g.손.진짜.url())) await g.판.내려받기(g.파일(파일)); await g.토큰.열기(); await g.층.끝화면(6); },
};

export const 큐 = {
  // ── 1. 정한 것을 다섯 줄로 적는다
  ua0101: async (g, 때) => {
    const 제 = '이번에 그릴 그림 — 교대 인수인계', 상 = ['받는 사람이 읽고, 모자라면 다시 확인해 달라고 한다', '그림에서도 앞에 한 일을 다시 하러 간다', '되돌아가는 화살표를 처음으로 그린다'], 자 = { x: 560, y: 560 };
    await 때('받는 사람이 인계안을'); await g.층.글상자(제, 상.slice(0, 1), 자); await 때('그림에서도 앞에'); await g.층.글상자(제, 상.slice(0, 2), { ...자, 새줄: 1 }); await 때('이렇게 되돌아가는'); await g.층.글상자(제, 상, { ...자, 새줄: 2 });
  },
  ua0102: async (g, 때) => {
    await g.층.글상자끄기(); await 때('메모장을 열어'); await g.층.사진('메모_빈', { 녹임: 200 });
    await 때('언제 시작하나'); await 써지기(g, '물음1'); await 때('그때 무엇을 받나'); await 써지기(g, '물음2'); await 때('누가 무엇을 맡나'); await 써지기(g, '물음3'); await 때('일을 하고 나면'); await 써지기(g, '물음4'); await 때('언제 끝났다고 보나'); await 써지기(g, '물음5');
    await 때('저하고 맞춰'); await g.쉼(9500);      // 말이 끝난 뒤 8초쯤 말없이 둔다 — 학생이 먼저 적어 보는 틈
  },
  ua0103: async (g, 때) => { await 때('첫 번째, 언제'); await g.강조(자리(g, '물음1'), 'band', { 짚지않음: true }); await 때('넘기는 사람이 다음 사람에게'); await 써지기(g, '답1'); },
  ua0104: async (g, 때) => {
    await 때('두 번째는 입력이에요'); await g.강조(자리(g, '물음2'), 'band', { 짚지않음: true }); await 때('적은 교대 메모가'); await 써지기(g, '답2가'); await 때('설비가 지금 어떤지'); await 써지기(g, '답2나'); await 때('정비 요청이 들어온'); await 써지기(g, '답2다'); await 때('부품은 얼마나'); await 써지기(g, '답2라');
  },
  ua0105: async (g, 때) => { await 때('세 번째, 누가'); await g.강조(자리(g, '물음3'), 'band', { 짚지않음: true }); await 때('에이전트가 메모를'); await 써지기(g, '답3가'); await 때('그걸 넘기는 사람이'); await 써지기(g, '답3나'); await 때('받는 사람도 읽어'); await 써지기(g, '답3다'); },
  ua0106: async (g, 때) => { await 때('네 번째는 출력'); await g.강조(자리(g, '물음4'), 'band', { 짚지않음: true }); await 때('두 사람이 다 확인한'); await 써지기(g, '답4'); },
  ua0107: async (g, 때) => { await 때('다섯 번째, 어디까지'); await g.강조(자리(g, '물음5'), 'band', { 짚지않음: true }); await 때('받는 사람이 다 읽고'); await 써지기(g, '답5'); },

  // ── 2. 줄과 시작과 작업을 놓는다
  ua0201: async (g, 때, 둠) => {
    await 때('세 번째 줄을 보세요'); await g.강조(자리(g, '묶음3'), 'box', { 둘레: 6, 짚지않음: true });
    await 때('브라우저 창을 크게'); await g.층.사진끄기(); await 때('create를 누르세요'); await g.판.새그림(); 둠.s = (await g.판.도형들())[0];
    await 때('왼쪽 도구 줄에서'); await g.강조(아이콘('create.participant-expanded')); await 때('왼쪽 끝에 세로줄이'); await g.판.도구('상자'); await 때('시작 이벤트가 안에'); await g.손.p.mouse.move(500, 250); await g.쉼(300); await g.손.p.mouse.click(500, 250); await g.쉼(300); 둠.P = await g.판.상자();
    await 때('‘내 교대 인수인계’라고'); await g.판.쓰기('내 교대 인수인계'); await 때('엔터를 칩니다'); await g.판.엔터();
  },
  ua0202: async (g, 때, 둠) => {
    await 때('오른쪽 아래에 있는 빼기를'); await g.강조({ css: '[title*="oom out" i]' }); await 때('상자 오른쪽 아래 모서리에'); await g.강조({ css: '.djs-resizer-se .djs-resizer-visual' }, 'box', { 둘레: 7 }); await 때('오른쪽으로는 화면 끝'); await g.판.점('se', 720, 220);
    await 때('가로로 세 칸이'); await g.강조(옆('lane-divide-three')); await 때('누르면 레인이'); await g.판.옆누르기('세줄로'); const L = await g.판.줄들(); 둠.x0 = L[0].x;
    await 때('줄마다 왼쪽 끝을'); await 띠열기(g, L[0]); await 때('‘AI 에이전트’'); await g.판.쓰기('AI 에이전트'); await g.판.엔터(); await 때('‘넘기는 사람’'); await g.판.띠이름(L[1], '넘기는 사람'); await 때('‘받는 사람’이라고'); await g.판.띠이름(L[2], '받는 사람');
  },
  ua0203: async (g, 때) => { await g.판.빈곳(); const L = await g.판.줄들(); await 때('두 사람이 같은 인계안을'); await g.강조({ 줄들: [줄띠(L[1]), 줄띠(L[2])] }, 'box', { 둘레: -3 }); await 때('이렇게 줄을 나눠'); await g.강조({ 줄들: [L[1], L[2]] }, 'box', { 둘레: -5 }); },
  ua0204: async (g, 때, 둠) => {
    const L = await g.판.줄들(); await 때('시작 이벤트는 어느'); await g.강조(둠.s); await 때('메모를 적는 사람이'); await g.강조(줄띠(L[1]), 'box', { 둘레: -3 }); await 때('동그라미를 잡아서'); await g.판.옮겨놓기(둠.s, 둠.x0 + 80, L[1].y + L[1].h / 2);
    await 때('동그라미를 두 번'); await g.판.두번(둠.s); await g.판.이름칸(); await 때('‘교대 메모 적음’이라고'); await g.판.쓰기('교대 메모 적음'); await 때('엔터를 칩니다'); await g.판.엔터();
  },
  ua0205: async (g, 때, 둠) => { await 때('이 동그라미 안에'); await g.강조({ 이름까지: 둠.s }); },
  ua0206: async (g, 때, 둠) => {
    const L = await g.판.줄들(); await 때('옆에 나온 네모를'); await g.강조(옆('append.append-task')); await 때('누르세요'); 둠.t = await g.판.붙여(둠.s, '작업'); await 때('‘인계안 작성’이라고'); await g.판.쓰기('인계안 작성'); await 때('엔터를 칩니다'); await g.판.엔터();
    await 때('네모를 잡아서'); await g.판.옮겨놓기(둠.t, 둠.x0 + 200, L[0].y + L[0].h / 2 + 22); const r = await g.판.자리(둠.t); await 때('위에 자리를 조금'); await g.강조({ x: r.x, y: L[0].y + 8, w: r.w, h: r.y - L[0].y - 16 }, 'box', { 둘레: 0 }); await 때('네모 안에는 아무'); await g.강조(둠.t);
  },
  ua0207: async (g, 때, 둠) => {
    const L = await g.판.줄들(); await 때('네모를 하나 더'); 둠.u = await g.판.붙여(둠.t, '작업'); await 때('‘넘기는 사람 검토’라고'); await g.판.쓰기('넘기는 사람 검토'); await 때('엔터를 치세요'); await g.판.엔터(); await 때('이 네모를 잡아서'); await g.판.옮겨놓기(둠.u, 둠.x0 + 370, L[1].y + L[1].h / 2);
    await 때('사람이 직접'); await g.강조(둠.u); await 때('스패너에서'); await g.강조(옆('replace')); await g.판.스패너열기(둠.u); await 때('골라서 사람'); await 골라(g, 'User task');
  },
  ua0208: async (g, 때, 둠) => { await 때('메모를 적어 준 사람도'); await g.강조({ 이름까지: 둠.s }); await 때('이 인계안을 읽어'); await g.강조(둠.u, 'box', { 함께: true }); await 때('에이전트가 그 얘기를'); await g.강조(둠.t); await 때('인계안을 읽어 보다가'); await g.강조(둠.u); },

  // ── 3. 넘기는 사람의 답에 따라 세 갈래로 나눈다
  ua0301: async (g, 때, 둠) => {
    const 제 = '넘기는 사람이 읽어 보고 나면', 상 = ['이대로 넘겨도 되면 → 받는 사람에게', '모자란 게 있으면 → 다시 쓰기', '엉뚱한 설비로 시작했으면 → 반려해서 끝'], 자 = { x: 620, y: 800 };
    await 때('이대로 넘겨도'); await g.층.글상자(제, 상.slice(0, 1), 자); await 때('모자란 게 있으면'); await g.층.글상자(제, 상.slice(0, 2), { ...자, 새줄: 1 }); await 때('처음부터 엉뚱한'); await g.층.글상자(제, 상, { ...자, 새줄: 2 });
    await 때('넘기는 사람 검토 옆에'); await g.강조(옆('append.gateway')); await 때('마름모를 하나 붙이세요'); 둠.g = await g.판.붙여(둠.u, '마름모'); await 때('마름모를 두 번'); await g.판.두번(둠.g); await g.판.이름칸(); await 때('‘넘기나’라고'); await g.판.쓰기('넘기나'); await 때('물음표를'); await g.판.쓰기('?'); await 때('엔터를 치고'); await g.판.엔터();
    await 때('글자가 마름모 바로'); await g.강조(await g.판.글자('넘기나?')); await 때('글자만 잡아서'); await g.판.글자옮기기('넘기나?', -48, 0);
  },
  ua0302: async (g, 때, 둠) => {
    const L = await g.판.줄들(), gr = await g.판.자리(둠.g); await g.층.글상자끄기(); await 때('마름모를 누르고'); await g.판.누르고(둠.g); await 때('네모를 하나 붙여서'); 둠.v = await g.판.붙여(둠.g, '작업'); await 때('‘받는 사람 확인’이라고'); await g.판.쓰기('받는 사람 확인'); await 때('엔터를 치세요'); await g.판.엔터();
    await 때('받는 사람 줄로 내려서'); await g.판.옮겨놓기(둠.v, gr.x + 200, L[2].y + L[2].h / 2); await 때('스패너에서'); await g.판.스패너열기(둠.v); await 골라(g, 'User task');
    await 때('아래로 내려오는 화살표를'); 둠.gv = await g.판.선찾기(둠.g, 둠.v); await 선두번(g, 둠.gv, .5); await 때('‘넘긴다’라고'); await g.판.쓰기('넘긴다'); await g.판.엔터();
  },
  ua0303: async (g, 때, 둠) => {
    const L = await g.판.줄들(), a = await g.판.선가운데(둠.gv, .04), m = await g.판.선가운데(둠.gv, .45), z = await g.판.선가운데(둠.gv, .93); await 때('방금 이름을 적은'); await 길칠(g, 둠.gv, { 짚지않음: true }); await g.손.가기(a.x + 6, a.y, { 강조: true });
    await 때('넘기는 사람 줄에서'); await g.손.가기(m.x + 6, m.y, { 강조: true, ms: 1500 }); await 때('받는 사람 줄로'); await g.손.가기(z.x, z.y + 6, { 강조: true, ms: 1200 }); await 때('여기서 인계안이'); await g.강조({ x: a.x - 26, y: L[2].y - 22, w: 74, h: 48 }, 'box', { 둘레: 0 });
  },
  ua0304: async (g, 때, 둠) => {
    await 때('마름모 오른쪽이'); { const r = await g.판.자리(둠.g); await g.강조({ x: r.x + r.w + 8, y: r.y - 6, w: 170, h: r.h + 12 }, 'box', { 둘레: 0 }); } await 때('마름모를 누르고'); await g.판.누르고(둠.g); await 때('굵은 동그라미를'); 둠.e2 = await g.판.붙여(둠.g, '끝'); await 때('‘반려 종결’이라고'); await g.판.쓰기('반려 종결'); await g.판.엔터();
    await 때('이쪽으로 오는 화살표에는'); 둠.ge2 = await g.판.선찾기(둠.g, 둠.e2); await 선두번(g, 둠.ge2, .5); await 때('‘반려’라고'); await g.판.쓰기('반려'); await g.판.엔터(); await 때('여기서 이 건을'); await g.강조({ 이름까지: 둠.e2 });
  },
  ua0305: async (g, 때, 둠) => { await 때('메모를 적어서'); await g.강조({ 이름까지: 둠.s }); await 때('잘못 열었다고 반려하는'); await g.강조(둠.u, 'box', { 함께: true }); await 때('바로 끝 이벤트로'); await g.강조({ 묶음: [await g.판.선상자(둠.ge2), { 이름까지: 둠.e2 }] }, 'box', { 둘레: 8 }); },

  // ── 4. 되돌아가는 화살표를 그린다
  ua0401: async (g, 때, 둠) => { await g.판.빈곳(); await 때('넘기는 사람이 읽어 봤더니'); await g.강조({ 이름까지: 둠.g }); await 때('맨 윗줄에 있는'); await g.강조(둠.t); },
  ua0402: async (g, 때, 둠) => {
    await 때('마름모를 한 번'); await g.판.누르고(둠.g); await 때('비스듬한 화살표를'); await g.강조(옆('connect')); await 때('그다음에 왼쪽 위에'); await g.판.옆누르기('잇기'); await 때('네모를 누릅니다'); 둠.gt = await g.판.이을곳(둠.t);
    await 때('마름모에서 위로'); await g.판.쉼(400); await g.판.빈곳(); await 길칠(g, 둠.gt);      // 선을 이은 뒤 0.4초 동안은 bpmn.io가 누르기를 받지 않는다
  },
  ua0403: async (g, 때, 둠) => {
    const r = await g.판.자리(둠.t), gr = await g.판.자리(둠.g), x = (r.x + r.w + 중(gr).x) / 2 + 20, y = 중(r).y; await 때('네모 오른쪽을'); await g.강조({ x: r.x + r.w - 6, y: y - 24, w: 62, h: 48 }, 'box', { 둘레: 0 }); await 때('이리로 들어오는'); await g.층.확대({ x: r.x + r.w - 14, y: y - 28, w: 88, h: 56 }, { 배: 4, x: 1100, y: 640 });
    await 때('방금 그은 화살표에서'); await g.층.확대끄기(); await 때('가로로 길게 뻗은'); await g.강조({ x: r.x + r.w + 40, y: y - 9, w: 중(gr).x - r.x - r.w - 44, h: 18 }, 'box', { 둘레: 0, 짚지않음: true }); await 때('그 선을 인계안'); await g.판.선누르기점(x, y); await 올리기(g, 둠, x); await 때('위에서 내려와서'); await g.강조({ x: 중(r).x - 20, y: r.y - 26, w: 40, h: 32 }, 'box', { 둘레: 0 });
  },
  ua0404: async (g, 때, 둠) => {
    await 때('화살표를 두 번'); await 선두번(g, 둠.gt, .3); await 때('‘다시’라고'); await g.판.쓰기('다시'); await g.판.엔터(); await 때('옆에 나온 스패너를'); await g.강조(옆('replace')); await g.판.스패너열기(둠.gt); await 때('Default flow를'); await 골라(g, 'Default flow');
    await 때('마름모 바로 위에'); await g.판.빈곳(); const r = await g.판.자리(둠.g); await g.층.확대({ x: 중(r).x - 44, y: r.y - 34, w: 88, h: 56 }, { 배: 4, x: 1100, y: 640 }); await 때('넘기겠다는 답이'); await 길칠(g, 둠.gv); await 때('반려하겠다는 답이'); await g.강조({ 묶음: [await g.판.선상자(둠.ge2), { 이름까지: 둠.e2 }] }, 'box', { 둘레: 8 }); await 때('그 밖의 경우에는'); await 길칠(g, 둠.gt);
  },
  ua0405: async (g, 때, 둠) => { await g.층.확대끄기(); await 때('이 길로 갔다고'); await 길칠(g, 둠.gt); await 때('인계안 작성으로 돌아왔으니까'); await g.강조(둠.t); await 때('넘기는 사람 검토로 또'); await g.강조(둠.u); await 때('네모 두 개로'); await g.강조({ 줄들: [둠.t, 둠.u] }); },
  ua0406: async (g, 때, 둠) => {
    await 때('아래쪽에 있는'); await g.강조(둠.v); await 때('이 네모를 누르고'); await g.판.누르고(둠.v); await 때('마름모를 하나 붙입니다'); 둠.k = await g.판.붙여(둠.v, '마름모'); await 때('두 번 눌러서'); await g.판.두번(둠.k); await g.판.이름칸(); await 때('‘이어받나’라고'); await g.판.쓰기('이어받나'); await 때('물음표를'); await g.판.쓰기('?'); await g.판.엔터();
  },
  ua0407: async (g, 때, 둠) => {
    const 제 = '받는 사람이 읽어 보고 나면', 상 = ['이대로 이어받는다', '다시 확인해 달라고 한다'], 자 = { x: 620, y: 860 }; await 때('갈 길이 몇 갈래'); await g.강조({ 이름까지: 둠.k }); await 때('이대로 이어받거나'); await g.층.글상자(제, 상.slice(0, 1), 자); await 때('모자란 데를'); await g.층.글상자(제, 상, { ...자, 새줄: 1 });
    await 때('위에 있는 마름모에는'); await g.강조({ 묶음: [await g.판.선상자(둠.ge2), { 이름까지: 둠.e2 }] }, 'box', { 둘레: 8 }); await 때('받는 사람은 앞 사람이'); await g.강조(둠.v);
  },
  ua0408: async (g, 때, 둠) => {
    await g.층.글상자끄기(); await 때('마름모 옆에 굵은'); await g.강조(옆('append.end-event')); await 때('하나 붙이세요'); 둠.e1 = await g.판.붙여(둠.k, '끝'); await g.판.이름칸(); await 때('엔터만 치세요'); await g.판.엔터();
    await 때('동그라미로 가는'); 둠.ke1 = await g.판.선찾기(둠.k, 둠.e1); await 선두번(g, 둠.ke1, .5); await 때('‘이어받는다’라고'); await g.판.쓰기('이어받는다'); await g.판.엔터();
  },
  ua0409: async (g, 때, 둠) => {
    await 때('‘이어받나?’ 마름모를'); await g.판.누르고(둠.k); await 때('비스듬한 화살표를'); await g.판.옆누르기('잇기'); await 때('맨 윗줄의 인계안'); 둠.kt = await g.판.이을곳(둠.t); const r = await g.판.자리(둠.t), a = 중(await g.판.자리(둠.g)).x, b = 중(await g.판.자리(둠.k)).x;
    await 때('가로로 길게 뻗은'); await g.손.가기((a + b) / 2, 중(r).y); await 때('네모 위까지'); await 올리기(g, 둠, (a + b) / 2); await 때('왼쪽 끝이 겹쳐'); await g.강조({ x: 중(r).x - 8, y: r.y - 28, w: a - 중(r).x + 16, h: 20 }, 'box', { 둘레: 0 });
    await 때('오른쪽 마름모에서'); const m = await g.판.선가운데(둠.kt, .25); await g.손.가기(m.x, m.y); await 때('두 번 눌러서'); await 선두번(g, 둠.kt, .25); await 때('‘다시’라고'); await g.판.쓰기('다시'); await g.판.엔터();
  },
  ua0410: async (g, 때, 둠) => {
    await 때('스패너를 누르고'); await g.강조(옆('replace')); await g.판.스패너열기(둠.kt); await 때('Default flow를'); await 골라(g, 'Default flow'); const r = await g.판.자리(둠.k); await 때('스패너가 안 보이면'); await g.판.빈곳(); await 때('마름모 바로 위에 있는'); await g.강조({ x: 중(r).x - 8, y: r.y - 104, w: 16, h: 92 }, 'box', { 둘레: 0 });
    await 때('여기에도 빗금이'); await g.층.확대({ x: 중(r).x - 44, y: r.y - 34, w: 88, h: 56 }, { 배: 4, x: 1330, y: 170 });
  },
  ua0411: async (g, 때, 둠) => {
    await g.층.확대끄기(); await 때('적힌 데가 두 군데'); await g.강조({ 줄들: [await g.판.글자('다시', 0), await g.판.글자('다시', 1)] }, 'box', { 둘레: 6 }); await 때('넘기는 사람이 한 번'); await 길칠(g, 둠.gt); await 때('받는 사람이 또'); await 길칠(g, 둠.kt);
    await 때('두 사람 가운데'); await g.층.글상자(null, ['누가 돌려보내든, 한 건에 한 번만 다시 쓴다'], { x: 620, y: 900 }); await 때('덜 찾아본 거라면'); g.강조끄기();
  },
  ua0412: async (g, 때) => {
    const 열기 = async () => { const a = 중(await g.판.글자('다시', 0)); await g.손.p.mouse.dblclick(a.x, a.y); await g.판.이름칸(); await g.손.p.keyboard.press('End'); };      // 고친 것은 이름이 달라져, 남은 「다시」가 늘 첫째다
    await g.층.글상자끄기(); await 때('맨 위에 있는 ‘다시’를'); await 열기(); await 때('괄호를 열어서'); await g.판.쓰기('('); await 때('‘한 번만’이라고'); await g.판.쓰기('한 번만'); await 때('괄호를 닫으세요'); await g.판.쓰기(')'); await g.판.엔터(); await 때('옆에 있는 ‘다시’도'); await 열기(); await g.판.쓰기('(한 번만)'); await g.판.엔터();
    await 때('두 군데 다'); await g.강조({ 줄들: [await g.판.글자('다시(한 번만)', 0), await g.판.글자('다시(한 번만)', 1)] }, 'box', { 둘레: 6 });
  },

  // ── 5. 빠진 것을 스스로 찾는다
  ua0501: async (g, 때, 둠) => { await g.판.빈곳(); await 때('아직 읽어 보지도'); await g.강조(둠.v); },
  ua0502: async (g, 때, 둠) => {
    const 제 = '먼저 생각해 보세요', 상 = ['어느 네모에 시계를 붙일까?', '시간이 다 지나면 누구에게 알릴까?'], 자 = { x: 620, y: 860 }; await 때('어느 네모에 시계를'); g.강조끄기(); await g.층.글상자(제, 상.slice(0, 1), 자); await 때('시간이 다 지나면'); await g.층.글상자(제, 상, { ...자, 새줄: 1 }); await 때('한번 생각해 보세요'); await g.쉼(5600);      // 말이 끝난 뒤 5초쯤 말없이 둔다
  },
  ua0503: async (g, 때, 둠) => { const L = await g.판.줄들(); await g.층.글상자끄기(); await 때('받는 사람 확인에 시계를'); await g.강조(둠.v); await 때('넘기는 사람한테 알려'); await g.강조(줄띠(L[1]), 'box', { 둘레: -3 }); await 때('이어받은 다음에요'); await 길칠(g, 둠.ke1); await 때('아직 퇴근하지'); await g.강조(줄띠(L[1]), 'box', { 둘레: -3 }); await 때('인계안을 못 보고'); await g.강조(둠.v); },
  ua0504: async (g, 때) => { const L = await g.판.줄들(); g.강조끄기(); await 때('넘기는 사람한테 알리는'); await g.강조(줄띠(L[1]), 'box', { 둘레: -3 }); },
  ua0505: async (g, 때, 둠) => {
    const r = await g.판.자리(둠.v); await 때('테두리가 두 줄인'); await g.강조(아이콘('create.intermediate-event')); await 때('받는 사람 확인 네모의'); await g.판.도구('두줄동그라미'); await 때('반쯤 걸쳐'); 둠.b = await g.판.놓기('두줄동그라미', r.x + r.w * .7, r.y + r.h, true); await 때('‘30분’이라고'); await g.판.쓰기('30분'); await 때('엔터를 칩니다'); await g.판.엔터();
    await 때('옆에 나온 스패너를'); await g.강조(옆('replace')); await g.판.스패너열기(둠.b); await 때('timer라고'); await g.판.찾기칸('timer'); await 때('뒤에 non-interrupting이'); await 골라(g, 'Timer boundary event (non-interrupting)');
  },
  ua0506: async (g, 때, 둠) => {
    await 때('큰 상자 왼쪽 끝에'); { const r = await g.판.자리(둠.P); await g.강조({ x: r.x, y: r.y, w: 30, h: r.h }, 'box', { 둘레: -3 }); } await 때('띠를 한 번 누르세요'); await g.판.누르고(둠.P); await 때('작은 그림들이'); await g.강조({ 모두: '.djs-context-pad .entry' }, 'box', { 둘레: 7 }); await 때('아래로 줄을 하나'); await g.강조(옆('lane-insert-below')); await 때('이걸 누릅니다'); await g.판.옆누르기('아래줄');
    const L = await g.판.줄들(); await 때('‘시스템’이라고'); await g.판.띠이름(L[3], '시스템'); await 때('시계 밑으로 화살표가'); { const c = 중(await g.판.자리(둠.b)); await g.강조({ x: c.x - 24, y: c.y + 20, w: 48, h: 44 }, 'box', { 둘레: 0 }); } await 때('오른쪽으로 조금 옮겨'); await g.판.글자옮기기('30분', 40, -10);
  },
  ua0507: async (g, 때, 둠) => {
    const L = await g.판.줄들(); await 때('시계를 한 번'); await g.판.누르고(둠.b); await 때('옆에 나온 네모를'); 둠.n = await g.판.붙여(둠.b, '작업'); await 때('‘넘기는 사람에게 알림’이라고'); await g.판.쓰기('넘기는 사람에게 알림'); await g.판.엔터(); await 때('시스템 줄로 내려서'); await g.판.옮겨놓기(둠.n, 중(await g.판.자리(둠.k)).x, L[3].y + L[3].h / 2);
    await 때('스패너에서'); await g.판.스패너열기(둠.n); await 골라(g, 'Service task'); await 때('굵은 동그라미를'); 둠.n2 = await g.판.붙여(둠.n, '끝'); await 때('‘알림 보냄’이라고'); await g.판.쓰기('알림 보냄'); await g.판.엔터();
  },
  ua0508: async (g, 때, 둠) => { await g.판.빈곳(1300, 780); await 때('넘기는 사람 검토에도'); await g.강조(둠.u); await 때('에이전트가 언제'); await g.강조(둠.t); await 때('이걸 넘겨야'); await g.강조(둠.u); await 때('받는 사람 확인에만'); await g.강조({ 묶음: [둠.v, 둠.b, await g.판.글자('30분')] }); },

  // ── 6. 끝에 이름을 짓는다
  ua0601: async (g, 때, 둠) => { await 때('이름을 비워 둔'); await g.강조(둠.e1, 'box', { 둘레: 8 }); await 때('알려 주면 좋을까요'); await g.쉼(6200); },      // 말이 끝난 뒤 5초쯤 말없이 둔다
  ua0602: async (g, 때, 둠) => {
    const 상 = ['정비 완료 — 부품까지 다 갈아 끼운 줄 안다', '인수인계 완료 — 넘겨주기만 했는지, 다음 사람이 받았는지 모른다'], 자 = { x: 560, y: 880 }; await 때('‘정비 완료’라고'); await g.층.글상자(null, 상.slice(0, 1), 자); await 때('‘인수인계 완료’라고'); await g.층.글상자(null, 상, { ...자, 새줄: 1 }); await 때('저는 다음 사람이'); await g.강조(둠.e1, 'box', { 둘레: 8 });
  },
  ua0603: async (g, 때, 둠) => { await g.층.글상자끄기(); await 때('굵은 동그라미를'); await g.판.두번(둠.e1); await g.판.이름칸(); await 때('‘이어받음’이라고'); await g.판.쓰기('이어받음'); await g.판.엔터(); await 때('이제 다음 근무자도'); await g.강조({ 이름까지: 둠.e1 }); await 때('정기 정비 그림 끝에'); await g.층.글상자('그림의 끝에 적은 말', ['정기 정비 — 정비팀에 넘김', '교대 인수인계 — 이어받음'], { x: 620, y: 860 }); 둠.받기단추 = await g.상자({ css: '[title="Download as BPMN 2.0 file"]' }); },      // 받기 단추의 자리는 7절이 이 화면의 그림 위에서 짚는다

  // ── 7. 네 번 움직여 보고 저장한다
  ua0701: async (g, 때, 둠) => {
    await 때('내려받기 화살표를'); await g.강조(둠.받기단추, 'box', { 둘레: 7 }); await 때('새로 받은 파일'); await g.층.사진('폴더_diagram', { 녹임: 200 }); await g.강조(자리(g, '폴더줄')); await 때('바꿔 주세요'); await g.층.사진('폴더_교대인수인계'); await g.강조(자리(g, '폴더줄')); await 때('교대하고 인수인계는'); await g.강조(자리(g, '폴더이름'));
    await 때('토큰을 움직이는 페이지를'); await g.층.사진('나란히_앞', { 녹임: 200 }); await 때('교대인수인계 파일을'); { const r = 자리표(g).나란히줄, b = g.층.배; await g.손.가기((r[0] + 90) / b, (r[1] + 20) / b); await g.쉼(250); await g.손.가기(480 / b, 620 / b, { ms: 1000 }); } await g.토큰.놓기(g.파일(파일)); await g.층.사진('나란히_뒤');
    await 때('Token Simulation을 켭니다'); await g.층.사진끄기(); await g.토큰.켜고끄기(); for (const [k, 글] of [['s', '교대 메모 적음'], ['t', '인계안 작성'], ['u', '넘기는 사람 검토'], ['g', '넘기나?'], ['v', '받는 사람 확인'], ['k', '이어받나?'], ['e1', '이어받음'], ['e2', '반려 종결'], ['n', '넘기는 사람에게 알림'], ['n2', '알림 보냄']]) 둠[k] = await g.토큰.찾기(글); 둠.b = await g.토큰.시계('받는 사람 확인');
    await 때('두 군데죠'); await g.강조({ 줄들: [둠.u, 둠.v] }, 'box', { 짚지않음: true }); await 때('‘넘기는 사람 검토’ 네모에'); await g.토큰.단추(둠.u, 'Add pause point'); await 때('‘받는 사람 확인’에도'); await g.토큰.단추(둠.v, 'Add pause point');
  },
  ua0702: async (g, 때, 둠) => {
    await 때('첫 번째 마름모에'); await g.강조(토큰단추(둠.g, 'Set Sequence Flow')); await 때('‘넘긴다’라고 적힌'); await g.토큰.길(둠.g, 둠.v); await 토큰길칠(g, 둠.g, 둠.v); await 때('두 번째 마름모에서는'); await g.강조(토큰단추(둠.k, 'Set Sequence Flow')); await 때('‘이어받는다’라고 적힌'); await g.토큰.길(둠.k, 둠.e1); await 토큰길칠(g, 둠.k, 둠.e1);
    await 때('시작 이벤트에서 재생을'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('넘기는 사람 검토에 와서'); await g.강조(둠.u); await 때('여기서 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.v); await 때('이 네모에서도'); await g.강조(토큰단추(둠.v, 'Trigger Event')); await 때('왼쪽 위에 있는'); await g.토큰.단추(둠.v, 'Trigger Event'); g.강조끄기(); const 끝 = await 끝본(g, 둠.e1); await 때('Finished가 떴네요'); await g.강조(끝);
  },
  ua0703: async (g, 때, 둠) => {
    await g.층.사진끄기(); await 때('시작 이벤트에서 다시'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('재생을 누르세요'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.v); await 때('두 번째 마름모의 단추를'); await g.강조(토큰단추(둠.k, 'Set Sequence Flow')); await g.토큰.길(둠.k, 둠.t); await 때('빗금이 있는 위쪽'); await 토큰길칠(g, 둠.k, 둠.t);
    await 때('받는 사람 확인에서 재생을'); await g.토큰.단추(둠.v, 'Trigger Event'); await 때('인계안 작성으로 갔네요'); await g.강조(둠.t);
  },
  ua0704: async (g, 때, 둠) => {
    await g.토큰.멈춤(둠.u); await 때('넘기는 사람 검토에 와'); await g.강조(둠.u); await 때('여기서 재생을'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.v); await 때('‘이어받는다’ 쪽으로'); await g.토큰.길(둠.k, 둠.e1); await 토큰길칠(g, 둠.k, 둠.e1); await 때('받는 사람 확인에서 재생을'); await g.토큰.단추(둠.v, 'Trigger Event');
    const 끝 = await 끝본(g, 둠.e1); await 때('‘이어받음’까지 갔네요'); await g.강조(끝); await 때('방금 길을 바꿔'); await 토큰길칠(g, 둠.k, 둠.t);
  },
  ua0705: async (g, 때, 둠) => {
    await g.층.사진끄기(); await 때('첫 번째 마름모의 단추를'); await g.강조(토큰단추(둠.g, 'Set Sequence Flow')); await 때('‘반려’라고 적힌'); await g.토큰.길(둠.g, 둠.e2); await 토큰길칠(g, 둠.g, 둠.e2); await 때('시작 이벤트에서 출발하고'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('재생을 누릅니다'); await g.토큰.단추(둠.u, 'Trigger Event');
    const 끝 = await 끝본(g, 둠.e2); await 때('바로 ‘반려 종결’에서'); await g.강조(끝);
  },
  ua0706: async (g, 때, 둠) => {
    await g.층.사진끄기(); await 때('‘넘긴다’ 쪽으로'); await g.토큰.길(둠.g, 둠.v); await 토큰길칠(g, 둠.g, 둠.v); await 때('시작 이벤트에서 출발하고'); await g.토큰.단추(둠.s, 'Trigger Event'); await g.토큰.멈춤(둠.u); await 때('재생을 누릅니다'); await g.토큰.단추(둠.u, 'Trigger Event'); await g.토큰.멈춤(둠.v); await 때('받는 사람 확인에 와서'); await g.강조(둠.v);
    await 때('네모에 있는 재생 단추'); await g.강조(토큰단추(둠.v, 'Trigger Event')); await 때('시계 바로 왼쪽 위에'); await g.강조(토큰단추(둠.b, 'Trigger Event')); await 때('재생 단추를 누르세요'); await g.토큰.단추(둠.b, 'Trigger Event', { 올림: false }); await 때('알림을 보내러'); await g.강조(둠.n); await 때('와 있던 토큰은요'); await g.강조(토큰수(둠.v), 'box', { 둘레: 7 });
    await 때('네모에서 재생을 누르면'); await g.토큰.단추(둠.v, 'Trigger Event'); const 끝 = await 끝본(g, 둠.e1); await 때('‘이어받음’까지 갑니다'); await g.강조(끝);
  },

  // ── 8. 그림은 됐고, 이제 에이전트가 필요하다
  ua0801: async (g, 때, 둠) => { await g.층.사진끄기(); await 때('맨 윗줄에 있는'); await g.강조(둠.t); },
  ua0802: async (g, 때) => { await 때('이론에 나온 메모 세 줄이'); await g.층.글상자('교대 메모', ['2호기 정비 날 잡혔다고 들음.', 'A공급사에 시킨 씰 키트 일곱 개 다 들어왔다고 들음.', '2호기 앞에 쌓아 둔 상자는 치워 놨다고 들음.'], { x: 560, y: 830 }); },
};
