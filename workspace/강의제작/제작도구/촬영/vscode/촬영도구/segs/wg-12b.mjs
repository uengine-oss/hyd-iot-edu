// 07편 구간 12b(둘째 페이지 — PAGE=1): 결과 화면 F5(말 앞) — 「구조 검사 통과」 → 오늘 할 일 세 칸과 우리 몫 줄을 다시 띄워 그 줄의 구절마다 밑줄 → 자기 말로 설명해 보기 → 맺는 말(그림을 걷고 결과 화면으로 끝).
// 시작: 둘째 페이지에 11n의 결과 화면(부품의 사용 설비), output/result.html = check. 끝: 구조 검사 결과 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const THREE = P(W.THREE);
export default seg({name: 'wg-12b', page: 1, kind: 'result', next: '(끝)',
 cues: [
  {id: 'wg1254', at: '구조 검사 통과입니다', before: f5(TITLE.check), steps: [[null, R(TOP, 'underline')]]},
  // 말이 세는 셋은 우리 몫(mine 줄)이라 칸이 아니라 그 줄의 구절을 쌓아 짚는다(디테일 그림 판정 07 2번)
  {id: 'wg1255', at: '오늘 쿼리는 처음부터 끝까지', steps: [[null, THREE.show('s1', 's2', 's3', 'mine')], ['조건을 정해서 시켰죠', E({pen: 'mine'}, 'underline', {phrase: '정해서 시키고', keep: true})],
   ['돌리기 전에 읽었고', E({pen: 'mine'}, 'underline', {phrase: '읽고', keep: true})], ['돌린 뒤에는 개수와', E({pen: 'mine'}, 'underline', {phrase: '맞춰 본다', keep: true})]]},
  {id: 'wg1256'},
  {id: 'wg1257', at: '이렇게 해서 설비 바탕을', steps: [[null, all(clr, THREE.hide())]]},
 ]});
