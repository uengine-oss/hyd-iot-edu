// 06-2 구간 02b(첫 페이지 — Codex 요청 ①, 리허설은 WO_NOSEND=1): 부탁 ①을 쓰면서 말하고 보냄 → 기다리는 동안 기대 답이 왜 먼저인지 · decisions.csv의 두 줄 → 답이 설 때까지.
// 시작: 02a 끝(입력 초점 Codex). 끝: ① 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02b', {ring: 'm1', note: 'cq'}, async (c, ctx, G) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0261');
 return W.waitFor(c, ctx, since, [
  ['wo0252', async () => { await W.guideRing(G, 'm2'); await W.speechEnd(ctx); await W.guideRing(G, 'm1'); }, '미리 적어 둔 답을 기대 답이라고'],
  ['wo0256', async () => {
   await W.open(c, ctx, 'app/features/decisions.csv');
   await atPhrase(ctx, '첫 줄은 구성 요소 자리와'); await W.mark(c, ctx, 4);
   await atPhrase(ctx, '둘째 줄은 온도 센서를'); await W.mark(c, ctx, 5);
   await atPhrase(ctx, '옆에 고른 답과 이유를'); await W.mark(c, ctx, 4, {cell: 1, shape: 'box'}); await W.mark(c, ctx, 4, {cell: 2, shape: 'box', keep: true, point: false}); await W.mark(c, ctx, 5, {cell: 1, shape: 'box', keep: true, point: false}); await W.mark(c, ctx, 5, {cell: 2, shape: 'box', keep: true, point: false});
  }, 'features의 결정 표, decisions를'],
 ]);
});
