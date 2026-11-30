// 06-2 구간 08b(둘째 페이지 — PAGE=1): F5(말 앞) → 「구조 검사 통과」 → 필수 속성 카드 · 적어도 하나 카드. Codex 부탁 없음.
// 시작: 둘째 페이지에 부품과 모델 화면(07b 끝). 끝: 넣기 전 검증 화면. 통과가 아니면(실제로 걸린 곳) 말하지 않고 멈춘다 — 그 장면을 새 큐로 정한다.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('08b', {ring: 'm4', from: 'parts', f5: 'check'}, async (c, ctx) => {
 await ctx.say('wo0852', async () => {
  await W.verdictIs(c, ctx, 'v-ok'); await W.top(c);
  await atPhrase(ctx, '만약 한계를 필수로'); const a = await W.pageTo(c, ctx, () => W.card(c, ctx, '필수 속성이 빠지지 않았다', 'card'), 130, 900); await c.emph({box: a.box}, {shape: 'box'});
  await atPhrase(ctx, '부품을 적어도 하나로'); const b = await W.pageTo(c, ctx, () => W.card(c, ctx, '「적어도 하나」로 정한 관계가 빠진 인스턴스가 없다', 'card'), 130, 900); await c.emph({box: b.box}, {shape: 'box'});
  await atPhrase(ctx, '표에 적은 한 칸 한 칸이'); await c.clearEmph();
 }, {at: '구조 검사를 통과했다고'});
});
