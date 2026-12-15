// 통합 4회차 VS Code 2편(뽑은 지식을 잇고 검토해 넣기, 합성/통합_04_06): 녹화 밖 상태 맞춤 — 그 편의 첫 화면(빈 틀 · 닫힌 폴더 · 새 대화 · 랩 DB 없음)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset ib-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up). 하는 일과 멈추는 때는 ingest4.mjs resetIngest 머리말.
// 실전반 추가 단계편(xl-reset)은 이 편이 끝난 폴더에서 잇는다 — 그 편 첫 부탁이 extra/의 매뉴얼 · 그래프 쿼리 · 문서 목록 · 뽑은 줄을 data/에 넣으므로, 이 편을 다시 찍을 때는 이 되돌리기가 data에 더해진 파일을 지우고 data · extra를 ZIP 판으로 돌린다.
const {resetIngest} = await import('./ingest4.mjs');
await resetIngest('ib', ['data/extracted/sop_rows.csv', 'data/maintenance_request.md', 'app/features/expected_answers.csv', 'data/manuals/pm02_powerpack_pm_checklist.md', 'data/document_list.csv']);
