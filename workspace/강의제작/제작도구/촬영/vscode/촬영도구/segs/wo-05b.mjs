// 06-2 구간 05b(첫 페이지 — Codex 요청 ⑩, 리허설은 WO_NOSEND=1): 부탁 ⑩(담는 길 셋 견주기)을 쓰면서 말하고 보냄 → 기다리는 동안 실물을 세우는 값 · 구성 요소 이름 맞추기(2 · 11 · 21행, part_aliases 10행) → 답이 설 때까지.
// 시작: 05a 끝. 끝: ⑩ 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('05b', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0552');
 return W.waitFor(c, ctx, since, [
  ['wo0562'],
  ['wo0561', async () => {
   await W.open(c, ctx, 'data/components.csv'); await W.markAll(c, ctx, [2, 11, 21]);
   await atPhrase(ctx, 'HYD-01은 오일 쿨러'); await W.markAll(c, ctx, [2, 11, 21], {cell: 2, shape: 'underline'});
   await atPhrase(ctx, '번호만 달리 적혔을 뿐'); await W.mark(c, ctx, 21, {cell: 3, shape: 'underline'});
   await atPhrase(ctx, '이렇게 누가 해도'); await W.open(c, ctx, 'data/part_aliases.csv'); await W.mark(c, ctx, 10);
  }, '같은 장치인데도 적는 사람마다'],
 ]);
});
