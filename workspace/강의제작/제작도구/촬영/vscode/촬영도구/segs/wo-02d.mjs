// 06-2 구간 02d(첫 페이지 — Codex 요청 ②, 리허설은 WO_NOSEND=1): 부탁 ②를 쓰면서 말하고 보냄 → 기다리는 동안 기대 답을 어디에 쓰는지(길잡이 끝 칸) → 답이 설 때까지. Codex가 expected.csv를 쓴다.
// 시작: 02c 끝. 끝: ② 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02d', {ring: 'm1', note: 'cq'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0255');
 return W.waitFor(c, ctx, since, [['wo0257', () => c.emph({pen: 'm5'}, {shape: 'box'}), '그림의 마지막 칸에서']]);
});
