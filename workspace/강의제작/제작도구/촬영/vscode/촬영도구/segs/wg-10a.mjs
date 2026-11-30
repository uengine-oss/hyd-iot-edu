// 07편 구간 10a(첫 페이지): 길잡이 ③ 칸 → 터미널에 python run.py changes.
// 시작: wg-09f 끝 화면. 끝: 터미널에 changes 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const GD = P(W.GUIDE);
export default seg({name: 'wg-10a', page: 0, kind: 'run', guide: 'g2', next: 'wg-10b: 결과 화면 F5',
 cues: [
  {id: 'wg1051', at: '이제 남은 칸은 하나', steps: [[null, GD.ring('g3')], ['changes로 무엇이 들었는지부터', cmd('python run.py changes')], [END, enter], [null, ran()]]},
 ]});
