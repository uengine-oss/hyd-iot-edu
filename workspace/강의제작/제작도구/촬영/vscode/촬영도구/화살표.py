"""이미 찍은 take의 프레임에서 표시 포인터(흰 화살표 — ui.mjs installPointerInPage)를 찾고 뜨는 함수. 다시 찍지 않고 프레임을 고치는 도구가 같이 쓴다:
덧그림.py(옛 그림을 덮는 동안 지나가는 화살표를 다시 얹고, 강조를 다른 대상으로 옮길 때 화살표 길도 옮긴다)와 합성/통합_02_06-1/덮기_8장.py.
- 좌표는 프레임 px(1920×1080), 화살표 기록(timing.json motions)은 CSS px다 — 둘 사이 배율은 그 도구 config.json의 viewport로 잰다(1920 / width).
- 찾기는 둘이다. locate는 화살표의 흰 속(몸통 — 그 take에서 cut_pointer로 뜬 bool 배열)이 가장 흰 자리를 고르고(덮기_8장 — 어두운 Codex 칸),
  match는 같은 화면 값으로 그린 화살표 그림(덧그림.py가 덧그림.mjs로 그린다)과 흰 속 · 검은 테를 함께 견준다(흰 바탕 위에서도 헷갈리지 않는다 — 덧그림.py).
- 찾지 못하면 이 파일은 고르지 않고 숫자를 돌려준다 — 받는 도구가 그 숫자로 멈출지 정한다(cut_pointer만 스스로 멈춘다)."""
import numpy as np


def ptr_css(t, ms):
    """녹화 기록의 이동(ui.mjs __startGlide — smoothstep)으로 본 그 시각의 화살표 자리(CSS px). 이동 기록이 없으면 None."""
    ms_ = sorted(t['motions'], key=lambda m: m['start'])
    if not ms_:
        return None
    pos = (ms_[0]['from']['x'], ms_[0]['from']['y'])
    for m in ms_:
        if ms < m['start']:
            break
        u = min(1.0, (ms - m['start']) / (m.get('planned_ms') or (m['end'] - m['start'])))
        u = u * u * (3 - 2 * u)
        pos = (m['from']['x'] + (m['x'] - m['from']['x']) * u, m['from']['y'] + (m['y'] - m['from']['y']) * u)
    return pos


def gliding(t, ms, tail=100):
    """그 시각에 화살표가 움직이는 중인가(이동 끝 뒤 tail ms까지) — 긴 이동 중에는 기록으로 어림한 자리가 수십 px 벌어진다."""
    return any(m['start'] <= ms <= m['end'] + tail for m in t['motions'])


