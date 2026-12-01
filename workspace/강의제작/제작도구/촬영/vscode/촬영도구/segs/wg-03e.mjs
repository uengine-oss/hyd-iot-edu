// 07편 구간 03e(첫 페이지 — ③ 답 보기 + Codex 요청 ④, 리허설은 WG_NOSEND=1): ③ 표(사내 품번 줄 · RF-10 줄 · 없는 품번 줄) → 부탁 ④(기대 답으로 받아 expected.csv에 적기)를 쓰면서 말하고 보냄
//   → 기다리는 동안 유일 제약 예고 · 제약을 두 번 돌려도 되게 하는 까닭(둘 다 늘) → 답이 설 때까지. Codex가 expected.csv를 쓴다. 찾는 글은 FIND.wg0356(녹화한 ③ 답에 맞춘다).
// 시작: wg-03d 끝(③ 답이 선 화면). 끝: ④ 답이 다 선 화면.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const h = F.wg0356;
export default seg({name: 'wg-03e', page: 0, kind: 'ask', guide: null, next: 'wg-03f: python run.py expected',
 cues: [
  {id: 'wg0356', at: '3번에는 리턴 필터를 쓰는', steps: [[null, X(h.table, 'box', {clipOk: true})], ['HYD-01부터 04까지', XK(h.same, 'band', {clipOk: true})], ['다른 번호 RF-10으로 물은 줄도', XK(h.rf, 'band', {clipOk: true})], ['없는 번호로 물은 줄에는', X(h.none, 'underline', {clipOk: true})]]},
  {id: 'wg0359', at: '기대 답으로 받겠다고', steps: [[null, along('④', [['기대 답으로 받겠다고', '받을게.'], ['expected 파일을 먼저 열어 보고', '적어 줘.'], ['1번은 세 줄로', '세 줄로 적고,'], ['칸에는 오일 쿨러는', '다 적어 줘.'], ['2번은 구성 요소와 사내 품번을', '적어 줘.'], ['다만 없는 번호 줄은']])]]},
  {id: 'wg0360'},
  {id: 'wg0366'},
  {hold: {lines: [], allow: ['expected.csv']}},
 ]});
