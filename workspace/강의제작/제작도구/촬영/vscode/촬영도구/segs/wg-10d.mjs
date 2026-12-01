// 07편 구간 10d(첫 페이지): ⑬ 답의 견줌 표(설비 두 줄 · 센서 두 줄 · 센서를 남길 때 줄의 스키마 칸 · 맨 아래 추천) → 강사가 고른다 → Codex 입력칸. 찾는 글은 FIND.wg1055(녹화한 답의 견줌 · 추천에 맞춘다).
// 대본 「Codex 답에 맞출 큐」: wg1055 끝 문장(추천)과 wg1056 첫 문장(「저도 둘 다 남기겠습니다」)은 녹화한 추천에 맞춘다 — 시험 셋 가운데 둘(a3 · f2)이 「VS1은 지금 연결에서 떼어 내고 이력은 따로」 쪽으로 추천했다. wg1056 음성은 그 답을 본 뒤에 산다.
// 시작: wg-10c 끝(⑬ 답이 선 화면). 끝: 입력 초점 Codex.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const m = F.wg1055;
export default seg({name: 'wg-10d', page: 0, kind: 'view', guide: 'g3', next: 'wg-10e: 결정 적기 부탁',
 cues: [
  {id: 'wg1055', at: '답을 보면, 남길 경우', steps: [[null, X(m.table, 'box', {clipOk: true})], ['HYD-07은 리턴 필터를', XK(m.keepA, 'band', {clipOk: true})], ['지우면 HYD-07 줄이', XK(m.dropA, 'band', {clipOk: true})],
   ['센서는 남기면', X(m.keepS, 'band', {clipOk: true})], ['지우면 센서가 하나', XK(m.dropS, 'band', {clipOk: true})], ['센서를 상태로 남기려면', XR(m.schema, m.keepS, 'underline')], ['Codex의 추천은', all(XL(m.keepS), X(m.pick, 'underline', {clipOk: true}))]]},   // 「스키마에 더 정할 것」은 넷째 칸이라 칸 밖 — 표를 옆으로 굴려 짚고 추천 앞에서 되돌린다(r1201f-wg10c 답, 리허설 d1201f-wg10d)
  {id: 'wg1056', at: '이유는 아까 본 수정본에', steps: [[END, inp]]},
 ]});
