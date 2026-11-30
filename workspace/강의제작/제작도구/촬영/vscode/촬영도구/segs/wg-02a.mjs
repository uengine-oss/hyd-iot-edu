// 07편 구간 02a(첫 페이지): features 폴더를 짚고 첫 python run.py — 결과 줄이 뜬 직후 0.7초에 끝낸다(다음 구간 02b가 저절로 열린 결과 화면처럼 잇는다 — 촬영준비 길 6).
// 시작: wg-01 끝. output/이 없어야 한다(첫 실행만 결과 화면을 띄운다). 끝: 터미널에 「결과: output/result.html」.
import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, along, inp, send, IU, X, XK, XR, XL, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, pause, TOP, TOPS, TITLE, FIND: F} = W;
export default seg({name: 'wg-02a', page: 0, kind: 'run', guide: null, next: 'wg-02b: 결과 화면(PAGE=1)',
 check: async (c, ctx) => { if (await ctx.fs.stat(W.LAB + '/output/result.html').then(() => true, () => false)) throw Error('wg-02a: output/result.html이 이미 있음 — 첫 실행이 아니다(SEG=wg-02a ./run.sh reset wg-reset.mjs)'); },
 cues: [
  {id: 'wg0251', at: 'app 안의 features 폴더입니다', steps: [[null, unfold('app', 1)], [null, XE('features', 2, 'box')], ['python run.py를 쳐 주세요', all(fold('app', 1), cmd('python run.py'))], ['이 랩의 결과 화면이', enter], [null, ran({after: 700})]]},
 ]});
