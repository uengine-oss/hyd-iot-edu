// 06-2 구간 04b(첫 페이지): ⑤ 답의 속성 표 보기 — 단위 줄(걸리는 줄 0) · 한계 줄(30) · 자료형 칸. Codex 부탁 없음.
// 시작: 04a 끝(⑤ 답이 선 화면). 답을 짚는 글은 FIND(a5*) — 걸리는 줄 수가 대본(0 · 30)과 다르면 말을 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('04b', {ring: 'm3', items: ['todo'], check: (c, ctx) => W.cx(c, ctx, 'a5Props')}, async (c, ctx) => {
 await ctx.say('wo0456', async () => {
  await W.cxMark(c, ctx, 'a5Props', 'box');
  await atPhrase(ctx, '센서의 단위는 필수로'); await W.cxMark(c, ctx, 'a5Unit', 'underline');
  await atPhrase(ctx, '한계는 필수로 두면'); await W.cxMark(c, ctx, 'a5Limit', 'underline');
 }, {at: '속성 쪽부터 보면'});
 await ctx.say('wo0457', () => W.cxMark(c, ctx, 'a5Types', 'band'), {at: '자료형도 크기를 견줄 값은'});
});
