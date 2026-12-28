#!/usr/bin/env bash
# 녹화 · 시험에만 쓰는 포털 한 벌을 따로 만들고 켜고 끄고 지운다(주소 http://localhost:18088). 원래 포털(8088)의 컨테이너 · 기록에는 손대지 않는다.
# 언제: 앞 회차가 쌓은 처리 건 없이 「10회차까지 막 끝낸 학생」 같은 깨끗한 상태가 필요할 때. 메모리가 모자라니 원래 포털은 먼저 끈다(scripts/stop_all.sh).
#   PORTAL=<저장소 밖 폴더> NAME=<다른 것과 겹치지 않는 이름> bash 시험포털.sh <아래 하나>       예: PORTAL=/d/HYD-Practice/<작업 폴더 이름>/포털 NAME=hyd-lab-0115
#     만들기             학생이 받는 판(main)을 그 폴더에 새로 받는다
#     새판               기록은 두고 코드만 지금 main으로 바꾼다(다시 켜야 올라간다)
#     재생               키 없이 켠다(저장된 답). 처음은 4 ~ 9분
#     녹화 <키 파일>     실제 AI로 켠다. 켜지면 .env의 키를 바로 비운다
#     끄기               끈다(기록은 남는다)
#     지우기             이 포털의 컨테이너 · 볼륨 · 이미지 · 업무 DB만 지운다(되돌릴 수 없다). 폴더는 남으니 마저 지운다
set -euo pipefail
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(git -C "$HERE" rev-parse --show-toplevel)"; REPO="$(cygpath -u "$REPO")"; PY="$REPO/.venv314/Scripts/python.exe"
die() { printf '[멈춤] %s\n' "$*" >&2; exit 1; }
[ -n "${PORTAL:-}" ] && [ -n "${NAME:-}" ] || { sed -n 2,11p "$0"; exit 1; }
[[ "$NAME" =~ ^hyd-[a-z0-9-]+$ && "$NAME" != hyd-iot-edu ]] || die "이름은 hyd-로 시작하는 새 이름이어야 합니다: $NAME"
case "$PORTAL/" in "$REPO"/*) die "저장소 밖 폴더를 주세요: $PORTAL";; esac

mine() {   # 이 폴더의 기록이 준 이름일 때만 — 다른 포털을 건드리지 않게
  [ -f "$PORTAL/.hyd-runtime/project.json" ] || die "시험용 포털이 없습니다. 먼저 만들기를 하세요."
  grep -q "\"compose\": \"$NAME\"" "$PORTAL/.hyd-runtime/project.json" && grep -q "\"supabase\": \"$NAME\"" "$PORTAL/.hyd-runtime/project.json" \
    || die "이 포털의 이름은 $NAME 이 아닙니다: $(tr -d '\n' < "$PORTAL/.hyd-runtime/project.json")"
}

case "${1:-}" in
  만들기)
    [ ! -e "$PORTAL" ] || die "이미 있습니다: $PORTAL"
    mkdir -p "$(dirname "$PORTAL")"
    git clone --quiet --depth 1 --single-branch --branch main "file://$(cygpath -m "$REPO" | sed 's#^#/#')" "$PORTAL"
    mkdir -p "$PORTAL/workspace/개발/tests" "$PORTAL/.hyd-runtime"
    cp -r "$REPO/workspace/개발/scripts" "$PORTAL/workspace/개발/"
    cp "$REPO/workspace/개발/tests/student_drawing.py" "$PORTAL/workspace/개발/tests/"
    # 이름과 포트를 미리 적어 둔다 — 시작 파일이 이 기록을 그대로 쓴다
    printf '{\n  "root": "%s",\n  "compose": "%s",\n  "supabase": "%s"\n}\n' "$(cygpath -w "$PORTAL" | sed 's/\\/\\\\/g')" "$NAME" "$NAME" > "$PORTAL/.hyd-runtime/project.json"
    { printf '{\n  "1881": 11881,\n  "3000": 13000,\n  "7474": 17474,\n  "7687": 27687,\n  "8085": 18085,\n  "8088": 18088,\n  "9090": 19090'
      for p in 54320 54321 54322 54323 54324 54325 54326 54327 54328 54329; do printf ',\n  "%s": %s' "$p" "$((p + 1000))"; done
      printf '\n}\n'; } > "$PORTAL/.hyd-runtime/ports.json"
    git -C "$PORTAL" log --oneline -1 | cut -c1-120
    mine; echo "만듦: $PORTAL";;
  새판)
    mine; git -C "$PORTAL" fetch --quiet --depth 1 origin main; git -C "$PORTAL" reset --hard --quiet FETCH_HEAD; git -C "$PORTAL" log --oneline -1 | cut -c1-120;;
  재생)
    mine; "$PY" "$HERE/시험포털열쇠.py" "$(cygpath -w "$PORTAL")" 빼기
    ( cd "$PORTAL" && bash scripts/start_all.sh );;
  녹화)
    mine; [ -f "${2:-}" ] || die "키 파일을 주세요: bash 시험포털.sh 녹화 <키 파일>"
    trap '"$PY" "$HERE/시험포털열쇠.py" "$(cygpath -w "$PORTAL")" 빼기' EXIT
    "$PY" "$HERE/시험포털열쇠.py" "$(cygpath -w "$PORTAL")" 넣기 "$(cygpath -w "$2")"
    ( cd "$PORTAL" && bash scripts/start_all.sh --record );;
  끄기)
    mine; ( cd "$PORTAL" && bash scripts/stop_all.sh );;
  지우기)
    mine; cd "$PORTAL"; . scripts/versions.txt; unset COMPOSE_PROFILES
    AI_MODE=stop PROCESS_CALLER_TOKEN=stop CMD_FINGERPRINT_KEY=stop HYD_SUPABASE_PROJECT=stop docker compose --profile '*' down -v --rmi local --remove-orphans
    ( cd it/supabase && npx -y "supabase@$SUPABASE_CLI" stop --no-backup --project-id "$NAME" )      # 이름을 콕 집는다 — 원래 포털의 업무 DB는 그대로
    docker network rm "hyd-business-db-$NAME" >/dev/null 2>&1 || true
    echo "남은 컨테이너: $(docker ps -aq --filter "label=com.docker.compose.project=$NAME" | wc -l) · 업무 DB: $(docker ps -aq --filter "label=com.supabase.cli.project=$NAME" | wc -l) · 볼륨: $(docker volume ls -q | grep -c "$NAME" || true)";;
  *) sed -n 2,11p "$0"; exit 1;;
esac
