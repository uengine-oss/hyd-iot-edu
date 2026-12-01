// 07편 구간 11e(첫 페이지 — ⑱ 답 보기 + Codex 요청 ⑲, 리허설은 WG_NOSEND=1): query.cypher 1번 RETURN 줄 끝의 상태 조각 → Codex 입력칸 → 부탁 ⑲(수정본의 열 일곱이 모델의 어느 속성인지 표 하나)를 쓰면서 말하고 보냄
//   → 기다리는 동안(둘 다 늘) 짝 표에서 볼 것 · 다음 부탁에 붙일 조건 둘 → 답이 설 때까지. 파일은 쓰지 않는다. 찾는 글은 FIND.wg1211.
// 시작: wg-11d 끝(⑱ 답이 선 화면). 끝: ⑲ 답이 다 선 화면, query.cypher 탭(옆 굴림 0).
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-11e', page: 0, kind: 'ask', guide: 'g3', next: 'wg-11f: 짝 표 보기 · 부탁 ⑳',
 cues: [
  {id: 'wg1157', at: 'RETURN 줄 끝에 센서의 상태를', steps: [[null, all(open('query.cypher', 3), ED(F.wg1211.status, 'underline'))], ['이제 수정본을 반영해 달라고', all(W.edLeft, inp)]]},   // RETURN 줄이 길어 상태 조각을 짚느라 옆으로 굴린 편집기를 돌려놓는다(구간 끝 화면은 옆 굴림 0)
  {id: 'wg1169', at: '쿼리를 받기 전에', steps: [[null, along('⑲', [['쿼리를 받기 전에', '반영할 거야.'], ['노드를 찾는 설비코드', '보여 줘.'], ['칸은 파일과 열 이름', '적어 줘.'], ['아직 파일은 고치지']])]]},
  {id: 'wg1170'},
  {id: 'wg1174'},
  {hold: {lines: []}},
 ]});
