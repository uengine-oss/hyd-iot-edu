// 06-2 구간 08c(첫 페이지): R15b가 더한 HYD-04 질문 1 줄 아홉을 원자료로 확인(수 · 일련번호 · 센서 한 줄 — 값만, 꼴은 query가 잡는다) → 길잡이 ⑤ · python run.py query. Codex 부탁 없음.
// 시작: wo-08b 끝(R15b 답이 선 화면, 앞 take를 준다). 끝: 터미널에 query 결과 — 다음은 wo-08d(PAGE=1). 녹화 뒤 사본 SEG=08c. 녹화 답 wo08b-r1에 맞춘 구간(대본 wo0883 · wo0881).
import {atPhrase} from './lab-common.mjs';
import {ui, QE, PICK, guideIn, guideRing, seamOut, keepEnd, open, mark, markAll, lineOf, lineHas, linesHas, command} from './wo-common.mjs';

const F = 'app/features/expected.csv', C = 'data/components.csv', S = 'data/sensors.csv';
export default async ctx => {
 const c = await ui(ctx, 0);
 // 말하기 전에 파일이 대본의 말과 같은지 본다(다르면 말하지 않고 멈춘다)
 const h4 = await linesHas(ctx, F, x => x.startsWith(PICK.hyd04));
 if (h4.length !== 9 || h4.at(-1) - h4[0] !== 8) throw Error('wo0883: expected.csv의 HYD-04 질문 1 줄이 붙은 아홉 줄이 아님(' + h4.join(',') + ') — 「아홉 개」가 틀린다 (segs/wo-08c.mjs)');
 const comp = await linesHas(ctx, C, x => x.startsWith('HYD-04,'));
 if (comp.length !== 8 || comp.at(-1) - comp[0] !== 7) throw Error('wo0883: components.csv의 HYD-04 줄이 붙은 여덟 줄이 아님(' + comp.join(',') + ') (segs/wo-08c.mjs)');
 const unit = await lineHas(ctx, C, 'HYD-04,', PICK.unit04);
 if (!(await lineHas(ctx, F, '1,HYD-04,', '실물,' + PICK.unit04 + ','))) throw Error('wo0883: expected.csv HYD-04 실물 줄의 일련번호가 ' + PICK.unit04 + '이 아님 (segs/wo-08c.mjs)');
 const hx = await lineOf(ctx, F, '1,HYD-04,수냉 열교환기,');
 const sx = await linesHas(ctx, S, x => x.startsWith('HYD-04,') && x.split(',')[3] === '수냉 열교환기');
 if (sx.length !== 3) throw Error('wo0883: sensors.csv에서 HYD-04 수냉 열교환기에 붙은 센서가 ' + sx.length + '줄 — 「셋」이 틀린다 (segs/wo-08c.mjs)');
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm5'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 await ctx.say('wo0883', async () => {
  await open(c, ctx, F); await mark(c, ctx, h4[0], {to: h4.at(-1)});
  await atPhrase(ctx, '센서가 셋 적혔네요'); await mark(c, ctx, hx, {cell: 3, shape: 'underline'});
  await atPhrase(ctx, '구성 요소 표에서'); await open(c, ctx, C); await mark(c, ctx, comp[0], {to: comp.at(-1)});
  await atPhrase(ctx, '실물 줄의 일련번호도'); await mark(c, ctx, unit, {sub: PICK.unit04, shape: 'underline'});
  await atPhrase(ctx, '센서 표에서'); await open(c, ctx, S); await markAll(c, ctx, sx);   // 정답표 → 구성 요소 표 → 센서 표, 두 번만 오간다(opus 검토 2)
 }, {at: '이번에도 제가'});
 await ctx.say('wo0881', async () => {
  await guideRing(G, 'm5');
  await command(c, ctx, 'python run.py query', 'python run.py query예요');
 }, {at: '이제 맞춰 봅니다'});
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '08c');
 return {segment: 'wo-08c', page: 0, cut, aiRequests: 0, next: 'wo-08d: 결과 화면(PAGE=1) F5 — 다름 1줄'};
};
