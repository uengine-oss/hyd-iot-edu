// 06-2 구간 04g(둘째 페이지 — PAGE=1): F5(말 앞) → 클래스 상자 · 화살표 → 「문장으로 읽기」 두 줄. Codex 부탁 없음.
// 시작: 둘째 페이지에 속성과 자료형 화면(04e 끝). 끝: 관계와 카디널리티 화면. 카드 머리(PICK.relCards)는 시작 · 종료 클래스로 찾는다. wo0465의 「문장으로 읽기」 구절은 녹화한 ⑨ 뒤 relations.csv의 읽는 말대로 말을 고친 뒤 여기도 고친다(녹화 답을 보고 산다). (2026-12-01: 다시 부탁 큐 wo0486과 04h 구간은 뺐다)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('04g', {ring: 'm3', items: ['todo'], from: 'properties', f5: 'relations'}, async (c, ctx) => {
 const read = k => W.card(c, ctx, W.PICK.relCards[k], {li: '문장으로 읽기'});
 await ctx.say('wo0465', async () => {
  for (const [i, k] of ['설비', '구성 요소', '센서', '물리량', '부품'].entries()) await c.emph(W.node(k), {shape: 'box', keep: i > 0, point: i === 0});
  await atPhrase(ctx, '화살표가 관계입니다'); await c.emph(W.edgeText('설비', '구성 요소'), {shape: 'box'});
  await atPhrase(ctx, 'HYD-01이 오일 쿨러를 가진다'); const a = await W.pageTo(c, ctx, () => read(0), 130, 980); await c.emph({box: a.box}, {shape: 'band'});
  await atPhrase(ctx, '오일 쿨러에 유온 센서가'); const b = await W.pageTo(c, ctx, () => read(1), 130, 980); await c.emph({box: b.box}, {shape: 'band'});
  await atPhrase(ctx, '화살표를 거꾸로 그었다면'); await c.clearEmph();
 }, {at: '상자가 클래스고'});
});
