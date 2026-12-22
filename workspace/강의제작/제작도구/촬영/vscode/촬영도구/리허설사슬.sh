#!/bin/bash
# 편 하나의 리허설 사슬(녹화 밖 — 영상_실습 길 14). 편 되돌리기 뒤 단계표의 「### 구간」을 차례대로 run.sh dry로 돌리고(머리 줄 「- 페이지: 1」 구간은 PAGE=1과
# --둘째화면의 화면 값), DRY FAIL이 나면 그 구간에서 멈춘다. dry는 Codex에 부탁을 보내지 않으므로, Codex가 랩에 써 넣을 파일은 「--넣기 <구간>=<폴더>」로 그 구간을
# 돌리기 직전에 그 폴더의 파일을 랩 app/features에 복사해 대신 채운다(강사 참조나 가이드 그대로 시험이 남긴 판). 같은 구간에 --넣기를 여러 번 주면 차례대로 복사한다.
#   ./리허설사슬.sh <단계표> <이름 머리> [--되돌리기 <segs/ 기준 모듈>] [--넣기 <구간>=<폴더>]… [--뒤 <구간>=<셸 명령>]… [--둘째화면 '{width:..,height:..,dsf:..}'] [--부터 <구간>] [--목록]
#   --뒤는 그 구간이 DRY OK로 끝난 뒤 녹화 밖에서 셸 명령 한 번을 돌린다(키 넣는 장면 뒤 fill_lab_env.sh로 키 채우기처럼 녹화에서도 구간 사이에 하는 일). 실패하면 멈춘다.
#   예: CODEX_HOME=<학생 역 CODEX_HOME> ./리허설사슬.sh ../합성/통합_02_07새/단계표.md d1208w --되돌리기 wn-reset.mjs --넣기 wn-02b=<폴더> --둘째화면 '{width:1536,height:864,dsf:1.5}'
#   --둘째화면은 둘째 페이지가 Neo4j Browser인 구간에만 쓴다(결과 화면 구간은 기본값).
#   --목록은 돌리지 않고 구간 · 페이지 · 넣을 파일 · 랩 폴더만 찍는다. 랩 폴더는 표 머리 「- 랩:」의 접두로 segs/lab-common.mjs LABS에서 읽는다.
#   DRY_TRIAL=<시험 한 바퀴 폴더>를 주면 --넣기 대신 답 기다림 자리마다 그 시험이 같은 부탁으로 바꾼 파일을 넣고, DRY_SHOTS=1이면 큐마다 화면 그림을 남긴다(단계실행.mjs · ctrl.mjs 머리말).
#   리허설 이름은 <이름 머리>-<구간>이고 기록은 run.sh dry가 work 아래에 남긴다. 녹화(run.sh rec)는 답을 읽고 표를 고치며 한 구간씩 찍으므로 이 사슬로 하지 않는다.
set -u
cd "$(dirname "$0")"
[ $# -ge 2 ] || { sed -n 2,9p "$0"; exit 2; }
tbl=$1; head=$2; shift 2
reset=""; vp=""; from=""; plan=0; declare -A put after
while [ $# -gt 0 ]; do
  case $1 in
    --되돌리기) reset=$2; shift 2;;
    --뒤) k=${2%%=*}; after[$k]=${2#*=}; shift 2;;
    --넣기) k=${2%%=*}; d=${2#*=}; [ -d "$d" ] || { echo "넣을 폴더 없음: $d"; exit 2; }; put[$k]="${put[$k]:-}"$'\n'"$d"; shift 2;;
    --둘째화면) vp=$2; shift 2;;
    --부터) from=$2; shift 2;;
    --목록) plan=1; shift;;
    *) echo "모르는 인자: $1 (리허설사슬.sh)"; exit 2;;
  esac
