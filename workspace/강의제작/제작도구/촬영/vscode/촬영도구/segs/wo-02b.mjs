// 06-2 구간 02b(첫 페이지 — Codex 요청 ①, 새 대화의 첫 부탁 · 리허설은 WO_NOSEND=1): 부탁 ①(1번 정답)을 쓰면서 말하고 보냄 → 기다리는 동안 decisions.csv의 두 줄(늘) → 답이 설 때까지.
// 시작: 02a 끝(11-30 take r1130-wo02a — 입력 초점 Codex, Codex 칸은 빈 새 대화). 끝: ① 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('02b', {ring: 'm2', note: 'cq'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0261');
 return W.waitFor(c, ctx, since, [
  ['wo0256', async () => {
   await W.open(c, ctx, 'app/features/decisions.csv');
   await atPhrase(ctx, '첫 줄은 구성 요소 자리와'); await W.mark(c, ctx, 4);
   await atPhrase(ctx, '둘째 줄은 온도 센서를'); await W.mark(c, ctx, 5);
   await atPhrase(ctx, '옆에 고른 답과 이유를'); await W.mark(c, ctx, 4, {cell: 1, shape: 'box'}); await W.mark(c, ctx, 4, {cell: 2, shape: 'box', keep: true, point: false}); await W.mark(c, ctx, 5, {cell: 1, shape: 'box', keep: true, point: false}); await W.mark(c, ctx, 5, {cell: 2, shape: 'box', keep: true, point: false});
  }, 'features의 결정 표, decisions를'],
 ]);
});
