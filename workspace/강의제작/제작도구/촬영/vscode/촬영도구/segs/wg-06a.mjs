// 07편 구간 06a(첫 페이지 — Codex 요청 ⑦, 리허설은 WG_NOSEND=1): Codex 입력칸 → 부탁 ⑦을 쓰면서 말하고 보냄 → 기다리는 동안 보낸 말풍선의 구절(처음 만들 때만 · 레이블이랑 식별자로 · 원자료에 적힌 번호도)을 짚으며 까닭 → 답이 설 때까지. Codex가 load.cypher를 쓴다.
// 시작: wg-05b 끝 화면. 끝: ⑦ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-06a', page: 0, kind: 'ask', guide: 'g1', next: 'wg-06b: load.cypher 읽기',
 cues: [
  {id: 'wg0651', at: '방금 실험에서 정한', steps: [[null, inp]]},
  {id: 'wg0662', at: '다시 돌려도 늘어나지 않게', steps: [[null, along('⑦', [['다시 돌려도 늘어나지 않게', '없을 때만 만들고,'], ['나머지 값은 처음 만들 때만', '넣어 줘.'], ['어느 열을 어느 속성에', '해 줘.'], ['관계는 양 끝을 레이블과', '건너뛰어 줘.'], ['구성 요소와 부품의 관계에는', '같이 넣고,'], ['설치일은 날짜로', '날짜로 넣어 줘.'], ['쿼리마다 위에는 넣을 것이라는', '그대로 적어 줘.'], ['끝으로 노드 쿼리를']])]]},
  {id: 'wg0652', at: '방금 말한 덮어쓰기는', steps: [[null, X('처음 만들 때만', 'underline')]]},
  {id: 'wg0653', at: '레이블을 같이 적게 한 건', steps: [[null, X('레이블이랑 식별자로', 'underline')], ['원자료에 적힌 번호는 부품 노드가 아니라', X('원자료에 적힌 번호도', 'underline')]]},
  {hold: {lines: [], allow: ['load.cypher']}},
 ]});
