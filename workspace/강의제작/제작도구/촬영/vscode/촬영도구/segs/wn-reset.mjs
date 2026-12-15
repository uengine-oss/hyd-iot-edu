// 통합 2회차 07편(스키마대로 원자료를 그래프 DB에 넣는 기능 — 기능 랩 v103f): 녹화 밖 상태 맞춤 — 그 편의 웹 VS Code 첫 화면(1장이 시작하는 화면 — 빈 매핑 표 · 빈 질문 쿼리 · 랩 DB 없음 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset wn-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up)
// 하는 일은 lab-common.mjs의 resetLab: LABS.wn 촬영 폴더 열기 · 신뢰 · 터미널 닫기 · 편집기 모두 닫기 · 폴더 접기 · output/ · 실행 캐시 · 그 폴더의 랩 DB(라벨이 연결 파일과 같은 컨테이너, docker rm -f -v) 지우기 · Codex 새 대화.
// restore: 이 편에서 Codex가 채우는 파일 둘(app/features의 매핑 표 · 질문 쿼리)과, 실전반 덧붙임편이 부탁(09-1)으로 extra/의 넓힌 판으로 바꾸는 파일 여섯(스키마 표 넷 ·
//   질문 목록 · 답안지)을 ZIP에서 다시 꺼내 받은 판으로 돌린다. 랩 맨 위 extra/도 ZIP에서 통째로 다시 꺼낸다(녹화 중에 바뀌었으면 xg-reset이 멈춘다). top: 편이 여는 파일을 맨 위로 올려 둔다(VS Code는 닫은 파일의 굴린 자리를 기억한다).
// 랩 DB를 지우면 다음 python run.py db가 새 포트로 새 컨테이너를 만든다 — 둘째 페이지의 Neo4j Browser는 그 편 첫 Browser 구간(「- Browser 화면: 열기」)이 그 주소로 새로 연다.
// 끝에 Codex 새 대화 화면에 「Tasks」 목록이 보이면 멈춘다 — 이 폴더에서 연 대화가 보관되지 않고 남아 있다는 뜻이다. 그 대화를 보관하고 다시 되돌린다(촬영준비 길 4).
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
const {resetLab, LABS} = await import('./lab-common.mjs');
const {openPage} = await import('../page.mjs');
const FEATURES = ['mapping.csv', 'questions.cypher'].map(f => 'app/features/' + f);
const WIDER = ['app/features/questions.md', 'app/features/expected.csv', ...['classes', 'relations', 'properties', 'paths'].map(f => 'data/model/' + f + '.csv')];   // 덧붙임편이 extra/의 넓힌 판으로 바꾸는 파일(session2_graph_lab.extra_files의 model/ · questions.md · expected.csv)
const root = LABS.wn.dir.split('/').pop();
const EXTRA = execFileSync('C:/Windows/System32/tar.exe', ['-tf', LABS.wn.zip], {encoding: 'utf8'}).split(/\r?\n/).filter(e => e.startsWith(root + '/extra/') && !e.endsWith('/')).map(e => e.slice(root.length + 1));
if (EXTRA.length) fs.rmSync(LABS.wn.dir + '/extra', {recursive: true, force: true});   // ZIP에 없는 파일까지 걷고 아래 restore가 받은 그대로 다시 꺼낸다
await resetLab('wn', {reload: true, restore: [...FEATURES, ...WIDER, ...EXTRA], top: [...FEATURES, 'app/features/expected.csv', 'data/model/classes.csv', 'data/model/relations.csv', 'data/components.csv', 'data/sensors.csv']});
const {p, close} = await openPage(0);
const text = await p.text();
await close();
if (text.includes('Tasks')) throw Error('Codex 새 대화 화면에 「Tasks」 목록(보관하지 않은 대화)이 보임 — 그 대화를 보관하고 다시 되돌린다(촬영준비 길 4) (segs/wn-reset.mjs)');
