#!/usr/bin/env bash
# 실습 스택을 한 번에 켠다(학생 PC · 강사 PC 공통). setup 폴더의 시작.bat(Windows, Git Bash) · 시작.command(Mac)가 부른다.
# 하는 일: Docker 확인 → .env · 이 PC 값 준비(키 확인 → AI 단계 방식, 프로젝트 이름 · 포트) → 업무 DB(Supabase, 새 마이그레이션 적용)
#          → 시스템 · AI 워커 빌드 · 기동 → 서비스 확인 → 기본 제공 흐름 배포 → 수업용 기본 지식 → AI 단계 확인.
# 학생이 .env에 채우는 것은 LLM_API_KEY 한 줄(강의 중계 키)뿐이다. 키가 있으면 AI 단계는 실제 AI(live), 없으면 강사가 미리 진행해
# 저장소에 올린 응답(it/agent-worker/replay/)을 재생한다(replay). 이 PC 값은 git 밖(.env · .hyd-runtime/ · it/supabase/.env)에만 쓴다.
# 강사 AI 응답 저장: bash scripts/start_all.sh --record (키 필요, AI_MODE=record) — 보통은 강사용 저장 도구가 부른다.
set -euo pipefail
RECORD=''
case "${1:-}" in --record) RECORD=1;; "") ;; *) printf '[멈춤] 알 수 없는 인자: %s (쓸 수 있는 것: --record)\n' "$1" >&2; exit 1;; esac
# The distributed launcher must work independently of the Windows account's
# console/code-page defaults, including Python subprocesses printing Korean.
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd "$(dirname "$0")/.."

say() { printf '\n== %s\n' "$*"; }
die() { printf '\n[멈춤] %s\n' "$*" >&2; exit 1; }

. scripts/windows_paths.sh
. scripts/macos_paths.sh
. scripts/versions.txt
. scripts/docker_answers.sh
ENGINE_WAIT_S=${HYD_ENGINE_WAIT_S:-180}      # Docker 엔진을 기다리는 벽시계 초(안내 글의 「최대 3분」)
INSTALL_ENTRY='설치.bat'; START_ENTRY='시작.bat'; STOP_ENTRY='끄기.bat'
if [ "$(uname -s)" = Darwin ]; then INSTALL_ENTRY='설치.command'; START_ENTRY='시작.command'; STOP_ENTRY='끄기.command'; fi

# 창이 늦게 떠 두 번 누르면 두 시작이 같은 .env · 업무 DB 를 동시에 고친다 — 하나만 돌게 한다(끝나지 못한 앞 시작의 표시는 넘겨받는다)
LOCK=.hyd-runtime/start.lock
mkdir -p .hyd-runtime
if ! mkdir "$LOCK" 2>/dev/null; then
  other=$(cat "$LOCK/pid" 2>/dev/null || true)
  if [ -n "$other" ] && kill -0 "$other" 2>/dev/null; then die "다른 창에서 시작이 이미 진행 중입니다. 그 창이 끝난 뒤 필요하면 다시 실행하세요."; fi
  rm -rf "$LOCK"; mkdir "$LOCK"
fi
echo $$ > "$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT

say "1/8 Docker 확인"
docker_ok=''
if docker_answers; then docker_ok=1; fi
if [ -z "$docker_ok" ] && [ "$(uname -s)" = Darwin ]; then
  echo 'Docker Desktop을 엽니다. 초기 설정·약관 동의를 완료하세요(최대 3분 대기).'
  open -a Docker || die "Docker Desktop을 열지 못했습니다. $INSTALL_ENTRY 로 설치를 확인하세요."
  if docker_wait "$ENGINE_WAIT_S"; then docker_ok=1; fi
