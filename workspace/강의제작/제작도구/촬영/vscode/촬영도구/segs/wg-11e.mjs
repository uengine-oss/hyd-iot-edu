// 07편 구간 11e(첫 페이지): ⑯ 답의 짝 표(설비코드 · 설비명 · 상태) → update.cypher의 설비 수정 쿼리(MATCH · SET) → 터미널에 python run.py update. 찾는 글은 FIND.wg1215 · wg1216(녹화한 답 · 쿼리 글자에 맞춘다).
// 시작: wg-11d 끝. 끝: 터미널에 update 출력. 랩 DB: 적재 → 수정본 반영.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const t = F.wg1215, q = F.wg1216;
export default seg({name: 'wg-11e', page: 0, kind: 'view', guide: 'g3', next: 'wg-11f: 결과 화면 F5',
 cues: [
  {id: 'wg1159', at: '짝지은 표가 먼저 왔네요', steps: [[null, X(t.table, 'box', {clipOk: true})], ['설비코드 열은 설비 노드를', XR(t.id, t.eq)], ['설비명은 name으로', XR(t.name, t.eq)], ['상태는 status로', XR(t.status, t.eq)],
   ['쿼리는 설비 수정 줄을 받는', all(XL(t.eq), open('update.cypher', 3), L(q.marks[0], 'band'))], ['Asset을 MATCH로 찾고', ED('MATCH', 'underline', {after: q.marks[0]})], ['SET으로 수정본의 값을', ED(q.set, 'underline')]]},
  {id: 'wg1160', at: 'update로 돌려 봅니다', steps: [[null, cmd('python run.py update')], [END, enter], [null, ran()]]},
 ]});
