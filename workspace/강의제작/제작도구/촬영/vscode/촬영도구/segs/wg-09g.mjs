// 07편 구간 09g(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「기대 답과 같음」 · 없는 품번 줄 · HYD-07의 상태 칸(예비(보관)).
// 시작: 둘째 페이지에 09c의 결과 화면(부품의 사용 설비), output/result.html = usage(넓힌 쿼리). 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const b = F.wg0953;
export default seg({name: 'wg-09g', page: 1, kind: 'result', next: 'wg-10a: 수정본 살펴보기',
 cues: [
  {id: 'wg0956', at: '이번에는 모든 줄이', before: f5(TITLE.usage), steps: [[null, R(TOP, 'underline')], ['없는 번호로 물은 줄에는', R({cmp: b.none}, 'underline')], ['HYD-07의 상태가 예비, 보관으로', R({cmp: b.same, td: 3, css: '.chip', has: b.h07}, 'box')]]},
 ]});
