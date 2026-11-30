// 07편 구간 06e(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「다시 넣어도 그대로」.
// 시작: 둘째 페이지에 06c의 결과 화면(모델 적재), output/result.html = repeat. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-06e', page: 1, kind: 'result', next: 'wg-07a: 질문 1 부탁',
 cues: [
  {id: 'wg0661', at: '다시 넣어도 그대로라고', before: f5(TITLE.repeat), steps: [[null, R(F.wg0718.top, 'underline')]]},
 ]});
