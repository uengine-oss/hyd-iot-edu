// 단계 실행기 — 편마다 손으로 짜던 구간 모듈(segs/<편>-NN.mjs) 대신, 단계표 한 장의 구간 하나를 읽어 같은 조작을 한다. 조작은 segs/lab-common.mjs와
//   단계조작.mjs(06-2 · 07 편 공용 모듈과 함께 쓰는 Codex 답 · 결과 화면 · 터미널 조작)의 함수를 부른다. 단계표의 꼴은 이 머리말이 정본이다(초안은 단계표초안.mjs가 학생 가이드에서 뽑는다).
// 언제: 웹 VS Code를 단계표로 말 없이 녹화(run.sh rec) · 리허설(run.sh dry)할 때, 단계표를 녹화 전에 검사할 때, 찍은 take를 대본(또는 고친 대본)의 큐 · 구절에 묶을 때.
// 쓰는 법(Git Bash, 이 폴더에서 — <단계표>는 지금 폴더 기준 또는 절대 경로):
//   STEPS=<단계표>#<구간> ./run.sh dry <이름> ../단계실행.mjs           리허설(run.sh가 segs/ 기준으로 모듈을 찾으므로 ../ — 이 파일이다). 리허설은 Codex에 부탁을 보내지 않는다 — 부탁 조각을
//                                                                     입력칸에 써 본 뒤 지우고, 보내지 않은 답을 짚는 줄 · 옆 굴리기는 하지 않고 기록만 남긴다(한도를 녹화와 두 번 쓰지 않고, Codex가 랩 파일을 고친 채 녹화가 시작되지 않게)
//   STEPS=<단계표>#<구간> ./run.sh rec <이름> ../단계실행.mjs [앞 구간]  말 없는 녹화 — 닻 · 글 지도 · 숨긴 그림 기록의 꼴은 ctrl.mjs 머리말. 보낸 뒤 멈춘 take를 이을 때는 STEPS_SINCE=last
//                                                                     (보낸 부탁은 되돌릴 수 없다 — 그 구간의 보낸 덩이까지 건너뛰고 마지막으로 보낸 때부터 답을 잇는다)
//   STEPS_RESTORE=1 STEPS=… ./run.sh rec|dry …                     그 구간을 다시 찍을 때(리허설 · 멈춘 take 뒤) 녹화 시작 앞에 앞 구간 끝 화면을 되살린다(아래 「구간 끝 화면」). 터미널 줄까지
//                                                                     다시 쳐야 하면 STEPS_RETYPE=1. 처음부터 차례로 찍을 때는 주지 않는다 — 앞 구간 끝 화면이 그대로 시작이다
//   DRY_TRIAL=<시험 한 바퀴 폴더> STEPS=… ./run.sh dry …               리허설에서 보내지 않은 부탁의 답 기다림 자리에, 그 시험에서 같은 번호의 부탁이 바꾼 파일 사본(record.json)을 랩에 넣는다 —
//                                                                     뒤 줄이 여는 파일 · 치는 명령 · 결과 화면이 Codex가 고친 판을 본다(DRY_SHOTS=1 그림을 녹화 전 화면 재료로 쓸 때)
//   node 단계실행.mjs 되살림계획 <단계표>#<구간> [--기록 <폴더>] [--지금 <화면 json>]   화면 없이 되살릴 것만 본다(기본 기록 폴더 <work>/_단계/끝화면)
//   node 단계실행.mjs 검사 <단계표>[#<구간>]       화면 없이 표만 본다: 단계 · 대상 꼴, 큐 차례가 큐 파일의 그 구간과 같은지, 구절이 큐 글에 차례대로 있는지, 부탁 조각을 이은 글이 부탁 글과 같고
//                                                  말 안에 드는지(음성이 있으면 그 길이, 없으면 글자 수 어림), 다른 큐 파일에 같은 큐가 다른 글로 있는지, 그림 · 글상자 정의가 있고 칸 이름이 그 정의에 있는지
//   node 단계실행.mjs 묶기 <찍은 take> <새 take> <단계표>#<구간>   찍은 take(임시 큐 · 대본 큐 · 한 번 묶은 take)를 지금 표의 큐 · 구절로 묶은 take를 만든다(프레임 · 글 지도는 원래 take를 가리킨다) → 맞춤.py가 받는다
//   node 단계실행.mjs 점검 <찍은 take> <단계표>#<구간> [<take> <단계표>#<구간> …] [--json <파일>]   묶기와 같은 셈을 하되 take를 만들지 않고, 첫 걸림에서 멈추지 않고 걸린 것을
//                                                  모두 JSON 한 줄로 낸다(꼴은 아래 「점검」 — 촬영도구/고침범위.py가 부른다). take · 표가 없거나 꼴이 틀리면 종료 2
// ── 단계표의 꼴(편 폴더 합성/<편>/단계표.md — 본보기 합성/통합_02_06-1/단계표.md) ──
//   맨 위 「# 제목」 아래, 첫 「##」 앞의 머리 줄: 「- 랩: <segs/lab-common.mjs LABS의 접두>」(촬영 폴더 · 큐 파일) · 「- 큐 파일: <촬영/vscode/ 기준>」(LABS와 다를 때만) ·
//     「- 부탁 글: <표 파일 기준 경로>」(부탁 줄이 즉석 부탁 밖의 번호를 쓸 때 — 대본 .md의 「### 부탁 글」 번호 ① …, 또는 학생 가이드 .html — 그 번호는 <절>-<그 절 몇째 Codex 글>, 가이드읽기) ·
//     「- 랩 DB: 없음 | <할 일> · <할 일> …」(꼭 적는다 — 랩 폴더에 app/utils/db.py가 있으면 빈 랩 DB를 만드는 python run.py 할 일부터 단계를 쌓는 할 일을 차례대로, 07 graph-lab은 db · constraints · load · update).
//   「##」 · 「###」 제목은 사람이 읽는 나눔(장 · 가이드 할 일)이고 그 아래 글은 읽지 않는다. 읽는 제목은 넷이다.
//   「### 즉석 부탁」 아래 「- 즉<N>: <한 문단 글>」 — 가이드에 없는 부탁 글. 녹화에서 Codex 답이 모자라거나 빗나가 강사가 그 자리에서 그 부분만 보강해 달라고
//     (또는 보강한 부탁을) 보낼 때(영상 V-13), 그 답을 본 뒤 다음 구간을 찍기 전에 적는다. 부탁 줄의 번호는 「즉<N>」이고 같은 대화에 이어 보낸다.
//   「### 글상자 <이름>」 아래 「- 제목: …」 · 「- 자리: x, y」(프레임 px) · 번호 줄 「1. …」, 또는 「- 정의: <모듈>#<경로>」(segs/ 기준 모듈이 내는 {lines, title?, at?} — 예 wo-common.mjs#NOTE.cq).
//   「### 그림 <이름>」 아래 「- 정의: <모듈>#<경로>」 — 펜 그림 정의 {id, board, items}(꼴은 draw.mjs). 정의는 모듈 한 곳에 두고 단계표 · 넘김그림.mjs · 그림검사.mjs가 같은 이름으로 부른다.
//   「### 구간 <접두>-<두 자리>[글자]」 — 큐 파일의 segment(<구간>.mjs)와 같은 이름. 그 아래 머리 줄 「- 페이지: 0 | 1」(기본 0 웹 VS Code · 1 결과 화면) ·
//     「- 결과 화면: 「제목 앞머리」 [output/<파일>.html]」(결과 화면을 처음 여는 페이지 1 구간 — 녹화 전에 연다. 파일을 적지 않으면 output/result.html, 랩이 쓰는 다른 화면이면 그 파일 — 6회차 모은 표 output/fleet.html) · 「- 그림 화면: <1920×1080 그림의 절대 경로>」(웹 VS Code 밖의 화면 위에
//     펜 그림 · 글상자를 그리는 페이지 1 구간 — 녹화 전에 둘째 페이지에 그 그림을 가득 띄운다, lab-common imageView. 16:9가 아니면 멈춘다) · 「- 결과 화면: 옛 「제목 앞머리」」(Browser로 바꿔 쓰던 둘째 페이지에 결과 화면을 다시 띄우는 구간 — Browser로 바꾸기 앞의 옛 결과를 띄워, 그 구간의 F5가 새 결과를 읽는다) · 「- Browser 화면: 이어서」(결과 화면을 보고 Browser로 돌아온 구간 — 연결 · 지난 결과 카드가 남은 채 연다) · 「- Browser 화면: 열기」(Neo4j Browser를
//     처음 여는 페이지 1 구간 — 녹화 전에 둘째 페이지를 그 랩 폴더 연결 파일의 Browser 주소로 새로 열어 연결 창에서 시작한다. 결과 화면 · 그림 화면과 함께 쓰지 않는다) · 「- 시작: 탭 없음 | 탭 a, b · 터미널 닫힘 | 열림 · 탐색기 a, b · output 없음 | 있음」
//     (녹화 전에 화면을 재고 다르면 멈춘다) · 「- 화살표: x, y」(앞 구간을 주지 않을 때 화살표 자리, CSS px) · 「- 다음: …」 ·
//     「- 녹화 전 그림: <그림> <칸 …>[ · 고리 <칸>][ · 덧긋기 <획>]」 · 「- 녹화 전 글상자: <이름>」(앞 구간 끝에 떠 있던 것을 긋는 움직임 없이 다시 띄운다 — 조작 기록 밖) ·
//     「- 앞 부탁: <큐>」(앞 구간에서 그 큐가 보낸 부탁의 답을 이 구간의 답 기다림이 잇는다 — 기다리는 동안 명령 · 결과 화면을 다녀온 뒤) ·
//     「- 쓰는 빠르기: 1.3」(부탁 글이 말보다 길어 다 들어가지 않는 구간을 다시 찍지 않고 묶을 때 — 글을 쓰는 동안만 그 배로 빨리 돌린 take를 나눔.json 「빠르게」로 먼저 만들고 그 take를 묶는다) ·
//     「- 대화: 열어 둠 | 이어서 | 이어서 · 열어 둠」(에이전트와의 대화 하나 사이사이에 사진 장면을 끼우는 편 — 7회차 보고서. 열어 둠 = 이 구간이 「나 >」로 선 대화를 둔 채 끝난다, 이어서 = 앞 첫 페이지 구간이 열어 둔 그 대화에서 시작한다.
//       열린 대화는 되살릴 수 없으니 이어서 구간을 다시 찍을 때는 대화를 연 구간부터 다시 찍는다) ·
//     「- 랩 DB 끝: <할 일> | 없음」(그 구간이 끝난 때의 랩 DB 단계를 표의 명령 줄로 셀 수 없을 때만 — Codex가 친 명령 등), 그리고 표 하나.
//   표 머리는 「| # | 가이드 | 큐 | 구절 | 단계 | 대상 | 모양 |」이고 한 줄이 한 단계(조작 하나)다. 칸 글 속 「|」는 「\|」로 적는다.
//     # = 1부터 차례 · 가이드 = 맞대어 볼 가이드 자리(<절>-<할 일 번호> 등 — 사람이 보는 칸) · 큐 = 큐 id(앞 줄과 같은 큐면 〃) ·
//     구절 = 그 조작을 하는 말 속 구절(큐의 첫 줄은 at, 다음 줄은 atPhrase) · 〃 = 앞 줄과 같은 자리에서 곧바로 · (말 끝) = 그 큐의 말이 끝난 뒤 · (말 앞) = 다음 큐의 말을 시작하기 전(결과 화면 F5).
//   단계 · 대상(「」는 글을 그대로 감싼다 — 그 글 안에 「」가 있으면 『』로 적는다):
//     짚기 <짚을 대상> + 모양 칸 · 짚기 지움 · 글상자 <이름> [앞 N줄] · 글상자 걷기 · 새 터미널 [더하기 단추](위쪽 메뉴로, 「더하기 단추」면 터미널 칸 오른쪽 위 +로 열고 프롬프트를 기다린 뒤 결과 뒤 쉼) · 폴더 펴기 | 폴더 접기 | 파일 열기 <랩 폴더 기준 경로>(깊이는 경로 마디 수) ·
//     탐색기 복사 붙여 넣기 <경로>(행을 골라 Ctrl+C · Ctrl+V — 붙인 새 행의 이름을 기억한다) · 이름 바꾸기 「새 이름」(같은 구간에서 방금 붙인 행을 F2로 — 4회차 「.env.example을 복사해 붙여 넣고 이름을 .env로」) ·
//     편집기 고치기 「그 줄에만 있는 글」 「옛 낱말」 「새 낱말」(학생이 손으로 고치는 값 하나 — 보이는 줄에서 옛 낱말을 두 번 눌러 고르고 새로 친다. 뒤에 저장을 둔다) · 저장(Ctrl+S — 앞 탭이 저장될 때까지) · 줄 꺾기(Alt+Z — 앞 편집기의 칸보다 긴 줄을 꺾는다. 탭이 열린 동안만이라 다시 연 파일은 다시 꺾고, 이미 꺾였거나 꺾을 줄이 없으면 멈춘다. 꺾인 줄을 「편집기 줄」로 짚으면 이어진 화면 줄까지 한 줄) · 줄 꺾기 풀기(Alt+Z를 한 번 더 — 꺾은 채 끝내면 뒤 구간 첫 화면과 튈 때) · 탭 닫기 <이름> · 탭 누르기 <이름>(이미 열어 둔 파일로 돌아갈 때) · 줄로 가기 N[~M](편집기를 굴려 그 줄들을 들인다) | 「줄의 첫 글」 <랩 폴더 기준 경로>(그 글로 시작하는 줄을 편집기 위쪽에 세운다 — 줄 꺾기 뒤 편집기보다 긴 줄을 지나갈 때, 줄 번호는 녹화 때 그 파일에서 찾는다) · 맨 위로 「그 파일 첫 줄의 앞 글」 · 편집기 찾기 「값」 [N개](앞 편집기에서 Ctrl+F로 한 줄만 걸리는 값을 찾아 그 줄로, N개를 적으면 그 수만큼 걸리는 값의 첫 줄로 — 단계조작.mjs 편집기찾기.
//     줄 번호로 가기 N(Ctrl+G 칸에 번호를 넣고 Enter — Codex가 줄 번호를 글자로만 알려 줘 누를 링크가 없을 때. 먼 줄도 바로 간다) ·
//     찾기를 나눠 말하는 장면은 그 앞에 찾기 칸 열기 · 찾기 칸에 넣기 「조각」(여러 줄)을 저마다의 구절에 둔다 — 편집기 찾기가 남은 글을 마저 넣고 칸을 닫는다. 「0개」는 그 파일에 없는 것을 보이는 장면 — 「No results」를 확인하고 닫는다) ·
//     명령 「칠 글」(터미널 프롬프트 줄을 누르고 친다) · 엔터 · 실행 기다림 「끝나면 터미널에 뜨는 글」(세 분까지 — 메모리가 모자라면 랩 DB를 새로 띄우는 데 60초를 넘는다. 그 글이 있고 맨 끝 줄이 빈 프롬프트로 돌아올 때까지 — 같은 명령을 다시 쳐도 새 실행을 기다린다) ·
//     대화 「칠 글」(랩의 python run.py chat이 띄운 빈 「나 >」 줄을 누르고 친다) · 대화 답 「칠 글」 | <답 표.json> <꼴>(에이전트가 물어 선 「답 >」 줄에 — 7회차 퀴즈. 문제가 녹화할 때마다 달라 편 폴더의 답 표에서 문제에 든 주제 낱말의 그 꼴 답을 고른다. 표의 답이 「(시간 초과)」면 치지 않고 문제 시계가 다 갈 때까지 기다린다 — 단계조작.mjs 문제답). 둘 다 다음 줄에 엔터를 둔다. 빈 줄로 대화를 끝낼 때는 엔터만 두고
//     실행 기다림 「대화를 끝냈습니다」로 셸 프롬프트를 기다린다. 대화는 연 구간에서 끝낸다(열린 대화는 되살릴 수 없다 — 검사가 멈춘다. 대화 사이에 사진 장면이 드는 편만 구간 머리 「- 대화:」로 나눈다) ·
//     터미널 굴리기 「보일 줄의 글」 [위쪽까지](위쪽까지 = 이미 보여도 칸 맨 위쪽에 설 때까지 내린다 — 이어지는 여러 줄을 한 화면에서 짚을 때. 출력이 터미널 칸보다 길어 짚을 줄이 화면 밖일 때 그 줄이 칸 위쪽에 설 때까지 휠로 — 이미 위로 굴려 두었으면 아래로 먼저 찾는다. 다음 결과로 내려갈 때 「맨 아래로」를 거치지 않는다 — lab-common termScrollTo) · 터미널 맨 아래로 [도는 중](빈 프롬프트가 맨 끝 줄로 보일 때까지 아래로. 「도는 중」이면 명령이 아직 도는 동안이라 빈 프롬프트를 기다리지 않고 끝까지만 내린다.
//     위로 굴린 뒤 명령 · 엔터 · 새 터미널 · 구간 끝 앞에 꼭 둔다 — 검사가 멈춘다. 다음 명령은 프롬프트 줄을 눌러 치고, 구간 끝 화면은 늘 맨 아래다) ·
//     F5 「결과 화면 제목 앞머리」 · 결과 누르기 <결과 화면 대상>(짚을 대상의 결과 머리 · 칸 | 카드 · 글 · 요소 꼴 — 접힌 실행 기록 상자를 펼치거나 단추를 누른다, 둘째 페이지) · 새 대화 · Codex 입력칸 누르기 · Codex 답 링크 누르기 「링크에 든 글」 <열릴 파일의 랩 폴더 기준 경로>[:줄](답의 줄 링크를 눌러 그 파일을 편집기에 연다 — 앞 탭이
//     그 파일이 될 때까지, 리허설은 보낸 답이 없어 그 파일을 F1 파일 찾기로 연다 — :줄을 주면 그 줄로, 시험 답의 링크가 가리킨 줄) · 부탁 <번호> 「조각 끝 글」 · 부탁 <번호> (끝)(같은 번호 줄이 이어져 한 부탁 — 조각마다 그 구절에서 써 넣고 마지막 조각 뒤 말 끝에서 보낸다,
//     lab-common askAlong. 조각 줄 사이에 다른 줄을 두면 쓰는 사이 조작 — 쓰다가 파일을 열어 짚는 장면 — 이고, 그 뒤 다음 조각 앞에는 「Codex 입력칸 누르기」를 둔다(글 끝에서 잇는다)) · 그림 그리기 <그림> <칸 …>(말에 맞춰 한 획씩) · 그림 띄우기 <그림> [<칸 …>](긋는 움직임 없이, 없으면 전부) · 그림 고리 <그림> <칸>(「지금 여기」 동그라미 — 앞 고리 · 덧긋기를 지운다,
//     모양 칸 「이어서」면 둔다) · 그림 덧긋기 <그림> <획>(그은 획을 빨갛게 — 모양 칸 「이어서」는 고리와 같다) · 그림 지우기 <그림> <칸 …> · 그림 걷기 <그림> ·
//     옆 굴리기 <Codex 답 대상> · 표 <Codex 답 대상>(답 칸보다 넓은 표를 그 표 위에서 옆으로 굴려 대상 칸을 들인다) · 옆 되돌리기 표 <Codex 답 대상>(왼쪽 끝으로 — 구간 끝은 늘 옆 굴림 0) ·
//     Neo4j Browser(페이지 1, 둘째 페이지가 Browser일 때만 — 브라우저조작.mjs): Browser 연결(Connect) · Browser 넣기 <절>-<몇째>(학생 가이드의 「Neo4j Browser 입력 칸」 글) |
//     파일 <랩 폴더 기준 경로> 「표지 줄」(그 줄 다음부터 빈 줄 · 다음 // 줄 앞까지, 앞머리 // 줄은 건너뜀 — 녹화 때 읽는다) | 「쿼리」(Ctrl+A 뒤 한 번에 넣는다) ·
//     Browser 되부르기(빈 입력칸에서 위 화살표 — 이 판 Browser는 실행하면 입력칸을 비우므로 물을 값을 바꿔 다시 물을 때 고치기 앞에 둔다) · Browser 고치기 「옛 글」 「새 글」(끌어 골라 바꿔 친다) ·
//     Browser 실행(실행 단추 — 맨 위에 새 결과 카드가 설 때까지) ·
//     쉼 <ms> · 말(조작 없이 말만 하는 큐). 큐 밖에서 도는 단계(큐 · 구절 칸을 비운다): 답 기다림 [기다림 말 큐 …](보낸 부탁의 답이 다 설 때까지) ·
//     터미널 기다림 「뜰 글」 [기다림 말 큐 …] [N초](앞 엔터로 친 명령이 오래 걸릴 때 — 기다린 시간은 합칠 때도 그대로 둔다, 기본 420초) · 대화 기다림 나 | 답 | 읽음 [기다림 말 큐 …] [N초](맨 끝 줄이 빈 「나 >」 · 「답 >」로 설 때까지 — 대화를 연 엔터 · 말을 보낸 엔터 뒤. 읽음 = 7회차 퀴즈가 채점을 보인 뒤 「다 읽었으면 Enter…」로 서는 때, 다음 줄은 엔터) · 구간 끝(마지막 줄 — 말 끝과 구간 끝을 적고 남은 강조 · 그림 · 글상자를 걷는다.
//     없으면 녹화 제어가 끝을 적고, 그림 · 글상자가 떠 있으면 멈춘다).
//   기다리는 동안 하는 말: 부탁 줄 뒤 · 답 기다림 줄 앞의 큐는 답이 먼저 와도 끝까지 하는 말(늘)이고 조작을 붙일 수 있다(그 말이 끝나면 걷을 강조는 「(말 끝) 짚기 지움」).
//     답이 늦을 때만 하는 말은 답 기다림 · 터미널 기다림의 대상에 적는다(녹화는 하지 않고 닻에 남긴다 — 조작을 붙일 수 없다).
//   짚을 대상: 탐색기 칸 · 편집기 칸 · Codex 칸 · Codex 입력칸 · 칸 탭 「이름」(오른쪽 칸 위의 보기 탭 — Chat · Codex) · 탐색기 머리 · 탐색기 <경로> · 편집기 줄 「줄의 첫 글」[~「끝 줄의 첫 글」 | 모두] · 편집기 글 「든 글」[~「끝 글」](줄 첫 글이 아니어도 되고 꺾인 줄도 이어 본다, 안 보이면 굴려 들인다 — 녹화 답을 읽고 채운다) · 줄 번호 N · 탭 [「이름」] · 터미널 「든 글」 ·
//     글상자 N | 「든 글」 · 그림 칸 <칸> · Codex 단추 「이름(aria-label)」 · Codex 답 「CSS」 「든 글」 [N번째 | 마지막] · 결과 행 「첫 칸 글」 [「다른 칸 글」] [칸 N](문서 전체에서 한 줄 — 첫 칸이 같은 줄이 여럿이면 다른 칸 하나의 글로 가린다) · 결과 머리 [「CSS」] ·
//     결과 칸 「제목에 든 글(h3 · 새꼴은 h2)」 | 결과 카드 「카드 제목(앞머리만 적어도 된다 — 3회차 새꼴은 .card의 h3 · summary b)」 + [행 「첫 칸 글」 [칸 N]](그 칸 · 카드 안의 표 줄, 칸 N은 0부터) +
//     [「CSS」 [「든 글」 [첫째]]](첫째 = 그 글이 든 것이 여럿이면 맨 앞 — LLM이 쓴 결론처럼 같은 말이 몇 번 나올지 모르는 자리) · 결과 글 「든 글」(그 글을 품은 가장 작은 요소 — 문서 전체에서 하나) · 결과 요소 「CSS」 [「든 글」](문서 전체에서 하나 — 제목 없는 카드 안의 표 줄처럼
//     칸 · 카드로 좁힐 수 없고 글도 녹화 전에 모르는 대상을 자리로 짚는다. 3회차 기대 답 시험 표의 Codex가 더한 줄은 「tbody > tr:nth-child(8)」)(결과 화면 대상은 화면 밖이면 굴려 들인다) · Browser 입력칸 | 실행 단추 | 연결 단추 | 그림 ·
//     Browser 결과 [「든 글」](맨 위 카드, 든 글을 주면 그 글을 품은 가장 작은 요소 — Browser 대상에는 조각 · 흐리게 · 굴리지 않고를 쓰지 않는다). 모양 칸은 「 · 」로 이은 낱말: 띠 | 밑줄 | 테두리 | 동그라미(하나) · 흐리게 ·
//     이어서(앞 강조를 남긴다) · 화살표 없이 · 화살표 접기칸(탐색기 대상 — 경로 툴팁을 피해 접기 화살표 칸에) · 화살표 줄머리(편집기 줄 — 줄 번호 칸 옆에) · 조각 「줄 안의 글」 ·
//     굴리지 않고(Codex 답 · 결과 화면 대상 — 들이지 않고 그 자리) · 맨 위로(결과 화면 대상을 화면 위 70px에 들인다 — 「이어서」로 함께 짚을 짝이 그 아래 멀리 있을 때) · 자리 <0~1>(Codex 답 대상을 보이는 칸의 위에서 그 높이쯤에 들인다, 기본 0.3).
//   짚기 줄은 녹화 때 c.emph를 한다 — 화살표가 그 대상 옆으로 가고(영상 V-14 「커서는 짚을 대상에 미리 가 있고」), 강조는 화면에 그리지 않고 다시 그릴 값만 남는다(얹기가 그린다).
//   녹화 뒤 대본을 쓰며 고른 짚기(대본 전에 찍는 구간의 Codex 답 안 글처럼 녹화 전에 모르는 글)는 이 표가 아니라 편 폴더 짚기.json(꼴은 얹기.py 머리말)에 적는다. 답을 굴려야 보이는 글
//   (옆 굴리기)이나 답이 선 뒤에 따로 찍는 답 보기 구간은 답을 읽고 표에 적는다.
// ── 구간 끝 화면(06-2 · 07이 편마다 따로 하던 끝 기록과 되돌리기를 실행기 하나로) ──
//   적기: 구간이 끝날 때마다 <take>/끝화면.json(열린 폴더 · 탭 · 앞 탭 줄과 굴림 · 탭 줄 굴림 · 탐색기 · 터미널 줄 · Codex 대화 칸 · 초점, 둘째 페이지는 결과 화면 제목 · 굴림)과
//     <take>/랩사본/(app/features · output — run.py가 없는 폴더면 폴더 전부)을 남기고, 녹화 take면 <work>/_단계/끝화면/<구간>.json에도 적는다(되살리기는 이것만 읽는다). 구간 끝에 옆 굴림이 남으면 멈춘다(단계조작.mjs).
//   되살리기(STEPS_RESTORE=1): 랩 파일은 늘 표에서 바로 앞 구간 take의 사본으로. 첫 페이지 구간은 앞 구간과 장(<접두>-<NN>의 NN)이 같을 때만 표에서 앞 첫 페이지 구간의 끝 화면을 되살리고
//     견준다 — 장이 바뀌면 영상 V-5의 편집점이라 화면은 되살리지 않고 그 장의 시작(랩 파일 · 열린 결과 화면 · 「- 시작:」 확인)만 맞춘다. 다만 장 첫 구간을 다시 찍을 때는
//     버린 take가 남긴 탭 · 선택이 첫 화면에 남으므로 STEPS_RESTORE_SCREEN=1을 함께 주어 앞 첫 페이지 구간의 끝 화면까지 되살린다. 둘째 페이지 F5 구간은 앞 둘째 페이지 구간이 끝난
//     옛 결과 화면을 띄운다. 랩 DB(「- 랩 DB:」가 없음이 아닐 때)는 앞 구간이 끝난 단계(표에서 그 구간까지 친 단계 명령 — 기록과 다르면 멈춤)로 맞춘다: 이 구간이 단계를 바꾸거나 랩 DB가
//     살아 있지 않거나 STEPS_REBUILD=1이면 컨테이너(라벨이 연결 파일과 같을 때만)를 지우고 그 단계까지 python run.py <할 일> --no-open을 녹화 밖에서 친다(07 wg-state.mjs와 같다).
//     Codex 대화는 되살리지 않는다(입력칸에 남은 글은 멈춤). Neo4j Browser를 이어 쓰는 구간은 되살리지 않고(결과 카드는 쿼리를 차례로 다시 돌려야 쌓인다 — 멈춤),
//     Browser를 여는 구간은 랩 파일 · 랩 DB만 되살린 뒤 Browser를 새로 연다.
// ── 두 길(한 구간 안에서 섞으면 몇째 줄이 비었는지 대며 멈춘다) ──
//   대본 뒤(큐 · 구절이 다 찼다): 큐마다 ctx.say(큐, …, {at: 첫 구절}), 다음 구절은 atPhrase — 구간 모듈로 찍은 것과 같은 닻이 남는다.
//   대본 전(큐 · 구절이 다 비었다 — 초안으로 바로 찍을 때): 줄(과 〃 · (말 끝)으로 붙은 줄, 같은 부탁의 조각 줄)마다 자리 큐 <구간>-s<번호>(글 「⟦번호⟧」)로 찍는다.
//     대본을 쓴 뒤 표에 큐 · 구절을 채우면 묶기가 자리 큐를 대본의 큐 · 구절로 바꾼다 — 같은 큐의 둘째 덩이부터는 큐 시작 닻을 빼고 첫 조작 → 구절 닻, 말만 하는 큐는 그 줄 자리에 큐 시작 닻을 끼운다.
//     그래서 대본 뒤 길로 찍은 take와 같은 꼴이 된다. 대본 뒤 길로 찍은 take(대본을 쓴 뒤 다시 찍은 구간)와 한 번 묶은 take도 묶기가 먼저 대본 전 꼴로 푼 뒤 같은 셈으로 묶으므로,
//     어느 take든 대본에서 조작이 걸린 구절을 바꾸거나 큐를 나누고 합쳐도 다시 찍지 않고 표를 고쳐 다시 묶는다(조작 · 자리 나눔이 바뀌면 묶기가 「다시 찍는다」로 멈춘다). 글상자의 글 · 제목 · 자리도 그렇다.
// 멈추는 때(표 파일:줄을 댄다): 모르는 단계 · 대상 꼴이 틀림 · 빈 칸 · 큐 파일에 없는 큐 · 표의 큐 차례가 큐 파일의 그 구간과 다름 · 구절이 큐 글에 차례대로 없음 · 모양이 짚기 밖에 있음 ·
//   글상자 · 그림 정의가 없거나 칸 이름이 정의에 없음 · 부탁 글을 찾지 못함 · 조각을 이은 글이 부탁 글과 다름 · 큐 밖 단계에 큐 · 구절이 있음 · 구간 끝이 마지막 줄이 아님.
//   화면에서 대상이 없거나 여럿이면 lab-common · 단계조작.mjs · draw.mjs가 큐 id를 대며 멈춘다.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {labUi, atPhrase, em, LABS, PAUSE, rest, speechEnd, newTerminal, termWait, termLine, termScrollTo, termScrollDown, afterResult, codexEl, composerText, zoneInPage,
 askAlong, cutPairs, asksIn, alongFit, SAY_MS, codexSubmit, codexWait, waitLines, resultView, imageView, exists, codexFocus, lastSent, noteSent,
 pre, fold, openFile, copyPaste, renameRow, closeTab, pressTab, twistie, label, labelBox, tabName, lineNo, lines, overflows, wrappedAfter, wrappedRows, area, codexInput, gutter, faint, editorShow, editorTop, blankChat, palette, 말시각읽기} from './segs/lab-common.mjs';
