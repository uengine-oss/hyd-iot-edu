// 07편 구간 11l(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — HYD-07 줄 「불용(매각 예정)」 · 새 번호 줄 · 「기대 답과 같음」. 찾는 글은 FIND.wg0953.
// 시작: 둘째 페이지에 11j의 결과 화면(설비별 센서), output/result.html = usage. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const b = F.wg0953;
export default seg({name: 'wg-11l', page: 1, kind: 'result', next: 'wg-12a: export · check',
 cues: [
  {id: 'wg1165', at: 'HYD-07이 이제 안 쓰는', before: f5(TITLE.usage), steps: [[null, R({cmp: b.same, td: 3, css: '.chip', has: b.h07new}, 'underline')], ['새 번호로 물은 줄도', R({cmp: b.added}, 'band')], ['모든 줄이 기대 답과 같습니다', R(TOP, 'underline')]]},
 ]});
