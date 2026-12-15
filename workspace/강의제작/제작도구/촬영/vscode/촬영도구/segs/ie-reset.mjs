// 통합 4회차 VS Code 1편(매뉴얼을 골라 나누고 SOP 뽑기, 합성/통합_04_05): 녹화 밖 상태 맞춤 — 그 편의 첫 화면(빈 틀 · 닫힌 폴더 · 새 대화)을 만든다(녹화하지 않는다).
// 부르기: ./run.sh reset ie-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up). 하는 일과 멈추는 때는 ingest4.mjs resetIngest 머리말.
// 실전반 추가 단계편(xe-reset)은 이 편이 끝난 폴더에서 잇는다 — 그 편 첫 부탁이 extra/의 매뉴얼 · 문서 목록을 data/에 넣으므로, 이 편을 다시 찍을 때는 이 되돌리기가 data에 더해진 매뉴얼을 지우고 문서 목록 · extra를 ZIP 판으로 돌린다.
// top: 이 편이 열어 굴리는 파일을 맨 위로 올려 둔다(VS Code는 닫은 파일의 굴린 자리를 기억한다).
const {resetIngest} = await import('./ingest4.mjs');
await resetIngest('ie', ['data/maintenance_request.md', 'data/session3_sop_table.csv', 'app/features/extract.py']);
