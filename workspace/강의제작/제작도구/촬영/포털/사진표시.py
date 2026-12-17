"""포털 가이드 사진의 빨간 표시가 글자를 가로지르거나 가리지 않는지 재는 규칙(가이드 P-8)과 그 검사. 3회차 사진 도구(`사진_조치결과비교.py` · `사진_조치결과비교_화면.py`)가 가져다 쓴다.
처음에는 2회차 지식 지도 한 파일 가이드의 사진 도구(`사진_지식지도.py`) 안에 있었다 — 그 가이드를 웹 가이드 2-2로 바꾸고 옛 판을 지울 때(2026-12-17) 이 규칙만 여기로 옮겼다."""

RED, WIDTH = '#d32f2f', 4

# 표시 규칙(P-8): 선 굵기 WIDTH, 선의 안팎 GAP px 안에 글자 화소가 없고, 한 사진의 상자끼리는 GAP px 넘게 떨어진다.
# 글자 화소: 밝기 INK 미만인 화소(흐린 노드의 회색 글자까지 센다)에서 곧은 선(가로나 세로로 LINE px 넘게 이어진 화소와 그 둘레 LINE_NEAR px)을 빼고,
# 남은 화소를 8방향으로 이은 덩어리 가운데 높이가 GLYPH px 이하인 것. 노드 상자 · 표 줄 · 칸 테두리(곧은 선)와 지도의 곡선 연결선(높이가 큰 덩어리)은 글자가 아니다.
# 마우스 포인터는 글자 크기 덩어리라 사진마다 포인터 끝(x, y)을 적고, 그 자리(오른쪽 아래로 28×40)는 세지 않는다.
INK, GAP, LINE, LINE_NEAR, GLYPH = 225, 6, 30, 3, 40


def text_pixels(gray):
    """글자 화소 배열(bool). gray는 흑백 numpy 배열."""
    import numpy as np
    ink = gray < INK
    line = np.zeros_like(ink)
    for axis in (0, 1):
        a = ink if axis == 1 else ink.T
        s = np.cumsum(np.pad(a, ((0, 0), (1, 0))).astype(np.int32), axis=1)
        full = (s[:, LINE:] - s[:, :-LINE]) == LINE                 # 그 자리에서 시작하는 LINE칸이 모두 잉크
        start = np.pad(full, ((0, 0), (0, LINE - 1))).astype(np.int32)
        cover = np.cumsum(start, axis=1)
        cover[:, LINE:] -= cover[:, :-LINE].copy()
        m = cover > 0
        line |= m if axis == 1 else m.T
    near = line.copy()
    for dy in range(-LINE_NEAR, LINE_NEAR + 1):
        for dx in range(-LINE_NEAR, LINE_NEAR + 1):
            near |= np.roll(np.roll(line, dy, 0), dx, 1)
    rest = ink & ~near
    # 줄마다 이어진 구간(run)을 만들고, 위 줄 구간과 8방향으로 닿으면 한 덩어리로 묶는다.
    parent = []
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    runs, prev = [], []
    for y in range(rest.shape[0]):
        row = rest[y]
        if not row.any():
            prev = []
            continue
        d = np.diff(np.concatenate(([0], row.view(np.int8), [0])))
        starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        cur = []
        j = 0
        for x0, x1 in zip(starts.tolist(), ends.tolist()):
            k = len(parent)
            parent.append(k)
            runs.append((y, x0, x1, k))
            while j < len(prev) and prev[j][1] < x0:
                j += 1
            t = j
            while t < len(prev) and prev[t][0] <= x1:
                a, b = find(prev[t][2]), find(k)
                if a != b:
                    parent[b] = a
                t += 1
            cur.append((x0, x1, k))
        prev = cur
    top, bottom = {}, {}
    for y, x0, x1, k in runs:
        r = find(k)
        top[r] = min(top.get(r, y), y)
        bottom[r] = max(bottom.get(r, y), y)
    text = np.zeros_like(ink)
    for y, x0, x1, k in runs:
        r = find(k)
        if bottom[r] - top[r] + 1 <= GLYPH:
            text[y, x0:x1] = True
    return text


def mark_problems(text, rects, cursor, ink=None):
    """표시 규칙 위반 목록. text는 text_pixels의 결과(포인터 자리는 여기서 뺀다).
    ink(밝기 INK 미만 배열)를 주면 「상자 안이 비었는지」를 잉크로 본다 — 이미 누른 노드처럼 글자가 흐려 글자로 잡히지 않는 노드도 테두리로 대상이 있음을 안다."""
    text = text.copy()
    if cursor:
        x, y = cursor
        text[max(0, y-4):y+40, max(0, x-4):x+28] = False
    h, w = text.shape
    def count(x0, y0, x1, y1):
        return int(text[max(0, y0):min(h, y1), max(0, x0):min(w, x1)].sum())
    problems = []
    for r in rects:
        x0, y0, x1, y1 = r
        sides = {'위': count(x0-GAP, y0-GAP, x1+GAP, y0+WIDTH+GAP), '아래': count(x0-GAP, y1-WIDTH-GAP, x1+GAP, y1+GAP),
                 '왼쪽': count(x0-GAP, y0-GAP, x0+WIDTH+GAP, y1+GAP), '오른쪽': count(x1-WIDTH-GAP, y0-GAP, x1+GAP, y1+GAP)}
        problems += [f'{r} {side} 선 {GAP}px 안 글자 화소 {n}' for side, n in sides.items() if n]
        inside = (ink if ink is not None else text)[max(0, y0+WIDTH):y1-WIDTH, max(0, x0+WIDTH):x1-WIDTH]
        if not inside.any():
            problems.append(f'{r} 안이 비어 있음')
    for i, a in enumerate(rects):
        for b in rects[i+1:]:
            if a[0]-GAP < b[2] and b[0]-GAP < a[2] and a[1]-GAP < b[3] and b[1]-GAP < a[3]:
                problems.append(f'{a}와 {b}가 {GAP}px 안으로 붙거나 겹침')
    return problems
