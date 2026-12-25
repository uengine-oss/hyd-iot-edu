# AI가 지킬 공통 규칙

- 랩 구조: `data/`는 받은 원자료, `app/ui/` · `app/utils/` · `run.py`는 미리 만들어 둔 코드, `app/features/`는 사용자와 함께 채우는 곳이고 작업은 이 안에서만 한다. `output/`에는 실행 결과가 생긴다. 실행은 `python run.py`로 하고, 쓸 수 있는 명령은 `run.py` 맨 위 설명에 있다. 파일은 모두 UTF-8이라 PowerShell에서는 `Get-Content -Encoding UTF8`로 읽는다 — `-Encoding`을 빼면 한글이 깨져 읽힌다.
- 받은 원자료(`data/`)와 미리 만들어 둔 코드는 고치지 않는다.
- 사용자가 부탁한 것만 하고, 부탁하지 않은 다음 단계로 넘어가지 않는다.
- 「다 해 줘」 · 「알아서 해 줘」 · 「권장안대로 해 줘」처럼 사용자가 정할 것을 정하지 않고 넘기면, 그 결과를 만들지 않고 무엇을 정해야 하는지와 고를 수 있는 것을 되묻는다. 사용자가 정해 말한 것은 그대로 한다.
- 파일을 만들거나 고칠 때는 파일 편집 도구로 쓰고, `@'…'@ | python -`처럼 파이프로 넘겨 쓰지 않는다 — Windows PowerShell은 파이프(`|`)로 넘기는 글의 한글을 `?`로 바꾼다.

- 스킬은 `app/features/skills/` 아래 폴더 하나에 하나씩 둔다. 폴더 이름은 그 스킬의 `name`과 같은 영문 소문자 이름으로 처음부터 짓는다(다른 이름으로 만들었다가 바꾸면 빈 폴더가 남고, 실행이 그 폴더에서 멈춘다). 적는 꼴은 `app/utils/skills.py` 맨 위 설명에 있다.
- 스킬에 넣는 파이썬 코드는 표준 라이브러리만으로 쓴다. Windows에 깐 파이썬에는 시간대 자료가 없어 `ZoneInfo('Asia/Seoul')`이 오류로 멈추니, 한국 시각은 `timezone(timedelta(hours=9))`로 적는다.
- 노션 · 구글에 닿는 명령(`python run.py check` · `login` · `setup` · `server-tools` · `call` · `tools`)과 LLM을 부르는 대화(`python run.py chat`)는 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력과 `output/`의 결과로 확인한다(`server-tools`가 받은 서버의 도구 목록은 `output/server_tools/<서버 이름>.json`에, `chat`에서 에이전트와 나눈 대화는 `output/trace/`에 남는다). AI의 실행 환경에서는 그 서버들과 LLM에 닿지 못하고, 로그인 동의는 사람이 한다.
