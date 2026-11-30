// 07편 구간 12a(첫 페이지): 터미널에 python run.py export → output 폴더 → python run.py check.
// 시작: wg-11k 끝 화면. 끝: 터미널에 check 출력. 대본의 「output의 파일 둘(띠)」은 export가 쓰는 output/graph.json · schema.json이다(랩 actions.py export).
// 3장에서 편 data를 먼저 접는다 — 펴 둔 채면 output의 파일 줄이 탐색기 아래로 밀려 왼쪽 아래 길잡이에 가려졌다(리허설 rh30-wg12a).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-12a', page: 0, kind: 'run', guide: 'g3', next: 'wg-12b: 결과 화면 F5 · 맺는 말',
 cues: [
  {id: 'wg1253', at: 'export로 꺼냅니다', steps: [[null, cmd('python run.py export')], [null, enter], [null, ran({after: 200})], ['output 폴더에 파일 두 개가', all(fold('data', 1), unfold('output', 1), XE('graph.json', 2, 'band'), XE('schema.json', 2, 'band', {keep: true}))], ['check로 검증합니다', cmd('python run.py check')], [END, enter], [null, ran()]]},
 ]});
