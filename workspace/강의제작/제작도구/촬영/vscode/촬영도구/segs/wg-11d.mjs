// 07편 구간 11d(첫 페이지 — Codex 요청 ⑯, 리허설은 WG_NOSEND=1): query.cypher 1번 RETURN 줄 끝의 상태 조각 → Codex 입력칸 → 부탁 ⑯을 쓰면서 말하고 보냄 → 기다리는 동안 보낸 말풍선의 구절을 짚으며 볼 것 둘 → 답이 설 때까지. Codex가 update.cypher를 쓴다.
// 시작: wg-11c 끝(⑮ 답이 선 화면). 끝: ⑯ 답이 다 선 화면. Codex가 애매한 줄을 물어 오면 그 자리에서 답하는 장면을 정한다.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11d', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11e: 짝 표 · update.cypher 읽기',
 cues: [
  {id: 'wg1157', at: 'RETURN 줄 끝에 센서의 상태를', steps: [[null, all(open('query.cypher', 3), ED(F.wg1211.status, 'underline'))], ['이제 수정본을 반영해 달라고', all(W.edLeft, inp)]]},   // RETURN 줄이 길어 상태 조각을 짚느라 옆으로 굴린 편집기를 돌려놓는다(구간 끝 화면은 옆 굴림 0)
  {id: 'wg1167', at: '먼저 수정본의 어느 열이 어느 속성인지', steps: [[null, along('⑯', [['먼저 수정본의 어느 열이 어느 속성인지', '보여 주고,'], ['물어볼 게 없으면 이어서', '써 줘.'], ['식별자로 노드를 찾아서', '고쳐 줘.'], ['설비 코드 같은 값은 쿼리에 직접', '받아 오고,'], ['수로 담을 값은 수로 바꾸고', '건드리지 마.'],
   ['안 쓰는 설비와 떼어 낸 센서는', '적어 줘.'], ['애매한 줄이 있으면 먼저']])]]},
  {id: 'wg1158', at: '새 번호가 이미 있으면', steps: [[null, X('다시 더하지 않게', 'underline')], ['관계를 건드리지 말라고 한 건', X('관계는 건드리지 마', 'underline')], ['짝지은 표가 오면', clr]]},
  {hold: {lines: [], allow: ['update.cypher']}},
 ]});
