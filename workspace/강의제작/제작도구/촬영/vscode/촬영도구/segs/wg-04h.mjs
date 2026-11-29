import * as W from './wg-common.mjs';
const {seg, LP, edSee, cmd, enter, ran, FIND: F} = W;
// 07편 구간 04h(첫 페이지): R5가 고친 근거 칸의 줄 번호를 확인하고 python run.py expected. 찾는 글은 FIND.wg0489(녹화 답 R5에 맞춘다).
// 근거 칸을 보려고 옆으로 굴린 편집기는 명령 전에 왼쪽 끝으로 되돌린다(구간 끝 옆 굴림 0 — wg04h-r1이 그래서 멈췄다).
// 시작: wg-04g 끝(expected.csv 탭이 앞 — Codex가 고친 파일을 다시 읽는다). 끝: 터미널에 expected 출력(다음 구간은 둘째 페이지 F5).
const f = F.wg0489, g = F.wg0486;
export default seg({name: 'wg-04h', page: 0, kind: 'view', next: 'wg-04i: 결과 화면 F5',
 cues: [
  {id: 'wg0489', at: '고쳤다고 하네요', steps: [['근거 칸을 다시 보면', LP(g.rotex, f.cpl)], ['리턴 필터 줄은', LP(f.hirf, f.rtn, 'underline', {keep: true})],
   ['이제 이 파일이 꼴에 맞게', edSee(F.wg0416.head, {line: F.wg0416.head})], ['명령 뒤의 낱말을 expected로', cmd('python run.py expected')], ['돌려 보죠', enter], [null, ran()]]},
 ]});
