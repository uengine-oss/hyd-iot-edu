"""이미 만든 실습 영상을 다시 찍지 않고 고친다 — 말 사이에 쉼(멈춘 화면 + 무음)을 넣고, 바꾼 큐의 음성을 끼우고, 뺄 화면을 자르고(자른 자리를 겹쳐 녹일 수 있다),
화면에 없는 글을 글상자로 띄우고, 멈춘 화면에 남은 앞 말의 강조를 같은 장면의 다른 프레임으로 바꿔 끼운다.
언제: 실습 영상의 말이 쉼 없이 붙었을 때(영상.md V-14), 녹화 원본 없이 몇 큐의 말만 바꿀 때(영상 길 18), 여는 부분 같은 화면을 뺄 때.
화면은 그대로 두고 소리와 함께 늘리므로 말과 조작의 싱크가 지켜진다. 자막 · 장(chapter)도 같은 만큼 민다.

명령(저장소 루트에서, <py>는 공통.md 「자료」, P=workspace/강의제작/제작도구/촬영/포털/촬영도구, ffmpeg는 PATH나 환경변수 FFMPEG):
  <py> $P/쉼넣기.py 초안 <영상.mp4> <자막.srt> <계획.json> [--큐 <영상을 만든 판의 큐.json> …]   # 계획 초안(덮어쓰지 않는다)
  <py> $P/쉼넣기.py 바꿈 <계획.json> <큐.json>=<음성 폴더> …                                # 지금 큐 글이 옛 글과 다른 단위에 새글 · 새음성 · 붙임(붙임고정 단위는 사람이 정한 붙임 그대로), 큐에 없는 단위에 뺌
  <py> $P/쉼넣기.py 만들기 <계획.json> <출력.mp4>                                          # 한 번 인코딩, 끝나면 스스로 검사
  <py> $P/쉼넣기.py 검사 <영상.mp4> <자막.srt>                                              # 길이 · 자막과 소리 · 붙은 말
  <py> $P/쉼넣기.py 화면바꿈 <입력.mp4> <출력.mp4> <바꿈.json>                              # 멈춘 화면에 남은 강조를 같은 장면의 다른 프레임으로 바꿔 끼움(아래 「화면바꿈」)
  <py> $P/쉼넣기.py 시험                                                                   # 일부러 깨뜨린 입력의 자가시험
  바꾼 큐의 새 음성은 먼저 `$P/voice.py <큐.json> --음성 <그 도구의 음성 폴더> --큐 <id,…>`로 산다(견적 · 승인은 영상 V-4).

계획.json — 「초안」이 자막과 큐에서 만들고, 사람이 읽어 고친다. 경로는 계획 파일 기준 상대 경로도 된다.
  {"영상": …, "자막": …, "쉼": {"큐": 1.0, "결과": 1.5, "전환": 1.8},
   "문장쉼": 0.5,                                   # (선택) 바꾼 큐의 새 음성 안 문장 사이를 이 초 이상으로 벌린다
   "소리맞춤": "앞뒤",                               # (선택) 새 음성의 들리는 크기를 앞뒤 옛 말에 맞춘다 — 아래 「소리 크기」. 없으면 옛 방식(아래)
   "잘라낼": [[시작초, 끝초], [시작초, 끝초, 녹임초], …],   # 옛 시각. 자막이 걸치면 멈춘다. 안에 통째로 든 단위는 함께 빠진다. 녹임초(선택)는 아래 「녹임」
   "글상자": [{"단위": id, "글": 한 줄, "꼴": {…}}],  # 그 단위의 말이 나오는 동안(+1초) 글을 띄운다(화면에 없는 명령 등). 꼴이 없으면 화면 아래 가운데
                                                    # 검은 반투명 네모(drawtext), 있으면 아래 「글상자 꼴」
   "단위": [{"id": 큐 id, "구간": 이름, "자막": [첫 번호, 끝 번호](0부터), "글": 옛 글,
            "쉼뒤": "잇기" | "큐" | "결과" | "전환" | "따라하기",   # 다음 단위와의 사이. 잇기 = 한 문맥이라 큐 쉼은 넣지 않고 「문장쉼」만 지킨다
            "따라하기초": 초,     # 쉼뒤가 따라하기일 때만, 꼭 준다. 학생이 강사와 같이 입력하거나 결과를 확인하는 화면 멈춤(영상 V-14)의
                                  # 그 자리 초 — 「쉼」의 값을 쓰지 않고 이 값만큼 단위 사이를 벌린다. 초안은 따라하기를 정하지 않으니 사람이 적는다
            "새글": …, "새음성": mp3, "붙임": "앞" | "뒤" | "글자",   # 바꾼 큐만. 앞 = 새 말 끝을 옛 말 끝(조작)에 맞춤, 뒤 = 새 말 시작을 옛 말 시작에,
                                  # 글자 = 큐 가운데의 조작 — 새글에서 조작 낱말이 끝나는 자리(그 문장 안 글자 비율로 새 음성 시각을 어림)를 「조작초」에 맞춤
            "조작초": 초,         # 붙임이 글자일 때만, 꼭 준다. 옛 영상에서 그 조작이 일어난 초(프레임을 보고 적는다, 옛 말 시작 +0.1초 ~ 끝 −0.1초 안)
            "조작말": 글,         # (선택) 붙임 글자에서 맞출 낱말 — 새글에 한 번만 나와야 하고, 그 끝 글자를 맞춘다. 없으면 새글의 조작 낱말(ACT)이 하나여야 한다
            "붙임고정": true,     # 사람이 고친 붙임을 「바꿈」이 지우거나 다시 정하지 않는다(이 단위는 바꿈에서 새음성이 있어야 한다)
            "뺌": true}]}                                  # 말만 뺀다(화면은 둔다)
  초안의 「쉼뒤」: 앞 단위의 구간(segment)이 바뀌면 전환, 앞 단위의 끝 문장이 조작(누르 · 클릭 · 고르시면 · 치시고 · 끌어 주세요 …, ACT)이면 결과, 그 밖은 큐.
  「바꿈」의 붙임: 새글 끝 문장이 조작이면 앞, 아니면 뒤. 붙임 뒤인데 새글 가운데 조작 낱말이 있는 단위는 「가운데 조작 후보」로 찍는다 — 사람이 프레임을 보고 글자 · 조작초 · 붙임고정을 적는다.
  한 큐 안 문장 사이가 0.3초 미만인 곳은 「읽을 곳」으로 찍는다 — 한 문맥이 아니면 「자막」 묶음을 나눠 단위를 둘로 만든다.

소리 크기(「소리맞춤」)
  옛 방식(칸이 없을 때): 새 음성의 소리 큰 10ms 칸 dB 가운데값을 그 큐 옛 말의 같은 값에 맞춘다. 이 값은 귀에 들리는 크기와 어긋나, 관계 그림(1-08)에서
  새 말이 옆 옛 말보다 평균 1.2 LU, 많게는 2.9 LU 작게 들렸다.
  "앞뒤": 새 음성마다 말이 든 자리(파일 앞뒤 무음을 뺀 첫 말 ~ 끝 말)의 들리는 크기(EBU R128 적분 라우드니스 — ffmpeg ebur128의 LUFS, 0.001 LU까지)를
  재서, 결과 영상에서 그 단위 바로 앞 · 뒤에 남는 바뀌지 않은 옛 말 두 단위(자막 블록 안을 이어 붙인 소리)의 들리는 크기에 맞춘다(셋이 같은 꼴의
  자리를 재야 한다 — 무음째 재면 짧은 말일수록 작게 재져 결과에서 크게 들린다). 이득 → 최고점 누르기(limit) → 다시 재기를 기준에 0.1 LU 안으로 닿을 때까지 되풀이하고,
  다음 이득은 앞 두 번에서 잰 기울기(이득 1 dB에 오르는 LU)로 정한다 — 옛 말이 −16 LUFS로 맞춰진 영상(1-04)은 새 음성을 2 ~ 3배 키워야 해서 누르기가
  이득을 먹고, 남은 차만큼만 더하면 서너 번 걸린다. 8번(LOUD_TRIES — 그 까닭은 그 줄) 안에 닿지 않거나, 기울기가 0.1 아래이거나(더 올려도 닿지 않고
  소리만 뭉개진다), 앞뒤에 바뀌지 않은 옛 말이 하나도 없으면 멈춘다. 잰 값(기준 단위 · 기준 LUFS · 새 음성 LUFS · 맞춘 LUFS · 잰 차례 · 누르기 전 · 뒤
  최고점 · 1 dB 넘게 깎인 말 칸 비율 · 가장 깊이 깎인 dB · 새 시각)은 _시각.json 「바꾼 단위」의 「소리」에 남고, 만들기 출력 끝에 가장 많이 깎인 단위가
  찍힌다. 검사가 결과 영상에서 그 새 말을 다시 재어 맞춘 값 ±0.5 LU 안인지 본다.
  왜 앞뒤인가: 귀는 방금 들은 말과 견주어 크기 차를 듣는다. 1-08 계획에서 새 말이 낀 이웃 쌍 77곳의 크기 차(ebur128로 인코딩 없이 셈)는 앞뒤 기준이
  평균 0.20 · 최대 1.1 LU(1 LU 넘는 곳 1), 편 전체 옛 말 기준(−21.5 LUFS)이 0.31 · 1.5 LU(6곳), 옛 방식이 1.22 · 3.7 LU(43곳)였다.
  편 기준은 한 값이라, 옛 말이 단위마다 −23.0 ~ −20.4 LUFS로 다른 만큼 옆 옛 말과 벌어진다.

녹임(「잘라낼」의 셋째 값 — 0.1초의 배수, 영상 길 17 끝의 0.1초 격자)
  자른 자리 앞의 녹임초(앞 창)와 자른 구간 바로 뒤의 녹임초(뒤 창)를 겹친다. 화면은 ffmpeg xfade(fade)로 앞 창에서 뒤 창으로 서서히 바뀌고, 소리도 같은
  길이로 겹쳐 바뀐다(영상 V-5 — 장 안에서 커서 · 강조가 튀는 자리). 결과는 자른 길이 + 녹임초만큼 짧아지고, 시각 표의 「잘라낸 프레임」은 [시작, 끝 + 녹임]
  이다(뒤 창은 앞 창에 겹쳐 사라진다). 두 창에 자막이나 말소리가 있거나, 창이 영상 밖이거나 다른 자를 구간과 겹치면 멈춘다. 쉼 멈춤은 창 안에 두지 않는다.
  검사가 녹임 바로 앞 · 가운데 · 바로 뒤 결과 프레임이 옛 앞 창 앞 · 두 창 섞음 · 뒤 창 다음 프레임과 맞는지 본다.

글상자 꼴(「꼴」 — 주면 아래 칸을 다 적는다. 빠진 칸 · 모르는 칸 · 틀린 값은 글상자 번호를 대고 멈춘다)
  {"자리": "왼쪽 위" | "오른쪽 위" | "왼쪽 아래" | "오른쪽 아래" | [x, y],   # 모서리면 「여백」이 화면 가장자리에서 상자 바깥까지 px,
                                                                         # [x, y]면 상자 왼쪽 위 px(그때는 여백을 쓰지 않는다)
   "여백": [가로, 세로], "바탕": "#RRGGBB", "글자색": "#RRGGBB", "크기": 글자 px(10~120), "굵게": true | false(맑은 고딕 Bold · 맑은 고딕),
   "안쪽": [가로, 세로](글과 상자 테두리 사이 px), "투명도": 바탕의 투명도(0 = 꽉 찬 바탕 ~ 1 미만), "둥글기": 모서리 반지름 px}
  상자 크기는 글 한 줄의 너비와 글꼴 높이(ascent + descent)에 안쪽을 더한 값이고, 화면 밖으로 나가면 멈춘다. 상자는 PNG로 그려(둥근 모서리 · 투명도)
  overlay로 얹는다. 화면 px는 그 영상의 크기(1080p면 1920×1080) 기준이다.

만들기가 하는 일
  1. 바꾼 큐 — 옛 말 자리(첫 자막 −0.05초 ~ 끝 자막 +0.15초, 이웃 말은 건드리지 않음)를 비우고, 새 음성을 옛 말 크기에 맞춰(위 「소리 크기」) 놓는다.
     새 음성 파일 끝에 붙은 딸깍(eleven_v4 — 무음 뒤 파일 끝 0.15초 이하 소리, voice_info)은 지우고 놓는다.
     새 말이 길어 모자란 시간은 맞춘 자리 앞의 말이 모자라면 앞 틈에서, 뒤의 말이 모자라면 뒤 틈에서 화면을 멈춰 만든다(앞은 앞 틈, 뒤는 뒤 틈, 글자는 둘 다).
  2. 쉼 — 단위 사이(새 말 자리 기준)가 「쉼」의 값보다 짧으면 모자란 만큼 넣는다. 이미 긴 사이는 줄이지 않는다.
     넣는 자리는 두 말 사이에서 소리가 조용하고 화면 움직임이 가장 적은 프레임이다(같으면 늦은 쪽 = 조작 결과가 다 뜬 뒤).
     그 프레임을 되풀이하고 같은 길이의 무음을 넣는다.
  3. 자르기 — 프레임 단위로 화면과 소리를 함께 뺀다(녹임을 주면 위 「녹임」). 자막 · 장 시각도 옮긴다.
  4. 영상은 select(+ 녹임의 split · trim · xfade) + loop(+ 꼴 없는 글상자 drawtext · 꼴 상자 overlay) 필터로 한 번 인코딩한다(libx264 crf(환경 변수 CRF,
     기본 18), 30 fps, 원본 소리 표본 빈도 · AAC 160k). 새 칸을 쓰지 않은 계획은 칸이 생기기 전과 같은 필터 · 같은 명령이라 같은 출력이 나온다.
     디코드 · 출력은 프레임을 덧붙이지 않는다(passthrough) — 평균 빈도가 30이 아닌 원본에서 -r 30(cfr)은 끝에 프레임을 하나 더 붙인다(08 관계 그림).
     빨리 끝내려고: 단위마다 따로인 ffmpeg 일(새 음성 풀기 · 최고점 누르기 · 들리는 크기 · 이음새 장면)은 WORKERS개씩 함께 돌리고, 그동안 옛 영상의
     장면과 움직임 표를 딴 실에서 읽는다. 둘은 영상 옆 캐시 <영상 이름>_움직임.npy(+ .key — 크기 · 수정 시각) · <영상 이름>_장면.npz(모든 프레임의
     96×54 회색, zlib)에서 읽고, 없으면 영상을 끝까지 한 번 디코드해 남긴다. 검사도 결과 영상을 한 번 디코드하며 결과의 두 캐시를 남겨, 같은 계획을
     다시 만들 때와 결과를 입력으로 받는 둘째 계획은 옛 영상을 다시 디코드하지 않는다. 차례대로 하던 때와 결과는 같다(같은 입력이면 출력 바이트가 같다).
  5. 검사 — 소리와 화면 길이 ±0.1초, 프레임 수, 멈춘 자리마다 결과 프레임이 옛 프레임과 같은지(이음새에서 화면이 튀지 않음 — 그 시각에 떠 있는
     글상자 자리는 빼고 견준다. 옛 프레임에는 글상자가 없다), 녹인 자리의 프레임, 소리맞춤한 새 말의 들리는 크기,
     자막 블록마다 그 안에 말이 있고 시작 0.25초 안에 말이 시작되는지, 블록 사이 0.3초 이상 틈에 말이 없는지, 단위 사이가 쉼 기준 이상인지.
  출력: <출력>.mp4 · <출력>.srt · <출력>_시각.json(옛 → 새 시각: 대본 · 가이드의 영상 시각은 Map.load(이 파일)로 옮긴다. 녹임 · 소리 · 꼴 상자의 자리와 크기도 남는다)
        · <출력>_이음새.jpg(자른 자리 — 녹인 자리는 녹임 가운데 — 와 움직임 중 멈춘 자리의 앞 · 뒤 장면, 눈으로 본다).
화면바꿈(만들기를 마친 결과 위에서 — 음성을 다시 사지 않는다)
  말하는 동안 멈춘 화면에 앞 말의 강조(밑줄 · 테두리)가 남아 말과 다른 곳을 짚거나, 말이 짚는 곳에 강조가 없을 때 쓴다(공통 C-6 「가린 자리를 바로 앞
  화면의 같은 자리로 바꿔 끼우기」, 영상 V-2 · V-5). 바꿈.json = {"바꿈": [{"원본초": 초, "시작": 초, "끝": 초, "녹임앞": 초, "녹임뒤": 초, "까닭": 글}]}이고
  시각은 모두 입력 영상의 시각이다. 창 [시작, 끝] 동안 같은 장면의 원본초 프레임(강조가 지워진 뒤나, 말이 짚는 곳에 강조가 선 때)을 얹고, 창의 앞뒤는
  녹임앞 · 녹임뒤 초만큼 알파로 녹인다. 얹은 프레임에는 커서도 그 자리에 멈춰 있으므로 커서가 움직이지 않는 창만 고른다. 소리는 복사하고 화면만 한 번
  다시 인코딩하므로(crf는 환경 변수 CRF — 만들기와 같은 값을 준다) 길이 · 자막 · 시각은 그대로이고, 입력 옆의 .srt · _시각.json · _이음새.jpg를 출력 이름으로 옮긴다.
  검사: 결과 길이가 입력 ±0.05초, 창 가운데가 원본초 프레임과, 창 앞뒤 0.1초가 입력과 같은지(96×54 회색 평균 절대차 SWAP_TOL 이하).
  멈춤: 칸이 여섯이 아님 · 창이 영상 밖이거나 거꾸로 · 원본초가 영상 밖 · 녹임이 창보다 김 · 까닭이 빔 · 창이 겹침(바꿈 번호 · 시각), 출력이 이미 있음, 입력 옆 자막 없음.
말을 줄인 뒤
  이미 쉼이 든 영상의 말만 바꾸면 계획의 「쉼」 · 「문장쉼」을 0으로 둔다(값을 주면 옛 쉼 위에 더 얹혀 길어진다 — 통합 2회차 05에서 1022초가 1075초).
  새 말이 옛 말보다 짧거나 말을 뺀 자리는 화면이 말 없이 서 있게 된다. 작업자는 결과 영상에서 3초 넘는 말 틈마다 프레임 움직임을 보고,
  화면이 가만한 부분만 결과 영상 · 결과 자막으로 만든 둘째 계획(`초안 <결과.mp4> <결과.srt> <둘째 계획>`, 쉼 0)의 「잘라낼」에 적어 V-14 쉼 길이 남짓만 남긴다.
  커서가 가는 길, 조작 결과가 뜨는 움직임, 학생이 막 들은 조작을 따라 할 2초 안팎은 남긴다. 몇 초를 남길지는 틈마다 그 화면을 보고 정한다.
  같은 출력 이름으로 만들기를 다시 돌리기 전에는 `ps -eo args`로 앞 만들기와 그 ffmpeg가 꺼졌는지 본다(둘이 한 mp4에 함께 쓰면 둘 다 깨진다).
실패는 좌표를 대고 멈춘다: 겹치거나 거꾸로 가는 자막(번호 · 시각), 영상보다 긴 자막, 없는 음성 파일(단위 id · 경로), 자를 구간에 걸친 자막,
조용한 프레임이 없는 틈(두 단위 id · 시각), 비운 자리 밖에 남은 옛 말, 새 음성에서 문장 사이를 못 찾음, 결과 길이 · 프레임 어긋남,
모르는 소리맞춤 값 · 들리는 크기를 맞추지 못함(단위 id · 잰 차례 LUFS · 이득 · 최고점 · 깎인 말 칸), 0.1초의 배수가 아닌 녹임 · 녹임 창의 자막 · 말소리 · 영상 밖 · 다른 자를 구간과 겹침
(잘라낼 번호 · 시각), 글상자의 모르는 칸 · 꼴의 빠진 칸 · 모르는 칸 · 틀린 값 · 화면 밖 상자(글상자 번호 · 자리 · 크기).
"""
import json, math, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import ffmpeg, chapters, write_chapters  # noqa: E402

