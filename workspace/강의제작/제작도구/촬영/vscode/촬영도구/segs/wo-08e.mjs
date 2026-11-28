// 06-2 구간 08e(첫 페이지): 꼴 카드가 짚은 정답표 16행을 열어 맞춰 보기(1행 설명 줄의 「일련번호(지금)」 · HYD-01 실물 줄 · 16행) → R15c(카드 글을 붙여 값은 그대로, 꼴만 고치기)를 보내고 답이 끝날 때까지.
// 시작: 첫 페이지는 wo-08c 끝 화면(사이에 둘째 페이지 wo-08d) — 앞 take wo-08c를 준다. 끝: R15c 답이 선 화면 → 녹화 뒤 사본 SEG=08e.
import {atPhrase} from './lab-common.mjs';
import {ui, RESUME, QE, PICK, guideIn, seamOut, keepEnd, open, mark, markX, homeX, lineOf, paste, send, answer, waitSay, askOf} from './wo-common.mjs';

const F = 'app/features/expected.csv';
export default async ctx => {
 const c = await ui(ctx, 0);
 let since = RESUME;
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm5'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 if (since == null) {
  const u1 = await lineOf(ctx, F, '1,HYD-01,주 펌프 (A) 실물,'), u4 = await lineOf(ctx, F, '1,HYD-04,' + PICK.pump04Unit + ',' + PICK.unit04 + ',');
  if (u4 !== 16) throw Error('wo0885: HYD-04 실물 줄이 16행이 아님(' + u4 + ') — 대본과 카드는 16행 (segs/wo-08e.mjs)');
  await ctx.say('wo0885', async () => {
   await open(c, ctx, F); await markX(c, ctx, 1, '「일련번호(지금)」');
   await atPhrase(ctx, '바로 위 HYD-01 실물 줄에도'); await homeX(c, ctx); await mark(c, ctx, u1, {sub: 'KP-1904-221(지금)', shape: 'underline'});
   await atPhrase(ctx, '놓쳤어요'); await mark(c, ctx, u4, {sub: PICK.unit04, shape: 'box'});
  }, {at: '이번에는 화면이'});
  await ctx.say('wo0884', async () => {
   await paste(c, ctx, askOf('wo0884'));
   since = await send(c, ctx, '꼴뿐이라고요');
  }, {at: '고칠 줄과 고칠 꼴이'});
 }
 const waited = [];
 if (await waitSay(c, ctx, since, 'wo0893')) waited.push('wo0893');
 const r = await answer(c, ctx, since);
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '08e');
 return {segment: 'wo-08e', page: 0, cut, ask: 'R15c', aiRequests: since == null ? 0 : 1, answer: r.message, codexMs: r.ms, used: r.used, waitLines: waited, next: 'wo-08f: 고친 줄 확인 · python run.py query'};
};
