# RUNBOOK — 시스템 켜기 · 확인 · 끄기와 개발 도구 (학생 PC · 강사 PC 공통)

학생은 `setup/`의 실행 파일 셋만 쓴다: **시작**(`시작.bat` · `시작.command`) → **점검**(`점검.bat` · `점검.command`) → **끄기**(`끄기.bat` · `끄기.command`). 각각 `scripts/start_all.sh` · `scripts/check_all.sh` · `scripts/stop_all.sh`를 부른다. 이 문서는 그 안에서 무엇이 도는지와 개발 · 강사만 쓰는 도구를 적는다. 명령은 **Git Bash** 문법이고 저장소 루트에서 실행한다.

## 0. 설치 (한 번)

- 학생 PC: `setup/설치.bat`(Windows, 관리자 승인 창이 뜬다) · `설치.command`(Mac). 기준 판은 `scripts/versions.txt` 한 곳(Docker Desktop · Node · Git · Python 3.13 이상(없으면 3.14.7) · WSL · VS Code). Supabase CLI는 따로 깔지 않는다 — 시작 · 끄기가 `npx supabase@<versions.txt의 SUPABASE_CLI>`로 부른다. Claude Code CLI는 AI 워커 이미지 안에 있다.
- PC 여러 대를 혼자 준비할 때(Windows): `setup/한번에.bat` → `scripts/setup_all.ps1`이 설치(`install_windows.ps1 -Unattended`) → 재시작(로그인 때 이어가기는 그 계정의 RunOnce) → `시작.bat` → 포털 열기를 잇는다. Docker 약관 동의는 Windows 계정마다 `%APPDATA%\Docker\settings-store.json`의 `LicenseTermsVersion`에 적히고, 이 파일에서만 그 기록을 미리 넣는다(`scripts/setup_all_steps.ps1`). `설치.bat`이 시작까지 잇지 않는 까닭: 1회차 영상이 두 파일을 차례로 가르치고, ZIP 폴더는 설치에만 쓴다.
- 개발 PC만: 공식 Python 3.14로 `.venv314`를 만들고 `.venv314/Scripts/python.exe -m pip install -r workspace/requirements-dev.txt`. uv로 받은 파이썬은 Smart App Control에 막힌다.
- 학생이 `.env`에 넣는 것은 `LLM_API_KEY=` 한 줄(강의 중계 키)뿐이다. 나머지 `.env` 값은 시작이 정한다. 수업 구성 값(배속 등)은 `compose.yaml`의 `x-class` 한 곳이다 — 개발 · 강사가 바꿀 때는 저장소 루트 `compose.override.yaml`(git 무시, compose가 저절로 합친다)에 `services: <서비스>: environment: {이름: 값}`.

## 1. 켜기 — `scripts/start_all.sh`

| 단계 | 하는 일 |
|---|---|
| 1 Docker 확인 | 꺼져 있으면 켜고 최대 3분 기다린다. 그래도 응답이 없으면 멈춤 |
| 2 `.env` · 이 PC 값 | `.env`가 없으면 `.env.example`을 복사. 키가 있으면 `AI_MODE=live`, 없으면 `replay`(강사가 저장한 응답 `it/agent-worker/replay/` 재생). process 호출 값 · 명령 지문 키를 정한다. 프로젝트 이름 · 포트는 이 PC 값(`.hyd-runtime/project.json` · `ports.json`, 업무 DB는 `it/supabase/.env`) — 같은 폴더면 이어받고, 다른 프로그램이 쓰는 포트는 피한다. compose가 정하는 옛 `.env` 줄은 꺼 두고 알린다. **git이 추적하는 파일은 고치지 않는다** |
| 3 업무 DB | `supabase start` 뒤 새 마이그레이션 적용(`migration up --local`) |
| 4 빌드 · 기동 | `docker compose up -d --build --remove-orphans` — 처음은 이미지 받기 · 빌드로 10분 넘게 걸릴 수 있다. 새 판에 없는 서비스의 옛 컨테이너(예: 공장 브로커를 mosquitto `ot-broker`로 바꾸기 전의 `emqx`)는 이때 지운다 — 남으면 옛 판 그대로 계속 돌며 메모리를 쓴다(그 컨테이너의 이미지가 만든 익명 볼륨은 남는다, `emqx`는 약 260 KB). 그다음 `docker compose restart ot-broker dmz-broker ot-bridge` — 세 브로커는 붙여 쓰는 설정 폴더를 켤 때 한 번 읽는데 compose 는 그 파일 내용이 바뀐 것을 보지 않아, 떠 있는 스택에 설정만 바뀐 새 판을 받으면 옛 설정으로 계속 돈다(그래서 시작마다 다시 켠다). 지운 옛 볼륨(`<이름>_enterprise-data`)은 기동 뒤 스스로 지운다 |
| 5 서비스 확인 | 최대 3분, 포털 응답까지 |
| 6 수업 흐름 A · B · C | `scripts/c3_flows.py ensure` — 배포된 수업 흐름이 정본(`it/process/procsvc/course_flows.json`)과 같으면 그대로, 다르면 새 판본 등록 · 배포 |
| 7 수업용 기본 지식 | `scripts/class_knowledge.py ensure` — 강사 서명 묶음(`it/process/procsvc/course_extractions.json`)의 HM-8 · PM-02 · PR-07 검토본을 AI 없이 넣는다. 넣는 것은 이 PC에서 그 문서가 한 번도 적재되지 않았을 때뿐이다. 옛 시작 판은 다음 시작 때 묶음 판으로 바꿔 넣고, 학생이 다시 넣은 판과 학생이 문서 등록 이력에서 비운 문서는 그대로 둔다(비운 문서는 포털의 제공 문서에서 다시 넣는다) |
| 8 AI 단계 확인 | 키 없음: 저장 응답이 있는지. 키 있음: process가 받은 중계 주소 · 키로 강의 중계에 닿는지(거절 · 무응답이면 멈춤) |