def cut_pointer(a, clean, guess, win=40):
    """화살표가 있는 화면 a와 같은 화면에서 화살표만 떠난 clean으로 흰 몸통을 뜬다 → (몸통, 왼쪽 위 프레임 px). 몸통이 60점이 안 되면 멈춘다."""
    x0, y0 = round(guess[0]) - win, round(guess[1]) - win
    g, c = a.mean(axis=2)[y0:y0 + 2 * win, x0:x0 + 2 * win], clean.mean(axis=2)[y0:y0 + 2 * win, x0:x0 + 2 * win]
    body = (g > 200) & (np.abs(g - c) > 40)
    ys, xs = np.nonzero(body)
    if len(ys) < 60:
        raise SystemExit(f'화살표 멈춤: 화살표 몸통을 뜨지 못했다({len(ys)}점) — 자리 {guess}')
    return body[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (int(x0 + xs.min()), int(y0 + ys.min()))


def locate(a, core, guess, win=30):
    """화살표 몸통 왼쪽 위 프레임 px — guess 둘레 ±win에서 몸통 자리가 가장 흰 자리. 돌려주는 것: (흰 정도에서 모자란 평균, x, y). 몸통이 절반 넘게 화면 안인 자리만 센다."""
    g = a.mean(axis=2)
    ph, pw = core.shape
    n, x0, y0 = 2 * win + 1, round(guess[0]) - win, round(guess[1]) - win
    lack, ok = np.zeros((n + ph - 1, n + pw - 1)), np.zeros((n + ph - 1, n + pw - 1))   # 찾는 범위 + 몸통 크기 — 화면 밖은 셈에서 뺀다
    ya, xa = max(0, y0), max(0, x0)
    yb, xb = min(g.shape[0], y0 + lack.shape[0]), min(g.shape[1], x0 + lack.shape[1])
    lack[ya - y0:yb - y0, xa - x0:xb - x0] = 255 - g[ya:yb, xa:xb]
    ok[ya - y0:yb - y0, xa - x0:xb - x0] = 1
    tot, cnt = np.zeros((n, n)), np.zeros((n, n))
    for dy, dx in zip(*np.nonzero(core)):
        tot += lack[dy:dy + n, dx:dx + n]; cnt += ok[dy:dy + n, dx:dx + n]
    e = np.where(cnt >= core.sum() / 2, tot / np.maximum(cnt, 1), np.inf)
    k = np.unravel_index(np.argmin(e), e.shape)
    return (float(e[k]), int(x0 + k[1]), int(y0 + k[0]))


def match(a, rgb, msk, area, edge=False):
    """그린 화살표 그림(rgb · msk — 덧그림.py가 녹화와 같은 화면 값으로 그려 뜬 것, msk는 거의 불투명한 점)이 a의 어디에 있는지 — area = (x0, y0, x1, y1)은 그림 왼쪽 위가 올 수 있는 범위(프레임 px).
    흰 속만 보는 locate와 달리 검은 테까지 견주므로 흰 바탕(결과 화면) 위에서도 헷갈리지 않는다. 돌려주는 것: (점마다 RGB 차의 평균, x, y). 그림이 화면 밖으로 나가는 자리는 세지 않는다 —
    edge면 화면 오른쪽 · 아래 끝에 걸쳐 반 넘게 보이는 자리도 센다(보이는 점만 견준다 — 화살표를 화면 끝에 둔 강조)."""
    H, W = a.shape[:2]
    h, w = msk.shape
    x0, y0 = max(0, int(area[0])), max(0, int(area[1]))
    x1, y1 = min(W - (w // 2 if edge else w), int(area[2])), min(H - (h // 2 if edge else h), int(area[3]))
    if x1 < x0 or y1 < y0:
        return (np.inf, x0, y0)
    nx, ny = x1 - x0 + 1, y1 - y0 + 1
    reg = np.zeros((3, ny + h - 1, nx + w - 1), np.float32)   # 빛깔 판마다 따로(마지막 축 3으로 더하면 느리다)
    ok = np.zeros((ny + h - 1, nx + w - 1), np.float32)
    part = a[y0:y1 + h, x0:x1 + w]
    reg[:, :part.shape[0], :part.shape[1]] = np.moveaxis(part, 2, 0)
    ok[:part.shape[0], :part.shape[1]] = 1
    full = bool(ok.all())                                   # 찾는 범위가 모두 화면 안
    tot, cnt = np.zeros((ny, nx), np.float32), np.zeros((ny, nx), np.float32)
    ys, xs = np.nonzero(msk)
    cols, inv = np.unique(rgb[ys, xs], axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    # 점마다의 차는 정수(0 ~ 765)이고 합도 2^24보다 작아 float32로 딱 맞으므로, 더하는 차례가 달라도 값이 같다 — 같은 빛깔의 점은 차 판을 한 번만 만든다
    for k, c in enumerate(cols):
        d = np.abs(reg[0] - c[0]); d += np.abs(reg[1] - c[1]); d += np.abs(reg[2] - c[2])
        if not full:
            d *= ok
        for dy, dx in zip(ys[inv == k], xs[inv == k]):
            tot += d[dy:dy + ny, dx:dx + nx]
    if full:
        cnt[:] = len(ys)
    else:
        for dy, dx in zip(ys, xs):
            cnt += ok[dy:dy + ny, dx:dx + nx]
    e = np.where(cnt >= msk.sum() / 2, tot / (3 * np.maximum(cnt, 1)), np.inf)
    k = np.unravel_index(np.argmin(e), e.shape)
    return (float(e[k]), int(x0 + k[1]), int(y0 + k[0]))


def grow(m):
    """bool 배열을 한 점 넓힌다(가장자리에서 반대편으로 넘어가지 않게)."""
    p = np.pad(m, 1)
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def glide_ms(dist):
    """녹화 화살표가 dist(CSS px)를 움직이는 시간(ms) — ui.mjs moveCore와 같은 셈."""
    return round(max(260, min(620, 200 + dist * 0.4)))
