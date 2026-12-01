// 07편 구간 09c(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「기대 답과 같음 1/3」 · 사내 품번 줄 같음 · 다른 번호 줄 0줄 · 없는 번호 줄 다름 · 0줄(부탁 ④가 그 줄을 설비 칸 하나로 적어 「없는 열」 카드가 아니라 「다름」으로 뜬다 — 시험 a3 ⑩). 찾는 글은 FIND.wg0953(대조 표 둘째 칸 — expected.csv의 열 이름에 맞춘다).
// 시작: 둘째 페이지에 08c의 결과 화면(설비별 교체 부품), output/result.html = usage. 끝: 같은 화면. 대본 조작 칸의 끝 「Codex 입력칸을 누른다」는 다음 구간(09d)의 쓰면서 말하기가 한다.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const b = F.wg0953;
export default seg({name: 'wg-09c', page: 1, kind: 'result', next: 'wg-09d: 왜 0줄인지 묻기',
 cues: [
  {id: 'wg0953', at: '셋 가운데 한 줄만', before: f5(TITLE.usage), steps: [[null, R(TOP, 'underline')], ['사내 품번으로 물은 줄은 같고', R({cmp: b.same, td: 0}, 'underline')], ['다른 번호로 물은 줄은 0줄', R({cmp: b.rf, td: 0}, 'underline')], ['없는 번호로 물은 줄도 0줄이라', R({cmp: b.none, td: 3}, 'underline')], ['다르다고 떴어요', R({cmp: b.none, td: 0}, 'underline', {keep: true})]]},
 ]});