- 두 번 눌러도 시작은 하나만 돈다. 두 번째 시작은 아무것도 바꾸지 않는다.
- 걸리는 시간(이 PC 실측, 이미지 있음, 키 없음): 처음 1분 45초 · 연달아 두 번째 1분 40초 · 끈 뒤 다시(코드가 바뀌어 다시 빌드) 2분 52초. 세 경우 모두 시작 뒤 `git status` 변화 0.
- 강사 AI 응답 저장은 `--record`(키 필요) — 보통 `workspace/개발/scripts/record_replay.sh`가 부른다(§5).

## 2. 확인 — `scripts/check_all.sh`(`scripts/check_stack.py all`)

서비스 응답 → 쿨러 사건 한 바퀴(경보 → 처리 건 → AI 판단 · 제안 → 승인 → 냉각 명령 → 효과 확인 → 정비 요청 → 결과 보고. 진행 중인 처리 건이 있으면 설비를 되돌리지 않으려고 돌리지 않는다) → 점검이 연 처리 건 닫기 · 설비 되돌리기 → 강의 중계(키 있는 PC만). 약 2분(이 PC 실측, 키 없음).

떠 있어야 하는 것: compose 서비스 26개 = 계속 떠 있는 23개(전부 healthy) + 한 번 돌고 끝나는 3개(`fuxa-init` · `topic-init` · `kg-seed`, Exited 0이 정상) + Supabase 컨테이너 3개(`supabase_db` · `supabase_inbucket` · `supabase_kong`, 이름 끝에 `_<프로젝트 이름>`). 선택 프로필 `monitor`(prometheus) · `tools`(redpanda-console)는 기본으로 뜨지 않는다.

```bash
docker compose ps -a
cat .hyd-runtime/ports.json     # 기본 포트 → 이 PC의 바깥 포트(다른 프로그램과 겹쳐 옮긴 포트 포함)
```

화면 주소(기본 포트, 옮겼으면 `ports.json`의 값): 포털 8088 · Neo4j Browser 7474 · Grafana 3000 · FUXA 1881. MQTT 브로커 셋(공장 브로커 `ot-broker` · 공장 쪽 브리지 `ot-bridge` · DMZ 브로커 `dmz-broker`)은 모두 mosquitto 2.0.22이고 관리 화면 · 관리 API가 없다 — 토픽 규칙을 거치지 않고 메시지를 낼 길이 없다. 공장 브로커의 입구 · 토픽 규칙은 `ot/broker/`(`mosquitto.conf` · `acl`), DMZ 브로커의 입구 · 토픽 규칙은 `dmz/broker/`(`mosquitto.conf` · `acl`) 한 곳이다. 로그는 `docker compose logs ot-broker`, 지나가는 값은 `docker compose exec ot-broker mosquitto_sub -h 127.0.0.1 -u fuxa -t 'plant/#' -v`로 본다. compose 가 PC에 여는 입구는 위 화면 넷뿐이다(업무 DB 는 compose 밖의 Supabase CLI 가 업무 DB · API 관문 · 메일함 포트를 PC의 모든 주소에 연다 — 여는 주소를 고르는 설정이 없어, 다른 망의 컨테이너와 방화벽이 막지 않은 같은 망의 PC 에서 CLI 기본 계정으로 닿는다). 세 브로커 · 서비스 API · 이벤트 로그 · 시계열 저장소 · MCP 서버는 PC에 아무 입구도 열지 않는다 — 이 PC의 Docker(엔진 29.9.3)는 PC에 연 포트를 다른 망의 컨테이너에도 그 포트 연결의 컨테이너 주소로 닿게 두어(2026-11-24 실측, PC에 열지 않은 포트는 다른 망에서 막힌다), 서비스가 포트를 열면 공장 · DMZ 의 컨테이너가 IT 의 승인 API · 저장소로, IT 의 컨테이너가 공장 안으로 연결을 열 수 있게 되기 때문이다. 같은 까닭으로 화면 넷(포털 · FUXA · Grafana · Neo4j)은 어느 망의 컨테이너에서도 닿는다(포털 시스템 구성 화면 「영역 경계」가 밝힌다). 이 PC에서 서비스 API를 부를 때는 포털의 같은 출처 길 `http://127.0.0.1:<포털 포트>/svc/<서비스>/…`(서비스 이름은 `it/portal/nginx.conf`의 표)로 부른다 — 시작 · 점검 · 개발 도구도 이 길이다(`scripts/prepare_ports.py`의 `service_url`). 개발 중에 서비스 포트를 PC에 꼭 열어야 하면 `compose.override.yaml`에 `services: { <서비스>: { ports: ["127.0.0.1::<컨테이너 포트>"] } }`(PC 쪽 빈 포트는 Docker 가 고르고 `docker compose port <서비스> <컨테이너 포트>`가 알려 준다)를 적고, 연 동안은 다른 망의 컨테이너도 그 포트에 닿는다는 것을 안다. mosquitto 2.0.22는 시작할 때 `acl`이 누구나 읽을 수 있는 파일이라는 경고(「Future versions will refuse to load this file」)를 남긴다 — 저장소에서 읽기 전용으로 붙인 공개 파일이라 그대로 두지만, 이미지 판을 올릴 때는 이 경고가 거절로 바뀌었는지 확인한다.

