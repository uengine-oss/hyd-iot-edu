"""7-2 퀴즈 에이전트(7회차 VS Code 실습) 가이드 — 단계와 글은 랩 생성기(`실습시작/session7_lab_guides.py`)의 quiz_steps가 갖고, 이 원고는 그 쪽을 그대로 그린다.
학생이 받는 ZIP 안 가이드(quiz-agent-lab_guide.html)와 같은 바이트라, 가이드를 고칠 곳은 그 생성기 한 곳이다. 명령 · 실행 결과를 쓰는 본보기도 그 생성기다 —
명령 창의 결과는 실제 출력에서 볼 줄만 옮기고(SHOWN), 강사 참조 시험이 그 결과가 실제 출력에 있는지 본다.
(2026-12-14에 사용자가 새 틀로 본 앞부분 판은 git 이력에 있다. 그 판은 준비 · 노션 연결을 여러 단계로 나눴는데, 녹화 도구가 읽는 부탁 번호가 바뀌지 않게 단계를 랩의 단계와 같게 묶었다.)
실행: <py> 7-2_퀴즈에이전트_앞부분.py --나갈곳 <폴더>"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '실습시작'))
import session7_lab_guides as G  # noqa: E402

a = argparse.ArgumentParser(); a.add_argument('--나갈곳', type=Path, required=True); d = a.parse_args().나갈곳; d.mkdir(parents=True, exist_ok=True)
f = d / (Path(__file__).stem + '.html')
f.write_text(G.page('quiz'), encoding='utf-8', newline='')
print(f.name, f.stat().st_size // 1024, 'KB')
