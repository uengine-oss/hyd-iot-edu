"""밤마다의 자료를 읽는 곳 — 제공 파일, 고치지 않는다. 도구 · 묶는 코드 · 검사 코드가 모두 여기를 거쳐 읽는다.

지금 보는 밤은 환경 변수 LAB_NIGHT(run.py의 --night)가 정하고, 없으면 morning이 마지막에 본 밤(output/now_night.txt), 그것도 없으면 data/nights/의 가장 이른 밤이다.
    called(asset)                    HYD-03 → 3호기
    clock()                          랩의 지금 — 가장 늦은 밤의 다음 날
    others()                         받아 둔 밤 가운데 지금 보는 밤이 아닌 것
    latest()                         가장 최근 밤 — 아직 받지 않았으면 랩 폴더 옆 plant-data/에서 받아 오고, 그 밤을 지금 보는 밤으로 둔다. 그날 정비팀 시간과 생산 오더도 함께 와 data/business/의 표에 이어 적힌다
    beside(name)                     랩 폴더 옆에 함께 받은 자리 — 없으면 멈춘다
    read_json(path, again)           사람이 손으로도 고치는 JSON 파일 — 꼴이 깨졌으면 파일:줄과 까닭을 알린다
    same_night(text)                 「2026-12-03 밤」 「12월 3일」처럼 적은 글이 지금 보는 밤인가
    folder()                         그 밤의 자료 폴더 data/nights/<밤>/(답을 아는 지난 밤들은 data/past/<밤>/)
    span()                           그 밤이 시작한 때와 끝난 때 — 밤의 이름은 시작한 날짜다. 2026-12-03 밤은 다음 날인 12월 4일 아침 6시에 끝난다
    tag()                            결과와 실행 기록에 붙는 이름 — 그 밤, 또는 여러 번 재는 동안에는 <밤>--<차례>(환경 변수 LAB_SLOT, measure가 정한다)
    out(name)                        그 밤의 결과를 쓰는 자리 output/nights/<tag>/<name>
    workdays()                       그 밤이 끝난 날과 그다음 근무일을 적은 글 — 「오늘은 2026-12-04(금)이고, 다음 근무일은 2026-12-07(월)입니다」
    alarms()                         그 밤의 경보 목록(python run.py detect가 낸 것)
    values(asset, tag, start, end)   그 설비의 센서 하나가 그 구간에 잰 값 [(시각, 값, 품질)]
    summary(asset, tag, start, end, parts)   구간을 parts개로 나눠 평균 · 가장 낮은 값 · 가장 높은 값
    trend(asset, tag, minutes=30)    밤의 마지막 minutes분 동안 그 값이 한 시간에 얼마씩 오르내렸나 — 그 사이의 값 모두에 맞춘 곧은 선의 기울기.
                                     5초마다 잰 값은 조금씩 흔들려서, 첫 값과 끝 값만 비교하면 같은 30분에서도 답이 크게 달라진다. 값이 모자라면 None
"""
import csv
import json
import os
import re
import shutil
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NIGHTS, PAST, BUSINESS = ROOT / 'data/nights', ROOT / 'data/past', ROOT / 'data/business'
PLANT, NOW = ROOT.parent / 'plant-data', ROOT / 'output/now_night.txt'      # 설비의 값이 모이는 곳 · morning이 마지막에 본 밤


class NightError(Exception):
    """그 밤의 자료나 앞 단계의 결과가 없을 때 — 무엇을 먼저 하면 되는지까지 적는다."""


