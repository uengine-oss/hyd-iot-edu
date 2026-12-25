#!/bin/bash
# 한 편을 구간 차례로 이어 찍는다. 구간마다 녹화(rec.sh record) → 끊김 재기(measure.py) → 말보다 늦은 조작 → 앞 구간과 이은 자리(이음새검수.py)를 보고, 걸리면 그 구간에서 멈춘다(앞 구간은 그대로 쓴다).
#   bash 찍기.sh <편> <이름 머리> <앞 take | -> <구간 …>
#     bash 찍기.sh 통합_09_05_빠뜨린일찾기 b0905-R1- - 1 2 3 4 5 6 7          처음부터(이름 머리의 첫 낱말은 리허설 때 이름과 같아야 한다 — 통과 기록을 그 이름으로 찾는다)
#     bash 찍기.sh 통합_09_05_빠뜨린일찾기 b0905-R2- b0905-R1-5 6 7            6구간부터 새 이름으로 — 먼저 rec.sh rehearse로 5구간까지 돌려 화면을 그 끝으로 만든다
#   다른 일이 CPU를 쓰는 동안에는 다음 구간을 시작하지 않는다(포털 이어찍기.sh와 같은 까닭). SEAT은 쓰지 않는다 — 녹화는 한 번에 하나다.
set -u
. "$(dirname "$0")/../../포털/촬영도구/env.sh"
[ $# -ge 4 ] || { sed -n 2,6p "$0"; exit 2; }
ep=$1; head=$2; prev=$3; shift 3; portal="$tools"; cd "$(dirname "$0")" || exit 2
work="$(cd "$portal" && "$PY" -c "from common import tool;print(tool('bpmn').work.as_posix())")"; takes=""
한가() { for k in $(seq 1 60); do c=$(powershell.exe -NoProfile -Command "[int]((Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 3).CounterSamples.CookedValue | Measure-Object -Average).Average" 2>/dev/null | tr -dc 0-9); [ "${c:-100}" -lt "${CPU:-60}" ] && return 0; echo "    기다림: CPU ${c:-재지 못함}%"; sleep 5; done; return 1; }
for n in "$@"; do
  name=$head$n; [ -d "$work/$name" ] && { echo "멈춤: $name 이미 있음 — 새 이름 머리를 준다"; exit 1; }
  한가 || { echo "멈춤: PC가 계속 바쁘다 — $name 부터 다시"; exit 1; }
  if [ "$prev" = - ]; then unset AFTER; else export AFTER=$prev; fi
  out=$(bash rec.sh record "$name" "$ep" "$n" 2>&1); echo "$(date +%T) $name"
  grep -q '"error":null' "$work/$name-record.log" || { echo "$out" | tail -3 | cut -c1-500; echo "멈춤: $name 녹화 오류"; exit 1; }
  echo "$out" | "$PY" -c "import json,sys;L=[l for l in sys.stdin.read().splitlines() if l.startswith('{') and 'max_gap_ms' in l];d=json.loads(L[-1]) if L else {};print('   ',{k:d.get(k) for k in ('duration_s','avg_fps','max_gap_ms','gaps_over_100','click_offset_max_px','clicks','highlights')});sys.exit(0 if d and (d.get('max_gap_ms') or 0)<1200 else 1)" || { echo "멈춤: $name 화면이 끊김"; exit 1; }
  grep '^늦' "$work/$name-record.log" | sed 's/^/    /'
  if [ "$prev" != - ]; then "$PY" "$portal/이음새검수.py" --도구 bpmn "$name" > "$work/$name/이음새.txt" 2>&1; rc=$?; head -1 "$work/$name/이음새.txt" | cut -c1-220 | sed 's/^/    /'; [ $rc -eq 0 ] || { echo "멈춤: $name 이음새가 다른 화면 — $work/$name/이음새.jpg"; exit 1; }; fi
  prev=$name; takes="$takes $name"
done
echo "끝 $(date +%T) — 합성: encode.py --도구 bpmn <출력>$takes"
