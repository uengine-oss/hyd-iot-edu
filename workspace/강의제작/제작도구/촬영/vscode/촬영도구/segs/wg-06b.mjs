// 07편 구간 06b(첫 페이지): load.cypher의 쿼리 셋을 읽는다(설비 쿼리의 $rows · UNWIND · MERGE · ON CREATE SET · date → 관계 쿼리의 MATCH · 화살표 머리 · 번호를 남기는 줄 · 쿼리 차례) → 터미널에 python run.py load.
// 시작: wg-06a 끝(⑦ 답이 선 화면). 끝: 터미널에 load 출력. 랩 DB: 유일 제약 → 적재. 찾는 글은 FIND.wg0704 ~ wg0714 — Codex가 쓴 쿼리 글자에 맞춘다(대본 「Codex 답에 맞출 큐」).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-06b', page: 0, kind: 'view', guide: 'g1', next: 'wg-06c: 결과 화면 F5',
 cues: [
  {id: 'wg0654', at: '파일에 쿼리가 셋', steps: [[null, open('load.cypher', 3)], ['맨 위 설비 쿼리부터 보죠', EDL(F.wg0709.from, F.wg0709.to, 'band')], ['첫 줄에 달러 표시가 붙은 rows', ED(F.wg0704.rows, 'underline', {keep: true, after: F.wg0709.from})]]},
  {id: 'wg0655', at: 'rows 앞에 있는 UNWIND는', steps: [[null, ED(F.wg0705.unwind, 'underline')], ['뒤의 AS row는', ED(F.wg0705.asRow, 'underline')], ['다음 줄 MERGE의 괄호에는', ED(F.wg0706.merge, 'underline')], ['id의 값으로는 row 뒤에 대괄호를', ED(F.wg0706.val, 'underline')]]},
  {id: 'wg0656', at: '그 아래 ON CREATE SET은', steps: [[null, ED(F.wg0707.on, 'underline')], ['등호마다 왼쪽이 그래프의 속성', ED(F.wg0707.name, 'underline')], ['status 속성에는 상태 칸을', ED(F.wg0707.status, 'underline')], ['설치일은 date로 감싸서', ED(F.wg0707.date, 'underline')]]},
  {id: 'wg0657', at: '아래 두 관계 쿼리는', steps: [[null, EDL(F.wg0710.m1, F.wg0710.m2, 'band')], ['화살표 머리는 설비에서 구성 요소 쪽으로', EDin(F.wg0712.merge, F.wg0712.head, 'underline')], ['셋째 쿼리는 둘째와 꼴이 같고', ED(F.wg0714.rel, 'underline')],
   ['끝에 원자료에 적혀 있던 번호를', ED(F.wg0714.set, 'underline')], ['노드를 넣는 쿼리가 맨 위에', all(...F.wg0713.marks.map((m, i) => L(m, 'underline', {keep: i > 0})))]]},
  {id: 'wg0658', at: 'python run.py load입니다', steps: [[null, cmd('python run.py load')], [END, enter], [null, ran()]]},
 ]});
