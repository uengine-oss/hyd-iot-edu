// 06-2 구간 04d(첫 페이지 — Codex 요청 ⑨, 리허설은 WO_NOSEND=1): 부탁 ⑨(관계 표 적기)를 쓰면서 말하고 보냄 → Codex가 관계 표를 쓰는 동안 터미널에 python run.py properties. 답을 기다리지 않고 끝난다.
// 시작: 04c 끝(⑧ 답이 선 화면). 끝: 터미널에 properties 결과, Codex는 일하는 중 — 다음은 04e(PAGE=1, F5), 그다음 04f가 이 부탁의 답을 이어 기다린다(sentAt).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('04d', {ring: 'm3', items: ['todo']}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0463');
 await W.always(c, ctx, 'wo0461', () => W.py(c, ctx, 'properties'), 'python run.py properties예요');
 return {since, waiting: 'wo-04f가 이 부탁(wo0463)의 답을 기다린다'};
});
