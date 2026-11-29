import * as W from './wg-common.mjs';
const {seg, END, E, N, P, PE, XE, rootE, open, closeTab, tab, unfold, fold, ED, EDin, LP, L, LS, EDL, edSee, gotoLine, cmd, enter, ran, T, termEnsure, closeFolder, reopenFolder, ask, send, IU, X, XK, codexE, R, see, pin, f5, openMore, note, noteOff, all, clr, TOP, TOPS, TITLE, ASK, FIND: F} = W;
// 07편 구간 13c(첫 페이지): python run.py export → 꺼낸 두 파일과 스키마의 Sensor status → python run.py check. 찾는 글은 FIND.wg1303.
// 시작: wg-13a 끝 화면. 끝: 터미널에 check 출력.
const f = F.wg1303;
export default seg({name: 'wg-13c', page: 0, kind: 'run', next: 'wg-13d: 결과 화면 F5',
 cues: [
  // Enter는 「output 폴더의」에서 — 「꺼내 줍니다」에서 치고 결과 뒤 2초를 쉬면 말이 다음 문장으로 넘어가 저장 줄 밑줄이 0.03초만 보였다(wg13c-r1). export는 0.5초에 끝난다
  // 강조마다 말에 맞춰 1초 넘게 보이게 짠다 — output 폴더는 명령 전에 펴 두고(export가 끝나면 새 두 파일이 그 자리에 뜬다), 새 두 파일은 「파일 두 개로」 동안, 스키마는 「설계에서」에서 연다.
  // 터미널에서 export는 1.5초 걸리고 파일을 열어 Sensor까지 내려가는 데 4초 남짓이라, 「꺼낸 스키마에는」에서 열면 상태 줄 밑줄이 말보다 4초 늦고 0.3초만 보였다(wg13c-r2 · r3 · r4). 터미널의 저장 줄은 짚지 않는다(그 줄이 두 파일 이름을 적어 화면에 남는다)
  {id: 'wg1303', at: '파일로 꺼내 놓아야', steps: [[null, unfold('output', 1)], ['export가 랩 DB의 그래프를', cmd('python run.py export')], [null, enter], [null, ran({after: 200})],
   [null, XE('schema.json', 2)], [null, XE('graph.json', 2, 'underline', {keep: true})],
   // 「"Sensor": {」 머리 줄을 칸 위쪽에 두어 열두 줄 아래 상태 줄과 한 화면에 함께 보인다(터미널이 열려 편집기가 30줄 남짓)
   ['설계에서 만든 모델 파일과', open('schema.json', 2)], [null, edSee(f.sensor, {pos: 0.1})], ['센서의 상태 속성도', ED(f.status, 'underline', {after: f.sensor})],
   ['꺼낸 파일이', closeTab('schema.json')], [null, cmd('python run.py check')], ['검사해 볼게요', enter], [null, ran()]]},
 ]});
