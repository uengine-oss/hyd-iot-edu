import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, closeFolder, reopenFolder, ask, send, IU, X, XK, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, TOP, TOPS, TITLE, ASK, FIND: F} = W;
// 07편 구간 07d(첫 페이지): R9로 MATCH로 고친 관계 쿼리 둘을 절마다 읽고 python run.py load. 찾는 글은 FIND.wg0710~0714(녹화 답 R9에 맞춘다).
// 시작: wg-07c 끝(load.cypher 탭 — Codex가 고친 글이 다시 읽혀 있다). 끝: 터미널에 load 출력. 랩 DB: 유일 제약 → 넣음.
const ROWS = P(W.ROWS), SEEK = P(W.SEEK), REL = P(W.REL);
const a = F.wg0704, b = F.wg0705, c6 = F.wg0706, s = F.wg0707, r = F.wg0710, k = F.wg0711, m = F.wg0712, u = F.wg0714;
const pairs = s.pairs.flatMap((p, i) => [[null, ED(p)], [null, N(i + 1, 'underline', {keep: true})]]);
export default seg({name: 'wg-07d', page: 0, kind: 'view', next: 'wg-07e: 결과 화면 F5',
 cues: [
  {id: 'wg0710', at: '바뀐 관계 쿼리를', steps: [[null, EDL(r.from, r.to, 'band')], ['양 끝을 찾는 두 줄이', ED(r.match, 'box')], [null, ED(r.match2, 'box', {keep: true})], ['화살표를 긋는 아래 줄은', ED(r.rel)]]},
  {id: 'wg0711', at: '괄호마다 아이디 앞에', steps: [[null, EDin(k.la, k.a, 'box')], [null, EDin(k.lb, k.b, 'box', {keep: true})], ['아이디만 적어도 찾기는', SEEK.draw('scan')], ['레이블을 같이 적어 주면', SEEK.draw('seek')], [END, SEEK.hide()]]},
  {id: 'wg0712', at: '양 끝을 찾았으면 MERGE가', steps: [[null, ED(m.merge)], ['화살표 머리가', EDin(m.merge, m.head, 'box')], ['그림과 같은 방향', all(REL.show(...W.REL_ALL), PE('has'))], ['그러니까 이 관계 쿼리는', EDL(r.from, r.to, 'band')], [END, REL.hide()]]},
  {id: 'wg0713', at: '이 쿼리가 설비 쿼리보다', steps: [[null, L(F.wg0713.marks[1], 'underline')], ['쿼리는 위에서부터 차례로', L(F.wg0713.marks[0], 'underline')], [null, L(F.wg0713.marks[1], 'underline', {keep: true})], [null, L(F.wg0713.marks[2], 'underline', {keep: true})]]},
  {id: 'wg0714', at: '세 번째 쿼리도 꼴은', steps: [[null, EDL(u.from, u.to, 'band')], ['구성 요소와 부품을 찾아서', EDin(u.la, u.a, 'underline')], [null, EDin(u.lb, u.b, 'underline', {keep: true})], ['USES_PART 화살표를', ED(u.rel)],
   ['다른 곳은 끝에 붙은 ON CREATE SET', ED(u.set, 'box')], ['같은 팬 베어링을', open('components.csv', 2)], [null, LP(u.l3, u.p3)], [null, LP(u.l12, u.p12, 'underline', {keep: true})], ['그런데 이 글자는', closeTab('components.csv')],
   ['한 문장으로 하면', EDL(u.from, u.to, 'band')]]},
  {id: 'wg0715', at: '넣는 명령은 load', steps: [[null, cmd('python run.py load')], [END, enter], [null, ran()]]},
 ]});
