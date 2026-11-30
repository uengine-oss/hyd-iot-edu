// 07편 구간 06c(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 막대 짝 · 「값과 관계의 방향도 모델 파일과 같음」 · 「식별자로 바로 찾음」 카드.
// 시작: 둘째 페이지에 05c의 결과 화면(넣기 전 실험), output/result.html = load. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const u = F.wg0716;
export default seg({name: 'wg-06c', page: 1, kind: 'result', next: 'wg-06d: python run.py repeat',
 cues: [
  {id: 'wg0659', at: '모델 파일과 랩 DB의 막대가', before: f5(TITLE.load), steps: [[null, R(u.bars, 'box')], ['맨 위 줄에는 값과 관계의 방향도', R(TOPS(u.same), 'underline')], ['아래 카드에는 우리가 받은 쿼리 셋이', R({sec: u.seek, css: '.cards'}, 'box')]]},
 ]});
