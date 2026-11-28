// 06-2 구간 02d(첫 페이지): R2b가 고친 expected.csv를 열어 보고(팬 베어링 · 쿨러 코어 줄 · 다른 번호로 묻는 줄) 터미널에서 python run.py expected를 돌린다. Codex 부탁 없음.
// 시작: wo-02c 끝(R2b 답이 선 화면, 앞 take를 준다). 끝: 터미널에 결과 줄이 뜬 화면(다음은 둘째 페이지 wo-02e — F5부터). 녹화 뒤 사본 SEG=02d.
// 큐 wo0282는 대본 wo0209를 나눈 앞쪽이다. 고친 줄의 글은 FIND 표가 아니라 그 take의 expected.csv에서 줄 앞머리로 찾는다(R2b 답에 맞춘다 — 대본 wo0286 조작 칸).
import {atPhrase} from './lab-common.mjs';
import {ui, QE, guideIn, seamOut, keepEnd, open, mark, lineOf, command} from './wo-common.mjs';

const EXP = 'app/features/expected.csv';
export default async ctx => {
 const c = await ui(ctx, 0);
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm1'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 await ctx.say('wo0286', async () => {
  await atPhrase(ctx, '파일부터 보죠'); await open(c, ctx, EXP);
  await atPhrase(ctx, '팬 베어링 줄에'); await mark(c, ctx, await lineOf(ctx, EXP, '3,P-FAN-BRG,'), {cell: 3, shape: 'underline'});
  await mark(c, ctx, await lineOf(ctx, EXP, '3,P-CLR-CORE,'), {cell: 3, shape: 'underline', keep: true, point: false});
  await atPhrase(ctx, '그 아래 예전 번호나'); await mark(c, ctx, await lineOf(ctx, EXP, '3,FB-6205,')); await mark(c, ctx, await lineOf(ctx, EXP, '3,6205-2RS,'), {keep: true, point: false}); await mark(c, ctx, await lineOf(ctx, EXP, '3,HI-CC-45A,'), {keep: true, point: false});
 }, {at: '끝났네요'});
 await ctx.say('wo0282', async () => { await command(c, ctx, 'python run.py expected', 'python run.py expected를', '돌리고'); }, {at: '빠진 설비는 이렇게'});
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '02d');
 return {segment: 'wo-02d', page: 0, cut, aiRequests: 0, next: 'wo-02e: 결과 화면(PAGE=1) F5 — 기대 답'};
};
