import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, closeFolder, reopenFolder, ask, send, IU, X, XK, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, TOP, TOPS, TITLE, ASK, FIND: F} = W;
const ROWS = P(W.ROWS), SEEK = P(W.SEEK), REL = P(W.REL);
// 07편 구간 07b(첫 페이지): Codex가 쓴 load.cypher의 설비 쿼리를 절마다 읽고, 관계 쿼리가 양 끝을 MERGE로 찾는 것을 짚는다(wg0781 — 녹화 답 R8). 찾는 글은 FIND.wg0704~0714(Codex가 쓴 쿼리에 맞춘다 — 한 줄 쿼리는 옆으로 굴려 짚는다).
// 시작: wg-07a 끝(load.cypher 탭 — Codex가 고친 글이 다시 읽혀 있다). 끝: 같은 화면(편집기 옆 굴림 0).
const a = F.wg0704, b = F.wg0705, c6 = F.wg0706, s = F.wg0707, r = F.wg0710, k = F.wg0711, m = F.wg0712, u = F.wg0714;
const pairs = s.pairs.flatMap((p, i) => [[null, ED(p)], [null, N(i + 1, 'underline', {keep: true})]]);
export default seg({name: 'wg-07b', page: 0, kind: 'view', next: 'wg-07c: 관계 쿼리 고침 부탁',
 cues: [
  {id: 'wg0704', at: '파일에 쿼리가 셋', steps: [[null, tab('load.cypher')], ['맨 위 설비 쿼리부터', L(a.mark, 'underline')], ['달러 표시가 붙은 rows', ED(a.rows, 'box', {line: 'UNWIND'})], ['쿼리를 돌릴 때 run.py가', ROWS.draw('list', 'slot', 'give')]]},
  {id: 'wg0705', at: '그 앞의 UNWIND는', steps: [[null, ED(b.unwind)], ['뒤의 AS row는', ED(b.asRow)], ['명단을 받아서 한 줄씩', ROWS.draw('out', 'r1', 'r2', 'r3', 'r4', 'r5', 'row')]]},
  {id: 'wg0706', at: '그 뒤는 아는 것입니다', steps: [[null, all(ROWS.hide(), ED(c6.merge))], ['Asset 레이블과 아이디 하나만', EDin(c6.merge, c6.label, 'underline')], [null, EDin(c6.merge, c6.key, 'underline')],
   ['속성 이름도 소문자예요', EDin(c6.key, c6.id, 'box')], ['row에 점을 찍고 설비코드라고', EDin(c6.key, c6.val, 'box')]]},
  {id: 'wg0707', at: '마지막의 SET은', steps: [[null, ED(s.set)], ['이름 속성에는 설비명 칸을', ED(s.name, 'box')], ['상태 속성에는', ED(s.status, 'box', {keep: true})],
   ['스키마에 적힌 짝과', note(W.SRC8, {title: 'schema.json — Asset의 source', at: W.SRC8_AT})], ...pairs,
   ['설치일만은 date라는', ED(s.date, 'box')], ['SET 앞을 보면 ON CREATE가', all(noteOff, ED(s.on, 'box'))]]},
  {id: 'wg0708', at: '값을 처음 만들 때만', steps: [[null, L(F.wg0708.line, 'band')], ['그래서 넣는 쿼리에는', note(['넣기 — 없는 것만 채운다', '고치기 — 따로, 수정 쿼리로'], {at: W.SRC8_AT})], [END, noteOff]]},
  {id: 'wg0709', at: '이 쿼리도 한 문장으로', steps: [[null, EDL(F.wg0709.from, F.wg0709.to, 'band')]]},
  {id: 'wg0781', at: '관계 쿼리로 내려가', steps: [[null, EDL(F.wg0781.from, F.wg0781.to, 'band')], ['row 뒤의 a가', ED(F.wg0781.a)], ['b가 끝 쪽', ED(F.wg0781.b, 'underline', {keep: true})],
   ['양 끝 노드를 찾는 두 줄이', ED(F.wg0781.m1, 'box')], [null, ED(F.wg0781.m2, 'box', {keep: true})]]},
 ]});
