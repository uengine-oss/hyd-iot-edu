// 06-2 구간 08e(첫 페이지 — Codex 요청 ⑱, 리허설은 WO_NOSEND=1): 부탁 ⑱(3번을 PS-4510 · 없는 품번으로)을 쓰면서 말하고 보냄 → (답이 늦으면 wo0891) → 답이 설 때까지. Codex가 expected.csv에 3번 줄 둘을 더한다.
// 시작: 08d 끝(입력 초점 Codex). 끝: ⑱ 답이 다 선 화면. 이 부탁이 새 대화의 마지막 부탁이다.
import * as W from './wo-common.mjs';
export default W.seg('08e', {ring: 'm5'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0859');
 return W.waitFor(c, ctx, since, [], ['wo0891']);
});
