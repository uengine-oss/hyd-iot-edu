// 06-2 구간 03d(첫 페이지 — Codex 요청 ⑤, 리허설은 WO_NOSEND=1): 부탁 ⑤를 쓰면서 말하고 보냄 → 기다리는 동안 TS1이 겹치는 까닭 한마디 → 답이 설 때까지. Codex가 classes.csv를 쓴다.
// 시작: 03c 끝. 끝: ⑤ 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('03d', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0357');
 return W.waitFor(c, ctx, since, [['wo0391']]);
});
