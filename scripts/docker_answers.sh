#!/usr/bin/env bash
# docker 가 대답하는가 — 시작 · 끄기 · 점검이 `. scripts/docker_answers.sh` 로 불러 쓴다(macOS 기본 Bash 3.2 호환).
# Docker Desktop 은 엔진이 뜨지 못해도(가상화 없음 · WSL 고장) 연결은 받아 둔 채 대답하지 않아, 그냥 부른 `docker info` 는 끝나지 않는다
# (2026-12-18 빈 Windows 가상 PC: 시작 창이 「1/8 Docker 확인」에서 14분 넘게 아무 말 없이 멈춤). 그래서 한 번 묻기에 시간 한도를 두고, 한도가
# 지나면 기다리던 docker 를 끝낸 뒤 「대답 없음」으로 본다. Windows(Git Bash)의 docker 는 껍데기 스크립트 밑에서 docker.exe 가 돌아, bash 의
# kill 은 껍데기만 끝내고 docker.exe 를 남긴다(실측) — 그래서 taskkill 로 그 아래까지 끝낸다.
HYD_DOCKER_ANSWER_S=${HYD_DOCKER_ANSWER_S:-20}      # 한 번 묻기를 기다리는 초 — 엔진이 떠 있으면 바쁜 PC 에서도 몇 초면 대답한다

# docker_answers → 0: docker info 가 한도 안에 성공으로 끝남, 그 밖(오류로 끝남 · 한도 안에 대답 없음)은 1
docker_answers() {
  local pid waited=0
  docker info >/dev/null 2>&1 &
  pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$waited" -ge "$HYD_DOCKER_ANSWER_S" ]; then
      if [ -r "/proc/$pid/winpid" ]; then taskkill.exe //F //T //PID "$(cat "/proc/$pid/winpid")" >/dev/null 2>&1 || true; fi
      kill "$pid" 2>/dev/null || true
      wait "$pid" 2>/dev/null || true
      return 1
    fi
    sleep 1
    waited=$((waited + 1))
  done
  wait "$pid"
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
