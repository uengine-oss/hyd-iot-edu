// 06-2 구간 05d(첫 페이지 — Codex 요청 ⑪, 리허설은 WO_NOSEND=1): 부탁 ⑪(펌프 결정 적기)을 쓰면서 말하고 보냄 → 기다리는 동안(늘) 속성 쪽을 고른 학생에게 → 답이 설 때까지. Codex가 decisions.csv만 쓴다.
// 시작: 05c 끝. 끝: ⑪ 답이 다 선 화면. (2026-12-01: 옛 ⑨의 결정 · 실물 줄 · 기대 답을 ⑪ · ⑫ · ⑬으로 나눔 — 실물 줄은 05f, 기대 답은 05h)
import * as W from './wo-common.mjs';
export default W.seg('05d', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0563');
 return W.waitFor(c, ctx, since, [['wo0555']]);
});
