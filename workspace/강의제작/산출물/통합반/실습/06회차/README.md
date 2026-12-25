# 통합반 6회차 실습

포털 두 편(03 · 05)과 VS Code 두 편(04 · 06)이다. VS Code 두 편은 5회차에 만든 에이전트를 이어 키운다 — 04에서 일하는 방법을 스킬로 나누고 점검 스킬을 더하고, 06에서 점검 기록 도구를 MCP 서버로 지어 여러 에이전트를 연결한다.

- [대본: 03_실습_스킬을펼쳐읽고일하는과정확인](대본/03_실습_스킬을펼쳐읽고일하는과정확인.md)(포털)
- [대본: 04_실습_경보방법을스킬로나누고점검스킬더하기](대본/04_실습_경보방법을스킬로나누고점검스킬더하기.md)(웹 VS Code, 랩 skill-agent-lab) — 다시 찍을 때 점검 결과가 답안지와 어긋나면 7장 뒤에 넣는 장: [04_8장_어긋날때](대본/04_8장_어긋날때.md)(2026-12-24 녹화에는 쓰지 않았다)
- [대본: 05_실습_MCP서버에서도구직접불러보기](대본/05_실습_MCP서버에서도구직접불러보기.md)(포털)
- [대본: 06_실습_점검기록도구를MCP서버로짓고여러에이전트에연결하기](대본/06_실습_점검기록도구를MCP서버로짓고여러에이전트에연결하기.md)(웹 VS Code, 랩 mcp-agent-lab)

- 학생 가이드: 원고는 `workspace/강의제작/제작도구/가이드/`의 `6-2_…` · `6-3_…` · `6-5_…` · `6-6_…` 넷(함께 쓰는 단계는 `회차6.py` · `회차5.py` · `회차4.py`)이고, 사진은 본 촬영 화면이다. 웹으로만 냈다(2026-12-25, 번호는 `웹에낼것.txt`). 아래 랩 줄의 HTML 가이드는 녹화 단계표가 부탁 글을 찾는 옛 꼴이라 학생에게 내지 않는다
- [skill-agent-lab](랩/skill-agent-lab/) · [ZIP](랩/skill-agent-lab.zip) · [HTML 가이드](랩/skill-agent-lab_guide.html). [완성본 ZIP](완성본/skill-agent-lab-completed.zip)(04 녹화에서 만든 스킬 둘과 LLM 답 — 키 없이 `python run.py agent …` · `inspect …`로 결과를 본다)
- [mcp-agent-lab](랩/mcp-agent-lab/) · [ZIP](랩/mcp-agent-lab.zip) · [HTML 가이드](랩/mcp-agent-lab_guide.html), 옆 폴더 [maintenance-system](랩/maintenance-system/)(ZIP 안에서도 나란히 있어야 한다). [완성본 ZIP](완성본/mcp-agent-lab-completed.zip)(06 녹화에서 만든 서버 · 스킬과 LLM 답 — 정비 요청 서버를 먼저 켜야 답 기록과 맞는다)

랩과 완성본은 생성기 `workspace/강의제작/제작도구/실습시작/build_session6_projects.py`가 짓는다(쓰는 법은 그 머리말).
