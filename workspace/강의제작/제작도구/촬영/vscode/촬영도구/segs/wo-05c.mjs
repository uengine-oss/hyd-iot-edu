// 06-2 구간 05c(첫 페이지): ⑧ 답 보기 — 35줄 · 두 길의 1번 답 · 추천. Codex 부탁 없음.
// 시작: 05b 끝(⑧ 답이 선 화면). 답을 짚는 글은 FIND(a8*) — 숫자(35)와 추천이 대본과 다르면 말을 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('05c', {ring: 'm3', check: (c, ctx) => W.cx(c, ctx, 'a8Attr')}, async (c, ctx) => {
 await ctx.say('wo0553', async () => {
  await W.cxMark(c, ctx, 'a8Count', 'underline');
  await atPhrase(ctx, '속성으로 두는 길에서는'); await W.cxMark(c, ctx, 'a8Attr', 'band');
  await atPhrase(ctx, '실물을 따로 두는 길에서는'); await W.cxMark(c, ctx, 'a8Unit', 'band');
 }, {at: '일련번호 칸이 빈 서른다섯 줄은'});
 await ctx.say('wo0554', () => W.cxMark(c, ctx, 'a8Rec', 'underline'), {at: 'Codex도 실물 쪽을'});
});
