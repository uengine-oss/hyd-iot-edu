// 06-2 구간 10(첫 페이지): features 폴더 → 표와 규칙 파일들 → decisions 두 줄 → 맺는 말. Codex 부탁 없음.
// 시작: 09 끝. 끝: 06-2의 마지막 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('10', {ring: 'm5'}, async (c, ctx) => {
 await ctx.say('wo1052', () => W.xmark(c, 'features', 'box'), {at: 'features의 표와 규칙만'});
 await ctx.say('wo1082', async () => {
  for (const f of ['classes.csv', 'decisions.csv', 'expected.csv', 'properties.csv', 'quantity_rules.py', 'relations.csv', 'row_rules.csv']) { await W.xmark(c, f, 'band', {point: f === 'classes.csv'}); await ctx.sleep(ctx.rehearsal ? 0 : 320); }
  await atPhrase(ctx, 'VS Code를 껐다 켠 다음'); await c.clearEmph();
 }, {at: 'features의 표와 규칙에 남아'});
 await ctx.say('wo1003', async () => { await W.open(c, ctx, 'app/features/decisions.csv'); await W.markAll(c, ctx, [4, 5]); }, {at: '결정 표의 두 줄을'});
 await W.say(ctx, 'wo1004');
});