fi
if [ -z "$docker_ok" ] && [ -n "${DD_EXE:-}" ] && [ -f "$DD_EXE" ]; then   # Windows(Git Bash): 꺼져 있으면 켜고 엔진이 뜰 때까지 기다린다
  # 약관 동의는 Windows 계정마다 이 파일에 적힌다. 동의 전에는 엔진이 켜지지 않으므로, 동의를 기다리는 시간은 엔진을 기다리는 3분에 넣지 않는다
  docker_terms_accepted() { grep -qE '"LicenseTermsVersion"[[:space:]]*:[[:space:]]*[1-9]' "$(cygpath -u "$APPDATA")/Docker/settings-store.json" 2>/dev/null; }
  docker_desktop_running() { tasklist.exe //FI 'IMAGENAME eq Docker Desktop.exe' 2>/dev/null | grep -qi 'Docker Desktop.exe'; }
  open_docker_desktop() {
    HYD_STYLE=$1 HYD_DOCKER_DESKTOP_EXE="$(cygpath -w "$DD_EXE")" powershell.exe -NoProfile -Command 'Start-Process -WindowStyle $env:HYD_STYLE -FilePath $env:HYD_DOCKER_DESKTOP_EXE' >/dev/null 2>&1 ||
      die "Docker Desktop을 켜지 못했습니다. 시작 메뉴에서 Docker Desktop을 직접 열어 'Engine running'이 된 뒤 다시 실행하세요."
  }
  if docker_terms_accepted; then
    open_docker_desktop Hidden
  else
    open_docker_desktop Normal
    printf '\n★ Docker Desktop 창에서 약관을 확인하고 「Accept」를 눌러 주세요. 누르면 나머지는 저절로 이어집니다(누를 때까지 기다립니다).\n  창이 안 보이면 작업 표시줄의 Docker 아이콘을 누르세요.\n\n'
    seen=''
    for (( i = 1; ; i++ )); do
      if docker_terms_accepted || docker_answers; then break; fi
      if docker_desktop_running; then seen=1
      elif [ -n "$seen" ]; then die "약관에 동의하기 전에 Docker Desktop이 닫혔습니다. $START_ENTRY 을 다시 실행하고 Docker Desktop 창에서 「Accept」를 누르세요."
      elif [ "$i" -gt 12 ]; then die "Docker Desktop이 켜지지 않습니다. $INSTALL_ENTRY 을 다시 실행해 결과 표의 Docker Desktop · WSL 줄을 확인하세요."; fi
      sleep 5
    done
  fi
  echo "Docker 엔진이 준비될 때까지 최대 3분 기다립니다."
  if docker_wait "$ENGINE_WAIT_S"; then docker_ok=1; fi
fi
command -v docker >/dev/null 2>&1 || die "docker 명령이 없습니다. $INSTALL_ENTRY 으로 Docker Desktop 설치를 확인하세요."
[ -n "$docker_ok" ] || [ "$HYD_DOCKER_RC" -ne 2 ] || die "Docker가 제때 답하지 않았습니다(PC가 바쁘거나 Docker가 켜지는 중일 때 그렇습니다). 다른 프로그램을 닫고 $START_ENTRY 을 다시 실행하세요. 여러 번 해도 같으면 Docker Desktop 창에 「Engine running」이 보이는지 확인하세요. 안 보이면 $INSTALL_ENTRY 을 다시 실행해 결과 표의 WSL · 가상화(BIOS) 줄을 보세요."
[ -n "$docker_ok" ] || die "Docker가 응답하지 않습니다. Docker Desktop을 열어 약관 동의 창이 있으면 동의하고, 'Engine running'이 된 뒤 다시 실행하세요. Windows에서 Docker Desktop이 켜지지 않으면 $INSTALL_ENTRY 을 다시 실행해 결과 표의 WSL · 가상화(BIOS) 줄을 확인하고, 설치 뒤 PC를 다시 켜지 않았다면 다시 켭니다."
docker compose version >/dev/null 2>&1 || die "docker compose가 없습니다. Docker Desktop을 최신으로 설치하세요."
# 이 시스템의 이미지는 모두 Linux 컨테이너다. Windows 컨테이너 모드에서는 이미지 받기가 뜻 모를 오류(no matching manifest)로 멈춘다
[ "$HYD_DOCKER_OS" = linux ] || die "Docker Desktop이 Windows 컨테이너 모드입니다. 작업 표시줄의 Docker 아이콘을 오른쪽 클릭해 'Switch to Linux containers...'를 누르고, 바뀐 뒤 다시 실행하세요."
echo "ok"

say "2/8 .env · 이 PC 값 준비"
[ -f .env ] || { cp .env.example .env; echo ".env.example을 복사해 .env를 만들었습니다."; }
. scripts/find_python.sh
[ "${#PYTHON[@]}" -gt 0 ] || die "Python $PYTHON_MIN 이상이 필요합니다. $INSTALL_ENTRY 을 실행하세요."
# 키 유무는 .env 해석기 한 벌(scripts/hyd_env.py — Docker Compose 와 같은 규칙)로만 본다. 키 값은 화면에 내지 않는다
AI_MODE_WANT=$("${PYTHON[@]}" scripts/hyd_env.py ai-mode ${RECORD:+--record}) || die "AI 단계 방식을 정하지 못했습니다. 바로 위의 안내대로 .env를 고친 뒤 다시 실행하세요."
case "$AI_MODE_WANT" in
  record) echo "AI 단계: 응답 저장(실제 AI로 진행하며 응답을 it/agent-worker/replay/ 에 저장)";;
  live) echo "AI 단계: 실제 AI(강의 중계)";;
  replay) echo "AI 단계: AI 키가 없어 준비된 응답을 재생합니다. 키를 받았다면 .env의 LLM_API_KEY= 뒤에 넣고 $START_ENTRY 을 다시 실행하세요.";;
