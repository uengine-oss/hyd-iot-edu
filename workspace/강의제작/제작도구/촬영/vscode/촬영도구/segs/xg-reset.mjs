// 실전반 2회차 07 덧붙임편(돌아가는 그래프에 새 설비 더하기): 녹화 밖 상태 맞춤 — 그 편의 첫 화면을 만든다(녹화하지 않는다).
// 덧붙임편은 통합반 07편이 끝난 자리(제약 · 넣는 쿼리 · 질문 넷 쿼리를 적고 받은 모델을 랩 DB에 다 넣은 자리)에서 시작한다(코딩랩 K-10).
// 부르기: XG_FROM=<통합 07 마지막 구간 take의 랩사본/app/features 폴더> ./run.sh reset xg-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일: lab-common.mjs의 resetLab(LABS.xg 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 · 그 폴더의 랩 DB 지우기 · Codex 새 대화)이
//   Codex가 채우는 파일 다섯과 python run.py add가 끝에 줄을 붙이는 원자료 셋을 ZIP에서 다시 꺼낸 뒤, 통합 07 끝의 네 파일(constraints · load · questions · expected)을 XG_FROM의 판으로 바꿔 놓고
//   랩 DB를 그 자리까지 쌓는다 — python run.py db --no-open · constraints · load를 녹화 밖에서 이 PC의 파이썬으로(학생 화면이 아니다 — 단계조작.mjs 되살리기와 같은 길).
//   add_unit.cypher는 이 편에서 Codex가 채우므로 빈 틀 그대로 둔다. 두 과정 랩은 이 단계의 입력 · 제공 코드 말고는 같으므로(코딩랩 K-10) 통합 랩에서 적은 쿼리가 그대로 맞는다.
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다(촬영준비 길 4). 둘째 페이지의 Neo4j Browser는 이 편 첫 Browser 구간의 「- Browser 화면: 열기」가 새 주소로 연다.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const from = (process.env.XG_FROM ?? '').replace(/\\/g, '/');
const NAMES = ['constraints.cypher', 'load.cypher', 'questions.cypher', 'expected.csv'];
if (!from || NAMES.some(n => !fs.existsSync(from + '/' + n))) throw Error('XG_FROM에 통합 07 끝의 파일 넷(' + NAMES.join(' · ') + ')이 든 폴더를 준다 — 지금 「' + from + '」 (segs/xg-reset.mjs)');
const FEATURES = [...NAMES, 'add_unit.cypher'].map(f => 'app/features/' + f), DATA = ['data/components.csv', 'data/equipment.csv', 'data/sensors.csv'];
await resetLab('xg', {reload: true, restore: [...FEATURES, ...DATA], top: [...FEATURES, 'data/new_unit/field_notes.md']});
const lab = LABS.xg.dir;
for (const n of NAMES) fs.copyFileSync(from + '/' + n, lab + '/app/features/' + n);
const PY = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../../../../.venv314/Scripts/python.exe');
for (const cmd of ['db', 'constraints', 'load']) {
 try { execFileSync(PY, ['run.py', cmd, '--no-open'], {cwd: lab, env: {...process.env, PYTHONUTF8: '1'}, encoding: 'utf8', timeout: 180000}); }
 catch (e) { throw Error('xg 되돌리기: 녹화 밖 명령 python run.py ' + cmd + ' 실패(종료 ' + e.status + '): ' + String(e.stdout ?? '').slice(-300) + String(e.stderr ?? '').slice(-300) + ' (segs/xg-reset.mjs)'); }
}
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(촬영준비 길 4) (segs/xg-reset.mjs)');
console.log('xg: 통합 07 끝 파일을 ' + from + '에서 옮기고 랩 DB를 db · constraints · load까지 쌓음');
