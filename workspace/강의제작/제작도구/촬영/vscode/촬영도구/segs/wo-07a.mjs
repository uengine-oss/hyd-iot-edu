// 06-2 구간 07a(첫 페이지): 모델이 무엇인지 → 터미널에 python run.py parts. Codex 부탁 없음.
// 시작: 06g 끝 화면(06h는 둘째 페이지). 끝: 터미널에 parts 결과 — 다음은 07b(PAGE=1).
import {atPhrase} from './lab-common.mjs';
import * as W from './wo-common.mjs';
export default W.seg('07a', {ring: 'm3'}, async (c, ctx) => {
 await ctx.say('wo0751', () => W.py(c, ctx, 'parts'), {at: 'python run.py parts입니다'});
});
