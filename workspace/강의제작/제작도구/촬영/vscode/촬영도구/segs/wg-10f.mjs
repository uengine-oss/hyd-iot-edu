// 07편 구간 10f(첫 페이지): 터미널에 python run.py changes(다시).
// 시작: wg-10e 끝. 끝: 터미널에 changes 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-10f', page: 0, kind: 'run', guide: 'g3', next: 'wg-10g: 결과 화면 F5',
 cues: [
  {id: 'wg1058', at: 'changes를 다시 돌려 봅니다', steps: [[null, cmd('python run.py changes')], [END, enter], [null, ran()]]},
 ]});
