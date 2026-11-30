// 06-2 구간 03a(첫 페이지): 길잡이 셋째 칸 → 빈 표 세 장(classes · properties · relations). Codex 부탁 없음(다음 03b가 ③을 보낸다).
// 시작: 02e 끝 화면(글상자 「역량 질문」이 떠 있다). 끝: 글상자를 걷은 화면.
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('03a', {ring: 'm1'}, async (c, ctx, G) => {
 await ctx.say('wo0351', async () => {
  await W.guideRing(G, 'm3');   // 역량 질문 글상자는 02e가 터미널로 가기 전에 걷는다
  await atPhrase(ctx, 'classes에는 클래스를'); await W.xmark(c, 'classes.csv');
  await atPhrase(ctx, 'properties에는 속성을'); await W.xmark(c, 'properties.csv');
  await atPhrase(ctx, 'relations에는 관계를'); await W.xmark(c, 'relations.csv');
  await atPhrase(ctx, '먼저 질문에 나오는 낱말이'); await c.clearEmph();
 }, {at: '이제 그림의 셋째 칸'});
});
