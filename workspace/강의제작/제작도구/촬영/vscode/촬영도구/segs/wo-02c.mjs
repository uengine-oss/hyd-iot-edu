// 06-2 구간 02c(첫 페이지): R2가 적은 expected.csv를 열어 보고(오일 쿨러 · 펌프 씰 줄은 맞음, 팬 베어링 · 쿨러 코어 줄은 아직 빠짐 — components.csv 12행 FB-6205 · 21행 HI-CC-45A) → R2b(쓰기 — 세는 방법을 짚어 다시 부탁)를 보내고 답이 끝날 때까지.
// 시작: wo-02b 끝(R2 답이 선 화면, 앞 take를 준다). 끝: R2b 답이 다 선 화면. Codex가 expected.csv를 고친다 → 녹화 뒤 사본 SEG=02c.
// 이 구간은 녹화 답 wo02b-r2(짚어 준 P-PMP-SEAL만 고침)에 맞춘 구간이다(대본 wo0208 · wo0285 조작 칸). 리허설은 WO_NOSEND=1(부탁을 넣기까지만).
import {atPhrase} from './lab-common.mjs';
import {ui, RESUME, QE, guideIn, seamOut, keepEnd, open, mark, lineOf, dataRows, visibleLines, ln, paste, send, answer, waitSay, askOf} from './wo-common.mjs';

const EXP = 'app/features/expected.csv';
export default async ctx => {
 const c = await ui(ctx, 0);
 const d = await dataRows(EXP);
 if (d.last < d.first) throw Error('expected.csv에 데이터 줄이 없음 — R2 답(Codex가 적었는지)을 본다');
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm1'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 let since = RESUME;
 if (since == null) {
  await ctx.say('wo0208', async () => {
   await open(c, ctx, EXP);
   const [, last] = await visibleLines(c, ctx);
   await c.emph(await ln(c, ctx, d.first, {to: Math.min(d.last, last)}), {shape: 'band'});
   await atPhrase(ctx, '오일 쿨러 줄이'); await mark(c, ctx, await lineOf(ctx, EXP, '1,HYD-01,오일 쿨러'), {shape: 'underline'});
   await atPhrase(ctx, '펌프 씰 줄에는'); await mark(c, ctx, await lineOf(ctx, EXP, '3,P-PMP-SEAL,'), {cell: 3, shape: 'underline'});
   await atPhrase(ctx, '팬 베어링 줄은'); await mark(c, ctx, await lineOf(ctx, EXP, '3,P-FAN-BRG,'), {cell: 3, shape: 'underline'});
   await atPhrase(ctx, 'HYD-02의 팬 줄을'); await open(c, ctx, 'data/components.csv'); await mark(c, ctx, 12);
   await atPhrase(ctx, '교체부품 칸에 다른 번호가'); await mark(c, ctx, 12, {cell: 3, shape: 'underline'});
   await atPhrase(ctx, '쿨러 코어 줄도'); await open(c, ctx, EXP); await mark(c, ctx, await lineOf(ctx, EXP, '3,P-CLR-CORE,'), {cell: 3, shape: 'underline'});
   await atPhrase(ctx, '빠진 HYD-03의 열교환기 줄이'); await open(c, ctx, 'data/components.csv'); await mark(c, ctx, 21); await mark(c, ctx, 21, {cell: 3, shape: 'underline', keep: true, point: false});
  }, {at: '파일을 열어 봐야죠'});
  await ctx.say('wo0285', async () => {
   await paste(c, ctx, askOf('wo0285'));
   since = await send(c, ctx, '바로 열어 볼 수 있습니다');
  }, {at: '빠진 곳을 두 군데 더'});
 }
 const waited = [];
 if (await waitSay(c, ctx, since, 'wo0294')) waited.push('wo0294');
 const r = await answer(c, ctx, since);
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '02c');
 return {segment: 'wo-02c', page: 0, cut, ask: 'R2b', aiRequests: since == null ? 0 : 1, answer: r.message, codexMs: r.ms, used: r.used, waitLines: waited, next: 'wo-02d: 고친 줄 열어 보기 · python run.py expected'};
};
