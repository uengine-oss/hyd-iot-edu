"""감지 프로그램 — 하룻밤 동안 잰 값을 감지 기준 표와 비교해 경보를 낸다. 제공 파일 — 고치지 않는다(기준은 표에서 바꾼다).

사람도 LLM도 보지 않는다. 같은 값에 같은 기준이면 늘 같은 경보가 나온다.

읽는 것
    app/features/detection_rules.csv      감지 기준 표 — 한 줄이 기준 하나. # 줄은 건너뛴다.
    data/plant/units.csv                  맡은 설비(설비 · 라인 · 모델)
    data/nights/<밤>/values/<설비>.csv     그 밤에 5초마다 잰 값(asset,tag,measured_at,value,quality)
    data/nights/<밤>/state.csv            설비의 가동 상태와 설정이 바뀐 기록(asset,changed_at,run_state,trip_reason,fan_speed_pct,pump_load_pct)
쓰는 것
    output/nights/<밤>/alarms.csv          경보 목록 — 앞 회차의 경보 파일과 같은 열(alarm_id,asset,time,pattern,message)에 라인과 풀린 시각을 더했다

감지 기준 표의 열
    pattern     경보 이름(영문 대문자와 _)            name       우리말 이름
    model       그 기준을 볼 설비 모델(비우면 모두)
    condition   경보가 울리는 조건. 비교(> >= < <= == !=)를 and · or · not 으로 잇는다. 쓸 수 있는 이름은
                  TS1 · CE · VS1 처럼 값 기록에 있는 센서 이름      slope(TS1)  최근 60초 동안 그 값이 1초에 얼마씩 오르내리나
                  RUN_STATE  가동 상태(RUN · STOP · TRIP)           TRIP_REASON  멈춘 까닭(OVERTEMP · LOW_PRESSURE · HIGH_VIBRATION)
                  LOAD · FAN  펌프 부하 · 팬 속도 설정(%)            SILENCE  그 설비에서 마지막 값이 들어온 뒤 지난 시간(초)
    hold_s      조건이 몇 초 동안 이어져야 울리나(0이면 바로)
    clear       경보가 풀리는 조건(비우면 condition이 60초 동안 맞지 않을 때). 풀린 뒤에 다시 조건이 맞으면 새 경보가 울린다
    source      그 기준이 적힌 문서
"""
import ast
import csv
import re
from collections import deque
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = 'app/features/detection_rules.csv'
UNITS = 'data/plant/units.csv'
STEP_S, SLOPE_S, CLEAR_S = 5, 60, 60
WORDS = {'RUN_STATE': ('RUN', 'STOP', 'TRIP'), 'TRIP_REASON': ('OVERTEMP', 'LOW_PRESSURE', 'HIGH_VIBRATION')}
RULE_COLUMNS = ['pattern', 'name', 'model', 'condition', 'hold_s', 'clear', 'source']
ALARM_COLUMNS = ['alarm_id', 'asset', 'line', 'time', 'pattern', 'message', 'cleared_at']


class RuleError(ValueError):
    """감지 기준 표를 읽을 수 없을 때 — 파일:줄과 까닭."""


