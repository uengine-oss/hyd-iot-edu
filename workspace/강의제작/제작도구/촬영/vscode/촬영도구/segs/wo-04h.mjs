// 06-2 구간 04h(첫 페이지 — Codex 요청 ⑬, 녹화에서 더한 구간): ⑦ 답이 구성 요소 → 부품의 개수를 1:N으로 적어, 그 부분만 다시 부탁한다 → 기다리는 동안 다시 부탁하는 법 → 고친 줄 확인.
// 시작: 04f 끝(터미널에 relations 명령 출력). 끝: relations.csv가 열리고 구성 요소 → 부품 줄이 N:M인 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const F = 'app/features/relations.csv';
export default W.seg('04h', {ring: 'm3', items: ['todo']}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0487');
 const r = await W.waitFor(c, ctx, since, [['wo0488']]);
 await ctx.say('wo0489', async () => {
  await W.open(c, ctx, F); const n = await W.lineOf(ctx, F, 'USES_PART,'); await W.mark(c, ctx, n);   // 줄 이름은 ⑦ 답이 적은 USES_PART
  await atPhrase(ctx, 'N 대 M으로 바뀌었습니다'); await W.mark(c, ctx, n, {sub: ',N:M,', shape: 'underline', keep: true});   // 그 줄에 N:M이 없으면(⑬ 답이 고치지 않았으면) 여기서 멈춘다
 }, {at: '관계 표를 열어 보면'});
 return r;
});
