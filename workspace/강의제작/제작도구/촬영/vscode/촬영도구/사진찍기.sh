#!/usr/bin/env bash
# 데스크톱 장면 사진 한 장 — 주 화면(왼쪽 모니터, 0,0에서 1920×1080)을 커서 없이(gdigrab -draw_mouse 0) PNG로 찍는다(촬영준비 「데스크톱 장면」).
# 사용(Git Bash): FFMPEG=<ffmpeg> bash 사진찍기.sh <사진 폴더> <이름> [기다림 초(기본 0.6)]   → <사진 폴더>/<이름>.png
# 컴퓨터 조작으로 누른 직후에 부른다 — 기다림은 누른 뒤 화면이 다 그려질 틈이다. 컴퓨터 조작의 붉은 표시가 찍히지 않게 조작 대상 모니터를 다른 쪽으로 옮긴 뒤 부른다.
set -euo pipefail
[ $# -ge 2 ] || { sed -n 2,4p "$0" >&2; exit 2; }
[ -n "${FFMPEG:-}" ] || { echo '사진찍기 멈춤: 환경변수 FFMPEG에 ffmpeg.exe 경로를 준다' >&2; exit 1; }
mkdir -p "$1"
sleep "${3:-0.6}"
"$FFMPEG" -v error -y -f gdigrab -draw_mouse 0 -offset_x 0 -offset_y 0 -video_size 1920x1080 -i desktop -frames:v 1 "$1/$2.png"
echo "찍음 $1/$2.png"
