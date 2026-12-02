"""덧그림 — 이미 찍은 웹 VS Code take에서 녹화 때 그린 그림 층(펜 그림 · 글상자 · 강조)을 지우고 바른 그림을 얹은 새 take를 만든다. 다시 찍지 않는다(공통 C-6 「합본에서 화면을 손본다」).
take에는 원본 프레임과 그림 기록(timing.json drawings — 큐 · 시각 · 펜 정의 id · op · ids, highlights — 강조 상자 · 시각, motions — 화살표 이동)이 남아 있으므로, 옛 그림이 떠 있던 자리를
깨끗한 화면으로 덮고 같은 op를 같은 시각(또는 고친 시각)에 새 정의로 다시 그린다.
사용(Git Bash, 이 폴더에서): PYTHONUTF8=1 <py> 덧그림.py <덧그림.json> [--다시] [--나란히 N]
  합성.py는 편 폴더에 덧그림.json이 있으면 굽기전 손질 다음, 굽기 전에 부른다. takes.txt에는 out 이름을 쓴다.
  --나란히 N: 덧그림.json의 칸(take)을 N개씩 따로 프로세스로 함께 만든다(기본 1 — 차례대로). take마다 out 폴더 · 그리는 폴더(_그림) · 브라우저가 따로라 서로 덮어쓰지 않는다.
  이 PC(12코어 · 15.7GB)는 4가 알맞다 — 한 take가 프레임 · 그림 캐시로 1 ~ 1.5GB, 브라우저 0.3GB를 쓴다. 칸마다 출력은 끝난 차례로 [out] 머리를 달아 한꺼번에 찍고, 하나라도 멈추면 다 돈 뒤 멈춘 칸을 대며 멈춘다.
  잠금: out을 만드는 동안 <work>/<out>.잠금(pid · 시작 시각)을 두어, 다른 프로세스가 같은 out을 만들려 하면 멈춘다(같은 take를 두 작업자가 함께 만들어 반쯤 쓰이는 것을 막는다).
  잠금을 둔 프로세스가 이미 없으면(강제로 끈 뒤) 그 잠금을 알리고 걷는다 — 반쯤 쓰인 out은 덧그림.json의 지문 · 쓴 파일 sha256이 맞지 않아 다시 만든다.
  입력(덧그림.json의 그 칸 · 원래 take의 timing.json과 프레임 바이트 · 이 도구와 그리는 쪽 파일 · 그리는 브라우저 판 · 정의 모듈 · 덮개로 쓴 이웃 take 프레임 · 말 시각을 쓰면 그 음성 기록 ·
  말시각 · 편 폴더 HOLDS.json · CUTS.json)이 그대로면 out을 다시 만들지 않고, --다시면 지우고 다시 만든다. 같은 입력에서 늘 같은 바이트가 나온다.
덧그림.json = [{take, out, why, fixes: [fix, …], look?: [ms, …]}] — out은 config.json work 아래 새 take 이름(원래 take는 남긴다), look은 확인 그림에 더 넣을 시각.
  시각은 모두 그 take의 녹화 시계 ms다(timing.json의 drawings · highlights · motions와 같은 시계 — 프레임은 sourceTimestamp × 1000 − start, encode.py와 같은 셈). 녹화를 시작하기 전에 띄운 그림
  (seg 틀이 앞 구간 끝 그림을 다시 띄운 것 — 기록에는 날짜 시각으로 남는다)은 start를 뺀 음수 ms다. 좌표는 프레임 px(1920×1080)다.
  시각을 받는 칸(ops의 t · emph의 from · to)에는 ms 대신 말 시각 {cue, phrase}를 줄 수 있다 — 그 큐의 지금 음성(음성 캐시 <큐>.json)에서 구절이 시작하는 때를 <work>/말시각/<큐>.json
  (말시각.py)으로 재어 take의 그 큐 말 시작에 더하고, 편 폴더 HOLDS.json의 멈춤(그 큐 말 안에서 화면만 멈춘 것)만큼 take 시계로 되돌린다. 구절이 음성에 한 번만 있어야 하고, 말시각이 없거나
  지금 음성과 다른 판이거나, 구절이 빼기(CUTS.json)에 들면 멈춘다.
fix(하나의 꼴 {kind, …}, 적은 차례대로 한다 — 앞 fix가 고친 프레임의 같은 자리를 또 고치면 멈춘다):
  pen   {kind: 'pen', def: '<segs/ 모듈>#<정의 이름>', old?, ops?, note?, emph?, plate?} — 그 take에서 정의 id가 같은 펜 그림의 op(draw · show · ring · trace · unmark · erase · hide)를
        모두 새 정의로 다시 놓는다. 녹화 기록의 ids가 새 정의에 다 있어야 한다(없으면 그리기 전에 멈춘다 — 기록을 그대로 다시 놓을 수 있게 정의를 짠다). ring의 keep은 기록에 없어 녹화 기본값
        (앞 고리를 지움)으로 놓는다. 고리 여백은 정의의 ringPad(칸 사이가 좁은 그림)를 따른다.
        ops = 기록 op 고치기 [{at: 기록 시각, t?: 새 시각, ids?: […], keep?, drop?: true} | {add: op, t, ids?, keep?}] — 시각을 옮기거나(말에 맞춰 앞당기기), 고리 칸을 바꾸거나, 빼거나 더한다.
              at은 기록 시각 ms(녹화 전 op는 음수 — 맞는 op가 없으면 기록 op 목록을 대며 멈춘다).
        note = {from, to, notes, still?}(아래 note와 같은 꼴) — 펜 그림이 떠 있는 동안 바뀌는 글상자를 펜 그림과 한 판에서 함께 다시 놓는다(그림 · 글상자가 겹치거나 그림자가 닿을 때).
              펜 그림과 글상자가 떠 있는 동안이 이어지는 것을 한 번의 삶으로 보고, 덮는 자리는 펜 그림 · 글상자마다 따로 재어 그것이 떠 있는 동안만 덮는다.
        emph = 그림 위 강조 다시 놓기 [{hl?: 기록 강조 시작 ms, from?, to?, shape?, pen?: '칸 id', phrase?, point?: false}] — 그림이 떠 있는 동안 옛 그림 위에서 시작한 강조(녹화의
              c.emph({pen: …}))는 새 그림에서 자리가 바뀌므로, emph를 주지 않으면 멈춘다. emph를 주면 그 강조들을 지우고 emph의 것만 그린다: hl을 주면 그 기록 강조(모양 · 상자 · 시각)를 바탕으로
              from · to(시각) · shape · pen(새 정의의 칸 — 대상으로 잰다)과 phrase(그 칸 글의 구절)를 바꾸고, hl 없이 쓰면 from · to · shape · pen이 다 있어야 한다. 기록 그대로 두려면 {hl}만 쓴다.
              hl이 있고 pen이나 from을 바꾼 것은 그 강조를 짚으러 간 화살표 이동(강조 시작 직전에 끝난 이동)도 새 대상으로 옮긴다(녹화 c.emph의 화살표 자리 — 구절은 그 아래, box · circle은 오른쪽 아래 바깥,
              그 밖은 왼쪽 바깥 — 와 이동 시간 셈). point: false면 화살표는 녹화 그대로 둔다.
        plate = {take, at: ms | 'start' | 'end'} — 덮개를 이 take가 아닌 이웃 take의 프레임으로 쓴다(걷기 전에 녹화가 끝나 걷힌 뒤 프레임이 이 take에 없을 때). 같은 장면이어야 한다 — 아래 검사와
              함께, 이 take의 걷히는 중 마지막 프레임이 「덮개 + 남은 불투명도 × (걷기 직전 그림 − 덮개)」로 설명되는지(남은 차 OTHER_TOL 이하) 본다.
        keep = [[x0, y0, x1, y1], …] — 덮는 자리 안에서 덮지도 새 그림을 얹지도 않고 원래 프레임을 그대로 두는 자리. 옛 그림과 새 그림이 같은 꼴인 자리에 쓴다(06-2 · 07 길잡이는
              판 오른쪽 끝 422가 같아 그 오른쪽 그림자 띠가 같다 — 그 띠 아래 터미널 글이 take 안에서 바뀌어도 그대로 보인다. 옛 판이 더 길던 아래쪽 띠에는 옛 그림자가 옅게 남는다).
        accept = [[x0, y0, x1, y1], …] — 옛 그림 아래에서 마우스 올림 따위로 잠깐 바뀐 작은 자리(Codex 답의 시각 글 · 편집기 스크롤 막대)를 알고 받아들인다. 견주기에서만 빼고
              덮고 얹기는 그대로다(그 자리는 덮개 화면으로 서 있다 — 원래도 옛 판 아래라 보이지 않던 것). 상자 ACCEPT_N개까지, 하나에 ACCEPT_AREA px² 까지. checks에 남는다.
        old = 옛 그림 자리 [x0, y0, x1, y1] — 옛 그림이 새 그림과 떨어진 자리였을 때(그 자리를 덮는 자리에 더한다), 그리고 녹화 전에 띄운 그림의 옛 그림을 찾을 범위(첫 프레임과 걷힌 뒤 프레임의
              다른 점이 take 내내 바뀐 다른 화면과 이어져 한 덩어리가 될 때 — 그 범위 안의 다른 점만 옛 그림으로 본다).
  note  {kind: 'note', from, to, notes: [{lines, title?, at?} | null, …], still?: true, old?, emph?, plate?} — [from, to) 안의 글상자 op(띄우기 · 걷기 — 한 번 띄워 걷기까지)를 차례대로 notes로
        다시 놓는다(null = 걷기 — op 수와 걷기 자리가 기록과 맞아야 한다. 기록에는 줄 수만 있으므로 줄 글은 notes가 정하고, 줄을 더하거나 빼도 된다 — checks의 notes에 기록 줄 수와 새 줄 수를 남긴다).
        still이면 이미 떠 있는 글상자를 바꿀 때 상자를 지웠다 서서히 다시 띄우지 않고 바로 바꾼다.
  cover {kind: 'cover', from, to, box: [x0, y0, x1, y1], clean: ms, over?: {pen: '<모듈>#<이름>', ids: […]} | {mark: {shape, rects: [[x, y, w, h], …], css?: true}}} — [from, to) 동안 box를
        clean 시각의 프레임 같은 자리로 덮는다(엉킨 테두리 · 남은 밑줄 · 툴팁 · 번쩍임). over를 주면 from에 그 펜 그림 일부(show)나 강조 하나(draw.mjs mark — band · underline · circle · box —
        녹화처럼 칠해지며 나타난다. rects는 프레임 px, css: true면 녹화 기록(highlights)의 CSS px 그대로)를 얹는다. 얹은 것은 box 밖에도 그대로 그려진다.
        덮는 동안 box에서 새로 칠해지는 기록 강조는 덮개 위에 강조만 다시 그린다(녹화 상자 · 시각 그대로 — 깜빡인 테두리를 두는 동안 그 안에 쌓이는 밑줄).
  still {kind: 'still', from, to, src: ms} — [from, to)의 프레임을 src 시각의 프레임 한 장으로 바꾼다(0.1~0.3초 깜빡임). 1초를 넘거나 그 앞뒤로 화살표가 움직이면 멈춘다.
그리기: 덧그림.mjs가 녹화 브라우저와 같은 띄우기 값 · 화면 값(config.json viewport — innerWidth 1844 · 배율 1.2497, 실제 픽셀 2304×1296)으로 draw.mjs를 불러 그린다. 판이 서서히 나타나고
  한 획씩 그어지는 움직임까지 녹화와 같은 차례 · 시간으로 찍히고, 그 그림을 2304×1296 판에서 1920×1080으로 줄여(Hamming) 얹는다. 옛 정의로 다시 그려 녹화 프레임과 견준 차는 다 그린 모습에서
  평균 0.4(0~255, JPEG 85로 맞춘 뒤 — r1201-wv01b 45 · 61.9 · 66초)였고, op의 기록 시각과 화면에 나타난 때의 차는 20~50ms라(한두 프레임) 기록 시각에 그대로 놓는다.
  녹화 프레임은 화면이 바뀔 때만 찍혀 있으므로, 새 그림 · 강조 · 옮긴 화살표가 움직이는 동안은 1/30초마다 프레임을 끼워 넣는다(encode.py는 프레임마다 그 sourceTimestamp부터 다음 프레임까지 보인다).
  옛 그림 둘레에서 바뀌던 강조(그 삶 동안 칠해지거나 걷힌 것)는 강조만 따로 다시 그려(녹화 기록의 상자 · 시각 그대로) 덮는 자리 안에서 얹는다 — 덮개에서는 걷어 낸다.
삶 하나의 시각: 첫 op ~ 마지막 걷기(펜 그림 hide · 글상자 걷기). 깨끗한 프레임 = 첫 op보다 LEAD 앞에 떠 있던 프레임(녹화 전에 띄운 그림이면 없다), 걷힌 뒤 프레임 = 마지막 걷기 + FADE 뒤
  프레임 가운데 앞이나 다음 프레임과 그 자리가 같은(걷히는 움직임이 멈춘) 첫 프레임(걷힘이 녹화에서 50ms쯤 늦게 보이기도 해서 — SETTLE개 안에 멈추지 않으면 멈춘다).
  덮개 = 깨끗한 프레임(없으면 걷힌 뒤 프레임 · plate — 그 프레임의 화살표가 덮는 자리에 있으면, 이 take에서 그 자리에 옛 그림도 화살표도 없고 둘레가 덮개와 같은 가장 늦은 프레임에서,
  그런 프레임이 없으면 둘레가 한 빛깔이거나 그 자리 가운데 덮개가 보이는 곳(keep 밖)이 모두 새 판 아래(93% 가림 — 7%만 비친다)일 때 둘레 빛깔로 걷어 낸다).
덮는 자리 R: 옛 그림 자리(op마다 그 op 바로 앞 프레임과 그 op가 다 그려진 뒤 프레임 — 첫 op는 깨끗한 프레임, 녹화 전 op는 take 첫 프레임과 걷힌 뒤 프레임, hide는 걷힌 뒤 프레임 — 이 다른 점을
  16px 칸으로 이은 덩어리 가운데 새 그림의 판 · 상자 자리에 칸이 든 것의 둘레, 판 그림자 끝까지)와 새 그림이 닿는 자리를 합친 둘레. 펜 그림 · 글상자를 함께 놓는 삶은 그림마다 그 그림의 op가
  바꾼 칸(녹화 전에 함께 띄운 그림이 한 덩어리면 칸마다 더 가까운 그림 몫)과 새 그림 자리(덧그림.mjs가 잰 판 · 글상자에서 SHADOW 안, 그린 그림이 닿은 둘레)를 그 그림이 떠 있는 동안만 덮는다.
  cover는 box 그대로다. 걷을 때(hide) 그 밖에서 함께 바뀐 자리는 덧그림.json checks의 hide_elsewhere에 남긴다.
안전 검사(하나라도 걸리면 그 take를 만들지 않고 자리 · 수를 대며 멈춘다):
  - R이 그동안 가만히 있었는지: 깨끗한 프레임과 걷힌 뒤 프레임(cover는 to에 떠 있는 프레임)을 R에서 견줘 한 점이라도 NOISE 넘게 다르면 멈춘다(화살표 · 다시 그리는 강조 자리는 뺀다).
    JPEG은 바뀌지 않은 칸을 같은 바이트로 내므로 바뀌지 않았으면 차가 0이다. 그리고 그 삶의 모든 원래 프레임에서 R 가운데 옛 그림 칸 · 새 그림 판 · 화살표 · 다시 그리는 강조 밖(그림 밖 둘레)이
    덮개와 같아야 한다(그동안 잠깐 바뀐 화면을 덮개가 지우지 않게).
  - 녹화 전에 띄운 그림은 그 아래를 볼 깨끗한 프레임이 없으므로, 더해 옛 그림이 떠 있는 동안의 프레임마다 옛 그림 칸(판 아래 · 그림자 띠 — 판이 93%만 가려 아래가 비친다)이 첫 프레임과 같아야 한다
    (그 프레임 앞에 그 take 안 op가 바꾼 칸 · 화살표 · 강조 · keep 자리와, 옛 그림의 획 · 글자 점(INK — 그림 자체라 다른 화면이 바뀔 때 몇 점씩 흔들린다)은 빼고, UNDER_PTS개 넘게 다를 때 멈춘다) — 그림 아래 화면이 take 내내 가만히 있었는지 본다.
  - 함께 놓는 삶에서 덮개가 어떤 그림이 걷힌 때보다 늦은 프레임이면, 그 그림이 걷힌 때 화면이 덮는 자리에서 덮개와 같아야 한다(그사이 바뀐 화면 — 뒤에 찍힌 터미널 글 — 을 앞당겨 보이지 않게).
  - 덮는 동안 R에 강조가 새로 그려지거나 걷히면 그 강조도 다시 그린다. 글상자가 바뀌면(note · pen의 note로 함께 다시 놓는 것이 아니면) 멈춘다(cover는 from 앞에 그려진 강조가 걷히는 것이 뜻이고,
    새로 칠해지는 강조는 다시 그린다).
  - 화살표: 덮는 동안 화살표가 R에 들어오면(motions로 본 자리) 프레임마다 실제 화살표를 찾아(화살표.py match — 덧그림.mjs가 같은 화면 값으로 그린 화살표 그림과 견줌) 그 점만 원래 프레임에서
    다시 얹는다. 기록 자리 둘레에서 찾지 못하면 그 앞 이동 길을 따라(빠른 긴 이동은 화면이 기록보다 50 ~ 150ms 늦다) · 화면 끝에 반 넘게 걸친 자리까지 다시 찾고, 그래도 못 찾으면 멈춘다.
    깨끗한 프레임에 있던 화살표가 그동안 떠나면 판의 그 자리는 걷힌 뒤 프레임으로 채운다(둘레가 같을 때만). 이동 기록이 없는 take는 화살표가 처음 자리에
    그대로이므로, 새 그림이 닿는 자리에서 찾아 새 그림 위로 다시 얹는다(그 밖이면 덮는 판에 이미 그대로 있다). emph가 화살표 길을 옮기면, 옮긴 길과 원래 길이 다른 동안(바뀐 첫 이동부터 다음
    그대로인 이동이 끝날 때까지, 없으면 take 끝까지) 프레임마다 원래 화살표 자리를 덮개로 지우고(그 둘레가 덮개와 같을 때만) 그린 화살표를 새 자리에 얹는다.
  - 새 그림의 펜 그림 · 글상자 op가 앞 op를 다 그리기 전에 오면(새 정의가 더 오래 그림) 덧그림.mjs가 멈춘다.
나오는 것(out 폴더): timing.json(바꾸지 않은 프레임은 원래 파일 ../<take>/frames/…을 가리키고, 바꾸거나 끼운 프레임만 frames/g<시각 × 10>.jpg — JPEG 95, 같은 그림은 한 파일. emph가 화살표 길을
  옮기면 motions도 옮긴 길로 적는다), end-state.json(원래 그대로), 덧그림.json(입력 · 입력 지문 · 검사 값 · 바꾼 · 끼운 프레임 수 · 쓴 파일 sha256), 덧그림확인.jpg(고친 것마다 위 = 원래,
  아래 = 고친 것 — pen · note는 나타남 · 다 그림 · 고리 · 강조 · 화살표 · 걷힘 직후 · 걷힌 뒤, cover · still은 앞 · 처음 · 가운데 · 끝 · 뒤, 그리고 look). 그리는 중간 파일(_그림/)은 다 쓰고 지운다."""