def rows(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def beside(name):
    """랩 폴더 옆에 함께 받은 자리 — 없는 것을 비어 있는 것으로 여기지 않는다."""
    p = ROOT.parent / name
    if not p.exists():
        raise NightError(f'랩 폴더 옆에 있어야 할 {name} — 찾지 못했습니다. 받은 폴더의 자리를 바꾸지 않았는지 봅니다({ROOT.name} 폴더만 옮기면 옆에 있던 자료를 읽지 못합니다).')
    return p


def read_json(path, again=''):
    """사람이 손으로도 고치는 JSON 파일을 읽는다. 꼴이 깨졌으면 어느 파일 몇째 줄이 왜 그런지 쉬운 말로 알린다. again = 되돌리거나 다시 만드는 법."""
    text = path.read_text(encoding='utf-8-sig')
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        said, line = e.msg.lower(), text.split('\n')[e.lineno - 1]
        why = ('따옴표가 “ ” 꼴로 적혀 있습니다. 키보드로 치는 곧은 큰따옴표 " 로 바꿉니다' if text[e.pos:e.pos + 1] in tuple('“”‘’') or re.search('[“”‘’],?\\s*$', line) else
               '이 줄의 글을 닫는 큰따옴표 " 가 빠졌습니다' if 'control character' in said or 'unterminated' in said else
               '이 앞에 쉼표(,)가 빠졌거나, 글 안에 큰따옴표 " 가 들어 있습니다' if "',' delimiter" in said else
               '바로 앞에 쉼표(,)가 하나 더 있거나, 이름을 감싸는 큰따옴표 " 가 빠졌습니다' if 'property name' in said or 'trailing comma' in said else
               '괄호나 쉼표, 큰따옴표의 짝이 맞지 않습니다')
        raise NightError(f'{path.relative_to(ROOT).as_posix()}:{e.lineno} — {why}.' + (f' {again}' if again else '')) from None


def received():
    return sorted(p.name for p in NIGHTS.iterdir() if p.is_dir() and not p.name.endswith('받는중')) if NIGHTS.is_dir() else []


def name():
    have = received()
    want = os.environ.get('LAB_NIGHT') or (NOW.read_text(encoding='utf-8').strip() if NOW.is_file() else '') or (have[0] if have else '')
    if want not in have and not (want and (PAST / want / 'values').is_dir()):
        raise NightError(f'밤 「{want}」의 자료가 없습니다. 있는 밤: {" · ".join(have) or "없음"}')
    return want


def others():
    return [n for n in received() if n != name()]


def same_night(text):
    """「2026-12-03」 「2026-12-03 밤」 「12월 3일」 → 지금 보는 밤인가. 날짜로 읽을 수 없으면 None."""
    n, d = [int(x) for x in re.findall(r'\d+', str(text))], date.fromisoformat(name())
    return n[-2:] == [d.month, d.day] if len(n) in (2, 3) else None


def newest():
    """공장이 남긴 가장 늦은 밤 — 아직 받지 않았어도 된다."""
    return max(p.name for where in (PLANT, NIGHTS) if where.is_dir() for p in where.iterdir() if p.is_dir() and not p.name.endswith('받는중'))


def clock():
    """랩의 지금 — 날짜는 가장 늦은 밤의 다음 날, 시각은 컴퓨터 시계. 승인 기록에 실습하는 날짜가 찍혀 이야기 속 날짜와 어긋나지 않게 한다."""
    return datetime.combine(date.fromisoformat(newest()) + timedelta(days=1), datetime.now().astimezone().timetz()).isoformat(timespec='seconds')


def called(asset):
    """HYD-03 → 3호기 — 공장 사람들이 부르는 이름."""
    return f'{int(asset[4:])}호기' if asset[:4] == 'HYD-' and asset[4:].isdigit() else asset


def receive(night):
    """설비의 값이 모이는 곳에서 그 밤을 받아 온다. 그날 정비팀 시간과 생산 오더의 줄은 업무 표에 이어 적는다."""
    part = NIGHTS / f'{night}.받는중'                                  # 받다가 끊긴 폴더를 다 받은 것으로 여기지 않는다
    shutil.rmtree(part, ignore_errors=True)
    shutil.copytree(PLANT / night, part)
    for new in sorted((part / 'business').glob('*.csv')):
        table = (BUSINESS / new.name).read_text(encoding='utf-8-sig').rstrip('\n') + '\n'
        more = new.read_text(encoding='utf-8').splitlines(keepends=True)[1:]
        (BUSINESS / new.name).write_text(table + ''.join(x for x in more if x not in table), encoding='utf-8', newline='\n')
    shutil.rmtree(part / 'business', ignore_errors=True)
    part.rename(NIGHTS / night)


def latest():
    beside(PLANT.name)                                                 # 없으면 앞의 밤을 어젯밤으로 알고 돌게 된다
    night = newest()
    if night not in received():
        receive(night)
    NOW.parent.mkdir(parents=True, exist_ok=True)
    NOW.write_text(night + '\n', encoding='utf-8', newline='\n')
    return night


def bring_past():
    """답을 아는 지난 밤들을 랩 폴더 옆 past-nights/에서 data/past/로 가져온다 — 답안지가 들어 있어, 잴 때가 되어서야 가져온다."""
    if not PAST.is_dir():
        part = PAST.with_name('past.받는중')
        shutil.rmtree(part, ignore_errors=True)
        shutil.copytree(beside('past-nights'), part)
        part.rename(PAST)


def folder():
    night = name()
    return NIGHTS / night if (NIGHTS / night).is_dir() else PAST / night


def span():
    """그 밤이 시작한 때와 끝난 때(datetime 둘). 밤의 이름은 시작한 날짜라서, 끝난 때는 다음 날 아침이다."""
    from app.utils import detect
    return detect.night_span(folder())


def tag():
    return name() + (f'--{os.environ["LAB_SLOT"]}' if os.environ.get('LAB_SLOT') else '')


def out(file_name):
    p = ROOT / 'output/nights' / tag() / file_name
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def workdays():
    today = date.fromisoformat(name()) + timedelta(days=1)
    after = today + timedelta(days=1)
    while after.weekday() >= 5:
        after += timedelta(days=1)
    said = lambda d: f'{d.isoformat()}({"월화수목금토일"[d.weekday()]})'
    return f'오늘은 {said(today)}이고, 다음 근무일은 {said(after)}입니다'


def alarms():
    p = out('alarms.csv')
    if not p.is_file():
        raise NightError('이 밤의 경보 목록이 아직 없습니다 — 먼저 python run.py detect 를 실행합니다.')
    return rows(p)


def units():
    return {r['asset']: r for r in rows(ROOT / 'data/plant/units.csv')}


@lru_cache(maxsize=8)
def _values(path):
    by_tag = {}
    with open(path, encoding='utf-8-sig') as f:
        f.readline()
        for line in f:
            _, tag, stamp, value, quality = line.rstrip('\n').split(',')
            by_tag.setdefault(tag, []).append((stamp, float(value), quality))
    return by_tag


def tags(asset):
    p = folder() / 'values' / f'{asset}.csv'
    if not p.is_file():
        raise NightError(f'이 밤의 값 기록에 없는 설비입니다 — {asset}. 있는 설비: {" · ".join(sorted(x.stem for x in p.parent.glob("*.csv")))}')
    return _values(p)


def iso(text):
    """받은 시각 글 → 값 기록과 같은 꼴(+09:00)."""
    try:
        t = datetime.fromisoformat(str(text))
    except ValueError:
        raise NightError(f'시각 「{text}」을 읽지 못했습니다. 2026-12-04T02:19:25+09:00 꼴로 넣습니다.') from None
    return (t if t.tzinfo else t.replace(tzinfo=datetime.fromisoformat('2026-01-01T00:00:00+09:00').tzinfo)).isoformat()


def values(asset, tag, start=None, end=None):
    got, lo, hi = tags(asset).get(tag, []), iso(start) if start else '', iso(end) if end else '9'
    return [r for r in got if lo <= r[0] <= hi]


def trend(asset, tag, minutes=30):
    from app.utils import detect
    end = span()[1]
    good = [(datetime.fromisoformat(t), v) for t, v, q in values(asset, tag, (end - timedelta(minutes=minutes)).isoformat(), end.isoformat()) if q == 'good']
    speed = detect.slope_of([((t - end).total_seconds(), v) for t, v in good])      # 1초에 얼마
    return None if speed is None else speed * 3600


def summary(asset, tag, start, end, parts=8):
    got = [r for r in values(asset, tag, start, end) if r[2] == 'good']
    if not got:
        return []
    size = max(1, -(-len(got) // parts))
    out_rows = []
    for k in range(0, len(got), size):
        some = got[k:k + size]
        v = [x[1] for x in some]
        out_rows.append({'from': some[0][0], 'to': some[-1][0], 'average': round(sum(v) / len(v), 2), 'lowest': min(v), 'highest': max(v)})
    return out_rows
