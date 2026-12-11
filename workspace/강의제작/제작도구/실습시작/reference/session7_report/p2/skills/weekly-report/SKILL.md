---
name: weekly-report
description: 주간 보고서를 쓸 때 쓴다. 「이번 주 보고서 써 줘」처럼 한 주의 보고서를 맡기면, 구글 시트의 실적과 노션의 업무 메모를 읽어 회사 양식 네 칸으로 드라이브 「주간 보고」 폴더의 구글 문서에 쓴다.
---
# 주간 보고서 쓰기

이 폴더의 spec.md(해야 할 일 · 하면 안 되는 일 · 완료 확인 기준)를 지킨다.

1. 맡은 주의 실적 시트를 드라이브에서 찾는다(search_files — 제목에 「실적」이 든 시트. 이번 주면 「이번 주 실적」, 다른 주면 그 주의 날짜가 든 제목).
2. 그 시트의 값을 get_values로 읽는다(범위는 A1:Z100 — 표가 어디까지인지 모르니 넉넉히. 맨 윗줄이 칸 이름이다).
3. 노션에서 그 주의 업무 메모를 찾아 읽는다(notion-search → notion-fetch. 이번 주면 「이번 주 업무 메모」).
4. 합계 · 평균은 이 폴더의 calc.py를 run_skill_script로 돌려 얻는다 — input_from에 get_values를 넣어 시트에서 받은 값을 그대로 넘긴다. 숫자를 옮겨 적어 넘기지 않는다.
5. 드라이브에서 「주간 보고」 폴더를 찾고, 없으면 만든다(create_file — contentMimeType에 application/vnd.google-apps.folder).
   그 폴더 안에 「주간 보고 — <그 주 기간>」 구글 문서를 만든다(create_file — contentMimeType에 application/vnd.google-apps.document, parentId에 폴더 id).
6. 문서에 글을 넣는다(update_doc — insertText, location의 index 1). 글은 회사 양식의 네 칸을 이 차례로: 이번 주 실적 · 한 일 · 문제와 조치 · 다음 주 할 일.
7. 마지막 답은 결과의 형식대로 낸다.

## 놓치기 쉬운 것
- 숫자는 calc.py가 낸 값만 쓰고, 숫자마다 시트의 어느 칸에서 왔는지(calc.py의 「출처」)를 붙인다.
- 메모에 없는 성과는 쓰지 않는다. 메모가 짧으면 짧은 대로 쓴다.
- 숫자를 적지 않은 날은 지어 채우지 않고, 그날을 빼고 셈한 것과 빠진 날을 적는다.
