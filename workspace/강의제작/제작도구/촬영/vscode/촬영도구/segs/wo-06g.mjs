// 06-2 구간 06g(둘째 페이지 — PAGE=1): Codex가 일하는 동안. F5(말 앞) → 「자리 5 · 실물 6」 → 그림의 HYD-02 펌프 자리와 실물 둘 → 자리 이름 「주 펌프 (A)」. Codex 부탁 없음.
// 시작: 둘째 페이지에 관계와 카디널리티 화면(04g 끝). 끝: 구성 요소 이름과 실물 화면 — 다음은 06h(첫 페이지). (옛 06e)
// Codex가 그 사이 제 명령으로 결과 파일을 덮어썼으면 F5가 06f의 names 결과로 되돌려 읽는다(take 폴더 결과화면_되돌림.json).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('06g', {ring: 'm3', from: 'relations', f5: 'names'}, async (c, ctx) => {
 const P = W.PICK, nodeAt = id => c.serial(() => ctx.p.evaluate(id => { const e = document.querySelector('g.n[data-id="' + CSS.escape(id) + '"]'); if (!e) return {error: '그림에 노드 없음: ' + id}; const b = e.getBoundingClientRect(); return {x: b.x + b.width / 2, y: b.y + b.height / 2}; }, id)).then(r => { if (r.error) throw Error(ctx.cueId + ': ' + r.error + ' — PICK.seat02를 본다 (segs/wo-06e.mjs)'); return r; });
 await W.always(c, ctx, 'wo0560', async () => {
  await W.top(c);
  await atPhrase(ctx, '그림을 보면 HYD-02의 펌프 자리에'); await W.pageTo(c, ctx, () => nodeAt(P.seat02 + '|KP-1902-551'));
  await c.emph(W.node(P.seat02), {shape: 'box'}); await c.emph(W.node(P.seat02 + '|KP-2603-114'), {shape: 'box', keep: true, point: false}); await c.emph(W.node(P.seat02 + '|KP-1902-551'), {shape: 'box', keep: true, point: false});
  await atPhrase(ctx, '주 펌프 (A)로 나왔는데'); await c.emph({sel: 'g.n[data-id="' + P.seat02 + '"] text.t'}, {shape: 'underline'});
 }, '구성 요소 자리 다섯 곳에');
});
