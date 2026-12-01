// 07편 구간 03f(첫 페이지): 터미널에 python run.py expected. Codex 부탁 없음.
// 시작: wg-03e 끝(④ 답이 선 화면). 끝: 터미널에 expected 출력 — 다음은 03g(PAGE=1).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-03f', page: 0, kind: 'run', guide: null, next: 'wg-03g: 결과 화면 F5',
 cues: [
  {id: 'wg0357', at: '터미널에서 python run.py expected를', steps: [[null, cmd('python run.py expected')], [END, enter], [null, ran()]]},
 ]});
