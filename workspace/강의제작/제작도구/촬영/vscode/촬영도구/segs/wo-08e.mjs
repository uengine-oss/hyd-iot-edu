// 06-2 구간 08e(둘째 페이지 — PAGE=1): F5(말 앞) → 「기대 답과 같음」 → 대조 표의 HYD-04 수냉 열교환기 줄 · HYD-02 펌프 줄 · PS-4510 줄 · 없는 품번 줄 → HYD-01 주 펌프 실물 줄. Codex 부탁 없음.
// 시작: 둘째 페이지에 넣기 전 검증 화면(08b 끝). 끝: 질문별 대조 화면. 같음이 아니면 말하지 않고 멈춘다 — 다른 줄을 꾸미지 않고 그 장면을 새 큐로 정한다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('08e', {ring: 'm5', from: 'check', f5: 'query'}, async (c, ctx) => {
 const rows = async (...keys) => { await W.pageTo(c, ctx, () => W.cmpPrefixRows(c, ctx, keys, true), 130, 900); await c.emph({rects: (await W.cmpPrefixRows(c, ctx, keys)).rects}, {shape: 'band'}); };
 await ctx.say('wo0857', async () => {
  await W.verdictIs(c, ctx, 'v-ok'); await W.top(c);
  await atPhrase(ctx, '새로 넣은 HYD-04도'); await rows('1', 'HYD-04', '수냉 열교환기');
  await atPhrase(ctx, 'HYD-02 펌프 줄에는'); await rows('1', 'HYD-02', W.PICK.pumpItem);
  await atPhrase(ctx, 'PS-4510으로 물은 줄에는'); await rows('3', 'PS-4510');
  await atPhrase(ctx, '없는 품번으로 물은 줄에는'); await rows('3', 'P-PMP-SEAL-X');
  await atPhrase(ctx, '처음 세운 질문대로'); await rows('1', 'HYD-01', W.PICK.pumpItem);
 }, {at: '모든 줄이 기대 답과 같다고'});
});
