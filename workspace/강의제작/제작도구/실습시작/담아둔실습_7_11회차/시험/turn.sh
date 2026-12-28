#!/usr/bin/env bash
# bash turn.sh <폴더> <new|resume> <모델> "<부탁>"  — 학생 역 Codex(Plus)에 한 턴을 보낸다
set -u; EX=(); if [ "${MCP:-}" = 1 ]; then W="$(cygpath -m "$(cd "$(dirname "$0")/.." && pwd)/$1")"; EX=(-c 'mcp_servers.company.command="python"' -c "mcp_servers.company.args=[\"$W/app/features/company_server.py\"]" -c 'mcp_servers.company.env={PORTAL="http://localhost:18088",PYTHONUTF8="1"}' ${APPROVE:+-c 'mcp_servers.company.default_tools_approval_mode="approve"'}); fi; unset CODEX_WINDOWS_REGISTERED_CORE CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY
B="$(dirname "$(cd "$(dirname "$0")" && pwd)")"; cd "$B/$1" || exit 2
export CODEX_HOME="${HOME_DIR:-D:\\HYD-Practice\\_codex_luna4}" BROWSER='C:\Program Files\Git\usr\bin\true.exe'
C="$(ls -d /c/Users/*/.vscode/extensions/openai.chatgpt-*-win32-x64/bin/windows-x86_64/codex.exe | tail -1)"
L="$B/시험/log"; mkdir -p "$L"; N="$1_$(ls "$L" | grep -c "^$1_.*log$")"
S=$SECONDS; if [ "$2" = new ]; then "$C" exec --skip-git-repo-check -s workspace-write "${EX[@]}" --model "$3" -c 'model_reasoning_effort="medium"' -o "$(cygpath -w "$L/$N.답.txt")" "$4" </dev/null >"$L/$N.log" 2>&1
else "$C" exec --skip-git-repo-check -c 'sandbox_mode="workspace-write"' resume --last "${EX[@]}" --model "$3" -c 'model_reasoning_effort="medium"' -o "$(cygpath -w "$L/$N.답.txt")" "$4" </dev/null >"$L/$N.log" 2>&1; fi
echo "끝 코드 $? · $((SECONDS-S))초 · $N · $(grep -m1 '^model:' "$L/$N.log")"; cat "$L/$N.답.txt"
