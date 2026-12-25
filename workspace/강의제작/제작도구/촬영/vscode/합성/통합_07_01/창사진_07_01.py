"""통합 7-1의 사진 — 사진 장면이 시작하고 돌아오는 웹 VS Code 화면(녹화한 구간의 끝 화면을 화살표 없이 꺼낸 것).
사용(저장소 루트): PYTHONUTF8=1 <py> workspace/강의제작/제작도구/촬영/vscode/합성/통합_07_01/창사진_07_01.py
노션 화면(l* · n* · r* · t* · k*)은 앱 안 브라우저에서 네 조각으로 찍어 이었다(촬영도구/웹사진.py, 2026-12-25 — 노션 표는 글자 줄이 1px 밀려 --여유 0.008 ~ 0.03을 주었다). 도구는 촬영도구/창사진.py(머리말)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '촬영도구'))
from 창사진 import *
from common import WORK


def 밀린글로(s, 이름, take, 뒤그림):      # 화살표가 터미널 글 위에 서 있고 그 뒤 화면은 글이 늘어 몇 줄 밀려 올라간 끝 화면(01b — 그 사이에 노션 로그인을 마쳤다). 화살표 왼쪽 글이 가장 잘 맞는 만큼 밀어 그 글로 메운다
    t = json.loads((WORK / take / 'timing.json').read_text(encoding='utf-8')); f = t['frames'][-1]['file']; g = np.asarray(Image.open(WORK / take / f).convert('RGB')).copy(); b = np.asarray(Image.open(s.dir / f'{뒤그림}.png').convert('RGB'))
    x, y = (round(t['pointerEnd'][c] * 1920 / 1843) for c in 'xy'); 왼쪽 = slice(440, x - 20); 차 = {d: np.abs(g[y - 30:y + 60, 왼쪽].astype(int) - b[y - 30 - d:y + 60 - d, 왼쪽].astype(int)).mean() for d in range(20, 120)}; d = min(차, key=차.get)
    assert 차[d] < 4, f'{take}: 밀린 만큼을 찾지 못함({d}px {차[d]:.1f})'
    g[y - 8:y + 36, x - 6:x + 34] = b[y - 8 - d:y + 36 - d, x - 6:x + 34]; Image.fromarray(g).save(s.dir / f'{이름}.png'); print('녹화 화면', f'{이름}.png', '—', take, '끝', f, '· 글이 밀린 만큼', d, 'px · 차', round(차[d], 2))


if __name__ == '__main__':
    with 사진(Path(__file__).resolve().parents[7] / '작업/촬영/vscode/사진/통합_07_01', 기다림=0) as s:      # 창을 열지 않고 녹화 파일만 읽는다
        for 이름, 앞, 뒤 in (('v0_첫화면', '00', '01a'), ('v2_로그인됨', '01c', '01d'), ('v3_준비끝', '01d', '02a'), ('v4_대화끝', '03b', '04a')):
            s.녹화화면(이름, 'r7_01-qz-' + 앞, 'r7_01-qz-' + 뒤)
        밀린글로(s, 'v1_로그인', 'r7_01-qz-01b', 'v2_로그인됨'); s.빈바탕화면('v5_퀴즈끝', 'r7_01-qz-05a'); s.빈바탕화면('v6_복습끝', 'r7_01-qz-05b')