esac
# 프로젝트 이름 · 포트: 같은 폴더면 그대로, 옮긴 폴더면 이어받고, 다른 폴더가 쓰는 이름 · 다른 프로그램이 쓰는 포트는 피한다(까닭은 위에 출력)
"${PYTHON[@]}" scripts/prepare_ports.py || die "이 PC의 프로젝트 이름 · 포트를 준비하지 못했습니다. 바로 위의 까닭대로 고친 뒤 다시 실행하세요."
# 기본 포트 → 이 PC의 바깥 포트(.hyd-runtime/ports.json — 방금 정한 표. 6 · 7 · 8단계 스크립트도 이 표의 포털 포트로 서비스를 부른다 — 서비스 포트는 PC 에 열지 않는다)
PORTAL="http://127.0.0.1:$("${PYTHON[@]}" scripts/prepare_ports.py port 8088)"
# 이 뒤의 compose 는 .env 의 AI_MODE · 포트 · 업무 DB 이름을 쓴다. 이 창에 다른 값(빈 값 포함)이 남아 있으면 그것이 이기므로 비운다
unset COMPOSE_PROFILES AI_MODE HYD_SUPABASE_PROJECT

say "3/8 업무 DB(Supabase) 켜기 · 업데이트"
command -v npx >/dev/null 2>&1 || die "npx(Node.js)가 없습니다. $INSTALL_ENTRY 을 실행하세요."
SUPA=(npx -y "supabase@$SUPABASE_CLI")   # it/supabase/.env(2단계가 씀)의 이 PC 업무 DB 이름 · 포트를 CLI 가 스스로 읽는다
supa_start() { ( cd it/supabase && "${SUPA[@]}" start >/dev/null ) || die "업무 DB(Supabase)가 켜지지 않았습니다. 위 오류에 포트가 겹친다는 내용(port is already allocated)이 있으면 $STOP_ENTRY 로 끈 뒤 다시 실행하세요. 이미지를 받다가 멈췄으면(timeout · connection · TLS) 인터넷 연결을 확인하고 다시 실행하세요 — 받은 데까지는 이어서 받습니다. 그래도 같으면 도움을 요청할 때 위 메시지를 그대로 전해 주세요."; }
supa_start
# CLI 는 업무 DB 컨테이너가 켜져 있으면 빠진 컨테이너 · 시드를 채우지 않는다 — 처음 시작이 도중에 끊겨 남은 DB 와 빠진 메일함을 여기서 바로잡는다(prepare_ports.db_state)
db_state=$("${PYTHON[@]}" scripts/prepare_ports.py db-state) || die "업무 DB 의 상태를 확인하지 못했습니다. 바로 위의 까닭대로 고친 뒤 다시 실행하세요."
case "$db_state" in
  ok) ;;
  restart)
    echo "업무 DB 의 컨테이너 일부가 없거나 꺼져 있어 업무 DB 를 다시 켭니다(쌓인 데이터는 그대로)."
    ( cd it/supabase && "${SUPA[@]}" stop >/dev/null ) || die "업무 DB(Supabase)를 다시 켜려고 끄지 못했습니다. 도움을 요청할 때 위 오류를 그대로 전해 주세요."
    supa_start;;
  reinit)
    echo "업무 DB 가 처음 준비(구조 · 기본 데이터)를 마치지 못한 채 남아 있습니다(처음 시작이 도중에 끊긴 PC). 이 업무 DB 에는 아직 실습 기록이 없어, 비우고 처음부터 다시 준비합니다."
    ( cd it/supabase && "${SUPA[@]}" stop --no-backup >/dev/null ) || die "처음 준비를 마치지 못한 업무 DB 를 비우지 못했습니다. 도움을 요청할 때 위 오류를 그대로 전해 주세요."
    supa_start;;
  *) die "업무 DB 상태를 알 수 없습니다: $db_state";;