공장과 DMZ 사이의 연결은 공장 쪽이 먼저 연다. 공장 브로커(`ot-broker`)는 OT 망에만 붙고 PC에 입구를 열지 않아 DMZ · IT 의 컨테이너가 닿지 못하고, 공장 쪽 브리지(`ot-bridge`, mosquitto, 설정 `ot/bridge/mosquitto.conf`)가 공장 브로커와 DMZ 브로커(`dmz-broker`, mosquitto, 설정 `dmz/broker/`) 양쪽에 스스로 접속해 값을 내보내고 명령 · 경보판을 가져온다. 수집 중계와 명령 관문은 DMZ 브로커에만 붙는다. 설비 명령 토픽은 DMZ 브로커에서는 명령 관문(cmd-gateway)만, 공장 브로커에서는 브리지만 낼 수 있다(`dmz/broker/acl` · `ot/broker/acl`). 브리지의 두 다리 상태는 `curl -s localhost:8088/svc/connect-ingest/healthz`의 `ot_bridge_legs`(`broker` = 공장 브로커 쪽, `dmz` = DMZ 브로커 쪽)로 본다 — 하나라도 끊기면 수집 중계 · 명령 관문의 `/healthz`가 503이고, 그동안 승인된 명령은 「설비 통신이 끊겨 보내지 못했습니다」로 거절된다. 브리지는 끊긴 동안의 값 · 명령을 쌓아 두지 않는다. DMZ 브로커에 올라온 것은 `docker compose exec ot-bridge mosquitto_sub -h dmz-broker -u connect-ingest -t 'bridge/ot/+' -t 'plant/+/status' -C 5 -v`로 본다. 이 구조의 판정은 `workspace/개발/tests/test_zones.py`(망 · PC에 여는 입구 · 실제 연결 시도) · `test_ot_broker.py`(공장 브로커의 입구 · 토픽 규칙) · `test_ot_bridge.py`(값 · 명령 · 끊김)다.

## 3. 끄기 — `scripts/stop_all.sh`

이 폴더의 compose 서비스(선택 프로필 포함)를 멈추고 업무 DB를 끈 뒤, 이 폴더의 compose 컨테이너와 이 PC 업무 DB(`com.supabase.cli.project` 라벨) 컨테이너가 모두 0개인지 센다. 데이터는 남는다. 15.6초(이 PC 실측).

**데이터를 지우는 명령은 따로 있다** — 수업 자료 초기화일 때만 쓴다(강사 결정):
- `docker compose --profile '*' down -v` — compose 볼륨 8개 전부: 시계열 · 그래프 · Redpanda · process · 감지기 · 워커 작업 공간 · 워커 인증 · 메일 멱등 기록.
- `( cd it/supabase && npx -y supabase@<SUPABASE_CLI> stop --no-backup )` — 업무 DB 볼륨. 반드시 `it/supabase` 안에서 한다(그 폴더의 `.env`가 이 PC의 project_id다). 시스템 서비스를 켜 둔 채 이것만 지워도 다음 시작의 3단계가 업무 DB 를 쓰는 서비스를 다시 만들어 새 DB 에 기준 흐름을 다시 넣는다(`scripts/prepare_ports.py` stale_services).
- 시험이 남긴 진행 중 처리 건도 이것으로 비운다(한 건은 처리 건 화면의 [단계 닫기] · [거절]).
- 포털 관리 화면의 [기준으로 되돌리기]는 학생 기록 — 판단 채점 정답표 · 실행 기록, 시험 비교 기록, 비밀 값 — 까지 지운다(확인 창에 적음). 정답표는 시드가 없고 학생이 포털에서 적는 데이터다(실라버스 통합 83 · 실전 62행 「학생이 정답표 항목으로 적는다」, 마이그레이션 20261008000030).

## 4. 수업 단계와 PBL 열기

수업 경계 규칙은 `it/process/procsvc/course_policy.py` 한 곳에 있다(화면은 `GET /api/course-access`, 워커는 `POST /internal/worker/course-decision`으로 읽는다). 단계는 강사 서명 선언 `it/process/procsvc/course_phase.json`으로 정한다 — 없으면 수업 단계, 서명 · 형식이 틀리면 process가 뜨지 않는다. PBL은 기한이 필수이고 지나면 수업 단계로 읽는다. 화면 · 설정 · `.env`로는 단계를 바꿀 수 없다 — 저장소 코드를 고쳐 다시 빌드하면 바뀌므로(학생이 받은 원래 판이 아니게 된다) 비용의 마지막 방어는 강의 중계 키의 한도다.

```bash
.venv314/Scripts/python.exe workspace/개발/scripts/course_phase_sign.py pbl <저장소 밖 비밀 키 파일> --expires 2026-12-31T23:59:59+09:00 --note "1기 PBL"
.venv314/Scripts/python.exe workspace/개발/scripts/course_phase_sign.py course <비밀 키 파일>    # 다시 수업 단계로
```

도구는 서명한 선언을 학생 PC와 같은 함수(`course_policy.load_phase`)로 먼저 읽어 보고, 공개 키가 `PHASE_KEYS`에 없거나(끝 `=` 유무와 상관없이 바이트로 비교) 기한이 이미 지났으면 선언 파일을 바꾸지 않고 멈춘다. 바뀐 `course_phase.json`을 커밋하고 `동기화.py push main`으로 올리면 학생이 `git pull` 뒤 시작할 때 적용된다. 키 쌍 만들기(`keygen`)와 비밀 키 형식은 그 파일 머리에 있다.

