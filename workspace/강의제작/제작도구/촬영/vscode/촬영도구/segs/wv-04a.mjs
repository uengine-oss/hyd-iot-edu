// 통합 2회차 06-1편 구간 04a(첫 페이지 — 웹 VS Code): 터미널에 python run.py → Enter. 결과 줄이 뜬 직후 0.7초에 끝낸다(다음 wv-04b가 저절로 열린 결과 화면처럼 잇는다 — 촬영준비 길 6).
// 시작: wv-03 끝(터미널 열림, output 없음). 끝: 터미널에 「결과: output/result.html」.
import {labUi, atPhrase, exists, termLine, termWait, pre} from './lab-common.mjs';
import {LAB, PROMPT} from './wv-common.mjs';

export default async ctx => {
 const c = await labUi(ctx);
 await pre(ctx, async () => {
  if (await exists(ctx, LAB + '/output')) throw Error('output/이 이미 있음 — 결과 화면이 저절로 열리는 첫 실행이 아니다. ./run.sh reset wv-reset.mjs 뒤 wv-02b부터 (segs/wv-04a.mjs)');
  if (!(await c.serial(() => ctx.p.evaluate(() => !!document.querySelector('.terminal-wrapper')?.checkVisibility())))) throw Error('터미널이 닫혀 있음 — wv-03 끝 상태에서 시작한다 (segs/wv-04a.mjs)');
 });
 await c.installPointer(ctx.prev ? null : {x: 900, y: 460});
 await ctx.begin();
 await ctx.say('wv0451', async () => {
  const q = await termLine(c, ctx, PROMPT); await c.clickAt(q.x, q.y); await c.typeKeys('python');
  await atPhrase(ctx, 'run.py라고 친 다음'); await c.typeKeys(' run.py');
  await atPhrase(ctx, '엔터를 누르세요'); await c.key('Enter');
 }, {at: '아래 터미널에 python'});
 await pre(ctx, async () => { await termWait(ctx, '결과: output/result.html', 20000); await ctx.sleep(700); if (!(await exists(ctx, LAB + '/output/result.html'))) throw Error('wv0451: 실행 뒤 output/result.html이 없음 (segs/wv-04a.mjs)'); });
 return {segment: 'wv-04a', next: 'wv-04b(PAGE=1): 결과 화면', aiRequests: 0};
};
