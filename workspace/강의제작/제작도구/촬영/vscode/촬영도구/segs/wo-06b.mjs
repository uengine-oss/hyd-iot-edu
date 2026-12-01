// 06-2 구간 06b(첫 페이지 — Codex 요청 ⑭, 리허설은 WO_NOSEND=1): 부탁 ⑭(온도 결정 적기)를 쓰면서 말하고 보냄 → (답이 늦으면 wo0593) → 답이 설 때까지. Codex가 decisions.csv만 쓴다.
// 시작: 06a 끝(입력 초점 Codex). 끝: ⑭ 답이 다 선 화면. (2026-12-01: 옛 ⑩의 결정 · 2번 기대 답을 ⑭ · ⑮로 나눔 — 기대 답은 06d)
import * as W from './wo-common.mjs';
export default W.seg('06b', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0655');
 return W.waitFor(c, ctx, since, [], ['wo0593']);
});
