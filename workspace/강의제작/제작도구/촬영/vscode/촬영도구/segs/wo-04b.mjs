// 06-2 구간 04b(첫 페이지 — Codex 요청 ⑦, 리허설은 WO_NOSEND=1): ⑥ 답의 속성 표 한마디 → Codex 입력칸 → 부탁 ⑦(관계 표에서 정할 것)을 쓰면서 말하고 보냄 → 기다리는 동안(늘) ⑥ 답으로 속성 고르기(편집기 위 글상자 「속성 — 받은 답」) → ⑦ 답이 설 때까지.
// 시작: 04a 끝(⑥ 답이 선 화면). 끝: ⑦ 답이 다 선 화면. 답 보기와 다음 부탁을 한 구간에 둔다(답 보기가 Codex 칸 안에서 끝난다 — 고침 목록 5절).
// Codex가 ⑦을 쓰는 동안 칸은 저절로 굴러가므로 ⑥ 답은 글상자로 보인다(쓰는 동안 칸 안 글을 짚으면 띠가 엉뚱한 줄에 남았다 — 11-30 녹화). 글상자 글(NOTE.prop)과 wo0456의 말은 녹화한 ⑥ 답대로 고친다(wo0456은 녹화 밖 시험에서 단위가 「센서 · 단위」 줄로 오지 않은 때가 있어 녹화 답을 보고 산다).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('04b', {ring: 'm3', items: ['todo'], check: (c, ctx) => W.RESUME == null ? W.cx(c, ctx, 'a6Props') : null}, async (c, ctx) => {
 let since = W.RESUME;
 if (since == null) {
  await ctx.say('wo0452', async () => {
   await W.cxMark(c, ctx, 'a6Props', 'box', {frac: 0.15});
   await atPhrase(ctx, '바로 물어 두고'); await W.click(c, ctx);
  }, {at: '속성 표 답이 왔네요'});
  since = await W.along(c, ctx, 'wo0469');
 }
 return W.waitFor(c, ctx, since, [
  ['wo0456', async () => {
   await W.note(c, 'prop');
   await atPhrase(ctx, '걸리는 줄이 없다고'); await c.emph({note: 1}, {shape: 'underline', phrase: '걸리는 줄 0'});
   await atPhrase(ctx, '서른 줄이'); await c.emph({note: 2}, {shape: 'underline', phrase: '걸리는 줄 30'});
  }, '속성 표 답을 보면'],
  ['wo0457', async () => {
   await c.emph({note: 3}, {shape: 'band'});
   await atPhrase(ctx, '이름과 번호는 글자로'); await c.emph({note: 4}, {shape: 'band'});
   await W.speechEnd(ctx); await c.note(null);   // 말 끝에서 글상자 걷음
  }, '크기를 견줄 값은 수로'],
 ]);
});
