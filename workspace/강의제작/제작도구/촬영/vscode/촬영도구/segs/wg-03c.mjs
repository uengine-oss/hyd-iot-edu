// 07편 구간 03c(첫 페이지 — ① 답 보기 + Codex 요청 ②, 리허설은 WG_NOSEND=1): ① 표의 TS1 줄을 sensors.csv에서 열어 맞춰 본다 → 답으로 돌아와 입력칸 → 부탁 ②(2번 정답)를 쓰면서 말하고 보냄(「이어서 2번입니다」에서 구석 글상자 ② 줄 테두리)
//   → 기다리는 동안 3번을 리턴 필터로 묻는 까닭(늘, 「3번은 리턴 필터라는」에서 ③ 줄 테두리) → 답이 설 때까지. 찾는 글은 FIND.wg0355(녹화한 ① 답에 맞춘다).
// 시작: wg-03b 끝(① 답이 선 화면). 끝: ② 답이 선 화면, sensors.csv 탭.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
// 표 테두리는 둔 채 줄을 짚고(바로 이어 짚으면 테두리가 0.4초만 뜬다), 파일은 「열어 볼게요」에서 먼저 연다. 말 끝에 입력칸을 눌러 두어, ② 줄 테두리를 그은 뒤 입력칸으로 화살표가 되돌아가지 않게 한다
const f = F.wg0355;
export default seg({name: 'wg-03c', page: 0, kind: 'ask', guide: null, note: {lines: W.QN_SET, at: W.QN_CORNER}, next: 'wg-03d: ② 답 보기 · 부탁 ③',
 cues: [
  {id: 'wg0355', at: '1번 표에서 TS1 줄을', steps: [[null, X(f.table, 'box', {clipOk: true})], [null, XK(f.row, 'band', {clipOk: true})], ['이 줄 하나만 원자료에서', open('sensors.csv', 2)], ['센서 표에서 HYD-01의 TS1 줄을', L(f.line, 'band')],
   ['이 센서가 붙은 구성 요소와', LP(f.line, f.seat, 'underline', {keep: true})], ['재는 물리량,', LP(f.line, f.qty, 'underline', {keep: true})], ['한계 세 칸이', LP(f.line, f.limit, 'underline', {keep: true})], ['맞게 찾아왔어요', clr], [END, inp]]},
  {id: 'wg0361', at: '이어서 2번입니다', steps: [[null, along('②', [{at: '이어서 2번입니다', do: N(2, 'box')}, ['교체 부품을 원자료에서', '보여 줘.'], ['표는 모델에 있는 구성 요소마다', '이름으로,'], ['부품은 사내 품번으로', '적어 줘.'], ['다른 번호로 적힌 부품은', '바꿔 줘.'], ['부품이 없는 구성 요소는', '남겨 줘.'], ['파일은 이번에도']])]]},
  {id: 'wg0365', at: '3번은 리턴 필터라는', steps: [[null, N(3, 'box')], [END, clr]]},
  {hold: {lines: []}},
 ]});
