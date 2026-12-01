// 07편 구간 03d(첫 페이지 — ② 답 보기 + Codex 요청 ③, 리허설은 WG_NOSEND=1): ② 표(쿨러 팬 · 구동 모터 줄 · 「없음」) → 입력칸 → 부탁 ③(3번 정답)을 쓰면서 말하고 보냄(「마지막 3번은」에서 구석 글상자 ③ 줄 테두리)
//   → 기다리는 동안 RF-10 줄 · 없는 번호 줄을 적게 한 까닭(늘, 큐 끝에서 구석 글상자를 걷는다) → 답이 설 때까지. 찾는 글은 FIND.wg0362(녹화한 ② 답에 맞춘다 — 대본 「Codex 답에 맞출 큐」).
// 시작: wg-03c 끝(② 답이 선 화면). 끝: ③ 답이 선 화면, 글상자 없음.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const g = F.wg0362;
export default seg({name: 'wg-03d', page: 0, kind: 'ask', guide: null, note: {lines: W.QN_SET, at: W.QN_CORNER}, next: 'wg-03e: ③ 답 보기 · 부탁 ④',
 cues: [
  {id: 'wg0362', at: '2번 표도 왔네요', steps: [[null, X(g.table, 'box', {clipOk: true})], ['쿨러 팬,', XK(g.fan, 'band', {clipOk: true})], ['구동 모터처럼', XK(g.motor, 'band', {clipOk: true})], ['구동 모터 줄에는', X(g.none, 'underline', {clipOk: true})], [END, inp]]},
  {id: 'wg0363', at: '마지막 3번은', steps: [[null, along('③', [{at: '마지막 3번은', do: N(3, 'box')}, ['리턴 필터로 묻습니다', '묻는 질문이야.'], ['사내 품번으로 물을 때', '나와야 해.'], ['줄마다 설비를 상태와', '다 적고,'], ['없는 번호 줄에는', '적어 줘.'], ['수정본을 반영하기 전 답으로']])]]},
  {id: 'wg0354', at: 'RF-10으로 물은 줄을', steps: [[END, noteOff]]},
  {hold: {lines: []}},
 ]});