done
[ -f "$tbl" ] || { echo "단계표 없음: $tbl (지금 폴더 $(pwd) 기준 · 절대 경로)"; exit 2; }
key=$(sed -n 's/^- 랩: *\([A-Za-z0-9]*\).*/\1/p' "$tbl" | head -1)
[ -n "$key" ] || { echo "표 머리에 「- 랩:」이 없음: $tbl"; exit 2; }
lab=$(node -e "import('./segs/lab-common.mjs').then(m=>{const l=m.LABS['$key'];if(!l){console.error('LABS에 「$key」 없음 (segs/lab-common.mjs)');process.exit(3)}console.log(l.dir)})") || exit 2
# 구간 이름과 페이지: 「### 구간 <이름>」부터 표 줄(「|」)이 시작하기 전까지의 머리 줄에서 「- 페이지: 1」을 본다
mapfile -t segs < <(awk '/^### 구간 /{if(n!="")print n" "pg; n=$3; pg=0; inh=1; next} /^\|/{if(inh && pg && see=="결과")pg=2; inh=0} inh && /^- Browser 화면:/{see="Browser"} inh && /^- 결과 화면:/{see="결과"} inh && /^- 페이지: *1/{pg=1} END{if(n!="")print n" "pg}' "$tbl")
# pg 2 = 둘째 페이지에 결과 화면이 떠 있는 구간(「- 결과 화면:」 뒤 다음 「- Browser 화면:」 앞까지) — --둘째화면의 화면 값은 Browser 구간에만 준다(결과 화면은 config.json 값)
[ ${#segs[@]} -gt 0 ] || { echo "표에 「### 구간」이 없음: $tbl"; exit 2; }
for k in "${!put[@]}"; do printf '%s\n' "${segs[@]}" | grep -q "^$k " || { echo "--넣기의 구간 「$k」가 표에 없음"; exit 2; }; done
for k in "${!after[@]}"; do printf '%s\n' "${segs[@]}" | grep -q "^$k " || { echo "--뒤의 구간 「$k」가 표에 없음"; exit 2; }; done
if [ $plan = 1 ]; then
  echo "랩 $key: $lab"; [ -n "$reset" ] && echo "되돌리기 segs/$reset"
  for line in "${segs[@]}"; do s=${line% *}; pg=${line#* }; echo "$s  페이지 $pg${put[$s]:+  넣기:$(echo "${put[$s]}" | tr '\n' ' ')}${after[$s]:+  뒤:${after[$s]}}"; done
  exit 0
fi
if [ -n "$reset" ]; then
  log=$(mktemp); ./run.sh reset "$reset" > "$log" 2>&1 || { echo "되돌리기 실패 — $log"; tail -5 "$log" | cut -c1-400; exit 1; }
fi
started=1; [ -n "$from" ] && started=0
n=0
for line in "${segs[@]}"; do
  s=${line% *}; pg=${line#* }
  if [ $started = 0 ]; then [ "$s" = "$from" ] && started=1 || continue; fi
  while IFS= read -r d; do [ -n "$d" ] && { cp "$d"/* "$lab/app/features/" || { echo "넣기 실패: $d → $lab/app/features"; exit 1; }; }; done <<< "${put[$s]:-}"
  v=""; [ "$pg" = 1 ] && v=$vp; [ "$pg" = 2 ] && pg=1
  out=$(VP=$v PAGE=$pg ./run.sh dry "$head-$s" "$tbl#$s" 2>&1 | tail -2)
  echo "$out" | tail -1
  echo "$out" | grep -q "DRY OK" || { echo "$out" | head -1 | cut -c1-700; echo "멈춤: $s (리허설사슬.sh)"; exit 1; }
  n=$((n + 1))
  if [ -n "${after[$s]:-}" ]; then bash -c "${after[$s]}" || { echo "뒤 명령 실패: $s — ${after[$s]} (리허설사슬.sh)"; exit 1; }; fi
done
[ $started = 1 ] || { echo "--부터의 구간 「$from」가 표에 없음"; exit 2; }
echo "사슬 끝: DRY OK $n구간"