import {크기표시기다림, 친글확인, 답끝으로, 답짚기, 답링크누르기, 옆굴리기, 옆되돌리기, 결과짚기, 결과누르기, 터미널기다림, 대화기다림, 답넘김, 시간초과확인, 문제답, 편집기글바꾸기, 편집기되돌리기, 터미널고르기, 터미널닫기, 명령되부르기, 끝맺기, 보냄적기, 보냄읽기, 화면읽기, 화면다름, 끝화면적기, 끝기록읽기, 끝기록폴더, 되살리기, 편집기찾기, 편집기글, 찾기칸열기, 찾기칸넣기, 편집기고치기, 옛결과두기, 옛결과화면, 줄세우기, 줄번호로, 실행끝기다림} from './단계조작.mjs';
import {TYPE_MS} from './ui.mjs';
import {Browser열기, Browser연결, Browser넣기, Browser되부르기, Browser고치기, Browser실행, Browser짚기, Browser페이지} from './브라우저조작.mjs';
import {pathToFileURL} from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)).replace(/\\/g, '/');
const CUEDIR = HERE + '/..';   // 촬영/vscode/ — 큐 파일 *_큐.json 자리(ctrl.mjs와 같다)
const AUDIO = HERE + '/../음성/';
const CFG = JSON.parse(fs.readFileSync(HERE + '/config.json', 'utf8'));
const WORK = path.resolve(HERE, CFG.work).replace(/\\/g, '/');
const COLS = ['#', '가이드', '큐', '구절', '단계', '대상', '모양'];
const SAME = '〃', END = '(말 끝)', BEFORE = '(말 앞)', SPECIAL = [SAME, END, BEFORE];
const SHAPES = {'띠': 'band', '밑줄': 'underline', '테두리': 'box', '동그라미': 'circle'};
const 채점읽음 = '다 읽었으면 Enter를 누르세요 — 다음 문제가 나오고, 그때부터 시간을 잽니다.';   // 랩의 app/utils/quiz_clock.py가 문제 사이에 띄우는 줄(실습시작/lab_quiz.py)
const OUT = ['답 기다림', '터미널 기다림', '대화 기다림', '구간 끝'];   // 큐 밖에서 도는 단계(큐 · 구절 칸을 비운다)