## 5. 개발 · 강사 도구 (`workspace/개발/scripts/`, 사용법은 각 파일 머리)

| 하려는 일 | 명령 |
|---|---|
| 단위 · 통합 테스트 전부 | `. workspace/개발/scripts/host_libpq.sh; HYD_TEST_DSN=postgresql://postgres:postgres@127.0.0.1:<업무 DB 포트>/hyd_test HYD_TEST_PORTAL_URL=http://127.0.0.1:<포털 포트> PYTHONUTF8=1 .venv314/Scripts/python.exe -m pytest -c workspace/개발/pytest.ini workspace/개발/tests` — `hyd_test`로 시작하는 버리는 DB만 받는다(테스트가 지우고 다시 만든다). 그래프 · 시계열 · 서비스는 테스트가 버릴 컨테이너 · 하위 프로세스로 띄운다(conftest 머리말) |
| 수업 한 바퀴(실라버스 포털 실습을 학생처럼, 키 있는 · 없는 모드) | `.venv314/Scripts/python.exe workspace/개발/scripts/class_round.py --out 작업/<날짜>_<제목>/실행/<이름>` — 결과 `summary.md` 맨 위가 실라버스 행 × 네 축(지원 · 끝까지 안전 · 키 없는 PC · 여러 번)의 됨 · 안 됨 · 확인 못 함. 펌프 · 팬 사건은 실습 93(PBL 단계에서 AI까지) |
| PBL 학생 자기 시나리오 실측(유압이 아닌 설비 — 지하철 공기 공급 장치, PBL 단계 · 워커 실제 AI) | `.venv314/Scripts/python.exe workspace/개발/scripts/pbl_student/pbl_round.py <명령> --work 작업/<날짜>_<제목>`(명령은 scan · check · prepare · case · branches · resume · close) — 데이터(MetroPT-3)는 git 밖 `<작업 폴더>/데이터/`에 받는다. 받는 명령 · 갈래 · 결과 자리는 그 파일 머리말 |
| 강사 AI 응답 저장 | `bash workspace/개발/scripts/record_replay.sh 작업/<날짜>_<제목>/실행/녹화`(키 필요, 처리 건 0인 새 상태에서) → `재생모드.md` |
| 개발용 호스트 워커 | 이 워커는 process · MCP 서버 넷에 이 PC에서 붙으므로, 먼저 `compose.override.yaml`에 `services: { process: { ports: ["127.0.0.1::8080"], environment: { WORKER_URL: "http://host.docker.internal:8097" } }, enterprise-mcp: { ports: ["127.0.0.1::8199"] }, dmn-mcp: { ports: ["127.0.0.1::8198"] }, enterprise-mcp-maint: { ports: ["127.0.0.1::8196"] }, enterprise-mcp-purchase: { ports: ["127.0.0.1::8195"] } }`를 적고 `docker compose up -d`(연 포트는 워커가 `docker compose port`로 찾는다. `WORKER_URL`은 포털 「에이전트 현황」이 이 워커를 보게 한다 — 상태 포트를 `HEALTH_PORT`로 바꿨으면 그 값). 그다음 `docker compose stop agent-worker` 뒤 `bash workspace/개발/scripts/run_worker_host.sh`(컨테이너 워커가 켜져 있거나 포트가 열려 있지 않으면 멈춘다 — 워커는 하나), 멈추기 `powershell -NoProfile -ExecutionPolicy Bypass -File workspace/개발/scripts/stop_worker_host.ps1`(워커 인증 파일 사본도 지운다). 다 쓰면 override 의 그 줄을 지우고 `docker compose up -d` |
| AI 사용 한도에 닿았을 때(학생 화면 「…시스템 관리자에게 알려 주세요」) | 업무 DB(psql · Supabase CLI)에서 PC 한도 `UPDATE hyd_course_grants SET calls=0, input_bytes=0, output_tokens=0 WHERE account='hyd';`, 한 단계만 `DELETE FROM hyd_course_runs WHERE account='hyd' AND todo_id='<작업 id>' AND state<>'OPEN';`. 비용 경계는 중계 키 한도라 풀어도 그대로다 |
| 온톨로지 생성물 다시 만들기 · 그래프 검사 | `.venv314/Scripts/python.exe workspace/개발/scripts/ontology_v2.py gen` · `validate` · `queries`(접속은 이 PC 스택 — 파일 머리) |
| 포털 id → 이름 사전 다시 만들기 | `portal_names.py` → `it/portal/www/names.json`(시작이 끝난 수업 그래프에서, 고정 재료로 — 파일 머리) |
| FUXA · Grafana 생성물 다시 만들기 | `build_fuxa_project.py` → `ot/fuxa/project.json`, `build_grafana_dashboard.py` → `it/grafana/provisioning/dashboards/hyd-trend.json` |
| 제공 문서 추출 · 검토 적재(명령줄) | `c3_ingest.py extract|commit … --out <폴더>`, 판단 채점 명령줄 `evaluate_judgment.py` |

## 6. 자주 나는 오류와 첫 조치

