"""경보를 사건으로 묶는 코드 — 같은 설비에서 이어서 온 경보는 바로 묶고, 같은 라인에서 비슷한 때 온 것은 「같은 사건일 수도 있음」으로 표시만 한다."""
from datetime import timedelta


def make_groups(alarms, settings):
    same_asset, same_line = timedelta(hours=settings['같은_설비_시간']), timedelta(minutes=settings['같은_라인_분'])
    groups = []
    for a in alarms:
        mine = next((g for g in groups if g['asset'] == a['asset'] and a['time'] - g['last'] <= same_asset), None)
        if mine:
            mine['alarms'].append(a['no'])
            mine['last'] = a['time']
        else:
            groups.append({'alarms': [a['no']], 'asset': a['asset'], 'line': a['line'], 'first': a['time'], 'last': a['time']})
    maybe = []
    for line in dict.fromkeys(g['line'] for g in groups):
        chain = sorted((g['first'], k) for k, g in enumerate(groups) if g['line'] == line)
        run = [chain[0]]
        for item in chain[1:] + [None]:
            if item and item[0] - run[-1][0] <= same_line:
                run.append(item)
                continue
            if len(run) > 1:
                maybe.append({'groups': [k for _, k in run], 'why': f'{line}에서 {settings["같은_라인_분"]}분 안에 이어 울림'})
            run = [item]
    return {'groups': [{'alarms': g['alarms'], 'why': f'{g["asset"]}에서 이어서 울림' if len(g['alarms']) > 1 else ''} for g in groups], 'maybe': maybe}
