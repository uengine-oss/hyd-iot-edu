// 06-2 구간 03f(둘째 페이지 — PAGE=1): F5(말 앞) → 센서 41 · 41 → 구성 요소 41 · 40 → 맨 위 「겹친 곳 1」 → 겹친 곳 카드의 13 · 14행 → 왜 멈춰 세우는지. Codex 부탁 없음.
// 시작: 둘째 페이지에 기대 답 화면(02f 끝). 끝: 클래스와 식별자 화면. 카드 숫자가 대본(41 · 40)과 다르면 대본 「Codex 답에 맞출 큐」대로 말을 맞춘다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('03f', {ring: 'm3', from: 'expected', f5: 'classes'}, async (c, ctx) => {
 await ctx.say('wo0359', async () => {
  const b = await W.pageTo(c, ctx, () => W.card(c, ctx, '센서', 'badge')); await c.emph({box: b.box}, {shape: 'underline'});
  await atPhrase(ctx, '구성 요소는 마흔한 줄에'); const k = await W.pageTo(c, ctx, () => W.card(c, ctx, '구성 요소', 'badge')); await c.emph({box: k.box}, {shape: 'underline'});
  await atPhrase(ctx, '맨 위에도 식별자가 겹치는'); await W.pageTo(c, ctx, () => c.serial(() => ctx.p.evaluate(() => { const r = document.querySelector('.verdict').getBoundingClientRect(); return {x: r.x, y: r.y + 140}; }))); await W.top(c);
  await atPhrase(ctx, '아래 카드를 보니'); const h = await W.pageTo(c, ctx, () => W.card(c, ctx, W.PICK.clash, {li: '겹친 원자료 행'})); await c.emph({box: h.box}, {shape: 'band'});
 }, {at: '센서는 마흔한 줄에'});
 await W.say(ctx, 'wo0360');
});
