#!/bin/bash
# 합치기.sh <합성 이름(늘 새로 — 예: 통합_10_05_R2)> <낼 폴더> <낼 영상 이름(확장자 없이)> <take …>
#   조각을 만들어 잇고(encode) → 소리 크기를 맞추고(join) → 검사한다(verify). 바뀌지 않은 구간의 조각은 작업/촬영/bpmn/조각_저장/에서 다시 쓰니, 한 구간만 고친 편은 그 구간만 새로 굽는다.
#   어느 take를 이었는지는 촬영/bpmn/합성기록/<지금 최종 이름>.json 의 origin 이 갖는다. SEAM=<번호,…> 이면 그 이음새(화면이 바뀌는 자리)를 그림으로 본 뒤에 허용한다.
set -u; R=$(cd "$(dirname "$0")/../../../../../.." && pwd -W 2>/dev/null || pwd); o=$1; D=$2; n=$3; shift 3
cd "$R/workspace/강의제작/제작도구/촬영/포털/촬영도구"; FF=$(ls -d "$(cygpath -u "$LOCALAPPDATA")"/Microsoft/WinGet/Packages/Gyan.FFmpeg_*/ffmpeg-*/bin | head -1); export PATH="$FF:$PATH" PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1; PY="$R/.venv314/Scripts/python.exe"
mkdir -p "$R/$D"; S="../../../../../.."; L="$S/$D/$o"; W="$S/작업/촬영/bpmn/$o"      # join.py는 인자를 :로 나눠 드라이브 문자가 든 경로를 받지 못한다
멈춤(){ tail -5 "$1" | cut -c1-600; echo "$(date +%T) $2에서 멈춤 — $1"; exit 1; }
echo "$(date +%T) 합성 $o"; "$PY" encode.py --도구 bpmn "$o" "$@" ${SEAM:+--이음새허용 "$SEAM"} > "$L.합성.txt" 2>&1 || 멈춤 "$L.합성.txt" 합성
"$PY" join.py "$S/$D/$n.mp4" "$W/${o}_1080p.mp4:$(ls "$W"/*.srt | head -1)" > "$L.소리.txt" 2>&1 || 멈춤 "$L.소리.txt" "소리 맞추기"
"$PY" verify.py "$S/$D/$n.mp4" "$S/$D/$n.srt" "$S/$D/검증_$n" > "$L.검증.txt" 2>&1; rc=$?; tail -1 "$L.검증.txt" | cut -c1-500; echo "$(date +%T) 끝 $n (검증 $rc)"; exit $rc
