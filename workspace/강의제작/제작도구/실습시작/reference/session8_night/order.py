"""정비 순서를 계산하는 코드 — 기준 표(order_rules.csv)의 차례대로 줄을 세우고, 오늘 쓸 수 있는 시간 안에 드는 데까지 오늘 할 일로 담는다."""

HOW = {'예부터': lambda v: not v, '아니오부터': bool, '짧은 것부터': lambda v: 10**9 if v is None else v, '긴 것부터': lambda v: -(v or 0), '많은 것부터': lambda v: -(v or 0), '적은 것부터': lambda v: v or 0}

SAY = {'멈춰 있나': lambda v: '지금 멈춰 있다' if v else '', '납기까지 시간': lambda v: '남은 납기가 없다' if v is None else f'납기까지 {v:g}시간', '울린 경보 수': lambda v: f'경보 {v}건',
       '경보가 남아 있나': lambda v: '아직 경보가 풀리지 않았다' if v else '', '정비 시간': lambda v: f'{v:g}시간 걸린다'}


def plan(works, hours, rules):
    rules = sorted(rules, key=lambda r: int(r['차례']))
    ready = sorted(works, key=lambda w: [HOW[r['먼저 할 것']](w[r['기준']]) for r in rules])
    today, later, left = [], [], hours
    for w in ready:
        why = ' · '.join(SAY[r['기준']](w[r['기준']]) for r in rules if SAY[r['기준']](w[r['기준']]))
        if w['정비 시간'] <= left:
            left -= w['정비 시간']
            today.append({'key': w['key'], 'why': why})
        else:
            later.append({'key': w['key'], 'why': why + f' · 차례가 왔을 때 남은 시간이 {left:g}시간이라 들어가지 않는다'})
    return {'today': today, 'later': later}
