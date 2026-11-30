// 06-2 구간 02c(첫 페이지): ① 답 보기 — 표 셋 · 2번의 「정할 곳」 · 1번 펌프 줄 · 3번 씰 키트 줄을 원자료(components.csv 23행 · part_aliases.csv 2행)와 맞춰 본다. Codex 부탁 없음.
// 시작: 02b 끝(① 답이 선 화면). 답을 짚는 글은 wo-common.mjs FIND(a1*) — 녹화한 답에 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02c', {ring: 'm1', note: 'cq', check: (c, ctx) => W.cx(c, ctx, 'a1T1')}, async (c, ctx) => {
 await ctx.say('wo0254', async () => {
  await W.cxMark(c, ctx, 'a1T1', 'band');
  await atPhrase(ctx, '두 번째 질문은'); await W.cxMark(c, ctx, 'a1T2', 'band');
  await atPhrase(ctx, '정할 문제라고'); await W.cxMark(c, ctx, 'a1Q2Note', 'underline');
  await atPhrase(ctx, '펌프는 번호를'); await W.cxMark(c, ctx, 'a1Pump', 'underline');
  await atPhrase(ctx, '세 번째 질문에서는'); await W.cxMark(c, ctx, 'a1T3', 'band');
  await atPhrase(ctx, '세 대 가운데'); await W.cxRight(c, ctx, 'a1SealEv', 'a1Seal'); await W.cxMark(c, ctx, 'a1Seal', 'band');   // 근거 칸이 답 칸 오른쪽 밖이면 옆으로 굴려 보인다 — 표가 답 칸보다 넓어 「HYD-03 · 23행」이 화면에 없었다(리허설 rh30-wo02c)
  await atPhrase(ctx, '근거가 구성 요소 표 23행'); await W.open(c, ctx, 'data/components.csv'); await W.mark(c, ctx, 23);
  await atPhrase(ctx, 'PS-4510이라는 낯선 번호'); await W.mark(c, ctx, 23, {cell: 3, shape: 'underline'});
  await atPhrase(ctx, '품번 표예요'); await W.open(c, ctx, 'data/part_aliases.csv');
  await atPhrase(ctx, '2행을 보니'); await W.mark(c, ctx, 2);
  await atPhrase(ctx, '여러분이 받은 답은'); await W.cxLeft(c, ctx, 'a1Seal'); await c.clearEmph();
 }, {at: '줄 끝마다 파일 이름과'});
});
