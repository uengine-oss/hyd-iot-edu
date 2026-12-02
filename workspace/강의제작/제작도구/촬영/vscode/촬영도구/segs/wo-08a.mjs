// 06-2 구간 08a(첫 페이지): 길잡이 넷째 칸 → 터미널에 python run.py check. Codex 부탁 없음.
// 시작: 07a 끝 화면. 끝: 터미널에 check 결과 — 다음은 08b(PAGE=1).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('08a', {ring: 'm4'}, async (c, ctx) => {   // 앞 장 넘김 그림이 ④를 짚고 들어온다(판정 17번)
 await ctx.say('wo0851', async () => { await W.py(c, ctx, 'check', 'python run.py check입니다'); }, {at: '그림의 넷째 칸'});
});
