// 06-2 구간 04g(둘째 페이지 — PAGE=1): F5(말 앞) → 클래스 상자 · 화살표 → 「문장으로 읽기」 두 줄. Codex 부탁 없음.
// 시작: 둘째 페이지에 속성과 자료형 화면(04e 끝). 끝: 관계와 카디널리티 화면. 카드 머리(PICK.relCards)는 Codex가 적은 읽는 말에 따라 달라진다 — relations.csv를 보고 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('04g', {ring: 'm3', items: ['todo'], from: 'properties', f5: 'relations'}, async (c, ctx) => {
 const read = k => W.card(c, ctx, W.PICK.relCards[k], {li: '문장으로 읽기'});
 await ctx.say('wo0465', async () => {
  for (const [i, k] of ['설비', '구성 요소', '센서', '물리량', '부품'].entries()) await c.emph(W.node(k), {shape: 'box', keep: i > 0, point: i === 0});
  await atPhrase(ctx, '화살표가 관계입니다'); await c.emph(W.edgeText('설비', '구성 요소'), {shape: 'box'});
  await atPhrase(ctx, 'HYD-01에 오일 쿨러가 있다'); const a = await W.pageTo(c, ctx, () => read(0), 130, 980); await c.emph({box: a.box}, {shape: 'band'});
  await atPhrase(ctx, '오일 쿨러에 유온 센서가'); const b = await W.pageTo(c, ctx, () => read(1), 130, 980); await c.emph({box: b.box}, {shape: 'band'});
  await atPhrase(ctx, '화살표를 거꾸로 그었다면'); await c.clearEmph();
 }, {at: '상자가 클래스고'});
 // 녹화에서 더한 큐: ⑦ 답이 구성 요소 → 부품을 1:N으로 적었다(정한 것은 N:M — 그대로면 7장 parts가 「확인 필요」로 멈춘다). 그 카드의 카디널리티 줄을 짚고, 다음 구간 04h가 그 부분만 다시 부탁한다
 await ctx.say('wo0486', async () => {
  const k = await W.pageTo(c, ctx, () => W.card(c, ctx, {from: '구성 요소', to: '부품'}, {li: '카디널리티'}), 130, 900); await c.emph({box: k.box}, {shape: 'band'});
  await atPhrase(ctx, '표를 처음부터 다시'); await c.clearEmph();
 }, {at: '구성 요소에서 부품으로 가는'});
});
