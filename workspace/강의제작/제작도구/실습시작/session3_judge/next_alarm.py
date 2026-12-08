

# ───────────── 다음 경보 — 2호기의 경보 상황과 업무 값(data/next_alarm/)으로 같은 판정 기능 · 같은 표를 돌린다 ─────────────
def next_alarm(overrides=None):
    return show(overrides, T.DATA / 'next_alarm')


COMMANDS['next'] = ('다음 경보 판정과 견주기', next_alarm)
