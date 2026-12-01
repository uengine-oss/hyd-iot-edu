// 06-2 구간 06j(둘째 페이지 — PAGE=1): F5(말 앞) → 「41 → 11」 → 유온 묶음 · 탱크 유온 묶음 → 혼자인 센서 카드(HYD-04:FS2) → 단위를 바꾼 센서 카드(HYD-03:PS1, 18.2 → 182) → 막혔을 때 이야기(강조 걷음). Codex 부탁 없음.
// 시작: 둘째 페이지에 구성 요소 이름과 실물 화면(06g 끝). 끝: 물리량과 센서 화면. 묶음 수가 대본(11 · 15)과 다르면 말을 맞춘다. (옛 06h)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('06j', {ring: 'm3', from: 'names', f5: 'quantities'}, async (c, ctx) => {
 await ctx.say('wo0661', async () => {
  await W.top(c);
  await atPhrase(ctx, '유온 묶음에는 네 대의 TS1이'); const u = await W.pageTo(c, ctx, () => W.gatherRow(c, ctx, '유온', 'left')); await c.emph({rects: u.rects}, {shape: 'box'});
  await atPhrase(ctx, '탱크 유온 묶음에는 TS3들과'); const t = await W.pageTo(c, ctx, () => W.gatherRow(c, ctx, '탱크 유온', {chip: 'HYD-07:TI-1'})); await c.emph({rects: t.rects}, {shape: 'box'});
  await atPhrase(ctx, '아래 카드에는 혼자 남은'); const h = await W.pageTo(c, ctx, () => W.card(c, ctx, 'HYD-04:FS2', 'card'), 130, 760); await c.emph({box: h.box}, {shape: 'box'}); await c.emph({box: (await W.card(c, ctx, 'HYD-04:FS2', 'head')).box}, {shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '그 아래 카드에서는 HYD-03의'); const k = await W.pageTo(c, ctx, () => W.card(c, ctx, 'HYD-03:PS1', 'card'), 130, 760); await c.emph({box: k.box}, {shape: 'box'});
  await atPhrase(ctx, '18.2가 182가 됐죠'); await c.emph({box: (await W.card(c, ctx, 'HYD-03:PS1', {li: '원래 정상값'})).box}, {shape: 'underline'}); await c.emph({box: (await W.card(c, ctx, 'HYD-03:PS1', {li: '바꾼 정상값'})).box}, {shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '여러분 화면에서 묶음 수가'); await c.clearEmph();
 }, {at: '센서 마흔한 개가'});
});
