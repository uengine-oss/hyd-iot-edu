// 07편 구간 06b(첫 페이지): load.cypher의 쿼리 셋을 읽는다(설비 쿼리의 $rows · UNWIND · MERGE · ON CREATE SET · date → 관계 쿼리의 MATCH · 화살표 머리 · 번호를 남기는 줄 · 쿼리 차례) → 터미널에 python run.py load.
// 시작: wg-06a 끝. 끝: 터미널에 load 출력. 랩 DB: 유일 제약 → 적재. 찾는 글은 FIND.wg0704 ~ wg0714 — Codex가 쓴 쿼리 글자에 맞춘다(대본 「Codex 답에 맞출 큐」).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const TERM681 = ['app/features/load.cypher:12', 'HAS_COMPONENT'];   // 터미널에 찍힌 멈춘 까닭 줄에서 짚을 글(그 take의 터미널 줄에 맞춘다)
export default seg({name: 'wg-06b', page: 0, kind: 'view', guide: 'g1', next: 'wg-06c: 결과 화면 F5',
 cues: [
  {id: 'wg0654', at: '파일에 쿼리가 셋', steps: [[null, open('load.cypher', 3)], ['맨 위 설비 쿼리부터 보죠', EDL(F.wg0709.from, F.wg0709.to, 'band')], ['첫 줄에 달러 표시가 붙은 rows', ED(F.wg0704.rows, 'underline', {keep: true})]]},
  {id: 'wg0655', at: 'rows 앞에 있는 UNWIND는', steps: [[null, ED(F.wg0705.unwind, 'underline')], ['뒤의 AS row는', ED(F.wg0705.asRow, 'underline')], ['다음 줄 MERGE의 괄호에는', ED(F.wg0706.merge, 'underline')], ['id의 값으로는 row에 점을 찍고', ED(F.wg0706.val, 'underline')]]},
  {id: 'wg0656', at: '그 아래 ON CREATE SET은', steps: [[null, ED(F.wg0707.on, 'underline')], ['등호마다 왼쪽이 그래프의 속성', ED(F.wg0707.name, 'underline')], ['status 속성에는 상태 칸을', ED(F.wg0707.status, 'underline')], ['설치일은 date로 감싸서', ED(F.wg0707.date, 'underline')]]},
  {id: 'wg0657', at: '아래 두 관계 쿼리는', steps: [[null, ED(F.wg0710.match, 'band')], ['화살표 머리는 설비에서 구성 요소 쪽으로', EDin(F.wg0712.merge, F.wg0712.head, 'underline')], ['셋째 쿼리는 둘째와 꼴이 같고', ED(F.wg0714.rel, 'underline')],
   ['끝에 원자료에 적혀 있던 번호를', ED(F.wg0714.set, 'underline')], ['노드를 넣는 쿼리가 맨 위에', all(...F.wg0713.marks.map((m, i) => L(m, 'underline', {keep: i > 0})))]]},
  {id: 'wg0658', at: 'python run.py load입니다', steps: [[null, cmd('python run.py load')], [END, enter], [null, ran()]]},
  // 녹화에서 더한 장면(r1130-wg06ab의 답이 「넣을 것」 줄을 우리말로 적어 load가 멈췄다): 까닭을 읽고 → 그 부분만 다시 부탁 ⑰ → 고친 줄 확인 → load 다시. take는 WG_UNTIL=wg0658 / WG_FROM=wg0681 WG_UNTIL=wg0683 / WG_FROM=wg0684로 나눠 찍는다
  {id: 'wg0681', at: '확인 필요라고 나오면서', steps: [[null, T('확인 필요', 'underline')], ['12행, 쿼리 바로 위에', T(TERM681[0], 'underline')], ['괄호 안을 보면', T(TERM681[1], 'underline')], ['그런데 Codex는 그 줄에', L(F.wg0713.marks[1], 'band')]]},
  {id: 'wg0682', at: 'load를 돌렸더니 12행에서', steps: [[null, along('⑰', [['load를 돌렸더니 12행에서', '멈췄어.'], ['넣을 것 줄에는 종류나 관계 이름을', '적어야 한대.'], ['관계 두 줄만 관계 이름으로', '고쳐 줘.'], ['쿼리는 건드리지 말라고요']])]]},
  {id: 'wg0683'},
  {hold: {lines: [], allow: ['load.cypher']}},
  {id: 'wg0684', at: '주석 두 줄이', steps: [[null, L(F.wg0713.fixed[0], 'underline')], [null, L(F.wg0713.fixed[1], 'underline', {keep: true})], ['이제 load를 다시', cmd('python run.py load')], [END, enter], [null, ran()]]},
 ]});
