// 06-2 구간 08f(첫 페이지): R15c가 고친 정답표 16행 확인(일련번호는 그대로, 뒤에 「(지금)」만) → python run.py query 다시. Codex 부탁 없음.
// 시작: wo-08e 끝(R15c 답이 선 화면, 앞 take를 준다). 끝: 터미널에 query 결과 — 다음은 wo-08g(PAGE=1). 녹화 뒤 사본 SEG=08f.
import fsp from 'node:fs/promises';
import {ui, QE, PICK, LAB, SNAP, guideIn, seamOut, keepEnd, open, mark, command} from './wo-common.mjs';

const F = 'app/features/expected.csv';
export default async ctx => {
 const c = await ui(ctx, 0);
 // 말하기 전에 R15c가 16행만, 꼴만 고쳤는지 본다(아니면 wo0886의 말이 틀린다 — 말하지 않고 멈춘다)
 const rows = async f => (await fsp.readFile(f, 'utf8')).replace(/\r/g, '').split('\n');
 const now = await rows(LAB + '/' + F), was = await rows(SNAP + '/_wo-08c/' + F);
 const diff = now.map((x, i) => [i + 1, x]).filter(([i, x]) => x !== was[i - 1]);
 if (now.length !== was.length || diff.length !== 1 || diff[0][0] !== 16 || diff[0][1] !== was[15].replace(',' + PICK.unit04 + ',', ',' + PICK.unit04 + '(지금),')) throw Error('wo0886: R15c 뒤 expected.csv가 16행에 「(지금)」만 붙은 꼴이 아님 — 바뀐 줄 ' + JSON.stringify(diff).slice(0, 300) + ' (segs/wo-08f.mjs)');
 const G = await guideIn(c, ctx, 'vs', {items: QE, ring: 'm5'});
 await c.installPointer(ctx.prev ? null : {x: 1500, y: 600});
 await ctx.begin();
 await ctx.say('wo0886', async () => {
  await open(c, ctx, F); await mark(c, ctx, 16, {cell: 3, shape: 'underline'});
  await command(c, ctx, 'python run.py query', '다시 맞춰 봅니다');
 }, {at: '고친 줄을 열어 보면'});
 const cut = await seamOut(c, ctx, G);
 await keepEnd(c, ctx, '08f');
 return {segment: 'wo-08f', page: 0, cut, aiRequests: 0, next: 'wo-08g: 결과 화면(PAGE=1) F5 — 모두 같음'};
};
