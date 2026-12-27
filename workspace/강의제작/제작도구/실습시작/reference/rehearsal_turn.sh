#!/usr/bin/env bash
# 언제: 코딩 랩 학생 경로 리허설(코딩랩.md 길 7)에서 학생 역 AI(Codex + 학생처럼 ChatGPT 계정으로 로그인 + 그 계정의 모델)에게 한 턴을 보낼 때.
# 쓰는 법: rehearsal_turn.sh <실습 폴더> <프롬프트 파일> [new|resume|<대화 id>]   — 첫 턴 new, 이후 resume. 대화 id를 주면 그 대화를 이어 가고(대화복사.py가 만든 시험 대화 —
#          촬영도구 부탁시험.mjs가 이렇게 부른다), 실행 머리의 session id가 그 id가 아니면 멈춘다
# 필요한 환경 변수: CODEX_BIN(Codex CLI 실행 파일 — 예: npm i --prefix <폴더> @openai/codex@0.166.0 뒤 <폴더>/node_modules/.bin/codex)
#                  CODEX_HOME(사용자가 `codex login`해 둔 시험용 폴더 — 이 PC의 값은 코딩랩.md 길 6 한 곳에 있다. 플러그인 · 컴퓨터 제어가 켜진 기본 ~/.codex는 쓰지 않는다)
#                  CODEX_MODEL · CODEX_REASONING(선택 — 지정하면 새 턴/재개 모두 명시하고 실제 실행 머리와 대조)
# resume --last는 실습 폴더(cwd)별로 이어지므로 여러 리허설이 같은 CODEX_HOME을 써도 섞이지 않는다.
# 기록은 실습 폴더 옆 luna_log/turnNN.{prompt.txt,log,last.txt}와 보내기 전 실습 폴더의 사본 turnNN.before/(그 턴 앞의 랩 파일 — 앞 턴 뒤에 친 명령의 결과까지, 키가 든 .env만 빼고 — 그 사본으로 LLM 명령을 돌릴 때는 fill_lab_env.sh로 다시 채운다.
#   촬영도구 대화복사.py --앞이 그 턴 앞에서 같은 대화를 갈라 시험할 때 쓴다). 실습 폴더는 저장소 밖 · Temp 밖에 둔다(코딩랩.md 「함정」).
set -euo pipefail
# 독립 CLI는 데스크톱 부모 Core의 등록 프로세스가 아니다. sandbox 설정은 유지한다.
unset CODEX_WINDOWS_REGISTERED_CORE CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY
[ -n "${CODEX_BIN:-}" ] && [ -x "$CODEX_BIN" ] || { echo "[rehearsal_turn] CODEX_BIN이 없거나 실행할 수 없다" >&2; exit 2; }
[ -n "${CODEX_HOME:-}" ] && [ -f "$(cygpath -u "$CODEX_HOME" 2>/dev/null || echo "$CODEX_HOME")/auth.json" ] || { echo "[rehearsal_turn] CODEX_HOME에 로그인이 없다 — 사용자에게 그 폴더로 codex login을 부탁한다" >&2; exit 2; }
LAB=$(cd "$1" && pwd); PROMPT_FILE=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); MODE=${3:-resume}
SESSION=
case "$MODE" in
  new|resume) ;;
  *) [[ "$MODE" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]] || { echo "[rehearsal_turn] 셋째 인자는 new · resume · 대화 id(uuid)다: $MODE" >&2; exit 2; }
     SESSION=$MODE;;