FPS = 30
CRF = int(os.environ.get('CRF', '18'))   # 인코딩 화질(cut.py · join.py와 같은 이름). 원본보다 화질이 떨어지면 안 되는 영상은 원본 crf보다 낮게 준다
LOOP_SHIFT = 1   # 이 ffmpeg 판의 loop start=K는 K-1번 프레임을 되풀이한다 — 「시험」이 확인한다
# 강사가 그 자리에서 하는 조작의 말. 「~시면 · ~시고 · ~어 주세요 · ~어 볼게요」는 잡고, 학생에게 권하는 「~어 보세요」, 상태 「닫혀 · 지워진 · 펼쳐져」,
# 설명 「바꿔요 · 지워도」는 잡지 않는다(잡을 말 · 안 잡을 말은 ACT_CASES, 「시험」이 본다)
ACT = re.compile(r'누르|누릅|눌러|클릭|선택|입력|적겠|적어|적을|적습|적으시|닫(?![혀힌히])|열겠|열어|엽니다|열게|여시|엔터|가져가|실행|붙여 ?넣|체크|복사'
                 r'|넣으시|넣겠|넣을게|넣습|고르시|고릅|고를게|치시|칩니|칠게|끌어|드래그|펼치|접으시|바꾸시|숨기시|옮기시|지우시'
                 r'|(?:넣어|골라|쳐|접어|지워|바꿔|펼쳐|숨겨|옮겨) ?(?:주|볼게|봅|보겠)')
ACT_CASES = {True: ['메뉴에서 페이지를 고르시면', '「공책」이라고 치시면', '손잡이를 잡고 끌어 주세요', '파란색 배경으로 바꿔 주세요', '여기에 제목을 적으시면',
                    '주소를 넣으시면', '토글을 펼치시면 안이 보여요', '다 보셨으면 다시 접으시고', '이 칸은 숨겨 주세요', '블록을 아래로 옮겨 주세요',
                    '남은 글자를 지우시고', '색은 하늘색으로 골라 주세요', '위에 설정 누르시고', '페이지 이름을 바꾸시면', '센서 노드를 지워 볼게요'],
             False: ['설명은 이 칸에 있어요', '지금은 그대로 두세요', '보시면 이름이 바뀌었죠', '메뉴가 펼쳐져 있어요', '목록은 숨겨진 상태예요',
                     '페이지가 옮겨진 게 보이죠', '글자가 지워진 걸 볼 수 있어요', '펼친 목록에 세 가지가 있어요', '창이 닫혀 있으면 괜찮아요',
                     '만들고 지워도 포털에는 아무 영향이 없어요', '관측 관계도 같이 지워졌을 거예요', '이름 속성 하나만 바꿔요', '여러분도 넣어 보세요']}
ATTACH = ('앞', '뒤', '글자')
CLASS = ('잇기', '큐', '결과', '전환', '따라하기')
FOLLOW = '따라하기'   # 계획의 「쉼」에 값이 없고, 단위마다 「따라하기초」를 쓰는 갈래


def gap_need(u, req):
    """단위 u 뒤에 있어야 할 최소 틈(초). 따라하기는 그 단위의 따라하기초, 나머지 갈래는 계획의 쉼 · 문장쉼(req)."""
    c = u.get('쉼뒤', '큐')
    return float(u['따라하기초']) if c == FOLLOW else req[c]
FONTS = ('C:/Windows/Fonts/malgun.ttf', '/usr/share/fonts/malgun/malgun.ttf', '/usr/share/fonts/malgun/MALGUN.TTF')   # 이 PC · 클라우드(렌더환경_클라우드.sh가 넣는 자리)
FONTS_BOLD = ('C:/Windows/Fonts/malgunbd.ttf', '/usr/share/fonts/malgun/malgunbd.ttf', '/usr/share/fonts/malgun/MALGUNBD.TTF')
SCENE = 8.0      # 프레임 차이(96×54 회색 평균 절대차)가 이 값 이상이면 장면 전환 — 04 실측: 창 전환 · 스크롤 · 설치 창 다음 단계는 8~210, 진행 막대 · 커서는 1 아래
LOUD = ('앞뒤',)  # 「소리맞춤」 값 — 머리말 「소리 크기」
LOUD_TOL = 0.1    # 맞춘 들리는 크기와 기준의 차가 이 LU 안이면 닿았다(ebur128 요약 눈금 한 칸)
LOUD_TRIES = 8    # 재는 횟수 한도 — 1-04 모의 38단위가 단순 되풀이(이득 += 남은 차)로 최대 4번, 1-08 48단위가 최대 2번에 닿았다. 그 두 배
TAIL_MAX, TAIL_GAP = 0.15, 0.4   # 새 음성 끝 딸깍(voice_info): 파일 끝에 닿은 이 초 이하 소리가 이 초 이상 무음 뒤에 있으면 지운다 — 1-04 실측 딸깍 10~130 ms · 앞 무음 0.57~0.96초
LOUD_SLOPE = 0.1  # 이득 1 dB에 들리는 크기가 0.1 LU도 오르지 않으면 최고점 누르기가 이득을 거의 다 먹는다 — 더 올려도 닿지 않고 소리만 뭉개진다
CORNERS = ('왼쪽 위', '오른쪽 위', '왼쪽 아래', '오른쪽 아래')
STYLE = ('자리', '여백', '바탕', '글자색', '크기', '굵게', '안쪽', '투명도', '둥글기')   # 글상자 「꼴」의 칸 — 주면 다 적는다(좌표 자리는 여백을 쓰지 않는다)
DRAWTEXT_PAD = 18   # 꼴 없는 글상자(drawtext)의 상자 둘레 여백 px — 검사가 그 자리를 가릴 때도 쓴다


def fc_file(path):
    """필터 글을 파일로 넘기는 옵션. ffmpeg 7부터는 「-/filter_complex <파일>」, 그 앞 판(이 클라우드 VM의 6.1)은 「-filter_complex_script <파일>」만 안다."""
    v = subprocess.run([ffmpeg(), '-version'], capture_output=True, text=True).stdout.split()
    major = int(re.match(r'\d+', v[2]).group()) if len(v) > 2 and re.match(r'\d+', v[2]) else 7
    return ['-/filter_complex', str(path)] if major >= 7 else ['-filter_complex_script', str(path)]


class 실패(SystemExit):
    pass


def fail(msg):
    raise 실패(msg)


# ---------- 자막 ----------
def t2s(x):
    h, m, r = x.strip().split(':'); s, ms = r.split(',')
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def s2t(v):
    v = int(round(max(v, 0) * 1000)); h, v = divmod(v, 3600000); m, v = divmod(v, 60000); s, ms = divmod(v, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def read_srt(p, dur=None):
    out = []
    for b in Path(p).read_text(encoding='utf-8-sig').strip().split('\n\n'):
        L = b.strip().split('\n')
        if len(L) < 3:
            continue
        try:
            a, z = map(t2s, L[1].split(' --> '))
        except Exception:
            fail(f'{p}: 자막 {len(out)}번(파일 번호 {L[0]})의 시각 줄을 읽을 수 없다: {L[1]!r}')
        out.append([a, z, ' '.join(L[2:]).strip()])
    for i, (a, z, _) in enumerate(out):
        if z <= a:
            fail(f'{p}: 자막 {i}번 {s2t(a)} → {s2t(z)} — 끝이 시작보다 빠르다')
        if i and a < out[i - 1][1] - 1e-6:
            fail(f'{p}: 자막 {i - 1}번({s2t(out[i - 1][0])}~{s2t(out[i - 1][1])})과 {i}번({s2t(a)}~)이 겹친다')
    if dur is not None and out and out[-1][1] > dur + 0.05:
        fail(f'{p}: 마지막 자막 {len(out) - 1}번이 {s2t(out[-1][1])}에 끝나는데 영상은 {dur:.3f}초다 — 이 영상의 자막이 아니다')
    return out


def write_srt(p, blocks):
    Path(p).write_text('\n\n'.join(f'{i + 1}\n{s2t(a)} --> {s2t(z)}\n{t}' for i, (a, z, t) in enumerate(blocks)) + '\n', encoding='utf-8')


def sentences(t):
    return [s for s in re.split(r'(?<=[.?!])\s+', t.strip()) if s]


# ---------- 매체 ----------
def probe(p):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,r_frame_rate,nb_frames,sample_rate,width,height',
                                            '-show_entries', 'format=duration', '-of', 'json', str(p)]).decode())
    v = next((s for s in j['streams'] if s['codec_type'] == 'video'), None)
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    return v, a, float(j['format']['duration'])


def decode_audio(p, sr):
    return np.frombuffer(subprocess.check_output([ffmpeg(), '-v', 'error', '-i', str(p), '-map', '0:a:0', '-f', 's16le', '-ac', '1', '-ar', str(sr), '-']),
                         np.int16).astype(np.float32)


def db10(x, sr):
    """10 ms 칸마다 소리 크기(dB, int16 기준)."""
    F = sr // 100; n = len(x) // F
    r = np.sqrt((x[:n * F].reshape(n, F) ** 2).mean(1)) if n else np.zeros(0)
    return 20 * np.log10(r + 1e-3)


def speech_thr(d):
    loud = d[d > d.max() - 40]
    return float(np.median(loud)) - 25


def loudness(x, sr, who):
    """들리는 크기 — EBU R128(ITU-R BS.1770) 적분 라우드니스(LUFS)를 ffmpeg ebur128로 잰다. 요약 값은 0.1 LU 눈금이라 맞추기가 눈금에 걸려 서므로,
    마지막 프레임의 메타데이터 lavfi.r128.I(같은 값, 0.001 LU)를 쓴다. 잴 수 없으면 멈춘다."""
    r = subprocess.run([ffmpeg(), '-hide_banner', '-nostats', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af',
                        'ebur128=framelog=quiet:metadata=1,ametadata=mode=print:key=lavfi.r128.I:file=-', '-f', 'null', '-'],
                       input=np.clip(x, -32768, 32767).astype(np.int16).tobytes(), capture_output=True)
    m = re.findall(r'lavfi\.r128\.I=(-?[\d.]+|-?inf|nan)', r.stdout.decode('utf-8', 'replace'))
    if r.returncode or not m or m[-1] in ('inf', '-inf', 'nan'):
        fail(f'{who}: 들리는 크기를 재지 못했다(ffmpeg ebur128 종료 {r.returncode}, 마지막 값 {m[-1] if m else "없음"})')
    v = float(m[-1])
    if v <= -70:
        fail(f'{who}: 들리는 크기가 −70 LUFS 아래다 — 말소리가 없거나 0.4초보다 짧다')
    return v


def frames_gray(mp4):
    """디코드한 프레임을 그대로 내보낸다(passthrough) — 기본값(auto)은 평균 프레임 빈도가 30이 아닌 영상에서 프레임을 덧붙여 nb_frames와 어긋난다(08 관계 그림 37454 → 37456)."""
    p = subprocess.Popen([ffmpeg(), '-v', 'error', '-i', str(mp4), '-map', '0:v:0', '-fps_mode', 'passthrough', '-vf', 'scale=96:54,format=gray', '-f', 'rawvideo', '-'],
                         stdout=subprocess.PIPE)
    n = 96 * 54
    while True:
        buf = p.stdout.read(n * 300)
        if not buf:
            break
        yield from np.frombuffer(buf, np.uint8).reshape(-1, n).astype(np.int16)
    p.wait()


def motion_key(mp4):
    st = Path(mp4).stat()
    return f'{st.st_size}-{int(st.st_mtime)}-passthrough'   # 크기 · 수정 시각 · 디코드 방식 — 하나라도 바뀌면 옛 캐시를 버린다


def motion_cache(mp4):
    """움직임 캐시 자리: 영상 바로 옆 <영상 이름>_움직임.npy(+ .key). 장면 캐시(gray_cache)와 함께, 영상을 끝까지 한 번 디코드한 쪽이 남기고
    그 영상을 다시 읽는 쪽(같은 계획을 다시 만들 때, 결과를 입력으로 받는 둘째 계획)이 그대로 쓴다."""
    return Path(mp4).with_name(Path(mp4).stem + '_움직임.npy')


def gray_cache(mp4):
    """장면 캐시 자리: 영상 옆 <영상 이름>_장면.npz — 모든 프레임의 96×54 회색(uint8)을 zlib으로 눌러 둔 것과 키. 화면 녹화는 잘 눌려
    (실측 63배) 36분 영상이 6 MB 남짓이다."""
    return Path(mp4).with_name(Path(mp4).stem + '_장면.npz')


def _swap(tmp, dst):
    os.replace(tmp, dst)   # 같은 영상을 두 만들기가 함께 쓸 수 있어 임시 이름에 쓴 뒤 바꿔 끼운다


def save_motion(mp4, a, cache=None):
    """움직임 표를 캐시 자리(주지 않으면 영상 옆)에 쓴다(키는 표 다음)."""
    c = Path(cache) if cache else motion_cache(mp4); tmp = c.with_name(f'{c.stem}.{os.getpid()}.tmp.npy')
    np.save(tmp, a); _swap(tmp, c)
    k = c.with_suffix('.key'); kt = k.with_name(f'{k.stem}.{os.getpid()}.tmp'); kt.write_text(motion_key(mp4)); _swap(kt, k)


def scan(mp4):
    """영상 전체를 96×54 회색으로 한 번 디코드해(frames_gray와 같은 명령) 장면(uint8, 장 × 5184)과 움직임 표를 셈하고, 둘 다 영상 옆 캐시로 남긴다.
    움직임은 앞 장과의 차이의 평균 — 정수 합이라 장마다 따로 셈한 값과 비트까지 같다."""
    n = 96 * 54; cap = int(probe(mp4)[0]['nb_frames']) + 64
    a = np.empty((cap, n), np.uint8); got = 0
    p = subprocess.Popen([ffmpeg(), '-v', 'error', '-i', str(mp4), '-map', '0:v:0', '-fps_mode', 'passthrough', '-vf', 'scale=96:54,format=gray', '-f', 'rawvideo', '-'],
                         stdout=subprocess.PIPE)
    while True:
        buf = p.stdout.read(n * 300)
        if not buf:
            break
        r = np.frombuffer(buf, np.uint8).reshape(-1, n)
        if got + len(r) > len(a):
            a = np.concatenate([a, np.empty((len(r) + 300, n), np.uint8)])
        a[got:got + len(r)] = r; got += len(r)
    if p.wait():
        fail(f'{mp4}: 회색 장면 디코드가 실패했다(ffmpeg 종료 {p.returncode})')
    a = a[:got]
    mot = np.zeros(got, np.float32)
    for i in range(1, got, 4096):           # 4096장씩 — int16 사본이 커지지 않게
        j = min(got, i + 4096)
        mot[i:j] = np.abs(a[i:j].astype(np.int16) - a[i - 1:j - 1].astype(np.int16)).mean(1)
    save_motion(mp4, mot)
    c = gray_cache(mp4); tmp = c.with_name(f'{c.stem}.{os.getpid()}.tmp.npz')
    np.savez_compressed(tmp, frames=a, key=np.array(motion_key(mp4))); _swap(tmp, c)
    return a, mot


def gray(mp4):
    """(장면, 움직임 표) — 영상 옆 두 캐시의 키가 맞으면 읽고, 아니면 scan으로 디코드해 남긴다."""
    c, m, k = gray_cache(mp4), motion_cache(mp4), motion_key(mp4)
    if c.exists() and m.exists() and m.with_suffix('.key').exists() and m.with_suffix('.key').read_text() == k:
        with np.load(c) as z:
            if str(z['key']) == k:
                return z['frames'], np.load(m)
    return scan(mp4)


def motion(mp4, cache=None):
    """프레임마다 앞 프레임과의 차이(96×54 회색 평균 절대차). 캐시는 키가 같을 때만 쓴다 — 자리는 cache(편집 도구가 제 폴더를 줄 때),
    주지 않으면 영상 옆(motion_cache, 만들기가 쓰는 자리)."""
    c = Path(cache) if cache else motion_cache(mp4); kf = c.with_suffix('.key')
    if c.exists() and kf.exists() and kf.read_text() == motion_key(mp4):
        return np.load(c)
    a = gray(mp4)[1]
    if cache:
        save_motion(mp4, a, c)
    return a


def thumbs(mp4, idx):
    """프레임 번호 idx의 96×54 회색 장면(int16) — 장면 캐시에서 읽는다(없으면 끝까지 한 번 디코드해 남긴다)."""
    a = gray(mp4)[0]
    return {int(k): a[int(k)].astype(np.int16) for k in idx if 0 <= int(k) < len(a)}


WORKERS = min(8, os.cpu_count() or 4)


def later(fn, *a):
    """fn(*a)을 딴 실(daemon — 앞에서 멈추면 기다리지 않고 끝난다)에서 돌리기 시작하고, 부르면 그 결과(또는 그 실패)를 돌려주는 함수를 돌려준다.
    만들기가 오래 걸리는 디코드(움직임 표 · 검사에 쓸 옛 장면)를 다른 일과 겹쳐 하는 데 쓴다."""
    import threading
    box = {}

    def run():
        try:
            box['v'] = fn(*a)
        except BaseException as e:   # 실패(SystemExit)도 부른 쪽에서 그대로 올린다
            box['e'] = e
    t = threading.Thread(target=run, daemon=True); t.start()

    def get():
        t.join()
        if 'e' in box:
            raise box['e']
        return box['v']
    return get