class Condition(ast.NodeTransformer):
    """기준 한 칸의 글 — 비교를 and · or · not 으로 이은 것만 받아, 그 시각의 값으로 참 · 거짓을 낸다. 필요한 값이 없으면 None(모름)."""

    def __init__(self, text, where):
        self.text, self.where, self.names, self.slopes = text, where, set(), set()
        try:
            tree = ast.parse(text, mode='eval')
        except SyntaxError:
            raise RuleError(f'{where}: 조건 「{text}」을 읽을 수 없습니다. 비교를 and · or 로 이은 꼴인지 보세요.') from None
        self.code = compile(ast.fix_missing_locations(ast.Expression(self.visit(tree.body))), where, 'eval')

    def generic_visit(self, n):
        raise RuleError(f'{self.where}: 조건 「{self.text}」에 쓸 수 없는 꼴이 있습니다.')

    def visit_BoolOp(self, n):
        n.values = [self.visit(v) for v in n.values]
        return n

    def visit_UnaryOp(self, n):
        if not isinstance(n.op, ast.Not):
            return self.generic_visit(n)
        n.operand = self.visit(n.operand)
        return n

    def visit_Compare(self, n):
        if len(n.ops) != 1 or not isinstance(n.ops[0], (ast.Gt, ast.GtE, ast.Lt, ast.LtE, ast.Eq, ast.NotEq)):
            return self.generic_visit(n)
        try:
            right = ast.literal_eval(n.comparators[0])
        except ValueError:
            return self.generic_visit(n)
        n.left = self._name(n.left)
        name = n.left.id
        if name in WORDS:
            if right not in WORDS[name] or not isinstance(n.ops[0], (ast.Eq, ast.NotEq)):
                raise RuleError(f'{self.where}: {name}는 {" · ".join(WORDS[name])} 가운데 하나와 == 나 != 로 비교합니다(「{self.text}」).')
        elif isinstance(right, bool) or not isinstance(right, (int, float)):
            raise RuleError(f'{self.where}: {name}와 견줄 숫자가 아닙니다(「{self.text}」).')
        n.comparators = [ast.Constant(right)]
        return n

    def _name(self, n):
        if isinstance(n, ast.Name):
            self.names.add(n.id)
            return n
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'slope' and len(n.args) == 1 and isinstance(n.args[0], ast.Name):
            self.slopes.add(n.args[0].id)
            self.names.add(f'slope_{n.args[0].id}')
            return ast.Name(f'slope_{n.args[0].id}', ast.Load())
        return self.generic_visit(n)

    def test(self, now):
        for name in self.names:
            if now.get(name) is None and name != 'TRIP_REASON':
                return None
        return eval(self.code, {'__builtins__': {}}, now)                 # 위에서 비교와 and · or · not 뿐인 것만 남겼다


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def load_rules(path=None):
    path = Path(path or ROOT / RULES)
    lines = [(no, line) for no, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1) if line.strip() and not line.startswith('#')]
    if not lines or next(csv.reader([lines[0][1]])) != RULE_COLUMNS:
        raise RuleError(f'{path.name}: 첫 줄의 열 이름이 {",".join(RULE_COLUMNS)} 이어야 합니다.')
    rules, seen = [], set()
    for no, line in lines[1:]:
        cells, where = next(csv.reader([line])), f'{path.name}:{no}'
        if len(cells) != len(RULE_COLUMNS):
            raise RuleError(f'{where}: 칸이 {len(cells)}개입니다({len(RULE_COLUMNS)}개여야 합니다). 쉼표가 든 칸은 큰따옴표로 감쌉니다.')
        r = dict(zip(RULE_COLUMNS, (c.strip() for c in cells)))
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*', r['pattern']) or not r['name'] or not r['condition']:
            raise RuleError(f'{where}: pattern(영문 대문자와 _) · name · condition은 비워 둘 수 없습니다.')
        if (r['pattern'], r['model']) in seen:
            raise RuleError(f'{where}: 같은 모델에 {r["pattern"]} 기준이 두 줄입니다.')
        seen.add((r['pattern'], r['model']))
        try:
            hold = float(r['hold_s'])
        except ValueError:
            raise RuleError(f'{where}: hold_s 「{r["hold_s"]}」이 숫자가 아닙니다.') from None
        rules.append(r | {'no': no, 'hold': hold, 'when': Condition(r['condition'], where), 'until': Condition(r['clear'], where) if r['clear'] else None})
    if not rules:
        raise RuleError(f'{path.name}: 기준이 한 줄도 없습니다.')
    return rules


def slope_of(points):
    n = len(points)
    if n < 2:
        return None
    tm, vm = sum(t for t, _ in points) / n, sum(v for _, v in points) / n
    sxx = sum((t - tm) ** 2 for t, _ in points)
    return sum((t - tm) * (v - vm) for t, v in points) / sxx if sxx else None


