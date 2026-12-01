// 06-2 구간 05e(첫 페이지): ⑪이 적은 decisions.csv 4행(근거 칸) → 처음 보는 표 row_rules.csv의 머리 줄. Codex 부탁 없음(다음 05f가 ⑫를 보낸다).
// 시작: 05d 끝(⑪ 답이 선 화면). 끝: row_rules.csv가 앞에 있는 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
const X = 'app/features/';
export default W.seg('05e', {ring: 'm3', check: async () => { const t = (await W.dataRows(X + 'decisions.csv')).lines[3] ?? ''; if (!/components\.csv:13/.test(t) || !/components\.csv:14/.test(t)) throw Error('decisions.csv 4행의 근거 칸에 파일:줄이 없음 — ⑪ 답(Codex가 적었는지 · 되물었는지)을 본다'); }}, async (c, ctx) => {
 // 말이 9초 남짓이라 파일을 말보다 먼저 연다 — 말에 맞춰 열면 띠가 0.4초만 떴다(r1130-wo06c · wo08d)
 await W.open(c, ctx, X + 'decisions.csv');
 await ctx.say('wo0565', async () => {
  await W.mark(c, ctx, 4);
  await atPhrase(ctx, '근거로 본 13행과'); await W.mark(c, ctx, 4, {cell: 2, shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '이제 이 결정대로'); await c.clearEmph();
 }, {at: '결정 표 첫 줄에'});
 await ctx.say('wo0556', async () => {
  await W.open(c, ctx, X + 'row_rules.csv'); const d = await W.dataRows(X + 'row_rules.csv');
  await atPhrase(ctx, 'row_rules에'); await W.mark(c, ctx, d.head);   // 머리 줄(파일 · 행 · 처리 · 근거)
 }, {at: '처음 보는 표예요'});
});
