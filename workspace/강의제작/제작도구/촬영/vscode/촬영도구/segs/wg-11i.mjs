// 07편 구간 11i(첫 페이지): 터미널에 python run.py repeat(고친 뒤).
// 시작: wg-11g 끝 화면. 끝: 터미널에 repeat 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11i', page: 0, kind: 'run', guide: 'g3', next: 'wg-11j: 결과 화면 F5',
 cues: [
  {id: 'wg1162', at: 'repeat예요', steps: [[null, cmd('python run.py repeat')], [END, enter], [null, ran()]]},
 ]});