| 증상 | 첫 조치 |
|---|---|
| 시작이 4~5단계에서 「서비스 이름」을 대며 멈춤 | `docker compose logs <그 서비스>`. 지운 모듈을 다른 서비스가 아직 가져오는 경우는 테스트 `test_service_images.py`가 먼저 잡는다 |
| process `/healthz`가 503 | 본문의 `stopped_loops`(멈춘 반복 이름 · 까닭) · `errors`를 보고 `docker compose restart process` |
| AI 판단 · 승인 검사가 「설비 상태가 … 새로 들어오지 않았습니다」로 멈춘다 | process `/healthz`의 `plant_status.<설비>.age_s`(process가 든 설비 최신 상태의 나이, 평소 1초 안)를 본다. 크면 설비 · 수집 · Kafka 쪽이 멈춘 것이다(plant-sim → connect-ingest → redpanda 순으로 `/healthz`). 작은데 경보 접수 · 명령 응답이 늦으면 `kafka.receiving`(원천 접수 반복이 지금 기다리는 단계와 시작 시각)과 process 로그의 `source receipt step … took …s` 줄로 어느 단계(정책 조회 · 접수 · offset 커밋)가 느린지 본다 |
| 호스트 파이썬이 psycopg를 못 올린다(libpq DLL 차단) | `. workspace/개발/scripts/host_libpq.sh`를 먼저 source(서명된 libpq 사용 — 없으면 그 자리에서 알린다). Smart App Control은 끄지 않는다 |
| process가 에러 없이 다시 켜졌다(RestartCount 증가) | 커널 OOM 의심: `wsl -d docker-desktop -e sh -c "dmesg \| grep -i oom"` |
| 그래프 반영이 멈췄다 | `GET /api/graph-projections`의 `pending`(사건 · 판단) · `execution.rows` · `execution.conflicts`가 줄지 않음(충돌은 다시 보내지 않는다). 조회: `docker compose exec process python -m procsvc.projection_repair inspect --kind Incident --id <사건 id> --file /tmp/<이름>.json` → 비교를 확인한 뒤 같은 모듈의 `apply`(`--by --reason --request-id`)로 다시 반영 |
| 승인했는데 설비 응답이 없다 | 설비가 원격 수동이다 → 포털 결함 시뮬레이션 카드 **원격 자동** |
| FUXA 값이 `##.##` | `docker compose up -d --force-recreate fuxa-init` |
| 경보가 안 난다 | 감지기 상태 `curl -s 127.0.0.1:8088/svc/detector/api/detector/state`의 `assets.<설비>.patterns.<패턴>.phase` — 후보가 설비 시간 60초 유지돼야 경보(감지기 체크포인트는 경보 때와 5초마다) |
| 보전비 지표가 「부분 실적」 | 급한 조치 뒤에 남기는 점검 요청(「오일 쿨러 점검(팬 최대 운전 뒤)」)은 어느 절차로 할지 아직 정하지 않은 것이라 SOP 칸이 비어 있다(`work_orders.followup_task`). 절차가 없거나 업무 DB 정비 표준 작업표에 없는 SOP면 작업비를 셀 수 없어 「부분 실적」이고, 까닭에 그 할 일이 적힌다(`kpi.py`). 작업비의 원문 출처가 없으므로 표준 작업표에 값을 지어 넣지 않는다 |
| 포털 도구 연결이 서버를 거절한다 | HTTP 주소 서버만 받는다(명령형 stdio는 「명령형(stdio) 서버는 포털에 등록하지 않습니다 …」로 거절 — 명령형 실습은 모두 VS Code에서 연결하고 포털에 등록하지 않는다). 학생 서버 주소는 host.docker.internal · 사설 · 공인 주소를 받고, 루프백(localhost · 127.0.0.1 · ::1 — process 컨테이너 자신)과 링크로컬 · 미지정 · 멀티캐스트는 어떤 표기(10진 · 8진 숫자 IP 포함)로 적어도 거절한다(`mcp_check.address_problem`) |
| 포털 화면을 고치며 바로 보기 | 포털은 이미지로 굽는다(실행 중 손댄 파일이 옛 판 서비스 앞에 보이지 않게). 고치며 볼 때만 `compose.override.yaml`에 `services: { portal: { volumes: ["./it/portal/www:/usr/share/nginx/html:ro", "./it/portal/nginx.conf:/etc/nginx/templates/default.conf.template:ro"] } }` |
| 포털 → 서비스 길 | 화면은 같은 출처 `/svc/<서비스>/`만 부른다(nginx `it/portal/nginx.conf` — 크기 · 시간 한도, 꺼진 서비스는 JSON 502). 서비스 포트는 PC에 열지 않으므로 이 PC의 도구도 이 길로 부른다(위 「화면 주소」 문단) |
| 배속(`TIME_SCALE`, 기본 20)을 바꾼다 | `compose.override.yaml`에 plant-sim · detector · process의 `TIME_SCALE`을 함께 적고, 감지기는 `DETECTOR_STATE_PATH: /data/detector-scale<N>.sqlite3`도(저장 상태의 배속이 다르면 감지기가 켜지기를 거절한다). agent · dmn-mcp는 process `GET /api/time-scale`에서 읽는다. 수업 압축 `PROCESS_WAIT_COMPRESSION`(기본 360 — 배속 20과 곱해 7200배, 업무 시간 하루가 12초 · 납기 5일이 1분)은 process에 적는다 |

## 7. 확인하지 못한 것 · 아직 정하지 않은 것

**확인 못 함**
- 설치 실행 파일(관리자 승인 창이 필요해 건너뜀), Mac 경로, 실제 PC 재부팅 뒤 Docker Desktop 기동까지 포함한 시간.

