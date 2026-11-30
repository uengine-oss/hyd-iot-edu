// 07편 구간 03c(첫 페이지): ① 답 보기 — 1번 표의 TS1 줄을 sensors.csv에서 열어 맞춰 본다 → 3번 표(리턴 필터 · RF-10 · 없는 품번 줄). Codex를 부르지 않는다. 찾는 글은 FIND.wg0355 · wg0356(녹화한 답에 맞춘다).
// 시작: wg-03b 끝(① 답이 선 화면). 끝: sensors.csv가 열린 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const f = F.wg0355, g = F.wg0356;
export default seg({name: 'wg-03c', page: 0, kind: 'view', guide: null, next: 'wg-03d: 부탁 ②',
 cues: [
  {id: 'wg0355', at: '1번 표에서 TS1 줄을', steps: [[null, X(f.table, 'box', {clipOk: true})], [null, X(f.row, 'band', {clipOk: true})], ['센서 표에서 HYD-01의 TS1 줄을', all(open('sensors.csv', 2), L(f.line, 'band'))],
   ['이 센서가 붙은 구성 요소와', LP(f.line, f.seat, 'underline', {keep: true})], ['재는 물리량,', LP(f.line, f.qty, 'underline', {keep: true})], ['한계 세 칸이', LP(f.line, f.limit, 'underline', {keep: true})], ['맞게 찾아왔어요', clr]]},
  {id: 'wg0356', at: '3번에는 리턴 필터를 쓰는', steps: [[null, X(g.table, 'box', {clipOk: true})], ['다른 번호 RF-10으로 물은 줄도', X(g.rf, 'band', {clipOk: true})], ['없는 번호로 물은 줄에는', X(g.none, 'underline', {clipOk: true})]]},
 ]});