// ── 표 읽기 ──
export class 표오류 extends Error {}
const at = (t, no) => path.basename(t.file) + ':' + no;
const quoted = s => [...s.matchAll(/「([^」]*)」/g)].map(m => m[1].replace(/『/g, '「').replace(/』/g, '」'));   // 짚을 글 안의 「」는 『』로 적는다(터미널 줄 「만듦 『오답 노트』」)
const bare = s => s.replace(/「[^」]*」/g, '').trim();
const 나눔 = s => s.replace(/「[^」]*」/g, x => x.replace(/·/g, '\u0001')).split(/\s*·\s*/).map(x => x.replace(/\u0001/g, '·').trim()).filter(Boolean);   // 「 · 」로 나누되 「」 안의 ·는 두고
// 단계표 파일 → {file, meta, notes: {이름: {title, at, lines}}, segs: Map(이름 → {name, line, meta, rows})}
export function 표읽기(file) {
 const abs = path.resolve(file).replace(/\\/g, '/');
 if (!fs.existsSync(abs)) throw new 표오류('단계표가 없음: ' + abs);
 const t = {file: abs, meta: {}, notes: {}, pens: {}, segs: new Map()};
 let cur = null, m;
 fs.readFileSync(abs, 'utf8').replace(/\r/g, '').split('\n').forEach((L, i) => {
  const no = i + 1;
  if ((m = /^#{2,4}\s+구간\s+(\S+)\s*$/.exec(L))) { if (t.segs.has(m[1])) throw new 표오류(at(t, no) + ': 구간 ' + m[1] + '이 둘'); cur = {kind: 'seg', o: {name: m[1], line: no, meta: {}, rows: [], head: false}}; t.segs.set(m[1], cur.o); return; }
  if ((m = /^#{2,4}\s+글상자\s+(\S+)\s*$/.exec(L))) { if (t.notes[m[1]]) throw new 표오류(at(t, no) + ': 글상자 ' + m[1] + '이 둘'); cur = {kind: 'note', o: {name: m[1], line: no, title: null, at: null, lines: [], ref: null}}; t.notes[m[1]] = cur.o; return; }
  if ((m = /^#{2,4}\s+그림\s+(\S+)\s*$/.exec(L))) { if (t.pens[m[1]]) throw new 표오류(at(t, no) + ': 그림 ' + m[1] + '이 둘'); cur = {kind: 'pen', o: {name: m[1], line: no, ref: null}}; t.pens[m[1]] = cur.o; return; }
  if (/^#{2,4}\s+즉석 부탁\s*$/.test(L)) { if (t.adhoc) throw new 표오류(at(t, no) + ': 「### 즉석 부탁」 절이 둘'); t.adhoc = {}; cur = {kind: 'adhoc'}; return; }
  if (/^#{2,}/.test(L)) { cur = {kind: 'none'}; return; }
  if (/^#/.test(L)) return;
  if ((m = /^- ([^:]+):\s*(.*)$/.exec(L)) && cur?.kind !== 'none') {
   const [k, v] = [m[1].trim(), m[2].trim()];
   if (!cur) t.meta[k] = {v, no};
   else if (cur.kind === 'seg') cur.o.meta[k] = {v, no};
   else if (cur.kind === 'adhoc') {
    if (!/^즉\d+$/.test(k)) throw new 표오류(at(t, no) + ': 즉석 부탁 번호는 「즉1」 · 「즉2」 …(「- 즉N: <한 문단 글>」)');
    if (t.adhoc[k]) throw new 표오류(at(t, no) + ': 즉석 부탁 ' + k + '이 둘');
    if (!v) throw new 표오류(at(t, no) + ': 즉석 부탁 ' + k + '의 글이 빔');
    t.adhoc[k] = {v, no};
   }
   else if (k === '정의') { if (!/^[^#\s]+\.mjs#[\w$.]+$/.test(v)) throw new 표오류(at(t, no) + ': 정의는 「<segs/ 기준 모듈>.mjs#<내보낸 이름>[.<칸>]」(예 wo-common.mjs#FLOW)'); cur.o.ref = {v, no}; }
   else if (cur.kind === 'pen') throw new 표오류(at(t, no) + ': 그림에 모르는 칸 「' + k + '」(정의만)');
   else if (k === '제목') cur.o.title = quoted(v)[0] ?? v;
   else if (k === '자리') { const p = v.split(/[,\s]+/).filter(Boolean).map(Number); if (p.length !== 2 || p.some(x => !Number.isFinite(x))) throw new 표오류(at(t, no) + ': 글상자 자리는 「x, y」(프레임 px)'); cur.o.at = p; }
   else throw new 표오류(at(t, no) + ': 글상자에 모르는 칸 「' + k + '」(제목 · 자리 · 번호 줄, 또는 정의)');
   return;
  }
  if (cur?.kind === 'pen' && L.trim()) throw new 표오류(at(t, no) + ': 그림 ' + cur.o.name + ' 아래에는 「- 정의: …」 한 줄만');
  if (cur?.kind === 'adhoc' && L.trim()) throw new 표오류(at(t, no) + ': 즉석 부탁 아래에는 「- 즉N: <한 문단 글>」 줄만');
  if (cur?.kind === 'note' && (m = /^\d+\.\s+(.+)$/.exec(L))) { cur.o.lines.push(m[1].trim()); return; }
  if (cur?.kind === 'seg' && /^\|/.test(L)) {
   const cells = L.replace(/\\\|/g, '\u0000').split('|').slice(1, -1).map(x => x.replace(/\u0000/g, '|').trim());
   if (!cur.o.head) { if (cells.join('|') !== COLS.join('|')) throw new 표오류(at(t, no) + ': 표 머리가 「| ' + COLS.join(' | ') + ' |」이 아님'); cur.o.head = true; return; }
   if (cells.every(x => /^:?-+:?$/.test(x))) return;
   if (cells.length !== COLS.length) throw new 표오류(at(t, no) + ': 칸이 ' + cells.length + '개(' + COLS.length + '개여야 — 글 속 | 는 \\| 로 적는다)');
   const [n, guide, cue, phrase, kind, target, shape] = cells;
   cur.o.rows.push({no, n: Number(n), guide, cue, phrase, kind, target, shape});
  }
 });
 return t;
}

// ── 단계마다 대상 읽기 ── 틀리면 그 까닭(글)을 던진다(계획이 표 줄을 붙여 모은다)
const pathArg = s => { const q = quoted(s), p = (q[0] ?? s).trim(); if (!p || (!q.length && /\s/.test(p)) || q.length > 1) throw '경로 하나(app/ui · data/field_notes.md — 빈칸이 든 이름은 「」로)'; const parts = p.split('/').filter(Boolean); return {path: p, name: parts.at(-1), level: parts.length}; };
const one = (s, what) => { const q = quoted(s); if (q.length !== 1 || bare(s)) throw what + ' 하나를 「」로 감싼다'; return q[0]; };
const none = s => { if (s) throw '대상을 적지 않는다'; return {}; };
function 짚기대상(s) {
 const q = quoted(s), b = bare(s); let m;
 if (['탐색기 칸', '편집기 칸', 'Codex 칸', 'Codex 입력칸', '탐색기 머리', '탭'].includes(b) && !q.length) return {where: b};
 if (b === '탭' && q.length === 1) return {where: '탭', text: q[0]};
 if (b === '칸 탭' && q.length === 1) return {where: '칸 탭', text: q[0]};
 if ((m = /^편집기 줄 「([^」]+)」(?:~「([^」]+)」| (모두))?$/.exec(s))) return {where: '편집기 줄', text: m[1], to: m[2] ?? null, all: !!m[3]};   // 모두 = 그 글로 시작하는 이어진 줄 모두(맞는 답 표의 질문 1 줄 셋)
 if ((m = /^편집기 글 「([^」]+)」(?:~「([^」]+)」)?$/.exec(s))) return {where: '편집기 글', text: m[1], to: m[2] ?? null};   // 줄 안의 글(꺾인 줄도) — 보이지 않으면 굴려 들인다(단계조작 편집기글)
 if (b === '터미널' && q.length === 1) return {where: '터미널', text: q[0]};
 if (b === '글상자' && q.length === 1) return {where: '글상자', text: q[0]};
 if ((m = /^줄 번호 (\d+)$/.exec(s))) return {where: '줄 번호', n: Number(m[1])};
 if ((m = /^글상자 (\d+)$/.exec(s))) return {where: '글상자', n: Number(m[1])};
 if ((m = /^결과 행 「([^」]+)」(?: 「([^」]+)」)?(?: 칸 (\d+))?$/.exec(s))) return {where: '결과', spec: {row: m[1], ...(m[2] != null ? {other: m[2]} : {}), ...(m[3] != null ? {td: Number(m[3])} : {})}};   // 둘째 「」 = 첫 칸 말고 다른 칸 하나의 글(첫 칸이 같은 줄이 여럿일 때 — 문서 번호와 판). 결과찾기 길이라 화면 밖이면 굴려 들인다
 if ((m = /^그림 칸 (\S+)$/.exec(s))) return {where: '그림 칸', id: m[1]};
 if (b === 'Codex 단추' && q.length === 1) return {where: 'Codex 단추', label: q[0]};
 if (['Browser 입력칸', 'Browser 실행 단추', 'Browser 연결 단추', 'Browser 그림'].includes(b) && !q.length) return {where: 'Browser', spec: {kind: b.slice(8)}};
 if (b === 'Browser 결과' && q.length <= 1) return {where: 'Browser', spec: {kind: '결과', ...(q.length ? {has: q[0]} : {})}};
 if (b.startsWith('Codex 답')) return {where: 'Codex 답', find: 답대상(s)};
 if ((m = /^결과 머리(?: 「([^」]+)」)?$/.exec(s))) return {where: '결과', spec: {top: true, ...(m[1] != null ? {css: m[1]} : {})}};
 if ((m = /^결과 글 「([^」]+)」$/.exec(s))) return {where: '결과', spec: {leaf: m[1]}};
 if ((m = /^결과 요소 「([^」]+)」(?: 「([^」]+)」)?$/.exec(s))) return {where: '결과', spec: {css: m[1], ...(m[2] != null ? {has: m[2]} : {})}};
 if ((m = /^결과 (칸|카드) 「([^」]+)」(?: 행 「([^」]+)」(?: 칸 (\d+))?)?(?: 「([^」]+)」(?: 「([^」]+)」( 첫째)?)?)?$/.exec(s)))
  return {where: '결과', spec: {...(m[1] === '칸' ? {sec: m[2]} : {card: m[2]}), ...(m[3] != null ? {row: m[3]} : {}), ...(m[4] != null ? {td: Number(m[4])} : {}),
   ...(m[5] != null ? {css: m[5]} : {}), ...(m[6] != null ? {has: m[6]} : {}), ...(m[7] ? {nth: 0} : {})}};
 if (/^결과 (머리|칸|카드|글|요소)(?: |$)/.test(s)) throw '결과 머리 [「CSS」] · 결과 칸 | 카드 「제목」 [행 「첫 칸 글」 [칸 N]] [「CSS」 [「든 글」]] · 결과 글 「든 글」 · 결과 요소 「CSS」 [「든 글」]';
 if ((m = /^탐색기 (.+)$/.exec(s)) && !['칸', '머리'].includes(m[1])) return {where: '탐색기', ...pathArg(m[1])};
 throw '짚을 대상 꼴 — 탐색기 칸 · 편집기 칸 · Codex 칸 · Codex 입력칸 · 칸 탭 「이름」 · 탐색기 머리 · 탐색기 <경로> · 편집기 줄 「줄의 첫 글」[~「끝 줄의 첫 글」 | 모두] · 편집기 글 「든 글」[~「끝 글」] · 줄 번호 N · 탭 [「이름」] · 터미널 「든 글」 · 글상자 N | 「든 글」 · 그림 칸 <칸> · Codex 단추 「이름」 · Codex 답 「CSS」 「든 글」 [N번째 | 마지막] · 결과 행 「첫 칸 글」 [칸 N] · 결과 머리 [「CSS」] · 결과 칸 | 카드 「제목」 [행 「첫 칸 글」 [칸 N]] [「CSS」 [「든 글」]] · 결과 글 「든 글」 · 결과 요소 「CSS」 [「든 글」] · Browser 입력칸 | 실행 단추 | 연결 단추 | 그림 · Browser 결과 [「든 글」]';
}
// Codex 답 안의 요소: 「Codex 답 「CSS」 「든 글」 [N번째 | 마지막]」 → {css, has, nth(0부터 | 'last' | null)}
function 답대상(s) {
 const m = /^Codex 답 「([^」]+)」 「([^」]+)」(?: (\d+)번째| (마지막))?$/.exec(s.trim());
 if (!m) throw 'Codex 답 「CSS」 「든 글」 [N번째 | 마지막]';
 return {css: m[1], has: m[2], nth: m[3] ? Number(m[3]) - 1 : m[4] ? 'last' : null};
}
// 그림 단계의 대상: 「<그림> <칸 …>」 → {pen, ids}
const 그림대상 = (min, max) => s => { const w = s.split(/\s+/).filter(Boolean); if (w.length < 1 + min || w.length > 1 + max) throw '「<그림 이름>' + (max ? ' <칸>' + (max > 1 ? ' …' : '') : '') + '」' + (min ? '' : '(칸은 없어도 된다)'); return {pen: w[0], ids: w.slice(1)}; };
function 모양읽기(s, tg) {
 const o = {}; let shape = null, m;
 for (const w of 나눔(s)) {
  if (SHAPES[w]) { if (shape) throw '모양이 둘'; shape = SHAPES[w]; }
  else if (w === '흐리게') o.faint = true;
  else if (w === '이어서') o.keep = true;
  else if (w === '화살표 없이') o.point = false;
  else if (w === '화살표 접기칸') { if (tg.where !== '탐색기') throw '화살표 접기칸은 탐색기 대상에만'; o.arrow = 'twistie'; }
  else if (w === '화살표 줄머리') { if (tg.where !== '편집기 줄' || tg.to) throw '화살표 줄머리는 편집기 줄 하나에만'; o.arrow = 'gutter'; }
  else if ((m = /^조각 「([^」]+)」$/.exec(w))) { if (tg.where === '편집기 글') throw '편집기 글은 그 글 자체가 조각이라 조각을 더 적지 않는다'; o.phrase = m[1]; }
  else if (w === '맨 위로') { if (tg.where !== '결과') throw '맨 위로는 결과 화면 대상에만(그 대상을 화면 위쪽에 두어 그 아래 대상과 함께 보이게 — 「이어서」로 함께 짚을 짝이 멀 때)'; o.top = true; }
  else if (w === '굴리지 않고') { if (!['Codex 답', '결과'].includes(tg.where)) throw '굴리지 않고는 Codex 답 · 결과 화면 대상에만'; o.scroll = false; }
  else if ((m = /^자리 (0(?:\.\d+)?|1)$/.exec(w))) { if (tg.where !== 'Codex 답') throw '자리는 Codex 답 대상에만'; o.frac = Number(m[1]); }
  else throw '모르는 모양 낱말 「' + w + '」(띠 · 밑줄 · 테두리 · 동그라미 · 흐리게 · 이어서 · 화살표 없이 · 화살표 접기칸 · 화살표 줄머리 · 조각 「…」 · 굴리지 않고 · 맨 위로 · 자리 0~1)';
 }
 if (!shape) throw '모양(띠 · 밑줄 · 테두리 · 동그라미)이 없음';
 if (o.point === false && o.arrow) throw '화살표 없이와 화살표 자리를 함께 줄 수 없음';
 if (o.scroll === false && o.frac != null) throw '굴리지 않고와 자리를 함께 줄 수 없음';
 if (tg.where === 'Codex 답' && (o.phrase || o.faint)) throw 'Codex 답 대상에는 조각 · 흐리게를 주지 않는다(요소 상자를 짚는다)';
 if (tg.where === 'Browser' && (o.phrase || o.faint || o.scroll === false)) throw 'Browser 대상에는 조각 · 흐리게 · 굴리지 않고를 주지 않는다(대상 상자나 글자를 짚는다 — 든 글은 「Browser 결과 「든 글」」로 좁힌다)';
 return {shape, ...o};
}
// 단계 이름 → 대상 읽기. 실행은 아래 한단계 · 부탁 · 구간이 한다(이 표에 없는 단계는 멈춘다).
export const 단계 = {
 '짚기': 짚기대상,
 '결과 누르기': s => { const t = 짚기대상(s); if (t.where !== '결과') throw '결과 화면 대상(결과 머리 · 결과 칸 | 카드 「제목」 … · 결과 글 「든 글」 · 결과 요소 「CSS」 [「든 글」]) — 접힌 실행 기록 상자 · 단추를 누른다'; return t; },
 '짚기 지움': none,
 '글상자': s => { const m = /^(\S+)(?: (\d+))?$/.exec(s); if (!m) throw '「<글상자 이름> [앞 N줄]」'; return {note: m[1], n: m[2] == null ? null : Number(m[2])}; },
 '글상자 걷기': none,
 '새 터미널': s => { if (!s) return {}; if (s === '더하기 단추') return {plus: true}; throw '비우거나(위쪽 메뉴) 「더하기 단추」(터미널 칸 오른쪽 위 +)'; },
 '폴더 펴기': pathArg, '폴더 접기': pathArg, '파일 열기': pathArg,
 '탐색기 복사 붙여 넣기': pathArg,
 '이름 바꾸기': s => ({name: one(s, '새 이름(같은 구간에서 앞서 「탐색기 복사 붙여 넣기」로 붙인 행의 새 이름)')}),
 '저장': none,
 '줄 꺾기': none, '줄 꺾기 풀기': none,
 '편집기 고치기': s => { const q = quoted(s); if (q.length !== 3 || bare(s) || !q[0].includes(q[1])) throw '「그 줄에만 있는 글」 「그 글 안의 옛 낱말」 「새 낱말」(예 「"max_turns": 10」 「10」 「3」 — 옛 낱말을 두 번 눌러 골라 새로 친다)'; return {line: q[0], old: q[1], neu: q[2]}; },
 '편집기 글 바꾸기': s => { const q = quoted(s); if (q.length !== 3 || bare(s) || !q[0].includes(q[1])) throw '「그 줄에만 있는 글」 「그 글 안의 옛 글」 「새 글」(옛 글의 처음과 끝을 끌어 골라 새로 친다 — 낱말이 여럿이어도 된다)'; return {line: q[0], old: q[1], neu: q[2]}; },
 '편집기 되돌리기': s => { if (s === '모두') return {n: null}; const m = /^(\d+)번$/.exec(s); if (!m) throw '「N번」(앞 편집기에서 Ctrl+Z를 누를 횟수) 또는 「모두」(더 되돌릴 것이 없을 때까지 — 이번에 연 뒤 고친 것이 다 돌아온다)'; return {n: Number(m[1])}; },
 '터미널 고르기': s => { if (!/^[1-9]$/.test(s)) throw '몇째 터미널인지 숫자 하나(터미널이 둘 이상일 때 오른쪽 목록의 차례)'; return {n: Number(s)}; },
 '터미널 닫기': none,
 '명령 되부르기': s => { const q = quoted(s); if (!q.length || q.length % 2 || bare(s)) throw '「옛 글」 「새 글」 …(위 화살표로 불러온 명령에서 바꿀 것 — 옛 글이 (끝)이면 맨 뒤에 붙인다)'; return {pairs: q.flatMap((x, i) => i % 2 ? [] : [[x, q[i + 1]]])}; },
 '탭 닫기': s => { if (!s) throw '탭 이름'; return {name: quoted(s)[0] ?? s}; },
 '탭 누르기': s => { if (!s) throw '탭 이름'; return {name: quoted(s)[0] ?? s}; },
 '줄로 가기': s => { const t = /^「([^」]+)」\s+(\S+)$/.exec(s); if (t) return {text: t[1], path: t[2]}; const m = /^(\d+)(?:~(\d+))?$/.exec(s); if (!m) throw '「N」 또는 「N~M」(파일의 줄 번호), 또는 「줄의 첫 글」 <랩 폴더 기준 경로>'; return {n: Number(m[1]), m: Number(m[2] ?? m[1])}; },
 '편집기 찾기': s => { const m = /^(「[^」]*」) (\d+)개$/.exec(s); return {text: one(m ? m[1] : s, '찾을 값(그 파일에서 한 줄만 걸리는 글 — Codex가 짚은 설비 코드 · 태그 같은 값, 여럿이 걸리면 뒤에 N개)'), n: m ? Number(m[2]) : 1}; },
 '줄 번호로 가기': s => { if (!/^\d+$/.test(s)) throw '줄 번호 하나(그 파일의 줄 — Ctrl+G 칸에 넣는다)'; return {n: Number(s)}; },
 '찾기 칸 열기': none,
 '찾기 칸에 넣기': s => ({text: one(s, '찾기 칸에 이어 넣을 글 조각')}),
 '맨 위로': s => ({first: one(s, '그 파일 첫 줄의 앞 글')}),
 '명령': s => ({text: one(s, '칠 명령')}),
 '대화': s => ({text: one(s, '「나 >」에 칠 말'), chat: '나 >'}),
 '대화 답': s => { const m = /^(\S+\.json) (\S+)$/.exec(s); return m ? {file: m[1], how: m[2], chat: '답 >'} : {text: one(s, '「답 >」에 칠 답(또는 <답 표.json> <꼴>)'), chat: '답 >'}; },
 '엔터': none,
 '실행 기다림': s => ({text: one(s, '실행이 끝나면 터미널에 뜨는 글')}),
 '터미널 굴리기': s => { const top = s.endsWith(' 위쪽까지'); return {text: one(top ? s.slice(0, -5) : s, '보일 때까지 굴릴 터미널 줄의 글(이미 보여도 칸 맨 위쪽에 세우려면 뒤에 「 위쪽까지」)'), top}; },
 '터미널 맨 아래로': s => { if (!s) return {}; if (s === '도는 중') return {running: true}; throw '비우거나(빈 프롬프트가 설 때까지) 「도는 중」(명령이 아직 도는 터미널 — 더 내려가지 않을 때까지)'; },
 'F5': s => ({title: one(s, '결과 화면 제목의 앞머리')}),
 '부탁': s => { const m = /^(\S+) (?:「([^」]+)」|\(끝\))$/.exec(s); if (!m) throw '「<부탁 번호> 「조각 끝 글」」 또는 「<부탁 번호> (끝)」'; return {ask: m[1], upto: m[2] ?? null}; },
 '답 기다림': s => ({lines: s ? s.split(/\s+/) : []}),
 '터미널 기다림': s => { const text = quoted(s); if (text.length !== 1 || !s.trim().startsWith('「')) throw '「뜰 글」 [기다림 말 큐 …] [N초]'; const w = bare(s).split(/\s+/).filter(Boolean), sec = w.filter(x => /^\d+초$/.test(x)); if (sec.length > 1) throw '최대 시간(N초)이 둘'; return {text: text[0], lines: w.filter(x => !/^\d+초$/.test(x)), timeout: sec.length ? Number(sec[0].slice(0, -1)) * 1000 : 420000}; },
 '대화 기다림': s => { const [who, ...w] = s.trim().split(/\s+/), sec = w.filter(x => /^\d+초$/.test(x)); if (!['나', '답', '읽음'].includes(who)) throw '나 | 답 | 읽음 [기다림 말 큐 …] [N초]'; if (sec.length > 1) throw '최대 시간(N초)이 둘'; const chat = who === '읽음' ? 채점읽음 : who + ' >'; return {text: chat, chat, lines: w.filter(x => !/^\d+초$/.test(x)), timeout: sec.length ? Number(sec[0].slice(0, -1)) * 1000 : 420000}; },
 '새 대화': none,
 'Codex 입력칸 누르기': none,
 'Codex 답 링크 누르기': s => { const q = quoted(s), w = bare(s).trim(); if (q.length !== 1 || !s.trim().startsWith('「')) throw '「링크에 든 글」 <열릴 파일의 랩 폴더 기준 경로>'; const m = /^(.*?)(?::(\d+))?$/.exec(w); return {text: q[0], ...pathArg(m[1]), line: m[2] ? Number(m[2]) : null}; },   // :줄 = 시험 답의 링크가 가리킨 줄 — 리허설이 그 줄로 연다
 '그림 그리기': 그림대상(1, 99), '그림 띄우기': 그림대상(0, 99), '그림 고리': 그림대상(1, 1), '그림 덧긋기': 그림대상(1, 1), '그림 지우기': 그림대상(1, 99), '그림 걷기': 그림대상(0, 0),
 '옆 굴리기': s => { const w = 나눔(s); if (w.length !== 2 || !w[1].startsWith('표 ')) throw '「Codex 답 「CSS」 「든 글」 · 표 Codex 답 「CSS」 「든 글」」(들일 칸 · 굴릴 표)'; return {find: 답대상(w[0]), over: 답대상(w[1].slice(2))}; },
 '옆 되돌리기': s => { if (!s.startsWith('표 ')) throw '「표 Codex 답 「CSS」 「든 글」」(굴린 표)'; return {over: 답대상(s.slice(2))}; },
 '쉼': s => { if (!/^\d+$/.test(s)) throw 'ms 숫자'; return {ms: Number(s)}; },
 '말': none,
 '구간 끝': none,
 'Browser 연결': none,
 'Browser 넣기': s => { let m; if ((m = /^(\d{2}-\d+)$/.exec(s))) return {guide: m[1]}; if ((m = /^파일 (\S+) 「([^」]+)」$/.exec(s))) return {file: m[1], mark: m[2]}; if (s.startsWith('「')) return {text: one(s, '넣을 쿼리')}; throw '「<가이드 절>-<그 절 몇째 Browser 글>」(03-1) · 「파일 <랩 폴더 기준 경로> 「표지 줄」」(그 줄 다음부터 빈 줄 · 다음 // 줄 앞까지) · 「「쿼리」」'; },
 'Browser 되부르기': none,
 'Browser 고치기': s => { const q = quoted(s); if (q.length !== 2 || bare(s)) throw '「옛 글」 「새 글」(입력칸 글 안에 한 번만 있는 글을 끌어 골라 새 글로 친다)'; return {old: q[0], neu: q[1]}; },
 'Browser 실행': none,
};
// 펜 그림 단계와 그 메서드(draw.mjs pen — 고리 · 덧긋기는 모양 칸 「이어서」로 앞 표시를 둔다)
const 그림일 = {'그림 그리기': 'draw', '그림 띄우기': 'show', '그림 고리': 'ring', '그림 덧긋기': 'trace', '그림 지우기': 'erase', '그림 걷기': 'hide'};

// 큐 파일: 표 머리 「큐 파일」 또는 LABS[랩].cues. 큐 파일은 대본을 쓴 뒤 큐만들기.py가 만든다 — 새 편을 대본 전에 찍을 때(표의 큐 칸이 모두 빔)는 아직 없으므로
// 빈 큐 목록으로 계획한다(자리 큐는 표가 만든다 — 촬영준비 길 6 「큐 파일이 없어도 돈다」). 큐 칸이 하나라도 차 있는데 파일이 없으면 멈춘다.
export const 대본전표 = t => [...t.segs.values()].every(s => s.rows.every(r => !r.cue));
function 큐파일(t) {
 const lab = t.meta['랩']?.v, l = LABS[lab];
 if (!l) throw new 표오류(at(t, t.meta['랩']?.no ?? 1) + ': 랩 「' + (lab ?? '') + '」이 segs/lab-common.mjs LABS에 없음 — 표 머리에 「- 랩: <접두>」');
 const f = path.resolve(CUEDIR, t.meta['큐 파일']?.v ?? l.cues).replace(/\\/g, '/');
 if (!fs.existsSync(f)) {
  if (대본전표(t)) return {lab, l, file: f, cues: [], none: true};
  throw new 표오류(at(t, t.meta['큐 파일']?.no ?? 1) + ': 큐 파일이 없음 — ' + f + ' (표의 큐 칸이 차 있다 — 대본에서 큐만들기.py로 만든다)');
 }
 return {lab, l, file: f, cues: JSON.parse(fs.readFileSync(f, 'utf8')).cues};
}
// 부탁 글 {번호: 글} — 표 머리 「- 부탁 글:」(표 파일 기준 경로)이 가리키는 대본(.md 「### 부탁 글」의 ① …) 또는 학생 가이드(.html — 번호 <절>-<그 절 몇째 Codex 글>,
// 가이드읽기)의 글에 표의 「### 즉석 부탁」(즉N) 글을 더한다. 녹화 · 검사와 부탁시험.mjs가 같은 글을 읽는다. 둘 다 없으면 null
export function 부탁글(t) {
 const m = t.meta['부탁 글'];
 let out = null;
 if (m) {
  const f = path.resolve(path.dirname(t.file), m.v).replace(/\\/g, '/');
  if (!fs.existsSync(f)) throw new 표오류(at(t, m.no) + ': 부탁 글 파일이 없음 — ' + f);
  out = f.endsWith('.html') ? Object.fromEntries(가이드읽기(fs.readFileSync(f, 'utf8')).flatMap(s => s.blocks.filter(b => b.kind === '부탁').map(b => [b.key, b.text]))) : asksIn(f);
 }
 for (const [k, {v}] of Object.entries(t.adhoc ?? {})) (out ??= {})[k] = v;   // 즉N은 가이드 · 대본 번호와 꼴이 달라 겹치지 않는다
 return out;
}
// Browser 글 {번호: 글} — 표 머리 「- 부탁 글:」이 가리키는 학생 가이드(.html)의 「Neo4j Browser 입력 칸」 묶음(번호 <절>-<그 절 몇째 Browser 글>, 가이드읽기)
export function 브라우저글(t) {
 const m = t.meta['부탁 글'];
 if (!m) throw new 표오류(path.basename(t.file) + ': Browser 넣기 <번호>가 있는데 표 머리에 「- 부탁 글: <가이드.html>」이 없음');
 const f = path.resolve(path.dirname(t.file), m.v).replace(/\\/g, '/');
 if (!f.endsWith('.html') || !fs.existsSync(f)) throw new 표오류(at(t, m.no) + ': Browser 글은 학생 가이드(.html)에서 읽는다 — ' + f);
 return Object.fromEntries(가이드읽기(fs.readFileSync(f, 'utf8')).flatMap(s => s.blocks.filter(b => b.kind === 'Browser').map(b => [b.key, b.text])));
}
// 랩 파일(Codex가 적은 questions.cypher 등)에서 표지 줄(「// 질문 1」) 다음부터 빈 줄 · 다음 「//」 줄 앞까지를 한 덩이 쿼리로 읽는다(녹화 때 — 그 파일은 Codex가 녹화 중에 쓴다)
export function 파일쿼리(labDir, file, mark) {
 const f = labDir + '/' + file;
 if (!fs.existsSync(f)) throw Error('Browser 넣기 — 랩 파일이 없음: ' + f + ' (촬영도구/단계실행.mjs)');
 const ls = fs.readFileSync(f, 'utf8').replace(/^﻿/, '').split(/\r?\n/), i = ls.findIndex(l => l.trim() === mark);
 if (i < 0 || ls.findIndex((l, k) => k > i && l.trim() === mark) > 0) throw Error('Browser 넣기 — 「' + mark + '」 줄이 ' + file + '에 ' + (i < 0 ? '없음' : '여러 번') + ' (촬영도구/단계실행.mjs)');
 const out = [];
 for (let k = i + 1; k < ls.length; k++) { const l = ls[k]; if (!l.trim()) { if (out.length) break; continue; } if (l.trim().startsWith('//')) { if (out.length) break; continue; } out.push(l); }
 if (!out.length) throw Error('Browser 넣기 — 「' + mark + '」 아래에 쿼리가 없음: ' + file + ' (촬영도구/단계실행.mjs)');
 return out.join('\n').trim();
}
// 산 음성의 길이와 말시각(segs/lab-common.mjs 말시각읽기 — 같은 글 · 같은 음성일 때만). 음성이 없으면 null(글자 수로 어림한다 — 구간검사.mjs와 같은 셈)
const 음성 = (id, text) => 말시각읽기(WORK, AUDIO, id, text);

// ── 검사: 표 → 계획(실행 · 묶기 · 검사 명령이 쓴다). 틀린 것은 모두 모아 표오류 하나로 ──
function 되부른명령(was, pairs) {   // 앞 명령에 바꿀 것을 차례로 넣은 명령
 let cmd = was;
 for (const [old, neu] of pairs) {
  if (old === '(끝)') { cmd += neu; continue; }
  const at = cmd.indexOf(old); if (at < 0 || cmd.indexOf(old, at + 1) >= 0) throw '「' + old + '」이 앞 명령에 하나가 아님 — ' + cmd;
  cmd = cmd.slice(0, at) + neu + cmd.slice(at + old.length);
 }
 return cmd;
}
export function 계획(t, name) {
 const s = t.segs.get(name);
 if (!s) throw new 표오류(path.basename(t.file) + ': 구간 「' + name + '」이 없음 — 있는 구간: ' + [...t.segs.keys()].join(' · '));
 const errs = [], bad = (r, why) => errs.push(at(t, r.no ?? r) + ': ' + why), stop = () => { if (errs.length) throw new 표오류(errs.join('\n')); };
 if (!s.head) bad(s.line, '구간 ' + name + '에 단계 표가 없음');
 if (!/^[a-z]+\d*-\d{2}/.test(name)) bad(s.line, '구간 이름은 <접두>-<두 자리>[글자](wv-03 · wo-04d) — 큐 파일의 segment(<구간>.mjs)와 자리 큐 · 구간 경계 쉼이 이 이름을 쓴다');
 const Q = 큐파일(t), TEXT = Object.fromEntries(Q.cues.map(q => [q.id, q.text]));
 const db = 랩DB(t);   // null = 랩 DB를 쓰지 않음 · [할 일 …] = 랩 DB를 단계마다 쌓는 python run.py 할 일(차례대로)
 if (s.meta['랩 DB 끝'] && !db) bad(s.meta['랩 DB 끝'].no, '표 머리가 「- 랩 DB: 없음」인데 구간에 「- 랩 DB 끝」이 있음');
 else if (s.meta['랩 DB 끝'] && s.meta['랩 DB 끝'].v !== '없음' && !db.includes(s.meta['랩 DB 끝'].v)) bad(s.meta['랩 DB 끝'].no, '랩 DB 끝 「' + s.meta['랩 DB 끝'].v + '」이 표 머리의 단계(없음 · ' + db.join(' · ') + ')에 없음');
 // 줄마다 단계 · 대상 · 모양
 s.rows.forEach((r, i) => {
  if (r.n !== i + 1) bad(r, '# 칸이 ' + (i + 1) + '이어야 함(1부터 차례대로)');
  if (!r.kind) return bad(r, '단계 칸이 빔');
  const p = 단계[r.kind];
  if (!p) return bad(r, '모르는 단계 「' + r.kind + '」 — 아는 단계: ' + Object.keys(단계).join(' · '));
  try { r.arg = p(r.target); } catch (e) { if (e instanceof Error) throw e; return bad(r, r.kind + ' 대상 「' + r.target + '」 — ' + e); }
  if (r.kind === '짚기') { if (!r.shape) bad(r, '짚기에 모양이 없음'); else try { r.how = 모양읽기(r.shape, r.arg); } catch (e) { if (e instanceof Error) throw e; bad(r, '모양 「' + r.shape + '」 — ' + e); } }
  else if (['그림 고리', '그림 덧긋기'].includes(r.kind) && r.shape) { if (r.shape === '이어서') r.keep = true; else bad(r, r.kind + '의 모양 칸은 「이어서」(앞 고리 · 덧긋기를 둔다)만'); }
  else if (r.shape) bad(r, '모양은 짚기에만 적는다(그림 고리 · 덧긋기는 「이어서」만)');
  const d = r.kind === '글상자' ? t.notes[r.arg.note] : null;
  if (r.kind === '글상자' && !d) bad(r, '글상자 「' + r.arg.note + '」 정의가 표에 없음(「### 글상자 ' + r.arg.note + '」)');
  else if (d && !d.ref && r.arg.n != null && (r.arg.n < 1 || r.arg.n > d.lines.length)) bad(r, '글상자 ' + r.arg.note + '는 ' + d.lines.length + '줄');
  if (그림일[r.kind] && !t.pens[r.arg.pen]) bad(r, '그림 「' + r.arg.pen + '」 정의가 표에 없음(「### 그림 ' + r.arg.pen + '」)');
  if (OUT.includes(r.kind) && (r.cue || r.phrase)) bad(r, r.kind + '은 큐 밖에서 돈다 — 큐 · 구절 칸을 비우고' + (r.kind === '구간 끝' ? '' : ', 기다림 말 큐는 대상에 적는다'));
  if (r.kind === '구간 끝' && i !== s.rows.length - 1) bad(r, '구간 끝은 마지막 줄');
  if (r.kind === '부탁' && SPECIAL.includes(r.phrase)) bad(r, '부탁 조각 줄은 저마다 구절을 받는다(〃 · ' + END + ' · ' + BEFORE + ' 아님)');
 });
 // 「맨 위로」는 뒤따르는 「이어서」 결과 화면 대상까지 한 무리로 잰다 — 결과 표의 줄 차례(레이블 가나다)와 말의 차례가 달라,
 // 첫 대상만 화면 위에 두면 그보다 위에 있는 무리 대상이 화면 밖으로 나갔다(4회차 넣기 리허설 ib-08b).
 s.rows.forEach((r, i) => {
  if (r.kind !== '짚기' || !r.how?.top || r.arg?.where !== '결과') return;
  const group = [];
  for (let j = i + 1; j < s.rows.length; j++) {
   const x = s.rows[j];
   if (x.kind !== '짚기' || x.arg?.where !== '결과' || !x.how?.keep) break;
   group.push({...x.arg.spec, ...(x.how.phrase ? {phrase: x.how.phrase} : {})});
  }
  r.how.group = group;
 });
 // 명령 되부르기가 불러올 명령은 표에 적힌 바로 앞 명령이다 — 화면에서 읽으면, 두 줄로 꺾인 명령은 줄 끝의 빈칸이 화면에 남지 않아 지울 글자 수가 어긋난다(8회차 5편 「오늘 제일 먼저 간다」).
 //   바꿀 글이 그 명령에 하나인지는 여기(검사)서 보고, 녹화 때는 불러온 줄이 이 명령인지만 본다
 let 앞명령 = null;
 for (const x of t.segs.values()) {
  if (Number(x.meta['페이지']?.v ?? 0) === 0) for (const q of x.rows) {
   if (!['명령', '명령 되부르기'].includes(q.kind)) continue;
   try {
    const arg = 단계[q.kind](q.target), was = 앞명령;
    if (q.kind === '명령') 앞명령 = arg.text;
    else if (was == null) throw '불러올 앞 명령이 표에 없음';
    else { 앞명령 = 되부른명령(was, arg.pairs); if (x === s && q.arg) Object.assign(q.arg, {was, cmd: 앞명령}); }
   } catch (e) { if (e instanceof Error) throw e; if (x === s && q.kind === '명령 되부르기') bad(q, '명령 되부르기 — ' + e); }
  }
  if (x === s) break;
 }
 // 터미널을 위로 굴린 동안에는 명령을 치지 않고, 구간 끝 앞에 맨 아래로 돌려놓는다(다음 명령은 프롬프트 줄을 눌러 치고, 구간 끝 화면은 늘 맨 아래다)
 let up = null;
 for (const r of s.rows) {
  if (r.kind === '터미널 굴리기') up = r;
  else if (r.kind === '터미널 맨 아래로') { if (!up) bad(r, '터미널 맨 아래로 앞에 터미널 굴리기가 없음'); up = null; }
  else if (up && ['명령', '명령 되부르기', '대화', '대화 답', '엔터', '새 터미널', '터미널 고르기', '터미널 닫기', '구간 끝'].includes(r.kind)) { bad(r, r.kind + ' 앞에 「터미널 맨 아래로」가 없음 — ' + up.n + '번 줄에서 터미널을 위로 굴렸다'); up = null; }
 }
 // 대화(나 > · 답 >)는 대화 기다림으로 빈 줄이 선 것을 본 뒤 치고, 연 구간에서 끝낸다(실행 기다림이 셸 프롬프트를 본다) — 열린 대화는 되살리기가 다시 열 수 없다.
 // 구간 머리 「- 대화:」가 있으면 그 대화를 열어 둔 채 나눈다 — 앞뒤 첫 페이지 구간의 머리가 서로 맞아야 한다
 const 대화머리 = 나눔(s.meta['대화']?.v ?? ''), 이음 = 대화머리.includes('이어서'), 열어둠 = 대화머리.includes('열어 둠');
 if (s.meta['대화']) {
  const no = s.meta['대화'].no, 첫 = [...t.segs.values()].filter(x => Number(x.meta['페이지']?.v ?? 0) === 0), i = 첫.indexOf(s), 옆 = (k, w) => 나눔(첫[k]?.meta['대화']?.v ?? '').includes(w);
  if (!대화머리.length || 대화머리.some(x => !['이어서', '열어 둠'].includes(x))) bad(no, '대화 꼴 — 열어 둠 | 이어서 | 이어서 · 열어 둠');
  if (i < 0) bad(no, '「- 대화:」는 첫 페이지(웹 VS Code) 구간에만 적는다');
  if (이음 && !옆(i - 1, '열어 둠')) bad(no, '「- 대화: 이어서」인데 앞 첫 페이지 구간 ' + (첫[i - 1]?.name ?? '없음') + '이 「열어 둠」이 아님');
  if (열어둠 && !옆(i + 1, '이어서')) bad(no, '「- 대화: 열어 둠」인데 다음 첫 페이지 구간 ' + (첫[i + 1]?.name ?? '없음') + '이 「이어서」가 아님');
 }
 let chat = 이음 ? {arg: {chat: '나 >'}} : null, typed = null;
 for (const r of s.rows) {
  if (r.kind === '대화 기다림') { chat = r; typed = null; }
  else if (r.kind === '대화' || r.kind === '대화 답') { if (!chat || chat.arg.chat !== r.arg.chat || typed) bad(r, r.kind + ' 앞에 「대화 기다림 ' + r.arg.chat[0] + '」이 없음'); typed = r;
   if (r.arg.file) { const f = path.join(path.dirname(t.file), r.arg.file); let v = null; try { v = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { bad(r, '답 표를 읽을 수 없음: ' + f + ' — ' + e.message); } for (const [k, x] of Object.entries(v ?? {})) if (!x[r.arg.how]) bad(r, '답 표 ' + r.arg.file + '의 「' + k + '」에 「' + r.arg.how + '」 답이 없음'); }
  }
  else if (r.kind === '실행 기다림') chat = null;
  else if (r.kind === '명령' && chat) bad(r, '대화가 열린 채 명령을 침 — 빈 엔터와 실행 기다림으로 대화를 끝낸 뒤 친다');
  else if (r.kind === '구간 끝' && 열어둠 && (chat?.arg.chat !== '나 >' || typed)) bad(r, '「- 대화: 열어 둠」인데 맨 끝이 「대화 기다림 나」로 선 자리가 아님');
  else if (r.kind === '구간 끝' && chat && !열어둠) bad(r, '대화가 열린 채 구간이 끝남 — 빈 엔터와 실행 기다림으로 끝낸다');
 }
 // 찾기 칸은 열었으면 편집기 찾기로 닫는다 — 열고 닫는 사이에는 글 조각만 넣고, 이은 조각은 찾을 값의 앞머리다
 let find = null;
 for (const r of s.rows) {
  if (r.kind === '찾기 칸 열기') { if (find) bad(r, '찾기 칸이 이미 열려 있음(' + find.r.n + '번 줄)'); find = {r, t: ''}; }
  else if (r.kind === '찾기 칸에 넣기') { if (!find) bad(r, '찾기 칸에 넣기 앞에 「찾기 칸 열기」가 없음'); else if (r.arg) find.t += r.arg.text; }
  else if (r.kind === '편집기 찾기') { if (find && r.arg && !r.arg.text.startsWith(find.t)) bad(r, '찾기 칸에 넣은 「' + find.t + '」이 찾을 값 「' + r.arg.text + '」의 앞머리가 아님'); find = null; }
  else if (find && !['말', '쉼'].includes(r.kind)) { bad(r, r.kind + ' 앞에 「편집기 찾기」가 없음 — ' + find.r.n + '번 줄에서 찾기 칸을 열었다'); find = null; }
 }
 stop();
 // 큐 · 구절이 다 찼나(대본 뒤) · 다 비었나(대본 전)
 const ops = s.rows.filter(r => !OUT.includes(r.kind));
 const mode = ops.every(r => (!r.cue || r.cue === SAME) && (!r.phrase || SPECIAL.includes(r.phrase))) && !ops.some(r => r.kind === '말') ? '대본 전' : '대본 뒤';
 if (mode === '대본 뒤') for (const r of ops) {
  if (!r.cue) bad(r, '큐 칸이 빔 — 대본 뒤 표는 줄마다 큐(같은 큐면 〃)를 적는다(대본 전에 찍을 표는 이 구간의 큐 · 구절을 모두 비운다)');
  else if (r.kind !== '말' && !r.phrase) bad(r, '구절 칸이 빔 — 그 조작을 하는 말 속 구절(앞 줄과 같은 자리면 〃, 말이 끝난 뒤면 ' + END + ', 말 앞이면 ' + BEFORE + ')');
  else if (r.kind === '말' && r.phrase) bad(r, '말만 하는 큐에는 구절을 적지 않는다');
 }
 for (const r of s.rows.filter(r => r.kind.endsWith('기다림') && OUT.includes(r.kind))) if (mode === '대본 전' && r.arg.lines.length) bad(r, '대본 전 표의 ' + r.kind + '에는 기다림 말 큐를 적지 않는다(대본을 쓴 뒤 적고 묶는다)');
 stop();
 // 무리: 말 덩이(ctx.say 한 번) · 기다림 · 말만. 대본 뒤 = 큐마다, 대본 전 = 줄(+ 〃 · (말 끝) 줄 · 같은 부탁의 조각 줄)마다 자리 큐. (말 앞) 줄은 다음 덩이의 말 앞에 한다.
 const groups = []; let g = null, prevCue = null, before = [];
 for (const r of s.rows) {
  if (OUT.includes(r.kind)) { if (before.length) bad(before[0], BEFORE + ' 줄 뒤에 말 덩이가 없음'); groups.push(r.kind === '구간 끝' ? {kind: 'end', rows: [r]} : {kind: 'wait', rows: [r], lines: r.arg.lines, term: r.kind === '답 기다림' ? null : r.arg}); g = null; continue; }
  const cue = mode === '대본 뒤' ? (r.cue === SAME ? prevCue : r.cue) : null;
  if (mode === '대본 뒤' && !cue) { bad(r, '첫 줄의 큐가 〃'); continue; }
  if (r.phrase === BEFORE) { before.push(r); continue; }
  if (r.kind === '말') { if (before.length) bad(before[0], BEFORE + ' 줄 뒤가 말만 하는 큐'); groups.push({kind: 'talk', cue, rows: [r]}); g = null; prevCue = cue; continue; }
  const open = g ? g.rows.filter(x => x.kind === '부탁').at(-1) : null, 열림 = open?.arg.upto != null ? open.arg.ask : null;   // 이 덩이에서 쓰다 만 부탁(조각까지 쓰고 (끝) 전)
  const join = mode === '대본 뒤' ? g?.cue === cue : r.phrase === SAME || r.phrase === END || (열림 != null && (r.kind !== '부탁' || r.arg.ask === 열림));
  if (join && g && !before.length) { g.rows.push(r); prevCue = cue; continue; }
  if (join && !g) { bad(r, '앞에 이을 말 덩이가 없는데 ' + (r.phrase || '같은 큐')); continue; }
  if (r.phrase === SAME || r.phrase === END) bad(r, (cue ? '큐 ' + cue + '의 ' : '') + '첫 줄 구절이 ' + r.phrase + ' — 첫 줄은 그 조작을 하는 구절');
  for (const b of before) if (mode === '대본 뒤' && (b.cue === SAME ? prevCue : b.cue) !== cue) bad(b, BEFORE + ' 줄의 큐는 그 뒤 덩이의 큐(' + cue + ')');
  g = {kind: 'say', cue: cue ?? name + '-s' + r.n, rows: [r], before, placeholder: mode === '대본 전'}; groups.push(g); before = []; prevCue = cue;
 }
 if (before.length) bad(before[0], BEFORE + ' 줄 뒤에 말 덩이가 없음');
 stop();
 // 덩이마다: 큐 글 · at · 조작 차례(부탁은 같은 번호의 이어진 줄 묶음) · 구절 차례 · 부탁 조각
 const asks = s.rows.some(r => r.kind === '부탁') ? 부탁글(t) : null, 빠르기 = Number(s.meta['쓰는 빠르기']?.v ?? 1);
 if (!(빠르기 >= 1 && 빠르기 <= 2)) bad(s.meta['쓰는 빠르기'].no, '쓰는 빠르기는 1 ~ 2 사이의 배(1.3처럼)');
 let aiRequests = 0;
 const mk = r => '⟦' + r.n + '⟧';
 for (const g of groups.filter(g => g.kind === 'say')) {
  g.parts = [];
  for (let i = 0; i < g.rows.length; i++) {
   const r = g.rows[i];
   if (r.kind !== '부탁') { g.parts.push({kind: 'op', row: r}); continue; }
   // 쓰면서 말하는 부탁 하나 = 같은 번호의 조각 줄들과 (끝) 줄, 그리고 조각 사이에 낀 다른 줄(쓰는 사이 조작 — askAlong의 [구절, '', 조작]: 쓰다가 파일을 열어 짚는 장면).
   // 사이 조작 줄 다음 조각 앞에는 「Codex 입력칸 누르기」를 둔다(파일을 열면 초점이 편집기로 가고, 입력칸을 다시 눌러 글 끝에서 잇는다).
   const p = {kind: 'ask', ask: r.arg.ask, rows: []};
   for (; i < g.rows.length; i++) { const x = g.rows[i]; if (x.kind === '부탁' && x.arg.ask !== r.arg.ask) break; p.rows.push(x); if (x.kind === '부탁' && x.arg.upto == null) break; }
   if (i >= g.rows.length || g.rows[i].kind !== '부탁' || g.rows[i].arg.ask !== r.arg.ask || g.rows[i].arg.upto != null) i--;
   const pieces = p.rows.filter(x => x.kind === '부탁');
   if (pieces.at(-1).arg.upto != null) bad(pieces.at(-1), '부탁 ' + r.arg.ask + '의 마지막 조각 줄이 「' + r.arg.ask + ' (끝)」이 아님 — 한 부탁은 한 큐 안에서 (끝)으로 닫는다');
   p.rows.forEach((x, k) => { if (x.kind === '부탁' && k && p.rows[k - 1].kind !== '부탁' && p.rows[k - 1].kind !== 'Codex 입력칸 누르기') bad(x, '쓰는 사이 조작(' + p.rows[k - 1].kind + ') 뒤 다음 조각 앞에 「Codex 입력칸 누르기」가 없음 — 초점이 입력칸 밖이라 글을 넣지 못한다'); });
   if (p.rows.some(x => x.kind !== '부탁' && OUT.includes(x.kind))) bad(p.rows[0], '부탁 ' + r.arg.ask + '을 쓰는 사이에 큐 밖 단계(기다림 · 구간 끝)가 있음');
   g.parts.push(p); aiRequests++;
   if (!asks) bad(r, '부탁 줄이 있는데 표 머리에 「- 부탁 글: <대본.md | 가이드.html>」도 표의 「### 즉석 부탁」도 없음');
   else if (!asks[r.arg.ask]) bad(r, '부탁 글 「' + r.arg.ask + '」이 없음 — 있는 번호: ' + Object.keys(asks).join(' '));
   else p.text = asks[r.arg.ask];
  }
  if (g.placeholder) {   // 자리 큐 글: 덩이의 새 자리마다 ⟦번호⟧. 부탁 조각 사이는 그 조각을 쓰는 만큼 띄워 리허설의 「글이 말 안에 드는가」를 지나게 한다(진짜 판정은 묶은 뒤 맞추기가 한다)
   const fill = n => ' ' + '·'.repeat(Math.ceil(n * TYPE_MS / SAY_MS) + 30);
   let text = '';
   for (const p of g.parts) {
    if (p.kind === 'op') { if (p.row === g.rows[0] || !SPECIAL.includes(p.row.phrase)) { text += (text ? ' ' : '') + mk(p.row); p.row.ph = mk(p.row); } continue; }
    p.rows.forEach(x => { text += (text ? ' ' : '') + mk(x); x.ph = mk(x); if (x.arg.upto) text += fill(x.arg.upto.length + 40); });
    text += fill((p.text ?? '').length + 40);
   }
   g.text = text; g.at = mk(g.rows[0]);
  } else {
   g.text = TEXT[g.cue];
   if (g.text == null) { bad(g.rows[0], '큐 ' + g.cue + '가 큐 파일(' + path.basename(Q.file) + ')에 없음'); continue; }
   g.at = g.rows[0].phrase;
   for (const r of g.rows) if (!SPECIAL.includes(r.phrase)) r.ph = r.phrase;
  }
  // 구절 차례(labUi ctx.say: 첫 구절의 머리부터 · atPhrase: 앞 구절 끝부터 — 리허설 · 녹화와 같은 셈)
  let from = g.text.indexOf(g.at);
  if (from < 0) { bad(g.rows[0], '첫 구절 「' + g.at + '」이 큐 ' + g.cue + ' 글에 없음'); continue; }
  for (const p of g.parts) for (const r of p.kind === 'op' ? [p.row] : p.rows) {
   if ((r === g.rows[0] && p.kind === 'op') || SPECIAL.includes(r.phrase)) continue;
   const i = g.text.indexOf(r.ph, from);
   if (i < 0) { bad(r, '구절 「' + r.ph + '」이 큐 ' + g.cue + ' 글에 ' + (g.text.includes(r.ph) ? '앞 구절보다 앞에 있음' : '없음')); break; }
   from = i + r.ph.length;
  }
  for (const p of g.parts.filter(p => p.kind === 'ask' && p.text)) {
   if (/[\r\n]/.test(p.text)) bad(p.rows[0], '부탁 ' + p.ask + ' 글에 줄바꿈 — Codex 입력칸이 Enter로 읽어 보낸다');
   let lastPh = null;
   const 짝 = p.rows.map(x => { const ph = x.ph ?? lastPh; lastPh = ph; return x.kind !== '부탁' ? {at: ph, do: Object.assign(() => { throw Error('쓰는 사이 조작 자리표 — 부탁()이 바꿔 넣는다'); }, {row: x})} : x.arg.upto == null ? [ph] : [ph, x.arg.upto]; });
   try { p.pairs = cutPairs(g.cue, p.text, 짝); }
   catch (e) { bad(p.rows[0], String(e.message ?? e)); continue; }
   if (!g.placeholder) { const v = 음성(g.cue, g.text); p.dur = v?.dur ?? g.text.length * SAY_MS; p.est = !v; p.fit = alongFit({text: g.text, dur: p.dur, marks: v?.marks ?? null, from: g.text.indexOf(g.at), typeMs: TYPE_MS / 빠르기}, p.pairs); if (p.fit.error) bad(p.rows[0], p.fit.error); else if (p.fit.spare < 0) bad(p.rows[0], '부탁 ' + p.ask + ' 글이 말 끝까지 다 들어가지 못함 — 말 ' + (p.dur / 1000).toFixed(1) + '초' + (p.est ? '(글자 수 어림)' : '') + ', 글이 끝나는 때 ' + (p.fit.end / 1000).toFixed(1) + '초'); }
  }
 }
 stop();
 // 큐 차례(대본 뒤): 큐 파일의 그 구간 큐와 차례까지 같다(기다림 말 큐 포함). 다른 큐 파일에 같은 큐가 다른 글로 있으면 녹화가 그 큐에서 멈춘다
 if (mode === '대본 뒤') {
  const want = Q.cues.filter(q => q.segment === name + '.mjs').map(q => q.id), got = [];
  for (const g of groups) { if (g.kind === 'wait') got.push(...g.lines); else if (g.kind !== 'end' && got.at(-1) !== g.cue) got.push(g.cue); }
  if (got.join(' ') !== want.join(' ')) bad(s.line, '표의 큐 차례가 큐 파일(' + path.basename(Q.file) + ')의 구간 ' + name + '.mjs와 다름 — 큐 파일: ' + (want.join(' ') || '(없음)') + ' / 표: ' + got.join(' '));
  for (const f of fs.readdirSync(CUEDIR).filter(f => f.endsWith('_큐.json'))) for (const q of JSON.parse(fs.readFileSync(CUEDIR + '/' + f, 'utf8')).cues ?? []) if (got.includes(q.id) && q.text !== TEXT[q.id]) bad(s.line, '큐 ' + q.id + '가 다른 큐 파일 ' + f + '에 다른 글로 또 있음(녹화가 이 큐에서 멈춘다)');
  for (const g of groups.filter(g => g.kind === 'wait')) for (const id of g.lines) if (TEXT[id] == null) bad(g.rows[0], '기다림 말 큐 ' + id + '가 큐 파일에 없음');
 }
 // 구간 머리
 const page = Number(s.meta['페이지']?.v ?? 0);
 if (![0, 1].includes(page)) bad(s.meta['페이지'].no, '페이지는 0(웹 VS Code) · 1(결과 화면)');
 let ptr = null;
 if (s.meta['화살표']) { ptr = s.meta['화살표'].v.split(/[,\s]+/).filter(Boolean).map(Number); if (ptr.length !== 2 || ptr.some(x => !Number.isFinite(x))) bad(s.meta['화살표'].no, '화살표는 「x, y」(CSS px)'); }
 let first = null, old = false, file = 'output/result.html';
 if (s.meta['결과 화면']) try { old = s.meta['결과 화면'].v.startsWith('옛 '); const m = /^(「[^」]*」)(?: (output\/(?:[\w-]+\/)*[\w-]+\.html))?$/.exec(s.meta['결과 화면'].v.replace(/^옛 /, '')); if (!m || (old && m[2])) throw '「제목 앞머리」 하나 [output/<파일>.html](옛 결과 화면에는 파일을 적지 않는다)'; first = one(m[1], '결과 화면 제목의 앞머리'); file = m[2] ?? file; } catch (e) { bad(s.meta['결과 화면'].no, e); }
 let image = null;
 if (s.meta['그림 화면']) {
  const m = s.meta['그림 화면']; image = m.v.replace(/\\/g, '/');
  if (page !== 1) bad(m.no, '그림 화면은 둘째 페이지에 띄운다 — 구간 머리 「- 페이지: 1」');
  if (first) bad(m.no, '한 구간에 결과 화면과 그림 화면을 함께 적음 — 하나만');
  if (!path.isAbsolute(image) || !/\.(png|jpe?g)$/i.test(image)) bad(m.no, '그림 화면은 그림 파일(.png · .jpg)의 절대 경로');
  else if (!fs.existsSync(image)) bad(m.no, '그림 화면 파일이 없음 — ' + image);
 }
 // Neo4j Browser(그래프 랩): 「- Browser 화면: 열기」 = 녹화 전에 둘째 페이지를 랩 DB의 Browser 주소(연결 창)로 새로 연다. Browser 단계 · 대상은 둘째 페이지 구간에만 쓴다
 let browser = false, again = false;
 if (s.meta['Browser 화면']) {
  const m = s.meta['Browser 화면']; browser = true;
  again = m.v === '이어서';
  if (!['열기', '이어서'].includes(m.v)) bad(m.no, 'Browser 화면은 「열기」(연결 창을 새로 연다) · 「이어서」(결과 화면을 보고 돌아온 자리 — 연결 · 지난 결과 카드가 남은 채로 다시 연다)');
  if (page !== 1) bad(m.no, 'Browser는 둘째 페이지에 띄운다 — 구간 머리 「- 페이지: 1」');
  if (first || image) bad(m.no, '한 구간에 Browser 화면과 결과 화면 · 그림 화면을 함께 적음 — 하나만');
 }
 const browserGuide = s.rows.some(r => r.kind === 'Browser 넣기' && r.arg.guide) ? 브라우저글(t) : null;
 for (const r of s.rows) {
  const uses = r.kind.startsWith('Browser ') || (r.kind === '짚기' && r.arg.where === 'Browser');
  if (uses && page !== 1) bad(r, r.kind + (r.kind === '짚기' ? ' Browser 대상' : '') + '은 Neo4j Browser가 뜬 둘째 페이지 구간(「- 페이지: 1」)에만');
  if (uses && (first || image)) bad(r, r.kind + ' — 결과 화면 · 그림 화면 구간에는 Browser가 없다');
  if (r.kind === 'Browser 넣기' && r.arg.guide && browserGuide && browserGuide[r.arg.guide] == null) bad(r, 'Browser 글 「' + r.arg.guide + '」이 가이드에 없음 — 있는 번호: ' + Object.keys(browserGuide).join(' '));
  if (r.kind === 'Browser 넣기' && r.arg.guide) r.arg.text = browserGuide?.[r.arg.guide] ?? null;
 }
 // 녹화 전 그림 「<그림> <칸 …>[ · 고리 <칸>][ · 덧긋기 <획>]」 · 녹화 전 글상자 「<이름>」 · 앞 부탁 「<큐>」
 let prePen = null, preNote = null, prevAsk = null;
 if (s.meta['녹화 전 그림']) {
  const m = s.meta['녹화 전 그림'], [head, ...more] = 나눔(m.v), w = head.split(/\s+/);
  prePen = {pen: w[0], ids: w.slice(1), ring: null, trace: null};
  if (!t.pens[prePen.pen]) bad(m.no, '그림 「' + prePen.pen + '」 정의가 표에 없음');
  for (const x of more) { const k = /^(고리|덧긋기) (\S+)$/.exec(x); if (!k) bad(m.no, '녹화 전 그림 꼴 — 「<그림> <칸 …>[ · 고리 <칸>][ · 덧긋기 <획>]」'); else prePen[k[1] === '고리' ? 'ring' : 'trace'] = k[2]; }
 }
 if (s.meta['녹화 전 글상자']) { preNote = s.meta['녹화 전 글상자'].v; if (!t.notes[preNote]) bad(s.meta['녹화 전 글상자'].no, '글상자 「' + preNote + '」 정의가 표에 없음'); }
 if (s.meta['앞 부탁']) { prevAsk = s.meta['앞 부탁'].v; if (mode === '대본 뒤' && TEXT[prevAsk] == null) bad(s.meta['앞 부탁'].no, '앞 부탁의 큐 ' + prevAsk + '가 큐 파일에 없음'); }
 // 차례: 답 기다림 앞에는 보낸 부탁(이 구간의 부탁 줄이나 앞 부탁)이, 터미널 기다림 앞에는 엔터가 있다
 let sent = !!prevAsk, entered = !!s.meta['앞 명령'];   // 「- 앞 명령: 이어서」 — 앞 첫 페이지 구간이 친 명령이 아직 돈다
 for (const g of groups) {
  if (g.kind === 'say') { if (g.parts.some(p => p.kind === 'ask')) sent = true; if (g.rows.some(r => r.kind === '엔터') || g.before.some(r => r.kind === '엔터')) entered = true; }
  if (g.kind === 'wait' && g.term) { if (!entered) bad(g.rows[0], g.rows[0].kind + ' 앞에 엔터가 없음 — 기다림을 셀 처음(명령을 친 때)이 없다'); }   // 긴 명령 하나를 단계마다 나눠 기다려도 된다(8회차 morning)
  else if (g.kind === 'wait') { if (!sent) bad(g.rows[0], '답 기다림 앞에 보낸 부탁이 없음(이 구간의 부탁 줄이나 구간 머리 「- 앞 부탁: <큐>」)'); sent = false; }
 }
 stop();
 const 자리 = new Map();
 for (const g of groups.filter(g => g.kind === 'say')) for (const r of [...g.before, ...g.rows]) 자리.set(r, g.placeholder ? g.cue : null);
 return {t, s, name, mode, groups, Q, TEXT, labDir: Q.l.dir, db, page, ptr, first, old, file, image, browser, again, start: s.meta['시작'] ?? null, next: s.meta['다음']?.v ?? '', aiRequests, prePen, preNote, prevAsk, 이음,
  rows: s.rows.map(r => ({...표줄(r), 자리: 자리.get(r) ?? null}))};
}
// 표 한 줄을 take에 적는 꼴(result.단계.줄 — 자리 칸은 계획이 붙인다). 점검은 계획이 서지 않는 표에서도 이 꼴로 찍은 줄과 견준다.
const 표줄 = r => ({n: r.n, 단계: r.kind, 대상: r.target, 모양: r.shape, 구절: SPECIAL.includes(r.phrase) ? r.phrase : ''});

// 그림 · 글상자 정의(「- 정의: <모듈>#<경로>」 — segs/ 기준 모듈을 불러 읽는다)를 계획에 붙이고, 표가 부르는 칸 이름 · 글상자 줄 수가 정의에 맞는지 본다(녹화 · 리허설 · 검사 명령이 부른다).
export async function 정의풀기(P) {
 const t = P.t, errs = [], mods = new Map();
 const load = async (ref, what) => {
  const [file, p] = ref.v.split('#'), abs = HERE + '/segs/' + file;
  if (!fs.existsSync(abs)) { errs.push(at(t, ref.no) + ': ' + what + ' 정의 모듈이 없음 — segs/' + file); return null; }
  if (!mods.has(abs)) mods.set(abs, await import(pathToFileURL(abs).href));
  const v = p.split('.').reduce((o, k) => o?.[k], mods.get(abs));
  if (v == null) errs.push(at(t, ref.no) + ': ' + what + ' 정의 ' + ref.v + '가 모듈에 없음');
  return v ?? null;
 };
 P.pens = {}; P.notes = {};
 for (const [name, d] of Object.entries(t.pens)) {
  if (!d.ref) { errs.push(at(t, d.line) + ': 그림 ' + name + '에 「- 정의: <모듈>#<이름>」이 없음'); continue; }
  const v = await load(d.ref, '그림 ' + name);
  if (v && !(v.id && Array.isArray(v.items))) errs.push(at(t, d.ref.no) + ': ' + d.ref.v + '가 펜 그림 정의({id, board, items})가 아님'); else if (v) P.pens[name] = v;
 }
 for (const [name, d] of Object.entries(t.notes)) {
  if (!d.ref) { if (!d.lines.length) errs.push(at(t, d.line) + ': 글상자 ' + name + '에 줄(「1. …」)이 없음'); else P.notes[name] = {title: d.title, at: d.at, lines: d.lines}; continue; }
  if (d.lines.length || d.title || d.at) { errs.push(at(t, d.line) + ': 글상자 ' + name + '에 정의와 제목 · 자리 · 줄을 함께 적음 — 하나만'); continue; }
  const v = await load(d.ref, '글상자 ' + name);
  if (v && !Array.isArray(v.lines)) errs.push(at(t, d.ref.no) + ': ' + d.ref.v + '가 글상자 정의({lines, title?, at?})가 아님'); else if (v) P.notes[name] = {title: v.title ?? null, at: v.at ?? null, lines: v.lines};
 }
 const has = (pen, id) => P.pens[pen]?.items.some(x => x.id === id), any = id => Object.keys(P.pens).some(p => has(p, id));
 for (const r of P.s.rows) {
  if (그림일[r.kind] && P.pens[r.arg.pen]) for (const id of r.arg.ids) if (!has(r.arg.pen, id)) errs.push(at(t, r.no) + ': 그림 ' + r.arg.pen + '에 칸 「' + id + '」이 없음');
  if (r.kind === '짚기' && r.arg.where === '그림 칸' && !any(r.arg.id)) errs.push(at(t, r.no) + ': 표의 그림 정의 어디에도 칸 「' + r.arg.id + '」이 없음');
  const n = r.kind === '글상자' ? P.notes[r.arg.note] : null;
  if (n && r.arg.n != null && (r.arg.n < 1 || r.arg.n > n.lines.length)) errs.push(at(t, r.no) + ': 글상자 ' + r.arg.note + '는 ' + n.lines.length + '줄');
 }
 if (P.prePen && P.pens[P.prePen.pen]) for (const id of [...P.prePen.ids, P.prePen.ring, P.prePen.trace].filter(Boolean)) if (!has(P.prePen.pen, id)) errs.push(at(t, P.s.meta['녹화 전 그림'].no) + ': 그림 ' + P.prePen.pen + '에 칸 「' + id + '」이 없음');
 if (errs.length) throw new 표오류(errs.join('\n'));
 return P;
}

// ── 실행: 계획 → 구간 함수(ctrl.mjs가 ctx를 준다 — 구간 모듈의 export default와 같은 꼴) ──
async function 짚을것(c, ctx, a, o = {}) {   // o.phrase = 조각을 짚는다(꺾인 줄이어도 그 글이 든 화면 줄 하나 — 구절은 요소 하나에서 잰다)
 switch (a.where) {
  case '탐색기 칸': return area(c, ctx, '.part.sidebar');
  case '편집기 칸': return area(c, ctx, '.part.editor');
  case 'Codex 칸': return em.codex(0.02, 0.01, 0.98, 0.99);
  case 'Codex 입력칸': return codexInput(c, ctx);
  case '탐색기 머리': return {sel: '.pane-header[aria-label^="Explorer Section:"] .title'};
  case '탐색기': { const b = await labelBox(c, ctx, a.name, a.path, a.level); return b ? em.box(b) : label(a.name); }
  case '탭': return tabName(a.text ?? null);
  case '칸 탭': return {sel: '.part.auxiliarybar .composite-bar .action-item', has: a.text};   // 오른쪽 칸의 보기 탭(lab-common showCodex가 누르는 그 탭)
  case '편집기 줄': return a.all ? lines(c, ctx, a.text, a.text, false, true) : a.to ? lines(c, ctx, a.text, a.to)
   : !o.phrase && (await wrappedAfter(c, ctx, a.text) || await overflows(c, ctx, a.text)) ? lines(c, ctx, a.text, a.text, false, false, true) : em.line(a.text);   // 줄 꺾기로 꺾인 줄은 이어진 화면 줄까지, 칸보다 긴 줄은 칸 안에서 끝나게(lab-common lines)
  case '편집기 글': return 편집기글(c, ctx, a.text, a.to, {keep: o.keep});
  case '줄 번호': return lineNo(a.n);
  case '터미널': return em.term(a.text);
  case '글상자': return {note: a.n ?? a.text};
  case '그림 칸': return {pen: a.id};
  case 'Codex 단추': { const b = await codexEl(c, ctx, {label: a.label}); return em.box({x: b.x - b.w / 2, y: b.y - b.h / 2, w: b.w, h: b.h}); }
 }
 throw Error('짚을 대상 꼴 없음: ' + a.where);
}
const rep = (ctx, o) => ctx.report?.push({cue: ctx.cueId, fail: false, ...o});
const 답없음 = (ctx, st, what) => { if (!st.nosend) return false; rep(ctx, {op: 'emph', target: what + '(리허설 — 보내지 않아 답이 없음, 하지 않음)'}); return true; };   // 리허설에서 보내지 않은 답을 짚거나 굴리는 줄
async function 한단계(c, ctx, r, st, P) {
 const a = r.arg, prompt = P.labDir.split('/').pop() + '>';
 if (그림일[r.kind]) {   // 펜 그림(draw.mjs) — 떠 있는 그림을 적어 두었다가 구간 끝에 걷는다
  const f = c.pen(P.pens[a.pen]), how = 그림일[r.kind];
  if (how === 'ring' || how === 'trace') await f[how](a.ids[0], r.keep ? {keep: true} : undefined); else await f[how](...a.ids);
  if (how === 'draw' || how === 'show') st.shown.add(a.pen); if (how === 'hide') st.shown.delete(a.pen);
  return;
 }
 switch (r.kind) {
  case '짚기': {
   const h = r.how, o = {shape: h.shape, ...(h.phrase && a.where !== '결과' ? {phrase: h.phrase} : {}), ...(h.keep ? {keep: true} : {}), ...(h.point === false ? {point: false} : {})};
   if (a.where === 'Codex 답') return 답없음(ctx, st, 'Codex 답 ' + a.find.has) || 답짚기(c, ctx, a.find, h.shape, {keep: h.keep, point: h.point, scroll: h.scroll, frac: h.frac});
   if (a.where === 'Browser') return Browser짚기(c, ctx, a.spec, h.shape, {keep: h.keep, point: h.point});
   if (a.where === '결과') return 결과짚기(c, ctx, {...a.spec, ...(h.phrase ? {phrase: h.phrase} : {})}, h.shape, {keep: h.keep, point: h.point, scroll: h.scroll, faint: h.faint, top: h.top, group: h.group});
   if (h.arrow === 'twistie') o.at = await twistie(c, ctx, a.name, a.level);
   if (h.arrow === 'gutter') o.at = await gutter(c, ctx, await lines(c, ctx, a.text));
   const tg = await 짚을것(c, ctx, a, {phrase: !!o.phrase, keep: h.keep});
   return h.faint ? faint(c, ctx, tg, o) : c.emph(tg, o);
  }
  case '짚기 지움': return c.clearEmph();
  case '글상자': { const d = P.notes[a.note]; return c.note(a.n ? d.lines.slice(0, a.n) : d.lines, {title: d.title ?? undefined, at: d.at ?? undefined}); }
  case '글상자 걷기': return c.note(null);
  case '새 터미널': await newTerminal(c, ctx, a.plus); await termWait(ctx, prompt); return afterResult(ctx);
  case '폴더 펴기': return fold(c, ctx, a.path, a.level, true);   // 경로로 넘겨 같은 깊이의 같은 이름 폴더(data/model · extra/model)를 가른다(lab-common ROWS_IN_PAGE)
  case '폴더 접기': return fold(c, ctx, a.path, a.level, false);
  case '파일 열기': return openFile(c, ctx, a.path, a.level);
  case '탭 닫기': return closeTab(c, ctx, a.name);
  case '탭 누르기': await pressTab(c, ctx, a.name); return rep(ctx, {op: 'click', target: '탭 ' + a.name});
  case '탐색기 복사 붙여 넣기': st.pasted = {name: await copyPaste(c, ctx, a.name, a.level), level: a.level}; return afterResult(ctx);
  case '이름 바꾸기': { if (!st.pasted) throw Error(ctx.cueId + ': 이름 바꾸기 앞에 이 구간에서 「탐색기 복사 붙여 넣기」로 붙인 행이 없음 (촬영도구/단계실행.mjs)'); await renameRow(c, ctx, st.pasted.name, a.name, st.pasted.level); st.pasted = null; return afterResult(ctx); }
  case '줄 꺾기': {   // Alt+Z(View: Toggle Word Wrap) — 앞 편집기의 긴 줄을 칸 너비에서 꺾는다. 꺾기는 그 탭이 열린 동안만이라 파일을 다시 열면 다시 꺾는다(학생 VS Code도 같다)
   const n0 = await wrappedRows(c, ctx);
   if (n0 === null) throw Error(ctx.cueId + ': 줄 꺾기 — 열린 편집기가 없음 (촬영도구/단계실행.mjs)');
   if (n0 > 0) throw Error(ctx.cueId + ': 줄 꺾기 — 앞 편집기가 이미 꺾여 있음(Alt+Z는 되돌린다) — 이 단계를 빼거나 그 파일을 다시 연 뒤에 둔다 (촬영도구/단계실행.mjs)');
   await c.key('Alt+z');
   for (let i = 0; i < 40 && !(await wrappedRows(c, ctx)); i++) await ctx.sleep(50);
   if (!(await wrappedRows(c, ctx))) throw Error(ctx.cueId + ': 줄 꺾기 — Alt+Z 뒤에도 꺾인 줄이 없음(칸보다 긴 줄이 화면에 없다) (촬영도구/단계실행.mjs)');
   return rep(ctx, {op: 'key', target: '줄 꺾기(Alt+Z)'});
  }
  case '줄 꺾기 풀기': {
   if (!(await wrappedRows(c, ctx))) throw Error(ctx.cueId + ': 줄 꺾기 풀기 — 앞 편집기에 꺾인 줄이 없음 (촬영도구/단계실행.mjs)');
   await c.key('Alt+z');
   for (let i = 0; i < 40 && await wrappedRows(c, ctx); i++) await ctx.sleep(50);
   if (await wrappedRows(c, ctx)) throw Error(ctx.cueId + ': 줄 꺾기 풀기 — Alt+Z 뒤에도 꺾여 있음 (촬영도구/단계실행.mjs)');
   return rep(ctx, {op: 'key', target: '줄 꺾기 풀기(Alt+Z)'});
  }
  case '편집기 글 바꾸기': await 편집기글바꾸기(c, ctx, a.line, a.old, a.neu); return rep(ctx, {op: 'type', target: '편집기 「' + a.line + '」의 글 → ' + a.neu});
  case '편집기 되돌리기': await 편집기되돌리기(c, ctx, a.n); return rep(ctx, {op: 'key', target: '편집기 Ctrl+Z ' + (a.n == null ? '모두' : a.n + '번')});
  case '터미널 고르기': await 터미널고르기(c, ctx, a.n); await termWait(ctx, prompt); return afterResult(ctx);
  case '터미널 닫기': await 터미널닫기(c, ctx); return afterResult(ctx);
  case '명령 되부르기': await 명령되부르기(c, ctx, prompt, a.was, a.pairs); st.cmd = a.cmd; st.chat = null; return;
  case '편집기 고치기': await 편집기고치기(c, ctx, a.line, a.old, a.neu); return rep(ctx, {op: 'type', target: '편집기 「' + a.line + '」의 ' + a.old + ' → ' + a.neu});
  case '저장': await c.key('Control+s'); await ctx.waitFor('!document.querySelector(".tabs-container .tab.active.dirty")', 5000); return rep(ctx, {op: 'key', target: '저장(Ctrl+S)'});
  case '줄로 가기': if (a.text) { await 줄세우기(c, ctx, P.labDir + '/' + a.path, a.text); return rep(ctx, {op: 'scroll', target: '편집기 줄 「' + a.text + '」'}); } await editorShow(c, ctx, a.n, a.m); return rep(ctx, {op: 'scroll', target: '편집기 줄 ' + a.n + '~' + a.m});
  case '맨 위로': await editorTop(c, ctx, a.first); return rep(ctx, {op: 'scroll', target: '편집기 맨 위'});
  case '줄 번호로 가기': return 줄번호로(c, ctx, a.n);
  case '찾기 칸 열기': await 찾기칸열기(c, ctx); return rep(ctx, {op: 'key', target: '찾기 칸(Ctrl+F)'});
  case '찾기 칸에 넣기': await 찾기칸넣기(c, ctx, a.text); return rep(ctx, {op: 'type', target: '찾기 칸 ← ' + a.text});
  case '편집기 찾기': return 편집기찾기(c, ctx, a.text, a.n);
  case '명령': { const q = await termLine(c, ctx, prompt); await c.clickAt(q.x + 300, q.y); await c.typeKeys(a.text); st.cmd = a.text; st.chat = null; return; }
  case '대화': case '대화 답': { const q = await termLine(c, ctx, a.chat); const say = a.text ?? await 문제답(c, ctx, path.join(path.dirname(P.t.file), a.file), a.how);
   if (say === 답넘김) { rep(ctx, {op: 'wait', target: a.chat + ' 시간 초과를 기다림'}); await (ctx.silent ? rest(ctx, 62000) : ctx.sleep(62000)); await 시간초과확인(c, ctx); st.cmd = null; st.chat = a.chat; return; }
   await c.clickAt(q.x + 300, q.y); await c.typeKeys(say); st.cmd = say; st.chat = a.chat; if (a.file) rep(ctx, {op: 'type', target: a.chat + ' ← ' + say}); return; }
  case '엔터': if (st.cmd != null) await 친글확인(c, ctx, st.chat ?? prompt, st.cmd); st.cmd = null; await c.key('Enter'); st.ran = Date.now(); return;
  case '실행 기다림': await 실행끝기다림(c, ctx, st.ran, prompt, a.text, 180000); st.chat = null; return afterResult(ctx);
  case '터미널 굴리기': await termScrollTo(c, ctx, a.text, st.chat ?? prompt, a.top); return rep(ctx, {op: 'scroll', target: '터미널 ~' + a.text});
  case '터미널 맨 아래로': await termScrollDown(c, ctx, a.running ? null : st.chat ?? prompt); return rep(ctx, {op: 'scroll', target: '터미널 맨 아래'});
  case 'F5': {   // 학생의 F5(촬영준비 길 6 — 결과 화면을 다시 읽고 제목을 본 뒤 화살표를 그 자리에 다시 놓고, 굴린 자리는 맨 위로 — wg-common f5와 같다)
   const ptr = await c.serial(() => ctx.p.evaluate(() => { const b = document.getElementById('recording-pointer')?.getBoundingClientRect(); return b ? {x: b.x, y: b.y} : null; }));
   await c.gate(); await c.clearEmph(); await c.serial(() => ctx.p.reload());
   for (let n = 0; ; n++) { const ti = await c.serial(() => ctx.p.evaluate(() => document.readyState === 'complete' && !document.getElementById('recording-pointer') ? document.title : null)); if (ti != null) { if (!ti.startsWith(a.title)) throw Error(ctx.cueId + ': 새로 고친 결과 화면 제목이 「' + a.title + '」가 아니라 「' + ti + '」 (촬영도구/단계실행.mjs F5)'); break; } if (n > 80) throw Error(ctx.cueId + ': 결과 화면이 다시 읽히지 않음 (촬영도구/단계실행.mjs F5)'); await ctx.sleep(100); }
   await c.installPointer(ptr); rep(ctx, {op: 'key', target: 'F5(결과 화면 새로 고침)'}); await ctx.sleep(500);
   for (let n = 0; n < 40 && await c.serial(() => ctx.p.evaluate(() => scrollY > 0)); n++) { await c.serial(() => ctx.p.mouse.wheel(0, -600)); await ctx.sleep(350); }
   return;
  }
  case '결과 누르기': return 결과누르기(c, ctx, a.spec);
  case '새 대화': { const q = await codexEl(c, ctx, {label: 'New chat'}); await c.clickAt(q.x, q.y); return blankChat(c, ctx); }
  case 'Codex 입력칸 누르기': { const q = await codexFocus(c, ctx); await c.serial(() => ctx.p.keyboard.press('Control+End')); return q; }   // 쓰는 사이 조작 뒤 다시 누를 때 글 끝에서 잇는다(가운데를 누르면 글 가운데에 넣는다)
  case 'Codex 답 링크 누르기':   // 리허설은 보낸 답이 없어 링크 대신 그 파일을 F1 파일 찾기로 연다(뒤 줄의 편집기 짚기를 리허설에서도 돌리려고)
   if (st.nosend) { await c.serial(() => palette(ctx.p, a.path + (a.line ? ':' + a.line : ''), true)); return rep(ctx, {op: 'click', target: 'Codex 답 링크 ' + a.text + '(리허설 — 답이 없어 파일 찾기로 ' + a.path + ')'}); }
   await 답링크누르기(c, ctx, a.text, a.name); return rep(ctx, {op: 'click', target: 'Codex 답 링크 ' + a.text});
  case '옆 굴리기': return 답없음(ctx, st, '옆 굴리기 ' + a.find.has) || 옆굴리기(c, ctx, a.find, a.over);
  case '옆 되돌리기': return 답없음(ctx, st, '옆 되돌리기') || 옆되돌리기(c, ctx, a.over);
  case '쉼': rep(ctx, {op: 'wait', target: '쉼 ' + a.ms + 'ms'}); return ctx.silent ? rest(ctx, a.ms) : ctx.sleep(a.ms);
  case 'Browser 연결': await Browser연결(c, ctx); return rep(ctx, {op: 'click', target: 'Browser Connect'});
  case 'Browser 넣기': { const text = a.file ? 파일쿼리(P.labDir, a.file, a.mark) : a.text; await Browser넣기(c, ctx, text); return rep(ctx, {op: 'type', target: 'Browser 입력칸 ← ' + text.replace(/\s+/g, ' ').slice(0, 60)}); }
  case 'Browser 되부르기': await Browser되부르기(c, ctx); return rep(ctx, {op: 'key', target: 'Browser 입력칸 ↑ 방금 돌린 쿼리'});
  case 'Browser 고치기': await Browser고치기(c, ctx, a.old, a.neu); return rep(ctx, {op: 'type', target: 'Browser 입력칸 「' + a.old + '」 → 「' + a.neu + '」'});
  case 'Browser 실행': await Browser실행(c, ctx); return rep(ctx, {op: 'click', target: 'Browser 실행'});
 }
 throw Error('실행할 수 없는 단계: ' + r.kind + ' (촬영도구/단계실행.mjs)');
}
// 부탁 하나를 쓰면서 말하고 보낸다(lab-common askAlong — 녹화는 조각마다 닻 piece, 보낼 때 submit). 보낸 기록을 <work>/_단계/보냄.json에 남긴다(앞 부탁 · STEPS_SINCE가 읽는다).
// 리허설(run.sh dry)은 늘 보내지 않고 넣은 글을 지운다.
const 작업자리 = ctx => path.dirname(ctx.out.replace(/\\/g, '/'));   // <work> — take 폴더의 부모
async function 부탁(c, ctx, p, st, P) {
 const where = {표: path.relative(HERE, P.t.file).replace(/\\/g, '/'), 구간: P.name};
 const pairs = p.pairs.map(x => x[2]?.row ? [x[0], '', (c2, ctx2) => 한단계(c2, ctx2, x[2].row, st, P)] : x);   // 쓰는 사이 조작 = 그 줄을 한 단계로
 return askAlong(c, ctx, p.text, pairs, async () => {
  if (!st.nosend) { st.sent = await codexSubmit(c, ctx); await 보냄적기(ctx, 작업자리(ctx), {since: st.sent, cue: ctx.cueId, head: lastSent()?.since === st.sent ? lastSent().head : null, ...where}); await 답끝으로(c, ctx); return st.sent; }
  await ctx.snap?.('부탁');   // DRY_SHOTS=1 — 다 써 넣은 부탁 글이 입력칸에 선 화면(ctrl.mjs dryRun)
  await c.serial(() => ctx.p.keyboard.press('Control+a'));
  if (await c.serial(() => ctx.p.evaluate(zoneInPage)) !== 'codex') throw Error(ctx.cueId + ': 입력 초점이 Codex가 아님 — 지우지 않고 멈춤 (촬영도구/단계실행.mjs)');
  await c.serial(() => ctx.p.keyboard.press('Delete'));
  if (await composerText(ctx)) throw Error(ctx.cueId + ': 리허설 — 넣은 부탁 글이 지워지지 않음 (촬영도구/단계실행.mjs)');
  rep(ctx, {op: 'key', target: 'Enter(리허설 — 보내지 않음)'}); st.sent = 'nosend'; st.asked = p.ask; await 보냄적기(ctx, 작업자리(ctx), {nosend: true, cue: ctx.cueId, ask: p.ask, ...where}); await 답끝으로(c, ctx); return null;
 });
}
// DRY_TRIAL(리허설만): 보내지 않은 부탁 ask의 답 자리에서, 시험 한 바퀴 기록(record.json — 부탁이 든 줄마다 「단계」(절)와 바뀐 파일 사본 · 없어진 파일)에서 같은 번호
// (<절>-<그 절 몇째 부탁> — 가이드읽기의 부탁 번호와 같은 셈)의 줄을 찾아 그 사본을 랩에 넣고 없어진 파일을 지운다. 부탁 글을 대본에서 읽는 표(번호 ① …)는 그 부탁 줄의 「가이드」 칸(절)과 표에서
// 그 절 몇째 부탁인지로 같은 번호를 만든다(시험번호). 시험에 없는 부탁(즉석 부탁 등)은 넣지 않고 기록만 남긴다.
function 시험번호(t, ask) {
 const n = {}, no = new Map();
 for (const s of t.segs.values()) for (const r of s.rows) { const a = r.kind === '부탁' ? r.target.split(' ')[0] : null; if (a && !no.has(a)) no.set(a, r.guide + '-' + (n[r.guide] = (n[r.guide] ?? 0) + 1)); }
 return no.get(ask) ?? ask;
}
function 시험판넣기(ctx, P, ask) {
 const dir = process.env.DRY_TRIAL;
 if (!dir || !ctx.rehearsal) return;
 const rec = JSON.parse(fs.readFileSync(path.join(dir, 'record.json'), 'utf8')), n = {}, key = (/^\d{2}-\d+$/.test(ask) ? ask : 시험번호(P.t, ask)).replace(/\s/g, '');
 const hit = rec.filter(e => '부탁' in e).find(e => (e.단계 + '-' + (n[e.단계] = (n[e.단계] ?? 0) + 1)).replace(/\s/g, '') === key);
 if (!hit) { rep(ctx, {op: 'put', target: '시험 기록(' + dir + ')에 부탁 ' + ask + '(' + key + ')이 없어 넣은 파일 없음'}); return; }
 const put = Object.entries(hit['바뀐 파일 사본'] ?? {});
 for (const [to, from] of put) { fs.mkdirSync(path.dirname(P.labDir + '/' + to), {recursive: true}); fs.copyFileSync(path.join(dir, from), P.labDir + '/' + to); }   // Codex가 새로 만든 폴더(6회차 스킬 자리) 안의 파일도 있다
 for (const f of hit['없어진 파일'] ?? []) fs.rmSync(P.labDir + '/' + f, {force: true});
 rep(ctx, {op: 'put', target: '부탁 ' + ask + '의 시험 답이 바꾼 파일 — ' + (put.map(x => x[0]).join(' · ') || '없음') + ((hit['없어진 파일'] ?? []).length ? ' · 지움 ' + hit['없어진 파일'].join(' · ') : '')});
 return put.length > 0;
}
export function 구간(file, name) {
 const P = 계획(표읽기(file), name);
 return async ctx => {
  await 정의풀기(P);
  const nosend = !!ctx.rehearsal, resume = process.env.STEPS_SINCE;   // 리허설은 Codex에 부탁을 보내지 않는다(늘)
  if (resume != null && (resume !== 'last' || ctx.rehearsal)) throw Error(name + ': STEPS_SINCE는 녹화에서만 last로 준다 (촬영도구/단계실행.mjs)');
  if (P.mode === '대본 전') {   // 자리 큐는 큐 파일에 없으므로 그 글을 여기서 준다(ctrl.mjs · labUi가 ctx.cueText로 읽는다)
   const real = ctx.cueText, ph = new Map(P.groups.filter(g => g.placeholder).map(g => [g.cue, g.text]));
   ctx.cueText = async id => ph.has(id) ? {text: ph.get(id)} : real(id);
   console.log(name + ': 대본 전 녹화 — 큐 · 구절이 빈 표라 줄마다 자리 큐로 찍는다. 대본을 쓴 뒤 표를 채우고 `node 단계실행.mjs 묶기`로 묶는다');
  }
  const c = await labUi(ctx), st = {nosend, sent: null, ran: 0, cut: null, shown: new Set(), chat: P.이음 ? '나 >' : null};
  const url0 = await c.serial(() => ctx.p.url()), web = url0.startsWith('http') && !Browser페이지(url0);   // 둘째 페이지는 결과 화면(file://) · 그림 · Neo4j Browser(http://127.0.0.1:<랩 DB 포트>/browser/)
  if (P.page === 1 ? web : !web) throw Error(name + ': ' + (P.page ? '둘째 페이지(결과 화면) 구간 — PAGE=1 ./run.sh …로 돌린다' : '첫 페이지(웹 VS Code) 구간 — PAGE 없이 돌린다') + ' (촬영도구/단계실행.mjs)');
  const prompt = P.labDir.split('/').pop() + '>';
  if (process.env.STEPS_RESTORE === '1') {   // 앞 구간 끝 화면 되살리기(녹화 밖 — begin 앞)
   if (P.이음) throw Error(name + ': 「- 대화: 이어서」 구간은 되살릴 수 없다(열린 대화는 다시 열 수 없다) — 그 대화를 연 구간부터 다시 찍는다 (촬영도구/단계실행.mjs)');
   const dir = 끝기록폴더(ctx), recs = Object.fromEntries(await Promise.all([...P.t.segs.keys()].map(async n => [n, await 끝기록읽기(dir, n)])));
   const plan = 되살림계획(P, n => recs[n], P.page === 0 ? await 화면읽기(c, ctx, 0, prompt) : null, process.env.STEPS_RESTORE_SCREEN === '1');
   if (plan.첫구간) throw Error(name + ': STEPS_RESTORE — ' + plan.까닭 + ' (촬영도구/단계실행.mjs)');
   console.log('되살리기: ' + 계획글(plan).join(' / '));
   await 되살리기(ctx, plan, {labDir: P.labDir, prompt, retype: process.env.STEPS_RETYPE === '1', rebuild: process.env.STEPS_REBUILD === '1'});
   // 장이 바뀌는 자리(STEPS_RESTORE_SCREEN)는 편집점이라, 탐색기에서 고른 행(되살리기는 폴더 행만 맞추고, 누르면 탭이 열리는 파일 행은 맞추지 못한다)만은 다르게 둔다 — 그 차이는 적고 넘어간다
   if (plan.화면) { const all = 화면다름(plan.화면.화면, await 화면읽기(c, ctx, 0, prompt)), bad = plan.장바뀜 ? all.filter(b => !b.startsWith('탐색기에서 고른 행')) : all;
    if (all.length > bad.length) console.log('되살리기: 장이 바뀌는 편집점이라 둔 차이 — ' + all.filter(b => !bad.includes(b)).join(' · '));
    if (bad.length) throw Error(name + ': 되살린 화면이 앞 구간(' + plan.화면.구간 + ' · ' + plan.화면.take + ') 끝 화면과 다름 — ' + bad.join(' · ') + ' — 터미널 줄이 다르면 STEPS_RETYPE=1로 다시 친다 (촬영도구/단계실행.mjs)'); }
   if (P.page === 0 && await composerText(ctx)) throw Error(name + ': Codex 입력칸에 글이 남아 있음 — Codex 대화는 되살리지 않는다(지우고 찍는다) (촬영도구/단계실행.mjs)');
  }
  // 녹화 전에 페이지를 새로 여는 구간(결과 화면 · 그림 화면 · Browser 열기)은 녹화 제어가 앞 구간 끝 자리에 그려 둔 화살표가 페이지와 함께 사라진다 — 열기 전 자리를 읽어 두었다가 연 뒤 다시 그린다
  const 새로염 = P.page === 1 && (P.first || P.image || P.browser);
  const 연앞화살표 = 새로염 ? await c.serial(() => ctx.p.evaluate(() => { const e = document.getElementById('recording-pointer'); if (!e) return null; const m = new DOMMatrix(getComputedStyle(e).transform); return {x: m.m41, y: m.m42}; })) : null;
  if (P.page === 1 && P.first) await (P.old ? 옛결과화면(ctx, P.labDir, () => resultView(c, ctx, P.labDir, P.first)) : resultView(c, ctx, P.labDir, P.first, P.file));
  if (P.page === 1 && P.image) await imageView(c, ctx, P.image);
  if (P.page === 1 && P.browser) { if (P.again) await 옛결과두기(ctx, P.labDir); await Browser열기(c, ctx, P.labDir, P.again); }
  if (P.page === 1 && !P.browser && P.s.rows.some(r => r.kind.startsWith('Browser ') || (r.kind === '짚기' && r.arg.where === 'Browser')) && !Browser페이지(await c.serial(() => ctx.p.url()))) throw Error(name + ': Browser 단계가 있는데 둘째 페이지가 Neo4j Browser가 아님 — 앞 Browser 구간에서 이어 찍거나 「- Browser 화면: 열기」 (촬영도구/단계실행.mjs)');
  if (P.page === 0) await 크기표시기다림(c, ctx);
  if (P.start) await pre(ctx, () => 시작확인(c, ctx, P));
  // 앞 구간 끝에 떠 있던 그림 · 글상자를 긋는 움직임 없이 다시 띄운다(큐 밖 — 조작 기록에 남지 않는다)
  if (P.prePen) { const b = ctx.draw.pen(P.pens[P.prePen.pen], (x, y) => c.move(x, y)); await b.show(...P.prePen.ids); if (P.prePen.ring) await b.ring(P.prePen.ring); if (P.prePen.trace) await b.trace(P.prePen.trace); st.shown.add(P.prePen.pen); }
  if (P.preNote) { const d = P.notes[P.preNote]; await ctx.draw.note(d.lines, {title: d.title ?? undefined, at: d.at ?? undefined}); }
  if (P.s.meta['앞 명령']) st.ran = Date.now();
  if (P.prevAsk) st.sent = await 보냄읽기(ctx, 작업자리(ctx), P.prevAsk, name + '의 「- 앞 부탁」');
  if (st.sent === 'nosend') st.asked = JSON.parse(fs.readFileSync(작업자리(ctx) + '/_단계/보냄.json', 'utf8')).ask;   // 리허설 — 앞 구간이 쓰기만 한 부탁 번호(시험판넣기)
  // 보낸 뒤 멈춘 take를 잇기(STEPS_SINCE=last): 이 구간에서 마지막으로 보낸 덩이까지 건너뛰고 그 보낸 때부터 답을 기다린다
  let skip = null;
  if (resume) {
   const asks = P.groups.filter(g => g.kind === 'say' && g.parts.some(p => p.kind === 'ask'));
   const s = await fs.promises.readFile(작업자리(ctx) + '/_단계/보냄.json', 'utf8').then(JSON.parse, () => null);
   skip = asks.find(g => g.cue === s?.cue) ?? null;
   if (!skip || s.구간 !== name || s.nosend) throw Error(name + ': STEPS_SINCE=last인데 마지막으로 보낸 부탁(' + JSON.stringify(s) + ')이 이 구간의 부탁이 아님 — 보낸 take가 없으면 STEPS_SINCE 없이 찍는다 (촬영도구/단계실행.mjs)');
   st.sent = await 보냄읽기(ctx, 작업자리(ctx), s.cue, name);
   console.log('STEPS_SINCE=last → ' + s.cue + '이 보낸 때 ' + new Date(s.since).toLocaleTimeString() + '부터 잇는다(그 덩이까지 건너뜀)');
  }
  // 새로 연 페이지: 표 머리 「- 화살표:」가 있으면 그 자리(창이 바뀌는 자리라 앞 화면의 자리를 잇지 않아도 된다 — 화면 값이 다른 둘째 페이지는 앞 자리가 화면 밖일 수 있다), 없으면 열기 전 자리
  await c.installPointer(새로염 ? (P.ptr ? {x: P.ptr[0], y: P.ptr[1]} : 연앞화살표) : ctx.prev ? null : P.ptr ? {x: P.ptr[0], y: P.ptr[1]} : null);
  await ctx.begin();
  for (const g of P.groups) {
   if (skip) { if (g === skip) skip = null; continue; }
   if (g.kind === 'end') { st.cut = await 끝맺기(c, ctx, [...st.shown].map(n => c.pen(P.pens[n]))); st.shown.clear(); continue; }
   if (g.kind === 'wait' && g.term?.chat) { await 대화기다림(c, ctx, st.ran, g.term.chat, g.lines, g.term.timeout, prompt); st.chat = g.term.chat; st.ran = 0; continue; }
   if (g.kind === 'wait' && g.term) { await 터미널기다림(c, ctx, st.ran, g.term.text, g.lines, g.term.timeout, prompt); st.ran = Date.now(); continue; }
   if (g.kind === 'wait') {   // 답 기다림(큐 밖): 기다림 말 후보를 닻으로 남기고(녹화) 답이 다 서면 answer_done · 답 굴리기(lab-common codexWait), 결과 뒤 쉼
    if (st.sent === 'nosend') { for (const id of g.lines) await ctx.say(id, null); rep(ctx, {op: 'wait', target: 'Codex 답(리허설 — 보내지 않아 기다리지 않음)'}); if (시험판넣기(ctx, P, st.asked)) await ctx.sleep(3000); st.sent = null; continue; }   // 넣은 파일이 탐색기에 뜨는 데 1~2초 걸린다(녹화는 답이 몇 분이라 이미 떠 있다)
    if (!st.sent) throw Error(name + ' ' + at(P.t, g.rows[0].no) + ': 답 기다림 앞에 보낸 부탁이 없음 (촬영도구/단계실행.mjs)');
    await waitLines(ctx, st.sent, g.lines); await codexWait(ctx, st.sent);
    await afterResult(ctx);
    st.sent = null; continue;
   }
   // 부탁을 보낸 뒤 답을 기다리는 동안 하는 말(늘 말 — 답 기다림 줄 앞): 06-2 꼴. 앞 말 끝과 그림 끝을 적고, 보내는 조작이 이미 쉼이라 조작 끝에서는 띄우지 않고(gap 0)
   // 앞 말 끝에서만 큐 사이 쉼을 띄운다(after_speech — 닻셈.py가 읽는다). 조작 끝 + 큐 쉼(07 꼴)은 말 없이 화면만 멈춘 틈을 만들었다.
   const 늘 = st.sent != null && (g.kind === 'talk' || g.kind === 'say') && !g.parts?.some(p => p.kind === 'ask');
   if (늘) { await speechEnd(ctx); await ctx.draw.end('다음 기다림 말'); }
   const 쉼 = 늘 ? {gap: 0, after_speech: PAUSE.cue} : {};
   if (g.kind === 'talk') { await ctx.say(g.cue, null, 쉼); continue; }
   for (const r of g.before) { await rest(ctx, 300); await 한단계(c, ctx, r, st, P); await rest(ctx, 600); }   // 말 앞 조작(결과 화면 F5 — wg-common q.before와 같다)
   await ctx.say(g.cue, async () => {
    for (const p of g.parts) {
     if (p.kind === 'ask') { await 부탁(c, ctx, p, st, P); continue; }
     const r = p.row;
     if (r.phrase === END) await speechEnd(ctx);
     else if (r !== g.rows[0] && r.phrase !== SAME) await atPhrase(ctx, r.ph);
     await 한단계(c, ctx, r, st, P);
    }
   }, {at: g.at, ...쉼});
  }
  const 표 = path.relative(HERE, P.t.file).replace(/\\/g, '/');
  await 끝화면적기(c, ctx, {page: P.page, prompt, labDir: P.labDir, 표, 구간: name, 장: 장(name), 랩DB: P.db ? db단계(P, name) : null});   // <take>/끝화면.json · 랩사본/(녹화면 <work>/_단계/끝화면/<구간>.json도)
  return {segment: name, next: P.next, aiRequests: P.aiRequests, ...(st.cut != null ? {cut: st.cut} : {}),
   단계: {표, 구간: name, 모드: P.mode, 줄: P.rows}};
 };
}
// ── 되살림계획: 표의 그 구간을 다시 찍을 때 녹화 전에 맞출 것(녹화 밖). 기록(구간 이름 → 끝 기록 | null)은 녹화 take가 적은 <work>/_단계/끝화면/ ──
// 앞 구간 = 표에서 바로 앞 「### 구간」. 장 = 구간 이름의 두 자리(<접두>-<NN> — 장토막 · 합성과 같은 셈).
//  · 랩 파일(app/features · output) = 앞 구간 take의 랩사본 — 늘.
//  · 첫 페이지 구간이고 앞 구간과 같은 장이면 화면 = 표에서 앞 첫 페이지 구간의 끝 화면(지금 화면을 주면 다른 곳도). 장이 바뀌면 화면은 되살리지 않는다(영상 V-5 편집점 — 그 장의 시작만 맞춘다).
//  · 둘째 페이지 구간이고 「결과 화면:」(처음 여는 구간)이 아니면 옛 결과 화면 = 표에서 앞 둘째 페이지 구간이 끝난 화면(그 take 랩사본의 result.html) — 장이 바뀌어도.
//  · Codex 대화와 랩 DB는 되살리지 않는다. 표의 첫 구간은 되살릴 앞이 없다(편 첫 화면은 lab-common resetLab).
const 장 = n => /^[a-z]+\d*-(\d{2})/.exec(n)?.[1] ?? null;
// 랩 DB: 표 머리 「- 랩 DB: 없음」 | 「- 랩 DB: <할 일> · <할 일> …」(빈 랩 DB를 만드는 할 일부터 단계를 쌓는 python run.py 할 일을 차례대로 — 07 graph-lab은 db · constraints · load · update).
//   랩마다 다른 값이라 표가 정한다. 없으면 멈춘다(랩 DB를 쓰는 랩인데 빠뜨리면 다시 찍을 때 랩 DB가 앞 구간 끝과 달라진다).
function 랩DB(t) {
 const m = t.meta['랩 DB'];
 if (!m) throw new 표오류(path.basename(t.file) + ': 표 머리에 「- 랩 DB: 없음」 또는 「- 랩 DB: <단계를 쌓는 python run.py 할 일 · …>」이 없음 — 그 랩이 랩 DB를 쓰는지 표에서 정한다(랩 폴더에 app/utils/db.py가 있으면 쓴다)');
 if (m.v === '없음') return null;
 const w = 나눔(m.v); if (!w.length || w.some(x => !/^[a-z][a-z_-]*$/.test(x))) throw new 표오류(at(t, m.no) + ': 랩 DB 단계는 python run.py 할 일 이름을 「 · 」로 이은 것(예 db · constraints · load · update)');
 return w;
}
// 그 구간이 끝난 때의 랩 DB 단계: 표에서 그 구간까지(표 차례) 친 「명령 「python run.py <할 일>」」 가운데 가장 뒤 단계, 구간 머리 「- 랩 DB 끝: <할 일> | 없음」이 있으면 그 값(Codex가 친 명령처럼 표에 없는 것).
//   앞 편이 올려 둔 랩 DB를 이어 쓰는 편(덧붙임 — 첫 단계 명령이 이 표에 없다)은 이 표가 처음 치는 단계의 바로 앞(하나도 치지 않으면 마지막 단계)에서 시작한다 — 「없음」으로 세면 되살리기가 쓰고 있는 랩 DB를 지운다(5회차 06덧, 2026-12-23).
export function db단계(P, name) {
 const 칠 = new Set([...P.t.segs.values()].flatMap(s => s.rows).map(r => r.kind === '명령' && /^「python run\.py (\S+)」$/.exec(r.target)?.[1]).filter(x => P.db.includes(x)));
 const 처음 = P.db.findIndex(x => 칠.has(x));
 let k = 처음 < 0 ? P.db.length : 처음;
 for (const [n, s] of P.t.segs) {
  const o = s.meta['랩 DB 끝']?.v;
  if (o) k = o === '없음' ? 0 : P.db.indexOf(o) + 1;
  else for (const r of s.rows) { const m = r.kind === '명령' && /^「python run\.py (\S+)」$/.exec(r.target); if (m && P.db.includes(m[1])) k = Math.max(k, P.db.indexOf(m[1]) + 1); }
  if (n === name) return k ? P.db[k - 1] : '없음';
 }
 throw new 표오류('db단계: 표에 구간 ' + name + '이 없음');
}
// 화면도 = 장이 바뀌는 첫 페이지 구간에서도 앞 첫 페이지 구간의 끝 화면을 되살린다(STEPS_RESTORE_SCREEN=1). 장 첫 구간을 다시 찍을 때, 버린 take가 남긴 탭 · 선택이 첫 화면에 남지 않게 한다
//   (06-2 r1208n-wd-03a2 · 07 wn-02a — 영상 V-14 「첫 프레임에 이전 흔적이 없어야」). 장이 바뀌는 자리는 편집점이라 화면이 달라도 되지만, 버린 take의 흔적은 설명 없는 흔적이다.
export function 되살림계획(P, 기록, 지금 = null, 화면도 = false) {
 const names = [...P.t.segs.keys()], i = names.indexOf(P.name), pageOf = n => Number(P.t.segs.get(n).meta['페이지']?.v ?? 0);
 if (i === 0) return {첫구간: true, 까닭: '표의 첫 구간이라 되살릴 앞 구간이 없음(편 첫 화면은 lab-common resetLab으로 만든다)'};
 // Neo4j Browser: 결과 카드는 돌린 쿼리를 차례로 다시 돌려야 쌓이므로 이어 쓰는 Browser 구간은 되살리지 않는다. 여는 구간(「- Browser 화면: 열기」)은 랩 파일 · 랩 DB만 되살리고 Browser는 새로 연다(옛 결과 화면 없음)
 const 브라우저 = P.browser || P.s.rows.some(r => r.kind.startsWith('Browser ') || (r.kind === '짚기' && r.arg.where === 'Browser'));
 if (브라우저 && !P.browser) throw new 표오류(P.name + ': Browser를 이어 쓰는 구간은 되살리지 않는다 — 결과 카드는 돌린 쿼리를 차례로 다시 돌려야 쌓인다. 열린 Browser가 남아 있으면 STEPS_RESTORE 없이 다시 찍고, 아니면 「- Browser 화면: 열기」 구간부터 다시 찍는다');
 const need = n => 기록(n) ?? (() => { throw new 표오류(P.name + ': 앞 구간 ' + n + '의 끝 기록이 없음 — 그 구간을 녹화한 뒤에 되살린다(리허설 기록으로는 되살리지 않는다)'); })();
 const before = pg => names.slice(0, i).reverse().find(n => pageOf(n) === pg);
 const prev = names[i - 1], 장바뀜 = 장(prev) !== 장(P.name), plan = {앞: prev, 장바뀜, 파일: need(prev), 화면: null, 옛결과: null, 다름: null};   // 다름 = 지금 화면을 줄 때만(그때 [] = 같음)
 if (P.page === 0 && (!장바뀜 || 화면도)) {
  const j = before(0); if (!j) throw new 표오류(P.name + ': 표에 앞 첫 페이지 구간이 없어 되살릴 화면이 없음');
  plan.화면 = need(j); if (지금) plan.다름 = 화면다름(plan.화면.화면, 지금);
 }
 plan.랩DB = !P.db ? {쓰지않음: true} : (() => {   // 07 wg-state.mjs와 같은 셈: 앞 구간이 끝난 때의 단계로 — 이 구간이 단계를 바꾸면 늘, 아니면 랩 DB가 살아 있지 않을 때만 다시 만든다
  const 앞 = db단계(P, prev), 이번 = db단계(P, P.name), rec = plan.파일.랩DB;
  if (rec !== undefined && rec !== 앞) throw new 표오류(P.name + ': 앞 구간 ' + prev + '의 take(' + plan.파일.take + ')가 끝난 때 랩 DB는 「' + rec + '」인데 표로 센 단계는 「' + 앞 + '」 — 표(명령 줄 · 「- 랩 DB 끝」)를 고치거나 그 구간을 다시 찍는다');
  return {단계: P.db, 앞, 이번, 바뀜: 앞 !== 이번, 칠것: 앞 === '없음' ? [] : P.db.slice(0, P.db.indexOf(앞) + 1)};
 })();
 if (P.page === 1 && !P.first && !브라우저) { const j = before(1); if (!j) throw new 표오류(P.name + ': 표에 앞 둘째 페이지 구간이 없어 F5 앞 옛 결과 화면을 정할 수 없음(이 구간이 결과 화면을 처음 열면 「- 결과 화면:」)'); plan.옛결과 = need(j); }
 return plan;
}
const 계획글 = plan => plan.첫구간 ? [plan.까닭] : ['앞 구간 ' + plan.앞 + (plan.장바뀜 ? (plan.화면 ? '(장이 바뀜 — STEPS_RESTORE_SCREEN=1이라 화면도 되살림)' : '(장이 바뀜 — 화면은 되살리지 않음)') : ''), '랩 파일 ← ' + plan.파일.take + '/랩사본',
 ...(plan.화면 ? ['화면 ← ' + plan.화면.구간 + ' · ' + plan.화면.take + ' (탭 ' + (plan.화면.화면.tabs.join(', ') || '없음') + ' · 앞 ' + (plan.화면.화면.active ?? '없음') + ' · ' + plan.화면.화면.scroll + 'px · 터미널 ' + (plan.화면.화면.term ? plan.화면.화면.cmd ?? '열림' : '닫힘') + ' · 초점 ' + plan.화면.화면.focus + ')'] : []),
 ...(plan.옛결과 ? ['옛 결과 화면 ← ' + plan.옛결과.구간 + ' · ' + plan.옛결과.take + ' 「' + (plan.옛결과.화면?.title ?? '') + '」'] : []),
 ...(plan.다름 == null ? [] : plan.다름.length ? ['지금과 다른 곳 ' + plan.다름.length + ': ' + plan.다름.join(' · ')] : ['지금 화면과 다른 곳 없음']),
 ...(plan.랩DB.쓰지않음 ? ['랩 DB: 쓰지 않는 랩(표 머리 「- 랩 DB: 없음」)'] : ['랩 DB: 앞 구간 끝 「' + plan.랩DB.앞 + '」 → 이 구간 끝 「' + plan.랩DB.이번 + '」 — ' + (plan.랩DB.바뀜 ? '이 구간이 단계를 바꾸므로 지우고 ' : '살아 있으면 그대로, 아니면 지우고 ') + (plan.랩DB.칠것.length ? 'python run.py ' + plan.랩DB.칠것.join(' → ') + '로 다시 만든다' : '랩 DB 없이 둔다') + '(녹화 밖, --no-open)'])];

// 구간 머리 「- 시작: …」을 녹화 전에 화면에서 잰다(다르면 그 편의 되돌리기부터 — 촬영준비 길 6)
async function 시작확인(c, ctx, P) {
 const v = await c.serial(() => ctx.p.evaluate(() => ({tabs: [...document.querySelectorAll('.tabs-container .tab .label-name')].map(e => e.textContent), terminal: [...document.querySelectorAll('.terminal-wrapper')].some(w => w.checkVisibility()), rows: [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].map(e => e.innerText.trim())})));
 const out = await exists(ctx, P.labDir + '/output'), miss = [];
 for (const w of 나눔(P.start.v)) {
  let m;
  if (w === '탭 없음') { if (v.tabs.length) miss.push('탭 ' + v.tabs.join(', ')); }
  else if ((m = /^탭 (.+)$/.exec(w))) { if (v.tabs.join(', ') !== m[1]) miss.push('탭 ' + (v.tabs.join(', ') || '없음')); }
  else if (w === '터미널 닫힘' || w === '터미널 열림') { if (v.terminal !== (w === '터미널 열림')) miss.push('터미널 ' + (v.terminal ? '열림' : '닫힘')); }
  else if ((m = /^탐색기 (.+)$/.exec(w))) { if (v.rows.join(', ') !== m[1]) miss.push('탐색기 ' + v.rows.join(', ')); }
  else if (w === 'output 없음' || w === 'output 있음') { if (out !== (w === 'output 있음')) miss.push('output ' + (out ? '있음' : '없음')); }
  else throw Error(P.name + ' ' + at(P.t, P.start.no) + ': 시작 꼴 「' + w + '」 — 탭 없음 | 탭 a, b · 터미널 닫힘 | 열림 · 탐색기 a, b · output 없음 | 있음 (촬영도구/단계실행.mjs)');
 }
 if (miss.length) throw Error(P.name + ': 시작 화면이 표의 「시작」과 다름 — ' + miss.join(' / ') + ' — 그 편의 되돌리기(./run.sh reset …)로 맞추고 찍는다 (촬영도구/단계실행.mjs)');
}

// run.sh rec · dry가 부르는 꼴: STEPS=<단계표>#<구간>
const spec = s => { const i = s.lastIndexOf('#'); if (i < 0) throw new 표오류('「<단계표>#<구간>」 꼴이 아님: ' + s); return [path.resolve(s.slice(0, i)).replace(/\\/g, '/'), s.slice(i + 1)]; };
export default async ctx => {
 const s = process.env.STEPS;
 if (!s) throw Error('STEPS 없음 — STEPS=<단계표>#<구간> ./run.sh rec|dry <이름> ../단계실행.mjs (촬영도구/단계실행.mjs)');
 return 구간(...spec(s))(ctx);
};

// ── 학생 가이드(HTML) 읽기 — 초안 도구(단계표초안.mjs)와 부탁 글 읽기가 함께 쓴다 ──
// 절(<section id="sN">)마다 {no: '01', title, todo: [{k, html, text}](「뭐부터 해야 할까?」의 번호 항목), blocks: [{kind: '명령' | '부탁' | 'Browser', key: '<절>-<그 절 몇째>', text, before}]}.
// before = 그 글 묶음 바로 앞 안내 문단(「새 대화를 열고 보냅니다」 등).
const unesc = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d))).replace(/&amp;/g, '&');
export const 글만 = h => unesc(h.replace(/<\/?(?:li|ul|ol|p|div|br)\b[^>]*>/g, ' ').replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();   // 목록 · 문단 경계는 빈칸으로(안 그러면 낱말이 붙는다)
export function 가이드읽기(html) {
 const out = [];
 for (const m of html.matchAll(/<section id="s(\d+)">([\s\S]*?)<\/section>/g)) {
  const body = m[2], no = String(m[1]).padStart(2, '0'), h2 = /<h2>([\s\S]*?)<\/h2>/.exec(body);
  const sec = {no, title: h2 ? 글만(h2[1]).replace(/^\d+\s*/, '') : '', todo: [], blocks: []};
  const hint = /<p class="kind">뭐부터 해야 할까\?<\/p>\s*<ol>([\s\S]*?)<\/ol>/.exec(body);
  if (hint) { let depth = 0, cur = null, k = 0; for (const tk of hint[1].split(/(?=<\/?(?:li|ul|ol)\b[^>]*>)/)) { if (/^<li\b/.test(tk)) { if (depth === 0) { cur = {k: ++k, html: ''}; sec.todo.push(cur); } depth++; } else if (/^<\/li>/.test(tk)) depth--; if (cur) cur.html += tk; } for (const x of sec.todo) x.text = 글만(x.html); }
  const count = {'명령': 0, '부탁': 0, 'Browser': 0};
  for (const b of body.matchAll(/(?:<p>([^<]*)<\/p>\s*)?(?:<div class="block[^"]*">\s*)?<p class="kind">([^<]+)<\/p>\s*<pre><code>([\s\S]*?)<\/code><\/pre>/g)) {   // 글 묶음은 <div class="block …"> 안에 있다
   const kind = b[2].startsWith('터미널') ? '명령' : b[2].startsWith('Codex') ? '부탁' : b[2].startsWith('Neo4j Browser') ? 'Browser' : null;
   if (!kind) throw Error('가이드 ' + no + '절: 모르는 글 묶음 「' + b[2] + '」 (촬영도구/단계실행.mjs 가이드읽기)');
   sec.blocks.push({kind, key: no + '-' + (++count[kind]), text: unesc(b[3]).trim(), before: b[1] ? 글만(b[1]) : ''});
  }
  out.push(sec);
 }
 // 새 틀(제작도구/가이드/가이드틀.py — 학생 가이드 새 모양, 3회차 코딩 랩부터 실습시작/lab_guide.py가 그린다): 절은 <section class="step" id="sN">, 제목은 <h2>의 번호 뒤 글,
 // 명령은 오른쪽 명령 창(<div class="term">의 복사 칸), Codex 글은 정답 보기(<details class="answer">) 안의 복사 칸이다. 「뭐부터 해야 할까?」 목록과 글 묶음 앞 안내 문단은 없다.
 // data-take="08"이 있으면 그 단계의 번호는 그것이다 — 녹화한 뒤 가이드 단계를 나눠 학생이 보는 번호가 달라져도 단계표와 찍은 take가 부르는 번호는 그대로다(lab_guide take). 같은 번호의 글은 단계를 넘어 이어 센다.
 const 셈 = {};
 for (const m of html.matchAll(/<section class="step" id="s(\d+)"(?: data-take="(\d+)")?>([\s\S]*?)<\/section>/g)) {
  const body = m[3], no = String(m[2] ?? m[1]).padStart(2, '0'), h2 = /<h2>([\s\S]*?)<\/h2>/.exec(body);
  const name = h2 && /<span class="num">[^<]*<\/span><span>([\s\S]*?)<\/span>/.exec(h2[1]);   // 새 틀 제목은 번호 칸 · 이름 칸 — 이름 칸만(번호를 잘라 내면 「1호기 …」의 1까지 잘렸다)
  if (!name) throw Error('가이드 ' + no + '절: 새 틀 제목에 이름 칸이 없음 (촬영도구/단계실행.mjs 가이드읽기)');
  const sec = {no, title: 글만(name[1]), todo: [], blocks: []};
  const pre = h => [...h.matchAll(/<div class="copy[^"]*">(?:<span class="nm">[^<]*<\/span>)?<pre>([\s\S]*?)<\/pre>/g)].map(x => unesc(x[1]).trim());
  const nth = 셈[no] ??= {'명령': 0, 'Browser': 0, '부탁': 0};   // 명령 창은 터미널 명령, data-kind="Browser"인 창은 Neo4j Browser 쿼리(가이드틀.term kind) — 번호는 종류마다 센다(옛 틀과 같다)
  for (const x of body.matchAll(/<div class="term"(?: data-kind="([^"]*)")?><div class="copy[^"]*"><pre>([\s\S]*?)<\/pre>/g)) {
   const kind = !x[1] ? '명령' : x[1] === 'Browser' ? 'Browser' : null;
   if (!kind) throw Error('가이드 ' + no + '절: 모르는 명령 창 종류 「' + x[1] + '」 (촬영도구/단계실행.mjs 가이드읽기)');
   sec.blocks.push({kind, key: no + '-' + (++nth[kind]), text: unesc(x[2]).trim(), before: ''});
  }
  const answer = /<details class="answer">([\s\S]*?)<\/details>/.exec(body);
  if (answer) pre(answer[1]).forEach(text => sec.blocks.push({kind: '부탁', key: no + '-' + (++nth['부탁']), text, before: ''}));
  out.push(sec);
 }
 if (!out.length) throw Error('가이드에 절(<section id="sN"> · 새 틀 <section class="step" id="sN">)이 없음 (촬영도구/단계실행.mjs 가이드읽기)');
 return out;
}

// ── 묶기: 단계표로 찍은 take → 지금 표의 큐 · 구절로 묶은 take(timing) ──
// 받는 take는 셋이다: 대본 전 표로 찍은 take(자리 큐), 대본 큐로 찍은 take(대본 뒤 — 대본을 쓴 뒤 한 구간을 다시 찍었을 때), 한 번 묶은 take(묶음).
// 뒤의 둘은 먼저 대본뒤풀기로 같은 줄을 대본 전 표로 찍었으면 남았을 꼴로 풀고, 그다음은 셋 다 같은 셈이다 — 표 줄 차례가 조작 차례라 줄 번호로 지금 큐 · 구절에 다시 묶는다.
// 찍은 줄(take timing.json result.단계.줄)과 지금 표의 줄이 말만 하는 줄을 빼고 단계 · 대상 · 모양 · 자리 나눔(〃 · (말 끝) · (말 앞))까지 같아야 한다(기다림 줄의 기다림 말 큐는 말이라 견주지 않는다)
// — 다르면 조작이 바뀐 것이라 그 구간은 다시 찍는다.
// 바꾸는 것: 닻 · actions · 강조 · 그림 기록의 큐, 첫 조작 · 구절 닻의 구절과 글자 자리(지금 큐 글 기준 — ctrl.mjs plan · lab-common atPhrase와 같은 셈), 같은 큐의 둘째 덩이부터는 큐 시작 닻을 빼고
// 첫 조작 → 구절 닻(실행 닻도 구절의 것으로), 말만 하는 큐의 큐 시작 닻(표에서 그 줄 다음 덩이의 첫 닻 앞), 기다림 말 후보, 구간 첫 큐 앞 쉼(lead)은 첫 큐 시작 닻에 하나.
// 프레임 · 글 지도 · 그림 파일은 손대지 않는다(명령이 원래 take를 가리키게 한다).
const 조작대상 = r => r.단계 === '답 기다림' ? '' : r.단계 === '터미널 기다림' || r.단계 === '대화 기다림' ? (a => '「' + a.text + '」 ' + a.timeout / 1000 + '초')(단계[r.단계](r.대상)) : r.대상;   // 기다림 말 큐를 뺀 대상
// 줄 하나의 조작 도장 — 찍은 줄과 지금 표의 줄은 이것이 같아야 묶인다(단계 · 기다림 말을 뺀 대상 · 모양 · 줄 묶음 〃 · (말 끝) · (말 앞)). 묶기 · 점검이 같이 쓴다.
const 줄도장 = r => [r.단계, 조작대상(r), r.모양 ?? '', SPECIAL.includes(r.구절) ? r.구절 : ''].join(' | ');
// 대본 큐로 찍은 take(대본 뒤 · 묶음)를, 같은 줄을 대본 전 표로 찍었으면 남았을 꼴(자리 큐 <구간>-s<번호> · 구절 ⟦번호⟧)로 푼다. 녹화 때 표의 큐 · 구절은 take에 없으므로 닻에서 되찾는다:
//   녹화 때 줄 차례대로, 제 구절이 있는 줄(〃 · (말 끝) · (말 앞) · 큐 밖 단계가 아닌 줄)마다 다음 첫 조작 · 구절 닻 하나를 그 줄의 것으로 삼는다(부탁 줄은 쓰면서 말하기가 남긴 구절 · 글 조각 닻 둘, 큐의 첫 줄이면 그 앞의 첫 조작까지 셋).
//   되찾은 구절이 녹화 때 그 큐 글(actions)에 없거나, 짝 없는 닻이 남거나, 줄에 맞는 닻이 없으면 멈춘다. 말만 하는 큐(조작 없는 큐 시작)는 빼고 — 묶기가 지금 표의 말 줄로 다시 끼운다.
//   녹화 때는 한 큐의 둘째 구절 · 부탁 조각이었는데 대본 전 꼴에서는 덩이의 첫 줄인 자리에는, 대본 전 녹화처럼 그 닻 자리에 큐 시작 · 첫 조작 닻을 세운다(쉼은 녹화 규칙 — 부탁 뒤 · 답 기다림 앞이면 늘 말의 쉼).
function 대본뒤풀기(timing, P, no) {
 const rec = timing.result.단계, said = Object.fromEntries((timing.actions ?? []).map(a => [a.id, a.text ?? '']));
 const seg = {...P.s, rows: rec.줄.filter(r => r.단계 !== '말').map((r, i) => ({no: P.s.line, n: i + 1, guide: '', cue: '', phrase: r.구절 ?? '', kind: r.단계, target: 조작대상(r), shape: r.모양 ?? ''}))};
 let P0;
 try { P0 = 계획({...P.t, segs: new Map([...P.t.segs, [P.name, seg]])}, P.name); } catch (e) { if (e instanceof 표오류) no('녹화 때 줄로 대본 전 계획을 세우지 못함 — ' + e.message); throw e; }
 const gOf = new Map(); for (const g of P0.groups) if (g.kind === 'say') for (const r of [...g.before, ...g.rows]) gOf.set(r, g);
 const A = timing.anchors, H = ['cue_start', 'first_op', 'phrase', 'piece'], idx = A.map((a, i) => i).filter(i => H.includes(A[i].kind));
 const startOf = new Map(), talk = new Set();   // 큐 시작 닻 번호 → 그 덩이 첫 조작 닻 번호 · 말만 하는 큐의 큐 시작 닻 번호
 idx.forEach((i, j) => { if (A[i].kind !== 'cue_start') return; const f = idx[j + 1]; if (f != null && A[f].kind === 'first_op' && A[f].cue === A[i].cue) startOf.set(i, f); else talk.add(i); });
 const heads = idx.filter(i => A[i].kind !== 'cue_start'), rowOf = new Map(), phOf = a => a.kind === 'first_op' ? a.at : a.phrase;
 let h = 0;
 const take1 = r => { const i = heads[h++]; if (i == null) no('녹화 때 줄 ' + r.n + '(' + r.kind + ')에 맞는 구절 닻이 없음 — 이 take의 닻과 줄이 맞지 않는다'); const a = A[i], p = phOf(a);
  if (!p || !said[a.cue]?.includes(p)) no('녹화 때 줄 ' + r.n + '(' + r.kind + ')의 ' + a.kind + ' 닻 구절 「' + p + '」이 녹화 때 큐 ' + a.cue + ' 글에 없음'); return i; };
 for (const r of P0.s.rows) {
  if (OUT.includes(r.kind) || SPECIAL.includes(r.phrase)) continue;
  let i = take1(r);
  if (r.kind === '부탁') {   // 쓰면서 말하기(lab-common askAlong)는 조각마다 구절 닻(atPhrase) → 글 조각 닻을 남긴다 — 큐의 첫 줄이면 그 앞에 첫 조작 닻
   let f = null;
   if (A[i].kind === 'first_op') { f = A[i]; rowOf.set(i, r); i = take1(r); }
   if (A[i].kind !== 'phrase' || (f && A[i].phrase !== f.at)) no('녹화 때 줄 ' + r.n + '(부탁): ' + (f ? '큐 첫 조작 뒤에 같은 구절의 구절 닻이 없음' : '글 조각 앞에 구절 닻이 아니라 ' + A[i].kind + ' 닻'));
   const ph = A[i].phrase; rowOf.set(i, r); i = take1(r);
   if (A[i].kind !== 'piece' || A[i].phrase !== ph || (f && A[i].n !== 1)) no('녹화 때 줄 ' + r.n + '(부탁): 구절 닻 「' + ph + '」 뒤에 같은 구절의 ' + (f ? '첫 ' : '') + '글 조각 닻이 없음');
  } else if (A[i].kind === 'piece') no('녹화 때 줄 ' + r.n + '(' + r.kind + ')에 글 조각 닻');
  rowOf.set(i, r);
 }
 if (h !== heads.length) no('녹화의 구절 닻 ' + (heads.length - h) + '개가 줄과 짝이 없음 — 이 take의 닻과 줄이 맞지 않는다');
 const 늘 = new Set(); { let sent = !!P0.prevAsk; for (const g of P0.groups) { if (g.kind === 'wait' && !g.term) sent = false; else if (g.kind === 'say') { const ask = g.parts.some(p => p.kind === 'ask'); if (sent && !ask) 늘.add(g); if (ask) sent = true; } } }
 const mk = r => '⟦' + r.n + '⟧', order = [...rowOf.keys()].sort((x, y) => x - y);
 const at = (c, j) => { let first = null, last = null; for (const i of order) if (A[i].cue === c) { const g = gOf.get(rowOf.get(i)); first ??= g; if (i <= j) last = g; } return last ?? first; };   // 녹화 큐 c의 닻 j가 든 자리 덩이
 const rowAt = (c, j) => { let r = null; for (const i of order) { if (i > j) break; if (A[i].cue === c) r = rowOf.get(i); } return r; };   // 그 닻 앞에서 녹화 큐 c가 마지막으로 짚은 줄
 const out = [], started = new Map();   // 자리 덩이 → 그 덩이가 시작한 닻의 rec
 A.forEach((a, j) => {
  if (talk.has(j)) return;
  if (a.kind === 'cue_start') { const g = gOf.get(rowOf.get(startOf.get(j))); out.push({...a, cue: g.cue}); return; }
  if (rowOf.has(j)) {
   const r = rowOf.get(j), g = gOf.get(r), first = g.rows[0] === r;
   if (a.kind === 'first_op') { if (!first) no('녹화 때 큐 ' + a.cue + '의 첫 조작이 대본 전 덩이의 첫 줄(' + r.n + ')이 아님'); started.set(g, a.rec); out.push({...a, cue: g.cue, at: mk(r)}); return; }
   if (first && !started.has(g)) {
    started.set(g, a.rec);
    out.push({kind: 'cue_start', cue: g.cue, rec: a.rec, ...(늘.has(g) ? {gap: 0, after_speech: PAUSE.cue} : {gap: PAUSE.cue})});
    out.push({kind: 'first_op', cue: g.cue, rec: a.rec, at: mk(r), point_char: a.point_char ?? 0, commit_char: a.commit_char ?? 0, pointDelay: 250, commitLead: 250});
    if (a.kind === 'phrase' && r.kind !== '부탁') return;   // 구절 닻이 그 덩이의 첫 조작이 된다(부탁 줄은 대본 전 녹화도 첫 조작 뒤에 구절 닻을 남기므로 둘 다 둔다)
   }
   out.push({...a, cue: g.cue, phrase: mk(r)}); return;
  }
  if (a.cue == null || said[a.cue] == null || !order.some(i => A[i].cue === a.cue)) { out.push(a); return; }   // 큐 없는 닻 · 말만 하는 큐의 닻은 그대로(묶기가 지금 큐 파일로 본다)
  if (a.kind === 'commit' && !a.why) { const r = rowAt(a.cue, j); if (!r) no('실행 닻(' + a.rec + ') 앞에 큐 ' + a.cue + '의 첫 조작 · 구절 닻이 없음'); const g = gOf.get(r);
   if (g.rows[0] === r) { const {phrase, ...b} = a; out.push({...b, cue: g.cue, first_op: true}); } else out.push({...a, cue: g.cue, phrase: mk(r)}); return; }
  out.push({...a, cue: at(a.cue, j).cue});
 });
 // actions: 대본 전 녹화처럼 자리 덩이마다 하나 — 녹화 때 큐의 첫 덩이가 그 큐의 기록을 받고, 끝(actionEnd)은 그 큐의 마지막 덩이로
 const of = c => P0.groups.filter(g => g.kind === 'say' && started.has(g) && order.some(i => A[i].cue === c && gOf.get(rowOf.get(i)) === g)), acts = [];
 for (const a of timing.actions ?? []) {
  const gs = of(a.id); if (!gs.length) continue;   // 말만 하는 큐 — 묶기가 지금 표의 말 줄로 끼운다
  const {actionEnd, ...b} = a;
  gs.forEach((g, n) => { const end = n === gs.length - 1 && actionEnd != null ? {actionEnd} : {};
   acts.push(n === 0 ? {...b, id: g.cue, text: g.text, actionSentence: mk(g.rows[0]), ...end} : {id: g.cue, text: g.text, time: started.get(g), ...end}); });
 }
 const recue = (x, t) => { if (x.cue == null || said[x.cue] == null) return x; const gs = of(x.cue); let g = gs[0]; for (const y of gs) if (started.get(y) <= t) g = y; return g ? {...x, cue: g.cue} : x; };
 return {...timing, anchors: out, actions: acts, highlights: (timing.highlights ?? []).map(x => recue(x, x.start)), drawings: (timing.drawings ?? []).map(x => recue(x, x.t ?? x.start ?? 0)),
  result: {...timing.result, 단계: {...rec, 모드: '대본 전', 줄: P0.rows}}};
}
// 글상자는 녹화에서 숨기고 합칠 때 그린다. 그래서 찍은 뒤 표에서 고친 글 · 제목 · 자리를 묶을 때 옮긴다(옮기지 않으면 표를 고쳐도 영상에는 녹화 때 글이 나온다 — 7회차 rp-09d). 정의가 모듈에 있는 글상자(「- 정의:」)는 녹화 때 것 그대로 둔다.
function 글상자지금(drawings, P, no) {
 const rows = P.s.rows.filter(r => r.kind === '글상자'), log = drawings.filter(d => d.note).slice(P.preNote ? 1 : 0), now = new Map();
 if (log.length !== rows.length) no('글상자를 띄운 기록 ' + log.length + '개가 표의 글상자 줄 ' + rows.length + '개와 다름');
 rows.forEach((r, i) => { const n = P.t.notes[r.arg.note]; if (!n.ref) now.set(log[i], {...log[i], note: r.arg.n ?? n.lines.length, lines: n.lines.slice(0, r.arg.n ?? n.lines.length), title: n.title ?? undefined, at: n.at ?? undefined}); });
 return drawings.map(d => now.get(d) ?? d);
}
export function 묶기(timing, P, take) {
 const no = why => { throw new 표오류(take + ' → ' + P.name + ': ' + why); };
 if (!timing.silent) no('말 없는 녹화 take가 아님(silent 없음)');
 if (['대본 뒤', '묶음'].includes(timing.result?.단계?.모드) && timing.result.단계.구간 === P.name) timing = 대본뒤풀기(timing, P, no);
 const rec = timing.result?.단계;
 if (!rec || rec.모드 !== '대본 전') no('단계표로 찍은 take가 아님(result.단계.모드 = ' + (rec?.모드 ?? '없음') + ')');
 if (rec.구간 !== P.name) no('찍은 구간이 ' + rec.구간);
 if (P.mode !== '대본 뒤') no('지금 표의 이 구간에 큐 · 구절이 다 차 있지 않음 — 대본을 쓴 뒤 표를 채우고 묶는다');
 const sig = 줄도장;
 const nowRows = P.s.rows.filter(r => r.kind !== '말'), nowSig = P.rows.filter(r => r.단계 !== '말').map(sig), wasSig = rec.줄.map(sig);
 const k = wasSig.findIndex((x, i) => x !== nowSig[i]);
 if (k >= 0 || wasSig.length !== nowSig.length) { const i = k >= 0 ? k : Math.min(wasSig.length, nowSig.length); no('찍은 줄과 지금 표의 줄이 ' + (i + 1) + '번째(말만 하는 줄 빼고)에서 다름 — 찍을 때 「' + (wasSig[i] ?? '(없음)') + '」 / 지금 「' + (nowSig[i] ?? '(없음)') + '」 — 조작이 바뀌었으니 이 구간은 다시 찍는다'); }
 const groupOf = r => P.groups.find(g => g.rows.includes(r) || g.before?.includes(r));
 const place = new Map(), firstSeen = new Set();   // 자리 큐 → {cue, g, first(그 큐의 첫 덩이)}
 rec.줄.forEach((w, i) => { if (!w.자리 || place.has(w.자리)) return; const g = groupOf(nowRows[i]); place.set(w.자리, {cue: g.cue, g, first: !firstSeen.has(g.cue)}); firstSeen.add(g.cue); });
 const phOf = new Map();   // ⟦번호⟧(찍을 때 번호) → 지금 구절
 rec.줄.forEach((w, i) => { if (nowRows[i].ph) phOf.set('⟦' + w.n + '⟧', nowRows[i].ph); });
 const T = P.TEXT, from = new Map();
 const chars = (cue, ph, first) => { const i = first ? T[cue].indexOf(ph) : T[cue].indexOf(ph, from.get(cue)); if (i < 0) no('구절 「' + ph + '」이 큐 ' + cue + ' 글에 차례대로 없음'); from.set(cue, first ? i : i + ph.length); return {point_char: Math.max(0, i - 1), commit_char: i + ph.length}; };
 const map = id => id == null ? null : place.get(id)?.cue ?? (T[id] != null ? id : no('닻의 큐 ' + id + '가 자리 큐도 지금 큐도 아님'));
 // 말만 하는 큐: 표에서 그 줄 다음의 덩이(말 · 기다림) 앞에 끼운다 — 그 덩이의 첫 닻(자리 큐 시작 · 기다림 시작) 앞, 다음이 없으면 구간 끝(말 끝 · 구간 끝 닻) 앞
 const talksAt = new Map(), all = P.groups, waits = all.filter(g => g.kind === 'wait');
 all.forEach((g, i) => { if (g.kind !== 'talk') return; const nx = all.slice(i + 1).find(x => x.kind !== 'talk'); const key = !nx || nx.kind === 'end' ? 'end' : nx.kind === 'wait' ? 'wait' + waits.indexOf(nx) : [...place.entries()].find(([, v]) => v.g === nx)?.[0]; (talksAt.get(key) ?? talksAt.set(key, []).get(key)).push(g.cue); });
 const out = [], acts = new Map(), lastHead = new Map();
 let nWait = 0;
 // 말만 하는 큐가 부탁을 보낸 뒤 · 답 기다림 앞이면 늘 말이다 — 녹화(구간 함수)와 같은 쉼(gap 0 · after_speech)을 적는다. 조작이 붙은 늘 말은 녹화가 적은 큐 시작 닻을 그대로 옮긴다.
 const 늘말 = new Set(); { let sent = !!P.prevAsk; for (const g of all) { if (g.kind === 'wait' && !g.term) sent = false; else if (g.kind === 'say' && g.parts?.some(p => p.kind === 'ask')) sent = true; else if (g.kind === 'talk' && sent) 늘말.add(g.cue); } }
 const putTalks = (key, r) => { for (const cue of talksAt.get(key) ?? []) { out.push({kind: 'cue_start', cue, rec: r, ...(늘말.has(cue) ? {gap: 0, after_speech: PAUSE.cue} : {gap: PAUSE.cue})}); acts.set(cue, {id: cue, text: T[cue], time: r}); } talksAt.delete(key); };
 const 끝말 = timing.anchors.findLast(a => a.kind === 'speech_end');
 for (const a of timing.anchors) {
  const pl = place.get(a.cue);
  if (a.kind === 'cue_start' && pl) { putTalks(a.cue, a.rec); if (pl.first) { const {lead, ...b} = a; out.push({...b, cue: pl.cue}); } continue; }
  if (a.kind === 'wait_start') { putTalks('wait' + nWait, a.rec); out.push({...a, cue: map(a.cue), lines: [...(waits[nWait++]?.lines ?? [])]}); continue; }
  if ((a.kind === 'seg_end' || a === 끝말) && talksAt.has('end')) putTalks('end', a.rec);   // 끝말 = 구간의 마지막 말 끝 닻 — 「(말 끝)」 줄이 구간 가운데에 남긴 말 끝에 끼우면 끝에 하는 말이 앞으로 온다(4회차 ie-05a)
  if (!pl) { out.push({...a, cue: map(a.cue)}); continue; }
  if (a.kind === 'speech_end' && !rec.줄.some(w => w.자리 === a.cue && w.구절 === '(말 끝)')) {   // 답을 기다리며 하는 말(늘 말)은 녹화가 자리 큐마다 말 끝을 적는다 — 다음 자리 큐가 같은 큐로 묶이면 말은 아직 끝나지 않았다(남기면 다음 조작이 그 큐의 말이 다 끝날 때까지 밀린다)
   const nx = timing.anchors.slice(timing.anchors.indexOf(a) + 1).find(b => b.kind === 'cue_start');
   if (nx?.after_speech != null && nx.rec - a.rec < 100 && place.get(nx.cue)?.cue === pl.cue) continue;
  }
  if (a.kind === 'first_op') {
   const ph = phOf.get(a.at) ?? no('첫 조작 닻의 자리 구절 ' + a.at + '을 표에서 찾지 못함');
   // 큐의 둘째 덩이부터는 첫 조작 닻을 구절 닻으로 옮기는데, 그 줄이 부탁 줄이면 녹화가 같은 줄(⟦번호⟧)의 구절 닻도 남겼다 — 한 줄은 구절 닻 하나다(둘이면 닻셈이 둘째를 첫째 뒤에서 찾다 멈췄다)
   if (!pl.first && timing.anchors.some(b => b.kind === 'phrase' && b.cue === a.cue && b.phrase === a.at)) continue;
   if (pl.first) out.push({...a, cue: pl.cue, at: ph, ...chars(pl.cue, ph, true)});
   else { const {at: _, pointFrac, commitFrac, pointDelay, commitLead, ...b} = a; out.push({...b, kind: 'phrase', cue: pl.cue, phrase: ph, ...chars(pl.cue, ph, false)}); }
   lastHead.set(a.cue, {first: pl.first, ph, out: out.at(-1)}); continue;
  }
  if (a.kind === 'phrase') {
   if (a.phrase == null) no('구절 없는 닻(phrase null)은 묶지 않는다');
   const ph = phOf.get(a.phrase) ?? no('구절 닻의 자리 구절 ' + a.phrase + '을 표에서 찾지 못함');
   out.push({...a, cue: pl.cue, phrase: ph, ...chars(pl.cue, ph, false)}); lastHead.set(a.cue, {first: false, ph, out: out.at(-1)}); continue;
  }
  if (a.kind === 'piece') { out.push({...a, cue: pl.cue, phrase: phOf.get(a.phrase) ?? no('글 조각 닻의 자리 구절 ' + a.phrase + '을 표에서 찾지 못함')}); continue; }
  if (a.kind === 'commit') {
   if (a.why) { out.push({...a, cue: pl.cue, commit_char: T[pl.cue].length}); continue; }   // 쓰면서 말하기의 보냄 = 그 큐 말 끝 250ms 전(askAlong)
   const h = lastHead.get(a.cue) ?? no('실행 닻 앞에 첫 조작 · 구절 닻이 없음');
   if (h.first) out.push({...a, cue: pl.cue, commit_char: h.out.commit_char});
   else { const {first_op, commitFrac, ...b} = a; out.push({...b, cue: pl.cue, phrase: h.ph, commit_char: h.out.commit_char, lead: 250}); }
   continue;
  }
  out.push({...a, cue: pl.cue});
 }
 if (talksAt.size) putTalks('end', timing.anchors.at(-1)?.rec ?? 0);
 // 구간 첫 큐 앞 쉼(lead)은 첫 큐 시작 닻에 하나
 const lead = timing.anchors.find(a => a.kind === 'cue_start' && a.lead)?.lead;
 const firstStart = out.find(a => a.kind === 'cue_start'); if (lead && firstStart) firstStart.lead = lead;
 // 구간 끝 말 끝 닻(녹화 제어가 마지막 큐로 적는다)은 지금 마지막 큐로
 const order = all.filter(g => g.kind === 'say' || g.kind === 'talk').map(g => g.cue).filter((c, i, x) => x.indexOf(c) === i);
 const lastEnd = out.findLast(b => b.kind === 'speech_end');
 if (lastEnd && timing.anchors.findLast(b => b.kind === 'speech_end')?.cue === timing.actions?.at(-1)?.id) lastEnd.cue = order.at(-1);
 // actions: 큐마다 하나(첫 덩이의 시작 · 실행, 마지막 덩이의 끝)
 for (const a of timing.actions ?? []) {
  const pl = place.get(a.id), cue = pl?.cue ?? map(a.id), cur = acts.get(cue);
  if (!cur) acts.set(cue, {...a, id: cue, text: T[cue], ...(pl && a.actionSentence != null ? {actionSentence: phOf.get(a.actionSentence) ?? a.actionSentence} : {})});
  else if (a.actionEnd != null) cur.actionEnd = a.actionEnd;
 }
 const recue = x => x.cue != null && place.has(x.cue) ? {...x, cue: place.get(x.cue).cue} : x;
 return 화면값맞춤({...timing, anchors: out.map((a, i) => [a, i]).sort((x, y) => x[0].rec - y[0].rec || x[1] - y[1]).map(x => x[0]),
  actions: [...acts.values()].sort((x, y) => order.indexOf(x.id) - order.indexOf(y.id)),
  highlights: (timing.highlights ?? []).map(recue), drawings: 글상자지금(timing.drawings ?? [], P, no).map(recue),
  result: {...timing.result, 단계: {...rec, 모드: '묶음', 표: path.relative(HERE, P.t.file).replace(/\\/g, '/'), 줄: P.rows}, 묶음: {from: take}}}, take);
}
// 다른 화면 값(VP — Neo4j Browser 1536 × 864)으로 찍은 구간의 CSS px 칸(숨긴 강조 · 화살표 이동 · 끝 자리)을 config.json viewport의 CSS px로 옮긴다 — 맞추기 · 얹기 · encode.py는
// 한 화면 값(1920 / config 폭)으로 프레임 px를 센다. 옮기지 않으면 07 wn-01b의 연결 단추 테두리가 프레임에서 135px 왼쪽에 그려지고 얹기가 화살표를 찾지 못했다.
// 화면 값 기록이 없는 take(2026-12-16 전 녹화)는 그대로다. 그림(drawings)은 아직 옮기지 않는다 — 다른 화면 값의 구간에 그림이 있으면 멈춘다.
function 화면값맞춤(t, take) {
 const v = t.viewport, W = CFG.viewport.width;
 if (!v || v.width === W) return t;
 if ((t.drawings ?? []).length) throw new 표오류(take + ': 화면 값 ' + v.width + '로 찍은 구간에 그림이 있다 — 그림 좌표는 아직 옮기지 않는다(단계실행.mjs 화면값맞춤)');
 const k = W / v.width, s = x => typeof x === 'number' ? Math.round(x * k * 100) / 100 : x, xy = o => o && {...o, x: s(o.x), y: s(o.y)};
 return {...t, viewport: CFG.viewport, 찍은화면: v,
  highlights: (t.highlights ?? []).map(h => ({...h, rects: (h.rects ?? []).map(r => r.map(s))})),
  motions: (t.motions ?? []).map(m => ({...xy(m), from: xy(m.from)})), pointerEnd: xy(t.pointerEnd)};
}

// ── 점검: 묶기와 같은 셈을 take 없이 하고, 첫 걸림에서 멈추지 않고 걸린 것을 모두 모은다(촬영도구/고침범위.py가 읽는다) ──
// 내는 것: {take, 구간, 표, 찍은모드, 묶기: '됨' | '안 됨', 다시묶기?, 부탁: [{번호, 같음, 큐, 줄}], 걸림: [{종류, 줄(지금 표 파일의 줄), 찍을때줄(찍을 때 표의 #), 큐(지금 표의 큐), 까닭}]}.
// 걸림의 종류는 넷이다.
//   말 — 다시 찍지 않는다. 표의 큐 · 구절 칸이나 큐 파일을 지금 대본에 맞춰 고친 뒤(또는 그대로) 묶으면 된다: 대본 전 표 · 큐 차례 · 구절이 큐 글에 없음 · 묶지 않은 take ·
//        다시 묶으면 묶은 기록이 달라짐(큐 글 · 구절 · 큐 나눔이 바뀜).
//   조작 — 그 구간을 다시 찍는다: 찍은 줄과 지금 표의 줄이 줄도장에서 다르다(줄을 더하거나 뺀 것 포함 — 다른 줄을 모두 낸다), 지금 표에 그 구간이 없다(구간 나눔이 바뀜).
//   부탁 — Codex에 보낼 글이 바뀌었다: 녹화 때 써 넣은 부탁 글(글 조각 닻의 글을 보냄 닻까지 이은 것)이 지금 부탁 글 파일의 그 번호 글과 다르거나, 부탁 줄의 조각 나눔이 바뀌었다.
//          다시 찍는 범위는 영상 V-13(그 대화의 첫 부탁 구간부터)이라 고침범위.py가 단계표의 새 대화 줄로 셈한다.
//   그 밖 — 이 도구가 가를 수 없는 것(말 없는 take가 아님 · 단계표로 찍은 take가 아님 · 위에 들지 않는 표 오류 · 묶기의 다른 멈춤) — 글을 그대로 옮긴다.
// 묶기는 조작이 같을 때만 실제로 돌려 본다(다르면 묶기가 「다시 찍는다」로 멈추므로). 표 오류는 계획이 단계마다 모은 것까지만 나온다(앞 단계가 틀리면 뒤 단계를 보지 않는다).
const 말걸림 = [/구절 「[^」]*」이 큐 \S+ 글에/, /첫 구절 「/, /표의 큐 차례가 큐 파일/, /큐 \S+가 큐 파일\(/, /큐 \S+가 큐 파일에 없음/, /큐 칸이 빔|구절 칸이 빔|말만 하는 큐에는 구절/,
 /첫 줄의 큐가 〃/, /글이 말 끝까지 다 들어가지 못함/, /다른 큐 파일 \S+에 다른 글로/, /큐 · 구절이 다 차 있지 않음/];
const 부탁걸림 = [/부탁 글 「[^」]*」이 없음/, /끝 글 「[^」]*」이 부탁 글의 남은 자리/, /짝을 이은 글이 부탁 글과/];
const 걸림종류 = why => 말걸림.some(x => x.test(why)) ? '말' : 부탁걸림.some(x => x.test(why)) ? '부탁' : '그 밖';
// 두 도장 목록의 다른 곳(가장 긴 같은 차례를 뺀 나머지) → [{a, b}](a = 찍은 줄 차례 · b = 지금 줄 차례, 한쪽에만 있으면 다른 쪽 null)
function 줄차이(was, now) {
 const n = was.length, m = now.length, L = Array.from({length: n + 1}, () => new Int32Array(m + 1));
 for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = was[i] === now[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
 const out = []; let i = 0, j = 0, A = [], B = [];
 const flush = () => { for (let k = 0; k < Math.max(A.length, B.length); k++) out.push({a: A[k] ?? null, b: B[k] ?? null}); A = []; B = []; };
 while (i < n || j < m) {
  if (i < n && j < m && was[i] === now[j]) { flush(); i++; j++; }
  else if (j < m && (i >= n || L[i][j + 1] >= L[i + 1][j])) B.push(j++);
  else A.push(i++);
 }
 flush();
 return out;
}
export function 점검(timing, t, name, take, 원본 = null) {   // 원본 = 묶은 take면 처음 찍은 take의 {take, timing}(있으면 그것을 묶어 본다)
 const 걸림 = [], put = (종류, 까닭, o = {}) => 걸림.push({종류, 줄: o.줄 ?? null, 찍을때줄: o.찍을때줄 ?? null, 큐: o.큐 ?? null, 까닭});
 const rec = timing.result?.단계, s = t.segs.get(name);
 const out = {take, 구간: name, 표: t.file, 찍은모드: rec?.모드 ?? null, 묶기: '안 됨', 묶은원본: 원본?.take ?? null, 부탁: [], 걸림};
 if (!timing.silent) { put('그 밖', '말 없는 녹화 take가 아님(silent 없음) — 묶기 점검은 말 없이 찍은 take만 한다'); return out; }
 if (!rec || !['대본 전', '대본 뒤', '묶음'].includes(rec.모드)) { put('그 밖', '단계표로 찍은 take가 아님(result.단계.모드 = ' + (rec?.모드 ?? '없음') + ')'); return out; }
 if (rec.구간 !== name) { put('그 밖', '찍은 구간이 ' + rec.구간 + '(점검한 구간 ' + name + ')'); return out; }
 if (!s) { put('조작', '지금 표에 구간 ' + name + '이 없음 — 구간 나눔이 바뀌었으니 다시 찍는다'); return out; }
 const cueOf = new Map(); { let prev = null; for (const r of s.rows) { if (OUT.includes(r.kind)) { cueOf.set(r, null); continue; } prev = r.cue === SAME ? prev : r.cue || null; cueOf.set(r, prev); } }
 const 대상만 = r => { try { return 조작대상(r); } catch (e) { if (e instanceof Error) throw e; return r.대상; } };   // 꼴이 틀린 터미널 기다림 대상은 글 그대로 견준다
 const 도장 = r => [r.단계, 대상만(r), r.모양 ?? '', SPECIAL.includes(r.구절) ? r.구절 : ''].join(' | ');
 // 1. 조작: 찍은 줄 ↔ 지금 표의 줄(말만 하는 줄 빼고) — 다른 줄을 모두
 const was = rec.줄.filter(r => r.단계 !== '말'), nowR = s.rows.filter(r => r.kind !== '말'), now = nowR.map(표줄), W = was.map(도장), N = now.map(도장);
 const 조작같음 = W.length === N.length && W.every((x, i) => x === N[i]);
 for (const {a, b} of 줄차이(W, N)) {
  const w = a == null ? null : was[a], r = b == null ? null : now[b], ask = w?.단계 === '부탁' || r?.단계 === '부탁';
  const what = !w ? '지금 표에 새 줄' : !r ? '찍은 줄이 지금 표에 없음' : w.단계 !== r.단계 ? '단계가 바뀜' : 대상만(w) !== 대상만(r) ? '대상이 바뀜' : (w.모양 ?? '') !== (r.모양 ?? '') ? '모양이 바뀜' : '줄 묶음(〃 · (말 끝) · (말 앞))이 바뀜';
  put(ask ? '부탁' : '조작', what + ' — 찍을 때 「' + (W[a] ?? '(없음)') + '」 / 지금 「' + (N[b] ?? '(없음)') + '」 — ' + (ask ? '부탁 조각 나눔이 바뀌어 다시 써 넣고 보내야 한다' : '이 구간은 다시 찍는다'),
   {줄: b == null ? null : nowR[b].no, 찍을때줄: w?.n ?? null, 큐: b == null ? null : cueOf.get(nowR[b])});
 }
 // 2. 부탁 글: 녹화 때 써 넣은 글(글 조각 닻의 글을 보냄 닻까지 이은 것) ↔ 지금 부탁 글 파일의 그 번호 글
 const recAsks = []; let open = null;
 for (const w of was) {
  if (w.단계 !== '부탁') { open = null; continue; }
  let k; try { k = 단계['부탁'](w.대상); } catch (e) { if (e instanceof Error) throw e; put('그 밖', '찍을 때 표의 부탁 줄 꼴이 틀림 — ' + e, {찍을때줄: w.n}); open = null; continue; }
  if (!open || open.ask !== k.ask) { open = {ask: k.ask}; recAsks.push(open); }
  if (k.upto == null) open = null;
 }
 const sent = []; let buf = null, unread = false;
 for (const x of timing.anchors ?? []) { if (x.kind === 'piece') { if (typeof x.text !== 'string') unread = true; buf = (buf ?? '') + (x.text ?? ''); } else if (x.kind === 'submit' && buf != null) { sent.push(buf); buf = null; } }
 if (recAsks.length && (unread || sent.length !== recAsks.length)) put('그 밖', '녹화 기록에서 보낸 부탁 글을 읽지 못함(글 조각 · 보냄 닻으로 이은 글 ' + sent.length + '개, 찍을 때 표의 부탁 ' + recAsks.length + '개) — 부탁 글이 바뀌었는지 가를 수 없다');
 else if (recAsks.length) {
  let asks = null;
  try { asks = 부탁글(t); } catch (e) { if (!(e instanceof 표오류) && !(e instanceof Error && /asksIn|가이드읽기/.test(e.message))) throw e; put('그 밖', '지금 부탁 글을 읽지 못함 — ' + e.message); }
  if (asks || !t.meta['부탁 글']) recAsks.forEach(({ask}, i) => {
   const row = s.rows.find(r => r.kind === '부탁' && (() => { try { return 단계['부탁'](r.target).ask === ask; } catch { return false; } })()), cur = asks?.[ask];
   const o = {줄: row?.no ?? null, 큐: row ? cueOf.get(row) : null};
   out.부탁.push({번호: ask, 같음: cur === sent[i], ...o});
   if (cur == null) put('부탁', '녹화 때 보낸 부탁 ' + ask + '의 글이 지금 부탁 글 파일에 없음', o);
   else if (cur !== sent[i]) { let k = 0; while (cur[k] === sent[i][k]) k++; put('부탁', '녹화 때 보낸 부탁 ' + ask + ' 글이 지금 부탁 글과 ' + (k + 1) + '번째 글자부터 다름 — 보낸 「…' + sent[i].slice(Math.max(0, k - 12), k + 16) + '…」 / 지금 「…' + cur.slice(Math.max(0, k - 12), k + 16) + '…」', o); }
  });
 }
 // 3. 묶기: 조작이 같을 때만 실제로 묶어 본다(take는 만들지 않는다)
 if (!조작같음) return out;
 const 부탁있음 = 걸림.some(x => x.종류 === '부탁');
 const 옮김 = (why, no = null) => { const 종류 = 걸림종류(why); if (종류 === '부탁' && 부탁있음) return; const r = no == null ? null : s.rows.find(x => x.no === no); put(종류, why, {줄: no, 큐: r ? cueOf.get(r) : null}); };
 let P = null;
 try { P = 계획(t, name); } catch (e) { if (!(e instanceof 표오류)) throw e; for (const L of e.message.split('\n')) { const m = /^[^\n:]*\.md:(\d+): ([\s\S]*)$/.exec(L); 옮김(m ? m[2] : L, m ? Number(m[1]) : null); } }
 if (!P) return out;
 try {
  const b = 원본 ? 묶기(원본.timing, P, 원본.take) : 묶기(timing, P, take);
  out.묶기 = '됨';
  // 묶은 take는 다시 묶은 기록과 견준다(바뀐 것이 없으면 묶기는 같은 기록을 낸다). 대본 큐로 찍은 take는 꼴이 묶은 take와 달라 큐 글만 견준다.
  const 글 = Object.fromEntries((timing.actions ?? []).map(x => [x.id, x.text])), 바뀐 = b.actions.filter(x => 글[x.id] !== x.text).map(x => x.id);
  const 꼴 = x => JSON.stringify([x.anchors, x.actions, x.highlights ?? [], (x.drawings ?? []).map(({file, ...d}) => d), x.result?.단계?.줄]);
  if (rec.모드 === '대본 전') put('말', '묶지 않은 take(대본 전) — `묶기`로 묶은 take를 takes.txt에 쓴다(다시 찍지 않음)');
  else if (rec.모드 === '묶음' ? 꼴(b) !== 꼴(timing) : 바뀐.length || b.actions.length !== (timing.actions ?? []).length) {
   out.다시묶기 = true;
   put('말', '지금 표 · 큐 파일로 다시 묶으면 기록이 달라짐(' + (바뀐.length ? '글이 바뀌거나 새로 생긴 큐 ' + 바뀐.join(' ') : '구절 · 큐 나눔이 바뀜') + ') — ' + (원본 ? '처음 찍은 take ' + 원본.take + '를' : '이 take를') + ' 지금 표로 다시 묶어 takes.txt에 쓴다(다시 찍지 않음)');
  }
 } catch (e) { if (!(e instanceof 표오류)) throw e; 옮김(e.message.replace(/^[^\n]*? → [^\n:]+: /, '')); }
 return out;
}
// 표의 구간마다 새 대화 · 부탁 줄(고침범위.py가 Codex 대화의 경계와 첫 부탁 구간을 셈한다 — 영상 V-13)
export function 표요약(t) {
 return [...t.segs.values()].map(s => ({구간: s.name, 줄: s.line, 페이지: Number(s.meta['페이지']?.v ?? 0), 앞부탁: s.meta['앞 부탁']?.v ?? null,
  새대화: s.rows.filter(r => r.kind === '새 대화').map(r => r.no),
  부탁: s.rows.filter(r => r.kind === '부탁').map(r => { let k = null; try { k = 단계['부탁'](r.target).ask; } catch (e) { if (e instanceof Error) throw e; } return {줄: r.no, 번호: k}; })}));
}

// ── 명령 ──
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
 const [cmd, ...a] = process.argv.slice(2);
 try {
  if (cmd === '검사' && a.length === 1) {
   const [file, only] = a[0].includes('#') ? spec(a[0]) : [path.resolve(a[0]).replace(/\\/g, '/'), null];
   const t = 표읽기(file); let n = 0;
   for (const name of only ? [only] : t.segs.keys()) {
    try {
     const P = await 정의풀기(계획(t, name)), says = P.groups.filter(g => g.kind === 'say');
     console.log('✓ ' + name + ' — ' + P.mode + ' · 줄 ' + P.rows.length + ' · 말 덩이 ' + says.length + ' · ' + (P.mode === '대본 뒤' ? '큐 ' + [...new Set(P.groups.flatMap(g => g.kind === 'wait' ? g.lines : g.kind === 'end' ? [] : [g.cue]))].join(' ') : '자리 큐 ' + says.length) + ' · 부탁 ' + P.aiRequests);
     for (const g of says) for (const p of g.parts) if (p.fit) console.log('    ' + g.cue + ' 부탁 ' + p.ask + ' ' + [...p.text].length + '자 · 조각 ' + p.pairs.length + ' · 말 ' + (p.dur / 1000).toFixed(1) + '초' + (p.est ? '(글자 수 어림)' : '(음성)') + ' · 다 쓴 뒤 남는 말 ' + (p.fit.spare / 1000).toFixed(1) + '초');
    } catch (e) { if (!(e instanceof 표오류)) throw e; n++; console.log('✗ ' + name + '\n    ' + e.message.split('\n').join('\n    ')); }
   }
   process.exit(n ? 1 : 0);
  } else if (cmd === '되살림계획' && a.length >= 1) {   // 화면 없이 계획만: node 단계실행.mjs 되살림계획 <단계표>#<구간> [--기록 <끝화면 폴더>] [--지금 <화면 json>]
   const [file, name] = spec(a[0]), opt = k => { const i = a.indexOf(k); return i > 0 ? a[i + 1] : null; };
   const dir = opt('--기록') ?? WORK + '/_단계/끝화면', P = 계획(표읽기(file), name);
   const recs = Object.fromEntries([...P.t.segs.keys()].map(n => { try { return [n, JSON.parse(fs.readFileSync(dir + '/' + n + '.json', 'utf8'))]; } catch { return [n, null]; } }));
   const now = opt('--지금') ? JSON.parse(fs.readFileSync(opt('--지금'), 'utf8')) : null;
   console.log(name + ' 되살림계획: ' + 계획글(되살림계획(P, n => recs[n], now)).join('\n  '));
  } else if (cmd === '묶기' && a.length === 3) {
   const [take, dest] = a, [file, name] = spec(a[2]), src = WORK + '/' + take, out = WORK + '/' + dest;
   if (take === dest) throw new 표오류('새 take 이름이 원래 take와 같음');
   if (fs.existsSync(out)) throw new 표오류('새 take 폴더가 이미 있음(덮어쓰지 않는다): ' + out);
   if (!fs.existsSync(src + '/timing.json')) throw new 표오류('take 기록이 없음: ' + src + '/timing.json');
   const b = 묶기(JSON.parse(fs.readFileSync(src + '/timing.json', 'utf8')), 계획(표읽기(file), name), take);
   const rel = f => path.relative(out, path.resolve(src, f)).replace(/\\/g, '/');   // 맞춤.py처럼 새 take 폴더에서 본 원래 take의 파일 자리(묶은 take를 다시 묶으면 처음 찍은 take의 파일로 — 새 take가 작업 폴더 바로 아래가 아니어도)
   b.frames = b.frames.map(f => ({...f, file: rel(f.file)}));
   b.textmap = (b.textmap ?? []).map(m => ({...m, file: rel(m.file)}));
   b.drawings = b.drawings.map(d => d.file ? {...d, file: rel(d.file)} : d);
   fs.mkdirSync(out); fs.writeFileSync(out + '/timing.json', JSON.stringify(b, null, 2)); fs.copyFileSync(src + '/end-state.json', out + '/end-state.json');
   const k = x => b.anchors.filter(y => y.kind === x).length;
   console.log(JSON.stringify({묶음: dest, from: take, 구간: name, 큐: b.actions.map(x => x.id), 닻: b.anchors.length, cue_start: k('cue_start'), first_op: k('first_op'), phrase: k('phrase'), commit: k('commit')}));
  } else if (cmd === '점검' && a.length >= 2) {   // take를 만들지 않는다 — 입력(take · 표)이 없거나 꼴이 틀리면 종료 2, 걸림은 결과에 담고 종료 0
   const j = a.indexOf('--json'), jf = j >= 0 ? a[j + 1] : null, args = j >= 0 ? a.filter((_, i) => i !== j && i !== j + 1) : a;
   if ((j >= 0 && !jf) || !args.length || args.length % 2) { console.error('쓰는 법: node 단계실행.mjs 점검 <찍은 take> <단계표>#<구간> [<take> <단계표>#<구간> …] [--json <파일>]'); process.exit(2); }
   const tables = new Map(), items = [];
   try {
    for (let i = 0; i < args.length; i += 2) {
     const take = args[i], [file, name] = spec(args[i + 1]), src = WORK + '/' + take;
     if (!fs.existsSync(src + '/timing.json')) throw new 표오류('take 기록이 없음: ' + src + '/timing.json');
     if (!tables.has(file)) tables.set(file, 표읽기(file));
     const tm = JSON.parse(fs.readFileSync(src + '/timing.json', 'utf8'));
     let 원본 = null;   // 묶은 take는 처음 찍은 take(result.묶음.from을 묶음이 아닐 때까지 따라감)를 묶어 본다 — 묶기 명령은 둘 다 받고, 같은 표면 같은 기록이 나온다
     for (let f = tm.result?.단계?.모드 === '묶음' ? tm.result?.묶음?.from : null, n = 0; f && n < 10; n++) {
      const p = WORK + '/' + f + '/timing.json';
      if (!fs.existsSync(p)) throw new 표오류(take + ': 묶은 take의 원래 take 기록이 없음 — ' + p);
      const x = JSON.parse(fs.readFileSync(p, 'utf8'));
      if (x.result?.단계?.모드 !== '묶음') { 원본 = {take: f, timing: x}; break; }
      f = x.result?.묶음?.from;
     }
     items.push(점검(tm, tables.get(file), name, take, 원본));
    }
   } catch (e) { if (!(e instanceof 표오류)) throw e; console.error(e.message); process.exit(2); }
   const line = JSON.stringify({표요약: Object.fromEntries([...tables].map(([f, t]) => [f, 표요약(t)])), 점검: items});
   if (jf) fs.writeFileSync(jf, line + '\n'); else console.log(line);
  } else { console.error('쓰는 법: node 단계실행.mjs 검사 <단계표>[#<구간>] | 묶기 <찍은 take> <새 take> <단계표>#<구간> | 점검 <찍은 take> <단계표>#<구간> […] [--json <파일>] | 되살림계획 <단계표>#<구간> [--기록 <폴더>] [--지금 <화면 json>]   (녹화 · 리허설: STEPS=<단계표>#<구간> ./run.sh rec|dry <이름> ../단계실행.mjs)'); process.exit(2); }
 } catch (e) { if (!(e instanceof 표오류)) throw e; console.error(e.message); process.exit(1); }
}