**알고 두는 위험**
- 업무 DB 포트(이 PC 64322 등)는 `supabase start`가 PC 밖(0.0.0.0)에도 연다 — 비밀번호는 기본값이고 Supabase CLI에는 묶을 주소 설정이 없다. 지금은 수업 PC 방화벽에 맡긴다.
- 공용 PC: 설치가 사용자 폴더 밖 저장소에 「로그인한 모든 계정 수정」 권한을 주므로(`scripts/install_windows.ps1`) `.env`의 중계 키를 다음 계정도 읽는다. 학생 한 명 전용 PC면 문제없다. 근본 해결은 키를 계정별 자리로 옮기는 것 — 키를 읽는 곳 `scripts/hyd_env.py`와 README 안내를 함께 바꾼다.

**정한 것과 되돌리는 법**
- PBL 단계 선언의 서명 키: 제공 문서 추출 묶음에 서명한 강사 키를 함께 쓴다(`course_policy.PHASE_KEYS`, 서명 영역이 달라 서로 재사용은 안 됨). 따로 쓰려면 `course_phase_sign.py keygen <저장소 밖 파일>` 뒤 화면에 나온 공개 키로 `PHASE_KEYS`를 바꾼다.
- 녹화가 없는 AI 단계(교대 보완 2 · 재작업 · 재평가)는 `재생모드.md` 7절.
- 지운 것 — 로그인 연결: process `mcp_oauth.py`(외부 계정 로그인 OAuth · 접속키 · 간편 연결 API `/api/mcp/connections*`) · `mcp_worker_relay.py` · `oauth_access_log.py` · `worker_credentials`의 중계 승인, 포털 `mcpConnections.js · .css`와 도구 연결 화면의 「서비스 연결」 자리, compose `HYD_MCP_OAUTH_*`, 워커 `runtime_credentials.py`. 까닭: 암호화 키 파일을 만드는 곳이 없어 모든 PC에서 503이었고 실라버스 · 교재 · 랩에 쓰는 곳이 0, 토큰이 필요한 서버는 `${SECRET:이름}` + 비밀 값 표로 된다. 되살리려면 main `04efb988^`에서 그 파일들을 가져오고 키 파일을 process 시작 때 만드는 곳을 새로 둔다.
- Supabase Studio · REST · 로그인(업무 DB의 쓰지 않는 컨테이너)은 꺼 두었다. 개발 PC에서 켜려면 `it/supabase/config.toml`의 해당 칸(켜면 그 파일 머리의 문제가 그 PC에서 되살아난다).
- 경계 타이머의 시계: 그 타이머가 감싼 일의 시계(사람 일 = 벽시계, 설비 · 대기 = 배속). 되돌리려면 `procsvc.engine.timer_scale` 한 곳.
- 학생의 선택이 결과로 돌아오게 한 것(2026-11-14):
  - 정비 수행(`svc:maintenance`)은 흐름이 부품을 적지 않으면 승인한 조치 방법(SOP)이 지식 지도에서 다루는 원인의 외란 변수 · 구성 요소만 가상 설비에서 되돌린다(`service_parts.maintenance_scope`, 지식 id → 가상 설비 변수의 표는 `ot/plant-sim` `plantsim.plant.COMPONENTS` 한 곳). 조치가 설비의 실제 결함을 다루지 않으면 결함이 남아 효과 확인에서 「미달」이 된다. 수업 흐름 A의 `T_fix`에서 `component: cooler`를 뺐다.
  - 예비품 구매(흐름 C)는 승인 → 발주 → 공급사 리드타임만큼 대기(하루가 12초) → 입고 · 검수다. 검수는 업무 DB가 정한다(마이그레이션 074): 불합격 수량 = 발주 수량 × 그 공급사 견적 불량률을 반올림, 불합격분은 반품, 합격분만 재고에 오른다. 전량 합격이면 「입고 완료」, 반품이 있으면 「미달」(부분 입고)이다. 로트 번호는 발주 번호에서 만든다.
  - [공급사 납기 지연](`POST /api/scenario/C/delay`, 업무 거래 `skill:delay-delivery`, 5일)은 진행 중인 예비품 구매 처리 건의 열린 발주에만 걸린다. 입고 단계가 입고 예정 때 그 통보를 읽어 더 기다리고, 그 사이 납기 초과 타이머 `B_late`(발주 뒤 6일 = 72초)가 울려 「지연」 결과 보고(구매팀장에게도)로 끝난다. 발주는 열린 채 남는다 — 결함 시뮬레이션의 [초기화]가 닫는다. 화면은 `GET /api/scenario/status`의 `scenarios.C.events`로 단추를 그린다.
  - 대기 압축을 60에서 360으로 올렸다(`compose.yaml` 한 곳). 되돌리려면 그 값 하나. 올리면 시간 단위 대기(예정된 정비 시간까지 9시간)가 27초에서 4.5초로 함께 줄어든다.
