// 06-2 구간 05c(첫 페이지): ⑩ 답 보기 — 세 길 표 → 빈 일련번호 35줄 → 남은 두 길의 1번 답 → 추천. Codex 부탁 없음(다음 05d가 ⑪을 보낸다).
// 시작: 05b 끝(⑩ 답이 선 화면). 답을 짚는 글은 FIND(a10*) — 숫자(35)와 추천이 대본과 다르면 말을 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('05c', {ring: 'm3', check: (c, ctx) => W.cx(c, ctx, 'a10Table')}, async (c, ctx) => {
 await ctx.say('wo0553', async () => {
  await W.cxMark(c, ctx, 'a10Table', 'box', {frac: 0.12});
  await atPhrase(ctx, '일련번호 칸이 빈 서른다섯 줄은'); await W.cxMark(c, ctx, 'a10Count', 'underline', {scroll: false, keep: true});   // 표 테두리를 둔 채
  await atPhrase(ctx, '속성으로 두는 길에서는'); await W.cxMark(c, ctx, 'a10Attr', 'band', {scroll: false});
  await atPhrase(ctx, '실물을 따로 두는 길에서는'); await W.cxMark(c, ctx, 'a10Unit', 'band', {scroll: false, keep: true});   // 두 길을 견주므로 앞 줄 띠를 둔 채(영상 V-11)
 }, {at: '답이 왔네요'});
 await ctx.say('wo0554', () => W.cxMark(c, ctx, 'a10Rec', 'band'), {at: 'Codex도 실물 쪽을'});
});
