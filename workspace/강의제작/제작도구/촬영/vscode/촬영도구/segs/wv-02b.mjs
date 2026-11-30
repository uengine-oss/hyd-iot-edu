// 통합 2회차 06-1편 구간 02b(첫 페이지 — 웹 VS Code): 랩 여는 차례 글상자 넉 줄(앞으로 랩은 늘 이 차례). Codex를 부르지 않는다.
// 시작: ./run.sh reset wv-reset.mjs — 폴더가 열린 첫 화면(탭 없음, 터미널 닫힘, 빈 Codex 새 대화). 끝: 같은 화면(글상자는 걷음) — 다음 wv-03이 이 화면에서 잇는다.
import {labUi, atPhrase} from './lab-common.mjs';
import {note, speechEnd, pre} from './wv-common.mjs';

export default async ctx => {
 const c = await labUi(ctx);
 await pre(ctx, async () => { if (!(await c.serial(() => ctx.p.text())).includes('Ask Codex anything')) throw Error('빈 Codex 새 대화가 아님 — ./run.sh reset wv-reset.mjs로 맞추고 시작 (segs/wv-02b.mjs)'); });
 await c.installPointer(ctx.prev ? null : {x: 900, y: 460});
 await ctx.begin();
 await ctx.say('wv0251', async () => {
  await note(c, 'open', {n: 1});
  await atPhrase(ctx, '압축을 풀고'); await note(c, 'open', {n: 2});
  await atPhrase(ctx, 'VS Code에서 안쪽 폴더를 열고'); await note(c, 'open', {n: 3});
  await atPhrase(ctx, '신뢰한다는 쪽을 누릅니다'); await note(c, 'open', {n: 4});
  await speechEnd(ctx); await c.note(null);
 }, {at: '클래스룸에서 압축 파일을 받고'});
 return {segment: 'wv-02b', next: 'wv-03: VS Code 화면과 랩 폴더', aiRequests: 0};
};