- 학생이 자기 시스템을 연결하는 길(2026-11-14 — 끝까지 밟는 시험은 `workspace/개발/tests/test_student_system_link.py`):
  - 내 도구 서버는 만들 수 있는 단계에서만 지운다. 지우기(`DELETE /api/mcp/servers/{이름}`)와 도구 서버 되돌리기(`POST /api/mcp/reset`)는 등록과 같은 문(`course_policy`의 `tool_servers.register`)이고, 전체 [기준으로 되돌리기]도 그 문이 닫힌 단계에서는 내 서버와 비밀 값을 남기고 그렇게 말한다. 저장된 서버의 연결 검사와 읽기 도구 써 보기는 어느 단계에서나 된다.
  - 서버를 지우기 전에 그 서버를 쓰는 에이전트와 흐름 단계(「승인 뒤 MCP 호출」 — 최신 판본과, 옛 판본으로 진행 중인 처리 건의 판본)를 함께 본다(`mcp_dependencies.steps_using`). 쓰는 것이 있으면 409, `force=true`면 지우고 그 단계는 실행될 때 「도구 서버 '…'가 등록되어 있지 않습니다 — [도구 연결]에서 같은 이름으로 등록한 뒤 이 단계를 다시 수행하세요」로 멈춘다.
  - 「승인 뒤 MCP 호출」의 실패는 둘로 가른다. 쓰기 요청을 서버에 보내지 않은 것이 확실한 실패(등록 없는 서버 · 꺼진 서버 · 없는 도구 · 맞지 않는 입력 — `mcp_check.call_effect`의 `sent: false`)는 정해진 횟수만큼 다시 시도하고 그 까닭으로 멈춘다. 보낸 뒤의 실패는 서버가 같은 호출을 알아볼 열쇠(`idempotency_key` 입력)를 받지 않으면 다시 보내지 않고 「외부 결과를 확인」하라고 멈춘다.
  - 역할의 정본은 업무 DB(`users`의 `role:*` 행과 `role_members`)다. 지식 그래프의 Role 노드는 process가 그 목록으로 맞춘다(`agent_authoring.project_roles` — 역할을 만들고 지울 때와 1분마다). 그래프가 아는 것은 등급(level)과 소속 부서뿐이고, 포털에서 만든 역할의 등급은 종류에서 정한다(operator 1 · manager 2). 조치 방법이 승인 역할로 쓰는 역할은 지우지 않는다.
  - [기준으로 되돌리기](`POST /api/config/reset`)는 지식도 되돌린다: 포털의 검토 화면으로 적재한 문서 판(기본 제공 판이 맨 위가 될 때까지 — 기본 제공 판이 없는 내 문서는 비운다), 화면에서 만든 조치 방법(`DELETE /api/kg/skills/{id}` — `skill_graph.remove`), 업무 DB 표 정의 묶음. 이미 있는 묶음별 되돌리기를 차례로 부르며(`config_bundle.knowledge_reset`), 어느 하나가 되돌려지지 않으면 구성을 지우기 전에 멈추고 무엇이 왜인지 말한다. 판단 이력은 되돌리기를 막지 않는다 — 처리 건에서 고른 조치 방법 · 진단한 원인이 빠지면 그 기록은 남고 지식 지도의 연결만 빠진다(같은 지식을 다시 넣으면 다시 이어진다, `manual_graph.detach_history`). 학생이 등록 이력에서 비운 기본 제공 문서는 되돌리기도 시작도 다시 채우지 않고 응답의 `base_missing`으로 알린다. 응답의 `removed` · `kept`가 실제로 지운 것과 남긴 것이다. 처리 건 기록, 모의 업무 시스템과 가상 설비의 상태는 건드리지 않는다(결함 시뮬레이션의 [초기화]).
- 2026-12-23 포털 전체 점검에서 정한 것(main 55788fd2, 시험 `test_engine_takeover.py` · `test_engine_scenes.py`):
  - 같은 경보가 다시 울리면: 앞 처리 건이 같은 흐름 · 같은 판본이면 새 건을 열지 않고 「같은 경보 n번 더 울림」으로 센다. 새로 배포한 흐름이나 판본이면 새 건이 이어받는다 — 승인을 기다리던 앞 건은 「새 처리 건에 넘김」으로 끝나고, 이미 승인한 앞 건은 하던 일만 마친다(두 건이 설비에 명령을 따로 보내지 않게). 되돌리려면 `instances.py`에서 `_yield_case`를 부르는 두 곳(`_take_over` · `reconcile_terminal_incidents`)을 뺀다.
  - 되돌아와 다시 승인하는 그림: 앞 승인으로 이미 정비 요청이나 발주를 냈으면 판단을 새 번호(끝에 `-2`)로 다시 묻는다(`decisions.reissue`) — 업무 시스템이 같은 판단의 같은 거래로 보고 거절하지 않게.
  - 학생이 그린 흐름은 수업 중에도 가져오기 · 설정 · 등록 · 배포 · 시작이 된다. 인계안 작성 단계에는 내가 만든 에이전트도 붙는다(11회차, 사용자 2026-12-23 「완전 근본대로」 — 그림도 흐름 이름도 따지지 않는다). 키 있는 PC에서는 그 에이전트와 스킬로 실제 AI가 돌고, 키 없는 PC에서는 저장된 답이 나오면서 그 글이 내 에이전트의 것이 아니라고 말한다(`재생모드.md` 6절). 판단 단계는 그 경보의 저장된 답을 낸 에이전트만 맡는다(`course_policy.Policy.student_slot`).
  - 문서 등록은 한글(hwp · hwpx) · 워드 · 엑셀 · 파워포인트를 읽지 않고 「PDF로 저장해 올리세요」로 안내하고(`manual_sources.OTHER_FORMATS`), 표 정의는 PostgreSQL의 것만 읽는다(`ddl.py`).
  - 결함처럼 보여도 그대로 두는 것: 효과를 재지 않은 흐름이 「정상」으로 보고하는 것(9회차 실습이 찾아내는 장면), 처리 건 화면 맨 아래에 판본 2부터만 판본을 적는 것(판본 1은 처리 건 정보에 있다), 도구 결과의 영어 이름 `records`와 실행 기록에서 「경보 읽기」가 줄로 서지 않는 것(6회차 대본이 말로 풀어 준다), 문서 검토의 「지식 후보」 · 「제외」 이름과 규칙을 그 자리에서 고칠 수 없는 것(4회차 대본), 정비하는 동안 가상 설비가 서지 않는 것.

