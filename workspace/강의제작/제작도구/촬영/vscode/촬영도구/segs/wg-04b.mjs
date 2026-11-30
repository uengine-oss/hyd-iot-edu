// 07편 구간 04b(첫 페이지): constraints.cypher의 Asset 줄을 조각마다 읽는다 → 터미널에 python run.py constraints. 찾는 글은 FIND.wg0505 · wg0506(Codex가 쓴 쿼리 글자에 맞춘다).
// 시작: wg-04a 끝. 끝: 터미널에 constraints 출력. 랩 DB: 빈 DB → 유일 제약.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const f = F.wg0506, a = F.wg0505;
export default seg({name: 'wg-04b', page: 0, kind: 'view', guide: 'g1', next: 'wg-04c: 결과 화면 F5',
 cues: [
  {id: 'wg0453', at: '한 줄만 쿼리와 맞대어', steps: [[null, all(open('constraints.cypher', 3), L(a.first, 'band'))], ['맨 앞의 CREATE CONSTRAINT는', LP(a.first, f.create, 'underline', {keep: true})], ['바로 뒤의 낱말은', LP(a.first, f.name)], ['그다음 IF NOT EXISTS는', ED(f.ifnot, 'underline')],
   ['FOR 뒤에는 Asset 레이블이', ED(f.forNode, 'underline')], ['끝의 REQUIRE 뒤에는', ED(f.req, 'underline')], ['종류가 여섯이라', EDL(a.first, a.last, 'band', {faint: true})]]},
  {id: 'wg0454', at: 'python run.py constraints를', steps: [[null, cmd('python run.py constraints')], [END, enter], [null, ran()]]},
 ]});
