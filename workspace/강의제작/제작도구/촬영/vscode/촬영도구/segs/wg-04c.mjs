// 07편 구간 04c(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 종류마다 걸린 자물쇠 · 「거절」 카드.
// 시작: 둘째 페이지에 03f의 결과 화면(기대 답), output/result.html = constraints. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const g = F.wg0508;
export default seg({name: 'wg-04c', page: 1, kind: 'result', next: 'wg-05a: 넣기 전 실험',
 cues: [
  {id: 'wg0455', at: '종류마다 자물쇠가', before: f5(TITLE.constraints), steps: [[null, R(g.top, 'underline')], ['제약이 정말 막아 주는지는', R({sec: g.sec, css: '.cards'}, 'band')], ['같은 식별자로 노드를 두 번', R({sec: g.sec, card: g.card, css: 'li .chip'}, 'box')]]},
 ]});
