def read_margin(asset: str, tag: str) -> dict:
    """설비 하나의 센서 하나가 밤이 끝난 지금 얼마인지, 설비가 저절로 멈추는 값까지 얼마나 남았는지, 최근 30분의 빠르기로 그대로 가면 언제 거기에 닿는지 계산해 돌려준다.
    설비가 지금 어떤지, 앞으로 얼마나 버틸지를 적을 때는 직접 셈하지 말고 이 도구가 낸 값을 그대로 쓴다.

    Args:
        asset: 설비 코드(예: HYD-09).
        tag: 센서 이름 하나(예: TS1).
    """
    try:
        got = [(datetime.fromisoformat(t), v) for t, v, q in nights.values(asset, tag) if q == 'good']
    except nights.NightError as e:
        return {'error': str(e)}
    if not got:
        return {'error': f'{asset}의 값 기록에 {tag}가 없습니다.'}
    end = got[-1][0]
    near = lambda minutes: [(t, v) for t, v in got if end - t <= timedelta(minutes=minutes)]
    mean = lambda rows: sum(v for _, v in rows) / len(rows)
    now, half = mean(near(5)), near(30)
    hours = [(t - end).total_seconds() / 3600 for t, _ in half]
    mid, level = sum(hours) / len(hours), mean(half)
    spread = sum((h - mid) ** 2 for h in hours)
    speed = sum((h - mid) * (v - level) for h, (_, v) in zip(hours, half)) / spread if spread else 0.0
    out = {'asset': asset, 'tag': tag, 'last_measured_at': end.isoformat(), 'now': round(now, 2), 'now_is': '마지막 5분에 실제로 잰 값의 평균', 'change_per_hour': round(speed, 2)}
    found = graph.run('MATCH (s:Sensor {id: $id}) RETURN s.limit, s.limit_direction', {'id': f'{asset}:{tag}'}, read_only=True)['rows']
    if not found or found[0][0] is None:
        return out | {'stops_at': None, 'note': '이 센서에는 설비가 저절로 멈추는 값이 정해져 있지 않다.'}
    from app.utils import detect
    if detect.night_span(nights.folder())[1] - end > timedelta(minutes=5):
        return out | {'stops_at': float(found[0][0]), 'note': f'값이 {end.isoformat(timespec="minutes")}에 끊겨, 지금 얼마인지 알 수 없다.'}
    limit, up = float(found[0][0]), found[0][1] != 'lower'
    left = limit - now if up else now - limit
    toward = speed if up else -speed
    reach = (end + timedelta(hours=left / toward)).isoformat(timespec='minutes') if left > 0 and toward > 0.005 else None
    return out | {'stops_at': limit, 'left': round(left, 2), 'reaches_at': reach, 'note': '닿을 때는 최근 30분에 잰 값의 빠르기가 그대로 이어진다고 보고 셈한 어림이다.' if reach else '멈추는 값 쪽으로 가고 있지 않거나 거의 움직이지 않는다.'}