esac
LOGDIR=$(dirname "$LAB")/luna_log
mkdir -p "$LOGDIR/tmp"
# 리허설마다 빈 임시 폴더를 준다. 이 PC의 %TEMP%에는 파일이 10만 개가 넘는데, 쓰기를 허락한 샌드박스(unelevated)는 명령마다 그 폴더의 권한을 고쳐 써서
# 리허설 여럿이 겹치면 명령 하나도 끝나지 않는다(2026-12-28 — 답이 「명령이 아직 응답하지 않아」로 13분을 버렸다)
TMPDIR=$LOGDIR/tmp; TMP=$(cygpath -w "$TMPDIR" 2>/dev/null || echo "$TMPDIR"); TEMP=$TMP; export TMPDIR TMP TEMP
# 학생 명령(lab_db.py · show_result.py)이 사용자 화면에 브라우저를 띄우지 않게: 아무것도 안 하는 프로그램을 브라우저로 둔다
export BROWSER='C:\Program Files\Git\usr\bin\true.exe'
N=$(ls "$LOGDIR" | grep -c '^turn[0-9]*\.prompt\.txt$' || true); N=$((N+1))
LOG=$LOGDIR/turn$(printf %02d $N).log
LAST=$LOGDIR/turn$(printf %02d $N).last.txt
cp "$PROMPT_FILE" "$LOGDIR/turn$(printf %02d $N).prompt.txt"
BEFORE=$LOGDIR/turn$(printf %02d $N).before
[ ! -e "$BEFORE" ] || { echo "[rehearsal_turn] $BEFORE가 이미 있다 — luna_log의 턴 기록이 어긋났다" >&2; exit 2; }
cp -r "$LAB" "$BEFORE"
rm -f "$BEFORE/.env"      # 키가 든 .env는 사본에 남기지 않는다(키 사본이 쌓인다 — 되살린 폴더는 fill_lab_env.sh로 다시 채운다)
cd "$LAB"
MODEL_ARGS=()
[ -z "${CODEX_MODEL:-}" ] || MODEL_ARGS+=(--model "$CODEX_MODEL")
[ -z "${CODEX_REASONING:-}" ] || MODEL_ARGS+=(-c "model_reasoning_effort=\"$CODEX_REASONING\"")
if [ "$MODE" = new ]; then
  timeout 1500 "$CODEX_BIN" exec --skip-git-repo-check -s workspace-write "${MODEL_ARGS[@]}" -o "$(cygpath -w "$LAST")" "$(cat "$PROMPT_FILE")" < /dev/null > "$LOG" 2>&1 || echo "[rehearsal_turn] 종료 코드 $? — $LOG 확인" >&2
else
  timeout 1500 "$CODEX_BIN" exec --skip-git-repo-check -c sandbox_mode='"workspace-write"' resume ${SESSION:-"--last"} "${MODEL_ARGS[@]}" -o "$(cygpath -w "$LAST")" "$(cat "$PROMPT_FILE")" < /dev/null > "$LOG" 2>&1 || echo "[rehearsal_turn] 종료 코드 $? — $LOG 확인" >&2
fi
# 실행 환경 오류: 실패 뒤에 성공한 실행이 없으면(샌드박스가 학생 파일을 아예 못 돌림) 멈춘다. 뒤에 성공이 있으면 Codex가 한 명령만 잘못 쳤다 고친 것이라(실측: 한글 폴더 이름을 잘못 적은 cwd) 줄 번호만 알린다.
FAIL=$(grep -n -F 'Failed to create unified exec process' "$LOG" | tail -1 | cut -d: -f1 || true)
if [ -n "$FAIL" ]; then
  OK=$(grep -n -E '^ succeeded in [0-9]+ms:' "$LOG" | tail -1 | cut -d: -f1 || true)
  if [ -z "$OK" ] || [ "$OK" -lt "$FAIL" ]; then echo "[rehearsal_turn] 학생 파일 실행 환경 오류(뒤에 성공한 실행 없음, $LOG:$FAIL) — 다음 턴을 보내기 전에 원인을 확인한다" >&2; exit 2; fi
  echo "[rehearsal_turn] 실행 하나가 실패했다가 뒤에서 성공함 — $LOG:$FAIL" >&2
fi
# 실행 머리만 읽는다. 답이나 명령 출력에 같은 글자가 있어도 모델 확인으로 세지 않는다.
HEADER=$(awk '/^--------\r?$/ { section++; next } section == 1 { sub(/\r$/, ""); print } section >= 2 { exit }' "$LOG")
printf '%s\n' "$HEADER" | grep -m1 '^model:' | sed 's/^/[모델] /' >&2 || true
printf '%s\n' "$HEADER" | grep -m1 '^reasoning effort:' | sed 's/^/[추론] /' >&2 || true
if [ -n "$SESSION" ] && ! printf '%s\n' "$HEADER" | grep -Fxq "session id: $SESSION"; then echo "[rehearsal_turn] 이어 간 대화가 준 id($SESSION)가 아니다 — $LOG의 session id 줄을 본다" >&2; exit 2; fi
if [ -n "${CODEX_MODEL:-}" ] && ! printf '%s\n' "$HEADER" | grep -Fxq "model: $CODEX_MODEL"; then echo '[rehearsal_turn] 모델 불일치 또는 미확인 — 결과를 통과 근거로 쓰지 않는다' >&2; exit 2; fi
if [ -n "${CODEX_REASONING:-}" ] && ! printf '%s\n' "$HEADER" | grep -Fxq "reasoning effort: $CODEX_REASONING"; then echo '[rehearsal_turn] 추론 불일치 또는 미확인 — 결과를 통과 근거로 쓰지 않는다' >&2; exit 2; fi
grep -A1 '^tokens used' "$LOG" | tail -1 | sed 's/^/[토큰] /' >&2 || true
if [ -s "$LAST" ]; then cat "$LAST"; echo; else echo "[rehearsal_turn] 마지막 답 파일이 비었다 — $LOG"; tail -30 "$LOG"; exit 1; fi