import hashlib, io, json, math, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
from common import AUDIO, WORK
from 화살표 import gliding, glide_ms, grow, match, ptr_css

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
VW = CFG['viewport']
S = 1920 / VW['width']                                      # 기록의 CSS px → 프레임 px(encode.py VIEW_W와 같은 셈)
CANVAS = (math.ceil(VW['width'] * VW['deviceScaleFactor']), math.ceil(VW['height'] * VW['deviceScaleFactor']))   # 녹화 실제 픽셀 2304×1296 — 프레임은 이것을 줄인 것
FULL = (0, 0, 1920, 1080)
NOISE = 8                                                   # 같은 화면인지 견줄 때 한 점의 차 문턱(0~255)
BLOCK = 16                                                  # 옛 그림 자리를 잴 때 칸 크기(JPEG이 같은 바이트로 내는 단위)
LEAD = 20                                                   # 깨끗한 프레임 = 첫 op보다 이만큼 앞에 떠 있던 프레임(op 기록은 그림이 시작된 뒤 찍힌다)
FADE = 210                                                  # hide · 걷기 · 강조 지움의 서서히 사라짐(draw.mjs 200 · 150ms) + 여유
SETTLE = 40                                                 # 걷힌 뒤 프레임을 찾을 때 볼 프레임 수
INK = 40                                                    # 검사 3에서 옛 그림의 획 · 글자로 보는 차(판 · 그림자는 어두운 바탕과 20 안팎으로만 다르다) — 그 점은 그림 자체라 다른 화면이 바뀔 때 몇 점씩 흔들려 뺀다
UNDER_PTS = 8                                               # 검사 3에서 받는 흩어진 점 수(획 가장자리가 다시 그려질 때의 한두 점) — 아래 글이 바뀌면 판을 비쳐 수십 점이 바뀐다
ACCEPT_N, ACCEPT_AREA = 4, 8192                              # accept 상자 수 · 하나의 넓이 상한(px²)
HL_PAD = 12                                                 # 강조 상자에서 그린 선 · 여백이 나가는 폭(프레임 px)
HL_FADE = 160                                               # 강조가 사라지는 움직임(draw.mjs 150ms) + 여유
SHADOW = 50                                                 # 판 · 글상자 그림자가 닿는 폭(draw.mjs box-shadow 0 8 40) + 여유 — 함께 놓는 삶에서 그림마다 새 자리를 잴 때
OTHER_TOL = 16                                              # 이웃 take 덮개 검사에서 받는 차 — 마지막 프레임을 덮개 + 남은 불투명도 × 그림으로 설명하고 남은 차(두 JPEG의 흔들림)
PTR_ERR = 40                                                # 화살표 찾기에서 받는 RGB 차의 평균(0~255)
PTR_AT = (100, 100)                                         # 화살표 그림을 그리는 자리(CSS px) — 기록 자리에서 그림 왼쪽 위까지의 차를 재는 기준
LINK = 300                                                  # 강조를 짚으러 간 화살표 이동 = 강조 시작 전 이 ms 안에 끝난 이동
STILL_MAX = 1000
CELL = (640, 380)                                           # 확인 그림 한 칸(원래 · 고친 것 한 장씩)의 최대 크기
FONT = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 15)              # 확인 그림의 글씨(이 PC 전용 도구)
_PW = HERE.parent.parent / '포털' / '촬영도구'                # 그리는 브라우저 판(Playwright가 받은 Chromium)도 입력이다 — 판이 바뀌면 그림이 조금 달라진다
TOOL_FILES = [HERE / f for f in ('덧그림.py', '덧그림.mjs', 'draw.mjs', '화살표.py', 'ui.mjs', 'config.json')] + [_PW / 'hl.mjs']
_PW = (_PW / json.loads((_PW / 'config.json').read_text(encoding='utf-8'))['pc' if sys.platform == 'win32' else 'cloud']['playwright']).resolve()
TOOL_FILES += [_PW / 'package.json', _PW.parent / 'playwright-core' / 'browsers.json']
PEN_OPS = ('draw', 'show', 'ring', 'trace', 'unmark', 'erase', 'hide')


def fail(msg):
    sys.exit(f'덧그림 멈춤: {msg}')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def hit(a, b):                                              # 두 상자 (x0, y0, x1, y1)가 겹치는가
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def isect(a, b):                                            # 두 상자의 겹친 자리(겹칠 때만 쓴다)
    return (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))


def inside(a, b):                                           # 상자 a가 b 안에 드는가
    return b[0] <= a[0] and b[1] <= a[1] and a[2] <= b[2] and a[3] <= b[3]


