#!/usr/bin/env bash
# bash dogturn.sh <new|resume> "<시킬 말>" — 로봇 개 도구를 붙인 학생 Codex에 한마디 시킨다
set -u; unset CODEX_WINDOWS_REGISTERED_CORE CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY; B="$(dirname "$(cd "$(dirname "$0")" && pwd)")"; cd "$B/robot"
export CODEX_HOME='D:\HYD-Practice\_codex_luna4'; C="$(ls -d /c/Users/*/.vscode/extensions/openai.chatgpt-*-win32-x64/bin/windows-x86_64/codex.exe | tail -1)"; L="$B/시험/log"; N="dog_$(ls "$L" | grep -c '^dog_.*log$')"; W="$(cygpath -m "$B/robot")"
X=(-c 'mcp_servers.dog.command="python"' -c "mcp_servers.dog.args=[\"$W/app/features/dog_server.py\"]" -c 'mcp_servers.dog.env={PYTHONUTF8="1"}' -c 'mcp_servers.dog.default_tools_approval_mode="approve"' --model "${MODEL:-gpt-6.2-sol}" -c "model_reasoning_effort=\"${EFFORT:-low}\"" -o "$(cygpath -w "$L/$N.답.txt")")
python - "$2" <<'PY'
import json,sys,urllib.request
urllib.request.urlopen(urllib.request.Request('http://localhost:8137/title',data=json.dumps({'text':sys.argv[1]}).encode(),method='POST'))
PY
S=$SECONDS; if [ "$1" = new ]; then "$C" exec --skip-git-repo-check -s read-only "${X[@]}" "$2" </dev/null >"$L/$N.log" 2>&1; else "$C" exec --skip-git-repo-check resume --last "${X[@]}" "$2" </dev/null >"$L/$N.log" 2>&1; fi
echo "끝 코드 $? · $((SECONDS-S))초 · $N"; cat "$L/$N.답.txt"; echo; grep -cE '^mcp: .*completed' "$L/$N.log"
