#!/bin/bash
# bpmn.io 실습 녹화 실행기(이 PC Git Bash). 녹화기 take.mjs · 브라우저 browser.mjs · 재기는 포털 촬영도구 것이고, 조작은 ../<편>.mjs, 큐는 ../<편>_큐.json(큐만들기.mjs가 만든다)이다.
#   bash rec.sh up | down [크게]                       녹화 브라우저 띄우기 · 끄기(크게 = 작은 그림을 크게 찍는 화면)
#   bash rec.sh rehearse <이름> <편> <구간,…>            소리 없이 조작만 끝까지(통과한 큐만 녹화할 수 있다). TAKE_SHOTS=1이면 큐마다 화면을 <work>/<이름>/shots/에 남긴다
#   bash rec.sh record <이름> <편> <구간> [--silent]     구간 하나 녹화 → 재기. 앞 구간에서 이으면 AFTER=<앞 take>, 멈춘 큐부터 다시면 RESUME=<앞 take>:<큐 id>
#   구간마다 새로 찍을 때는 rehearse로 앞 구간까지 돌려 화면을 그 끝으로 만든 뒤 record한다(페이지는 브라우저가 쥐고 있다).
set -u
export PYTHONDONTWRITEBYTECODE=1
. "$(dirname "$0")/../../포털/촬영도구/env.sh"
here="$(cd "$(dirname "$0")" && pwdw)"; bp="$(dirname "$here")"; portal="$tools"; work="$(cd "$portal" && "$PY" -c "from common import tool;print(tool('bpmn').work.as_posix())")"; mkdir -p "$work"
cmd=${1:-}; shift || true
# 화면 크기: 편 파일이 화면 = '크게'면 config_크게.json(작은 그림을 크게), 아니면 config.json. up · down은 크게를 붙이면 그 브라우저다
conf="$here/config.json"; { [ "${1:-}" = 크게 ] || grep -q "화면 = '크게'" "$bp/${2:-없음}.mjs" 2>/dev/null; } && conf="$here/config_크게.json"; 
# SEAT=2 처럼 주면 다른 포트의 브라우저를 따로 쓴다(두 사람이 함께 리허설할 때 — 녹화는 한 번에 하나만)
if [ -n "${SEAT:-}" ]; then mkdir -p "$work/seat$SEAT"; "$PY" -c "import json,sys;d=json.load(open(sys.argv[1],encoding='utf-8'));d['cdp']+=10*int(sys.argv[3]);import os;b=os.path.dirname(sys.argv[1]);d['work']=os.path.normpath(os.path.join(b,d['work'])).replace(chr(92),'/');d['audio']=os.path.normpath(os.path.join(b,d['audio'])).replace(chr(92),'/');json.dump(d,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False)" "$conf" "$work/seat$SEAT/$(basename "$conf")" "$SEAT"; conf="$work/seat$SEAT/$(basename "$conf")"; fi
export HYD_BROWSER_CONFIG="$conf"
case "$cmd" in
  up) browser_up "$conf" "$work/$(basename "$conf" .json)${SEAT:-}"; exit $?;;
  down) browser_down "$conf" "$work/$(basename "$conf" .json)${SEAT:-}"; exit $?;;
  rehearse|record)
    name=$1; ep=$2; segs=$3; silent=false; [ "${4:-}" = --silent ] && silent=true
    for f in 녹화손 그림판 토큰판 층 구간; do node --check "$here/$f.mjs" || exit 2; done
    node --check "$bp/$ep.mjs" || exit 2; node "$here/큐만들기.mjs" "$ep" --확인 || exit 2
    seat="${SEAT:+/seat$SEAT}"; busy "bpmn$seat/run-[^/ ]*\.mjs" && { echo "BUSY: 같은 자리에서 다른 bpmn take 실행 중"; exit 3; }
    runner="$work$seat/run-$name-$cmd.mjs"; extra=""
    [ -n "${RESUME:-}" ] && extra="$extra,resume:{prev:'${RESUME%%:*}',fromCue:'${RESUME##*:}'}"; [ -n "${AFTER:-}" ] && extra="$extra,after:'$AFTER'"
    printf "const {take}=await import('%s%s/take.mjs?%s');\nawait take({mode:'%s',name:'%s',cueFile:'%s',module:'%s',segments:[%s],silent:%s%s});\nprocess.exit(0);\n" "$pre" "$portal" "$(date +%s)" "$cmd" "$name" "$bp/${ep}_큐.json" "$here/구간.mjs" "$segs" "$silent" "$extra" > "$runner"
    timeout "${TMO:-3600}" node "$runner" < /dev/null > "$work/$name-$cmd.log" 2>&1; rc=$?
    [ $rc -eq 124 ] && echo "TIMEOUT: 녹화만 끊음(브라우저 유지)"
    grep -v "^    at\|^늦" "$work/$name-$cmd.log" | tail -4 | cut -c1-900
    [ $rc -eq 0 ] && ! grep -q '"error":null' "$work/$name-$cmd.log" && { echo "FAILED: $name $cmd"; exit 1; }
    [ $rc -eq 0 ] && [ "$cmd" = record ] && (cd "$portal" && "$PY" measure.py --도구 bpmn "$name")
    exit $rc;;
  *) sed -n 2,8p "$0"; exit 2;;
esac
