// 06-2 구간 03b(첫 페이지 — Codex 요청 ④, 리허설은 WO_NOSEND=1): 부탁 ④(낱말 가르기)를 쓰면서 말하고 보냄 → 기다리는 동안(늘) 볼 것 둘 · 할 일 하나에 받을 모양은 자세히 → 답이 설 때까지.
// 시작: 03a 끝. 끝: ④ 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('03b', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0363');
 return W.waitFor(c, ctx, since, [['wo0352'], ['wo0353']]);
});
