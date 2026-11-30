// 07편 구간 08c(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「기대 답과 같음」 · 모터 줄 「없음」 · 사내 품번 줄 하나.
// 시작: 둘째 페이지에 07c의 결과 화면(설비별 센서), output/result.html = parts. 끝: 같은 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const t = F.wg0904;
export default seg({name: 'wg-08c', page: 1, kind: 'result', next: 'wg-09a: 질문 3 첫 조각',
 cues: [
  {id: 'wg0853', at: '2번도 기대 답과 같네요', before: f5(TITLE.parts), steps: [[null, R(t.top, 'underline')], ['모터 줄에는 없음이', R(t.noneChip, 'box')], ['다른 번호로 적혀 있던 부품들도', R(t.fanChip, 'box')]]},   // 말이 8.6초라 「자세히 보기」 표까지 굴려 펴면 강조가 말보다 늦는다 — 같은 값이 맨 위 대조 표의 「답 — 실제」 칸에 있어 거기서 짚는다(원자료에 FB-6205로 적혀 있던 팬 베어링이 사내 품번으로)
 ]});
