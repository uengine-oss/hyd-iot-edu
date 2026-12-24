# VS Code 5 「매뉴얼 열아홉 편으로 돌려 보기」를 다시 찍을 때

학생은 보기만 하고 Codex가 나오지 않는 편이다. 결과 화면은 매뉴얼 열아홉 편을 랩 DB로 끝까지 돌린 한 판에서 나온 것이고, 구간마다 `놓기.py`가 그 화면을 촬영 폴더에 놓는다. 명령을 실제로 치는 곳은 추출(is-01b · is-01c)뿐이다.

- 촬영 폴더와 ZIP은 `../../../촬영도구/segs/lab-common.mjs` LABS의 `is` 줄이다(학생에게 내지 않는 ZIP이라 산출물에 없다). 매뉴얼 열아홉 편, 뽑은 줄 1,301, 사람이 정한 판정 표가 들어 있어, 화면을 다시 만들 일이 생기면 그 폴더에서 `python run.py db` → `link` → `pick` → `load` → `ask` → `diff` → `changed`를 돌린다. LLM에 보내지 않는다.
- `화면/is-02b.html`은 같은 매뉴얼에서 SOP를 세 번 따로 뽑은 답을 나란히 둔 것이다. 근거는 `세번뽑은답.csv`(세 판에서 그 조치 둘의 줄만 모음)이고, 화면의 스물네 칸이 모두 이 표와 같다. 「완화 근본」의 뜻을 적은 줄은 세 판이 글자까지 같고 둘째 · 셋째 판은 지시 전체가 같다. 첫 판은 LLM에 보여 준 본보기가 SOP-COOL-11이고 나머지는 SOP-COOL-14다.

## 찍는 차례

사용자가 시킬 때만 찍는다. Git Bash, `촬영도구/`에서. `T`는 `../합성/통합_04_08/단계표.md`, `S`는 이 폴더, `L`은 촬영 폴더다. 이름 머리 `r1`은 새 것으로 바꾼다.

```bash
./run.sh reset is-reset.mjs
<py> $S/놓기.py is-01a $L ; PAGE=1 ./run.sh rec r1-is-01a $T#is-01a
#   녹화 밖에서 촬영 폴더의 .env에 수업 키를 채운다(실습시작/reference/fill_lab_env.sh). 추출은 실제로 보낸다 — 요청 대여섯 번
./run.sh rec r1-is-01b $T#is-01b
#   네 번째 보냄 줄이 터미널에 뜰 때까지 기다린다($L/output/model_responses가 세 개)
./run.sh rec r1-is-01c $T#is-01c r1-is-01b
<py> $S/놓기.py 멈춤 $L
<py> $S/놓기.py is-01d $L ; PAGE=1 ./run.sh rec r1-is-01d $T#is-01d r1-is-01a
#   is-02a · 02b · 02c · 03a도 같은 꼴로 앞 구간을 이어 찍는다. is-03b는 첫 페이지라 r1-is-01c를 잇고, is-03c는 다시 r1-is-03a를 잇는다. is-04a까지 같은 꼴이다
(cd $L && <py> run.py db --no-open)
PAGE=1 VP='{width:1536,height:864,dsf:1.5}' ./run.sh dry r1-is-90 $S/준비_단계표.md#is-90        # 녹화 아님 — Neo4j Browser를 열고 물어 둔다
PAGE=1 VP='{width:1536,height:864,dsf:1.5}' ./run.sh rec r1-is-04b $T#is-04b r1-is-04a
<py> $S/놓기.py is-04c $L ; PAGE=1 ./run.sh rec r1-is-04c $T#is-04c r1-is-04a
<py> $S/놓기.py is-05 $L ; PAGE=1 ./run.sh rec r1-is-05 $T#is-05 r1-is-04c
PAGE=1 ./run.sh rec r1-is-06 $T#is-06 r1-is-05
PAGE=1 ./run.sh rec r1-iu-06 $T#iu-06 r1-is-06
#   끝나면 $L/.lab_connection.json이 가리키는 랩 DB 컨테이너를 docker rm -f -v로 지운다(라벨 hyd.practice.id가 같은 것만)
```
