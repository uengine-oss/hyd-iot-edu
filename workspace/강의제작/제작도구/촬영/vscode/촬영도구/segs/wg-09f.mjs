// 07편 구간 09f(첫 페이지): 넓힌 3번 쿼리 — WHERE 줄 · OR · OPTIONAL MATCH · CASE → 터미널에 python run.py usage. 찾는 글은 FIND.wg1007.
// 시작: wg-09e 끝. 끝: 터미널에 usage 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const w7 = F.wg1007;
export default seg({name: 'wg-09f', page: 0, kind: 'view', guide: 'g2', next: 'wg-09g: 결과 화면 F5',
 cues: [
  {id: 'wg0955', at: '달라진 줄을 보죠', steps: [[null, all(tab('query.cypher'), ED(w7.where, 'band'))], ['그 안에 OR가 있습니다', ED(w7.or, 'underline')], ['또 그 줄 맨 앞에 OPTIONAL이', ED(w7.opt, 'underline')], ['그 줄에 CASE가', ED(w7.when, 'underline')], ['다시 usage예요', cmd('python run.py usage')], [END, enter], [null, ran()]]},
 ]});
