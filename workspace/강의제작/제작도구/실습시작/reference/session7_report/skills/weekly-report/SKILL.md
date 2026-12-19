---
name: weekly-report
description: 주간 보고서를 쓸 때 쓴다. 「이번 주 보고서 써 줘」처럼 한 주의 보고서를 맡기면, 드라이브의 실적 시트와 업무 메모를 읽어 우리 팀 양식 네 칸으로 「주간 보고」 폴더의 구글 문서에 쓰고, 시트에 그래프를 그리고, 팀장에게 보낼 메일을 지메일 초안으로 만든다.
---
# 주간 보고서 쓰기

이 일의 명세(app/features/report_agent/spec.md)를 옮긴 것이다. 고칠 것이 생기면 명세부터 고치고 여기를 맞춘다.

1. 맡은 주의 실적 시트와 그 앞 주의 실적 시트를 드라이브에서 찾는다(search_files — 제목에 「실적」이 든 시트). 이번 주면 「이번 주 실적」, 다른 주면 그 주의 날짜가 든 제목이다.
   앞 주는 맡은 주의 첫날보다 한 주 앞의 날짜가 든 제목이다. 앞 주 시트가 없으면 견주지 않고, 보고서에 견줄 지난 주가 없다고 적는다.
2. 두 시트의 값을 get_values로 읽는다(범위는 A1:Z100 — 표가 어디까지인지 모르니 넉넉히. 맨 윗줄이 칸 이름이다).
3. 맡은 주의 업무 메모 문서를 찾아 읽는다(search_files → read_doc). 이번 주면 「이번 주 업무 메모」다.
4. 합계 · 평균 · 지난 주 대비는 이 폴더의 calc.py를 run_skill_script로 돌려 얻는다 — input_from에 get_values, input_match에 [맡은 주 시트 id, 앞 주 시트 id]를 이 차례로 넣는다.
   앞 주가 없으면 맡은 주 시트 id 하나만 넣는다. 숫자를 옮겨 적어 넘기지 않는다.
5. 맡은 주 시트에 날마다 생산량 막대 그래프를 그린다. get_spreadsheet로 시트 안 탭의 sheetId와 이미 있는 그래프를 보고(fields: sheets.properties, sheets.charts),
   「날마다 생산량」 그래프가 없을 때만 update_spreadsheet의 addChart로 하나 그린다 — basicChart, chartType COLUMN, domain은 날짜 칸, series는 생산량 칸, headerCount 1, 표 오른쪽(columnIndex 4)에.
6. 드라이브에서 「주간 보고」 폴더를 찾고, 없으면 만든다(create_file — contentMimeType에 application/vnd.google-apps.folder).
   그 폴더 안에 「주간 보고 — <그 주 기간>」 구글 문서를 만든다(create_file — contentMimeType에 application/vnd.google-apps.document, parentId에 폴더 id).
7. 문서에 글을 넣는다(update_doc — insertText, location의 index 1). 글은 우리 팀 양식의 네 칸을 이 차례로: 이번 주 실적 · 한 일 · 문제와 조치 · 다음 주 할 일.
8. 팀장에게 보낼 메일을 지메일 초안으로만 만든다(create_draft). 받는 사람은 연락처의 「팀장」, 제목은 보고서 문서의 제목, 본문은 보고서의 세 줄 요약과 문서 제목이다.
   공유와 보내기는 내가 한다 — 이 스킬은 공유하거나 보내지 않는다.
9. 마지막 답은 결과의 형식대로 낸다.

## 놓치기 쉬운 것
- 숫자는 calc.py가 낸 값만 쓰고, 숫자마다 시트의 어느 칸에서 왔는지(calc.py의 「출처」)를 붙인다.
- 메모에 없는 성과는 쓰지 않는다.
- 숫자가 빈 날은 지어 채우지 않는다. 숫자가 있는 날만으로 합계와 하루 평균을 내고, 어느 날이 비었는지와 며칠로 셈했는지를 함께 적는다. 지난 주와는 하루 평균으로 견준다.
