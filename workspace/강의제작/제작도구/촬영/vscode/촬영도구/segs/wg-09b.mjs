// 07편 구간 09b(첫 페이지): query.cypher 3번 쿼리(첫 조각) — 왼쪽을 보는 화살표 머리 둘 → 터미널에 python run.py usage. 찾는 글은 FIND.wg1002.
// 시작: wg-09a 끝. 끝: 터미널에 usage 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const a = F.wg1002;
export default seg({name: 'wg-09b', page: 0, kind: 'view', guide: 'g2', next: 'wg-09c: 결과 화면 F5',
 cues: [
  {id: 'wg0952', at: '짧은 쿼리가 왔네요', steps: [[null, all(tab('query.cypher'), EDL(a.from, a.to, 'band'))], ['맨 끝 부품 괄호에', ED(a.part, 'underline')], ['화살표 머리 방향만', ED(a.heads[1], 'underline', {after: a.after})], [null, ED(a.heads[0], 'underline', {after: a.after, keep: true})], ['usage로 돌려 볼게요', cmd('python run.py usage')], [END, enter], [null, ran()]]},
 ]});
