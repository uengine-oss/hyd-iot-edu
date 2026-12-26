"""통합 7-2의 사진 — 사진 장면이 시작하고 돌아오는 화면(녹화한 구간의 끝 화면을 화살표 없이 꺼낸 것).
사용(저장소 루트): PYTHONUTF8=1 <py> workspace/강의제작/제작도구/촬영/vscode/합성/통합_07_02/창사진_07_02.py
g*는 그림_구글로그인.py가 그린 구글 로그인 화면, d* · m* · c* · n*는 앱 안 브라우저에서 네 조각으로 찍어 이은 실제 화면이다(구글 설명서 · 지메일 · 캘린더 · 노션, 2026-12-26)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '촬영도구'))
from 창사진 import *
from common import WORK


def 끝그림(take):
    t = json.loads((WORK / take / 'timing.json').read_text(encoding='utf-8')); f = t['frames'][-1]['file']
    x, y = (round(t['pointerEnd'][c] * W / 1843) for c in 'xy'); return np.asarray(Image.open(WORK / take / f).convert('RGB')).copy(), x, y, f


def 옆으로(s, 이름, take, dx, 폭=34):      # 화살표 자리를 dx px 옆 칸으로 메운다(그 옆 칸이 빈 바탕이어야 한다)
    g, x, y, f = 끝그림(take); 줄 = slice(y - 8, min(H, y + 36)); 옆 = g[줄, x - 6 + dx:x + 폭 + dx]
    assert np.ptp(옆.astype(int), axis=1).max() < 14, f'{take}: 옆 칸이 빈 바탕이 아님'
    g[줄, x - 6:x + 폭] = 옆; Image.fromarray(g).save(s.dir / f'{이름}.png'); print('녹화 화면', f'{이름}.png', '—', take, '끝', f, '· 화살표', (x, y))


def 붙은줄(s, 이름, take, 뒤):      # 화살표가 터미널 맨 위에 붙어 남는 명령 줄에 걸쳐 선 끝 화면(01a) — 화살표가 얹히면 그 줄 바탕도 밝아진다. 같은 줄이 그대로 붙어 있는 뒤 take의 끝 화면에서 그 줄을 통째로 옮기고, 줄 아래로 내려온 화살표 끝은 빈 바탕이라 오른쪽 칸으로 메운다
    g, x, y, f = 끝그림(take); b, *_ = 끝그림(뒤); 줄 = slice(y - 18, y + 12)
    밝기 = lambda im: im[줄, 452:x - 12].astype(int).max(axis=2) > 120
    assert (밝기(g) != 밝기(b)).mean() < .02, f'{take}: 붙은 줄의 글이 {뒤}와 다름'
    g[줄, 434:1328] = b[줄, 434:1328]; g[y + 12:y + 27, x - 6:x + 34] = g[y + 12:y + 27, x + 150:x + 190]
    Image.fromarray(g).save(s.dir / f'{이름}.png'); print('녹화 화면', f'{이름}.png', '—', take, '끝', f, '· 붙은 줄은', 뒤)


if __name__ == '__main__':
    with 사진(Path(__file__).resolve().parents[7] / '작업/촬영/vscode/사진/통합_07_02', 기다림=0) as s:      # 창을 열지 않고 녹화 파일만 읽는다
        s.녹화화면('v0_첫화면', 'r7_02-br-00', 'r7_02-br-01a'); 붙은줄(s, 'v1_로그인', 'r7_02-br-01a', 'r7_02-br-01b')
        s.녹화화면('v2_준비끝', 'r7_02-br-01b', 'r7_02-br-02a', 앞바탕=True)
        for 이름, take, dx in (('v3_로그인2', '03c', 60), ('v4_도구목록', '03d', 60), ('v5_브리핑끝', '05a', 60), ('v6_둘째브리핑끝', '06c', 60)):
            옆으로(s, 이름, 'r7_02-br-' + take, dx)
        옆으로(s, 'v7_결과화면', 'r7_02-br-05b', -40, 24)      # 화살표 바로 오른쪽이 「query」라 왼쪽 빈 칸으로, 화살표 너비만큼만 메운다
