// 통합 6회차 VS Code 2편(점검 기록 도구를 MCP 서버로 짓고 여러 에이전트에 잇기): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(VS Code 1 강사 판 에이전트 · 빈 서버 골격 · 새 대화)을
//   만든다(녹화하지 않는다).
// 부르기: ./run.sh reset mv-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.mv 촬영 폴더 열기 · 신뢰 · 랩 DB 지우기 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 지우기.
// restore: app/features의 ZIP 파일 모두를 ZIP에서 다시 꺼낸다 — 이 편에서 Codex가 서버 골격에 도구를 넣고, 두 에이전트 설정에 서버를 잇고, 점검 스킬 · 답안지를 고친다
//   (실전반 추가 단계에서는 tools.py에서 그래프 도구를 뺀다). Codex가 새로 만든 파일(추가 단계의 지식 그래프 서버 같은)은 ZIP에 없어 dropStrayFeatures가 지운다.
//   .env는 녹화가 키를 넣는 장면을 찍으므로 지운다. 랩 폴더 옆 정비 시스템(maintenance-system/)은 이 편이 바꾸지 않는다(등록 도구는 허용하지 않는다).
// 9장이 띄우는 정비 요청 서버는 127.0.0.1:8765에서 기다린다 — 앞 녹화 · 리허설 · 다른 작업이 그 포트를 쥐고 있으면 9장의 서버가 뜨지 못하니 여기서 멈춘다.
// 실전반 추가 단계편은 받을 자료가 없어(이 랩의 실습 ZIP에는 extra/가 없고 그 단계의 가이드만 실전반에 따로 낸다) 되돌리기 모듈이 없다 — 이 편 녹화가 끝난 폴더 ·
//   화면에서 그대로 잇는다(정비 요청 서버도 켜 둔 채).
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다 — 이 폴더에서 연 대화가 보관되지 않고 남아 있다는 뜻이다. 그 대화를 보관하고 다시 되돌린다(./run.sh archive).
import fs from 'node:fs';
import net from 'node:net';
const {resetLab, LABS, dropStrayFeatures} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['agent.json', 'expected.csv', 'inspection_expected.csv', 'inspection_server.py', 'instructions.md', 'maintenance_team/agent.json', 'maintenance_team/instructions.md',
 'skills/cooler-alarm-response/result.py', 'skills/cooler-alarm-response/result_fields.json', 'skills/cooler-alarm-response/SKILL.md',
 'skills/inspection-followup/result_fields.json', 'skills/inspection-followup/SKILL.md', 'skills/pm-schedule-planning/SKILL.md', 'skills/spare-purchase-planning/SKILL.md',
 'tools.py', 'value_limits.json'].map(f => 'app/features/' + f);
const busy = await new Promise(resolve => { const s = net.createServer().once('error', () => resolve(true)).once('listening', () => s.close(() => resolve(false))); s.listen(8765, '127.0.0.1'); });
if (busy) throw Error('127.0.0.1:8765를 다른 프로그램이 쥐고 있음 — 앞 녹화 · 리허설이 띄운 정비 요청 서버를 끄고(그 터미널에서 Ctrl+C, 또는 그 PID를 taskkill /T /F) 다시 되돌린다 (segs/mv-reset.mjs)');
const at = LABS.mv.dir + '/.env';
if (fs.existsSync(at)) { fs.rmSync(at); console.log('mv: 앞 녹화 · 리허설이 남긴 ' + at + '을 지움'); }
dropStrayFeatures('mv');
await resetLab('mv', {reload: true, restore: FEATURES, top: ['.env.example', 'app/features/inspection_server.py', 'app/features/agent.json', 'app/features/tools.py',
 'app/features/maintenance_team/agent.json', 'app/features/skills/inspection-followup/SKILL.md', 'app/features/inspection_expected.csv']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(./run.sh archive) (segs/mv-reset.mjs)');
