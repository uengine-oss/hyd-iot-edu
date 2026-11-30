// 07편 구간 11e(첫 페이지): ⑯ 답의 짝 표(설비코드 · 설비명 · 상태) → update.cypher의 설비 수정 쿼리(MATCH · SET) → 터미널에 python run.py update. 찾는 글은 FIND.wg1215 · wg1216(녹화한 답 · 쿼리 글자에 맞춘다).
// 시작: wg-11d 끝. 끝: 터미널에 update 출력. 랩 DB: 적재 → 수정본 반영.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const t = F.wg1215, q = F.wg1216;
export default seg({name: 'wg-11e', page: 0, kind: 'view', guide: 'g3', next: 'wg-11f: 결과 화면 F5',
 cues: [
  {id: 'wg1159', at: '짝지은 표가 먼저 왔네요', steps: [[null, X(t.table, 'box', {clipOk: true})], ['설비코드 열로 설비 노드를', X(t.id, 'underline', {clipOk: true})], ['설비명 열과 상태 열은', X(t.name, 'underline', {clipOk: true})], [null, XK(t.status, 'underline', {clipOk: true})],
   ['설비를 고치는 쿼리', all(open('update.cypher', 3), L(q.marks[0], 'band'))], ['Asset을 MATCH로 찾습니다', ED(q.match, 'underline')], ['끝의 SET만 보면', ED(q.set, 'underline')], [null, ED(q.set2, 'underline', {keep: true})], ['앞에 붙은 FOREACH와 CASE는', ED(q.each, 'underline')]]},
  {id: 'wg1160', at: 'python run.py update로', steps: [[null, cmd('python run.py update')], [END, enter], [null, ran()]]},
 ]});