def pmap(fn, items):
    """items마다 fn을 함께 돌려 차례대로 돌려준다 — 서로 기대지 않는 ffmpeg 일(새 음성 풀기 · 최고점 누르기 · 들리는 크기 · 장면 뽑기)에만 쓴다.
    결과는 차례대로 혼자 돌린 것과 같고, 실패는 차례상 첫 실패를 그대로 올린다."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(WORKERS) as ex:
        fs = [ex.submit(fn, it) for it in items]
        return [f.result() for f in fs]


# ---------- 초안 ----------
def draft(mp4, srt, plan, cue_files):
    if Path(plan).exists():
        fail(f'{plan}: 이미 있다 — 초안은 덮어쓰지 않는다(사람이 고친 판을 지키려고)')
    _, _, dur = probe(mp4)
    B = read_srt(srt, dur)
    norm = lambda s: re.sub(r'\s', '', s)
    units = []
    if cue_files:
        cues = []
        for f in cue_files:
            j = json.loads(Path(f).read_text(encoding='utf-8')); cues += j['cues'] if isinstance(j, dict) else j
        i = 0
        for c in cues:
            want, acc, a = norm(c['text']), '', i
            while i < len(B) and len(acc) < len(want):
                acc += norm(B[i][2]); i += 1
            if acc != want:
                fail(f'큐 {c["id"]}: 자막 {a}번({s2t(B[a][0]) if a < len(B) else "끝"})부터의 글이 큐 글과 다르다 — {want[:30]!r} ↔ {acc[:30]!r}')
            units.append({'id': c['id'], '구간': str(c.get('segment') or c.get('scene') or ''), '자막': [a, i - 1], '글': c['text']})
        if i != len(B):
            fail(f'자막 {i}번({s2t(B[i][0])})부터 {len(B) - i}개가 어느 큐에도 들지 않는다')
    else:
        units = [{'id': f'b{k}', '구간': '', '자막': [k, k], '글': b[2]} for k, b in enumerate(B)]
    read = []
    for k, u in enumerate(units):
        a, z = u['자막']
        read += [f'{u["id"]} 자막 {j}→{j + 1} {s2t(B[j][1])} 틈 {B[j + 1][0] - B[j][1]:.2f}초' for j in range(a, z) if B[j + 1][0] - B[j][1] < 0.3]
        nx = units[k + 1] if k + 1 < len(units) else None
        last = sentences(u['글'])[-1] if u['글'] else ''
        u['쉼뒤'] = '전환' if nx and u['구간'] and nx['구간'] and u['구간'] != nx['구간'] else ('결과' if ACT.search(last) else '큐')
    Path(plan).write_text(json.dumps({'영상': str(Path(mp4).resolve()), '자막': str(Path(srt).resolve()), '쉼': {'큐': 1.0, '결과': 1.5, '전환': 1.8},
                                      '잘라낼': [], '글상자': [], '단위': units}, ensure_ascii=False, indent=1), encoding='utf-8')
    cnt = {c: sum(u['쉼뒤'] == c for u in units[:-1]) for c in CLASS}
    print(json.dumps({'계획': str(plan), '자막': len(B), '단위': len(units), '쉼뒤': cnt, '읽을 곳(한 큐 안 0.3초 미만)': read}, ensure_ascii=False, indent=1))


# ---------- 만들기 ----------
class Map:
    """옛 시각 → 새 시각. 자른 프레임 [fa, fb)와 넣은 멈춤(프레임 k 뒤에 n장)."""

    def __init__(self, cuts, ins):
        self.cuts = sorted(map(tuple, cuts)); self.ins = sorted(map(tuple, ins))

    def __call__(self, x):
        f = x * FPS; d = 0.0
        for fa, fb in self.cuts:
            if f >= fb:
                d -= fb - fa
            elif f > fa:
                d -= f - fa
        for k, n in self.ins:
            if f >= k + 1:
                d += n
        return x + d / FPS

    def dump(self):
        return {'fps': FPS, '잘라낸 프레임': self.cuts, '멈춤(프레임 뒤에 장수)': self.ins}

    @classmethod
    def load(cls, f):
        j = json.loads(Path(f).read_text(encoding='utf-8'))
        return cls(j['잘라낸 프레임'], j['멈춤(프레임 뒤에 장수)'])


def load_plan(pf):
    pf = Path(pf); P = json.loads(pf.read_text(encoding='utf-8'))
    rel = lambda s: Path(s) if Path(s).is_absolute() else (pf.parent / s).resolve()
    P['영상'], P['자막'] = rel(P['영상']), rel(P['자막'])
    for u in P['단위']:
        if u.get('새음성'):
            u['새음성'] = rel(u['새음성'])
    return P


def voice_info(path, sr, uid):
    """새 음성: 소리, 말 시작 · 끝(파일 안 초), 0.12초 이상 무음 칸들."""
    if not Path(path).is_file():
        fail(f'단위 {uid}: 새 음성 파일이 없다 — {path}')
    x = decode_audio(path, sr); d = db10(x, sr)
    if not len(d) or d.max() < 30:
        fail(f'단위 {uid}: 새 음성 {path}에 소리가 없다')
    thr = speech_thr(d) - 5
    act = np.where(d > thr)[0]
    # 끝 딸깍: ElevenLabs eleven_v4(글자 시각과 함께 산 음성)는 말을 마치고 0.5~1초 쉰 뒤 파일 맨 끝 10~130 ms에 다음 소리의 머리 같은 딸깍을 남길 때가 있다
    # (1-04 음성 112개 가운데 25개, 최고 −14 dBFS — 받아쓰기가 「자,」로 들었다). 말로 두면 결과에 그 소리가 들리고 말 끝이 파일 끝으로 밀린다.
    # 진짜 말은 뒤에 무음이 붙어 파일 끝에 닿지 않으므로, 파일 끝에 닿은 TAIL_MAX 이하 소리가 TAIL_GAP 이상 무음 뒤에 있을 때만 지운다.
    if len(act) and act[-1] >= len(d) - 3:
        k = act[-1]
        while k > 0 and d[k - 1] > thr:
            k -= 1
        before = act[act < k]
        if act[-1] - k + 1 <= TAIL_MAX * 100 and len(before) and k - before[-1] - 1 >= TAIL_GAP * 100:
            x = x.copy(); x[k * (sr // 100):] = 0; act = before
            print(f'단위 {uid}: 새 음성 끝 딸깍 {len(x) / sr - k / 100:.2f}초를 지움({k / 100:.2f}초부터, 앞 무음 {(k - before[-1] - 1) / 100:.2f}초)')
    on, off = act[0] / 100, (act[-1] + 1) / 100
    sil, runs, k = d <= thr, [], act[0]
    while k <= act[-1]:
        if sil[k]:
            j = k
            while j <= act[-1] and sil[j]:
                j += 1
            if j - k >= 12:
                runs.append((k / 100, j / 100))
            k = j
        else:
            k += 1
    merged = []                            # 0.12초보다 짧은 소리로 갈라진 무음은 하나로 본다(숨소리 · 입소리)
    for a, b in runs:
        if merged and a - merged[-1][1] < 0.12:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return x, on, off, merged


def limit(x, sr):
    """옛 말 크기에 맞춰 키운 새 음성의 순간 최고점만 −1.5 dBFS 아래로 누른다(ffmpeg alimiter). 합본(join.py)이 맞춘 −16 LUFS 판은
    말 크기를 맞추면 원본 TTS의 최고점이 넘친다 — 이득을 낮추면 새 말만 작게 들린다.
    넘치는 값을 잃지 않게 s(2 이상, 최고점이 int16 안에 드는 정수)로 나눠 넣고 limit을 0.84/s로 준다 — 전에는 늘 2로 나눠, 최고점이 2배를 넘으면
    누르기 전에 잘렸다(1-04 C094 소리맞춤 이득 3.16 → 2.6배)."""
    pk = float(np.abs(x).max())
    if pk < 27500:
        return x
    s = max(2, math.ceil(pk / 32767))
    if 0.84 / s < 0.0625:                  # alimiter limit의 아래 끝(−24 dB)
        fail(f'최고점 누르기: 최고점이 {pk / 32768:.1f}배로 넘친다 — 이득이 너무 크다')
    raw = np.clip(x / s, -32768, 32767).astype(np.int16).tobytes()
    o = subprocess.run([ffmpeg(), '-v', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af',
                        f'alimiter=limit={0.84 / s:.4g}:level=false:latency=1:attack=1:release=20', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-'],
                       input=raw, capture_output=True, check=True).stdout
    y = np.frombuffer(o, np.int16).astype(np.float32) * s
    return np.concatenate([y, np.zeros(max(0, len(x) - len(y)), np.float32)])[:len(x)]


def squash(raw, out, sr):
    """최고점 누르기가 소리를 얼마나 바꿨나: 최고점(누르기 전 · 뒤, dBFS)과, 말 칸(누르기 전 소리가 큰 10ms 칸) 가운데 1 dB 넘게 줄어든 칸의 비율 ·
    가장 깊이 줄어든 dB. 누르기를 하지 않았으면(최고점이 낮으면) 비율 0."""
    d0, d1 = db10(raw, sr), db10(out, sr)
    sp = d0 > speech_thr(d0)
    drop = (d0 - d1)[sp]
    pk = lambda a: round(20 * math.log10(max(float(np.abs(a).max()), 1.0) / 32768), 1)
    return {'최고점 dBFS(누르기 전 · 뒤)': [pk(raw), pk(out)], '깎인 말 칸 비율': round(float((drop > 1.0).mean()), 3),
            '가장 깊이 깎인 dB': round(float(max(drop.max(), 0.0)), 1)}


def widen(x, sr, spans, least):
    """한 큐 안 문장 사이가 least초보다 짧으면 그 사이 가운데에 무음을 넣어 least초로 벌린다(계획의 「문장쉼」, 없으면 0 = 그대로)."""
    if not least or len(spans) < 2:
        return x, spans[-1][1], spans
    out, prev, add, new = [], 0, 0.0, []
    for i, (a, b) in enumerate(spans):
        new.append((a + add, b + add))
        if i + 1 < len(spans):
            gap = spans[i + 1][0] - b
            if gap < least:
                cut = int(round((b + gap / 2) * sr))
                out += [x[prev:cut], np.zeros(int(round((least - gap) * sr)), np.float32)]; prev = cut; add += least - gap
    out.append(x[prev:])
    return np.concatenate(out), new[-1][1], new


def split_times(on, off, runs, sents, uid, path):
    """문장마다 (시작, 끝) — 글자 수 비례 자리 근처(말 길이의 ±25%)에서, 문장 끝 쉼만큼 긴(0.3초 이상) 무음 칸 가운데 비례 자리에 가장 가까운 칸을
    순서대로 고른다(그런 칸이 없으면 가장 긴 칸, 근처에 없으면 가장 가까운 칸). 말 끝에 붙은 무음 칸은 문장 사이가 아니므로 뺀다.
    가장 긴 칸만 고르면 창이 넓은 긴 큐에서 다음 문장 끝을 집어 마지막 문장이 0초가 된다(06 C039a, 2026-11-11)."""
    if len(sents) == 1:
        return [(on, off)]
    runs = [r for r in runs if r[1] < off - 0.05]
    if len(runs) < len(sents) - 1:
        fail(f'단위 {uid}: 새 음성 {path}에서 문장 사이 무음(0.12초 이상)이 {len(runs)}곳뿐인데 문장은 {len(sents)}개다')
    L = [len(re.sub(r'\s', '', s)) for s in sents]; tot = sum(L); acc = 0; used = -1; cuts = []
    for j in range(len(sents) - 1):
        acc += L[j]; want = on + (off - on) * acc / tot
        ok_i = [i for i in range(len(runs)) if i > used and len(runs) - i >= len(sents) - 1 - j]
        near = [i for i in ok_i if abs(sum(runs[i]) / 2 - want) <= 0.25 * (off - on)]   # 숫자 · 영어는 글자 수보다 길게 읽혀 비례 자리가 빗나간다
        long_ = [i for i in near if runs[i][1] - runs[i][0] >= 0.3]
        i = (min(long_, key=lambda i: abs(sum(runs[i]) / 2 - want)) if long_ else max(near, key=lambda i: runs[i][1] - runs[i][0])) if near             else min(ok_i, key=lambda i: abs(sum(runs[i]) / 2 - want))
        used = i; cuts.append(runs[i])
    return list(zip([on] + [b for a, b in cuts], [a for a, b in cuts] + [off]))


def act_time(u, ss, spans):
    """붙임 글자: 새글에서 조작 낱말이 끝나는 자리의 새 음성 안 시각. 그 문장의 말 길이(spans)를 그 문장 글자 수(빈칸 뺌)에 비례로 나눈다.
    낱말은 조작말(새글에 한 번), 없으면 새글에 하나뿐인 조작 낱말(ACT)의 어절 끝이다."""
    t, w = u['새글'].strip(), u.get('조작말')
    if w is not None:
        hits = [m.end() for m in re.finditer(re.escape(w), t)] if w else []
        if len(hits) != 1:
            fail(f'단위 {u["id"]}: 조작말 {w!r}가 새글에 {len(hits)}번 나온다 — 한 번만 나오는 말로 적는다')
        end = hits[0]
    else:
        hits = list(ACT.finditer(t))
        if len(hits) != 1:
            fail(f'단위 {u["id"]}: 붙임 글자인데 새글의 조작 낱말이 {len(hits)}개다({[m.group() for m in hits]}) — 조작초에 맞출 낱말을 조작말로 적는다')
        end = hits[0].end() + re.search(r'\s|$', t[hits[0].end():]).start()
    nsp = lambda s: len(re.sub(r'\s', '', s))
    pos = 0
    for s, (a, b) in zip(ss, spans):
        p = t.index(s, pos); pos = p + len(s)
        if end <= pos:
            return a + (b - a) * nsp(t[p:end]) / nsp(s)
    fail(f'단위 {u["id"]}: 조작 낱말 끝(글자 {end})이 새글의 문장 밖이다')


# ---------- 글상자 꼴 ----------
def hexrgb(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def box_style(g, i, W, H):
    """글상자 i번의 꼴을 읽어 상자 자리 · 크기를 셈한다. 꼴이 없으면 None(drawtext — 화면 아래 가운데 검은 상자). 틀린 값은 좌표를 대고 멈춘다."""
    who = f'글상자 {i}번(단위 {g.get("단위")})'
    extra = sorted(set(g) - {'단위', '글', '꼴'})
    if extra:
        fail(f'{who}: 모르는 칸 {extra} — 글상자 칸은 단위 · 글 · 꼴이다')
    st = g.get('꼴')
    if st is None:
        return None
    if not isinstance(st, dict):
        fail(f'{who}: 꼴 {st!r} — 칸 이름과 값의 묶음({" · ".join(STYLE)})으로 적는다')
    coord = isinstance(st.get('자리'), list)
    need = [k for k in STYLE if not (coord and k == '여백')]
    miss, extra = [k for k in need if k not in st], sorted(set(st) - set(need))
    if miss or extra:
        fail(f'{who}: 꼴의 ' + ' · '.join(s for s in (f'빠진 칸 {miss}' if miss else '', f'모르는 칸 {extra}' if extra else '') if s)
             + f' — 꼴은 {" · ".join(need)}를 다 적는다' + ('(좌표 자리는 여백을 쓰지 않는다)' if coord else ''))
    px = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
    pair = lambda v: isinstance(v, list) and len(v) == 2 and all(px(t) for t in v)

    def bad(k, want):
        fail(f'{who}: 꼴 {k} {st[k]!r} — {want}')
    if coord and not pair(st['자리']):
        bad('자리', '[x, y](0 이상 정수 px, 상자 왼쪽 위) 또는 ' + ' · '.join(CORNERS))
    if not coord and st['자리'] not in CORNERS:
        bad('자리', ' · '.join(CORNERS) + ' 가운데 하나 또는 [x, y]')
    if not coord and not pair(st['여백']):
        bad('여백', '[가로, 세로](화면 가장자리에서 상자 바깥까지, 0 이상 정수 px)')
    for k in ('바탕', '글자색'):
        if not (isinstance(st[k], str) and re.fullmatch(r'#[0-9a-fA-F]{6}', st[k])):
            bad(k, '"#RRGGBB"')
    if not (px(st['크기']) and 10 <= st['크기'] <= 120):
        bad('크기', '글자 px, 10~120 정수')
    if not isinstance(st['굵게'], bool):
        bad('굵게', 'true · false')
    if not pair(st['안쪽']):
        bad('안쪽', '[가로, 세로](글과 상자 테두리 사이, 0 이상 정수 px)')
    if not (isinstance(st['투명도'], (int, float)) and not isinstance(st['투명도'], bool) and 0 <= st['투명도'] < 1):
        bad('투명도', '바탕의 투명도 0 이상 1 미만(0 = 꽉 찬 바탕)')
    if not px(st['둥글기']):
        bad('둥글기', '모서리 반지름, 0 이상 정수 px')
    t = g['글']
    if '\n' in t:
        fail(f'{who}: 꼴을 준 글상자는 한 줄이다 — 글에 줄바꿈이 있다')
    fonts = FONTS_BOLD if st['굵게'] else FONTS
    font = next((f for f in fonts if Path(f).is_file()), None)
    if not font:
        fail(f'{who}: 맑은 고딕{" Bold" if st["굵게"] else ""}이 없다 — {" · ".join(fonts)} 중 하나에 둔다(클라우드는 CLAUDE.md 7절 「덱 렌더」의 글꼴 설치)')
    from PIL import ImageFont
    f = ImageFont.truetype(font, st['크기']); asc, desc = f.getmetrics()
    w = math.ceil(f.getlength(t)) + 2 * st['안쪽'][0]; h = asc + desc + 2 * st['안쪽'][1]
    if 2 * st['둥글기'] > min(w, h):
        bad('둥글기', f'상자 {w}×{h}px 짧은 변의 절반({min(w, h) // 2}) 이하')
    if coord:
        x, y = st['자리']
    else:
        mx, my = st['여백']
        x = mx if '왼쪽' in st['자리'] else W - mx - w
        y = my if '위' in st['자리'] else H - my - h
    if x < 0 or y < 0 or x + w > W or y + h > H:
        fail(f'{who}: 상자 왼쪽 위 ({x}, {y}) · 크기 {w}×{h}px가 화면 {W}×{H} 밖으로 나간다 — 자리 {st["자리"]!r}'
             + (f' · 여백 {st["여백"]}' if not coord else ''))
    return {**st, 'font': font, 'x': x, 'y': y, 'w': w, 'h': h}


def box_png(b, text, path):
    """꼴 상자를 RGBA PNG로 그린다 — 둥근 바탕은 4배로 그려 줄여 가장자리를 부드럽게 하고, 글자는 제 크기로 그려 얹는다(글의 윗줄이 안쪽 세로 여백에 닿는다)."""
    from PIL import Image, ImageDraw, ImageFont
    S = 4
    big = Image.new('RGBA', (b['w'] * S, b['h'] * S), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle([0, 0, b['w'] * S - 1, b['h'] * S - 1], radius=b['둥글기'] * S,
                                          fill=hexrgb(b['바탕']) + (round(255 * (1 - b['투명도'])),))
    bg = big.resize((b['w'], b['h']), Image.LANCZOS)
    fg = Image.new('RGBA', bg.size, (0, 0, 0, 0))
    ImageDraw.Draw(fg).text(tuple(b['안쪽']), text, font=ImageFont.truetype(b['font'], b['크기']), fill=hexrgb(b['글자색']) + (255,), anchor='la')
    Image.alpha_composite(bg, fg).save(path)


def box_area(rb, W, H):
    """검사가 견주지 않을 글상자 자리(화면 px x0, y0, x1, y1). 기록 「글상자」 줄 [시작, 끝, 글(, 꼴 상자)] — 꼴 상자는 그린 자리,
    꼴 없는 상자(drawtext)는 화면 아래 가운데에 서는 높이의 가로 띠 전체(글 너비는 drawtext가 정하므로 띠로 넉넉히 덮는다)."""
    if len(rb) > 3:
        (x, y), (w, h) = rb[3]['자리'], rb[3]['크기']
        return x, y, x + w, y + h
    fs = H / 30
    return 0, H - H / 12 - 1.6 * fs - DRAWTEXT_PAD, W, H - H / 12 + 0.4 * fs + DRAWTEXT_PAD


def build(pf, out):
    P = load_plan(pf); out = Path(out)
    if out.exists():
        fail(f'{out}: 이미 있다 — 출력은 매번 새 이름으로 만든다')
    v, a, dur = probe(P['영상'])
    if not v or not a:
        fail(f'{P["영상"]}: 화면이나 소리 스트림이 없다')
    if v['r_frame_rate'] != '30/1':
        fail(f'{P["영상"]}: {v["r_frame_rate"]} fps — 30 fps 영상만 다룬다')
    NF = int(v['nb_frames']); SR = int(a['sample_rate']); spf = SR // FPS
    B = read_srt(P['자막'], NF / FPS)
    req = {'잇기': P.get('문장쉼', 0.0), **P['쉼']}   # 잇기 = 한 문맥 — 큐 쉼은 넣지 않고 문장 사이 쉼만 지킨다(따로 산 두 음성이 맞붙지 않게)
    U, seen = P['단위'], 0
    for u in U:
        a0, z0 = u['자막']
        if a0 != seen or z0 < a0:
            fail(f'단위 {u["id"]}: 자막 묶음 {u["자막"]} — {seen}번부터 빈틈없이 차례로 묶어야 한다')
        seen = z0 + 1
        if u.get('쉼뒤', '큐') not in CLASS:
            fail(f'단위 {u["id"]}: 쉼뒤 {u.get("쉼뒤")!r}는 {CLASS} 가운데 하나여야 한다')
        if u.get('쉼뒤') == FOLLOW:
            s = u.get('따라하기초')
            if isinstance(s, bool) or not isinstance(s, (int, float)) or s <= 0:
                fail(f'단위 {u["id"]}: 쉼뒤가 따라하기면 따라하기초(0보다 큰 초)를 적는다 — 지금 {s!r}')
        elif '따라하기초' in u:
            fail(f'단위 {u["id"]}: 따라하기초는 쉼뒤가 따라하기일 때만 쓴다(지금 쉼뒤 {u.get("쉼뒤", "큐")!r})')
        if u.get('새음성') and u.get('붙임') not in ATTACH:
            fail(f'단위 {u["id"]}: 새음성이 있으면 붙임을 {" · ".join(ATTACH)} 가운데 하나로 정한다')
        if u.get('새음성') and u.get('뺌'):
            fail(f'단위 {u["id"]}: 새음성과 뺌을 함께 줄 수 없다')
        u['s'], u['e'] = B[a0][0], B[z0][1]
        if (u.get('붙임') == '글자') != ('조작초' in u) or ('조작말' in u and u.get('붙임') != '글자'):
            fail(f'단위 {u["id"]}: 조작초는 붙임 글자에 꼭 쓰고 조작초 · 조작말은 붙임 글자에만 쓴다 — 지금 붙임 {u.get("붙임")!r} · 조작초 {u.get("조작초")!r}')
        if u.get('붙임') == '글자':
            c = u['조작초']
            if isinstance(c, bool) or not isinstance(c, (int, float)) or not u['s'] + 0.1 <= c <= u['e'] - 0.1:
                fail(f'단위 {u["id"]}: 조작초 {c!r}가 옛 말 {u["s"]:.2f}~{u["e"]:.2f}초의 가운데(시작 +0.1 ~ 끝 −0.1초)에 있지 않다 — 끝의 조작이면 붙임 앞, 시작이면 뒤를 쓴다')
    if seen != len(B):
        fail(f'단위가 자막 {seen}번부터 {len(B) - seen}개를 덮지 않는다')
    loud = P.get('소리맞춤')
    if loud is not None and loud not in LOUD:
        fail(f'소리맞춤 {loud!r} — {" · ".join(LOUD)}만 쓴다(편 전체 옛 말 기준을 쓰지 않는 까닭은 머리말 「소리 크기」), 옛 방식이면 칸을 지운다')
    W, H = int(v['width']), int(v['height'])
    styles = [box_style(g, i, W, H) for i, g in enumerate(P.get('글상자', []))]
    x = decode_audio(P['영상'], SR)
    x = np.concatenate([x, np.zeros(max(0, NF * spf - len(x)), np.float32)])[:NF * spf]
    d0 = db10(x, SR); thr = speech_thr(d0)
    # 자르기 — cutx는 (fa, fb, 녹임 장수), cuts는 시각을 셀 때 뺀 구간(녹임이 있으면 [fa, fb + 녹임) — 뒤 창이 앞 창에 겹쳐 사라지므로)
    cutx = []
    for j, c in enumerate(P.get('잘라낼', [])):
        if not isinstance(c, list) or len(c) not in (2, 3):
            fail(f'잘라낼 {j}번 {c!r}: [시작초, 끝초] 또는 [시작초, 끝초, 녹임초]로 적는다')
        c0, c1 = c[0], c[1]
        fa, fb = round(c0 * FPS), round(c1 * FPS)
        if not 0 <= fa < fb <= NF:
            fail(f'잘라낼 {c0}-{c1}초가 영상(0-{NF / FPS:.2f}초) 밖이다')
        for i, (s, e, _) in enumerate(B):
            if s < fb / FPS and e > fa / FPS and not (s >= fa / FPS and e <= fb / FPS):
                fail(f'잘라낼 {c0}-{c1}초에 자막 {i}번({s2t(s)}~{s2t(e)})이 걸친다 — 말을 자르게 된다')
        for t in (fa / FPS, fb / FPS):
            if 0 < t < NF / FPS and d0[max(0, int(t * 100) - 2):int(t * 100) + 3].max() >= thr:
                fail(f'잘라낼 {c0}-{c1}초: 자르는 자리 {t:.2f}초에 말소리가 있다')
        n = 0
        if len(c) == 3:
            z = c[2]
            if isinstance(z, bool) or not isinstance(z, (int, float)) or z <= 0 or abs(z * 10 - round(z * 10)) > 1e-6:
                fail(f'잘라낼 {j}번 {c0}-{c1}초: 녹임 {z!r}초 — 0.1초의 배수(0.1 · 0.2 · …)로 적는다(영상 길 17 끝의 0.1초 격자). 녹이지 않으면 셋째 값을 지운다')
            n = round(z * FPS)
            if fa - n < 0 or fb + n > NF:
                fail(f'잘라낼 {j}번 {c0}-{c1}초: 녹임 {z}초의 앞 창({(fa - n) / FPS:.2f}초~) · 뒤 창(~{(fb + n) / FPS:.2f}초)이 영상(0-{NF / FPS:.2f}초) 밖이다')
            for side, w0, w1 in (('앞', fa - n, fa), ('뒤', fb, fb + n)):
                for i, (s, e, _) in enumerate(B):
                    if s < w1 / FPS and e > w0 / FPS:
                        fail(f'잘라낼 {j}번 {c0}-{c1}초: 녹임 {side} 창 {w0 / FPS:.2f}~{w1 / FPS:.2f}초에 자막 {i}번({s2t(s)}~{s2t(e)})이 걸친다'
                             ' — 녹임을 줄이거나 자를 자리를 말에서 띄운다')
                if d0[int(w0 / FPS * 100):int(math.ceil(w1 / FPS * 100))].max(initial=-60) >= thr:
                    fail(f'잘라낼 {j}번 {c0}-{c1}초: 녹임 {side} 창 {w0 / FPS:.2f}~{w1 / FPS:.2f}초에 말소리가 있다 — 겹치면 두 소리가 섞인다')
        cutx.append((fa, fb, n))
    for p, q in zip(sorted(cutx), sorted(cutx)[1:]):
        if p[1] + p[2] > q[0] - q[2]:
            fail(f'잘라낼 {p[0] / FPS:.2f}-{p[1] / FPS:.2f}초와 {q[0] / FPS:.2f}-{q[1] / FPS:.2f}초가 (녹임 창까지) 겹친다')
    cuts = [(fa, fb + n) for fa, fb, n in cutx]
    keep = [u for u in U if not any(u['s'] >= fa / FPS and u['e'] <= fb / FPS for fa, fb in cuts)]
    ids = {u['id'] for u in keep}
    for g in P.get('글상자', []):
        if g['단위'] not in ids:
            fail(f'글상자: 단위 {g["단위"]}가 남는 단위에 없다')
    # 바꾼 · 뺀 단위의 옛 말 비우기
    y = x.copy(); ramp = int(0.01 * SR)

    def mute(a0, z0):
        i0, i1 = max(0, int(a0 * SR)), min(len(y), int(z0 * SR))
        y[i0:i1] = 0
        if i0 - ramp > 0: y[i0 - ramp:i0] *= np.linspace(1, 0, ramp)
        if i1 + ramp < len(y): y[i1:i1 + ramp] *= np.linspace(0, 1, ramp)

    for k, u in enumerate(keep):
        if not (u.get('새음성') or u.get('뺌')):
            continue
        lo = max(u['s'] - 0.05, (keep[k - 1]['e'] + 0.02) if k else 0)
        hi = min(u['e'] + 0.15, (keep[k + 1]['s'] - 0.05) if k + 1 < len(keep) else NF / FPS)
        for t0, t1 in ((lo - 0.3, lo), (hi, hi + 0.3)):
            seg = d0[max(0, int(t0 * 100)):max(0, int(t1 * 100))]
            owner = [w for w in keep if w is not u and w['s'] - 0.1 < t1 and w['e'] + 0.1 > t0]
            cut_away = any(fa / FPS <= max(t0, 0) and t1 <= fb / FPS for fa, fb in cuts)   # 잘라내는 자리의 말은 화면과 함께 빠진다
            if len(seg) and (seg > thr).sum() >= 12 and not owner and not cut_away:
                fail(f'단위 {u["id"]}: 비운 자리({lo:.2f}~{hi:.2f}초) 밖 {t0:.2f}~{t1:.2f}초에 옛 말이 남는다 — 자막 시각을 확인한다')
        od = d0[int(u['s'] * 100):int(u['e'] * 100)]
        u['old_db'] = float(np.median(od[od > thr])) if (od > thr).any() else None
        mute(lo, hi)
    for fa, fb, n in cutx:                 # 녹임: 앞 창 소리를 뒤 창 소리로 서서히 바꾼다(뒤 창은 시각 셈의 cuts로 빠진다)
        if n:
            L = n * spf; wv = (np.arange(L, dtype=np.float32) + 0.5) / L
            y[(fa - n) * spf:fa * spf] = y[(fa - n) * spf:fa * spf] * (1 - wv) + y[fb * spf:fb * spf + L] * wv
    d = db10(y, SR)
    quiet = lambda t, w=0.02: d[max(0, int((t - w) * 100)):int((t + w) * 100) + 1].max(initial=-60) < thr

    def match_loud(k, u, vx, on, off):
        """새 음성 vx를 앞뒤 바뀌지 않은 옛 말의 들리는 크기에 맞춘다 — 이득 → 최고점 누르기 → 다시 재기를 기준에 LOUD_TOL 안으로 닿을 때까지 되풀이한다.
        새 음성은 말이 든 자리 [on, off](파일 앞뒤 무음을 뺀 첫 말 ~ 끝 말)만 잰다 — 기준인 옛 말도 자막 블록 안만 재고, 검사도 결과에서 그 자리만 다시 잰다.
        파일 전체를 재면 무음에 걸친 0.4초 측정 칸들이 값을 끌어내려, 짧은 새 말일수록 그만큼 더 키워 놓는다(2-04 1차: 0.8초 조각 g1403 +0.8 LU,
        1.6초 조각 g0403_3 +1.0 LU 크게 놓여 검사에 걸렸다).
        다음 이득은 할선법으로 정한다: 앞 두 번의 (이득 dB, 잰 LUFS)로 「이득 1 dB에 오르는 LU」(기울기)를 재서 남은 차 ÷ 기울기만큼 더한다
        (처음 한 번은 기울기 1). 누르기가 이득을 먹을수록 기울기가 1보다 작아져, 남은 차만큼만 더하는 되풀이보다 빨리 닿는다.
        LOUD_TRIES번 안에 닿지 않거나 기울기가 LOUD_SLOPE 아래로 떨어지면(더 올려도 닿지 않고 소리만 뭉개진다) 좌표를 대고 멈춘다."""
        nb = [next((w for w in reversed(keep[:k]) if not (w.get('새음성') or w.get('뺌'))), None),
              next((w for w in keep[k + 1:] if not (w.get('새음성') or w.get('뺌'))), None)]
        nb = [w for w in nb if w]
        if not nb:
            fail(f'단위 {u["id"]}: 소리맞춤 앞뒤인데 앞뒤에 바뀌지 않은 옛 말 단위가 없다')
        ids = [w['id'] for w in nb]
        ref = loudness(np.concatenate([x[int(w['s'] * SR):int(w['e'] * SR)] for w in nb]), SR, f'단위 {u["id"]}의 기준 옛 말 {ids}')
        talk = slice(int(on * SR), int(off * SR))
        raw = loudness(vx[talk], SR, f'단위 {u["id"]}의 새 음성 {u["새음성"]}')
        gdb, pts = ref - raw, []               # (이득 dB, 맞춘 LUFS)
        while True:
            vg = limit(vx * 10 ** (gdb / 20), SR); got = loudness(vg[talk], SR, f'단위 {u["id"]}의 맞춘 새 음성'); pts.append((gdb, got))
            if abs(got - ref) <= LOUD_TOL:
                break
            slope = 1.0 if len(pts) == 1 else (pts[-1][1] - pts[-2][1]) / (pts[-1][0] - pts[-2][0])
            why = (f'{len(pts)}번 재도 닿지 않는다' if len(pts) >= LOUD_TRIES else
                   f'이득을 {pts[-1][0] - pts[-2][0]:+.2f} dB 바꿔도 {pts[-1][1] - pts[-2][1]:+.3f} LU만 바뀐다(기울기 {slope:.3f} < {LOUD_SLOPE})'
                   if slope < LOUD_SLOPE else '')
            if why:
                st = squash(vx * 10 ** (gdb / 20), vg, SR)
                fail(f'단위 {u["id"]}: 새 음성을 기준 {ref:.2f} LUFS(옛 말 {ids})에 맞추지 못했다 — {why}. 잰 차례 {[round(v, 2) for _, v in pts]} LUFS, '
                     f'이득 {10 ** (gdb / 20):.2f}, 최고점 {st["최고점 dBFS(누르기 전 · 뒤)"]} dBFS, 깎인 말 칸 {st["깎인 말 칸 비율"]:.1%}(최고점 누르기가 이득을 먹는다)')
            gdb += (ref - got) / min(slope, 1.0)
        g = 10 ** (gdb / 20)
        return vg, g, {'기준': ids, '기준 LUFS': round(ref, 2), '새 음성 LUFS': round(raw, 2), '맞춘 LUFS': round(got, 2),
                       '잰 차례 LUFS': [round(v, 2) for _, v in pts], **squash(vx * g, vg, SR)}
    # 새 음성 — 단위마다 따로인 ffmpeg 일(풀기 · 누르기 · 들리는 크기)은 함께 돌리고(pmap), 그동안 옛 영상의 장면 · 움직임 표(캐시가 없으면 끝까지 한 번
    # 디코드해 영상 옆에 남긴다)를 딴 실에서 읽는다
    gin = later(gray, P['영상'])
    new = [(k, u) for k, u in enumerate(keep) if u.get('새음성')]
    prep = []
    for (k, u), (vx, on, off, runs) in zip(new, pmap(lambda ku: voice_info(ku[1]['새음성'], SR, ku[1]['id']), new)):
        ss = sentences(u['새글']); vd = db10(vx, SR)
        g = 10 ** ((u['old_db'] - float(np.median(vd[vd > vd.max() - 30]))) / 20) if u['old_db'] is not None else 1.0
        spans = split_times(on, off, runs, ss, u['id'], u['새음성'])
        vx, off, spans = widen(vx, SR, spans, P.get('문장쉼', 0.0))
        prep.append((k, u, vx, on, off, ss, g, spans))
    fit = pmap(lambda p: match_loud(*p[:5]) if loud else (limit(p[2] * p[6], SR), p[6], None), prep)
    for (k, u, vx, on, off, ss, g, spans), (vg, g, snd) in zip(prep, fit):
        if snd is not None:
            u['소리'] = snd
        u.update(vx=vg, on=on, off=off, ss=ss, gain=g, spans=spans)
        # 맞춤: 옛 영상 시각 at에 새 음성 파일 안 시각 vat를 놓는다 — 앞 = 옛 말 끝 · 새 말 끝, 뒤 = 옛 말 시작 · 새 말 시작, 글자 = 조작초 · 조작 낱말 끝
        u['at'], u['vat'] = {'앞': (u['e'], off), '뒤': (u['s'], on)}.get(u['붙임']) or (u['조작초'], act_time(u, ss, spans))
    # 틈과 멈출 프레임
    mot = gin()[1]
    if len(mot) != NF:
        fail(f'움직임 표 프레임 {len(mot)} ≠ 영상 {NF}')
    cutf = set()                           # 멈춤을 두지 않을 프레임: 빠지는 프레임과 녹임 앞 창(섞인 화면이라 옛 프레임과 다르다)
    for fa, fb, n in cutx:
        cutf.update(range(fa - n, fb + n))

    def pick(lo, hi, who):
        best = None
        for k in range(max(1, math.ceil(lo * FPS) - 1), min(NF - 2, int(hi * FPS)) + 1):
            t = (k + 1) / FPS
            if not lo - 1e-9 <= t <= hi + 1e-9 or k in cutf or (k + 1) in cutf or not quiet(t):
                continue
            sc = float(mot[k] + mot[k + 1])
            if best is None or sc <= best[0] + 0.02:
                best = (min(sc, best[0]) if best else sc, k, sc)
        if best is None:
            fail(f'{who}: {lo:.2f}~{hi:.2f}초에 소리가 조용한 프레임이 없다 — 쉼을 넣을 자리가 없다')
        return best[1], best[2]

    def window(lo, hi):
        for fa, fb in cuts:
            if fa / FPS <= lo < fb / FPS:
                lo = fb / FPS
        return lo, hi

    def change_after(t):
        """t 뒤 첫 장면 전환(프레임 차이 SCENE 이상)의 시각. 없으면 영상 끝."""
        f = np.where(mot[int(math.ceil(t * FPS)):] >= SCENE)[0]
        return (int(math.ceil(t * FPS)) + int(f[0])) / FPS if len(f) else NF / FPS

    def change_before(t):
        """t 앞 마지막 장면 전환의 시각(그 프레임부터 새 장면). 없으면 0."""
        f = np.where(mot[:int(t * FPS) + 1] >= SCENE)[0]
        return int(f[-1]) / FPS if len(f) else 0.0

    gaps = []
    for k, u in enumerate(keep):          # 단위 k 앞의 틈
        lo, hi = window(keep[k - 1]['e'] + 0.08 if k else 0.0, u['s'] - 0.05)
        if hi - lo < 0.04:
            lo, hi = window((keep[k - 1]['e'] - 0.03) if k else 0.0, u['s'] + 0.01)
        gaps.append({'lo': lo, 'hi': hi, 'n': 0})
    gaps.append({'lo': keep[-1]['e'] + 0.08, 'hi': NF / FPS - 0.05, 'n': 0})
    # 바꾼 말이 길면 먼저 같은 장면의 말 없는 화면으로 흘려보낸다 — 장면 전환은 넘지 않는다(말과 화면의 차례를 지킨다).
    # 맞춘 자리(at) 앞의 새 말은 앞 장면 전환(또는 앞 말) 뒤부터 at까지(앞 틈), 뒤의 새 말은 at부터 다음 장면 전환(또는 다음 말) 전까지(뒤 틈)에 든다.
    # 붙임 앞은 앞 틈만, 뒤는 뒤 틈만, 글자는 둘 다 쓴다. 모자란 만큼만 그 장면 안의 가장 가만한 프레임에서 멈춘다.
    for k, u in enumerate(keep):
        if not u.get('새음성'):
            continue
        if u['붙임'] != '앞':
            u['edge_b'] = min(change_after(u['e']), keep[k + 1]['s'] if k + 1 < len(keep) else NF / FPS)
            g = gaps[k + 1]; g['hi'] = max(g['lo'] + 0.04, min(g['hi'], u['edge_b'] - 1 / FPS))
        if u['붙임'] != '뒤':
            u['edge_a'] = max(change_before(u['s']), keep[k - 1]['e'] if k else 0.0)
            g = gaps[k]; g['lo'] = min(g['hi'] - 0.04, max(g['lo'], u['edge_a']))
    need = set(range(1, len(keep))) | {k for k, u in enumerate(keep) if u.get('새음성') and u['붙임'] != '뒤'}         | {k + 1 for k, u in enumerate(keep) if u.get('새음성') and u['붙임'] != '앞'}
    for k in sorted(need):
        g = gaps[k]; g['who'] = f'{keep[k - 1]["id"] if k else "처음"} ~ {keep[k]["id"] if k < len(keep) else "끝"}'
        g['k'], g['mot'] = pick(g['lo'], g['hi'], g['who']); g['p'] = (g['k'] + 1) / FPS
    mc = Map(cuts, [])                     # 자르기만 넣은 시각
    for k, u in enumerate(keep):
        if u.get('새음성'):
            pre, post = u['vat'] - u['on'], u['off'] - u['vat']   # 앞은 post 0, 뒤는 pre 0
            if u['붙임'] != '뒤':          # 새 말 시작이 앞 장면 전환(또는 앞 말 끝)보다 앞서지 않게
                g = gaps[k]; g['n'] += max(0, math.ceil((pre - (mc(u['at']) - mc(min(u['edge_a'], g['p'])))) * FPS))
            if u['붙임'] != '앞':          # 새 말 끝이 다음 장면 전환(또는 다음 말 시작)을 넘지 않게
                g = gaps[k + 1]; g['n'] += max(0, math.ceil((post - (mc(max(u['edge_b'], g['p'])) - mc(u['at']))) * FPS))

    def O(k):
        """단위 k 안의 새 시각 = 자르기만 넣은 시각 + 틈 0~k에 넣은 멈춤. 시각이 아니라 틈의 차례로 센다 — 말이 맞닿은 틈에서는
        멈출 프레임이 앞 말 끝보다 조금 앞에 놓일 수 있는데, 시각으로 세면 그 멈춤이 앞 말(붙임 앞)까지 밀어 틈이 벌어지지 않는다."""
        return sum(g['n'] for g in gaps[:k + 1]) / FPS

    def span(k):
        u = keep[k]
        if not u.get('새음성'):
            return mc(u['s']) + O(k), mc(u['e']) + O(k)
        s = mc(u['at']) + O(k) - (u['vat'] - u['on']); return s, s + (u['off'] - u['on'])   # at은 뒤 틈(k+1)의 멈춤 앞이라 O(k)로 센다

    for k in range(1, len(keep)):
        if keep[k - 1].get('뺌') or keep[k].get('뺌'):
            continue
        want = gap_need(keep[k - 1], req)
        have = span(k)[0] - span(k - 1)[1]
        if have < want - 1e-6:
            gaps[k]['n'] += math.ceil((want - have) * FPS - 1e-6)
    m = Map(cuts, [(g['k'], g['n']) for g in gaps if g['n']])
    order = sorted([g for g in gaps if g['n']], key=lambda g: g['k'])
    # 소리 잇기
    aud, f0 = [], 0

    def keep_frames(s, e):
        segs = [(s, e)]
        for fa, fb in cuts:
            nx = []
            for p, q in segs:
                if fb <= p or fa >= q: nx.append((p, q))
                else:
                    if p < fa: nx.append((p, fa))
                    if fb < q: nx.append((fb, q))
            segs = nx
        return segs

    for g in order:
        aud += [y[p * spf:q * spf] for p, q in keep_frames(f0, g['k'] + 1)]
        aud.append(np.zeros(g['n'] * spf, np.float32)); f0 = g['k'] + 1
    aud += [y[p * spf:q * spf] for p, q in keep_frames(f0, NF)]
    Y = np.concatenate(aud)
    NFo = NF - sum(fb - fa for fa, fb in cuts) + sum(g['n'] for g in order)
    if len(Y) != NFo * spf:
        fail(f'내부 오류: 소리 표본 {len(Y)} ≠ 프레임 {NFo} × {spf}')
    # 새 음성 얹기 · 자막
    blocks, boxes = [], []
    for k, u in enumerate(keep):
        a0, z0 = u['자막']
        if u.get('뺌'):
            continue
        if not u.get('새음성'):
            blocks += [[mc(B[j][0]) + O(k), mc(B[j][1]) + O(k), B[j][2]] for j in range(a0, z0 + 1)]
        else:
            s, e = span(k); T = s - u['on']; i0 = int(round(T * SR))
            if s < -0.005:
                fail(f'단위 {u["id"]}: 새 말이 영상 처음보다 앞에 놓인다({s:.2f}초)')
            vx = u['vx'][max(0, -i0):]; i0 = max(0, i0)   # 영상 첫머리에 붙은 말이면 파일의 말 앞 무음만 잘라 낸다(말은 자르지 않는다)
            seg = vx[:max(0, len(Y) - i0)]; Y[i0:i0 + len(seg)] += seg
            blocks += [[T + p, T + q, t] for (p, q), t in zip(u['spans'], u['ss'])]   # 새 말은 옛 블록 수와 상관없이 문장마다 한 블록(긴 새 글이 한 블록에 몰리지 않게)
            if '소리' in u:
                u['소리']['새 시각'] = [round(s, 3), round(e, 3)]   # 검사가 결과 영상에서 이 자리를 다시 잰다
        for gi, gx in enumerate(P.get('글상자', [])):
            if gx['단위'] == u['id']:
                s, e = span(k); boxes.append((s, e + 1.0, gx['글'], styles[gi]))
    if np.abs(Y).max() >= 32767:
        fail(f'새 음성을 얹은 소리가 넘친다(최고 {np.abs(Y).max():.0f}) — 이득 {[round(u.get("gain", 1), 2) for u in keep if u.get("새음성")]}')
    # 화면
    tmp = Path(tempfile.mkdtemp(prefix='쉼넣기_', dir=out.parent))
    fc = []
    if cuts:
        fc.append("select='not(" + '+'.join(f'between(n\\,{fa}\\,{fb - 1})' for fa, fb, n in cutx) + ")'")   # 녹임 뒤 창은 아래 녹임 단계가 뺀다
    fc.append(f'setpts=N/{FPS}/TB')
    removed = lambda k: sum(min(fb, k + 1) - fa for fa, fb in cuts if fa <= k)
    # 녹임 단계(앞에서부터): 그때 흐름에서 앞 창은 ps ~ ps+n-1, 뒤 창은 바로 뒤 n장 — 흐름을 앞 창 끝에서 둘로 나눠 xfade로 n장 겹친다
    fades = [((fa - n) - removed(fa - n - 1), n) for fa, fb, n in sorted(cutx) if n]
    tail = [f'loop=loop={g["n"]}:size=1:start={g["k"] - removed(g["k"]) + LOOP_SHIFT}' for g in sorted(order, key=lambda g: -g['k'])]
    tail.append(f'settb=1/{FPS},setpts=N')   # 프레임 하나가 1/30초 — 아래 출력은 passthrough라 덧붙이지 않는다
    font = next((f for f in FONTS if Path(f).is_file()), None)
    if any(b[3] is None for b in boxes) and not font:
        fail(f'글상자에 쓸 맑은 고딕이 없다 — {" · ".join(FONTS)} 중 하나에 둔다(클라우드는 CLAUDE.md 7절 「덱 렌더」의 글꼴 설치)')
    pngs = []
    for i, (s, e, t, b) in enumerate(boxes):
        if b is not None:                  # 꼴 상자 — PNG로 그려 아래에서 overlay로 얹는다
            pngs.append((tmp / f'box{i}.png', s, e, b)); box_png(b, t, pngs[-1][0]); continue
        (tmp / f'box{i}.txt').write_text(t, encoding='utf-8')
        esc = lambda p: str(p).replace('\\', '/').replace(':', '\\:')
        tail.append(f"drawtext=fontfile='{esc(font)}':textfile='{esc(tmp / f'box{i}.txt')}':fontsize=h/30:fontcolor=white:box=1:boxcolor=black@0.75:"
                    f"boxborderw={DRAWTEXT_PAD}:x=(w-text_w)/2:y=h-text_h-h/12:enable='between(t\\,{s:.3f}\\,{e:.3f})'")
    if fades:
        ch = ['[0:v]' + ','.join(fc + [f'settb=1/{FPS}', 'setpts=N']) + '[c0]']
        for j, (ps, n) in enumerate(fades):
            ch += [f'[c{j}]split[a{j}][b{j}]', f'[a{j}]trim=end_frame={ps + n}[a{j}t]', f'[b{j}]trim=start_frame={ps + n},setpts=PTS-STARTPTS[b{j}t]',
                   f'[a{j}t][b{j}t]xfade=transition=fade:duration={n / FPS:.6f}:offset={ps / FPS:.6f},setpts=N[c{j + 1}]']
        graph = ';'.join(ch) + f';[c{len(fades)}]' + ','.join(tail)
    else:
        graph = '[0:v]' + ','.join(fc + tail)
    for j, (p, s, e, b) in enumerate(pngs):   # 입력 0 영상 · 1 소리 · 2 장, 꼴 상자 PNG는 3번부터
        graph += f"[o{j}];[o{j}][{3 + j}:v]overlay=x={b['x']}:y={b['y']}:enable='between(t\\,{s:.3f}\\,{e:.3f})'"
    (tmp / 'fc.txt').write_text(graph + '[v]', encoding='utf-8')
    pre = {'멈춤(프레임 뒤에 장수)': m.dump()['멈춤(프레임 뒤에 장수)'], '녹임': [{'프레임': [fa, fb, n]} for fa, fb, n in sorted(cutx) if n]}
    old = {k: gin()[0][k].astype(np.int16) for k in check_frames(pre, m)[2] if k < NF} if pre['멈춤(프레임 뒤에 장수)'] or pre['녹임'] else None   # 검사에 쓸 옛 장면
    gin = None                               # 옛 영상 장면(수백 MB)을 굽기 전에 놓는다
    wav = tmp / 'a.wav'
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(wav)],
                   input=np.clip(Y, -32768, 32767).astype(np.int16).tobytes(), check=True)
    chs = [(m(s), m(e), t) for s, e, t in chapters(P['영상'])]
    meta = tmp / '장.txt'; write_chapters(meta, [c for c in chs if c[1] > c[0]])
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-i', str(P['영상']), '-i', str(wav), '-i', str(meta), *[a for p, *_ in pngs for a in ('-i', str(p))],
                    *fc_file(tmp / 'fc.txt'),
                    '-map', '[v]', '-map', '1:a', '-map_chapters', '2', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(CRF), '-pix_fmt', 'yuv420p',
                    '-fps_mode', 'passthrough', '-c:a', 'aac', '-b:a', '160k', '-ar', str(SR), '-ac', '1', '-movflags', '+faststart', str(out)], check=True)
    write_srt(out.with_suffix('.srt'), blocks)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    rec = {'계획': str(Path(pf).resolve()), '원본': str(P['영상']), '원본 프레임': NF, '출력 프레임': NFo, **m.dump(),
           '멈춤': [{'자리': g['who'], '옛 시각': round(g['p'], 3), '초': round(g['n'] / FPS, 3), '움직임': round(g['mot'], 2)} for g in order],
           '바꾼 단위': [{'id': u['id'], '붙임': u['붙임'], '맞춘 옛 시각': round(u['at'], 2), '새 말 초': round(u['off'] - u['on'], 2), '옛 말 초': round(u['e'] - u['s'], 2),
                      '이득': round(u['gain'], 2), **({'소리': u['소리']} if '소리' in u else {})} for u in keep if u.get('새음성')],
           '뺀 단위': [u['id'] for u in U if u not in keep or u.get('뺌')],
           '글상자': [[round(s, 2), round(e, 2), t] + ([{'자리': [b['x'], b['y']], '크기': [b['w'], b['h']]}] if b else []) for s, e, t, b in boxes],
           **({'녹임': [{'옛 시각': [round(fa / FPS, 3), round(fb / FPS, 3)], '초': round(n / FPS, 3), '프레임': [fa, fb, n]} for fa, fb, n in sorted(cutx) if n]}
              if fades else {})}
    Path(str(out.with_suffix('')) + '_시각.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
    res = check(out, out.with_suffix('.srt'), plan=P, keep=keep, rec=rec, m=m, quiet_out=True, old=old)
    sheet(out, cutx, order, m)
    lu = [u for u in rec['바꾼 단위'] if '소리' in u]
    worst = lambda key: (lambda w: [w['id'], w['소리'][key]])(max(lu, key=lambda w: w['소리'][key]))
    print(json.dumps({'출력': str(out), '길이': round(NFo / FPS, 2), '원본 길이': round(NF / FPS, 2), '늘어난 초': round((NFo - NF) / FPS, 2),
                      '멈춤 수': len(order), '바꾼 단위': len(rec['바꾼 단위']), '뺀 단위': len(rec['뺀 단위']),
                      **({'소리맞춤': {'단위': len(lu), '잰 횟수 최대': max(len(w['소리']['잰 차례 LUFS']) for w in lu),
                                    '깎인 말 칸 비율 최대': worst('깎인 말 칸 비율'), '가장 깊이 깎인 dB 최대': worst('가장 깊이 깎인 dB')}} if lu else {}),
                      '검사': res}, ensure_ascii=False, indent=1))


def fill(pf, pairs):
    """계획의 단위마다 지금 큐 글을 옛 글(「글」)과 견주어 새글 · 새음성 · 붙임 · 뺌을 다시 채운다. 「붙임고정」 단위는 사람이 정한 붙임(과 조작초 · 조작말)을
    지우거나 다시 정하지 않고, 그 단위의 글이 바뀌지 않았으면(새음성이 없으면) 멈춘다."""
    pf = Path(pf); P = json.loads(pf.read_text(encoding='utf-8'))
    now = {}
    for pair in pairs:
        qf, _, vd = pair.partition('=')
        if not vd:
            fail(f'{pair}: <큐.json>=<음성 폴더> 꼴로 준다')
        for c in json.loads(Path(qf).read_text(encoding='utf-8'))['cues']:
            if c['id'] in now:
                fail(f'큐 {c["id"]}가 {now[c["id"]][2]}와 {qf}에 함께 있다')
            now[c['id']] = (c['text'], Path(vd), qf)
    B = read_srt((pf.parent / P['자막']) if not Path(P['자막']).is_absolute() else P['자막'])
    cut = lambda u: any(c0 <= B[u['자막'][0]][0] and B[u['자막'][1]][1] <= c1 for c0, c1, *_ in P.get('잘라낼', []))   # 셋째 값(녹임)은 여기서 쓰지 않는다
    n = d = 0
    for u in P['단위']:
        if '붙임고정' in u and u['붙임고정'] is not True:
            fail(f'단위 {u["id"]}: 붙임고정은 true로만 적는다(풀려면 키를 지운다) — 지금 {u["붙임고정"]!r}')
        fixed = u.get('붙임고정') is True
        for k in ('새글', '새음성', '뺌') + (() if fixed else ('붙임',)):
            u.pop(k, None)
        if cut(u):
            continue
        if u['id'] not in now:
            u['뺌'] = True; d += 1; continue
        t, vd, _ = now[u['id']]
        if t != u['글']:
            mp3 = vd / f'{u["id"]}.mp3'
            if not mp3.is_file():
                fail(f'단위 {u["id"]}: 글이 바뀌었는데 새 음성 {mp3}가 없다 — voice.py로 먼저 산다')
            got = json.loads(mp3.with_suffix('.json').read_text(encoding='utf-8')).get('text')
            if got != t:
                fail(f'단위 {u["id"]}: {mp3.with_suffix(".json")}의 글이 큐 글과 다르다 — 옛 음성이다, voice.py로 다시 산다')
            u['새글'] = t; u['새음성'] = os.path.relpath(mp3.resolve(), pf.parent.resolve()).replace(os.sep, '/')
            if not fixed:
                u['붙임'] = '앞' if ACT.search(sentences(t)[-1]) else '뒤'
            n += 1
    for u in P['단위']:
        if u.get('붙임고정') and (not u.get('새음성') or u.get('붙임') not in ATTACH):
            fail(f'단위 {u["id"]}: 붙임고정인데 새음성 {u.get("새음성")!r} · 붙임 {u.get("붙임")!r} — 글이 바뀐 단위에 붙임({" · ".join(ATTACH)})과 함께 둔다')
    pf.write_text(json.dumps(P, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    mid = [u['id'] for u in P['단위'] if u.get('붙임') == '뒤' and not u.get('붙임고정') and u.get('새글') and ACT.search(u['새글'])]
    print(f'바꿈 {n} · 뺌 {d} {[u["id"] for u in P["단위"] if u.get("뺌")]} · 붙임 앞 {sum(u.get("붙임") == "앞" for u in P["단위"])}'
          f' · 붙임고정 {[u["id"] for u in P["단위"] if u.get("붙임고정")]} · 가운데 조작 후보(붙임 뒤인데 조작 낱말) {mid} — {pf}')


def sheet(out, cutx, order, m):
    """자른 자리(녹인 자리는 녹임 가운데)와 움직임 중에 멈춘 자리(움직임 1 이상)의 앞 · 뒤 장면을 한 장에."""
    from PIL import Image, ImageDraw
    pts = [('자름', m(fa / FPS)) if not n else (f'녹임 {n / FPS:.1f}초', m(fa / FPS) - n / FPS / 2) for fa, fb, n in cutx] \
        + [(f'멈춤 {g["who"]} 움직임 {g["mot"]:.1f}', m(g['p'])) for g in order if g['mot'] >= 1.0]
    if not pts:
        return
    end = probe(out)[2] - 0.1                # 영상 끝에 놓인 자른 자리에서 끝을 넘어 뽑지 않게
    pts = pts[:40]; S = Image.new('RGB', (960, 180 * len(pts)), 'white'); dr = ImageDraw.Draw(S)

    def grab(rc):                            # 한 장면 — 장면마다 따로인 ffmpeg라 함께 뽑는다(pmap)
        r, c, t = rc; f = out.with_name(f'_s{r}{c}.png')
        subprocess.run([ffmpeg(), '-v', 'error', '-y', '-ss', f'{min(end, max(0, t)):.3f}', '-i', str(out), '-frames:v', '1', '-vf', 'scale=320:180',
                        str(f)], check=True)
        im = Image.open(f); im.load(); f.unlink()
        return im
    cells = [(r, c, t + dt) for r, (lab, t) in enumerate(pts) for c, dt in enumerate((-0.2, 0.0, 0.2))]
    for (r, c, _), im in zip(cells, pmap(grab, cells)):
        S.paste(im, (c * 320, r * 180))
    for r, (lab, t) in enumerate(pts):
        dr.text((4, r * 180 + 4), f'{t:.2f}s {lab}', fill='red')
    S.save(str(out.with_suffix('')) + '_이음새.jpg', quality=85)


# ---------- 검사 ----------
def check_frames(rec, m):
    """검사가 견줄 프레임: 멈춤마다 (옛 k, 장수 n) → 결과 첫 프레임, 녹임마다 (fa, fb, n, 결과의 녹임 첫 프레임 o), 옛 영상 · 결과 영상에서 읽을 번호.
    만들기는 이 번호로 옛 장면을 굽는 동안 미리 읽는다."""
    want = {(k, n): round(m(k / FPS) * FPS) for k, n in rec['멈춤(프레임 뒤에 장수)']}
    fades = [(fa, fb, n, round(m((fa - n) / FPS) * FPS)) for fa, fb, n in (f['프레임'] for f in rec.get('녹임', []))]
    old_idx = [k for k, n in want] + [k + 1 for k, n in want] + [i for fa, fb, n, o in fades for i in (fa - n - 1, fa - n + n // 2, fb + n // 2, fb + n) if i >= 0]
    new_idx = [nk + j for (k, n), nk in want.items() for j in (0, n, n + 1)] + [i for fa, fb, n, o in fades for i in (o - 1, o + n // 2, o + n) if i >= 0]
    return want, fades, old_idx, new_idx


def check(mp4, srt, plan=None, keep=None, rec=None, m=None, quiet_out=False, old=None):
    """old: 만들기가 이미 읽어 둔 옛 장면({번호: 장면}). 없으면 여기서 읽는다.
    만들기에서 부르면(rec) 결과 영상을 끝까지 한 번 디코드해, 견줄 장면과 함께 결과의 움직임 표 · 장면 캐시를 영상 옆에 남긴다(둘째 계획이 다시 디코드하지 않게)."""
    v, a, _ = probe(mp4)
    NF = int(v['nb_frames']); SR = int(a['sample_rate'])
    frames = rec and plan and (rec['멈춤(프레임 뒤에 장수)'] or rec.get('녹임'))
    if frames:
        want, fades, old_idx, new_idx = check_frames(rec, m)
        new_get = later(thumbs, mp4, new_idx)                # 소리 검사와 겹쳐 결과 영상을 디코드한다(결과의 움직임 표 · 장면 캐시도 남는다)
        old_get = (lambda: old) if old is not None else later(thumbs, plan['영상'], old_idx)
    elif rec:
        new_get = later(scan, mp4)                           # 견줄 장면이 없어도 둘째 계획을 위해 결과의 움직임 표 · 장면 캐시를 남긴다
    x = decode_audio(mp4, SR); va, aa = NF / FPS, len(x) / SR
    lu = [r for r in (rec or {}).get('바꾼 단위', []) if '소리' in r]   # 소리맞춤: 결과 영상에서 그 새 말을 다시 잰다(AAC로 다시 눌러도 ±0.5 LU 안)
    lu_get = later(pmap, lambda r: loudness(x[int(r['소리']['새 시각'][0] * SR):int(r['소리']['새 시각'][1] * SR)], SR, f'결과의 단위 {r["id"]}'), lu)
    bad = []
    if abs(va - aa) > 0.1:
        bad.append(f'길이: 화면 {va:.3f}초 · 소리 {aa:.3f}초 — 0.1초 넘게 다르다')
    if rec and NF != rec['출력 프레임']:
        bad.append(f'프레임: 출력 {NF} ≠ 계획 {rec["출력 프레임"]}')
    B = read_srt(srt, va)
    d = db10(x, SR); thr = speech_thr(d)
    for i, (s, e, t) in enumerate(B):
        seg = d[int(s * 100):int(e * 100)]
        if not len(seg) or (seg > thr).mean() < 0.3:
            bad.append(f'자막 {i}번 {s2t(s)} {t[:20]!r}: 그 안에 말소리가 거의 없다')
        if (d[int(s * 100):int(s * 100) + 25] > thr).sum() == 0:
            bad.append(f'자막 {i}번 {s2t(s)}: 시작 0.25초 안에 말이 시작되지 않는다')
    for i in range(len(B) - 1):
        g0, g1 = B[i][1], B[i + 1][0]
        if g1 - g0 >= 0.3:
            mid = d[int((g0 + 0.1) * 100):int((g1 - 0.08) * 100)]
            if len(mid) and (mid > thr).sum() >= 15:      # 0.15초 넘게 이어지는 소리 = 말(클릭 소리는 짧다)
                bad.append(f'자막 {i}→{i + 1}번 사이 {s2t(g0)}~{s2t(g1)}: 말소리가 있다(자막이 소리와 어긋남)')
    if keep is not None:
        ends, pos = {}, 0
        for u in keep:
            if u.get('뺌'):
                continue
            nb = len(sentences(u['새글'])) if u.get('새음성') else u['자막'][1] - u['자막'][0] + 1
            ends[pos + nb - 1] = (u.get('쉼뒤', '큐'), u.get('따라하기초')); pos += nb
        for i in range(len(B) - 1):
            c, fs = ends.get(i, (None, None))
            need = float(fs) if c == FOLLOW else plan.get('문장쉼', 0.0) if c == '잇기' else plan['쉼'][c] if c else 0.0
            if c and B[i + 1][0] - B[i][1] < need - 0.035:
                bad.append(f'자막 {i}→{i + 1}번 {s2t(B[i][1])}: {B[i + 1][0] - B[i][1]:.2f}초 < {c} {need}초')
    else:
        bad += [f'자막 {i}→{i + 1}번 {s2t(B[i][1])}: {B[i + 1][0] - B[i][1]:.2f}초 붙음' for i in range(len(B) - 1) if B[i + 1][0] - B[i][1] < 0.3]
    if rec and plan and (rec['멈춤(프레임 뒤에 장수)'] or rec.get('녹임')):
        W, H = int(v['width']), int(v['height'])
        areas = [(b[0] - 0.05, b[1] + 0.05, box_area(b, W, H)) for b in rec.get('글상자', [])]

        def dif(p, q, j):
            """결과 프레임 j와 옛 프레임의 차이(96×54 회색 평균 절대차) — 결과 시각 j에 떠 있는 글상자 자리는 빼고 잰다(옛 프레임에는 글상자가 없다)."""
            ok = np.ones((54, 96), bool)
            for s, e, (x0, y0, x1, y1) in areas:
                if s <= j / FPS <= e:
                    ok[max(0, int(y0 / H * 54) - 1):math.ceil(y1 / H * 54) + 1, max(0, int(x0 / W * 96) - 1):math.ceil(x1 / W * 96) + 1] = False
            return float(np.abs(p - q)[ok.ravel()].mean())
        old, new = old_get(), new_get()
        for (k, n), nk in want.items():
            if nk not in new or nk + n + 1 not in new:
                bad.append(f'멈춤 옛 프레임 {k}: 결과 프레임 {nk}을 읽지 못했다'); continue
            e0, e1, e2 = dif(new[nk], old[k], nk), dif(new[nk + n], old[k], nk + n), dif(new[nk + n + 1], old[k + 1], nk + n + 1)
            if max(e0, e1, e2) > 3.0:
                bad.append(f'멈춤 옛 프레임 {k}({k / FPS:.2f}초) → 결과 {nk}~{nk + n}: 프레임이 맞지 않는다(차이 {e0:.1f} · {e1:.1f} · {e2:.1f})')
        for fa, fb, n, o in fades:          # xfade fade: 녹임 i번째 장 = 앞 창 i번째 × (1 − i/n) + 뒤 창 i번째 × i/n, 녹임 뒤 첫 장 = 뒤 창 다음 프레임
            i = n // 2
            if o + n not in new or o + i not in new:
                bad.append(f'녹임 옛 {fa / FPS:.2f}-{fb / FPS:.2f}초: 결과 프레임 {o}~{o + n}을 읽지 못했다'); continue
            e0 = dif(new[o - 1], old[fa - n - 1], o - 1) if o >= 1 and fa - n >= 1 else 0.0
            e1 = dif(new[o + i], old[fa - n + i] * (1 - i / n) + old[fb + i] * (i / n), o + i)
            e2 = dif(new[o + n], old[fb + n], o + n)
            if max(e0, e1, e2) > 3.0:
                bad.append(f'녹임 옛 {fa / FPS:.2f}-{fb / FPS:.2f}초 → 결과 {o}~{o + n - 1}: 녹인 화면이 앞 · 섞음 · 뒤와 맞지 않는다(차이 {e0:.1f} · {e1:.1f} · {e2:.1f})')
    for r, got in zip(lu, lu_get()):
        if abs(got - r['소리']['맞춘 LUFS']) > 0.5:
            bad.append(f'단위 {r["id"]} {s2t(r["소리"]["새 시각"][0])}: 결과에서 잰 들리는 크기 {got} LUFS가 맞춘 {r["소리"]["맞춘 LUFS"]} LUFS와 0.5 LU 넘게 다르다')
    if rec and not frames:
        new_get()
    out = {'화면 초': round(va, 3), '소리 초': round(aa, 3), '자막': len(B), '문제': len(bad), '문제 목록': bad[:30]}
    if bad:
        if not quiet_out:
            print(json.dumps(out, ensure_ascii=False, indent=1))
        fail(f'{mp4}: 검사 문제 {len(bad)}곳 — 첫 곳: {bad[0]}')
    return out


# ---------- 시험 ----------
# ---------- 화면바꿈 ----------
SWAP_KEYS = ('원본초', '시작', '끝', '녹임앞', '녹임뒤', '까닭')
SWAP_TOL = 4.0   # 96×54 회색 평균 절대차 — 같은 프레임을 한 번 더 인코딩한 차는 1 남짓, 다른 장면은 SCENE(8) 이상


def frame_small(mp4, t):
    """mp4의 t초 프레임 하나를 96×54 회색으로."""
    o = subprocess.run([ffmpeg(), '-v', 'error', '-ss', f'{t:.3f}', '-i', str(mp4), '-frames:v', '1', '-vf', 'scale=96:54,format=gray',
                        '-f', 'rawvideo', '-'], capture_output=True).stdout
    if len(o) != 96 * 54:
        fail(f'{mp4}: {t:.2f}초 프레임을 읽지 못함')
    return np.frombuffer(o, np.uint8).astype(np.int16)


def swap_list(spec, dur):
    """바꿈.json → [(원본초, 시작, 끝, 녹임앞, 녹임뒤, 번호)] 시작 차례. 틀린 표는 바꿈 번호를 대고 멈춘다."""
    S = json.loads(Path(spec).read_text(encoding='utf-8'))
    sw = S.get('바꿈') if isinstance(S, dict) else None
    if not isinstance(sw, list) or not sw:
        fail(f'{spec}: 「바꿈」 목록이 없거나 비었다')
    out = []
    for i, x in enumerate(sw, 1):
        if not isinstance(x, dict) or set(x) != set(SWAP_KEYS):
            fail(f'바꿈 {i}: 칸은 {" · ".join(SWAP_KEYS)} 여섯이어야 한다 — 지금 {sorted(x) if isinstance(x, dict) else x}')
        src, a, b, fi, fo = (float(x[k]) for k in SWAP_KEYS[:5])
        if not 0 <= a < b <= dur:
            fail(f'바꿈 {i}: 창 {a}~{b}초가 영상(0~{dur:.2f}초) 밖이거나 거꾸로다')
        if not 0 <= src < dur:
            fail(f'바꿈 {i}: 원본초 {src}가 영상(0~{dur:.2f}초) 밖이다')
        if fi < 0 or fo < 0 or fi + fo > b - a:
            fail(f'바꿈 {i}: 녹임앞 {fi} + 녹임뒤 {fo}가 음수이거나 창 길이 {b - a:.2f}초보다 길다')
        if not str(x['까닭']).strip():
            fail(f'바꿈 {i}: 까닭이 비었다')
        out.append((src, a, b, fi, fo, i))
    out.sort(key=lambda y: y[1])
    for p_, q in zip(out, out[1:]):
        if q[1] < p_[2]:
            fail(f'바꿈 {p_[5]} · {q[5]}: 창이 겹친다({p_[1]}~{p_[2]} · {q[1]}~{q[2]}초)')
    return out


def swap_check(src, out, sw, dur):
    """결과 길이, 창 가운데(얹은 프레임)와 창 앞뒤 0.1초(입력 그대로)를 견준다."""
    d2 = probe(out)[2]
    if abs(d2 - dur) > 0.05:
        fail(f'{out}: 길이 {d2:.3f}초가 입력 {dur:.3f}초와 다르다')
    for s_, a, b, fi, fo, i in sw:
        m = (a + fi + b - fo) / 2
        e = float(np.abs(frame_small(out, m) - frame_small(src, s_)).mean())
        if e > SWAP_TOL:
            fail(f'바꿈 {i}: 창 가운데 {m:.2f}초가 원본초 {s_}초 프레임과 다르다(차 {e:.1f})')
        for t in (a - 0.1, b + 0.1):
            if 0 <= t < dur - 0.05 and not any(a2 <= t <= b2 for _, a2, b2, *_ in sw):
                e = float(np.abs(frame_small(out, t) - frame_small(src, t)).mean())
                if e > SWAP_TOL:
                    fail(f'바꿈 {i}: 창 밖 {t:.2f}초가 입력과 다르다(차 {e:.1f})')


def swap_frames(src, out, spec):
    """머리말 「화면바꿈」. 출력은 _만드는중 이름으로 만들어 검사를 통과한 뒤에만 출력 이름으로 바꾼다."""
    src, out = Path(src).resolve(), Path(out).resolve()
    if not src.exists():
        fail(f'{src}: 없다')
    if out.exists():
        fail(f'{out}: 이미 있다 — 덮어쓰지 않는다')
    srt = src.with_suffix('.srt')
    if not srt.exists():
        fail(f'{srt}: 입력 영상 옆에 같은 이름의 자막이 없다')
    dur = probe(src)[2]
    sw = swap_list(spec, dur)
    ff, work = ffmpeg(), out.with_name(out.stem + '_만드는중.mp4')
    with tempfile.TemporaryDirectory(prefix='화면바꿈_') as td:
        args, chains, last = [ff, '-v', 'error', '-y', '-i', str(src)], [], '0:v'
        for k, (s_, a, b, fi, fo, _) in enumerate(sw, 1):
            png = Path(td) / f'{k}.png'
            subprocess.run([ff, '-v', 'error', '-y', '-ss', f'{s_}', '-i', str(src), '-frames:v', '1', str(png)], check=True)
            d = round(b - a, 3)
            args += ['-loop', '1', '-framerate', str(FPS), '-t', f'{d + 1}', '-i', str(png)]
            f = f'[{k}:v]format=rgba,trim=duration={d}'
            if fi:
                f += f',fade=t=in:st=0:d={fi}:alpha=1'
            if fo:
                f += f',fade=t=out:st={round(d - fo, 3)}:d={fo}:alpha=1'
            chains += [f + f',setpts=PTS-STARTPTS+{a}/TB[s{k}]', f'[{last}][s{k}]overlay=eof_action=pass[v{k}]']
            last = f'v{k}'
        args += ['-filter_complex', ';'.join(chains), '-map', f'[{last}]', '-map', '0:a', '-map_chapters', '0',
                 '-c:v', 'libx264', '-preset', 'medium', '-crf', str(CRF), '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough',
                 '-c:a', 'copy', '-movflags', '+faststart', str(work)]
        subprocess.run(args, check=True)
    swap_check(src, work, sw, dur)
    work.replace(out)
    for ext in ('.srt', '_시각.json', '_이음새.jpg'):
        p_ = src.parent / (src.stem + ext)
        if p_.exists():
            (out.parent / (out.stem + ext)).write_bytes(p_.read_bytes())
    print(json.dumps({'출력': str(out), '바꿈': len(sw), 'crf': CRF}, ensure_ascii=False))


def selftest():
    """작은 합성 영상으로 ① loop 필터의 프레임 의미 ② 정상 계획(쉼 · 바꿈 앞/뒤 · 자르기 · 글상자 · 멈춤 위 글상자 · 소리맞춤 · 글상자 꼴 · 녹임)의 결과
    ③ 깨뜨린 입력의 실패 좌표를 본다."""
    import shutil
    ff = ffmpeg(); tmp = Path(tempfile.mkdtemp(prefix='쉼넣기시험_')); ok = []
    try:
        miss = [(w, s) for w, L in ACT_CASES.items() for s in L if bool(ACT.search(s)) != w]
        assert not miss, f'조작 낱말(ACT) 판정이 표와 다르다(기대, 말): {miss}'
        ok.append(f'ACT 표: 잡을 말 {len(ACT_CASES[True])} · 안 잡을 말 {len(ACT_CASES[False])}')
        fr = np.stack([np.full((16, 16), i * 10, np.uint8) for i in range(12)])
        o = subprocess.run([ff, '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '16x16', '-r', '30', '-i', '-', '-vf',
                            f"select='not(between(n\\,2\\,3))',setpts=N/30/TB,loop=loop=2:size=1:start={4 + LOOP_SHIFT},setpts=N/30/TB",
                            '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], input=fr.tobytes(), capture_output=True, check=True).stdout
        got = (np.frombuffer(o, np.uint8).reshape(-1, 256)[:, 0] // 10).tolist()
        assert got == [0, 1, 4, 5, 6, 6, 6, 7, 8, 9, 10, 11], f'loop 의미가 바뀌었다: {got} — LOOP_SHIFT를 고친다'
        ok.append('loop 의미')
        tsr = 44100; tv = np.zeros(int(2.0 * tsr), np.float32); tq = np.arange(len(tv)) / tsr
        tv[(tq >= 0.1) & (tq < 1.0)] = (6000 * np.sin(2 * np.pi * 220 * tq))[(tq >= 0.1) & (tq < 1.0)]
        for name, (b0, b1), talk_end, want, gone in (('끝 딸깍', (1.92, 2.0), 1.0, 1.0, True), ('끝에 닿은 긴 말', (1.70, 2.0), 1.0, 2.0, False),
                                                     ('짧은 무음 뒤 끝 소리', (1.92, 2.0), 1.7, 2.0, False)):
            tw = tv.copy(); tw[(tq >= 1.0) & (tq < talk_end)] = (6000 * np.sin(2 * np.pi * 220 * tq))[(tq >= 1.0) & (tq < talk_end)]
            tw[(tq >= b0) & (tq < b1)] = (6000 * np.sin(2 * np.pi * 330 * tq))[(tq >= b0) & (tq < b1)]
            tp = tmp / f'꼬리_{len(ok)}_{b0}.wav'
            subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(tsr), '-ac', '1', '-i', '-', str(tp)], input=tw.astype(np.int16).tobytes(), check=True)
            vx, _, off, _ = voice_info(tp, tsr, name)
            assert abs(off - want) <= 0.02, f'끝 딸깍 시험 {name}: 말 끝 {off:.2f}초, 기대 {want}초'
            assert (np.abs(vx[int(1.93 * tsr):]).max() < 1) == gone, f'끝 딸깍 시험 {name}: 파일 끝 소리를 지운 여부가 {not gone}이다'
        ok.append('끝 딸깍: 0.92초 무음 뒤 파일 끝 0.08초 소리는 지우고, 끝에 닿은 0.3초 말 · 0.22초 무음 뒤 0.08초 소리는 둔다')
        SR, N = 44100, 30 * 20
        frames = np.zeros((N, 72, 128), np.uint8)
        for i in range(N):   # 짝수 초는 프레임마다 밝기가 바뀌고(움직임), 홀수 초는 멈춰 있다
            frames[i] = (i * 7) % 250 if (i // 30) % 2 == 0 else ((i // 30) * 30 * 7) % 250
        frames[285:] = 255 - frames[285:]   # 9.5초에 장면 전환(프레임 차이가 크게 튄다)
        talk = [(1.0, 2.5), (2.7, 4.0), (6.0, 7.2), (7.3, 9.0), (12.0, 13.5), (16.0, 18.0)]
        x = np.zeros(N * SR // 30, np.float32); tt = np.arange(len(x)) / SR
        for a0, b0 in talk:
            sl = (tt >= a0) & (tt < b0); x[sl] = 8000 * np.sin(2 * np.pi * 220 * tt[sl])
        vid, wav = tmp / 'v.mp4', tmp / 'v.wav'
        subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(wav)], input=x.astype(np.int16).tobytes(), check=True)
        subprocess.run([ff, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '128x72', '-r', '30', '-i', '-', '-i', str(wav),
                        '-c:v', 'libx264', '-crf', '10', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', str(vid)], input=frames.tobytes(), check=True)
        srt = tmp / 'v.srt'; write_srt(srt, [[a0, b0, f'문장 {i}.'] for i, (a0, b0) in enumerate(talk)])
        nv = tmp / 'n.wav'; y = np.zeros(int(3.0 * SR), np.float32); ty = np.arange(len(y)) / SR
        for a0, b0 in ((0.05, 1.3), (1.6, 2.95)):
            sl = (ty >= a0) & (ty < b0); y[sl] = 6000 * np.sin(2 * np.pi * 300 * ty[sl])
        subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(nv)], input=y.astype(np.int16).tobytes(), check=True)
        base = {'영상': str(vid), '자막': str(srt), '쉼': {'큐': 1.0, '결과': 1.5, '전환': 1.8}, '잘라낼': [[10.0, 11.5]],
                '글상자': [{'단위': 'D', '글': 'git clone --depth 1 https://example.com/x.git'}],
                '단위': [{'id': 'A', '자막': [0, 1], '글': '문장 0. 문장 1.', '쉼뒤': '큐'},
                         {'id': 'B', '자막': [2, 2], '글': '문장 2.', '쉼뒤': '결과', '새글': '새 첫째. 새 둘째.', '새음성': str(nv), '붙임': '앞'},
                         {'id': 'C', '자막': [3, 3], '글': '문장 3.', '쉼뒤': '전환', '새글': '새 하나. 새 둘.', '새음성': str(nv), '붙임': '뒤'},
                         {'id': 'D', '자막': [4, 4], '글': '문장 4.', '쉼뒤': '큐'},
                         {'id': 'E', '자막': [5, 5], '글': '문장 5.', '쉼뒤': '큐'}]}

        def run(name, plan, expect=None):
            pf = tmp / f'{name}.json'; pf.write_text(json.dumps(plan, ensure_ascii=False), encoding='utf-8')
            try:
                build(pf, tmp / f'{name}.mp4')
            except 실패 as e:
                if expect and re.search(expect, str(e)):
                    ok.append(f'{name}: 멈춤 — {str(e)[:80]}'); return
                raise AssertionError(f'{name}: 뜻밖의 실패 {e}')
            if expect:
                raise AssertionError(f'{name}: 실패해야 하는데 통과했다')
            ok.append(f'{name}: 통과')
        run('정상', base)
        S = read_srt(tmp / '정상.srt'); r = json.loads((tmp / '정상_시각.json').read_text(encoding='utf-8'))
        # 바꾼 B · C는 옛 자막이 한 블록이어도 새 글의 문장마다 한 블록이다
        assert [t for _, _, t in S] == ['문장 0.', '문장 1.', '새 첫째.', '새 둘째.', '새 하나.', '새 둘.', '문장 4.', '문장 5.'], S
        gaps = [S[i + 1][0] - S[i][1] for i in range(len(S) - 1)]
        assert gaps[1] >= 0.999 and gaps[3] >= 1.499 and gaps[5] >= 1.799, gaps   # A→B 큐, B→C 결과, C→D 전환
        assert r['원본 프레임'] == N and r['잘라낸 프레임'] == [[300, 345]], r
        ok.append(f'정상 결과: 자막 8 · 쉼 {[round(g, 2) for g in gaps]} · 멈춤 {len(r["멈춤"])} · 글상자 {r["글상자"][0][:2]}')
        # 검사가 결과 영상을 디코드하며 남긴 캐시(영상 옆 움직임 표 · 장면)는 캐시 없이 처음부터 장마다 디코드해 잰 것과 같고, 키가 맞아 다음 계획이 그대로 쓴다
        mc_, gc_ = motion_cache(tmp / '정상.mp4'), gray_cache(tmp / '정상.mp4')
        assert mc_.exists() and gc_.exists() and mc_.with_suffix('.key').read_text() == motion_key(tmp / '정상.mp4'), (mc_, gc_)
        rows = list(frames_gray(tmp / '정상.mp4'))
        fresh = np.array([0.0] + [float(np.abs(rows[i] - rows[i - 1]).mean()) for i in range(1, len(rows))], np.float32)
        gf, gm = gray(tmp / '정상.mp4')
        assert np.array_equal(np.load(mc_), fresh) and np.array_equal(gm, fresh) and len(fresh) == r['출력 프레임'], (len(fresh), r['출력 프레임'])
        assert np.array_equal(gf.astype(np.int16), np.stack(rows)), '장면 캐시가 장마다 디코드한 장면과 다르다'
        ok.append(f'결과 캐시: {len(fresh)}장 · 움직임 표와 장면이 캐시 없이 장마다 디코드한 것과 같음({gc_.stat().st_size} 바이트)')
        cm = Map.load(tmp / '정상_시각.json')
        assert S[5][1] <= cm(9.5) + 0.05, f'붙임 뒤 새 말이 장면 전환을 넘었다: 끝 {S[5][1]:.2f} > 전환 {cm(9.5):.2f}'
        ok.append(f'장면 전환 지킴: C 끝 {S[5][1]:.2f}초 ≤ 전환 {cm(9.5):.2f}초')
        # 맞닿은 말: B 자막 끝 = C 자막 시작(틈 0) — 멈출 프레임이 B 끝보다 앞에 놓여도 B(붙임 앞)와 C 사이가 벌어져야 한다
        s5 = tmp / '맞닿음.srt'; L = [[a0, b0, f'문장 {i}.'] for i, (a0, b0) in enumerate(talk)]; L[2][1] = 7.25; L[3][0] = 7.25; write_srt(s5, L)
        tight = json.loads(json.dumps(base)); tight['자막'] = str(s5); run('맞닿은 말', tight)
        S5 = read_srt(tmp / '맞닿은 말.srt')
        assert S5[4][0] - S5[3][1] >= 1.499, f'맞닿은 말: B→C {S5[4][0] - S5[3][1]:.2f}초'
        ok.append(f'맞닿은 말 결과: B→C {S5[4][0] - S5[3][1]:.2f}초')
        # 영상 첫머리의 말을 바꿈: 첫 자막이 0.02초에 시작하고 새 음성 파일의 말은 0.05초에 시작 — 말 앞 무음만 잘라 0초부터 놓는다
        s6 = tmp / '첫머리.srt'; L = [[a0, b0, f'문장 {i}.'] for i, (a0, b0) in enumerate(talk)]; L[0][0] = 0.02; write_srt(s6, L)
        head = json.loads(json.dumps(base)); head['자막'] = str(s6)
        head['단위'][0].update({'새글': '새 첫째. 새 둘째.', '새음성': str(nv), '붙임': '뒤'}); run('첫머리 새 말', head)
        S6 = read_srt(tmp / '첫머리 새 말.srt')
        assert 0 <= S6[0][0] <= 0.05 and S6[0][2] == '새 첫째.', S6[0]
        ok.append(f'첫머리 새 말 결과: 첫 자막 {S6[0][0]:.2f}초')
        # 잇기도 문장쉼은 지킨다: B(새 음성) → C(새 음성)를 한 문맥으로 이으면 큐 쉼(1.5) 대신 문장쉼(0.5) 이상이고, 맞붙지 않는다
        tie = json.loads(json.dumps(base)); tie['문장쉼'] = 0.5; tie['단위'][1]['쉼뒤'] = '잇기'; run('잇기 문장쉼', tie)
        S7 = read_srt(tmp / '잇기 문장쉼.srt'); g7 = S7[4][0] - S7[3][1]
        assert 0.499 <= g7 < 1.4, f'잇기: B→C {g7:.2f}초'
        ok.append(f'잇기 문장쉼 결과: B→C {g7:.2f}초')
        # 따라하기: A 뒤를 큐(1.0) 대신 그 단위의 따라하기초(3.0)만큼 벌린다 — 「쉼」에 따라하기 값이 없어도 된다
        fol = json.loads(json.dumps(base)); fol['단위'][0].update({'쉼뒤': '따라하기', '따라하기초': 3.0}); run('따라하기', fol)
        S8 = read_srt(tmp / '따라하기.srt'); g8 = S8[2][0] - S8[1][1]
        assert 2.999 <= g8 < 3.5, f'따라하기: A→B {g8:.2f}초'
        ok.append(f'따라하기 결과: A→B {g8:.2f}초')
        # 붙임 글자: B(옛 말 6.0~7.2초)의 조작이 6.6초에 있다 — 새 글 첫 문장 끝(조작말 「첫째.」)이 6.6초의 새 시각에 와야 한다.
        # 앞이었다면 그 자리는 옛 말 끝(7.2초)에서 둘째 문장 길이(약 1.65초)만큼 앞이라 어긋난다
        mid = json.loads(json.dumps(base)); mid['단위'][1].update({'붙임': '글자', '조작초': 6.6, '조작말': '첫째.'}); run('붙임 글자', mid)
        S9 = read_srt(tmp / '붙임 글자.srt'); m9 = Map.load(tmp / '붙임 글자_시각.json')
        assert S9[2][2] == '새 첫째.' and abs(S9[2][1] - m9(6.6)) <= 0.04, f'붙임 글자: 조작말 끝 {S9[2][1]:.2f}초 ≠ 조작 {m9(6.6):.2f}초'
        assert S9[2][0] >= S9[1][1] + 0.999 and S9[4][0] - S9[3][1] >= 1.499, S9   # A→B 큐, B→C 결과는 그대로 지킨다
        ok.append(f'붙임 글자 결과: 조작말 끝 {S9[2][1]:.2f}초 = 조작 {m9(6.6):.2f}초 · B→C {S9[4][0] - S9[3][1]:.2f}초')
        bad = json.loads(json.dumps(base)); bad['단위'][1]['붙임'] = '글자'; run('글자 조작초 없음', bad, r'단위 B: 조작초는 붙임 글자에 꼭')
        bad = json.loads(json.dumps(base)); bad['단위'][1].update({'붙임': '글자', '조작초': 6.6}); run('글자 조작 낱말 없음', bad, r'단위 B: 붙임 글자인데 새글의 조작 낱말이 0개')
        bad = json.loads(json.dumps(base)); bad['단위'][0]['쉼뒤'] = '따라하기'; run('따라하기초 없음', bad, r'단위 A: 쉼뒤가 따라하기면 따라하기초')
        bad = json.loads(json.dumps(base)); bad['단위'][0]['따라하기초'] = 3.0; run('따라하기 아닌데 초', bad, r'단위 A: 따라하기초는 쉼뒤가 따라하기일 때만')
        bad = json.loads(json.dumps(base)); bad['단위'][2]['새음성'] = str(tmp / '없음.wav'); run('없는 음성', bad, r'단위 C: 새 음성 파일이 없다')
        s2 = tmp / '겹침.srt'; L = [[a0, b0, f'문장 {i}.'] for i, (a0, b0) in enumerate(talk)]; L[3][0] = 7.0; write_srt(s2, L)
        bad = json.loads(json.dumps(base)); bad['자막'] = str(s2); run('겹치는 큐', bad, r'자막 2번.*3번.*겹친다')
        s3 = tmp / '긴.srt'; write_srt(s3, [[a0 + 5, b0 + 5, f'문장 {i}.'] for i, (a0, b0) in enumerate(talk)])
        bad = json.loads(json.dumps(base)); bad['자막'] = str(s3); run('길이 안 맞는 자막', bad, r'마지막 자막 5번이 00:00:23,000에 끝나는데 영상은 20')
        bad = json.loads(json.dumps(base)); bad['잘라낼'] = [[12.5, 14.0]]; run('말에 걸친 자르기', bad, r'자막 4번\(00:00:12,000')
        # 글상자가 떠 있는 동안 멈춘 프레임: 검사는 그 자리를 빼고 옛 프레임과 견준다 — 빼지 않으면 글상자 때문에 차이가 3을 넘는다(1-08 g109_2에서 멈췄다)
        mk = json.loads(json.dumps(base)); mk['글상자'] = [{'단위': 'B', '글': 'git clone --depth 1 https://example.com/x.git'}]; run('멈춤 위 글상자', mk)
        rm = json.loads((tmp / '멈춤 위 글상자_시각.json').read_text(encoding='utf-8')); mm = Map.load(tmp / '멈춤 위 글상자_시각.json')
        under = [(k, j) for k, n in rm['멈춤(프레임 뒤에 장수)'] for j in range(round(mm(k / FPS) * FPS), round(mm(k / FPS) * FPS) + n + 1)
                 if any(b[0] + 0.05 <= j / FPS <= b[1] - 0.05 for b in rm['글상자'])]   # 멈춘 결과 프레임 j(옛 프레임 k의 되풀이) 가운데 글상자가 떠 있는 것
        assert under, f'시험이 글상자 아래 멈춤을 만들지 못했다(가림을 재지 못함): 멈춤 {rm["멈춤(프레임 뒤에 장수)"]} · 글상자 {rm["글상자"]}'
        k, j = under[0]
        raw = float(np.abs(thumbs(tmp / '멈춤 위 글상자.mp4', [j])[j] - thumbs(vid, [k])[k]).mean())
        assert raw > 3.0, f'글상자가 멈춘 프레임을 3 넘게 바꾸지 않아 가림을 재지 못한다: {raw:.1f}'
        ok.append(f'멈춤 위 글상자 결과: 글상자 자리를 빼고 견줌(빼지 않으면 차이 {raw:.1f})')
        # 소리맞춤 앞뒤: 새 음성 B를 3 kHz로 바꾼다(K 가중이 dB보다 약 4 dB 크게 듣는 소리). 옛 방식(소리 큰 칸 dB 가운데값)은 앞뒤 옛 말(A · D, 220 Hz)보다
        # 1.5 LU 넘게 크게 놓고, 소리맞춤은 0.5 LU 안에 놓아야 한다 — 기준 값은 원본에서 따로 잰다
        nh = tmp / 'nh.wav'; yh = np.zeros(int(3.0 * SR), np.float32)
        for a0, b0 in ((0.05, 1.3), (1.6, 2.95)):
            sl = (ty >= a0) & (ty < b0); yh[sl] = 6000 * np.sin(2 * np.pi * 3000 * ty[sl])
        subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(nh)], input=yh.astype(np.int16).tobytes(), check=True)
        x0 = decode_audio(vid, SR); ref = loudness(np.concatenate([x0[int(1.0 * SR):int(4.0 * SR)], x0[int(12.0 * SR):int(13.5 * SR)]]), SR, '시험 기준')
        got = {}
        for name, lp in (('옛 방식 3k', None), ('소리맞춤 3k', '앞뒤')):
            pl = json.loads(json.dumps(base)); pl['단위'][1]['새음성'] = str(nh)
            if lp:
                pl['소리맞춤'] = lp
            run(name, pl)
            Sx = read_srt(tmp / f'{name}.srt'); xo = decode_audio(tmp / f'{name}.mp4', SR)
            got[name] = loudness(xo[int(Sx[2][0] * SR):int(Sx[3][1] * SR)], SR, f'시험 {name} B')
        rB = next(u for u in json.loads((tmp / '소리맞춤 3k_시각.json').read_text(encoding='utf-8'))['바꾼 단위'] if u['id'] == 'B')
        assert abs(got['옛 방식 3k'] - ref) > 1.5, f'시험이 옛 방식의 어긋남을 만들지 못했다: {got} · 기준 {ref}'
        assert abs(got['소리맞춤 3k'] - ref) <= 0.5 and rB['소리']['기준'] == ['A', 'D'], (got, ref, rB)
        ok.append(f'소리맞춤 결과: 기준 {ref} LUFS · 옛 방식 {got["옛 방식 3k"]} · 소리맞춤 {got["소리맞춤 3k"]} (기준 단위 {rB["소리"]["기준"]})')
        # 소리맞춤이 재는 자리: 짧은 새 말(0.8초) 앞뒤에 무음 0.6초씩 — 파일째 재면 무음에 걸친 측정 칸이 값을 끌어내려 그만큼 키운 새 말이 결과에서
        # 기준보다 크게 들린다(2-04 g0403_3 · g1403). 말이 든 자리만 재야 결과에서 다시 잰 값이 기준 0.5 LU 안이다 — 이 시험이 그 차를 실제로 만드는지도 본다
        ys = np.zeros(int(2.0 * SR), np.float32); ts = np.arange(len(ys)) / SR; s2 = (ts >= 0.6) & (ts < 1.4)
        ys[s2] = 6000 * np.sin(2 * np.pi * 300 * ts[s2]); ns = tmp / 'ns.wav'
        subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(ns)], input=ys.astype(np.int16).tobytes(), check=True)
        whole, tight = loudness(ys, SR, '시험 무음째'), loudness(ys[s2], SR, '시험 말만')
        assert tight - whole > 0.5, f'시험이 무음째 잰 어긋남을 만들지 못했다: 무음째 {whole} · 말만 {tight}'
        pl = json.loads(json.dumps(base)); pl['단위'][1].update({'새글': '새 첫째.', '새음성': str(ns)}); pl['소리맞춤'] = '앞뒤'; run('소리맞춤 앞뒤 무음', pl)
        Sx = read_srt(tmp / '소리맞춤 앞뒤 무음.srt'); xo = decode_audio(tmp / '소리맞춤 앞뒤 무음.mp4', SR)
        gs = loudness(xo[int(Sx[2][0] * SR):int(Sx[2][1] * SR)], SR, '시험 소리맞춤 앞뒤 무음 B')
        assert Sx[2][2] == '새 첫째.' and abs(gs - ref) <= 0.5, (Sx[2], gs, ref)
        ok.append(f'소리맞춤 앞뒤 무음: 파일째 {whole} · 말만 {tight} LUFS(차 {tight - whole:.2f}) → 결과의 새 말 {gs} · 기준 {ref}')
        # 소리맞춤 되풀이: 3 kHz 사인(400)에 50 ms마다 튀는 소리(6000)를 얹은 새 음성 — 앞뒤 옛 말에 맞추려면 최고점이 넘쳐 누르기가 이득을 먹는다.
        # 둘째 잰 값이 기준과 0.3 LU 넘게 달라(두 번만 맞추던 판은 여기서 멈췄다 — 1-04 O-REUSE-45 · O052 · C094), 되풀이로 0.1 LU 안에 닿아야 하고 깎인 말 칸이 기록된다
        sl = ((ty >= 0.05) & (ty < 1.3)) | ((ty >= 1.6) & (ty < 2.95)); ph = sl & ((ty % 0.05) < 0.002)
        yk = np.zeros(int(3.0 * SR), np.float32); yk[sl] = 400 * np.sin(2 * np.pi * 3000 * ty[sl]); yk[ph] += 6000 * np.sin(2 * np.pi * 1500 * ty[ph])
        nk = tmp / 'nk.wav'
        subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(nk)], input=yk.astype(np.int16).tobytes(), check=True)
        pl = json.loads(json.dumps(base)); pl['단위'][1]['새음성'] = str(nk); pl['소리맞춤'] = '앞뒤'; run('소리맞춤 되풀이', pl)
        rk = next(u for u in json.loads((tmp / '소리맞춤 되풀이_시각.json').read_text(encoding='utf-8'))['바꾼 단위'] if u['id'] == 'B')['소리']
        assert len(rk['잰 차례 LUFS']) >= 3 and abs(rk['잰 차례 LUFS'][1] - rk['기준 LUFS']) > 0.3, rk
        assert abs(rk['맞춘 LUFS'] - rk['기준 LUFS']) <= LOUD_TOL + 1e-9 and rk['깎인 말 칸 비율'] > 0 and rk['최고점 dBFS(누르기 전 · 뒤)'][1] <= -1.3, rk
        ok.append(f'소리맞춤 되풀이 결과: 기준 {rk["기준 LUFS"]} · 잰 차례 {rk["잰 차례 LUFS"]} · 최고점 {rk["최고점 dBFS(누르기 전 · 뒤)"]} dBFS'
                  f' · 깎인 말 칸 {rk["깎인 말 칸 비율"]:.1%} · 가장 깊이 {rk["가장 깊이 깎인 dB"]} dB')
        # 함께 돌리기(pmap · 딴 실)는 결과를 바꾸지 않는다: 같은 계획을 WORKERS 1(차례대로)로 다시 만들어 mp4 · srt 바이트와 시각 기록(계획 경로 빼고)을 견준다
        global WORKERS
        keep_w, WORKERS = WORKERS, 1
        try:
            run('소리맞춤 되풀이 차례대로', pl)
        finally:
            WORKERS = keep_w
        import hashlib
        hb = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
        rec_ = lambda f: {k: v for k, v in json.loads(f.read_text(encoding='utf-8')).items() if k != '계획'}
        assert all(hb(tmp / f'소리맞춤 되풀이{e}') == hb(tmp / f'소리맞춤 되풀이 차례대로{e}') for e in ('.mp4', '.srt')), '함께 돌린 결과가 차례대로와 다르다'
        assert rec_(tmp / '소리맞춤 되풀이_시각.json') == rec_(tmp / '소리맞춤 되풀이 차례대로_시각.json'), '시각 기록이 차례대로와 다르다'
        ok.append(f'함께 돌리기 = 차례대로(WORKERS {keep_w} · 1): mp4 · srt 바이트 같음, 시각 기록 같음')
        # 소리맞춤 못 닿음: 튀는 소리만 있는 새 음성(100 ms마다 2 ms) — 들리는 크기가 거의 다 최고점에서 와, 이득을 올려도 누르기가 다 먹는다
        yc = np.zeros(int(3.0 * SR), np.float32); pc = sl & ((ty % 0.1) < 0.002); yc[pc] = 3000 * np.sin(2 * np.pi * 3000 * ty[pc])
        nc = tmp / 'nc.wav'
        subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(nc)], input=yc.astype(np.int16).tobytes(), check=True)
        bad = json.loads(json.dumps(base)); bad['단위'][1]['새음성'] = str(nc); bad['소리맞춤'] = '앞뒤'
        run('소리맞춤 못 닿음', bad, r"단위 B: 새 음성을 기준 -[\d.]+ LUFS\(옛 말 \['A', 'D'\]\)에 맞추지 못했다 — (이득을 .*기울기|\d+번 재도)")
        # 최고점 누르기는 넘침이 2배를 넘어도 누르기 전에 자르지 않는다: 1 kHz 사인을 3배(+9.5 dBFS)로 넣어 3 kHz 고조파(잘림이 만드는 찌그러짐)를 잰다.
        # 늘 2로 나누던 판처럼 1.5배를 int16에서 자르면 고조파가 크다 — 그 값도 재어 이 시험이 잘림을 가른다는 것을 본다
        t1 = np.arange(SR) / SR; big = (3 * 32767 * np.sin(2 * np.pi * 1000 * t1)).astype(np.float32)
        h3 = lambda a: (lambda f: float(f[1500] / f[500]))(np.abs(np.fft.rfft(a[SR // 4:SR // 4 + 22050])))   # 앞 0.25초(누르기가 자리 잡는 때)를 빼고 22050점 → 2 Hz 칸: 1 kHz = 500, 3 kHz = 1500
        lim = limit(big, SR); old = np.clip(big / 2, -32768, 32767) * 2
        assert np.abs(lim).max() <= 0.86 * 32768 and h3(lim) < 0.03 and h3(old) > 0.1, (np.abs(lim).max(), h3(lim), h3(old))
        ok.append(f'최고점 누르기 3배: 최고점 {20 * math.log10(np.abs(lim).max() / 32768):.1f} dBFS · 3 kHz 고조파 {h3(lim):.3f}(2로 나눠 자르면 {h3(old):.3f})')
        bad = json.loads(json.dumps(base)); bad['소리맞춤'] = '편'; run('소리맞춤 값', bad, r"소리맞춤 '편'")
        bad = json.loads(json.dumps(base)); bad['소리맞춤'] = '앞뒤'
        for u in (bad['단위'][0], bad['단위'][3], bad['단위'][4]):
            u.update({'새글': '새 첫째. 새 둘째.' if u['id'] == 'A' else '새 하나. 새 둘.', '새음성': str(nv), '붙임': '뒤'})
        run('소리맞춤 옛 말 없음', bad, r'단위 A: 소리맞춤 앞뒤인데 앞뒤에 바뀌지 않은 옛 말 단위가 없다')
        # 글상자 꼴: 오른쪽 위 · 여백 [6, 4]의 빨간 상자 — 상자 안 바탕은 빨강, 상자 왼쪽 밖은 회색 화면 그대로, 상자가 사라진 뒤에는 회색
        sty = {'자리': '오른쪽 위', '여백': [6, 4], '바탕': '#ff0000', '글자색': '#ffffff', '크기': 12, '굵게': True, '안쪽': [4, 2], '투명도': 0.0, '둥글기': 3}
        bx = json.loads(json.dumps(base)); bx['글상자'] = [{'단위': 'D', '글': 'ls', '꼴': sty}]; run('글상자 꼴', bx)
        rb = json.loads((tmp / '글상자 꼴_시각.json').read_text(encoding='utf-8'))['글상자'][0]
        (bx0, by0), (bw, bh) = rb[3]['자리'], rb[3]['크기']
        assert bx0 + bw == 128 - 6 and by0 == 4, rb

        def rgb_at(mp4, t):
            o = subprocess.run([ff, '-v', 'error', '-ss', f'{t:.3f}', '-i', str(mp4), '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                               capture_output=True, check=True).stdout
            return np.frombuffer(o, np.uint8).reshape(72, 128, 3).astype(int)
        fin, fout = rgb_at(tmp / '글상자 꼴.mp4', (rb[0] + rb[1]) / 2), rgb_at(tmp / '글상자 꼴.mp4', rb[1] + 0.3)
        pin, pleft, pafter = fin[by0 + bh // 2, bx0 + 2], fin[by0 + bh // 2, bx0 - 6], fout[by0 + bh // 2, bx0 + 2]
        assert pin[0] > 170 and pin[1] < 90 and pin[2] < 90, f'상자 안이 빨강이 아니다: {pin}'
        assert max(pleft) - min(pleft) < 25 and max(pafter) - min(pafter) < 25, f'상자 밖 · 뒤가 회색이 아니다: {pleft} · {pafter}'
        ok.append(f'글상자 꼴 결과: 자리 ({bx0}, {by0}) 크기 {bw}×{bh} · 안 {pin.tolist()} · 왼쪽 밖 {pleft.tolist()} · 사라진 뒤 {pafter.tolist()}')
        for name, change, pat in (('꼴 빠진 칸', lambda s: s.pop('둥글기'), r"글상자 0번\(단위 D\): 꼴의 빠진 칸 \['둥글기'\]"),
                                  ('꼴 모르는 칸', lambda s: s.update(그림자=1), r"꼴의 모르는 칸 \['그림자'\]"),
                                  ('꼴 자리', lambda s: s.update(자리='가운데'), r"꼴 자리 '가운데'"),
                                  ('꼴 색', lambda s: s.update(바탕='red'), r'꼴 바탕 \'red\' — "#RRGGBB"'),
                                  ('꼴 화면 밖', lambda s: s.update(여백=[200, 4]), r'크기 \d+×\d+px가 화면 128×72 밖으로 나간다'),
                                  ('꼴 좌표에 여백', lambda s: s.update(자리=[2, 2]), r"꼴의 모르는 칸 \['여백'\].*좌표 자리는 여백을 쓰지 않는다"),
                                  ('꼴 투명도', lambda s: s.update(투명도=1), r'꼴 투명도 1 — 바탕의 투명도 0 이상 1 미만')):
            st = dict(sty); change(st); bad = json.loads(json.dumps(base)); bad['글상자'] = [{'단위': 'D', '글': 'ls', '꼴': st}]; run(name, bad, pat)
        bad = json.loads(json.dumps(base)); bad['글상자'] = [{'단위': 'D', '글': 'ls', '모양': sty}]; run('글상자 모르는 칸', bad, r"글상자 0번\(단위 D\): 모르는 칸 \['모양'\]")
        # 녹임: 자른 자리(10.0~11.5초) 앞뒤 0.3초(9장)를 겹친다 — 앞 창은 밝기 115(9초대), 뒤 창은 195(11초대).
        # 소리: 앞 창에만 조용한 100 Hz(말 기준 아래)를 깔아, 녹인 자리에서 그 소리가 줄어드는지 본다. 15.6초의 짧은 소리는 아래 「녹임 말소리」 시험 몫
        x2 = x.copy(); sl = (tt >= 9.6) & (tt < 10.0); x2[sl] = 200 * np.sin(2 * np.pi * 100 * tt[sl])
        sl = (tt >= 15.6) & (tt < 15.7); x2[sl] = 8000 * np.sin(2 * np.pi * 220 * tt[sl])
        vid2, wav2 = tmp / 'v2.mp4', tmp / 'v2.wav'
        subprocess.run([ff, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', str(wav2)], input=x2.astype(np.int16).tobytes(), check=True)
        subprocess.run([ff, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '128x72', '-r', '30', '-i', '-', '-i', str(wav2),
                        '-c:v', 'libx264', '-crf', '10', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', str(vid2)], input=frames.tobytes(), check=True)
        fd = json.loads(json.dumps(base)); fd['영상'] = str(vid2); fd['잘라낼'] = [[10.0, 11.5, 0.3]]; run('녹임', fd)
        r = json.loads((tmp / '녹임_시각.json').read_text(encoding='utf-8'))
        assert r['녹임'][0]['프레임'] == [300, 345, 9] and r['잘라낸 프레임'] == [[300, 354]], (r['녹임'], r['잘라낸 프레임'])   # 뒤 창 9장은 앞 창에 겹쳐 사라진다
        mf = Map.load(tmp / '녹임_시각.json'); o = round(mf(291 / FPS) * FPS)
        th = thumbs(tmp / '녹임.mp4', [o - 1, o + 4, o + 9]); lv = [float(th[i].mean()) for i in (o - 1, o + 4, o + 9)]
        assert abs(lv[0] - 115) <= 4 and abs(lv[1] - (115 + 80 * 4 / 9)) <= 4 and abs(lv[2] - 195) <= 4, f'녹임 밝기 앞 · 가운데 · 뒤 {lv}'
        xf = decode_audio(tmp / '녹임.mp4', SR); w3 = [xf[int((o + 3 * i) / FPS * SR):int((o + 3 * i + 3) / FPS * SR)] for i in range(3)]
        rms = [float(np.sqrt((s ** 2).mean())) for s in w3]
        assert rms[2] < 0.6 * rms[0], f'녹인 자리에서 앞 창 소리가 줄지 않는다(셋으로 나눈 RMS {rms})'
        ok.append(f'녹임 결과: 결과 프레임 {o}~{o + 8} · 밝기 앞 {lv[0]:.0f} · 가운데 {lv[1]:.0f} · 뒤 {lv[2]:.0f} · 앞 창 소리 RMS {[round(v) for v in rms]}')
        for name, cuts_, pat in (('녹임 격자', [[10.0, 11.5, 0.25]], r'녹임 0.25초 — 0.1초의 배수'),
                                 ('녹임 0', [[10.0, 11.5, 0]], r'녹임 0초 — 0.1초의 배수'),
                                 ('녹임 자막', [[10.0, 11.5, 1.1]], r'녹임 앞 창 8.90~10.00초에 자막 3번'),
                                 ('녹임 말소리', [[14.5, 15.5, 0.3]], r'녹임 뒤 창 15.50~15.80초에 말소리가 있다'),
                                 ('녹임 영상 밖', [[19.5, 19.9, 0.3]], r'뒤 창\(~20.20초\)이 영상\(0-20.00초\) 밖이다'),
                                 ('녹임 겹침', [[10.0, 11.5, 0.3], [11.6, 11.9]], r'10.00-11.50초와 11.60-11.90초가 \(녹임 창까지\) 겹친다'),
                                 ('잘라낼 꼴', [[10.0]], r'잘라낼 0번 \[10.0\]: \[시작초, 끝초\] 또는')):
            bad = json.loads(json.dumps(fd)); bad['잘라낼'] = cuts_; run(name, bad, pat)
        # 바꿈: 바뀐 큐(B, 끝 문장이 조작 → 앞) · 그대로인 큐 · 큐에 없는 단위(E → 뺌)를 채우고, 음성 기록 글이 옛 글이면 멈춘다
        vd = tmp / '음성'; vd.mkdir()
        shutil.copy(nv, vd / 'B.mp3'); (vd / 'B.json').write_text(json.dumps({'text': '새 글. 버튼을 누릅니다.'}, ensure_ascii=False), encoding='utf-8')
        cq = tmp / '큐.json'; cq.write_text(json.dumps({'cues': [{'id': i, 'text': t} for i, t in
                                                              (('A', '문장 0. 문장 1.'), ('B', '새 글. 버튼을 누릅니다.'), ('C', '문장 3.'), ('D', '문장 4.'))]},
                                                             ensure_ascii=False), encoding='utf-8')
        fp = tmp / '바꿈.json'
        fp.write_text(json.dumps({**base, '잘라낼': [], '단위': [{k: v for k, v in u.items() if k not in ('새글', '새음성', '붙임')} for u in base['단위']]},
                                 ensure_ascii=False), encoding='utf-8')
        fill(fp, [f'{cq}={vd}'])
        FU = {u['id']: u for u in json.loads(fp.read_text(encoding='utf-8'))['단위']}
        assert FU['B'].get('붙임') == '앞' and (fp.parent / FU['B']['새음성']).resolve() == (vd / 'B.mp3').resolve(), FU['B']
        assert not FU['A'].get('새글') and not FU['C'].get('새글') and FU['E'].get('뺌') is True, FU
        (vd / 'B.json').write_text(json.dumps({'text': '예전 글.'}, ensure_ascii=False), encoding='utf-8')
        try:
            fill(fp, [f'{cq}={vd}']); raise AssertionError('옛 음성을 못 잡았다')
        except 실패 as e:
            assert '옛 음성이다' in str(e), e
        # 붙임고정: 사람이 B를 뒤로 고쳐 두면 끝 문장이 조작이어도 바꿈이 앞으로 되돌리지 않는다 · 글이 그대로인 단위의 붙임고정은 멈춘다
        (vd / 'B.json').write_text(json.dumps({'text': '새 글. 버튼을 누릅니다.'}, ensure_ascii=False), encoding='utf-8')
        FP = json.loads(fp.read_text(encoding='utf-8')); FP['단위'][1].update({'붙임': '뒤', '붙임고정': True}); fp.write_text(json.dumps(FP, ensure_ascii=False), encoding='utf-8')
        fill(fp, [f'{cq}={vd}'])
        assert json.loads(fp.read_text(encoding='utf-8'))['단위'][1]['붙임'] == '뒤', '붙임고정을 바꿈이 덮었다'
        FP = json.loads(fp.read_text(encoding='utf-8')); FP['단위'][0]['붙임고정'] = True; fp.write_text(json.dumps(FP, ensure_ascii=False), encoding='utf-8')
        try:
            fill(fp, [f'{cq}={vd}']); raise AssertionError('글이 그대로인 단위의 붙임고정을 못 잡았다')
        except 실패 as e:
            assert '단위 A: 붙임고정인데' in str(e), e
        ok.append('바꿈: B 앞 붙임 · E 뺌 · 옛 음성 멈춤 · 붙임고정 지킴 · 바뀌지 않은 단위의 붙임고정 멈춤')
        # 화면바꿈: 5.0~7.0초 창(녹임 0.2초씩)에 15.0초 프레임을 얹으면 창 가운데는 15.0초 화면, 창 밖 · 길이 · 자막은 그대로. 깨뜨린 표는 좌표를 대고 멈춘다
        sp, so = tmp / '바꿈표.json', tmp / '바꿈결과.mp4'
        one = {'원본초': 15.0, '시작': 5.0, '끝': 7.0, '녹임앞': 0.2, '녹임뒤': 0.2, '까닭': '시험'}
        sp.write_text(json.dumps({'바꿈': [one]}, ensure_ascii=False), encoding='utf-8')
        swap_frames(vid, so, sp)
        assert so.with_suffix('.srt').read_bytes() == srt.read_bytes(), '화면바꿈이 자막을 옮기지 않았다'
        dv = probe(vid)[2]
        try:
            swap_check(vid, vid, swap_list(sp, dv), dv); raise AssertionError('바꾸지 않은 영상을 화면바꿈 검사가 못 잡았다')
        except 실패 as e:
            assert '창 가운데' in str(e), e
        for name, bad, pat in (('창 겹침', [one, {**one, '원본초': 3.0, '시작': 6.5, '끝': 8.0}], '창이 겹친다'),
                               ('영상 밖', [{**one, '끝': 25.0}], '밖이거나 거꾸로'),
                               ('녹임 김', [{**one, '녹임앞': 1.5, '녹임뒤': 1.0}], '창 길이'),
                               ('칸 빠짐', [{k: v for k, v in one.items() if k != '까닭'}], '여섯이어야')):
            sp.write_text(json.dumps({'바꿈': bad}, ensure_ascii=False), encoding='utf-8')
            try:
                swap_frames(vid, tmp / f'{name}.mp4', sp); raise AssertionError(f'화면바꿈 {name}을 못 잡았다')
            except 실패 as e:
                assert re.search(pat, str(e)), (name, e)
        ok.append('화면바꿈: 창 가운데 바꿈 · 창 밖 · 길이 · 자막 그대로 · 바꾸지 않은 영상을 검사가 잡음 · 겹침 · 영상 밖 · 녹임 · 칸 멈춤')
        global FONTS
        keep_fonts, FONTS = FONTS, (str(tmp / '없는글꼴.ttf'),)
        try:
            run('글꼴 없음', json.loads(json.dumps(base)), r'글상자에 쓸 맑은 고딕이 없다')
        finally:
            FONTS = keep_fonts
        s4 = tmp / '밀린.srt'; write_srt(s4, [[a0 + 0.6, b0 + 0.6, t] for a0, b0, t in S])
        try:
            check(tmp / '정상.mp4', s4, quiet_out=True); raise AssertionError('밀린 자막을 못 잡았다')
        except 실패 as e:
            ok.append(f'밀린 자막: 멈춤 — {str(e)[:80]}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n'.join(ok)); print(f'시험 통과 {len(ok)}')


if __name__ == '__main__':
    a = sys.argv[1:]
    try:
        if a[:1] == ['초안'] and len(a) >= 4:
            draft(a[1], a[2], a[3], a[a.index('--큐') + 1:] if '--큐' in a else [])
        elif a[:1] == ['바꿈'] and len(a) >= 3:
            fill(a[1], a[2:])
        elif a[:1] == ['만들기'] and len(a) == 3:
            build(a[1], a[2])
        elif a[:1] == ['검사'] and len(a) == 3:
            print(json.dumps(check(a[1], a[2]), ensure_ascii=False, indent=1))
        elif a[:1] == ['화면바꿈'] and len(a) == 4:
            swap_frames(a[1], a[2], a[3])
        elif a[:1] == ['시험']:
            selftest()
        else:
            sys.exit(__doc__)
    except 실패 as e:
        sys.exit(f'멈춤: {e}')
