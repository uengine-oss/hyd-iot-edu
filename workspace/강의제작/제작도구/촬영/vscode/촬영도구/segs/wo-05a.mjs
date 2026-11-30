// 06-2 구간 05a(첫 페이지): 「뒤에서」 표시를 걷고 겹친 13 · 14행으로 돌아감 → 두 길 → Codex 입력칸. Codex 부탁 없음(다음 05b가 ⑧을 보낸다).
// 시작: 04f 끝 화면(04g는 둘째 페이지). 끝: components.csv 13 · 14행이 보이는 화면, 입력 초점 Codex.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('05a', {ring: 'm3', items: ['todo']}, async (c, ctx, G) => {
 await ctx.say('wo0484', () => W.guideErase(G, 'todo'), {at: '그 한 곳으로 돌아가죠'});
 await ctx.say('wo0551', async () => {
  await W.open(c, ctx, 'data/components.csv'); await W.markAll(c, ctx, [13, 14]);
  await atPhrase(ctx, '받아 보겠습니다'); await W.click(c, ctx);
 }, {at: '갈아 끼운 펌프 두 줄을'});
});
