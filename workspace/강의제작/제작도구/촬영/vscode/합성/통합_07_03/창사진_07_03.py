"""통합 7-3의 사진 — 사진 장면이 시작하는 화면(녹화한 구간의 끝 화면을 화살표 없이 꺼낸 것)과, 7-2에서 찍은 화면 가운데 다시 쓰는 것.
사용(저장소 루트): PYTHONUTF8=1 <py> workspace/강의제작/제작도구/촬영/vscode/합성/통합_07_03/창사진_07_03.py
w*(드라이브 · 문서 · 시트)와 m1 ~ m7(지메일)은 앱 안 브라우저에서 네 조각으로 찍어 이은 실제 화면이다(2026-12-26). a*는 7-2의 사진을 그대로 옮긴 것(팀장 메일 · 브리핑 · 받은편지함)."""
import shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '통합_07_02'))
from 창사진_07_02 import *      # 끝그림 · 옆으로


def 위아래로(s, 이름, take, dy):      # 탐색기와 터미널 사이 테두리에 선 화살표 — 같은 자리의 dy px 아래(빼면 위)로 메운다. 그 토막이 위아래로 한결같은 빈 바탕이어야 한다
    g, x, y, f = 끝그림(take); 칸 = slice(x - 6, x + 26); 옆 = g[y - 8 + dy:y + 36 + dy, 칸]
    assert np.ptp(옆.astype(int), axis=0).max() < 14, f'{take}: 그 위아래가 빈 바탕이 아님'
    g[y - 8:y + 36, 칸] = 옆; Image.fromarray(g).save(s.dir / f'{이름}.png'); print('녹화 화면', f'{이름}.png', '—', take, '끝', f, '· 화살표', (x, y))


def 다음으로(s, 이름, 앞, 뒤):      # 글 위에 선 화살표가 다음 구간에서 90px 남짓만 옮겨 가 녹화화면이 못 쓰는 자리 — 다음 구간에서 화살표가 막 떠난 뒤(글을 치기 전)의 프레임으로 그 칸만 메운다. 그 밖의 화면이 같아야 한다
    g, x, y, f = 끝그림(앞); t = json.loads((WORK / 뒤 / 'timing.json').read_text(encoding='utf-8')); m = t['motions'][0]; k = W / 1843
    다음 = min((c for c in t['frames'] if c['sourceTimestamp'] * 1000 - (t['start'] or 0) >= m['end']), key=lambda c: c['sourceTimestamp'])['file']
    b = np.asarray(Image.open(WORK / 뒤 / 다음).convert('RGB')); 밖 = np.abs(g.astype(int) - b).max(axis=2) > 40
    for u, v in ((x, y), (round(m['x'] * k), round(m['y'] * k))): 밖[max(0, v - 10):v + 44, max(0, u - 10):u + 40] = False
    assert 밖.sum() < 40, f'{앞} → {뒤}: 화살표 밖에서 다른 점 {밖.sum()}'
    g[y - 10:y + 44, x - 10:x + 40] = b[y - 10:y + 44, x - 10:x + 40]; Image.fromarray(g).save(s.dir / f'{이름}.png'); print('녹화 화면', f'{이름}.png', '—', 앞, '끝', f, '· 화살표', (x, y), '를', 뒤, 다음, '으로 · 그 밖에 다른 점', int(밖.sum()))


if __name__ == '__main__':
    뿌리 = Path(__file__).resolve().parents[7] / '작업/촬영/vscode/사진'
    with 사진(뿌리 / '통합_07_03', 기다림=0) as s:
        T = 'r7_03-rp-'
        s.녹화화면('v0_첫화면', T + '00', T + '07a')
        위아래로(s, 'v1_자료올림', T + '07a', -60); 다음으로(s, 'v2_첫보고서끝', T + '07b', T + '07c'); 옆으로(s, 'v3_네칸끝', T + '07c', 60)
        위아래로(s, 'v4_비교끝', T + '07i', -60); 다음으로(s, 'v5_메일찾음끝', T + '07j', T + '07f'); 위아래로(s, 'v6_초안끝', T + '07k', 60)
        옆으로(s, 'v7_한마디끝', T + '08c', 60); 옆으로(s, 'v8_빠진주끝', T + '09e', 60)
        for 새, 옛 in (('a1_팀장메일', 'm2_팀장메일'), ('a2_브리핑', 'n4_브리핑위'), ('a3_받은편지함', 'm7_두통읽은목록')):
            shutil.copyfile(뿌리 / '통합_07_02' / f'{옛}.png', s.dir / f'{새}.png')
