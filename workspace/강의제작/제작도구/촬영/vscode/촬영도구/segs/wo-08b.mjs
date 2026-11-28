// 06-2 구간 08b(첫 페이지): R15가 더한 expected.csv 줄(없는 품번 하나) 열어 보기 → HYD-04로 묻는 질문 1 줄이 빠진 것과 그 까닭(R15 답 「질문 3 · HYD-04 · P-PMP-SEAL-X」 — 두 값을 한 질문으로 읽음) → R15b(HYD-04는 질문 1로 따로)를 보내고 답이 끝날 때까지.
// 시작: wo-08a 끝(R15 답이 선 화면, 앞 take를 준다). 끝: R15b 답이 선 화면 → 녹화 뒤 사본 SEG=08b. 녹화 답 wo08a-r1에 맞춘 구간(대본 wo0813 · wo0882 · wo0892).
import {atPhrase} from './lab-common.mjs';
import {ui, RESUME, QE, PICK, guideIn, seamOut, keepEnd, open, mark, lineOf, linesHas, cxMark, paste, send, answer, waitSay, askOf} from './wo-common.mjs';

const F = 'app/features/expected.csv';
export default async ctx => {
 const c = await ui(ctx, 0);
 let since = RESUME;
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm5'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 if (since == null) {
  // 말하기 전에 R15가 정말 그렇게 적었는지 본다(아니면 wo0813의 말이 틀린다 — 말하지 않고 멈춘다)
  const no = await lineOf(ctx, F, PICK.noPart), q1 = await linesHas(ctx, F, x => x.startsWith('1,'));
  if ((await linesHas(ctx, F, x => x.startsWith(PICK.hyd04))).length) throw Error('wo0813: expected.csv에 HYD-04로 묻는 줄이 이미 있음 — 「HYD-04로 묻는 줄이 없습니다」가 틀린다 (segs/wo-08b.mjs)');
  const bad = (await linesHas(ctx, F, x => x.startsWith('1,') && !/^1,HYD-0[12],/.test(x)));
  if (bad.length || !q1.length || q1.at(-1) - q1[0] + 1 !== q1.length) throw Error('wo0813: 질문 1 줄이 HYD-01 · HYD-02만으로 붙어 있지 않음(' + q1.join(',') + ') — 「여전히 HYD-01과 HYD-02뿐」이 틀린다 (segs/wo-08b.mjs)');
  await ctx.say('wo0813', async () => {
   await open(c, ctx, F); await mark(c, ctx, no);
   await atPhrase(ctx, '기대 답은 없음'); await mark(c, ctx, no, {cell: 3, shape: 'underline'});
   await atPhrase(ctx, '근거 칸에는'); await mark(c, ctx, no, {cell: 4, shape: 'underline'});
   await atPhrase(ctx, '첫 번째 질문 줄은'); await mark(c, ctx, q1[0], {to: q1.at(-1)});
   await atPhrase(ctx, 'Codex 답을 다시 읽어 보면'); await cxMark(c, ctx, 'r15Q', 'underline');
   await atPhrase(ctx, '정작 부탁 글에는'); await cxMark(c, ctx, 'r15Sent', 'box');   // 보낸 R15 말풍선 — 두 질문의 구분이 부탁 글에 없다
  }, {at: '더해진 줄을'});
  const h1 = await linesHas(ctx, F, x => x.startsWith('1,HYD-01,'));
  await ctx.say('wo0882', async () => {
   await paste(c, ctx, askOf('wo0882'));
   await atPhrase(ctx, 'HYD-01 줄들과 같은 꼴로'); await mark(c, ctx, h1[0], {to: h1.at(-1)});   // 부탁 글이 본보기로 가리킨 HYD-01 질문 1 줄들
   since = await send(c, ctx, '확인하겠다고 붙였어요');
  }, {at: '그래서 이번에는'});
 }
 const waited = [];
 if (await waitSay(c, ctx, since, 'wo0892')) waited.push('wo0892');
 const r = await answer(c, ctx, since);
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '08b');
 return {segment: 'wo-08b', page: 0, cut, ask: 'R15b', aiRequests: since == null ? 0 : 1, answer: r.message, codexMs: r.ms, used: r.used, waitLines: waited, next: 'wo-08c: 더한 HYD-04 줄 열어 보기 · python run.py query'};
};