def ticks(night, asset, begin, end, slopes=()):
    """그 설비의 5초마다의 값 묶음. 값이 없는 시각에는 SILENCE(마지막 값 뒤 지난 초)만 는다. slopes = 기울기를 셈할 센서 이름들."""
    values = {}
    with open(night / 'values' / f'{asset}.csv', encoding='utf-8-sig') as f:
        f.readline()
        for line in f:
            _, tag, stamp, value, quality = line.rstrip('\n').split(',')
            if quality == 'good':
                values.setdefault(stamp, {})[tag] = float(value)
    state = sorted((r for r in read_csv(night / 'state.csv') if r['asset'] == asset), key=lambda r: r['changed_at'])
    windows, setting, k, last = {t: deque() for t in slopes}, {}, 0, 0
    for seconds in range(0, int((end - begin).total_seconds()) + 1, STEP_S):
        t = begin + timedelta(seconds=seconds)
        stamp = t.isoformat()
        while k < len(state) and state[k]['changed_at'] <= stamp:
            s = state[k]
            setting = {'RUN_STATE': s['run_state'], 'TRIP_REASON': s['trip_reason'] or None, 'FAN': float(s['fan_speed_pct']), 'LOAD': float(s['pump_load_pct'])}
            k += 1
        now = values.get(stamp, {})
        if now:
            last = seconds
        for tag, w in windows.items():
            if tag in now:
                w.append((seconds, now[tag]))
                while seconds - w[0][0] > SLOPE_S:
                    w.popleft()
                now[f'slope_{tag}'] = slope_of(w)
        yield t, {**now, **setting, 'SILENCE': seconds - last}


def watch(rule, moments):
    """기준 하나를 밤새 본다 → [(울린 시각, 풀린 시각 | None)]."""
    out, phase, since = [], '조용함', None
    for t, now in moments:
        if phase == '조용함':
            hit = rule['when'].test(now)
            since = (since or t) if hit else None
            if since and (t - since).total_seconds() >= rule['hold']:
                out.append([t, None])
                phase, since = '울림', None
        else:
            done = rule['until'].test(now) if rule['until'] else (lambda h: None if h is None else not h)(rule['when'].test(now))
            since = (since or t) if done else None
            if since and (t - since).total_seconds() >= CLEAR_S:
                out[-1][1] = t
                phase, since = '조용함', None
    return out


@lru_cache(maxsize=4)
def night_span(night):
    """밤의 처음과 끝 — 맡은 설비가 남긴 값 가운데 가장 이른 시각과 가장 늦은 시각."""
    first, last = [], []
    for p in sorted((night / 'values').glob('*.csv')):
        with open(p, encoding='utf-8-sig') as f:
            f.readline()
            stamps = [line.split(',')[2] for line in f]
        first.append(min(stamps))
        last.append(max(stamps))
    if not first:
        raise FileNotFoundError(f'{night}/values 에 값 파일이 없습니다.')
    return datetime.fromisoformat(min(first)), datetime.fromisoformat(max(last))


def detect(night, rules=None, root=None):
    """그 밤의 경보 목록 → [{alarm_id, asset, line, time, pattern, message, cleared_at}] (시각 차례)."""
    root = Path(root or ROOT)
    rules = rules or load_rules(root / RULES)
    begin, end = night_span(night)
    found, seen = [], {}
    for unit in read_csv(root / UNITS):
        mine = [r for r in rules if r['model'] in ('', unit['model'])]
        need = {t for r in mine for c in (r['when'], r['until']) if c for t in c.slopes}
        moments = list(ticks(night, unit['asset'], begin, end, need))
        names = {name for _, now in moments for name in now} | {'TRIP_REASON'}
        for rule in mine:
            seen.setdefault(rule['no'], set()).update(names)
            for raised, cleared in watch(rule, moments):
                found.append((raised, unit['asset'], unit['line'], rule, cleared))
    for rule in rules:                                                   # 아무 설비에도 없는 이름을 쓴 기준은 밤새 조용하다 — 기준이 틀린 것이라 알린다
        lost = sorted(n.replace('slope_', '') for c in (rule['when'], rule['until']) if c for n in c.names - seen.get(rule['no'], set()))
        if rule['no'] not in seen:
            raise RuleError(f'{RULES}:{rule["no"]}: 모델 「{rule["model"]}」인 설비가 맡은 설비 가운데 없습니다.')
        if lost:
            raise RuleError(f'{RULES}:{rule["no"]}: {" · ".join(lost)} — 그 설비들의 값 기록에 없는 이름입니다.')
    found.sort(key=lambda x: (x[0], x[1]))
    return [dict(zip(ALARM_COLUMNS, [no, asset, line, raised.isoformat(), rule['pattern'], f'{rule["name"]} — {rule["condition"]}',
                                     cleared.isoformat() if cleared else ''])) for no, (raised, asset, line, rule, cleared) in enumerate(found, 1)]


def write_alarms(alarms, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, ALARM_COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(alarms)


def count_values(night):
    """그 밤 값 기록의 줄 수(열 이름 줄 빼고)."""
    return sum(sum(1 for _ in open(p, 'rb')) - 1 for p in (night / 'values').glob('*.csv'))
