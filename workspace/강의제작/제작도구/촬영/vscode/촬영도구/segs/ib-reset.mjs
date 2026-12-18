// 통합 4회차 넣기 랩 ingest-load-lab(실습 1-2 · 2-1 — 합성/통합_04_04-2 · 05-1): 녹화 밖 상태 맞춤 — 그 폴더의 첫 화면(빈 틀 · 닫힌 폴더 · 새 대화 · 랩 DB 없음)을 만든다(녹화하지 않는다).
// 실습 1-2의 ib-10a(추출 랩 결과 화면 그대로에서 말만)를 찍은 뒤, ib-10b 앞에 부른다 — 랩 폴더가 바뀌는 자리는 찍지 않는다(단계표 머리). 실습 2-1은 1-2가 끝난 폴더에서 되돌리기 없이 잇는다.
// 부르기: ./run.sh reset ib-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up). 하는 일과 멈추는 때는 ingest4.mjs resetIngest 머리말.
// 실전반 덧(xl-reset — 합성/실전_04_05-1덧)은 2-1 ib0911까지 찍은 폴더에 실전반 몫을 얹고 잇는다 — 그 편 첫 부탁이 extra/의 매뉴얼 · 그래프 쿼리 · 문서 목록 · 뽑은 줄을 data/에 넣으므로, 이 편을 다시 찍을 때는 이 되돌리기가 ZIP에 없는 파일을 지우고 바뀐 파일을 ZIP 판으로 돌린다.
const {resetIngest} = await import('./ingest4.mjs');
await resetIngest('ib', ['data/extracted/sop_rows.csv', 'data/maintenance_request.md', 'app/features/expected_answers.csv', 'data/manuals/pm02_powerpack_pm_checklist.md', 'data/document_list.csv']);
