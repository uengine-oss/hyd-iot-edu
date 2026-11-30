// 06-2 구간 03b(첫 페이지 — Codex 요청 ③, 리허설은 WO_NOSEND=1): 부탁 ③을 쓰면서 말하고 보냄 → 기다리는 동안 볼 것 셋 · 묻기만 하는 부탁은 모아 보내도 된다는 말 → 답이 설 때까지.
// 시작: 03a 끝. 끝: ③ 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('03b', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0363');
 return W.waitFor(c, ctx, since, [['wo0352'], ['wo0353']]);
});
