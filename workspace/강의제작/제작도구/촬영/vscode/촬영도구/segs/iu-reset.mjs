// 통합 4회차 VS Code 3편(고친 매뉴얼의 바뀐 절만 다시 넣기, 합성/통합_04_07): 녹화 밖 상태 맞춤 — 그 편의 첫 화면(빈 틀 · 닫힌 폴더 · 새 대화 · 랩 DB 없음)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset iu-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up). 하는 일과 멈추는 때는 ingest4.mjs resetIngest 머리말.
// 실전반 추가 단계편(xu-reset)은 이 편이 끝난 폴더에서 잇는다 — 그 편 부탁이 extra/의 문서 목록을 data/에 넣으므로, 이 편을 다시 찍을 때는 이 되돌리기가 data · extra를 ZIP 판으로 돌린다.
// 이 편의 ZIP은 VS Code 2편 녹화 판으로 앞 편 몫을 다시 지은 뒤 새 폴더에 풀어 LABS.iu를 고친다(그래프 노드 이름을 VS Code 2편 녹화와 잇는다 — 4회차 작업 기록 「정한 것」).
const {resetIngest} = await import('./ingest4.mjs');
await resetIngest('iu', ['data/document_list.csv', 'data/manuals/hm8_cooler_fan_manual_r3.md']);