def union(a, b):
    return b if a is None else a if b is None else (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def clip(r, pad=0):
    return (max(0, int(r[0]) - pad), max(0, int(r[1]) - pad), min(1920, int(math.ceil(r[2])) + pad), min(1080, int(math.ceil(r[3])) + pad))


def cells_of(r, pad=1):                                     # 상자가 닿는 JPEG 칸(16px)과 둘레 pad칸 — 칸 하나가 바뀌면 그 칸 안이 함께 흔들린다
    return (max(0, (int(r[0]) // BLOCK - pad) * BLOCK), max(0, (int(r[1]) // BLOCK - pad) * BLOCK),
            min(1920, (int(math.ceil(r[2])) // BLOCK + 1 + pad) * BLOCK), min(1080, (int(math.ceil(r[3])) // BLOCK + 1 + pad) * BLOCK))


def css_box(rects, pad=HL_PAD):                             # 기록 강조 상자(CSS px) → 프레임 px 둘레
    return [clip(((x - 0) * S - pad, y * S - pad, (x + w) * S + pad, (y + h) * S + pad)) for x, y, w, h in rects]


def ms_at(marks, i):                                        # 말 시각 기록에서 글자 자리 i를 말하는 때(segs/lab-common.mjs msAt와 같은 셈)
    k = next(j for j, m in enumerate(marks) if m[0] >= i)
    (i1, t1), (i0, t0) = marks[k], marks[max(0, k - 1)]
    return t1 if i1 == i0 else t0 + (t1 - t0) * (i - i0) / (i1 - i0)


class Take:
    """원래 take — 프레임은 (기록, 시각 ms, 파일 절대 경로)로 시각 차례."""
    def __init__(self, name):
        self.name, self.dir = name, WORK / name
        if not (self.dir / 'timing.json').is_file():
            fail(f'take {name}에 timing.json이 없다: {self.dir}')
        self.raw = (self.dir / 'timing.json').read_bytes()
        self.t = json.loads(self.raw)
        fr = sorted(self.t['frames'], key=lambda f: f['sourceTimestamp'])
        self.frames = [(f, f['sourceTimestamp'] * 1000 - self.t['start'], (self.dir / f['file']).resolve()) for f in fr]
        self.xs = [x for _, x, _ in self.frames]
        self.cache = {}

    def rec_t(self, d):                                     # 그림 기록 시각 → 녹화 시계(녹화 전에 띄운 것은 날짜 시각으로 남아 있다 — start를 빼면 음수)
        return d['time'] - self.t['start'] if d['time'] > self.t['duration'] else d['time']

    def last_le(self, ms):                                  # ms에 떠 있는 프레임(그보다 앞이면 첫 프레임)
        return self.frames[max(0, int(np.searchsorted(self.xs, ms, side='right')) - 1)]

    def first_ge(self, ms):
        i = int(np.searchsorted(self.xs, ms, side='left'))
        return self.frames[i] if i < len(self.frames) else None

    def nxt(self, f):
        i = int(np.searchsorted(self.xs, f[1], side='right'))
        return self.frames[i] if i < len(self.frames) else None

    def img(self, path):
        if path not in self.cache:
            if len(self.cache) > 48:
                self.cache.clear()
            if not path.is_file():
                fail(f'{self.name}: 프레임 파일이 없다 {path}')
            self.cache[path] = np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
        return self.cache[path]


def changed(a, b, box, keep_out=(), mask=None):            # box 안에서 NOISE 넘게 다른 점 — keep_out(상자들)은 빼고, mask(box 크기 bool)가 있으면 그 안만 → (수, 그 둘레)
    x0, y0, x1, y1 = box
    if x1 <= x0 or y1 <= y0:
        return 0, None
    d = np.abs(a[y0:y1, x0:x1] - b[y0:y1, x0:x1]).max(axis=2) > NOISE
    if mask is not None:
        d &= mask
    for k in keep_out:
        d[max(0, k[1] - y0):max(0, k[3] - y0), max(0, k[0] - x0):max(0, k[2] - x0)] = False
    ys, xs = np.nonzero(d)
    return len(ys), ((int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max()) + 1, int(y0 + ys.max()) + 1) if len(ys) else None)


def blobs(a, clean, within=None):
    """a가 clean과 다른 점을 16px 칸으로 모아 네 이웃으로 이은 덩어리들 → [(다른 점의 둘레(점 단위), 칸들의 프레임 px 상자 목록)]. within이 있으면 그 상자 안의 다른 점만 본다."""
    d = np.abs(a - clean).max(axis=2) > 0
    if within is not None:
        m = np.zeros_like(d); m[within[1]:within[3], within[0]:within[2]] = True; d &= m
    gh, gw = math.ceil(1080 / BLOCK), math.ceil(1920 / BLOCK)
    g = np.zeros((gh, gw), bool)
    ys, xs = np.nonzero(d)
    g[ys // BLOCK, xs // BLOCK] = True
    seen, out = np.zeros_like(g), []
    for sy, sx in zip(*np.nonzero(g)):
        if seen[sy, sx]:
            continue
        stack, cy, cx = [(sy, sx)], [], []
        seen[sy, sx] = True
        while stack:
            y, x = stack.pop(); cy.append(y); cx.append(x)
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < gh and 0 <= nx < gw and g[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; stack.append((ny, nx))
        x0, y0, x1, y1 = int(min(cx)) * BLOCK, int(min(cy)) * BLOCK, (int(max(cx)) + 1) * BLOCK, (int(max(cy)) + 1) * BLOCK
        cg = np.zeros(((y1 - y0) // BLOCK, (x1 - x0) // BLOCK), bool)
        cg[np.array(cy) - y0 // BLOCK, np.array(cx) - x0 // BLOCK] = True
        sub = d[y0:y1, x0:x1]
        m = sub & np.kron(cg, np.ones((BLOCK, BLOCK), bool))[:sub.shape[0], :sub.shape[1]]   # 이 덩어리 칸 안의 다른 점만
        py, px = np.nonzero(m)
        out.append(((x0 + int(px.min()), y0 + int(py.min()), x0 + int(px.max()) + 1, y0 + int(py.max()) + 1),
                    [(x * BLOCK, y * BLOCK, (x + 1) * BLOCK, (y + 1) * BLOCK) for y, x in zip(cy, cx)]))
    return out


def rect_sub(r, k):                                         # 상자 r에서 k를 뺀 나머지(겹치지 않는 상자 0 ~ 4개)
    if not hit(r, k):
        return [r]
    out = []
    if r[1] < k[1]:
        out.append((r[0], r[1], r[2], k[1]))
    if k[3] < r[3]:
        out.append((r[0], k[3], r[2], r[3]))
    y0, y1 = max(r[1], k[1]), min(r[3], k[3])
    if r[0] < k[0]:
        out.append((r[0], y0, k[0], y1))
    if k[2] < r[2]:
        out.append((k[2], y0, r[2], y1))
    return [q for q in out if q[2] > q[0] and q[3] > q[1]]


def cell_mask(cells, box):                                  # 칸 목록 → box 크기 bool(칸 안이 True)
    m = np.zeros((box[3] - box[1], box[2] - box[0]), bool)
    for c in cells:
        m[max(0, c[1] - box[1]):max(0, c[3] - box[1]), max(0, c[0] - box[0]):max(0, c[2] - box[0])] = True
    return m


def def_info(ref):                                          # 펜 그림 정의의 id와 칸 id들 — 덧그림.mjs가 모듈을 불러 알려 준다
    file = ref.split('#')[0]
    p = Path(file) if Path(file).is_absolute() else HERE / 'segs' / file
    if '#' not in ref or not p.is_file():
        fail(f"정의는 '<segs/ 모듈>#<정의 이름>'이다 — 모듈 {p}가 없거나 #이 없다: {ref}")
    r = subprocess.run(['node', str(HERE / '덧그림.mjs'), '--정의', ref], cwd=HERE, capture_output=True, text=True, encoding='utf-8')
    info = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None
    if not info:
        fail(f'정의를 읽지 못했다: {ref} {r.stderr[-400:]}')
    return {**info, 'path': p}


class Render:
    """덧그림.mjs로 그린 그림 한 갈래(track) — 시각마다 1920×1080 RGBA(float)를 돌려준다."""
    def __init__(self, root, name):
        m = json.loads((root / f'{name}.json').read_text(encoding='utf-8'))
        self.root, self.samples, self.durs = root, m['samples'], m['durs']
        self.marks, self.cores = m.get('marks', {}), m.get('cores', {})
        self.ts = [s['t'] for s in self.samples]
        self.cache, self.box, self.core, self.amax = {}, None, None, None
        k = 1920 / CANVAS[0]
        layer = bool(self.cores)                            # 펜 그림 · 글상자를 함께 그린 갈래 — 그림마다 닿는 자리를 따로 잴 수 있게 모든 시각의 불투명도 최댓값을 둔다
        for s in self.samples:                              # 그림이 닿는 자리(모든 시각의 합 — 실제 픽셀의 투명하지 않은 둘레를 프레임 px로, 줄일 때 번지는 2px까지)와 반 넘게 가리는 자리(판 · 상자)
            al = Image.open(root / s['file']).getchannel('A')
            if layer:
                a = np.asarray(al)
                self.amax = a.copy() if self.amax is None else np.maximum(self.amax[:a.shape[0], :a.shape[1]], a)
            b, c = al.getbbox(), al.point(lambda v: 255 if v >= 128 else 0).getbbox()
            if b:
                self.box = union(self.box, clip((b[0] * k - 2, b[1] * k - 2, b[2] * k + 2, b[3] * k + 2)))
            if c:
                self.core = union(self.core, clip((c[0] * k, c[1] * k, c[2] * k, c[3] * k)))

    def reach(self, near):                                  # near(프레임 px) 안에서 그림이 닿은(불투명도 > 0) 둘레 — 프레임 px, 줄일 때 번지는 2px까지
        k = CANVAS[0] / 1920
        x0, y0, x1, y1 = (int(near[0] * k), int(near[1] * k), int(math.ceil(near[2] * k)), int(math.ceil(near[3] * k)))
        a = self.amax[y0:y1, x0:x1]
        ys, xs = np.nonzero(a > 0)
        if not len(ys):
            return None
        return clip(((x0 + xs.min()) / k - 2, (y0 + ys.min()) / k - 2, (x0 + xs.max() + 1) / k + 2, (y0 + ys.max() + 1) / k + 2))

    def load(self, file):
        if file not in self.cache:
            if len(self.cache) > 24:
                self.cache.clear()
            im = Image.open(self.root / file).convert('RGBA')
            c = Image.new('RGBA', CANVAS, (0, 0, 0, 0)); c.paste(im, (0, 0))   # 스크린샷은 2303 폭으로 온다 — 녹화처럼 2304 판에 두고 줄여야 자리가 맞는다
            self.cache[file] = np.asarray(c.resize((1920, 1080), Image.HAMMING)).astype(np.float32)
        return self.cache[file]

    def at(self, ms):                                       # ms에 떠 있는 그림 파일(첫 op 앞이면 None)
        i = int(np.searchsorted(self.ts, ms, side='right')) - 1
        return None if i < 0 else self.samples[i]['file']


class Build:
    def __init__(self, entry, folder):
        for k in ('take', 'out', 'fixes'):
            if k not in entry:
                fail(f"덧그림.json 칸에 {k}가 없다: {json.dumps(entry, ensure_ascii=False)[:200]}")
        if entry['out'] == entry['take']:
            fail(f"{entry['take']}: out이 원래 take와 같은 이름이다 — 원래 take는 남긴다")
        self.e, self.src, self.out, self.folder = entry, Take(entry['take']), WORK / entry['out'], folder
        self.v = [{'x': x, 'base': p, 'layers': [], 'orig': f} for f, x, p in self.src.frames]   # 고칠 프레임 목록(시각 차례) — fix가 끼우고 층을 얹는다
        self.plates, self.tracks, self.tracks2, self.tasks, self.defs, self.checks, self.looks = {}, [], [], [], {}, [], []
        self.ptr, self.inputs, self.motions, self.others_t, self.note_lines = None, set(), None, {}, []

    def where(self, what):
        return f"{self.e['take']} {what}"

    # ── 시각 ──
    def when(self, v, what):                                # ms 또는 말 시각 {cue, phrase} → 녹화 시계 ms
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return float(v)
        if not (isinstance(v, dict) and set(v) == {'cue', 'phrase'}):
            fail(self.where(f'{what}: 시각은 ms 수나 말 시각 {{cue, phrase}}다 — {v}'))
        t, cue, ph = self.src.t, v['cue'], v['phrase']
        acts = [a for a in t['actions'] if a['id'] == cue]
        if len(acts) != 1:
            fail(self.where(f'{what}: 말 시각 {v} — 이 take에서 큐 {cue}의 말이 {len(acts)}번이다'))
        a = acts[0]
        vf, mf = AUDIO / f'{cue}.json', WORK / '말시각' / f'{cue}.json'
        if not vf.is_file():
            fail(self.where(f'{what}: 음성 기록이 없다 {vf}'))
        voice = json.loads(vf.read_text(encoding='utf-8'))
        if not mf.is_file():
            fail(self.where(f'{what}: 말 시각 기록이 없다 {mf} — 이 폴더에서 PYTHONUTF8=1 <py> 말시각.py {cue}로 먼저 잰다(글자 비율 어림은 4초까지 틀린다)'))
        m = json.loads(mf.read_text(encoding='utf-8'))
        if (m['text'], m['duration_ms']) != (voice['text'], voice['duration_ms']):
            fail(self.where(f'{what}: 말 시각 기록 {mf}이 지금 음성과 다른 판이다 — 말시각.py {cue}를 다시 돌린다'))
        n = voice['text'].count(ph)
        if n != 1:
            fail(self.where(f'{what}: 구절 「{ph}」이 큐 {cue}의 지금 음성 글에 {n}번 있다 — 한 번만 나오는 구절을 준다'))
        x = a['time'] + ms_at(m['marks'], voice['text'].index(ph))
        self.inputs |= {vf, mf}
        for k in ('HOLDS', 'CUTS'):
            p = self.folder / f'{k}.json'
            rows = [r for r in json.loads(p.read_text(encoding='utf-8')) if r['segment'] == self.e['take']] if p.is_file() else []
            if p.is_file():
                self.inputs.add(p)
            if k == 'HOLDS':                                # 그 큐 말 안에서 화면만 멈춘 자리 — 말은 그대로 흐르므로 take 시계로는 그만큼 앞이다
                for h in sorted(rows, key=lambda r: r['at']):
                    if a['time'] < h['at'] < x:
                        x = max(h['at'], x - h['ms'])
            else:
                for c in rows:
                    if c['from'] <= x < c['to']:
                        fail(self.where(f"{what}: 구절 「{ph}」({x:.0f}ms)이 빼기 [{c['from']}, {c['to']})에 든다 — 그 말은 영상에 없다"))
        return round(x, 1)

    # ── 계획: 그리기 전에 입력을 모두 본다 ──
    def plan(self):
        t = self.src.t
        self.tracks = [{'name': 'pointer', 'kind': 'pointer', 'at': list(PTR_AT)}]
        near = lambda a, b: [round(x, 1) for x in self.src.xs if a < x < b]
        self.near = near
        for n, fx in enumerate(self.e['fixes']):
            k = fx.get('kind')
            if k == 'pen':
                self.plan_pen(fx, near)
            elif k == 'note':
                bad = set(fx) - {'kind', 'from', 'to', 'notes', 'still', 'old', 'emph', 'plate', 'keep', 'accept'}
                if bad:
                    fail(self.where(f'note: 모르는 칸 {sorted(bad)}'))
                life = self.note_ops(fx, 'note')
                self.add_life(f"note@{life[0]['t']:g}", 'note', life, near, {**fx, **self.extra(fx, 'note')})
            elif k == 'cover':
                for f in ('from', 'to', 'box', 'clean'):
                    if f not in fx:
                        fail(self.where(f'cover: {f}가 없다'))
                if not fx['from'] < fx['to']:
                    fail(self.where(f"cover: from < to여야 한다({fx['from']}, {fx['to']})"))
                name, o = None, fx.get('over')
                if o:
                    name = f'c{len(self.tracks)}'
                    if 'pen' in o:
                        info = self.defs.setdefault(o['pen'], def_info(o['pen']))
                        miss = [i for i in (o.get('ids') or []) if i not in info['ids']]
                        if miss or not o.get('ids'):
                            fail(self.where(f"cover over: ids가 없거나 정의에 없다 {miss}"))
                        self.tracks.append({'name': name, 'kind': 'pen', 'def': o['pen'], 'ops': [{'t': fx['from'], 'op': 'show', 'ids': o['ids']}], 'frames': near(fx['from'], fx['to'])})
                    elif 'mark' in o:
                        self.tracks.append({'name': name, 'kind': 'mark', 'ops': [{'t': fx['from'], **o['mark']}], 'frames': near(fx['from'], fx['to'])})
                    else:
                        fail(self.where(f'cover over: pen 또는 mark를 준다: {o}'))
                R, hls = clip(fx['box']), []
                for h in t.get('highlights', []):              # 덮는 동안 그 자리에서 새로 칠해지는 강조 — 덮개 위에 강조만 다시 그린다(녹화 상자 · 시각 그대로)
                    if h.get('start') is not None and h.get('endBy') != '그리지 못함' and fx['from'] < h['start'] < fx['to'] and any(hit(bx, R) for bx in css_box(h.get('rects') or [])):
                        hls.append(h)
                if hls:
                    ops = []
                    for i, h in enumerate(hls):
                        end = h['end'] if h.get('end') is not None else t['duration']
                        ops.append({'t': h['start'], 'k': 'mark', 'id': i, 'shape': h['shape'], 'rects': h['rects'], 'css': True})
                        if end < fx['to']:
                            ops.append({'t': end, 'k': 'unmark', 'id': i})
                    self.tracks.append({'name': f'c{len(self.tracks)}h', 'kind': 'mark', 'ops': sorted(ops, key=lambda o: o['t']), 'frames': near(fx['from'], fx['to'])})
                    fx = {**fx, '_hl': self.tracks[-1]['name'], '_hls': hls}
                self.tasks.append(('cover', fx, name))
            elif k == 'still':
                for f in ('from', 'to', 'src'):
                    if f not in fx:
                        fail(self.where(f'still: {f}가 없다'))
                self.tasks.append(('still', fx, None))
            else:
                fail(self.where(f'모르는 fix 종류 {k} — pen · note · cover · still'))

    def plan_pen(self, fx, near):
        bad = set(fx) - {'kind', 'def', 'old', 'ops', 'note', 'emph', 'plate', 'keep', 'accept'}
        if bad:
            fail(self.where(f'pen: 모르는 칸 {sorted(bad)}'))
        info = self.defs.setdefault(fx.get('def', ''), def_info(fx.get('def', '')))
        fx = {**fx, **self.extra(fx, f"pen 「{info['id']}」")}
        rec = sorted([{'t': self.src.rec_t(d), 'rec': self.src.rec_t(d), 'op': d['op'], 'ids': d.get('ids')} for d in self.src.t['drawings'] if d.get('pen') == info['id']],
                     key=lambda d: d['t'])
        if not rec:
            fail(self.where(f"pen: 그림 기록에 펜 그림 「{info['id']}」이 없다(timing.json drawings)"))
        ops = self.edit(rec, fx.get('ops'), info)
        for d in ops:
            if d['op'] not in PEN_OPS:
                fail(self.where(f"pen 「{info['id']}」 {d['t']:g}ms: 모르는 op {d['op']}"))
            miss = [i for i in (d.get('ids') or []) if i not in info['ids']]
            if miss:
                fail(self.where(f"pen 「{info['id']}」 {d['t']:g}ms {d['op']} {d.get('ids')}: 새 정의({fx['def']})에 없는 칸 {miss} — 기록을 그대로 다시 놓을 수 있게 정의를 짠다"))
            if d['op'] in ('ring', 'trace', 'erase') and not d.get('ids'):
                fail(self.where(f"pen 「{info['id']}」 {d['t']:g}ms {d['op']}: ids가 없다"))
        pen = [{'t': d['t'], 'op': d['op'], 'ids': d.get('ids'), **({'keep': True} if d.get('keep') else {})} for d in ops]
        if 'note' not in fx:                                # 펜 그림만: 걷기마다 삶 하나
            life = []
            for d in pen:
                life.append(d)
                if d['op'] == 'hide':
                    self.add_life(f"pen「{info['id']}」@{life[0]['t']:g}", 'pen', life, near, fx); life = []
            if life:
                if not fx.get('plate'):
                    fail(self.where(f"pen 「{info['id']}」: {life[0]['t']:g}ms부터 그린 그림이 take 끝까지 걷히지 않는다 — 걷힌 뒤 화면이 없어 덮는 자리를 견줄 수 없다(이웃 take 프레임을 plate로 준다)"))
                self.add_life(f"pen「{info['id']}」@{life[0]['t']:g}", 'pen', life, near, fx)
            return
        notes = self.note_ops(fx['note'], 'pen note')     # 펜 그림 + 글상자: 둘 다 걷힐 때까지가 삶 하나
        merged = sorted([{**d, 'k': 'pen'} for d in pen] + [{**d, 'k': 'note'} for d in notes], key=lambda d: d['t'])
        life, on = [], {'pen': False, 'note': False}
        for d in merged:
            life.append(d)
            on[d['k']] = (d['op'] != 'hide' if d['op'] in ('draw', 'show', 'hide') else on['pen']) if d['k'] == 'pen' else 'lines' in d
            if not any(on.values()):
                self.add_life(f"pen「{info['id']}」+글상자@{life[0]['t']:g}", 'layer', life, near, fx); life = []
        if life:
            if not fx.get('plate'):
                fail(self.where(f"pen 「{info['id']}」+글상자: {life[0]['t']:g}ms부터 take 끝까지 걷히지 않는다(이웃 take 프레임을 plate로 준다)"))
            self.add_life(f"pen「{info['id']}」+글상자@{life[0]['t']:g}", 'layer', life, near, fx)

    def extra(self, fx, what):                              # emph 시각(말 시각 포함) · 이웃 take 덮개를 계획 때 풀어 둔다 — 입력 지문에 든다
        acc = fx.get('accept') or []
        if not isinstance(acc, list) or len(acc) > ACCEPT_N or any(not (isinstance(a, list) and len(a) == 4 and a[0] < a[2] and a[1] < a[3]) for a in acc):
            fail(self.where(f'{what}: accept는 [x0, y0, x1, y1] 상자 {ACCEPT_N}개까지의 목록이다 — {acc}'))
        big = [a for a in acc if (a[2] - a[0]) * (a[3] - a[1]) > ACCEPT_AREA]
        if big:
            fail(self.where(f'{what}: accept 상자가 {ACCEPT_AREA}px²보다 넓다 {big} — 작은 자리(시각 글 · 스크롤 막대)만 받아들인다. 넓게 바뀌면 그 take는 덮을 수 없다'))
        out = {'_emph': None, '_plate': self.other_frame(fx['plate'], what) if fx.get('plate') else None, '_accept': [clip(a) for a in acc]}
        emph = fx.get('emph')
        if emph is None:
            return out
        if not isinstance(emph, list):
            fail(self.where(f'{what}: emph는 목록이다'))
        out['_emph'] = []
        for e in emph:
            bad = set(e) - {'hl', 'from', 'to', 'shape', 'pen', 'phrase', 'point'}
            if bad:
                fail(self.where(f'{what} emph {e}: 모르는 칸 {sorted(bad)}'))
            if 'hl' not in e and not all(k in e for k in ('from', 'to', 'shape', 'pen')):
                fail(self.where(f'{what} emph {e}: hl이 없으면 from · to · shape · pen을 다 준다'))
            if 'phrase' in e and 'pen' not in e:
                fail(self.where(f'{what} emph {e}: phrase는 pen과 함께 준다'))
            out['_emph'].append({**e, **{k: self.when(e[k], f'{what} emph {k}') for k in ('from', 'to') if k in e}})
        return out

    def edit(self, rec, edits, info):                       # 기록 op 고치기(ops) — 옮기기 · 칸 바꾸기 · 빼기 · 더하기
        ops = [dict(o) for o in rec]
        listing = lambda: ' · '.join(f"{o['rec']:g} {o['op']}{' ' + ','.join(o['ids']) if o.get('ids') else ''}" for o in rec)
        for e in edits or []:
            what = f"pen 「{info['id']}」 ops {json.dumps(e, ensure_ascii=False)}"
            if 'add' in e:
                bad = set(e) - {'add', 't', 'ids', 'keep'}
                if bad or 't' not in e or e['add'] not in PEN_OPS:
                    fail(self.where(f'{what}: 더하기는 {{add: op, t, ids?, keep?}} — op는 {PEN_OPS}'))
                ops.append({'t': self.when(e['t'], what), 'op': e['add'], 'ids': e.get('ids'), 'keep': e.get('keep', False)})
                continue
            bad = set(e) - {'at', 't', 'ids', 'keep', 'drop'}
            if bad or 'at' not in e:
                fail(self.where(f'{what}: 고치기는 {{at, t?, ids?, keep?, drop?}}'))
            hits = [o for o in ops if 'rec' in o and abs(o['rec'] - e['at']) <= 1]
            if len(hits) != 1:
                fail(self.where(f"{what}: at {e['at']}에 맞는 기록 op가 {len(hits)}개 — 기록 op(녹화 시계 ms, 녹화 전은 음수): {listing()}"))
            o = hits[0]
            if e.get('drop'):
                o['drop'] = True
            if 't' in e:
                o['t'] = self.when(e['t'], what)
            if 'ids' in e:
                o['ids'] = e['ids']
            if 'keep' in e:
                o['keep'] = e['keep']
        return sorted([o for o in ops if not o.get('drop')], key=lambda o: o['t'])

    def note_ops(self, fx, what):                           # 글상자 op 하나(띄워 걷기까지)를 notes로 → 삶의 op 목록
        for f in ('from', 'to', 'notes'):
            if f not in fx:
                fail(self.where(f'{what}: {f}가 없다'))
        ops = sorted([d for d in self.src.t['drawings'] if 'note' in d and fx['from'] <= self.src.rec_t(d) < fx['to']], key=self.src.rec_t)
        rec = [d['note'] for d in ops]
        if len(ops) != len(fx['notes']) or not ops or rec[-1] != 0 or 0 in rec[:-1]:
            fail(self.where(f"{what} [{fx['from']}, {fx['to']}): 글상자 하나를 띄워 걷기까지의 기록과 notes가 하나씩 맞아야 한다 — 기록 {rec}"
                            f"(시각 {[round(self.src.rec_t(d)) for d in ops]}), notes {len(fx['notes'])}개"))
        life = []
        for i, (d, nt) in enumerate(zip(ops, fx['notes'])):
            if (nt is None) != (d['note'] == 0) or (nt is not None and not nt.get('lines')):
                fail(self.where(f"{what} {self.src.rec_t(d):g}ms: 기록은 {'걷기' if d['note'] == 0 else str(d['note']) + '줄 띄우기'}인데 notes[{i}]는 {nt}"))
            if nt is not None and len(nt['lines']) != d['note']:
                self.note_lines.append([round(self.src.rec_t(d)), d['note'], len(nt['lines'])])
            life.append({'t': self.src.rec_t(d), **({'lines': nt['lines'], 'title': nt.get('title'), 'at': nt.get('at')} if nt else {}),
                         **({'still': True} if fx.get('still') and nt and i > 0 else {})})
        return life

    def add_life(self, what, kind, ops, near, fx):
        name = f'g{len(self.tracks)}'
        strip = lambda o: {k: v for k, v in o.items() if k not in ('rec',)}
        tr = {'name': name, 'kind': kind, 'ops': [strip(o) for o in ops], 'frames': near(ops[0]['t'] - 4 * LEAD, ops[-1]['t'] + FADE + 300)}
        if kind in ('pen', 'layer'):
            tr['def'] = fx['def']
        self.tracks.append(tr)
        self.tasks.append(('life', {**fx, '_what': what, '_ops': ops, '_kind': kind}, name))

    # ── 프레임 목록 ──
    def shown(self, ms):
        return self.v[max(0, int(np.searchsorted([q['x'] for q in self.v], ms, side='right')) - 1)]

    def ensure(self, ms):                                   # ms에 프레임이 없으면 그때 떠 있는 프레임을 베껴 끼운다(앞 fix의 층까지)
        xs = [q['x'] for q in self.v]
        i = int(np.searchsorted(xs, ms))
        for j in (i - 1, i):
            if 0 <= j < len(xs) and abs(xs[j] - ms) < 0.05:
                return self.v[j]
        src = self.shown(ms)
        q = {'x': float(ms), 'base': src['base'], 'layers': list(src['layers']), 'orig': None}
        self.v.insert(i, q)
        return q

    def guard(self, frames, box, what):                     # 앞 fix가 같은 프레임의 같은 자리를 고쳤으면 멈춘다
        for q in frames:
            for L in q['layers']:
                if L[0] == 'still' or (L[0] == 'plate' and hit(L[1], box)):
                    fail(self.where(f"{what}: {q['x']:.0f}ms 프레임의 {box} 자리를 앞 fix가 이미 고쳤다 — 겹치는 fix는 하나로 합친다"))

    def others(self, what, a, b, R, kind, skip=()):         # cover: 덮는 동안 R에 강조가 새로 그려지거나 걷히고, 글상자가 바뀌면 멈춘다(skip = 다시 그리는 강조)
        t = self.src.t
        for h in t.get('highlights', []):
            if h.get('start') is None or any(h is k for k in skip):
                continue
            end = h['end'] if h.get('end') is not None else t['duration']
            boxes = [(r[0] * S - 12, r[1] * S - 12, (r[0] + r[2]) * S + 12, (r[1] + r[3]) * S + 12) for r in h.get('rects') or []]
            if not any(hit(bx, R) for bx in boxes):
                continue
            starts, ends = a < h['start'] < b, a < end + FADE and end < b
            if starts or (ends and kind != 'cover'):
                fail(self.where(f"{what}: 덮는 동안({a:.0f} ~ {b:.0f}ms) 그 자리 {R}에 강조({h.get('cue')} {h.get('shape')} {h['start']} ~ {end}ms)가 {'그려진다' if starts else '걷힌다'} — 덮으면 그 강조가 지워지거나 남는다"))
        self.notes_change(what, a, b, kind)

    def notes_change(self, what, a, b, kind):
        if kind not in ('note', 'layer'):
            for d in self.src.t['drawings']:
                if 'note' in d and a < self.src.rec_t(d) < b:
                    fail(self.where(f"{what}: 덮는 동안 글상자가 바뀐다({self.src.rec_t(d):g}ms, {d['note']}줄) — 그 글상자도 함께 다시 놓는다(pen의 note)"))

    # ── 화살표 ──
    def pointer(self, r):
        a = r.load(r.samples[0]['file'])
        ys, xs = np.nonzero(a[..., 3] > 0)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        t = a[y0:y1, x0:x1]
        self.ptr = {'rgb': t[..., :3], 'msk': t[..., 3] >= 0.9 * 255, 'paste': grow(t[..., 3] > 0), 'alpha': t[..., 3:4] / 255,
                    'off': (float(x0) - PTR_AT[0] * S, float(y0) - PTR_AT[1] * S)}

    def guess(self, ms, motions=None):                      # 이동 기록으로 본 화살표 그림 왼쪽 위(프레임 px)
        p = ptr_css(self.src.t if motions is None else {'motions': motions}, ms)
        return (p[0] * S + self.ptr['off'][0], p[1] * S + self.ptr['off'][1])

    def near_R(self, g, win, R):
        h, w = self.ptr['msk'].shape
        return hit((g[0] - win, g[1] - win, g[0] + w + win, g[1] + h + win), R)

    def find(self, img, g, win, what, ms=None, t=None):
        h, w = self.ptr['msk'].shape
        e, x, y = match(img, self.ptr['rgb'], self.ptr['msk'], (g[0] - win, g[1] - win, g[0] + win, g[1] + win))
        if e > PTR_ERR:                                     # 다시 찾기: 빠른 긴 이동은 화면이 기록보다 늦어(50 ~ 150ms) 기록 자리에서 멀다 — 그 앞 길을 따라 넓히고, 화면 끝에 걸친 자리도 본다
            area = (g[0] - win, g[1] - win, g[0] + win, g[1] + win)
            if ms is not None:
                for d in (-200, -150, -100, -50, 40):
                    p = ptr_css(t or self.src.t, ms + d)
                    q = (p[0] * S + self.ptr['off'][0], p[1] * S + self.ptr['off'][1])
                    area = union(area, (q[0] - 40, q[1] - 40, q[0] + 40, q[1] + 40))
            e, x, y = match(img, self.ptr['rgb'], self.ptr['msk'], area, edge=True)
        if e > PTR_ERR:
            fail(self.where(f"{what}: 화살표를 찾지 못했다(기록 자리 ({g[0]:.0f}, {g[1]:.0f}) ±{win} 안 가장 가까운 자리 ({x}, {y}) 차 {e:.1f} > {PTR_ERR})"))
        return (x, y, x + w, y + h), e

    def ptr_at(self, frame, R, what):                       # 원래 프레임 하나에서 R 둘레의 화살표 자리(없으면 None) — 이동 기록이 있는 take만
        if not self.src.t['motions']:
            return None
        g = self.guess(frame[1])
        win = 90 if gliding(self.src.t, frame[1]) else 30
        return self.find(self.src.img(frame[2]), g, win, what, frame[1])[0] if self.near_R(g, win, R) else None

    def ptr_layers(self, frames, R, key, clean, after, over_of, what):
        """덮는 동안(frames) 화살표가 R에 들어오는 프레임마다 화살표를 다시 얹는 층을 정한다. 깨끗한 프레임의 화살표가 떠나면 판의 그 자리를 걷힌 뒤 프레임으로 채운다."""
        P, hits, worst = self.ptr, {}, 0.0
        h, w = P['msk'].shape
        if self.src.t['motions']:
            for q in frames:
                bf = self.src.last_le(q['x'])                # 그 프레임 그림이 찍힌 원래 프레임
                if bf[2] != q['base']:
                    bf = next(f for f in self.src.frames if f[2] == q['base'])
                g = self.guess(bf[1])
                win = 90 if gliding(self.src.t, bf[1]) else 30
                if self.near_R(g, win, R):
                    b, e = self.find(self.src.img(q['base']), g, win, f"{what} {q['x']:.0f}ms", bf[1])
                    if hit(b, R):
                        hits[id(q)] = b; worst = max(worst, e)
            p0 = self.ptr_at(clean, R, f'{what} 깨끗한 프레임')
            p0 = p0 if p0 and hit(p0, R) else None
        else:                                               # 이동이 없는 take — 화살표는 처음 자리에 그대로다. 새 그림이 닿는 자리에서만 찾는다
            area = None
            for q in frames:
                o = over_of(q)
                area = union(area, o[1] if o else None)
            p0 = None
            if area is not None:
                e, x, y = match(self.src.img(clean[2]), P['rgb'], P['msk'], (area[0] - w, area[1] - h, area[2], area[3]))
                if e <= PTR_ERR:
                    p0, worst = (x, y, x + w, y + h), e
                    for q in frames:
                        hits[id(q)] = p0
        if p0 is not None and any(hits.get(id(q)) != p0 for q in frames):   # 깨끗한 프레임의 화살표가 떠난다 — 판의 그 자리를 걷힌 뒤 프레임으로
            gb = clip(p0, 4)
            A, C = self.src.img(after[2]), self.src.img(clean[2])
            pa = self.ptr_at(after, gb, f'{what} 걷힌 뒤 프레임') if after[0] is not None else None
            if pa is not None and hit(pa, gb):
                fail(self.where(f"{what}: 걷힌 뒤 프레임({after[1]:.0f}ms)에도 화살표가 깨끗한 프레임 자리 {p0}에 있다 — 그 자리를 채울 화면이 없다"))
            n, where = changed(C, A, clip(gb, 24), keep_out=[gb] + ([clip(pa, 4)] if pa else []))
            if n:
                fail(self.where(f"{what}: 깨끗한 프레임의 화살표 자리 {p0}를 채울 걷힌 뒤 프레임({after[1]:.0f}ms)이 그 둘레에서 {n}점 다르다({where})"))
            self.plates[key][gb[1]:gb[3], gb[0]:gb[2]] = A[gb[1]:gb[3], gb[0]:gb[2]]
        layers = {}
        for q in frames:
            b = hits.get(id(q))
            if b is None:
                continue
            o = over_of(q)
            x1, y1 = min(b[2], 1920), min(b[3], 1080)        # 화면 끝에 걸친 화살표는 보이는 만큼
            under = o is not None and hit(o[1], b) and bool((o[0][b[1]:y1, b[0]:x1, 3][P['paste'][:y1 - b[1], :x1 - b[0]]] > 0).any())
            if b != p0 or under:
                layers[id(q)] = ('ptr', b)
        return layers, worst, p0

    def keep_out(self, frames, R, what):                    # 견줄 두 프레임에서 화살표 자리
        out = []
        for f in frames:
            if f[0] is None:                                # 이웃 take의 프레임 — 이 take의 이동 기록으로 찾을 수 없다
                continue
            b = self.ptr_at(f, R, what)
            if b:
                out.append(clip(b, 4))
        return out

    def ptr_grid(self, f, R, what):                         # 견줄 때 뺄 화살표 자리(JPEG 칸으로 넓힘 — 그 칸 안이 함께 흔들린다). 찾지 못하면 찾던 범위 전체를 뺀다(빼기만 하므로 넓어도 된다)
        if f[0] is None or not self.src.t['motions']:
            return []
        g = self.guess(f[1])
        win = 90 if gliding(self.src.t, f[1]) else 30
        if not self.near_R(g, win, R):
            return []
        h, w = self.ptr['msk'].shape
        e, x, y = match(self.src.img(f[2]), self.ptr['rgb'], self.ptr['msk'], (g[0] - win, g[1] - win, g[0] + win, g[1] + win))
        if e > PTR_ERR:
            e, x, y = match(self.src.img(f[2]), self.ptr['rgb'], self.ptr['msk'], (g[0] - 3 * win, g[1] - 3 * win, g[0] + 3 * win, g[1] + 3 * win), edge=True)
        return [cells_of((x, y, x + w, y + h))] if e <= PTR_ERR else [cells_of((g[0] - 3 * win, g[1] - 3 * win, g[0] + 3 * win + w, g[1] + 3 * win + h))]

    # ── 고치기 ──
    def settled(self, th, region, what):                    # 걷힌 뒤 프레임: th + FADE 뒤 프레임 가운데, 앞이나 다음 프레임과 그 자리가 같은(걷히는 움직임이 멈춘) 첫 프레임
        src = self.src
        i = int(np.searchsorted(src.xs, th + FADE, side='left'))
        if i >= len(src.frames):
            return None
        same = lambda f, g: changed(src.img(f[2]), src.img(g[2]), region, keep_out=self.keep_out([f, g], region, what))[0] == 0
        for k in range(i, min(i + SETTLE, len(src.frames))):
            f = src.frames[k]
            if k + 1 == len(src.frames) or same(src.frames[k - 1], f) or same(f, src.frames[k + 1]):
                return f
        fail(self.where(f'{what}: 걷기({th:g}ms) 뒤 프레임 {SETTLE}개 안에서 {region} 자리가 멈추지 않는다 — 걷힌 뒤 화면을 고를 수 없다'))

    def others_tk(self, f):                                 # 이웃 take 프레임이면 그 take(아니면 None)
        if f[0] is not None:
            return None
        return next(v for v in self.others_t.values() if any(g[2] == f[2] for g in v.frames))

    def other_frame(self, pl, what):                        # plate: 이웃 take의 프레임 → (None, 시각, 파일)
        if not (isinstance(pl, dict) and set(pl) == {'take', 'at'}):
            fail(self.where(f'{what}: plate는 {{take, at: ms | "start" | "end"}}'))
        o = self.others_t.get(pl['take']) or self.others_t.setdefault(pl['take'], Take(pl['take']))
        f = o.frames[0] if pl['at'] == 'start' else o.frames[-1] if pl['at'] == 'end' else o.last_le(float(pl['at']))
        self.inputs.add(f[2])
        return (None, f[1], f[2])

    def execute(self, renders):
        self.pointer(renders['pointer'])
        for kind, fx, name in self.tasks:
            if kind == 'life':
                self.life(fx, renders[name], name, renders)
            elif kind == 'cover':
                self.cover(fx, renders.get(name), name, renders.get(fx.get('_hl')))
            else:
                self.still(fx)

    def prepare(self, renders):
        """그린 그림(1차)을 보고 삶마다 옛 그림 자리 · 덮는 자리 · 다시 그릴 강조를 정한다 — 강조는 2차로 따로 그린다."""
        self.pointer(renders['pointer'])
        for kind, fx, name in self.tasks:
            if kind == 'life':
                self.measure(fx, renders[name], name)

    def measure(self, fx, r, name):
        what, ops, src, lk = fx['_what'], fx['_ops'], self.src, fx['_kind']
        first = src.frames[0]
        if lk == 'layer':                                   # 그림마다(펜 그림 · 글상자) 따로 — 새 자리는 덧그림.mjs가 잰 판 · 글상자 둘레 + 그림자
            members = []
            for mk, ck in (('pen', 'fig'), ('note', 'note')):
                mo = [o for o in ops if o['k'] == mk]
                if not mo:
                    continue
                core = r.cores.get(ck)
                if not core:
                    fail(self.where(f'{what}: 새 {mk} 그림이 그려지지 않았다'))
                core = clip(core)
                members.append({'k': mk, 'ops': mo, 'core': core, 'box': r.reach(clip((core[0] - SHADOW, core[1] - SHADOW, core[2] + SHADOW, core[3] + SHADOW))) or core})
        else:
            members = [{'k': lk, 'ops': ops, 'core': r.core, 'box': r.box}]
        plate_o = fx.get('_plate')
        for m in members:
            mo = m['ops']
            m['t0'], m['th'] = mo[0]['t'], mo[-1]['t']
            m['pre'] = m['t0'] - LEAD < first[1]
            m['clean'] = None if m['pre'] else src.last_le(m['t0'] - LEAD)
            ends = mo[-1].get('op') == 'hide' or (m['k'] == 'note' and 'lines' not in mo[-1])
            region = clip(union(m['box'], fx.get('old')) if m['box'] else fx.get('old') or FULL)
            m['after'] = (self.settled(m['th'], region, f"{what} {m['k']}") if ends else None) or plate_o
            if m['after'] is None:
                fail(self.where(f"{what} {m['k']}: 걷기({m['th']:g}ms) 뒤에 프레임이 없다 — 이웃 take의 같은 장면 프레임을 plate로 준다"))
        lm = min(members, key=lambda m: m['t0'])
        base = lm['clean'] if lm['clean'] is not None else plate_o or max(members, key=lambda m: m['after'][1])['after']
        legacy = lk != 'layer' and not members[0]['pre'] and plate_o is None and not fx.get('keep')
        # 옛 그림 칸: op마다 그 op가 바꾼 화면(op 바로 앞 프레임 → 그 op가 다 그려진 뒤 · 다음 op 앞 프레임) — 새 판 · 상자 자리(또는 old)에 칸이 든 덩어리만
        old_box = clip(fx['old']) if fx.get('old') else None
        for m in members:                                   # old는 펜 그림 몫(글상자와 함께 놓는 삶에서도)
            m['old'], m['cells'], m['opcells'], m['elsewhere'] = (old_box if m['k'] != 'note' or lk == 'note' else None), [], [], []
        def take(bl, owners, last, opchange):              # opchange = 그 op 시각(이 take 안 op가 바꾼 칸 — 검사 3은 그 뒤 프레임에서만 뺀다) 또는 None
            for b, cells in bl:
                hits = [m for m in owners if (m['core'] and any(hit(c, m['core']) for c in cells)) or (old_box and (m['k'] != 'note' or lk == 'note') and any(hit(c, old_box) for c in cells))]
                if len(hits) > 1:                           # 녹화 전에 함께 띄운 그림들이 이어진 덩어리 — 칸마다 더 가까운 그림 몫
                    for c in cells:
                        dist = lambda m: max(0, m['core'][0] - c[2], c[0] - m['core'][2]) + max(0, m['core'][1] - c[3], c[1] - m['core'][3])
                        mm = min(hits, key=dist)
                        mm['cells'].append(c); mm['old'] = union(mm['old'], c)
                        if opchange is not None:
                            mm['opcells'].append((c, opchange))
                    continue
                for m in hits:
                    m['old'] = union(m['old'], b); m['cells'] += cells
                    if opchange is not None:
                        m['opcells'] += [(c, opchange) for c in cells]
                if not hits and last:
                    members[0]['elsewhere'].append(list(b))  # 걷을 때 다른 곳에서 바뀐 자리 — 옛 그림이 판 밖에 있었다면 여기 보인다(확인 그림과 함께 본다)
        pres = [m for m in members if m['pre']]
        for m in pres:                                      # 녹화 전에 띄운 것: 첫 프레임과 그 그림이 걷힌 뒤 프레임이 다른 점(take 내내 바뀐 다른 화면은 old 범위로 거른다)
            af = m['after']                                 # 그때까지 함께 걷힌 다른 녹화 전 그림과는 칸마다 더 가까운 그림 몫으로 나눈다
            gone = [x for x in pres if x is m or (x['after'][0] is not None and af[0] is not None and x['after'][1] <= af[1])]
            take(blobs(src.img(first[2]), (self.others_tk(af) or src).img(af[2]), within=old_box), gone, False, None)
        for m in members:
            mo = m['ops']
            for i, o in enumerate(mo):
                if o['t'] - LEAD < first[1]:
                    continue
                a0 = m['clean'] if i == 0 else src.last_le(o['t'] - LEAD)
                if i + 1 < len(mo):
                    a1 = src.last_le(min(mo[i + 1]['t'] - LEAD, o['t'] + 2500))
                elif len(members) == 1 or m['after'][0] is None:
                    a1 = m['after']
                else:                                       # 함께 놓는 삶의 걷기: 다른 그림이 바뀌기 전, 이 그림의 걷힘이 끝난 프레임
                    a1 = src.first_ge(o['t'] + FADE + 50) or m['after']
                take(blobs(src.img(a1[2]) if a1[0] is not None else self.others_tk(a1).img(a1[2]), src.img(a0[2])), [m], i + 1 == len(mo) and legacy,
                     o['t'] if (not legacy and i > 0) or m['pre'] else None)
            if m['old'] is None:
                fail(self.where(f"{what} {m['k']}: 새 그림 자리 {m['box']} 둘레에서 옛 그림을 찾지 못했다 — 옛 그림이 다른 자리였으면 fix에 old: [x0, y0, x1, y1]을 준다"))
            m['R'] = clip(union(m['old'], m['box']))
            m['regions'] = [m['R']] if lk != 'layer' else self.merge_cells(m['cells']) + [m['box']]
            for k in [clip(k) for k in fx.get('keep') or []]:   # keep 자리는 덮지도 얹지도 않는다(원래 프레임 그대로)
                m['regions'] = [q for r in m['regions'] for q in rect_sub(r, k)]
        A = {'members': members, 'base': base, 'legacy': legacy, 'plate_o': plate_o, 't0': min(m['t0'] for m in members),
             'w0': (first[1] if any(m['pre'] for m in members) else lm['clean'][1]),
             'w1': max(m['after'][1] if m['after'][0] is not None else src.frames[-1][1] + 1 for m in members)}   # 이웃 take 덮개는 이 take 끝까지
        fx['_A'] = A
        if legacy:                                          # 지금까지의 길(깨끗한 프레임이 있는 펜 그림 · 글상자 하나) — 강조가 바뀌면 멈춘다(아래 life)
            if not self.hl_changes(A, fx):
                return
        A['hl'] = self.hl_plan(A, fx, what, name)

    def merge_cells(self, cells):                           # 칸들을 줄마다 이은 상자들(겹침 없음)
        rows = {}
        for c in set(map(tuple, cells)):
            rows.setdefault(c[1], []).append(c)
        out = []
        for y, cs in sorted(rows.items()):
            cs.sort()
            cur = list(cs[0])
            for c in cs[1:]:
                if c[0] <= cur[2]:
                    cur[2] = max(cur[2], c[2])
                else:
                    out.append(tuple(cur)); cur = list(c)
            out.append(tuple(cur))
        return out

    def hl_changes(self, A, fx):                            # 삶 동안 덮는 자리에서 칠해지거나 걷히는 강조가 있는가
        t = self.src.t
        R = [m['R'] for m in A['members']]
        for h in t.get('highlights', []):
            if h.get('start') is None or h.get('endBy') == '그리지 못함':
                continue
            end = h['end'] if h.get('end') is not None else t['duration']
            if any(hit(b, r) for b in css_box(h.get('rects') or []) for r in R) and (A['w0'] < h['start'] < A['w1'] or A['w0'] < end + HL_FADE and end < A['w1']):
                return True
        return fx.get('_emph') is not None

    def hl_plan(self, A, fx, what, name):
        """다시 그릴 강조: 삶 동안 덮는 자리에서 칠해지거나 걷히는 기록 강조(그대로) + emph(그림 위 강조를 새 대상으로). 화살표가 짚으러 간 이동도 함께 고른다."""
        t, w0, w1 = self.src.t, A['w0'], A['w1']
        R = [m['R'] for m in A['members']]
        oldb = [m['old'] for m in A['members']]
        rec, on_fig = [], []
        for h in t.get('highlights', []):
            if h.get('start') is None or h.get('endBy') == '그리지 못함':
                continue
            end = h['end'] if h.get('end') is not None else t['duration']
            if not any(hit(b, r) for b in css_box(h.get('rects') or []) for r in R):
                continue
            if not (w0 < h['start'] < w1 or w0 < end + HL_FADE and end < w1):
                continue                                    # 삶 내내 그대로 떠 있는 강조는 덮개에 그대로 있다
            c = [((x + w / 2) * S, (y + hh / 2) * S) for x, y, w, hh in h['rects']]
            fig = h['start'] >= A['t0'] and any(o[0] <= cx <= o[2] and o[1] <= cy <= o[3] for cx, cy in c for o in oldb)
            (on_fig if fig else rec).append({**h, 'end': end})
        emph = fx.get('_emph')
        if on_fig and emph is None:
            fail(self.where(f"{what}: 옛 그림 위에서 시작한 강조가 있다 — 새 정의에서 자리가 바뀌므로 emph로 다시 놓는다(기록 그대로면 {{hl: 시작 ms}}): "
                            + ' · '.join(f"{h['cue']} {h['shape']} {h['start']} ~ {h['end']}ms" for h in on_fig)))
        allh = {h['start']: h for h in rec + on_fig}
        marks, links = [], []
        for h in rec:                                       # 기록 그대로(emph가 hl로 고친 것은 빼고)
            if emph and any(e.get('hl') == h['start'] for e in emph):
                continue
            marks.append({'shape': h['shape'], 'rects': h['rects'], 'from': h['start'], 'to': h['end'], 'src': f"기록 {h['cue']} {h['shape']} {h['start']}"})
        for e in emph or []:
            h = None
            if 'hl' in e:
                h = allh.get(e['hl'])
                if h is None:
                    fail(self.where(f"{what} emph {e}: hl {e['hl']}에 맞는 강조가 이 그림 둘레에 없다 — 있는 것: {sorted(allh)}"))
            m = {'shape': e.get('shape') or h['shape'], 'from': e['from'] if 'from' in e else h['start'], 'to': e['to'] if 'to' in e else h['end'],
                 'src': 'emph ' + json.dumps({k: v for k, v in e.items()}, ensure_ascii=False)}
            if 'pen' in e:
                m['target'], m['phrase'] = {'pen': e['pen']}, e.get('phrase')
            else:
                m['rects'] = h['rects']
            if not m['from'] < m['to']:
                fail(self.where(f"{what} emph {e}: from({m['from']:g}) < to({m['to']:g})여야 한다"))
            if h is not None and e.get('point') is not False and t['motions'] and ('pen' in e or 'from' in e):   # 대상이나 시각을 바꾼 강조만 화살표 길을 옮긴다({hl}만이면 녹화 그대로)
                mv = [i for i, mo in enumerate(sorted(t['motions'], key=lambda x: x['start'])) if h['start'] - LINK <= mo['end'] <= h['start'] + 5]
                if mv:
                    links.append({'motion': mv[-1], 'mark': len(marks), 'phrase': m.get('phrase'), 'shape': m['shape']})
            marks.append(m)
        for i, m in enumerate(marks):
            m['id'] = i
        A['links'] = links
        if not marks:
            return []
        ops = []
        for m in marks:                                     # 삶 앞부터 떠 있던 것은 처음부터 다 그린 모습으로
            pre = m['from'] <= w0
            ops.append({'t': w0 if pre else m['from'], 'k': 'mark', 'id': m['id'], 'shape': m['shape'],
                        **({'target': m['target'], 'phrase': m['phrase']} if 'target' in m else {'rects': m['rects'], 'css': True}), **({'still': True} if pre else {})})
            if m['to'] < w1:
                ops.append({'t': m['to'], 'k': 'unmark', 'id': m['id']})
        tr = {'name': f'{name}m', 'kind': 'mark', 'ops': sorted(ops, key=lambda o: o['t']), 'frames': self.near(w0 - 4 * LEAD, w1 + 300)}
        if any('target' in m for m in marks):
            if 'def' not in fx:
                fail(self.where(f'{what}: emph의 pen 대상은 펜 그림 fix에서만 쓴다'))
            tr['def'] = fx['def']
        self.tracks2.append(tr)
        return marks

    def ptr_find(self, take, f, R, what):                   # 어느 take의 프레임 하나에서 R 둘레의 화살표 자리(없으면 None)
        P, h, w = self.ptr, *self.ptr['msk'].shape
        if not take.t['motions']:                           # 이동이 없는 take — 화살표는 처음 자리 그대로다
            e, x, y = match(take.img(f[2]), P['rgb'], P['msk'], (R[0] - w, R[1] - h, R[2], R[3]))
            return (x, y, x + w, y + h) if e <= PTR_ERR else None
        p = ptr_css(take.t, f[1])
        g = (p[0] * S + P['off'][0], p[1] * S + P['off'][1])
        win = 90 if gliding(take.t, f[1]) else 30
        if not self.near_R(g, win, R):
            return None
        return self.find(take.img(f[2]), g, win, f'{what} {take.name} {f[1]:.0f}ms', f[1], take.t)[0]

    def plate_image(self, A, what, key, marks):
        """덮개: 깨끗한 프레임(없으면 걷힌 뒤 프레임 · 이웃 take 프레임). 덮개에 떠 있던, 다시 그리는 강조는 다른 끝 프레임에서 걷어 내고,
        걷힌 뒤 프레임을 덮개로 쓸 때는 그 프레임의 화살표도 걷어 낸다(이 take 첫 프레임에서 그 자리가 옛 그림 밖이면 거기서, 아니면 둘레가 한 빛깔일 때 그 빛깔로)."""
        members, base, src = A['members'], A['base'], self.src
        tk = src if base[0] is not None else next(v for v in self.others_t.values() if any(f[2] == base[2] for f in v.frames))
        img = tk.img(base[2]).astype(np.float32)
        clean_base = any(base is m['clean'] for m in members)
        other = max(members, key=lambda m: m['after'][1])['after'] if clean_base else None
        for m in marks:
            if not (m['from'] <= base[1] <= m['to'] + HL_FADE):
                continue
            box = None
            for b in css_box(m['rects']):
                box = union(box, b)
            box = cells_of(box, 0)
            if other is None or other[0] is None or m['from'] <= other[1] <= m['to'] + HL_FADE:
                fail(self.where(f"{what}: 덮개({base[1]:.0f}ms)에 떠 있는 강조({m['src']})를 걷어 낼 다른 프레임이 없다"))
            img[box[1]:box[3], box[0]:box[2]] = src.img(other[2])[box[1]:box[3], box[0]:box[2]]
        A['patch'] = None
        if clean_base and A.get('links'):                   # 화살표 길을 옮기면 덮개(깨끗한 프레임)의 화살표가 지우는 자리에 남으면 안 된다 — 걷힌 뒤 프레임에서 그 자리를 가져온다
            pb = self.ptr_find(src, base, FULL, f'{what} 덮개')
            if pb is not None:
                gb, ring = cells_of(pb, 0), cells_of(pb, 1)       # 화살표가 닿은 JPEG 칸째 걷고 둘레 한 칸을 견준다(그 칸 안이 함께 흔들린다)
                pa = self.ptr_find(src, other, ring, f'{what} 걷힌 뒤 프레임')
                ko = [gb] + [b for mm in marks if mm['from'] - 10 <= base[1] <= mm['to'] + HL_FADE or mm['from'] - 10 <= other[1] <= mm['to'] + HL_FADE for b in map(cells_of, css_box(mm['rects']))]
                n, where = changed(src.img(base[2]), src.img(other[2]), ring, keep_out=ko)
                if (pa and hit(pa, ring)) or n:
                    fail(self.where(f"{what}: 덮개({base[1]:.0f}ms)의 화살표 {pb}를 걷어 낼 수 없다 — 걷힌 뒤 프레임({other[1]:.0f}ms)에도 화살표가 있거나 둘레가 {n}점 다르다({where})"))
                img[gb[1]:gb[3], gb[0]:gb[2]] = src.img(other[2])[gb[1]:gb[3], gb[0]:gb[2]]
                A['patch'] = {'pointer': list(pb), 'from': f'걷힌 뒤 프레임 {other[1]:.0f}ms'}
        if not clean_base:                                  # 걷힌 뒤(이웃 take) 프레임의 화살표가 덮는 자리에 있으면 걷어 낸다
            R_all = None
            for m in members:
                R_all = union(R_all, m['R'])
            pb = self.ptr_find(tk, base, R_all, f'{what} 덮개')
            if pb is not None and any(hit(cells_of(pb, 0), r) for m in members for r in m['regions']):   # 덮개를 쓰는 자리에 걸릴 때만
                gb, ring = cells_of(pb, 0), cells_of(pb, 1)       # 화살표가 닿은 JPEG 칸째 걷고 둘레 한 칸을 견준다(그 칸 안이 함께 흔들린다)
                B16 = tk.img(base[2])
                under = [m for m in members if any(hit(c, ring) for c in m['cells'])]   # 그 자리에 옛 그림이 있던 그림
                src_f = None
                for f in reversed(src.frames):              # 이 take에서 그 자리에 옛 그림도 화살표도 없고 둘레가 덮개와 같은 가장 늦은 프레임
                    if f[2] == base[2] or any((m['clean'] is None or f[1] > m['t0'] - LEAD) and (m['after'][0] is None or f[1] < m['after'][1]) for m in under):
                        continue
                    fp = self.ptr_find(src, f, ring, f'{what} 덮개 화살표 자리')
                    if fp and hit(fp, ring):
                        continue
                    if changed(src.img(f[2]), B16, ring, keep_out=[gb])[0] == 0:
                        src_f = f
                        break
                if src_f is not None:
                    img[gb[1]:gb[3], gb[0]:gb[2]] = src.img(src_f[2])[gb[1]:gb[3], gb[0]:gb[2]]
                    A['patch'] = {'pointer': list(pb), 'from': f'{src_f[1]:.0f}ms 프레임'}
                else:
                    inner = np.zeros((ring[3] - ring[1], ring[2] - ring[0]), bool)
                    inner[gb[1] - ring[1]:gb[3] - ring[1], gb[0] - ring[0]:gb[2] - ring[0]] = True
                    rg = B16[ring[1]:ring[3], ring[0]:ring[2]][~inner]
                    users = [m for m in members if any(hit(gb, r) for r in m['regions'])]
                    # 덮개가 보이는 자리(regions — keep은 이미 뺐다: keep에는 원래 프레임이 선다)에 걸친 칸이 모두 새 판 아래면 숨는다
                    hidden = bool(users) and all(m['core'] and all(inside(isect(gb, r), m['core']) for r in m['regions'] if hit(gb, r)) for m in users)
                    if (rg.max(axis=0) - rg.min(axis=0)).max() > NOISE and not hidden:   # 새 판 아래(93% 가림)면 둘레 빛깔로 채워도 7%만 비친다
                        fail(self.where(f"{what}: 덮개({base[1]:.0f}ms)의 화살표 {pb}가 덮는 자리 안에 있는데, 이 take에 그 자리를 옛 그림 · 화살표 없이 보인 프레임이 없고 둘레도 한 빛깔이 아니라 걷어 낼 수 없다"
                                        f" — 화살표가 그 자리에 없는 이웃 take 프레임을 plate로 준다"))
                    img[gb[1]:gb[3], gb[0]:gb[2]] = np.median(rg, axis=0)
                    A['patch'] = {'pointer': list(pb), 'from': '둘레 빛깔' + (' — 새 판 아래' if hidden else '')}
        self.plates[key] = img
        return other

    def life(self, fx, r, name, renders):
        """그림 한 번의 삶(첫 op ~ 걷기): 덮는 자리를 검사한 뒤, 그동안의 프레임에 판 · 새 그림 · 강조 · 화살표 층을 얹는다."""
        A, what, ops, src = fx['_A'], fx['_what'], fx['_ops'], self.src
        if A['legacy'] and 'hl' not in A:
            return self.life_legacy(fx, r, name, A)
        members, key = A['members'], f'{name}:plate'
        marks = A.get('hl') or []
        mr = renders.get(f'{name}m') if marks else None
        for m in marks:
            if 'target' in m:
                rc = mr.marks.get(str(m['id']))
                if not rc:
                    fail(self.where(f"{what}: 강조 {m['src']}의 대상을 재지 못했다"))
                m['rects'] = rc
        other = self.plate_image(A, what, key, marks)
        P = self.plates[key]
        P16 = np.rint(P).astype(np.int16)
        first, w0, w1 = src.frames[0], A['w0'], A['w1']
        pre = any(m['pre'] for m in members)
        hl_at = lambda x: [b for m in marks if m['from'] - 10 <= x <= m['to'] + HL_FADE for b in map(cells_of, css_box(m['rects']))]
        keep = [clip(k) for k in fx.get('keep') or []] + (fx.get('_accept') or [])   # accept는 견주기에서만 빠진다(덮고 얹기는 그대로)
        allcells = [cells_of(c, 0) for m in members for c in m['cells']] + keep
        R_all = None
        for m in members:
            R_all = union(R_all, m['R'])
        # 검사 1: 깨끗한 프레임이 있는 그림 — 덮는 자리가 깨끗한 프레임과 걷힌 뒤 프레임에서 같다
        for m in members:
            if m['pre'] or m['after'][0] is None:
                continue
            ko = self.ptr_grid(m['clean'], m['R'], what) + self.ptr_grid(m['after'], m['R'], what) + hl_at(m['clean'][1]) + hl_at(m['after'][1]) + keep
            ko += [cells_of(c, 0) for mm in members if mm is not m for c in mm['cells']]
            n, where = changed(src.img(m['clean'][2]), src.img(m['after'][2]), m['R'], keep_out=ko)
            if n:
                fail(self.where(f"{what} {m['k']}: 덮을 자리 {m['R']}가 그사이 바뀌었다 — 깨끗한 프레임({m['clean'][1]:.0f}ms)과 걷힌 뒤 프레임({m['after'][1]:.0f}ms)이 {n}점 다르다({where})"))
        self.notes_change(what, w0, w1, fx['_kind'])
        # 검사 2: 그 삶의 원래 프레임마다 — 덮는 자리 가운데 옛 그림 칸 · 새 그림 판 · 화살표 · 다시 그리는 강조 밖(그림 밖 둘레)이 덮개와 같다
        n_frame = n_under = 0
        for m in members:
            R = m['R']
            for f in src.frames:
                if not self.alive(m, f[1]):
                    continue
                ko = allcells + ([clip(m['core'])] if m['core'] else []) + self.ptr_grid(f, R, what) + hl_at(f[1])
                if A.get('patch'):
                    ko.append(cells_of(A['patch']['pointer'], 0))
                n, where = changed(src.img(f[2]), P16, R, keep_out=ko)
                if n:
                    fail(self.where(f"{what} {m['k']}: 덮을 자리 {R}의 그림 밖 둘레가 {f[1]:.0f}ms에 덮개({A['base'][1]:.0f}ms)와 {n}점 다르다({where}) — 그동안 바뀐 화면을 덮게 된다"))
                n_frame += 1
            if m['pre']:                                    # 검사 3: 녹화 전에 띄운 그림 — 옛 그림 칸(판 아래 · 그림자 띠)이 떠 있는 동안 첫 프레임과 같다
                F0 = src.img(first[2])
                box = clip(m['old'])
                cm0 = cell_mask(m['cells'], box)
                Af = (self.others_tk(m['after']) or src).img(m['after'][2])
                ink = np.abs(F0[box[1]:box[3], box[0]:box[2]] - Af[box[1]:box[3], box[0]:box[2]]).max(axis=2) > INK   # 옛 그림의 획 · 글자(판만 덮인 바탕과 크게 다른 점)
                for _ in range(3):
                    ink = grow(ink)
                cm0 &= ~ink
                others_ = [cells_of(c, 0) for mm in members if mm is not m for c in mm['cells']] + keep
                for f in src.frames:
                    if f[1] >= m['th'] - LEAD:
                        break
                    cm = cm0.copy()
                    for c, t_op in m['opcells']:            # 그 프레임 앞에 일어난 op가 바꾼 칸만 뺀다
                        if t_op - LEAD <= f[1]:
                            cm &= ~cell_mask([cells_of(c, 0)], box)
                    ko = self.ptr_grid(f, box, what) + self.ptr_grid(first, box, what) + hl_at(f[1]) + hl_at(first[1]) + others_
                    n, where = changed(src.img(f[2]), F0, box, keep_out=ko, mask=cm)
                    if n > UNDER_PTS:
                        fail(self.where(f"{what} {m['k']}: 녹화 전에 띄운 옛 그림 아래 {box}가 {f[1]:.0f}ms에 첫 프레임과 {n}점 다르다({where}) — 그림 아래 화면이 take 안에서 바뀌어 덮을 수 없다"))
                    n_under += 1
        for m in members:                                   # 검사 4: 덮개가 그 그림이 걷힌 때보다 늦은 프레임이면, 그 그림이 걷힌 때 화면이 덮개와 같아야 한다(그사이 바뀐 화면을 앞당겨 보이지 않게)
            af = m['after']
            if af[0] is None or af[2] == A['base'][2] or any(af is mm['clean'] for mm in members):
                continue
            ko = [cells_of(c, 0) for mm in members if mm is not m and self.alive(mm, af[1]) for c in mm['cells']] + self.ptr_grid(af, m['R'], what) + hl_at(af[1]) + keep
            if A.get('patch'):
                ko.append(cells_of(A['patch']['pointer'], 0))
            n, where = changed(src.img(af[2]), P16, m['R'], keep_out=ko)
            if n:
                fail(self.where(f"{what} {m['k']}: 그 그림이 걷힌 때({af[1]:.0f}ms) 화면이 덮개({A['base'][1]:.0f}ms)와 덮는 자리 {m['R']}에서 {n}점 다르다({where}) — "
                                f"걷힌 뒤 그 자리가 바뀌어 덮개가 그때 없던 화면을 보인다"))
        if A['plate_o'] is not None:                        # 이웃 take 덮개가 같은 장면인가: 이 take 마지막 프레임(걷히는 중) = 덮개 + 남은 불투명도 × (걷기 직전 그림 − 덮개)로 설명되는가
            L = src.frames[-1]
            F = src.last_le(max(m['th'] for m in members) - LEAD)
            x0, y0, x1, y1 = R_all
            dl, dfp = (src.img(L[2]) - P16)[y0:y1, x0:x1].astype(np.float32), (src.img(F[2]) - P16)[y0:y1, x0:x1].astype(np.float32)
            ok = np.ones(dl.shape[:2], bool)
            for k in self.ptr_grid(L, R_all, what) + self.ptr_grid(F, R_all, what) + ([cells_of(A['patch']['pointer'], 0)] if A.get('patch') else []):
                ok[max(0, k[1] - y0):max(0, k[3] - y0), max(0, k[0] - x0):max(0, k[2] - x0)] = False
            strong = ok & (np.abs(dfp).max(axis=2) > 40)
            alpha = float((dl[strong] * dfp[strong]).sum() / max(1.0, (dfp[strong] ** 2).sum())) if strong.any() else 0.0
            res = np.abs(dl - alpha * dfp).max(axis=2) * ok
            n = int((res > OTHER_TOL).sum())
            A['plate_fit'] = {'last_ms': round(L[1], 1), 'drawn_ms': round(F[1], 1), 'alpha': round(alpha, 3), 'worst': round(float(res.max()), 1), 'over': n}
            if n:
                ys, xs = np.nonzero(res > OTHER_TOL)
                fail(self.where(f"{what}: 이웃 take 덮개({fx['plate']})가 이 take와 같은 장면이 아니다 — 마지막 프레임({L[1]:.0f}ms, 남은 불투명도 {alpha:.2f})을 덮개 + 걷기 직전 그림으로 설명하지 못하는 점이 "
                                f"{n}개({x0 + xs.min()}, {y0 + ys.min()}) ~ ({x0 + xs.max()}, {y0 + ys.max()}), 가장 큰 차 {res.max():.0f} > {OTHER_TOL}"))
        # 프레임: 새 그림 · 강조 · 옮긴 화살표가 움직이는 동안 끼우고, 그림마다 떠 있는 동안 덮는 자리를 덮는다
        for tr in [r] + ([mr] if mr else []):
            for s in tr.samples:
                if max(w0, first[1]) < s['t'] < w1:
                    self.ensure(s['t'])
        move = self.retarget(A, marks, what) if A.get('links') else None
        if move:
            for mo in move['motions']:
                if move['w0'] <= mo['end'] and mo['start'] < move['w1']:
                    for u in np.arange(mo['start'], mo['end'] + 34, 1000 / 30):
                        if first[1] < u < src.frames[-1][1] + 1:
                            self.ensure(round(float(u), 1))
        lo = w0 - 1 if pre else w0
        frames = [q for q in self.v if lo < q['x'] < w1]
        for m in members:
            self.guard([q for q in frames if self.alive(m, q['x'])], m['R'], what)
        over_of = lambda q: (lambda f: None if f is None else (r.load(f), r.box))(r.at(q['x']))
        if not pre and A['plate_o'] is None:                # 깨끗한 프레임 덮개 — 지금까지와 같은 화살표 길
            ptrs, worst_p, p0 = self.ptr_layers(frames, R_all, key, A['base'], other, over_of, what)
        else:                                               # 걷힌 뒤 · 이웃 take 덮개 — R에 든 화살표는 프레임마다 원래 프레임에서
            ptrs, worst_p, p0 = self.ptr_paste(frames, R_all, what), 0.0, None
        moved = 0
        span = sorted({id(q): q for q in frames + ([q for q in self.v if move['w0'] <= q['x'] < move['w1']] if move else [])}.values(), key=lambda q: q['x'])
        h_, w_ = self.ptr['msk'].shape
        for q in span:
            regs = [b for m in members if self.alive(m, q['x']) for b in m['regions']]
            new_ptr = None
            if move and move['w0'] <= q['x'] < move['w1']:
                bf = src.last_le(q['x'])
                if bf[2] != q['base']:
                    bf = next(f for f in src.frames if f[2] == q['base'])
                b0 = self.find(src.img(q['base']), self.guess(bf[1]), 90 if gliding(src.t, bf[1]) else 30, f"{what} 원래 화살표 {q['x']:.0f}ms", bf[1])[0]
                g2 = self.guess(q['x'], move['motions'])
                b1 = (round(g2[0]), round(g2[1]), round(g2[0]) + w_, round(g2[1]) + h_)
                if b0 != b1:
                    er, ring = cells_of(b0, 0), cells_of(b0, 1)    # 화살표가 닿은 JPEG 칸째 지운다(그 칸 안이 함께 흔들린다) — 둘레 한 칸이 덮개와 같아야 한다
                    k, where = changed(src.img(q['base']), P16, ring, keep_out=[er] + hl_at(q['x']) + regs)
                    if k:
                        fail(self.where(f"{what}: 원래 화살표 자리 {b0}를 지울 덮개가 {q['x']:.0f}ms에 그 둘레에서 {k}점 다르다({where}) — 화살표 길을 옮길 수 없다(그 emph에 point: false)"))
                    regs, new_ptr = regs + [er], b1
                    moved += 1
            if not regs:
                continue
            for b in regs:
                q['layers'].append(('plate', b, key))
            if r.at(q['x']) is not None:
                q['layers'].append(('over', name, r.at(q['x']), regs))
            if mr is not None and mr.at(q['x']) is not None:
                q['layers'].append(('over', f'{name}m', mr.at(q['x']), regs))
            if new_ptr is not None:
                q['layers'].append(('ptrnew', new_ptr))
            elif id(q) in ptrs:
                q['layers'].append(ptrs[id(q)])
        if move:
            move['summary']['frames'] = moved
            self.motions = move['motions']
        self.checks.append({'fix': what, 'members': [{'kind': m['k'], 'R': [int(v) for v in m['R']], 'old': [int(v) for v in m['old']], 'new': [int(v) for v in m['box']] if m['box'] else None, 'pre': m['pre'],
                                                      'clean_ms': round(m['clean'][1], 1) if m['clean'] else None, 'after_ms': round(m['after'][1], 1), 'regions': len(m['regions'])} for m in members],
                            'plate': {'ms': round(A['base'][1], 1), 'take': fx['plate']['take'] if A['plate_o'] else self.e['take'], 'patch': A.get('patch'), 'fit': A.get('plate_fit')},
                            **({'accept': [list(a) for a in fx['_accept']]} if fx.get('_accept') else {}),
                            'frames': len(frames), 'checked_frames': n_frame, 'checked_under': n_under,
                            'ops': [[o['t'], o.get('op') or ('걷기' if 'lines' not in o else f"{len(o['lines'])}줄"), d] for o, d in zip(ops, r.durs)],
                            'marks': [{'src': m['src'], 'shape': m['shape'], 'from': m['from'], 'to': m['to']} for m in marks],
                            'pointer_at_clean': list(p0) if p0 else None, 'pointer_pasted': len(ptrs), 'pointer_worst': round(worst_p, 1), 'pointer_moved': move['summary'] if move else None})
        crop = clip(R_all, 30)
        self.looks.append((f'{what} 나타남', max(ops[0]['t'], first[1]) + 120, crop))
        for o, d in zip(ops, r.durs):
            if o.get('op') in ('ring', 'trace'):
                self.looks.append((f"{what} {o['op']} {','.join(o.get('ids') or [])}", max(o['t'] + d, first[1] + 1), crop))
        drawn = [(o, d) for o, d in zip(ops, r.durs) if o.get('op') in ('draw', 'show') or 'lines' in o]
        for o, d in (drawn[:1] + drawn[-1:] if len(drawn) > 1 else drawn):
            self.looks.append((f"{what} {o.get('op') or '글상자'} {','.join(o.get('ids') or [])} 다 그림", max(o['t'] + d, first[1] + 1), crop))
        for m in marks:
            if m['from'] > w0:
                self.looks.append((f"{what} 강조 {m['shape']} {m.get('phrase') or ''}", m['from'] + 400, clip(union(crop, cells_of(css_box(m['rects'])[0], 3)))))
        if move:
            for mo in move['motions']:
                if move['w0'] <= mo['start'] < move['w1']:
                    self.looks.append((f"{what} 화살표 {mo['start']:.0f}", mo['end'] + 1, clip(union(crop, (mo['x'] * S - 60, mo['y'] * S - 60, mo['x'] * S + 60, mo['y'] * S + 60)))))
        th = max(m['th'] for m in members)
        self.looks += [(f'{what} 걷힘 직후', th + 60, crop), (f'{what} 걷힌 뒤', min(w1 + 1, src.frames[-1][1]), crop)]

    def alive(self, m, x):                                  # 그 그림(펜 그림 · 글상자)이 덮는 자리를 쓰는 때
        lo = m['clean'][1] if m['clean'] is not None else self.src.frames[0][1] - 1
        return lo < x < m['after'][1] if m['after'][0] is not None else lo < x

    def ptr_paste(self, frames, R, what):                   # 덮개가 이 take의 깨끗한 프레임이 아닐 때: R에 든 화살표는 프레임마다 원래 프레임에서 다시 얹는다
        out = {}
        for q in frames:
            bf = self.src.last_le(q['x'])
            if bf[2] != q['base']:
                bf = next(f for f in self.src.frames if f[2] == q['base'])
            b = self.ptr_find(self.src, bf, R, f"{what} {q['x']:.0f}ms")
            if b is not None and hit(b, R):
                out[id(q)] = ('ptr', b)
        return out

    # ── 화살표 길 옮기기(emph가 강조 대상을 바꿀 때) ──
    def retarget(self, A, marks, what):
        t = self.src.t
        M = sorted(t['motions'], key=lambda m: m['start'])
        new = [dict(m, **{'from': dict(m['from'])}) for m in M]
        changed_i = []
        for ln in A['links']:
            mk = marks[ln['mark']]
            x, y, w, h = mk['rects'][0]
            dest = {'x': x + w / 2, 'y': y + h + 6} if ln['phrase'] else {'x': x + w + 9, 'y': y + h + 9} if ln['shape'] in ('box', 'circle') else {'x': max(4, x - 26), 'y': y + h / 2 - 6}
            i = ln['motion']
            new[i]['x'], new[i]['y'] = dest['x'], dest['y']
            new[i]['end'] = mk['from'] - 2
            changed_i.append(i)
        last, conv = max(changed_i), None
        for i in range(min(changed_i), len(new)):           # 바뀐 이동부터 길을 다시 잇는다 — 시작 자리 · 걸리는 시간(ui.mjs 셈)은 앞 이동이 끝난 자리에서
            prev = (new[i - 1]['x'], new[i - 1]['y']) if i > 0 else (M[0]['from']['x'], M[0]['from']['y'])
            new[i]['from'] = {'x': prev[0], 'y': prev[1]}
            ms = glide_ms(math.hypot(new[i]['x'] - prev[0], new[i]['y'] - prev[1]))
            new[i]['planned_ms'], new[i]['start'] = ms, new[i]['end'] - ms
            if i > 0 and new[i]['start'] < new[i - 1]['end']:
                fail(self.where(f"{what}: 옮긴 화살표 이동({new[i]['start']:.0f} ~ {new[i]['end']:.0f}ms)이 앞 이동({new[i - 1]['end']:.0f}ms 끝)과 겹친다 — 강조 시각을 늦춘다"))
            if i > last:
                conv = new[i]['end']                        # 원래 길로 돌아온다(이 이동 끝 자리는 원래와 같다)
                break
        w0 = min(min(M[i]['start'], new[i]['start']) for i in changed_i)
        w1 = conv if conv is not None else self.src.frames[-1][1] + 1
        return {'motions': new, 'w0': w0, 'w1': w1, 'summary': {'moved': [[round(M[i]['start']), round(new[i]['start']), round(new[i]['end']), [round(new[i]['x'], 1), round(new[i]['y'], 1)]] for i in changed_i],
                                                                'window': [round(w0), round(w1)]}}

    def life_legacy(self, fx, r, name, A):
        """깨끗한 프레임이 있는 펜 그림 · 글상자 하나 — 지금까지와 같은 길(같은 입력에서 같은 바이트)."""
        what, ops, src = fx['_what'], fx['_ops'], self.src
        m = A['members'][0]
        t0, th = ops[0]['t'], ops[-1]['t']
        clean, after, old, elsewhere = m['clean'], m['after'], m['old'], m['elsewhere']
        C = src.img(clean[2])
        R = m['R']
        acc = fx.get('_accept') or []
        n, where = changed(C, src.img(after[2]), R, keep_out=self.keep_out([clean, after], R, what) + acc)
        if n:
            fail(self.where(f'{what}: 덮을 자리 {R}가 그사이 바뀌었다 — 깨끗한 프레임({clean[1]:.0f}ms)과 걷힌 뒤 프레임({after[1]:.0f}ms)이 {n}점 다르다({where})'))
        self.notes_change(what, clean[1], after[1], fx['kind'])
        key = f'{name}:plate'
        self.plates[key] = C.astype(np.float32)
        P16 = C
        checked = 0
        for f in src.frames:                                # 그 삶의 원래 프레임마다 그림 밖 둘레가 덮개와 같다
            if clean[1] < f[1] < after[1]:
                ko = [cells_of(c, 0) for c in m['cells']] + ([clip(m['core'])] if m['core'] else []) + self.ptr_grid(f, R, what) + acc
                k, w = changed(src.img(f[2]), P16, R, keep_out=ko)
                if k:
                    fail(self.where(f"{what}: 덮을 자리 {R}의 그림 밖 둘레가 {f[1]:.0f}ms에 깨끗한 프레임({clean[1]:.0f}ms)과 {k}점 다르다({w}) — 그동안 바뀐 화면을 덮게 된다"))
                checked += 1
        for s in r.samples:                                 # 새 그림이 움직이는 동안 끼울 프레임
            if clean[1] < s['t'] < after[1]:
                self.ensure(s['t'])
        frames = [q for q in self.v if clean[1] < q['x'] < after[1]]
        self.guard(frames, R, what)
        over_of = lambda q: (lambda f: None if f is None else (r.load(f), r.box))(r.at(q['x']))
        ptrs, worst, p0 = self.ptr_layers(frames, R, key, clean, after, over_of, what)
        for q in frames:
            q['layers'].append(('plate', R, key))
            if r.at(q['x']) is not None:
                q['layers'].append(('over', name, r.at(q['x']), [R]))
            if id(q) in ptrs:
                q['layers'].append(ptrs[id(q)])
        self.checks.append({'fix': what, 'R': list(R), 'old': list(old), 'new': list(r.box) if r.box else None, 'hide_elsewhere': elsewhere, 'clean_ms': round(clean[1], 1), 'after_ms': round(after[1], 1),
                            **({'accept': [list(a) for a in acc]} if acc else {}),
                            'frames': len(frames), 'checked_frames': checked, 'ops': [[o['t'], o.get('op') or ('걷기' if 'lines' not in o else f"{len(o['lines'])}줄"), d] for o, d in zip(ops, r.durs)],
                            'pointer_at_clean': list(p0) if p0 else None, 'pointer_pasted': len(ptrs), 'pointer_worst': round(worst, 1)})
        crop = clip(R, 30)
        self.looks.append((f'{what} 나타남', t0 + 120, crop))
        for o, d in zip(ops, r.durs):
            if o.get('op') in ('ring', 'trace'):
                self.looks.append((f"{what} {o['op']} {','.join(o.get('ids') or [])}", o['t'] + d, crop))
        drawn = [(o, d) for o, d in zip(ops, r.durs) if o.get('op') in ('draw', 'show') or 'lines' in o]
        for o, d in (drawn[:1] + drawn[-1:] if len(drawn) > 1 else drawn):
            self.looks.append((f"{what} {o.get('op') or '글상자'} {','.join(o.get('ids') or [])} 다 그림", o['t'] + d, crop))
        self.looks += [(f'{what} 걷힘 직후', th + 60, crop), (f'{what} 걷힌 뒤', after[1] + 1, crop)]

    def cover(self, fx, r, name, hr=None):
        a, b, R = fx['from'], fx['to'], clip(fx['box'])
        what = f"cover {list(R)} [{a}, {b})"
        src = self.src
        clean, end = src.last_le(fx['clean']), src.last_le(b)
        C = src.img(clean[2])
        hls = fx.get('_hls') or []
        hko = [cells_of(bx, 0) for h in hls if h['start'] - 10 <= end[1] <= (h['end'] if h.get('end') is not None else src.t['duration']) + HL_FADE for bx in css_box(h['rects'])]
        n, where = changed(C, src.img(end[2]), R, keep_out=self.keep_out([clean, end], R, what) + hko)
        if n:
            fail(self.where(f'{what}: 덮을 자리가 clean 프레임({clean[1]:.0f}ms)과 to에 떠 있는 프레임({end[1]:.0f}ms)에서 {n}점 다르다({where}) — 그사이 바뀐 화면을 덮게 된다'))
        self.others(what, a, b, R, 'cover', skip=hls)
        key = f'cover{a}:plate'
        self.plates[key] = C.astype(np.float32)
        self.ensure(a); self.ensure(b)                      # to부터는 원래대로 — 그때 떠 있던 프레임을 to에 다시 둔다
        for tr in (r, hr):
            if tr:
                for s in tr.samples:
                    if a < s['t'] < b:
                        self.ensure(s['t'])
        frames = [q for q in self.v if a <= q['x'] < b]
        self.guard(frames, R, what)
        over_of = (lambda q: (lambda f: None if f is None else (r.load(f), r.box))(r.at(q['x']))) if r else (lambda q: None)
        ptrs, worst, p0 = self.ptr_layers(frames, R, key, clean, end, over_of, what)
        for q in frames:
            q['layers'].append(('plate', R, key))
            if r and r.at(q['x']) is not None:
                q['layers'].append(('over', name, r.at(q['x']), None))
            if hr and hr.at(q['x']) is not None:              # 덮는 동안 칠해진 강조(덮는 자리 안만 — 밖은 원래 프레임에 있다)
                q['layers'].append(('over', fx['_hl'], hr.at(q['x']), [R]))
            if id(q) in ptrs:
                q['layers'].append(ptrs[id(q)])
        self.checks.append({'fix': what, 'R': list(R), 'clean_ms': round(clean[1], 1), 'to_frame_ms': round(end[1], 1), 'frames': len(frames),
                            'pointer_pasted': len(ptrs), 'pointer_worst': round(worst, 1), **({'redrawn': [f"{h['cue']} {h['shape']} {h['start']}" for h in hls]} if hls else {})})
        crop = clip(union(R, r.box) if r and r.box else R, 70)
        self.looks += [(f'{what} 앞', a - 1, crop), (f'{what} 처음', a + 1, crop), (f'{what} 가운데', (a + b) / 2, crop), (f'{what} 끝', b - 1, crop), (f'{what} 뒤', b + 1, crop)]

    def still(self, fx):
        a, b = fx['from'], fx['to']
        what = f"still [{a}, {b}) ← {fx['src']}"
        if not 0 < b - a <= STILL_MAX:
            fail(self.where(f'{what}: 길이가 0보다 크고 {STILL_MAX}ms 이하여야 한다 — 그보다 길면 화면이 서 있는 것이 보인다(멈춰 늘리기는 encode.py HOLDS)'))
        lo, hi = min(a, fx['src']), max(b, fx['src'])
        for m in self.src.t['motions']:
            if m['start'] < hi and m['end'] > lo - 50:
                fail(self.where(f"{what}: 그 앞뒤({lo} ~ {hi}ms)에 화살표가 움직인다({m['start']} ~ {m['end']}ms) — 한 장으로 세우면 화살표가 뛴다"))
        sq = self.shown(fx['src'])
        base, layers = sq['base'], list(sq['layers'])
        self.ensure(a); self.ensure(b)
        frames = [q for q in self.v if a <= q['x'] < b]
        self.guard(frames, FULL, what)
        img = self.src.img(base)
        before, end = self.src.last_le(a - 0.1), self.src.last_le(b)
        nb, wb = changed(img, self.src.img(before[2]), FULL)
        na, wa = changed(img, self.src.img(end[2]), FULL)
        for q in frames:
            q['base'], q['layers'] = base, layers + [('still', fx['src'])]
        self.checks.append({'fix': what, 'frames': len(frames), 'src_frame_ms': round(self.src.last_le(fx['src'])[1], 1),
                            'src_vs_before': [nb, wb], 'src_vs_to': [na, wa]})
        crop = clip(union(wb, wa) or (760, 340, 1160, 740), 90)
        self.looks += [(f'{what} 앞', a - 1, crop), (f'{what} 처음', a + 1, crop), (f'{what} 가운데', (a + b) / 2, crop), (f'{what} 끝', b - 1, crop), (f'{what} 뒤', b + 1, crop)]

    # ── 쓰기 ──
    def compose(self, q, renders):
        a = self.src.img(q['base'])
        o = a.astype(np.float32)
        for L in q['layers']:
            if L[0] == 'plate':
                x0, y0, x1, y1 = L[1]
                o[y0:y1, x0:x1] = self.plates[L[2]][y0:y1, x0:x1]
            elif L[0] == 'over':                            # 그린 그림을 얹는다 — 삶은 덮는 자리 안에만(그 밖은 원래 프레임에 이미 있다), cover는 그대로
                ov = renders[L[1]].load(L[2])
                clips = L[3] if L[3] is not None else [FULL]
                if len(clips) == 1:
                    x0, y0, x1, y1 = clips[0]
                    al = ov[y0:y1, x0:x1, 3:4] / 255
                    o[y0:y1, x0:x1] = ov[y0:y1, x0:x1, :3] * al + o[y0:y1, x0:x1] * (1 - al)
                else:                                       # 자리 여럿(겹칠 수 있다) — 합친 자리에 한 번만 얹는다
                    x0, y0, x1, y1 = min(c[0] for c in clips), min(c[1] for c in clips), max(c[2] for c in clips), max(c[3] for c in clips)
                    m = np.zeros((y1 - y0, x1 - x0, 1), bool)
                    for c in clips:
                        m[c[1] - y0:c[3] - y0, c[0] - x0:c[2] - x0] = True
                    al = ov[y0:y1, x0:x1, 3:4] / 255 * m
                    o[y0:y1, x0:x1] = ov[y0:y1, x0:x1, :3] * al + o[y0:y1, x0:x1] * (1 - al)
            elif L[0] == 'ptr':                             # 화살표 점만 원래 프레임에서(화면 끝에 걸치면 보이는 만큼)
                x0, y0, x1, y1 = L[1]
                x1, y1 = min(x1, 1920), min(y1, 1080)
                m = self.ptr['paste'][:y1 - y0, :x1 - x0]
                o[y0:y1, x0:x1][m] = a[y0:y1, x0:x1][m]
            elif L[0] == 'ptrnew':                          # 옮긴 길의 화살표(덧그림.mjs가 그린 그림)
                x0, y0, x1, y1 = L[1]
                cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(1920, x1), min(1080, y1)
                al = self.ptr['alpha'][cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
                o[cy0:cy1, cx0:cx1] = self.ptr['rgb'][cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] * al + o[cy0:cy1, cx0:cx1] * (1 - al)
        return np.clip(np.rint(o), 0, 255).astype(np.uint8)

    def write(self, renders, fp):
        t = json.loads(self.src.raw)
        frames, written, by_sha, files = [], {}, {}, {}
        patched = inserted = 0
        for q in self.v:
            f = dict(q['orig']) if q['orig'] else {}
            if any(L[0] != 'still' for L in q['layers']):
                buf = io.BytesIO(); Image.fromarray(self.compose(q, renders)).save(buf, 'JPEG', quality=95)
                b = buf.getvalue(); s = sha(b)
                if s not in by_sha:
                    name = f"frames/g{round(q['x'] * 10):09d}.jpg"
                    (self.out / name).write_bytes(b)
                    by_sha[s] = name; written[name] = s
                f['file'] = by_sha[s]
            else:
                f['file'] = Path(os.path.relpath(q['base'], self.out)).as_posix()
            if q['orig']:
                patched += f['file'] != Path(os.path.relpath((self.src.dir / q['orig']['file']).resolve(), self.out)).as_posix()
            else:
                inserted += 1
                f['time'] = round(q['x'])
                f['sourceTimestamp'] = (t['start'] + q['x']) / 1000
            files[id(q)] = self.out / f['file']
            frames.append(f)
        t['frames'] = frames
        if self.motions is not None:                        # 옮긴 화살표 길(합성 · 빼기 검사가 이동을 본다)
            t['motions'] = [{k: (round(v, 1) if isinstance(v, float) else v) for k, v in m.items()} for m in self.motions]
        (self.out / 'timing.json').write_bytes(json.dumps(t, ensure_ascii=False, indent=1).encode('utf-8'))
        shutil.copy2(self.src.dir / 'end-state.json', self.out / 'end-state.json')
        self.sheet(files)
        rep = {'take': self.e['take'], 'out': self.e['out'], 'why': self.e.get('why'), 'fixes': self.e['fixes'], 'fingerprint': fp,
               'source_timing_sha256': sha(self.src.raw), 'checks': self.checks + ([{'notes': '줄 수를 바꾼 글상자 op [시각, 기록 줄 수, 새 줄 수]', 'changed': self.note_lines}] if self.note_lines else []),
               'frames': len(frames), 'patched': patched, 'inserted': inserted,
               'written': written, 'timing_sha256': sha((self.out / 'timing.json').read_bytes())}
        (self.out / '덧그림.json').write_bytes(json.dumps(rep, ensure_ascii=False, indent=1).encode('utf-8'))
        return patched, inserted, len(written)

    def sheet(self, files):                                 # 확인 그림: 칸마다 위 = 원래, 아래 = 고친 것
        looks = list(self.looks) + [(f'look {ms}', ms, FULL) for ms in self.e.get('look', [])]
        cells = []
        for label, ms, crop in looks:
            top = Image.open(self.src.last_le(ms)[2]).convert('RGB').crop(crop)
            q = self.shown(ms)
            bot = Image.open(files[id(q)]).convert('RGB').crop(crop)
            k = min(CELL[0] / top.width, CELL[1] / top.height)
            sz = (max(1, round(top.width * k)), max(1, round(top.height * k)))
            c = Image.new('RGB', (CELL[0], 2 * sz[1] + 52), 'white')
            ImageDraw.Draw(c).text((4, 2), f'{label} · {ms:.0f}ms', fill='black', font=FONT)
            c.paste(top.resize(sz, Image.LANCZOS), (0, 22)); c.paste(bot.resize(sz, Image.LANCZOS), (0, 26 + sz[1] + 4))
            cells.append(c)
        if not cells:
            return
        per = 4
        rows = [cells[i:i + per] for i in range(0, len(cells), per)]
        H = [max(c.height for c in r) for r in rows]
        out = Image.new('RGB', (per * (CELL[0] + 10), sum(H) + 10 * len(rows)), (210, 210, 210))
        y = 0
        for r, h in zip(rows, H):
            for i, c in enumerate(r):
                out.paste(c, (i * (CELL[0] + 10), y))
            y += h + 10
        out.save(self.out / '덧그림확인.jpg', quality=85)


def fingerprint(entry, take, defs, inputs):
    h = hashlib.sha256()
    h.update(json.dumps(entry, ensure_ascii=False, sort_keys=True).encode('utf-8'))
    for p in TOOL_FILES + sorted({d['path'] for d in defs.values()}) + sorted(inputs):
        h.update(p.name.encode('utf-8')); h.update(p.read_bytes())
    h.update(take.raw)
    for f, x, p in take.frames:                             # 원래 프레임 바이트까지 — 굽기전 손질이 같은 이름으로 다시 만든 take도 바뀌면 알아챈다
        h.update(p.read_bytes())
    return h.hexdigest()


def draw(work, tracks, what):
    (work / '일감.json').write_bytes(json.dumps({'out': str(work), 'fps': 30, 'tracks': tracks}, ensure_ascii=False).encode('utf-8'))
    if subprocess.run(['node', str(HERE / '덧그림.mjs'), str(work / '일감.json')], cwd=HERE).returncode:
        fail(f"{what}: 덧그림.mjs가 멈췄다(위 줄)")
    return {t['name']: Render(work, t['name']) for t in tracks}


def alive(pid):                                             # 그 pid의 프로세스가 아직 도는가
    if sys.platform == 'win32':
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259              # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class Lock:
    """out 하나를 만드는 동안의 잠금 — <work>/<out>.잠금. 이미 있고 그 프로세스가 돌면 멈추고, 없는 프로세스의 것이면 알리고 걷는다."""
    def __init__(self, out):
        self.path = WORK / f'{out}.잠금'

    def __enter__(self):
        for _ in range(2):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                try:
                    o = json.loads(self.path.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    o = {}
                if o.get('pid') and alive(o['pid']):
                    fail(f"{self.path.stem}: 다른 프로세스(pid {o['pid']}, {o.get('at')}부터)가 같은 out을 만들고 있다 — 그것이 끝난 뒤 다시 돌린다(잠금 {self.path})")
                print(f"덧그림: 끝나지 않은 잠금을 걷는다 — {self.path.name}(pid {o.get('pid')}는 이미 없다, {o.get('at')}). 반쯤 쓰인 out은 지문 · 쓴 파일 sha256이 맞지 않아 다시 만든다", flush=True)
                self.path.unlink(missing_ok=True)
                continue
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                f.write(json.dumps({'pid': os.getpid(), 'at': time.strftime('%Y-%m-%d %H:%M:%S')}))
            return self
        fail(f'{self.path}: 잠금을 만들지 못했다')

    def __exit__(self, *a):
        self.path.unlink(missing_ok=True)
        return False


def build(entry, again, folder):
    with Lock(entry['out']):
        build_locked(entry, again, folder)


def build_locked(entry, again, folder):
    B = Build(entry, folder)
    B.plan()
    fp = fingerprint(entry, B.src, B.defs, B.inputs)
    rep = B.out / '덧그림.json'
    if rep.is_file() and not again:
        old = json.loads(rep.read_text(encoding='utf-8'))
        if old.get('fingerprint') == fp and (B.out / 'timing.json').is_file() and sha((B.out / 'timing.json').read_bytes()) == old.get('timing_sha256') \
                and all((B.out / f).is_file() and sha((B.out / f).read_bytes()) == s for f, s in old['written'].items()):
            print(f"덧그림 그대로: {entry['out']} — 입력이 같다(지문 {fp[:12]})", flush=True)
            return
    if B.out.exists():
        shutil.rmtree(B.out)
    (B.out / 'frames').mkdir(parents=True)
    work = B.out / '_그림'
    work.mkdir()
    renders = draw(work, B.tracks, entry['take'])
    B.prepare(renders)
    if B.tracks2:                                           # 2차: 다시 그릴 강조(덮는 자리가 정해진 뒤에야 고를 수 있다)
        w2 = B.out / '_그림2'; w2.mkdir()
        renders.update(draw(w2, B.tracks2, entry['take'] + ' 강조'))
    B.execute(renders)
    patched, inserted, written = B.write(renders, fp)
    shutil.rmtree(work)
    if (B.out / '_그림2').exists():
        shutil.rmtree(B.out / '_그림2')
    print(f"덧그림 끝: {entry['out']} ← {entry['take']} — 프레임 {len(B.v)}개(바꾼 원래 프레임 {patched} · 끼운 프레임 {inserted} · 새로 쓴 그림 {written}), "
          f"확인 그림 {entry['out']}/덧그림확인.jpg", flush=True)
    for c in B.checks:
        print('  ' + json.dumps({k: v for k, v in c.items() if k != 'ops'}, ensure_ascii=False), flush=True)


def main(argv):
    argv, par, one = list(argv), 1, None
    for name in ('--나란히', '--칸'):                       # --칸 i = 덧그림.json의 i번째 칸만(--나란히가 부르는 하나짜리 프로세스)
        if name in argv:
            i = argv.index(name)
            if i + 1 >= len(argv) or not argv[i + 1].isdigit():
                sys.exit(__doc__)
            v = int(argv[i + 1]); del argv[i:i + 2]
            par, one = (v, one) if name == '--나란히' else (par, v)
    flags = {a for a in argv if a.startswith('--')}
    rest = [a for a in argv if not a.startswith('--')]
    if len(rest) != 1 or flags - {'--다시'} or par < 1:
        sys.exit(__doc__)
    spec_path = Path(rest[0]).resolve()
    if not spec_path.is_file():
        fail(f'덧그림.json이 없다: {spec_path}')
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    if not isinstance(spec, list) or not spec:
        fail(f'{spec_path}: [{{take, out, why, fixes}} …] 꼴이어야 한다')
    outs = [e.get('out') for e in spec]
    if len(set(outs)) != len(outs):
        fail(f'{spec_path}: 같은 out 이름이 둘 이상이다: {outs}')
    if one is not None:
        if not 0 <= one < len(spec):
            fail(f'{spec_path}: --칸 {one} — 칸은 0 ~ {len(spec) - 1}')
        build(spec[one], '--다시' in flags, spec_path.parent)
        return
    if par == 1 or len(spec) == 1:
        for e in spec:
            build(e, '--다시' in flags, spec_path.parent)
        return
    def run(i):                                             # 칸 하나를 따로 프로세스로(그리는 폴더 · 브라우저 · 잠금이 칸마다 따로)
        cmd = [sys.executable, str(Path(__file__).resolve()), str(spec_path), '--칸', str(i)] + (['--다시'] if '--다시' in flags else [])
        r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1'))
        head = f"[{spec[i]['out']}] "
        print(''.join(head + l + '\n' for l in (r.stdout + r.stderr).splitlines()), end='', flush=True)
        return i, r.returncode
    t0 = time.time()
    with ThreadPoolExecutor(par) as ex:
        res = list(ex.map(run, range(len(spec))))
    bad = [spec[i]['out'] for i, rc in res if rc]
    print(f'덧그림 나란히 {par}: 칸 {len(spec)}개 {time.time() - t0:.0f}초 — 멈춘 칸 {len(bad)}개', flush=True)
    if bad:
        fail(f"{spec_path}: 멈춘 칸 — {', '.join(bad)}(위 [out] 줄)")


if __name__ == '__main__':
    main(sys.argv[1:])
