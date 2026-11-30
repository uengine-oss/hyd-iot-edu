// 06-2 구간 08c(첫 페이지 — Codex 요청 ⑫, 리허설은 WO_NOSEND=1): 길잡이 다섯째 칸 → Codex 입력칸 → 부탁 ⑫를 쓰면서 말하고 보냄 → 기다리는 동안 통과해도 또 묻는 까닭 → (답이 늦으면 wo0891) → 답이 설 때까지. Codex가 expected.csv에 줄을 더한다.
// 시작: 08a 끝 화면(08b는 둘째 페이지). 끝: ⑫ 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('08c', {ring: 'm4'}, async (c, ctx, G) => {
 let since = W.RESUME;
 if (since == null) {
  await ctx.say('wo0853', async () => { await W.guideRing(G, 'm5'); await atPhrase(ctx, '기대 답에 물을 거리를'); await W.click(c, ctx); }, {at: '이제 다섯째 칸'});
  since = await W.along(c, ctx, 'wo0854');
 }
 return W.waitFor(c, ctx, since, [['wo0855']], ['wo0891']);
});