esac
# supabase start는 이미 만든 DB에 새 판의 마이그레이션을 적용하지 않는다. 새 판의 업무 시스템이 그 표를 기다리다 멈추지 않게 여기서 적용한다
( cd it/supabase && "${SUPA[@]}" migration up --local ) || die "업무 DB 업데이트(마이그레이션)가 실패했습니다. 도움을 요청할 때 위 오류의 파일 이름을 그대로 전해 주세요."
# 업무 DB 를 부르는 서비스는 이 시스템의 망(compose.yaml business-db)에서 업무 DB · 메일함을 db.supabase.internal · inbucket 으로 부른다. 그 망을 만들고
# 업무 DB 가 켤 때마다 새로 만드는 두 컨테이너를 붙이며, 다시 만들어야 하는 서비스 컨테이너는 지워 4단계가 다시 만들게 한다 — 지워진 옛 망을 기억해 켜지지
# 못할 것과, 업무 DB 가 비워져 새로 만들어지기 전에 켜져 옛 DB 에 넣은 것을 새 DB 에 다시 넣지 않을 것(prepare_ports.stale_services). 이름 붙은 볼륨 —
# 실습 기록 — 은 그대로(까닭은 compose.yaml 의 business-db 머리말)
stale=$("${PYTHON[@]}" scripts/prepare_ports.py db-net) || die "업무 DB 의 망을 준비하지 못했습니다. 바로 위의 까닭대로 고친 뒤 다시 실행하세요."
if [ -n "$stale" ]; then
  echo "업무 DB 가 새로 만들어졌거나 그 망이 바뀌어, 업무 DB 를 쓰는 이 서비스는 다시 만듭니다: $stale"
  docker compose rm -f -s -v $stale >/dev/null || die "다시 만들 서비스($stale)를 지우지 못했습니다. 도움을 요청할 때 위 오류를 그대로 전해 주세요."
fi

say "4/8 시스템 · AI 워커 빌드 · 기동 (처음은 이미지 받기 · 빌드로 10분 넘게 걸릴 수 있습니다)"
# --remove-orphans: 새 판이 compose 에서 뺀 서비스의 옛 컨테이너(예: 2026-11-17 에 mosquitto ot-broker 로 바꾼 emqx)를 지운다. 남겨 두면 그 컨테이너가
# 계속 돌며 메모리와 바깥 포트를 쥐어, 같은 포트를 여는 새 서비스가 「port is already allocated」로 뜨지 못한다(끄기도 compose 에 없는 그 컨테이너를
# 멈추지 않는다). 지우는 것은 이 폴더 프로젝트의 compose 가 만든 컨테이너뿐이다 — 선택 도구(프로필) 서비스 · 이름 붙은 볼륨(실습 기록)은 그대로다
if ! docker compose up -d --build --remove-orphans; then
  # 지식 지도 준비(kg-seed)가 내용 검사에서 멈췄으면 그 까닭과 되돌리는 길을 말한다 — AI 판단 서비스(agent · dmn-mcp)는 이 준비가 끝나야 켜진다.
  # 검사는 기본 제공 지식(시드)과 판단 결정표 규칙의 꼴만 본다(it/neo4j/v2/seed_checks.cypher 머리말) — 포털로 넣은 문서 · 표 정의 · 조치 방법은 걸리지 않고, 지식 지도를 Neo4j Browser 등으로 직접 고치면 걸린다
  seed_log=$(docker compose logs --no-log-prefix --tail 60 kg-seed 2>/dev/null || true)
  if printf '%s\n' "$seed_log" | grep -q 'kg-seed FAILED read-back'; then
    printf '\n지식 지도 내용 검사가 짚은 곳:\n' >&2
    printf '%s\n' "$seed_log" | grep -E '^CHECK (FAILED|ERROR)' | sed 's/^/  /' >&2 || true
    kg_volume=$(docker volume ls -q --filter label=com.docker.compose.volume=neo4j-data --filter "label=com.docker.compose.project=$(docker compose config --format json 2>/dev/null | "${PYTHON[@]}" -c 'import json,sys; print(json.load(sys.stdin)["name"])' 2>/dev/null)" | head -1 || true)
    die "지식 지도의 내용 검사가 실패해 AI 판단 서비스(agent · dmn-mcp)를 켜지 않았습니다. 위 줄이 짚은 것은 기본 제공 지식(설비 · 경보 패턴 · 지표 · 판단 결정표)이나 판단 규칙의 꼴인데, 그 항목이나 이어진 선이 빠졌거나 바뀌었습니다 — 포털에서 넣은 문서 · 표 정의 · 조치 방법으로는 생기지 않으므로, 지식 지도를 Neo4j Browser 등에서 직접 고친 것이 까닭입니다. 되돌리는 길 (1) 지우거나 고친 것을 Neo4j Browser에서 다시 만든 뒤 $START_ENTRY 을 다시 실행합니다. (2) 다시 만들 수 없으면 지식 지도를 비우고 처음부터 채웁니다: $STOP_ENTRY 실행 → 터미널에서 'docker compose down' 과 'docker volume rm ${kg_volume:-<프로젝트 이름>_neo4j-data}' → $START_ENTRY 실행. 기본 제공 지식은 다시 들어가고, 직접 적재한 문서 · 표 정의 · 화면에서 만든 조치 방법은 다시 넣어야 합니다(업무 DB의 처리 건 기록은 그대로입니다)."
  fi
  die "시스템을 켜지 못했습니다. 위 오류가 무엇인지에 따라: 이미지 받기 · 빌드 중 네트워크 오류(pull · pip · timeout · TLS)면 인터넷 연결을 확인하고 다시 실행하세요(받은 데까지는 이어집니다). 'port is already allocated'면 $STOP_ENTRY 로 끈 뒤 다시 실행하세요. 어떤 서비스가 unhealthy · exited 로 나오면 'docker compose logs <그 서비스 이름>'의 마지막 줄이 까닭입니다."
