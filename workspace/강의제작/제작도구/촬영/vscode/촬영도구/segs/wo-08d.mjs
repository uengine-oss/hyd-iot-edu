// 06-2 구간 08d(둘째 페이지 — PAGE=1): F5 → 「다름 1줄」 → 바로 아래 꼴 카드(정답표 16행 · 어긋난 곳) → 대조 표의 다름 줄(HYD-04 주 펌프 (A) 실물 — 기대 KP-2407-310 · 실제 KP-2407-310(지금)) → 다를 때 할 일(카드 · 칸 머리 · 글상자). Codex 부탁 없음.
// 시작: 둘째 페이지에 넣기 전 검증 화면(wo-07b 끝) — 앞 take wo-08c를 준다. 끝: 질문별 대조 화면. 녹화 답 wo08b-r1(R15b)에 맞춘 구간 — 대본이 미리 정한 갈래(같음이 아닌 줄이 실제로 나오면 꾸미지 않고 그 장면으로), opus 검토 2.
// 카드 아래 작은 글(「꼴이 틀린 줄은 … 「실제 없음」이 됩니다」)은 이 줄과 맞지 않아 짚지 않는다.
import {atPhrase} from './lab-common.mjs';
import {ui, PICK, NOTE, guideIn, seamOut, resultStart, f5Before, verdictSub, cmpState, cmpHead, card, pageTo, note, speechEnd, TITLE} from './wo-common.mjs';

const K = () => PICK.formCard;
export default async ctx => {
 const c = await ui(ctx, 1);
 await resultStart(c, ctx, TITLE.check);
 const G = await guideIn(c, ctx, 'res', {ring: 'm5'});
 await c.installPointer(ctx.prev ? null : {x: 1400, y: 500});
 await ctx.begin();
 await f5Before(c, ctx, 'query', G);   // 새 결과가 선 뒤에 말한다(06-2 화면 대조 r1 · r2 — 말의 첫 구절에 F5를 걸어 옛 결과 위에서 새 결과를 말했다)
 await ctx.say('wo0814', async () => {
  const [cls, sub, key] = await c.serial(() => ctx.p.evaluate(() => [document.querySelector('.verdict')?.className ?? '', document.querySelector('.verdict span')?.textContent ?? '', [...(document.querySelector('.tbl.cmp tbody tr[data-st="다름"] td.key')?.querySelectorAll('span') ?? [])].map(s => s.textContent.trim()).join(' | ')]));
  if (cls.includes('v-ok') || !sub.startsWith('다름 1줄')) throw Error('wo0814: 질문별 대조가 「다름 1줄」이 아님(' + cls + ' · ' + sub + ') (segs/wo-08d.mjs)');
  if (key !== '1 | HYD-04 | ' + PICK.pump04Unit) throw Error('wo0814: 다름 줄이 「' + key + '」 — 대본은 HYD-04 펌프 실물 줄 (segs/wo-08d.mjs)');
  await c.emph(verdictSub(), {shape: 'underline', phrase: '다름 1줄'});
  await atPhrase(ctx, '바로 아래 카드가'); const k = await pageTo(c, ctx, () => card(c, ctx, K(), 'card'), 130, 900); await c.emph({box: k.box}, {shape: 'box'});
  await atPhrase(ctx, '정답표 16행'); await c.emph({box: (await card(c, ctx, K(), 'head')).box}, {shape: 'underline'});
  await atPhrase(ctx, '실물을 따로 두는 스키마인데'); await c.emph({box: (await card(c, ctx, K(), {li: '어긋난 곳'})).box}, {shape: 'underline'});
  await atPhrase(ctx, '대조 표에서'); const r = await pageTo(c, ctx, () => cmpState(c, ctx, '다름', 1), 130, 900); await c.emph({box: r.box}, {shape: 'band'});
  await atPhrase(ctx, '일련번호는 둘 다 같은데');
  // 두 답의 밑줄은 다름 줄 띠를 남긴 채 긋는다 — 띠가 0.7초만 보였다(wo08d-r1, 굴리기 뒤라 말이 이미 「일련번호는」에 와 있었다)
  await c.emph({box: (await cmpState(c, ctx, '다름', 2)).box}, {shape: 'underline', keep: true}); await c.emph({box: (await cmpState(c, ctx, '다름', 3)).box}, {shape: 'underline', keep: true, point: false});
 }, {at: '맨 위를 보세요'});
 await ctx.say('wo0816', async () => {
  await atPhrase(ctx, '화면이 까닭을 짚어 주면'); const k = await pageTo(c, ctx, () => card(c, ctx, K(), 'card'), 130, 900); await c.emph({box: k.box}, {shape: 'box'});
  // 「무엇을 물었는지, 기대 답과 실제 답이」는 한 숨에 말해 칸 머리 셋을 함께 긋는다 — 따로 그으니 첫 칸 머리가 0.5초만 보였다(wo08d-r1)
  await atPhrase(ctx, '무엇을 물었는지'); const h = await pageTo(c, ctx, () => cmpHead(c, ctx, '질문 · 입력 · 항목'), 130, 700); await c.emph({box: h.box}, {shape: 'underline'});
  await c.emph({box: (await cmpHead(c, ctx, '답 — 기대')).box}, {shape: 'underline', keep: true, point: false}); await c.emph({box: (await cmpHead(c, ctx, '답 — 실제')).box}, {shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '원인부터 묻습니다'); await c.clearEmph(); await note(c, 'diff', NOTE.diff.lines.slice(0, 1));   // 칸 머리 밑줄이 글상자 장면까지 30초 남았다(wo08d-r1)
  await atPhrase(ctx, '기대 답을 고쳐도 되는 건'); await note(c, 'diff', NOTE.diff.lines.slice(0, 2));
  await atPhrase(ctx, '두 번을 고쳐도'); await note(c, 'diff');
  await speechEnd(ctx); await c.note(null);
 }, {at: '이렇게 다른 줄이'});
 const cut = await seamOut(c, ctx, G);
 return {segment: 'wo-08d', page: 1, cut, aiRequests: 0, next: 'wo-08e: 정답표에서 꼴 확인 · R15c(꼴만 고치기)'};
};
