// 07편 구간 08b(첫 페이지): query.cypher 2번 쿼리 — OPTIONAL MATCH · coalesce → 터미널에 python run.py parts. 찾는 글은 FIND.wg0902 · wg0903(「없음」을 넣는 꼴이 coalesce가 아니면 그 꼴로 — 대본 「Codex 답에 맞출 큐」).
// 시작: wg-08a 끝. 끝: 터미널에 parts 출력.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
const y = F.wg0902, z = F.wg0903;
export default seg({name: 'wg-08b', page: 0, kind: 'view', guide: 'g2', next: 'wg-08c: 결과 화면 F5',
 cues: [
  {id: 'wg0852', at: '1번 쿼리와 달라진 줄만', steps: [[null, all(tab('query.cypher'), EDL(z.from, z.to, 'band'))], ['앞에 OPTIONAL이 붙어', ED(y.opt, 'underline')], ['그 아래 RETURN의 coalesce는', ED(z.co, 'underline')], ['parts로 돌립니다', cmd('python run.py parts')], ['설계 랩의 parts와', enter], [null, ran()]]},
 ]});
