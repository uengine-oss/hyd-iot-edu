// 06-2 구간 06b(첫 페이지 — Codex 요청 ⑩, 리허설은 WO_NOSEND=1): 부탁 ⑩을 쓰면서 말하고 보냄 → 기다리는 동안 quantity_rules.py(화면만) · 갈리는 센서(메모 26 · 27 · 20행) → (답이 늦으면 wo0593) → 답이 설 때까지. Codex가 decisions · expected를 쓴다.
// 시작: 06a 끝. 끝: ⑩ 답이 다 선 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('06b', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0655');
 return W.waitFor(c, ctx, since, [
  ['wo0656', () => W.open(c, ctx, 'app/features/quantity_rules.py'), 'quantity_rules가 그 규칙을'],
  ['wo0658', async () => {
   await W.open(c, ctx, 'data/field_notes.md'); await W.markAll(c, ctx, [26, 27]);
   await atPhrase(ctx, 'HYD-04의 FS2는'); await W.mark(c, ctx, 20);
  }, '메모에 이 파워팩들은'],
 ], ['wo0593']);
});
