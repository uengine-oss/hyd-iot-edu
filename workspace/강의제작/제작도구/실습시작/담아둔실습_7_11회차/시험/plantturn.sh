#!/usr/bin/env bash
# bash plantturn.sh "<시킬 말>" — 새 공장을 켜고, 로봇 개와 회사 장부를 함께 붙인 학생 Codex에 한마디 시키며 녹화한다
set -u; unset CODEX_WINDOWS_REGISTERED_CORE CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY; B="$(dirname "$(cd "$(dirname "$0")" && pwd)")"; PY=/d/work/피지컬_AI_사관학교/.venv314/Scripts/python.exe; export PYTHONUTF8=1
cd "$B/robot"; [ -f plant.pid ] && kill "$(cat plant.pid)" 2>/dev/null; sleep 1; node plant.mjs > plant.log 2>&1 & echo $! > "$B/robot/plant.pid"; sleep 4
R="$B/robot/rec_plant"; mkdir -p "$R"; rm -f "$R/시작" "$R/멈춤"; "$PY" "$B/시험/plantrec.py" "$(cygpath -m "$R")" > "$R/녹화.log" 2>&1 & for i in $(seq 40); do [ -f "$R/시작" ] && break; sleep .5; done; sleep 2
post() { "$PY" -c 'import json,sys,urllib.request as u; u.urlopen(u.Request("http://localhost:8137/"+sys.argv[1],data=json.dumps({"text":sys.argv[2]}).encode(),method="POST")).read()' "$1" "$2"; }
post title "$1"
export CODEX_HOME='D:\HYD-Practice\_codex_luna4'; C="$(ls -d /c/Users/*/.vscode/extensions/openai.chatgpt-*-win32-x64/bin/windows-x86_64/codex.exe | tail -1)"; L="$B/시험/log"; N="plant_$(ls "$L" | grep -c '^plant_.*log$')"; W="$(cygpath -m "$B/robot")"; X=()
for s in dog office; do X+=(-c "mcp_servers.$s.command=\"python\"" -c "mcp_servers.$s.args=[\"$W/app/features/plant_${s}_server.py\"]" -c "mcp_servers.$s.env={PYTHONUTF8=\"1\"}" -c "mcp_servers.$s.default_tools_approval_mode=\"approve\""); done
S=$SECONDS; "$C" exec --skip-git-repo-check -s read-only "${X[@]}" --model "${MODEL:-gpt-6.2-sol}" -c "model_reasoning_effort=\"${EFFORT:-low}\"" -o "$(cygpath -w "$L/$N.답.txt")" "$1" </dev/null >"$L/$N.log" 2>&1; E=$?
post report "$(cat "$L/$N.답.txt")"; echo "끝 코드 $E · $((SECONDS-S))초 · $N"; cat "$L/$N.답.txt"; echo; echo '--- 부른 도구'; grep -E '^mcp: .*completed' "$L/$N.log" | sort | uniq -c; sleep 11; touch "$R/멈춤"; sleep 5; cat "$R/녹화.log"
