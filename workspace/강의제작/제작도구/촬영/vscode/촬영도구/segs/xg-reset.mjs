// 실전반 2회차 07 덧붙임편(돌아가는 그래프에 새 설비 더하기 — 기능 랩 v103f 실전반): 녹화 밖 상태 맞춤 — 그 편의 첫 화면을 만든다(녹화하지 않는다).
// 덧붙임편은 실전반 학생이 07의 바탕 단계(01~07 — 매핑 표 · 질문 넷 쿼리를 Codex와 채우고 랩 DB에 넣은 자리)를 마친 자리에서 시작한다(코딩랩 K-10).
// 실전반 스키마에는 06-2 덧붙임이 더한 구성 요소의 계통 속성이 있어 매핑 표에 그 줄이 하나 더 있으므로, 통합 07편 녹화의 매핑 표는 쓰지 않는다 —
//   실전반 랩에서 가이드 부탁 그대로 01~07을 돈 시험이 남긴 매핑 표와 질문 넷 쿼리(질문 5를 더하기 전)를 담은 폴더를 XG_FROM으로 준다.
// 부르기: XG_FROM=<매핑 표 · 질문 넷 쿼리가 든 폴더> ./run.sh reset xg-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일: lab-common.mjs의 resetLab(LABS.xg 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 · 그 폴더의 랩 DB 지우기 · Codex 새 대화)이
//   Codex가 채우는 파일 둘을 ZIP에서 다시 꺼낸 뒤 XG_FROM의 판으로 바꿔 놓고, 랩 DB를 그 자리까지 쌓는다 — python run.py db --no-open · load를 녹화 밖에서 이 PC의 파이썬으로
//   (학생 화면이 아니다 — 단계조작.mjs 되살리기와 같은 길). python run.py add는 원자료 파일을 바꾸지 않으므로 되살릴 원자료는 없다.
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다(촬영준비 길 4). 둘째 페이지의 Neo4j Browser는 이 편 첫 Browser 구간의 「- Browser 화면: 열기」가 새 주소로 연다.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const from = (process.env.XG_FROM ?? '').replace(/\\/g, '/');
const NAMES = ['mapping.csv', 'questions.cypher'];
if (!from || NAMES.some(n => !fs.existsSync(from + '/' + n))) throw Error('XG_FROM에 실전반 07 바탕 단계 끝의 파일 둘(' + NAMES.join(' · ') + ')이 든 폴더를 준다 — 지금 「' + from + '」 (segs/xg-reset.mjs)');
if (/\/\/ 질문 5/.test(fs.readFileSync(from + '/questions.cypher', 'utf8'))) throw Error('XG_FROM의 questions.cypher에 질문 5가 이미 있음 — 이 편이 Codex와 더하는 쿼리다(질문 5를 더하기 전 판을 준다) (segs/xg-reset.mjs)');
const FEATURES = NAMES.map(f => 'app/features/' + f);
await resetLab('xg', {reload: true, restore: FEATURES, top: [...FEATURES, 'app/features/expected.csv', 'data/new_unit/field_notes.md', 'data/new_unit/equipment.csv', 'data/new_unit/components.csv', 'data/new_unit/sensors.csv']});
const lab = LABS.xg.dir;
for (const n of NAMES) fs.copyFileSync(from + '/' + n, lab + '/app/features/' + n);
const PY = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../../../../.venv314/Scripts/python.exe');
for (const cmd of ['db', 'load']) {
 try { execFileSync(PY, ['run.py', cmd, '--no-open'], {cwd: lab, env: {...process.env, PYTHONUTF8: '1'}, encoding: 'utf8', timeout: 180000}); }
 catch (e) { throw Error('xg 되돌리기: 녹화 밖 명령 python run.py ' + cmd + ' 실패(종료 ' + e.status + '): ' + String(e.stdout ?? '').slice(-300) + String(e.stderr ?? '').slice(-300) + ' (segs/xg-reset.mjs)'); }
}
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(촬영준비 길 4) (segs/xg-reset.mjs)');
console.log('xg: 실전반 07 바탕 단계 끝 파일을 ' + from + '에서 옮기고 랩 DB를 db · load까지 쌓음');
