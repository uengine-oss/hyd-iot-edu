// 06-2 구간 02e(첫 페이지 — Codex 요청 ③, 리허설은 WO_NOSEND=1): 부탁 ③(기대 답 적기)을 쓰면서 말하고 보냄 → 기다리는 동안 기대 답을 어디에 쓰는지(늘, 길잡이 끝 칸) → 답이 설 때까지. Codex가 expected.csv를 쓴다.
// 시작: 02d 끝(part_aliases.csv가 앞에 있는 화면). 끝: ③ 답이 다 선 화면. (옛 02d — 2026-12-01 부탁 나눔으로 이름이 밀림)
import * as W from './wo-common.mjs';
export default W.seg('02e', {ring: 'm2', note: 'cq'}, async (c, ctx, G) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0255');
 return W.waitFor(c, ctx, since, [['wo0257', async () => { await G.g.ring('m5', {keep: true}); await W.speechEnd(ctx); await W.guideRing(G, 'm2'); }, '그림의 마지막 칸에서']]);   // ⑤에 같은 고리를 더했다가(②는 둔 채) 말 끝에 ②만 — 곧은 네모를 칸에 따로 치면 「지금 어디」가 둘로 읽혔다(판정 16번)
});
