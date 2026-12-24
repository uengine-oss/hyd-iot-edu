#!/bin/bash
# 한 편을 구간 차례로 이어 찍는다. 구간마다 녹화(take.sh record) → measure.py → 강조늦음.py → 이음새검수.py를 돌리고, 걸리면 그 구간에서 멈춘다(그 앞까지는 그대로 쓴다).
#   bash 이어찍기.sh <큐.json> <모듈> <이름 머리> <앞 take | -> <구간 …>
#     bash 이어찍기.sh ../통합_04_03_인제스천들여다보기_큐.json ingest04p.mjs p0403- - 1 2 3            처음부터
#     SUF=b bash 이어찍기.sh ../통합_04_03_인제스천들여다보기_큐.json ingest04p.mjs p0403- p0403-2 3     3구간만 새 이름 p0403-3b로 — 먼저 take.sh rehearse로 앞 구간까지 돌려 화면을 그 끝으로 만든다
#   이 PC에서는 다른 세션의 일이 CPU를 쓰는 동안 다음 구간을 시작하지 않는다 — 그때 찍으면 강조가 말보다 몇 초 늦게 뜬다(강조늦음.py 머리말). 6초 평균이 CPU(기본 60)% 아래일 때까지 10분쯤 기다리고, 그래도 바쁘면 멈춘다.
set -u
. "$(dirname "$0")/env.sh"
[ $# -ge 5 ] || { sed -n 2,6p "$0"; exit 2; }
cues=$(cd "$(dirname "$1")" && pwdw)/$(basename "$1"); module=$2; head=$3; prev=$4; shift 4
cd "$tools" || exit 2
work=$("$PY" -c "from common import WORK;print(WORK.as_posix())")
한가() {
  $linux && return 0
  for k in $(seq 1 60); do
    c=$(powershell.exe -NoProfile -Command "[int]((Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 3).CounterSamples.CookedValue | Measure-Object -Average).Average" 2>/dev/null | tr -dc 0-9)
    [ "${c:-100}" -lt "${CPU:-60}" ] && { echo "    CPU $c%"; return 0; }
    echo "    기다림: CPU ${c:-재지 못함}%"; sleep 5
  done
  return 1
}
for n in "$@"; do
  name=$head$n${SUF:-}; [ -d "$work/$name" ] && { echo "멈춤: $name 이미 있음 — SUF로 새 이름을 준다"; exit 1; }
  한가 || { echo "멈춤: PC가 계속 바쁘다 — $name 부터 다시"; exit 1; }
  if [ "$prev" = - ]; then unset AFTER; else export AFTER=$prev; fi
  out=$(bash take.sh record "$name" "$cues" "$module" "$n" 2>&1); echo "$(date +%T) $name $(echo "$out" | tail -2 | cut -c1-260 | tr '\n' ' ')"
  echo "$out" | grep -q '"error":null' || { echo "멈춤: $name 녹화 오류"; exit 1; }
  "$PY" measure.py "$name" 2>&1 | "$PY" -c "import json,sys;d=json.loads(sys.stdin.read().strip().splitlines()[-1]);print('   ',{k:d[k] for k in ('duration_s','avg_fps','max_gap_ms','gaps_over_100','click_offset_max_px','clicks','late_commits','highlights')})"
  late=$("$PY" 강조늦음.py "$cues" "$name"); rc=$?; echo "$late" | grep '←\|기록 없음\|표시한 것' | sed 's/^/    /'; [ $rc -eq 0 ] || { echo "멈춤: $name 강조가 말과 어긋남"; exit 1; }
  if [ "$prev" != - ]; then "$PY" 이음새검수.py "$name" > "$work/$name/이음새.txt" 2>&1; rc=$?; head -1 "$work/$name/이음새.txt" | cut -c1-260 | sed 's/^/    /'; [ $rc -eq 0 ] || { echo "멈춤: $name 이음새가 다른 화면"; exit 1; }; fi
  prev=$name
done
echo "끝 $(date +%T)"
