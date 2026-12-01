// 06-2 구간 06d(첫 페이지 — Codex 요청 ⑮, 리허설은 WO_NOSEND=1): 부탁 ⑮(2번 기대 답 — 온도 묶음 셋)를 쓰면서 말하고 보냄 → 기다리는 동안(늘) quantity_rules.py(화면만) · 갈리는 센서(메모 26 · 27 · 20행) → 답이 설 때까지. Codex가 expected.csv에 2번 줄을 더한다.
// 시작: 06c 끝(입력 초점 Codex). 끝: ⑮ 답이 다 선 화면. (옛 06b의 기다림 말)
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('06d', {ring: 'm3'}, async (c, ctx) => {
 const since = W.RESUME ?? await W.along(c, ctx, 'wo0667');
 return W.waitFor(c, ctx, since, [
  ['wo0656', () => W.open(c, ctx, 'app/features/quantity_rules.py'), 'quantity_rules가 그 규칙을'],
  ['wo0658', async () => {
   await W.open(c, ctx, 'data/field_notes.md'); await W.markAll(c, ctx, [26, 27]);
   await atPhrase(ctx, 'HYD-04의 FS2는'); await W.mark(c, ctx, 20);
  }, '메모에 이 파워팩들은'],
 ]);
});