**사용자 결정 대기(선택지 · 지금 상태)**
- 교대 인수인계 정의가 두 벌이다(학생이 가져오는 `ShiftHandover`, 제공 정의 `shift_handover` — 같은 녹화 자리). 제공 정의를 지우면 관리할 곳이 줄지만 녹화 도구 · 교재 참조를 함께 고쳐야 한다.
- 학생 도구 서버가 컨테이너 망 안 서비스 이름(process · supabase · enterprise-mcp 등)을 가리키는 것을 막을지 — 지금: 막지 않음(기준 서버와 같은 이름 자리라 PBL에서 학생이 기준 서버를 직접 등록해 보는 길). 막으려면 `mcp_check.address_problem`에 compose 서비스 이름 거절을 더한다.
- 「그다음 예정된 정비 시간」을 월간 창으로 볼지 — 바꾸면 교재 값 1,950 / 1,959 / 2,230 h가 바뀐다(덱 `제작도구/온라인/decks/integrated/day10/통합반_10일차.md` 781 · 788줄 등, 결정이 나면 다시 잰 값으로). PR-7.2 문장과 표 중 어느 쪽이 목표 재고 정의인지, 정기 정비 부품 예약에 입고 예정을 셀지.
- XG5000(LS 산전 PLC 편집 프로그램, 394 MB): README · `scripts/install_windows.ps1`이 설치를 안내하지만 이 과정 실라버스 · 실습에 쓰는 곳이 0이다(「직접 설치」 결정은 선행 SCADA 교육 때문일 수 있음). Smart App Control이 켜진 PC에서는 4.73도 4.83도 설치되지 않고(서명 없는 MSI · DLL이 막힌다 — 4.73은 「오류 1723 … DeletePrevious」), 끄고 설치한 뒤 다시 켜면 XG5000이 실행되지 않는다(이 PC에서 실측 2026-12-29). LS ELECTRIC도 켜 둔 채 설치할 방법이 없다고 답했다(ssq.ls-electric.com Q&A 33070). 그래서 이 PC는 사용자 지시로 꺼 두고 4.73을 깔았다. 끈 뒤에도 Windows 보안 → 앱 및 브라우저 컨트롤에서 다시 켜진다(26H2 빌드 26300, 「추가 진단 데이터 보내기」를 켠 상태에서 확인). 끝까지 가지 못한 설치는 한컴오피스 2022가 쓰는 32비트 Visual C++ 2013을 지운 채 멈출 수 있으니 `C:\Windows\SysWOW64\msvcr120.dll`이 남았는지 본다. 선택지: 그대로 / 두 줄을 지움.
- 수업 데이터 보관 기간: 처리 건 · 처리 기록 · 알림 · 사건 스냅숏을 지금은 지우지 않는다(데이터 비우기는 §3). 선택지: 그대로 / 기간을 정해 지움.
- 순위의 선례 몫: 미리 넣은 예시 사례(seeded)만 세는데 수업 그래프에는 그런 사례가 없어 늘 0이다(교재 03회차 「해당 선례가 반영되지 않으면 그 성분도 영」과 같음). 선택지: (가) 지금대로 (나) 승인으로 쌓인 사례를 셈 — `templates/t3_precedents.cypher`의 `seeded = true` 한 줄, 같은 처리 건을 다시 하면 순위가 바뀌어 녹화 재생 · 교재 수치가 흔들린다 (다) 수업 지식 id로 예시 사례를 서명 묶음과 함께 넣음 (라) 선례 성분을 정책 · 화면 · 교재에서 지움. 지금: (가).
- 강사 서명 묶음(`course_extractions.json`) 재검토: PM-02 「씰 키트 가용 0 → 시행 안 함」이 패키지 SOP에 걸려 What-if가 반응하지 않음, HM-8 팬 점검 규칙이 원문에 없는 FAN_VIBRATION 조건, 원문에 없는 절차 번호(SOP-PM-2-9 · SOP-PR7-7) 표시, HM-8 벨트 교체(SOP-FAN-12)를 고르는 후보 규칙이 없어 카드로 나오지 않음. 선택지: 강사가 고쳐 다시 서명 / 그대로(지금 — 실제 승인 판단은 `maintenance_policy`가 키트 부족을 막는다). 같은 재서명 거리: 설비 감지 패턴(냉각 성능 저하 등)의 근거를 원문 절 노드(HM-8.3 · PM-2.9 · PM-2.10 · PR-7.2)에 직접 잇기 — 절 노드 id 가 PC마다 다르게 만들어져(`manual:<테넌트 해시>:<문서 id>:…:section:…`, 첫 적재 문서 id 는 임의값) 시드가 잇지 못한다. 지금: 시드의 출처 노드가 그 절 번호를 가리킨다(`ks:monitoring-hm-8` · `-pm-02` · `-pm-02-fan` · `-pr-07`, 문서에 없는 기준만 `ks:monitoring-standard`). 선택지: 강사가 패턴 근거를 서명 묶음에 넣어 다시 서명하고 수업 지식 적재가 그 근거를 그 절에 잇게 함 / 그대로(지금).
