// 07편 구간 07b(첫 페이지): query.cypher 1번 쿼리 — MATCH 줄 · 화살표 머리 셋 · $ 자리 → 터미널에 python run.py sensors. 찾는 글은 FIND.wg0802(Codex가 쓴 쿼리 글자에 맞춘다).
// 시작: wg-07a 끝. 끝: 터미널에 sensors 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const v = F.wg0802;
export default seg({name: 'wg-07b', page: 0, kind: 'view', guide: 'g2', next: 'wg-07c: 결과 화면 F5',
 cues: [
  {id: 'wg0753', at: '쿼리가 왔습니다', steps: [[null, all(open('query.cypher', 3), ED(v.match, 'band'))], ['설비에서 구성 요소로,', ED(v.rels[0], 'underline')], ['구성 요소에서 센서로,', ED(v.rels[1], 'underline', {keep: true})], ['센서에서 물리량으로요', ED(v.rels[2], 'underline', {keep: true})],
   ['달러 표시가 붙은 빈자리를', ED(v.slot, 'underline')], ['sensors로 돌려 볼게요', cmd('python run.py sensors')], [END, enter], [null, ran()]]},
 ]});
