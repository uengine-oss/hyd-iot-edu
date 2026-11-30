// 06-2 구간 07b(둘째 페이지 — PAGE=1): F5(말 앞) → 「35 → 11」 → 그림의 씰 키트 줄(PS-4510 · HYD-03) → 부품에 잇지 않은 구성 요소 다섯 줄. Codex 부탁 없음.
// 시작: 둘째 페이지에 물리량과 센서 화면(06h 끝). 끝: 부품과 모델 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('07b', {ring: 'm3', from: 'quantities', f5: 'parts'}, async (c, ctx) => {
 await ctx.say('wo0752', async () => {
  await W.top(c);
  await atPhrase(ctx, '그림을 보면 왼쪽 다른 표기 칸에'); const r = await W.pageTo(c, ctx, () => W.gatherRow(c, ctx, 'P-PMP-SEAL')); await c.emph({rects: r.rects}, {shape: 'box'});
  await atPhrase(ctx, 'PS-4510이라고 적혀 있던'); const k = await W.gatherRow(c, ctx, 'P-PMP-SEAL', {chip: 'PS-4510'}); await c.emph({rects: k.rects}, {shape: 'underline'});
 }, {at: '교체부품 칸 서른다섯 개가'});
 await ctx.say('wo0753', async () => { const t = await W.pageTo(c, ctx, () => W.tableRows(c, ctx, '교체부품 칸이 빈 구성 요소'), 130, 700); await c.emph({rects: t.rects}, {shape: 'band'}); }, {at: '조금 내려가면'});
});
