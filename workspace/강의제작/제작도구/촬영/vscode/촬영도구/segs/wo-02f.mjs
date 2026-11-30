// 06-2 구간 02f(둘째 페이지 — PAGE=1): F5(말 앞) → 맨 위 「기대 답 N줄을 정했습니다」 → 질문 1 · 3 카드. Codex 부탁 없음.
// 시작: 둘째 페이지에 06-1 끝의 결과 화면(제목은 보지 않는다) — 앞 take는 주지 않거나 앞 결과 화면 take를 준다. 끝: 기대 답 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02f', {ring: 'm1', from: null, f5: 'expected'}, async (c, ctx) => {
 await ctx.say('wo0260', async () => {
  await W.verdictIs(c, ctx, 'v-info');
  await atPhrase(ctx, '기대 답을 정했다고만'); await W.top(c);
  await atPhrase(ctx, '아래 카드에는 질문마다'); const k = await W.pageTo(c, ctx, () => W.card(c, ctx, '질문 1', 'ch')); await c.emph({box: k.box}, {shape: 'box'}); await c.emph({box: (await W.card(c, ctx, '질문 3', 'ch')).box}, {shape: 'box', keep: true, point: false});
  await atPhrase(ctx, '두 번째 질문 카드는'); await c.emph({box: (await W.card(c, ctx, '질문 1', 'ch')).box}, {shape: 'underline'}); await c.emph({box: (await W.card(c, ctx, '질문 3', 'ch')).box}, {shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '다만 이 명령은'); await c.clearEmph();
 }, {at: '이 명령은 근거로 적힌'});
});
