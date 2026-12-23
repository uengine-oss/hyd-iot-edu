#!/usr/bin/env bash
# docker 가 대답하는가 — 시작 · 끄기 · 점검이 `. scripts/docker_answers.sh` 로 불러 쓴다(macOS 기본 Bash 3.2 호환).
# Docker Desktop 은 엔진이 뜨지 못해도(가상화 없음 · WSL 고장) 연결은 받아 둔 채 대답하지 않아, 그냥 부른 docker 는 끝나지 않는다
# (2026-12-18 빈 Windows 가상 PC: 시작 창이 「1/8 Docker 확인」에서 14분 넘게 아무 말 없이 멈춤). 그래서 한 번 묻기에 시간 한도를 두고, 한도가
# 지나면 기다리던 docker 를 끝낸 뒤 「대답 없음」으로 본다. Windows(Git Bash)의 docker 는 껍데기 스크립트 밑에서 docker.exe 가 돌아, bash 의
# kill 은 껍데기만 끝내고 docker.exe 를 남긴다(실측) — 그래서 taskkill 로 그 아래까지 끝낸다.
# 묻는 말은 `docker version` 이다. `docker info` 는 딸린 프로그램(cli-plugins 열다섯)을 하나씩 켜 본 뒤에야 답해, 엔진이 멀쩡히 떠 있어도 바쁜 PC 에서 한도를 넘긴다
# (2026-12-24 같은 때에 잰 값: info 32 · 37초, version 2 · 13초).
HYD_DOCKER_ANSWER_S=${HYD_DOCKER_ANSWER_S:-20}      # 한 번 묻기를 기다리는 초 — 엔진이 떠 있으면 바쁜 PC 에서도 몇 초면 대답한다

# docker_answers → 0: 한도 안에 대답함(HYD_DOCKER_OS = linux · windows — 컨테이너 모드), 1: 연결되지 않음(꺼져 있거나 켜지는 중), 2: 한도 안에 대답 없음.
# 1 과 2 는 할 일이 다르다 — 꺼진 Docker 와 늦는 Docker 를 같은 말로 알리지 않는다(2026-12-22 켜져 있는데 바쁜 PC 에서 끄기가 「이미 꺼져 있습니다」).
# 마지막으로 물은 결과는 HYD_DOCKER_RC 에도 남는다
HYD_DOCKER_OS=''; HYD_DOCKER_RC=''
docker_answers() {
  local pid waited=0 out
  HYD_DOCKER_OS=''; HYD_DOCKER_RC=1
  out=$(mktemp) || return 1
  docker version --format '{{.Server.Os}}' >"$out" 2>/dev/null &
  pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$waited" -ge "$HYD_DOCKER_ANSWER_S" ]; then
      if [ -r "/proc/$pid/winpid" ]; then taskkill.exe //F //T //PID "$(cat "/proc/$pid/winpid")" >/dev/null 2>&1 || true; fi
      kill "$pid" 2>/dev/null || true
      wait "$pid" 2>/dev/null || true
      rm -f "$out"
      HYD_DOCKER_RC=2
      return 2
    fi
    sleep 1
    waited=$((waited + 1))
  done
  if wait "$pid"; then HYD_DOCKER_OS=$(tr -d '[:space:]' <"$out"); fi
  rm -f "$out"
  [ -n "$HYD_DOCKER_OS" ] || return 1
  HYD_DOCKER_RC=0
}

# docker_wait 초 → 그 초(벽시계) 안에 docker 가 대답하면 0, 아니면 1. 묻기 사이는 5초 쉰다
docker_wait() {
  local deadline=$((SECONDS + $1))
  while :; do
    docker_answers && return 0
    [ "$SECONDS" -lt "$deadline" ] || return 1
    sleep 5
  done
}
