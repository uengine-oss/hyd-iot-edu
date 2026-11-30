// 06-2 구간 03c(첫 페이지): ③ 답 보기 — 낱말 표(클래스 · 속성 · 관계 · 근거 칸 · 물리량 줄) → 물리량 두 갈래 → 식별자 추천 줄. Codex 부탁 없음.
// 시작: 03b 끝(③ 답이 선 화면). 답을 짚는 글은 FIND(a3*) — 녹화한 답에 맞춘다. 추천이 설비 코드를 쓰지 않았으면 대본 wo0356 조작 칸대로 말을 더한다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('03c', {ring: 'm3', check: (c, ctx) => W.cx(c, ctx, 'a3Table')}, async (c, ctx) => {
 await ctx.say('wo0354', async () => {
  await W.cxMark(c, ctx, 'a3Table', 'box');
  await atPhrase(ctx, '설비와 구성 요소, 센서, 부품은'); await W.cxRows(c, ctx, 'a3Class');
  await atPhrase(ctx, '단위와 정상값, 한계는'); await W.cxRows(c, ctx, 'a3Prop');
  await atPhrase(ctx, '붙어 있다, 잰다, 쓴다 같은'); await W.cxRows(c, ctx, 'a3Rel');
  await atPhrase(ctx, '줄마다 원자료의 어느 칸인지도'); await W.cxRight(c, ctx, 'a3Ev', 'a3Qty'); await W.cxMark(c, ctx, 'a3Ev', 'underline');   // 원자료 칸이 답 칸 오른쪽 밖이면 옆으로 굴려 보인다(리허설 rh30-wo03c)
  await atPhrase(ctx, '물리량만 아직'); await W.cxLeft(c, ctx, 'a3Qty'); await W.cxMark(c, ctx, 'a3Qty', 'underline');
 }, {at: '낱말 표를 보면'});
 await ctx.say('wo0355', async () => {
  await W.cxMark(c, ctx, 'a3QtyBlock', 'box');
  await atPhrase(ctx, '재는것 칸의 글자가'); await W.cxMark(c, ctx, 'a3QtyAttr', 'underline');
  await atPhrase(ctx, '물리량을 대상 하나로 따로'); await W.cxMark(c, ctx, 'a3QtyClass', 'underline');
 }, {at: '물리량을 속성으로만 두면'});
 await ctx.say('wo0356', async () => {
  await W.cxMark(c, ctx, 'a3IdSensor', 'band');
  await atPhrase(ctx, '구성 요소도 같은 까닭으로'); await W.cxMark(c, ctx, 'a3IdComp', 'band');
  await atPhrase(ctx, '부품은 사내 품번 하나로'); await W.cxMark(c, ctx, 'a3IdPart', 'band');
 }, {at: '센서는 설비 코드 뒤에 태그를'});
});
