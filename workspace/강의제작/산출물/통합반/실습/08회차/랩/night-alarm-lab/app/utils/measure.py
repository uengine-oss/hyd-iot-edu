"""보고서를 여러 번 쓰게 해서, 검토를 붙이기 전과 붙인 뒤를 나란히 재는 코드 — 제공 파일, 고치지 않는다.

    python run.py measure              답을 아는 밤마다 두 번씩 재고 output/measure.html에 나란히 보인다
    python run.py measure --times 3    밤마다 세 번씩

재는 법
    1. 밤마다 조사한 답과 정비 순서는 그대로 두고, 종합 에이전트에게 보고서를 새로 쓰게 한다 → 붙이기 전
    2. 그 보고서를 검사 코드와 검토자 에이전트로 확인하고 짚인 줄을 고쳐 쓰게 한다 → 붙인 뒤
    같은 보고서의 앞뒤를 비교하므로, 달라진 것은 모두 검토를 붙여서 생긴 것이다. 밤과 차례마다 프로세스를 따로 켜 동시에 잰다.
맞은 것으로 치는 것 — 답안지 data/past/report_expected.csv의 한 줄이 재는 것 하나다.
    「정비」가 정비 순서표에 있는 이름이면   보고서가 그 정비에 내린 판단이 「맞는 판단」과 같은가. 그 정비를 오늘 할 일로 잡았으면, 답안지가 「미루면 안 된다」일 때 맞은 것이다.
    「정비」가 정할 것이면                 보고서의 「정할 것」에서 그 설비를 다룬 글을 모두 모아, 「맞는 판단」에 적은 말이 있거나(「축 씰이 있다」) 없는가(「70 ℃가 없다」).
지난 밤들의 자료 — data/past/<밤>/(값 기록 · 그날 조사한 답과 순서). 처음 잴 때 랩 폴더 옆 past-nights/에서 가져온다. 지금 만들고 있는 밤은 output/nights/<밤>/의 답과 순서를 쓴다.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from app.utils import lab_agent as A
from app.utils import meeting, nights, review, team

EXPECTED, KEEP = 'data/past/report_expected.csv', ('alarms.csv', 'incidents.json', 'answers.json', 'order.json')
TOLD = re.compile(r'(.+?)\s*[이가은는]?\s+(있다|없다)')      # 「정할 것」의 글을 재는 줄 — 축 씰이 있다 · 70 ℃가 없다
AT_ONCE = 3                                         # 보고서 하나가 검토자를 여럿 켠다 — 더 겹치면 메모리가 작은 컴퓨터가 버티지 못한다


def add_arguments(parser):
    parser.add_argument('--times', type=int, default=2, help='measure: 밤마다 몇 번씩 잴지')


def units_in(text):
    """글에 나온 설비의 번호 — 「9~12호기」 「16 · 18호기」도 한 대씩 센다."""
    out = set()
    for many in re.findall(r'(\d+(?:\s*[~·,]\s*\d+)*)\s*호기', text):
        for part in re.split(r'\s*[·,]\s*', many):
            first, _, last = part.partition('~')
            out |= set(range(int(first), int(last or first) + 1))
    return out


def verdict(report, row):
    """그 줄에 보고서가 한 말 — 미룬 정비에 내린 판단이나, 그 설비의 「정할 것」에 적어 둔 말이 있는지."""
    if row['정비'] == meeting.DECIDE:
        word = TOLD.fullmatch(row['맞는 판단'])[1]
        told = ' '.join(t for t in map(review.plain, report['정할 것']) if int(row['설비'][4:]) in units_in(t))
        return f'{word}{A.josa(word, "이가")} {"있다" if word in told else "없다"}'
    same = lambda w: row['설비'] in w['설비'].split(' · ') and w['정비'] == row['정비']
    return next((w['판단'] for w in report['미룸'] if same(w)), None) or ('오늘 할 일' if any(map(same, report['오늘'])) else '보고서에 없음')


def right(said, row):
    if row['정비'] == meeting.DECIDE:
        return said.endswith(TOLD.fullmatch(row['맞는 판단'])[2])
    return said == row['맞는 판단'] or (said == '오늘 할 일' and row['맞는 판단'] == meeting.VERDICTS[1])


def source_of(night):
    """그 밤의 답과 순서가 있는 자리 — 지난 밤이면 그날 조사한 것(data/past/<밤>/asked/), 아니면 지금 만든 것."""
    past = nights.PAST / night / 'asked'
    source = past if past.is_dir() else A.ROOT / 'output/nights' / night
    lost = [n for n in KEEP if not (source / n).is_file()]
    if lost:
        raise A.Stop(f'{night} 밤의 {", ".join(lost)}이 아직 없습니다 — python run.py --night {night} 로 detect · group · investigate · order를 먼저 실행합니다.')
    return source


def expected():
    """답안지의 줄 — 잴 수 없게 적은 줄을 「0번 맞음」으로 세지 않도록, LLM을 켜기 전에 본다."""
    rows = A.rows_of(EXPECTED)[1]
    for no, r in rows:
        where, plan = f'{EXPECTED}:{no}', json.loads((source_of(r['밤']) / 'order.json').read_text(encoding='utf-8'))
        if r['정비'] == meeting.DECIDE:
            if not TOLD.fullmatch(r['맞는 판단']) or not re.fullmatch(r'HYD-\d+', r['설비']):
                raise A.Stop(f'{where} — 「{meeting.DECIDE}」의 글을 재는 줄은 「설비」에 설비 코드 하나를, 「맞는 판단」에 그 설비 얘기에 있어야 하거나 없어야 할 말을 적습니다(예: 축 씰이 있다 · 70 ℃가 없다). 지금: {r["설비"]} · {r["맞는 판단"]}')
        elif not any(r['설비'] in w['설비'].split(' · ') and w['정비'] == r['정비'] for w in plan['오늘'] + plan['미룸']):
            raise A.Stop(f'{where} — {r["설비"]}의 「{r["정비"]}」{A.josa(r["정비"], "은는")} 그 밤의 정비 순서표에 없어 잴 수 없습니다. 보고서의 「{meeting.DECIDE}」에 적히는 얘기를 재려면 「정비」 칸에 {meeting.DECIDE}이라고 적습니다.')
        elif r['맞는 판단'] not in meeting.VERDICTS:
            raise A.Stop(f'{where} — 「맞는 판단」은 {" · ".join(meeting.VERDICTS)} 가운데 하나로 적습니다(지금 「{r["맞는 판단"]}」).')
    return [r for _, r in rows]


def prepare(night, slot):
    """그 밤의 답과 순서를 이번 차례의 자리(output/nights/<밤>--<차례>/)로 옮긴다."""
    source, past = source_of(night), nights.PAST / night / 'asked'
    here = A.ROOT / 'output/nights' / f'{night}--{slot}'
    shutil.rmtree(here, ignore_errors=True)
    here.mkdir(parents=True)
    for n in KEEP:
        shutil.copy(source / n, here / n)
    for a in json.loads((source / 'answers.json').read_text(encoding='utf-8'))['answers']:
        name = f'incident-{a["incident"]}.json'
        trace = past / name if past.is_dir() else A.ROOT / 'output/trace' / f'{night}--{name}'
        if trace.is_file():
            (A.ROOT / 'output/trace').mkdir(parents=True, exist_ok=True)
            shutil.copy(trace, A.ROOT / 'output/trace' / f'{night}--{slot}--{name}')


def once(args):
    """measure가 켜는 프로세스 하나 — 보고서를 쓰고, 확인해 고치고, 앞뒤를 남긴다."""
    begin = time.perf_counter()
    meeting.report(args)
    before, wrote, reported = meeting.read_json('report.json', 'report'), team.took(begin, 'report', 'ask-*'), time.perf_counter()
    review.review(args)
    after, log = meeting.read_json('report.json', 'report'), meeting.read_json('review.json', 'review')
    was, fixed = review.lines(before), log[0].get('고친 글', {})
    found = [{'줄': x['줄'], '누가': who, '무엇이': x['무엇이'], '처음 글': was.get(x['줄'], ''), '고친 글': fixed.get(x['줄'], was.get(x['줄'], ''))} for who in ('검사 코드', '검토자') for x in log[0][who] or [] if not x.get('끝내지 못함')]
    pick = lambda r: {k: r[k] for k in ('오늘', '미룸', '함께 읽고 알게 된 것', '정할 것')}
    nights.out('measured.json').write_text(A.hide(json.dumps({'전': pick(before), '뒤': pick(after), '쓰는 데': round(wrote), '확인하는 데': round(team.took(reported, 'review-*', 'report-fix-*')),
                                                              '짚은 것': found}, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    return 0


def run_job(job):
    night, slot = job
    log = A.ROOT / 'output/nights' / f'{night}--{slot}' / 'log-measure.txt'
    with open(log, 'w', encoding='utf-8', newline='\n') as f:
        code = subprocess.run([sys.executable, '-X', 'utf8', 'run.py', 'measure-one', '--no-open'], cwd=A.ROOT, stdout=f, stderr=subprocess.STDOUT, env=os.environ | {'LAB_NIGHT': night, 'LAB_SLOT': slot}).returncode
    p = log.with_name('measured.json')
    got = json.loads(p.read_text(encoding='utf-8')) if code == 0 and p.is_file() else None
    last = ([x.strip() for x in log.read_text(encoding='utf-8').splitlines() if x.strip()] or ['까닭이 남지 않음'])[-1]
    A.say(f'  {night} 밤 · {slot[1:]}번째 — ' + (f'썼고({got["쓰는 데"]}초) 확인했습니다({got["확인하는 데"]}초, 짚은 줄 {len(got["짚은 것"])}개)' if got else f'끝내지 못함 — {last} (나온 글 전체: {log.relative_to(A.ROOT).as_posix()})'))
    return got


def measure(args):
    from app.ui import night_page
    nights.bring_past()
    rows = expected()
    A.say(f'답안지: {EXPECTED}')
    order = list(dict.fromkeys(r['밤'] for r in rows))
    jobs = [(night, f'm{k}') for night in order for k in range(1, max(1, args.times) + 1)]
    for job in jobs:
        prepare(*job)
    A.say(f'답을 아는 밤 {len(order)}개를 {max(1, args.times)}번씩, 보고서 {len(jobs)}장을 {AT_ONCE}장씩 동시에 쓰고 확인합니다.')
    begin = time.perf_counter()
    with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
        got = dict(zip(jobs, pool.map(run_job, jobs)))
    table = []
    for r in rows:
        mine = [got[j] for j in jobs if j[0] == r['밤'] and got[j]]
        said = {side: [verdict(g[side], r) for g in mine] for side in ('전', '뒤')}
        table.append(r | {'번': len(mine)} | {side: {'말': v, '맞음': sum(right(x, r) for x in v)} for side, v in said.items()})
    for t in table:
        A.say(f'{t["밤"]} · {nights.called(t["설비"])} {t["정비"]} — 붙이기 전 {t["번"]}번 가운데 {t["전"]["맞음"]}번, 붙인 뒤 {t["뒤"]["맞음"]}번 맞음(답안지: {t["맞는 판단"]})')
    done = [g for g in got.values() if g]
    A.say(f'모두 {round(time.perf_counter() - begin)}초 걸렸습니다.')
    team.open_page('붙이기 전과 붙인 뒤', night_page.measured(A.ROOT / 'output/measure.html', table, done, got), args)
    return 0 if len(done) == len(jobs) else 1