fi
# MQTT 브로커 셋은 붙여 쓰는 설정 폴더(ot/broker · dmz/broker · ot/bridge)를 켤 때 한 번만 읽는다. compose 는 그 파일의 내용이 바뀐 것을 보지 않아,
# 스택이 떠 있는 채로 설정만 바뀐 새 판을 받으면 컨테이너를 다시 만들지 않고 옛 설정으로 계속 돌린다(2026-11-17 실측: 브리지가 지운 emqx 를 찾느라
# 공장 쪽 다리가 끊긴 채 남았다). 그래서 시작마다 다시 켠다 — 몇 초 걸리고, 거기 붙는 서비스들은 스스로 다시 붙는다
docker compose restart ot-broker dmz-broker ot-bridge || die "MQTT 브로커(ot-broker · dmz-broker · ot-bridge)를 다시 켜지 못했습니다. 도움을 요청할 때 위 오류를 그대로 전해 주세요."
# 새 판이 compose 에서 뺀 볼륨은 down -v 도 지우지 않는다 — 옛 컨테이너가 새 판으로 바뀐 지금 지운다(지울 이름은 prepare_ports.py 의 표 하나)
"${PYTHON[@]}" scripts/prepare_ports.py retire || die "지금 판이 쓰지 않는 옛 볼륨을 정리하지 못했습니다. 도움을 요청할 때 바로 위의 까닭을 그대로 전해 주세요."

say "5/8 서비스 확인 (최대 3분 기다립니다)"
"${PYTHON[@]}" scripts/check_stack.py services --wait 180 || die "응답하지 않거나 멈춘 서비스가 있습니다(바로 위 줄). 고친 뒤 $START_ENTRY 을 다시 실행하세요."

say "6/8 기본 제공 흐름(냉각 긴급 대응 · 정기 정비 · 예비품 구매) 배포"
# 이미 배포돼 있으면 건너뛴다(두 번째 실행은 아무것도 바꾸지 않는다)
"${PYTHON[@]}" scripts/c3_flows.py ensure || die "기본 제공 흐름을 배포하지 못했습니다. 도움을 요청할 때 위 메시지를 그대로 전해 주세요."

say "7/8 기본 지식(쿨러 · 정기 정비 · 구매 매뉴얼) 넣기"
# 검토를 마친 HM-8 · PM-02 · PR-07 지식을 처음 한 번 넣는다(AI를 부르지 않음, 이미 있거나 포털에서 비운 문서는 건너뜀). 4회차 인제스천은 같은 문서를 다시 올리는 과정 실습이다
"${PYTHON[@]}" scripts/class_knowledge.py ensure || die "기본 지식을 넣지 못했습니다. 도움을 요청할 때 위 메시지를 그대로 전해 주세요."

say "8/8 AI 단계 확인"
# 워커가 2단계에서 정한 방식으로 켜졌는지, 키 없음이면 저장된 응답이 있는지, 키 있음이면 process 가 받은 중계 주소 · 키로 강의 중계에 닿는지
if "${PYTHON[@]}" scripts/check_stack.py ai; then
  printf '\n완료. 포털: %s  (왼쪽 메뉴 맨 아래 「서비스」 줄 앞의 점이 초록이면 됩니다)\n' "$PORTAL"
else
  printf '\n포털은 열 수 있습니다: %s\nAI 단계(판단 · 제안, 에이전트에게 질문)만 위 「실패」의 까닭을 고친 뒤 %s 을 다시 실행하면 됩니다.\n' "$PORTAL" "$START_ENTRY"
  exit 1
fi
