// 07편 구간 12a(첫 페이지): 터미널에 python run.py export → output 폴더 → python run.py check.
// 시작: wg-11k 끝 화면. 끝: 터미널에 check 출력. 대본의 「output의 파일 둘(띠)」은 export가 쓰는 파일 이름을 리허설에서 보고 XE로 맞춘다(지금은 output 폴더에 테두리).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-12a', page: 0, kind: 'run', guide: 'g3', next: 'wg-12b: 결과 화면 F5 · 맺는 말',
 cues: [
  {id: 'wg1253', at: 'export로 꺼냅니다', steps: [[null, cmd('python run.py export')], [null, enter], [null, ran({after: 200})], ['output 폴더에 파일 두 개가', all(unfold('output', 1), XE('output', 1, 'box'))], ['check로 검사합니다', cmd('python run.py check')], [END, enter], [null, ran()]]},
 ]});
