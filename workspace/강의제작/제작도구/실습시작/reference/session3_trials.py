"""통합 3회차 VS Code 랩 둘(05 조치 기준 만들기 · 06 판단 기능 만들기)의 강사 참조 시험 — 코딩랩 길 5 표 ①. AI 호출 없음.

언제: 랩 판(생성기 · 강사 표 · 제공 코드)이 바뀔 때마다 한 번.
사용: <py> reference/session3_trials.py <출력 폴더>   (출력 폴더는 지우고 새로 만든다 — 작업 폴더 안에 둔다)

하는 일(모든 랩 명령은 학생 조건 — UTF-8 모드 꺼짐 · cp949 파이프, 코딩랩 「함정」):
- 지금 생성기로 두 랩을 새로 짓는다.
- 05: 빈 표 → 강사 표(session3_answers — 이론의 꼴: 한 칸에 쉼표로 적은 「또는」 · 「-」 상관없음 · 조치 입력)가 알림 없이 읽히는가
  → 결정표가 입력 데이터마다 한 칸인가(table_of), 읽지 못한 조건이 그 표에 적힌 글 그대로 보이는가(decision_table — 그것을 숨기는 화면 코드를 넣으면 잡히는지까지)
  → Unique도 받는가 → 일부러 틀린 줄 다섯이 다섯 다 파일:줄과 함께 알려지는가 → 한글이 ?로 깨진 표는 그 까닭과 함께 멈추는가.
- 06: 빈 판단 기능 알림 → 판단 기능 판마다(강사 판 JUDGE · 다른 맞는 판 ALT_JUDGE) 맞는 답 여섯이 맞는 판정과 같은가,
  05 표를 다른 맞는 꼴(결정 차례 바꿈 · 제외 규칙을 두 줄로 나눔 · Unique)로 바꿔도 같은가 → 적은 꼴이 다른 표 → 결정마다 따로 낸 판단 기능
  → 자기 프로젝트로 가져갈 수 있나(코딩랩 길 5 표 ①): 결정표 한 줄(감점 24시간 → 20시간)을 바꾸면 딱 24시간 상황만 답이 바뀌는가 ·
    처음 보는 경보 상황(다른 설비 · 현장 제어)에 고치지 않고 도는가
  → 경보 상황(인터록 규칙 전: 팬 최대 감점) → 맞는 답 7 · 8(인터록에 닿음 · 예상 유온 모름)을 먼저 더하면 그 둘만 어긋나는가
  → 인터록 규칙 뒤 여덟이 모두 같고(세 판 — Codex가 만든 꼴 CODEX_JUDGE는 판정할 수 없음에도 맞은 규칙을 낸다), 결과 화면의 8번 줄에 모른 값의 까닭이 보이며
    허용 줄에는 까닭이 붙지 않는가, 경보 상황에서 팬 최대가 제외되는가 → 후보 고르기(이름을 담은 칸 · 원인이 다른 근본 조치 · 후보 없음)
  → 견줄 성과 표로 원 순위와 계산(빈 표에 --set, 「1,667원」, 얻는 성과 · 같은 성과 · 겹치는 성과) → 환산값을 바꿔 1순위가 뒤집히는 지점.
- 내 자료(own_data): 설정 표에 없는 자기 조치 · 모자란 자기 경보 자료(--alarm)를 넣으면 파이썬 오류가 아니라 무엇이 어느 파일에 없는지로 멈추고, 채우면 도는가.
- 자가시험: 일부러 틀린 판단 기능 셋(맞는 규칙이 없으면 허용 · Priority를 무시하고 허용이 이김 · 감점 규칙을 코드에 박음)을 넣으면 맞는 답 대조나 표 한 줄 바꿈이 어긋남을 잡는가.
  못 잡으면 이 시험은 판단 기능을 재지 못하는 것이다.
- 가이드(새 틀): 05 · 06 가이드 명령 창의 결과가 강사 표를 단계 차례대로 넣어 돌린 실제 출력과 같은가(guide05 · guide06 — 「…」는 줄인 자리).
- 공통 단계(위 05 · 06 · 05 가이드)는 통합반 판 폴더로 돈다 — 실전반 판에서 실전반 몫을 뺀 것(build_session3_projects.make, project_layout.to_integrated).
  06 가이드는 실전반에만 내는 가이드 11절(2호기)까지 같은 폴더에서 이어 보므로 실전반 판으로 돈다.
- 실전반(코딩랩 「실전반 덧붙임」): 반마다 실습 ZIP이고 실전반 ZIP에서 실전반 몫(extra/ · 규칙 파일의 extra 줄 · 가이드 폴더 표의 extra 줄)을 빼면 통합반 ZIP과 같은가
  (project_layout.same_zip), 통합반 판에 실전반 몫이 남지 않았는가(integrated_errors), 추가 단계의 자료(05 운전팀 다음 요청 · 06 2호기 자료)는 실전반 판의 랩 맨 위 extra/에만
  있으며(data/ · app/ 밖) 실전반에만 내는 가이드 절이 실습 가이드 다음 번호인가
  → 05 팬 구동 불량의 SOP 둘(강사 판 · 구성 요소를 쿨러 팬으로 적은 판)이 알림 없이 읽히고, 그 표 넷을 06에 넣으면 결정표를 고치지 않아도 맞는 답 여덟이 같은가
  → 06 1호기 숫자 환산값으로 2호기를 돌리면 1호기 값으로 계산되고, 업무 값의 계산식으로 바꾸면 1호기 · 2호기가 각자의 값으로 계산되는가(계산식을 잘못 적은 꼴은 그 까닭과 자리를 알림).
결과: <출력 폴더>/log.txt(명령과 출력 전부)와 단계마다 결과 화면 html. 기대와 다르면 AssertionError로 멈춘다.
"""
from pathlib import Path
import csv
import html
import io
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_session3 as D  # noqa: E402
import session3_answers as A  # noqa: E402
import session3_criteria_lab as C  # noqa: E402
import session3_criteria_practical as P  # noqa: E402
import session3_judge_lab as J  # noqa: E402
import session3_judge_answer as REF  # noqa: E402
from project_layout import EXTRA_FOLDER, integrated_errors, same_zip, to_integrated  # noqa: E402
from lab_package import pack  # noqa: E402
import build_session3_projects as B3  # noqa: E402 — 반 판 짓기(make)와 extra/에만 둘 자료의 표식(EXTRA_MARKS)
import lab_guide  # noqa: E402

NEXT = f'{EXTRA_FOLDER}/{D.NEXT_FOLDER}'      # 06 추가 단계의 2호기 경보 자리 — 랩 맨 위 extra/next_alarm

# 학생 조건 — reference/session2_project_trials.py의 STUDENT와 같은 값(한국어 Windows에서 Codex가 명령을 대신 돌릴 때).
STUDENT = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp949', 'PYTHONWARNDEFAULTENCODING': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
LOG = []

BROKEN_NO_MATCH_ALLOWS = REF.JUDGE.replace(
    "if d['policy'] != 'Collect' and not matched:", "if False:")
PER_DECISION = REF.JUDGE + '''

_one = judge


def judge(sop, facts, decisions, rules):
    return {d['결정']: _one(sop, facts, [d], [r for r in rules if r['결정'] == d['결정']]) for d in decisions}
'''
HARDCODED = REF.JUDGE + '''

_table = judge


def judge(sop, facts, decisions, rules):
    """감점 규칙을 표에서 읽지 않고 코드에 박은 판 — 맞는 답 시험은 지나가지만 표 한 줄 바꿈에 따라 바뀌지 않는다."""
    out = _table(sop, facts, decisions, [r for r in rules if r['결정'] != '불리한 점은 없나'])
    fan_max = str(facts.get('조치', '')).startswith(('SOP-COOL-11', 'SOP-COOL-12'))
    if out['판정'] == '허용' and fan_max and facts.get('팬100_연속_시간', 0) > 24:
        out = dict(out, 판정='감점', 감점액=200000.0)
    return out
'''
BROKEN_ALLOW_WINS = REF.JUDGE.replace(
    "matched = sorted(matched, key=lambda r: RANK[r['판정']])[:1]",
    "matched = sorted(matched, key=lambda r: r['판정'] != '허용')[:1]")

STRING_WON = REF.JUDGE + '''

_ok = judge


def judge(sop, facts, decisions, rules):
    """감점액을 「200,000원」 글로 내는 판 — 예전 제공 코드는 이것을 조용히 0원으로 읽어 순위를 바꿨다."""
    out = _ok(sop, facts, decisions, rules)
    return dict(out, 감점액=f"{out['감점액']:,.0f}원") if out['판정'] == '감점' else out
'''
WORDY_VERDICT = REF.JUDGE + '''

_ok = judge


def judge(sop, facts, decisions, rules):
    """판정에 덧말을 붙여 내는 판 — 예전 결과 화면은 꼬리표를 앞글자로 골라 감점으로 보이면서 순위에서는 소리 없이 뺐다."""
    out = _ok(sop, facts, decisions, rules)
    return dict(out, 판정='감점(팬 수명)') if out['판정'] == '감점' else out
'''
DOUBLE_WON = REF.JUDGE + '''

_ok = judge


def judge(sop, facts, decisions, rules):
    """감점액을 두 번 더하는 판 — 판정 글자만 견주던 채점은 이것을 통과시켰다."""
    out = _ok(sop, facts, decisions, rules)
    return dict(out, 감점액=out['감점액'] * 2)
'''


def run(folder, *args, out, label, code=0):
    """랩 명령 하나를 학생 조건으로 돌리고 결과 화면을 남긴다. 출력이 UTF-8이 아니거나 글자표 문제가 보이면 멈춘다."""
    p = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=folder, capture_output=True, env=os.environ | STUDENT)
    text = (p.stdout + p.stderr).decode('utf-8')        # UTF-8이 아니면 여기서 멈춘다
    for mark in ('UnicodeEncodeError', 'UnicodeDecodeError', 'EncodingWarning', '�'):
        assert mark not in text, (label, f'학생 조건에서 글자표 문제({mark})', text[-1500:])
    LOG.append(f'\n===== {label} — python run.py {" ".join(args)} (exit {p.returncode}) =====\n{text}')
    assert p.returncode == code, (label, f'끝 코드 {p.returncode} — 기대 {code}', text[-1500:])
    shutil.copy(folder / 'output/result.html', out / f'{label}.html')
    return text


def put(path, text):
    path.write_text(text, encoding='utf-8', newline='')


def csv_rows(rows):
    buf = io.StringIO()
    csv.writer(buf, lineterminator='\n').writerows(rows)
    return buf.getvalue()


def records(text, first):
    """터미널 표 하나 → [{칸 이름: 글}] — 표는 한 줄에 들면 칸을 맞춘 꼴(머리 줄이 first로 시작), 넘으면 줄마다 「▸ first: 글」 아래 「칸 이름: 글」을 세로로 쓴 꼴이다(render.table_lines).
    여러 줄인 칸(맞은 규칙 — 규칙마다 한 줄, 근거 문장은 그 아래 들여 쓴 줄)은 줄을 「 / 」로 잇는다."""
    lines = text.splitlines()
    at = next((i for i, line in enumerate(lines) if re.match(rf'\s+{first}\s*\|', line)), None)
    if at is not None:      # 칸을 맞춘 꼴
        head = [c.strip() for c in lines[at].split('|')]
        out = []
        for line in lines[at + 1:]:
            if not line.strip() or '|' not in line:
                break
            out.append(dict(zip(head, [c.strip() for c in line.split('|')])))
        return out
    out, key = [], None
    for line in lines:
        m = re.match(rf'\s+▸ {first}: (.*)$', line)
        if m:
            out.append({first: m[1].strip()})
            key = None
            continue
        if not out:
            continue
        m = re.match(r'      (\S[^:]*):\s?(.*)$', line)
        if m and not line.startswith('        '):
            key = m[1].strip()
            out[-1][key] = m[2].strip()
        elif line.startswith('        ') and key:
            out[-1][key] = (out[-1][key] + ' / ' if out[-1][key] else '') + line.strip()
        elif not line.startswith('  '):
            key = None
            if line.strip():
                break
    return out


def verdicts(text):
    """python run.py test 출력 → {차례 번호: (답안지의 판정, 판단 기능의 답, 맞은 규칙 칸 — 맞은 규칙이 없으면 까닭)}.
    표는 expected_cases.csv의 차례대로 나온다. 답안지의 판정은 「답안지와」 칸(✓ 같음 · ✗ 답안지는 …)에서 읽는다(감점이면 감점액까지 — 「감점 200,000원」)."""
    rows = records(text, '상황')
    assert rows and '답안지와' in rows[0], ('시험 표가 없음', text[-800:])
    out = {}
    for r in rows:
        got, mark = r['판정'], r['답안지와']
        assert mark.startswith('✓') or '답안지는' in mark, ('답안지와 칸을 읽지 못함', r)
        out[str(len(out) + 1)] = (got if mark.startswith('✓') else mark.split('답안지는', 1)[1].strip(), got, r.get('맞은 규칙', ''))
    return out


def judged(text):
    """python run.py 출력의 「후보마다 판정」 → {SOP: (판정, 맞은 규칙 칸)}. 뒤의 「계산 내역」 표는 읽지 않는다."""
    part = text.split('[남은 후보')[0]
    return {r['조치'].split()[0]: (r['판정'], r['맞은 규칙 — 근거 문장']) for r in records(part, '조치')}


def ranking(text):
    """「잃는 돈이 적은 차례」 → [(SOP, 원)]."""
    return [(m[1], int(m[2].replace(',', ''))) for m in re.finditer(r'^\s+(SOP-COOL-\d+)[^:\n]*: ([\d,]+)원', text, re.M)]


def same_as_expected(text, label, n=6):
    got = verdicts(text)
    assert len(got) == n, (label, f'맞는 답이 {n}줄이 아님', got)
    wrong = {k: v for k, v in got.items() if v[0] != v[1]}
    assert not wrong, (label, '맞는 판정과 다른 줄', wrong)


def unique(decisions):
    """결정 「지금 해도 되나」의 Hit Policy만 Unique로 바꾼 decisions.csv 글."""
    out = decisions.replace('지금 해도 되나,이 조치를 지금 해도 되는가?,운전_모드|조치_종류,Priority(제외 먼저)',
                            '지금 해도 되나,이 조치를 지금 해도 되는가?,운전_모드|조치_종류,Unique')
    assert out != decisions, 'Unique로 바꿀 자리를 찾지 못함'
    return out


def guide05(out):
    """새 틀 05 가이드의 명령 창 결과(session3_criteria_lab.EMPTY · SHOWN)가 실제 출력인가 — 강사 표를 가이드 단계 차례대로 넣고 돌려 첫 줄을 견준다
    (빈 폴더 첫 실행은 출력 전체). 표 읽기 · 화면 글이 바뀌어 가이드에 옛 출력이 남으면 여기서 멈춘다."""
    f = out / 'guide05' / C.FOLDER
    B3.make(C, f, '통합반')
    feat = f / 'app/features'
    head = {n: (feat / n).read_text(encoding='utf-8') for n in A.COLUMNS}
    first = run(f, out=out, label='05_가이드_01')
    assert '\n'.join(first.splitlines()).strip() == C.EMPTY.strip(), ('가이드 01 명령 창', first)      # 학생 PC 출력은 줄 끝이 \r\n
    stages = {2: (A.CASES[:5], [], [], []), 3: (A.CASES[:5], ['SOP-COOL-11'], [], []), 5: (A.CASES[:5], list(A.SOPS), [], []),
              7: (A.CASES[:5], list(A.SOPS), A.DECISIONS[:1], A.RULES[:3]), 9: (A.CASES, list(A.SOPS), A.DECISIONS, A.RULES)}
    for n, (cases, sops, decisions, rules) in stages.items():
        put(feat / 'expected_cases.csv', head['expected_cases.csv'] + csv_rows(cases))
        put(feat / 'sop_table.csv', head['sop_table.csv'] + csv_rows([(s, *r) for s in sops for r in A.SOPS[s]]))
        put(feat / 'decisions.csv', head['decisions.csv'] + csv_rows(decisions))
        put(feat / 'rules.csv', head['rules.csv'] + csv_rows(rules))
        text = run(f, out=out, label=f'05_가이드_{n:02d}')
        assert text.splitlines()[0] == C.SHOWN[n], (f'가이드 {n:02d} 명령 창', C.SHOWN[n], text.splitlines()[0])
    P.check()
    for name, text in P.tables().items():
        put(feat / name, head[name].splitlines()[0] + '\n' + text)
    text = run(f, out=out, label='05_가이드_10')
    assert text.splitlines()[0] == C.SHOWN[10], ('가이드 10 · 11 명령 창', C.SHOWN[10], text.splitlines()[0])
    LOG.append('\n가이드 05: 명령 창의 결과(빈 폴더 · 02 · 03 · 05 · 07 · 09 · 10)가 실제 출력과 같음\n')


def shown_in(shown, text, label):
    """가이드 명령 창의 결과(「…」는 줄인 자리)가 실제 출력에 그 차례로 있는가 — 「…」 밖의 줄을 실제 출력 줄에서 차례대로 찾는다."""
    lines, i = text.splitlines(), 0
    for want in (l for l in shown.split('\n') if l != '…'):
        while i < len(lines) and lines[i] != want:
            i += 1
        assert i < len(lines), (label, '가이드 명령 창의 줄이 실제 출력에 없거나 차례가 다름', want)
        i += 1


def guide06(out):
    """새 틀 06 가이드의 명령 창 결과(session3_judge_lab.SHOWN)가 실제 출력인가 — 강사 표 · 강사 판단 기능을 가이드 단계 차례대로 넣고 돌린다(guide05와 같은 뜻)."""
    f = out / 'guide06' / J.FOLDER
    B3.make(J, f, '실전반')      # 실전반에만 내는 가이드 11절(2호기 — extra/next_alarm)까지 같은 폴더에서 이어 본다
    feat = f / 'app/features'
    base = {n: (feat / n).read_text(encoding='utf-8') for n in ('rules.csv', 'decisions.csv', 'expected_cases.csv', 'compare_measures.csv')}
    S = J.SHOWN
    shown_in(S['01'], run(f, out=out, label='06_가이드_01', code=1), '06 가이드 01')
    put(feat / 'judge.py', REF.JUDGE)
    shown_in(S['03'], run(f, 'test', out=out, label='06_가이드_03'), '06 가이드 03')
    put(feat / 'rules.csv', base['rules.csv'].replace('팬100_연속_시간 > 24', '팬100_연속_시간 > 20'))
    shown_in(S['04a'], run(f, 'test', out=out, label='06_가이드_04a'), '06 가이드 04 바꿈')
    put(feat / 'rules.csv', base['rules.csv'])
    shown_in(S['04b'], run(f, 'test', out=out, label='06_가이드_04b'), '06 가이드 04 되돌림')
    shown_in(S['05'], run(f, out=out, label='06_가이드_05'), '06 가이드 05')
    head = base['expected_cases.csv'].splitlines()[0]
    put(feat / 'expected_cases.csv', head + '\n' + ','.join(A.COLUMNS['expected_cases.csv'] + ['예상_유온']) + '\n'
        + csv_rows([c + (REF.FAR,) for c in A.CASES] + [REF.INTERLOCK_CASE, REF.UNKNOWN_CASE]))
    shown_in(S['06'], run(f, 'test', out=out, label='06_가이드_06'), '06 가이드 06')
    put(feat / 'rules.csv', base['rules.csv'] + csv_rows([REF.INTERLOCK_RULE]))
    put(feat / 'decisions.csv', base['decisions.csv'].replace('운전_모드|조치_종류', '운전_모드|조치_종류|예상_유온'))
    shown_in(S['07a'], run(f, 'test', out=out, label='06_가이드_07a'), '06 가이드 07 채점')
    shown_in(S['07b'], run(f, out=out, label='06_가이드_07b'), '06 가이드 07 경보')
    put(feat / 'compare_measures.csv', base['compare_measures.csv'] + csv_rows(REF.MEASURES))
    shown_in(S['08'], run(f, out=out, label='06_가이드_08'), '06 가이드 08')
    shown_in(S['10a'], run(f, '--set', '못_만든_개수=500', out=out, label='06_가이드_10a'), '06 가이드 10 낮춤')
    shown_in(S['10b'], run(f, '--set', '못_만든_개수=3000', out=out, label='06_가이드_10b'), '06 가이드 10 높임')
    shown_in(S['10c'], run(f, out=out, label='06_가이드_10c'), '06 가이드 10 돌아옴')
    put(feat / 'compare_measures.csv', base['compare_measures.csv'] + csv_rows(REF.NEXT_MEASURES))
    shown_in(S['11a'], run(f, out=out, label='06_가이드_11a'), '06 가이드 11 1호기')
    shown_in(S['11b'], run(f, '--alarm', NEXT, out=out, label='06_가이드_11b'), '06 가이드 11 2호기')
    LOG.append('\n가이드 06: 명령 창의 결과(01 · 03 · 04 · 05 · 06 · 07 · 08 · 10 · 11)가 실제 출력에 그 차례로 있음\n')


def table_of(folder, title):
    """05 결과 화면에서 제목이 title로 시작하는 결정표 → (칸 이름, [[칸 글 …] …]). 칸 글은 꼬리표를 걷고 줄(div · 아래 줄)은 「 / 」로 잇는다."""
    page = (folder / 'output/result.html').read_text(encoding='utf-8')
    card = next(c for c in page.split('<div class="card">')[1:] if re.sub(r'<[^>]+>', '', c.split('</h3>')[0]).startswith(title))
    text = lambda cell: html.unescape(re.sub(r'\s*/\s*$|^\s*/\s*', '', re.sub(r'(?: / )+', ' / ', re.sub(r'<[^>]+>', '', re.sub(r'<div class="rule">|<span class="sub-line">', ' / ', cell))))).strip()
    rows = [[text(c) for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', tr, re.S)] for tr in re.findall(r'<tr>(.*?)</tr>', card.split('</table>')[0], re.S)]
    return rows[0], rows[1:]


def decision_screen(f, out):
    """05 결정표 화면 — 이론 29장처럼 입력 데이터마다 한 칸이고, 읽지 못한 조건은 그 표에 적힌 글 그대로 보인다. f는 강사 표가 든 05 랩 폴더(끝나면 그대로 돌려놓는다)."""
    run(f, out=out, label='05_5_결정표화면')
    head, rows = table_of(f, '지금 해도 되나')
    assert head == ['규칙', '운전 모드', '조치 종류', '판정', '근거 문장'], ('결정표 칸', head)
    assert [r[1:4] for r in rows] == [['원격 자동', '원격 조치', '허용'], ['원격 수동, 현장 제어', '원격 조치', '제외'], ['-', '정비 요청', '허용']], ('결정표 줄', rows)
    head, rows = table_of(f, '불리한 점은 없나')
    assert head == ['규칙', '조치', '팬 100 % 연속(h)', '판정', '감점액(원)', '근거 문장'], ('감점 결정표 칸', head)
    assert rows[0][1:5] == ['SOP-COOL-11 / 팬 최대 운전 / SOP-COOL-12 / 팬 최대 운전과 부하 80 %', '> 24', '감점', '200,000'], ('감점 결정표 줄', rows)

    path, screen = f / 'app/features/rules.csv', f / 'app/utils/actions.py'
    rules, code = path.read_text(encoding='utf-8'), screen.read_text(encoding='utf-8')
    # 읽지 못하는 조건 꼴마다 — (규칙 번호, 조건 글, 그 표에 그대로 보여야 하는 글)
    broken = [('11', '운전모드 = 원격 자동; 조치_종류 = 원격 조치', '운전모드 = 원격 자동'), ('12', '운전_모드 = 원격', '운전_모드 = 원격'),
              ('13', '운전_모드 = 원격 자동; 팬100_연속_시간 > 하루', '팬100_연속_시간 > 하루'), ('14', '원격 자동일 때', '원격 자동일 때'), ('15', '', '(비어 있음)')]

    def hidden():
        """읽지 못한 조건 가운데 표에 보이지 않거나, 그 줄에 상관없음(-)이 찍혀 넓게 읽히는 것."""
        head, rows = table_of(f, '지금 해도 되나')
        by = {r[0]: r for r in rows}
        return [no for no, _, raw in broken if raw not in by[no][1:-2] or '-' in by[no]]
    put(path, rules + csv_rows([('지금 해도 되나', no, text, '허용', '', '') for no, text, _ in broken]))
    shown = run(f, out=out, label='05_5_읽지못한조건', code=1)
    assert table_of(f, '지금 해도 되나')[0] == ['규칙', '운전 모드', '조치 종류', '읽지 못한 조건', '판정', '근거 문장'], ('읽지 못한 조건 칸', table_of(f, '지금 해도 되나')[0])
    assert not hidden(), ('읽지 못한 조건이 결정표에서 숨음', hidden(), table_of(f, '지금 해도 되나'))
    part = shown[shown.index('[결정과 결정표]'):shown.index('[SOP 카드]')]
    assert all(raw in part for *_, raw in broken), ('읽지 못한 조건이 터미널 결정표에서 숨음', part)
    # 자가시험 — 읽지 못한 조건을 버리는 화면 코드를 넣으면 이 검사가 잡아야 한다
    blind = code.replace('            unread.append(part)\n', '')
    assert blind != code, '자가시험의 바꿀 자리를 찾지 못함'
    put(screen, blind)
    run(f, out=out, label='05_5_자가시험_조건을숨기는화면', code=1)
    assert hidden(), '자가시험 실패 — 읽지 못한 조건을 버리는 화면을 잡지 못함'
    LOG.append(f'자가시험 결정표: 읽지 못한 조건을 버리는 화면 — 규칙 {hidden()}에서 잡힘\n')
    put(screen, code)
    # 읽히지만 꼴이 다른 조건 — 범위 · 다른 연산자 글자 · 아님 · 입력 데이터에 적지 않은 입력(칸이 더 생긴다)
    put(path, rules + csv_rows([('불리한 점은 없나', '2', '팬100_연속_시간 ≥ 20시간; 팬100_연속_시간 <= 24', '감점', '1', ''), ('불리한 점은 없나', '3', '운전_모드 != 원격 자동; 조치 = -', '감점', '1', '')]))
    run(f, out=out, label='05_5_범위와아님', code=1)
    head, rows = table_of(f, '불리한 점은 없나')
    assert head[1:4] == ['조치', '팬 100 % 연속(h)', '운전 모드'] and [r[1:4] for r in rows[1:]] == [['-', '>= 20 그리고 <= 24', '-'], ['-', '-', '!= 원격 자동']], ('범위 · 아님', head, rows)
    put(path, rules)


def lab05(out):
    f = out / 'action-criteria-lab'
    B3.make(C, f, '통합반')
    run(f, out=out, label='05_1_빈표')
    for name, text in A.tables().items():
        head = (f / 'app/features' / name).read_text(encoding='utf-8').splitlines()[0]
        put(f / 'app/features' / name, head + '\n' + text)
    shown = run(f, out=out, label='05_2_강사표')
    # 강사 표는 이론의 꼴(한 칸에 쉼표로 여럿 · 「-」 · 조치 입력)이고 머리 줄대로 적었다 — 넣을 수 없는 줄도, 늘 뜨는 알아 둘 것도 없어야 한다
    assert '넣을 수 없는 줄' not in shown and '알아 둘 것' not in shown and shown.count('SOP-COOL-1') >= 5, ('05_2', shown[:800])
    assert shown.index('[결정과 결정표]') < shown.index('[SOP 카드]') and '조치 종류(SOP에서)' in shown, ('05_2 차례 · 조치 종류 칸', shown[:1500])
    decision_screen(f, out)
    assert '적지 않은 항목' not in shown, ('05_2 강사 표는 항목을 다 적었다 — 완화 조치에는 없애는 원인을 묻지 않는다', shown[-2500:])
    # 한 SOP의 항목 줄을 아예 빼면(가이드 부탁 v18에서 Codex가 SOP-COOL-15의 작업 전제 조건을 이렇게 뺐다) 카드에 적지 않은 항목으로 보인다 — 막지는 않는다
    full = (f / 'app/features/sop_table.csv').read_text(encoding='utf-8')
    dropped = chr(10).join(l for l in full.splitlines() if not l.startswith('SOP-COOL-15,작업_전제_조건,')) + chr(10)
    assert dropped != full, '빼 볼 SOP-COOL-15 작업 전제 조건 줄이 강사 표에 없음'
    put(f / 'app/features/sop_table.csv', dropped)
    gap = run(f, out=out, label='05_2_빠진항목')
    card15 = gap[gap.index('- SOP-COOL-15'):]
    assert '! 적지 않은 항목: 작업 전제 조건' in card15 and gap.count('적지 않은 항목') == 1 and '넣을 수 없는 줄' not in gap, ('05_2 빠진 항목', gap[-2000:])
    put(f / 'app/features/sop_table.csv', full)
    # 칸 사이에 쉼표가 하나 더 든 답안지 줄(v20 05 시험에서 Codex가 넷째 줄을 「,,,허용,,」으로 적었다) — 글 속 쉼표로 짐작하지 않고 칸이 많다고 알린다
    cases = (f / 'app/features/expected_cases.csv').read_text(encoding='utf-8')
    fourth = next(l for l in cases.splitlines() if l.startswith('4,'))
    cells = next(csv.reader([fourth]))
    shifted = ','.join(cells[:5]) + ',,' + ','.join(f'"{c}"' if ',' in c else c for c in cells[5:])
    put(f / 'app/features/expected_cases.csv', cases.replace(fourth, shifted))
    stray = run(f, out=out, label='05_2_쉼표하나더', code=1)
    assert '칸이 칸 이름 줄보다 1개 많습니다' in stray and '따옴표 없이 쉼표가 있어 한 칸으로' not in stray and '넣을 수 없는 줄' in stray, ('05_2 쉼표 하나 더', stray[:1500])
    # 칸을 새로 더하고 칸 이름 줄에는 적지 않은 답안지(v22 06 실전반 시험에서 Codex가 예상_유온 값 50을 줄 끝에만 붙였다) — 띄어 쓰지 않은 값이 넘친 줄이라
    # 근거 문장 속 쉼표로 짐작하지 않고 넣을 수 없는 줄로 알린다(예전 판은 50을 근거 문장에 이어 붙여 예상 유온을 모르는 것으로 읽었다)
    put(f / 'app/features/expected_cases.csv', ''.join(l + (',50' if l[:1].isdigit() else '') + '\n' for l in cases.splitlines()))
    added = run(f, out=out, label='05_2_칸이름없이더한칸', code=1)
    assert '칸이 칸 이름 줄보다 1개 많습니다' in added and '한 칸으로 이어' not in added and '넣을 수 없는 줄' in added, ('05_2 칸 이름 없이 더한 칸', added[:1500])
    put(f / 'app/features/expected_cases.csv', cases)
    decisions = (f / 'app/features/decisions.csv').read_text(encoding='utf-8')
    put(f / 'app/features/decisions.csv', unique(decisions))
    uniq = run(f, out=out, label='05_2_Unique')
    assert '넣을 수 없는 줄' not in uniq and 'Unique' in uniq, ('05_2 Unique', uniq[:800])
    put(f / 'app/features/decisions.csv', decisions)
    sop = (f / 'app/features/sop_table.csv').read_text(encoding='utf-8')
    # 금지 사항 같은 칸은 여러 줄이어도 된다(가이드 부탁 시험에서 Codex가 이렇게 적었다)
    put(f / 'app/features/sop_table.csv', sop + 'SOP-COOL-12,금지_사항,,REMOTE_AUTO가 아닌 모드에서는 쓰지 않는다,\n')
    many = run(f, out=out, label='05_2_금지사항여러줄')
    assert '넣을 수 없는 줄' not in many and many.count('금지 사항') >= 2, ('05_2 금지 사항 여러 줄', many[:1200])
    rules = (f / 'app/features/rules.csv').read_text(encoding='utf-8')
    cases = (f / 'app/features/expected_cases.csv').read_text(encoding='utf-8')
    # 따옴표 없이 쉼표가 든 조건 · 상황 칸(가이드 부탁 v4에서 Codex가 이렇게 적었다 — 이제 규칙 파일의 쉼표 줄이 막는다) — 짐작으로 잇지 않고 두 줄 다 그 자리를 알리고 멈춘다
    put(f / 'app/features/sop_table.csv', sop)
    put(f / 'app/features/rules.csv', rules.replace('불리한 점은 없나,1,"조치 = SOP-COOL-11, SOP-COOL-12; 팬100_연속_시간 > 24"', '불리한 점은 없나,1,조치 = SOP-COOL-11, SOP-COOL-12; 팬100_연속_시간 > 24'))
    put(f / 'app/features/expected_cases.csv', cases + '7,원격 자동, 팬 30시간째에 팬 최대 운전,원격 자동,SOP-COOL-11,30,감점,200000,이미 24시간을 넘겼다면 팬 최대 운전 조치는 팬 수명 손실로 20만 원을 감점해서 비교한다.\n')
    assert (f / 'app/features/rules.csv').read_text(encoding='utf-8') != rules, '쉼표 시험의 바꿀 자리를 찾지 못함'
    commas = run(f, out=out, label='05_2_따옴표없는쉼표', code=1)
    assert '넣을 수 없는 줄이 2곳' in commas and commas.count('큰따옴표로 감싸야 한 칸으로 읽힙니다') == 2, ('05_2 쉼표', commas[:2000])
    assert 'rules.csv:' in commas and 'expected_cases.csv:' in commas, ('05_2 쉼표 — 두 파일의 자리', commas[:2000])
    put(f / 'app/features/expected_cases.csv', cases)
    # 조치 번호에 이름을 함께 적은 조건(2026-12-17 녹화에서 Codex가 이렇게 적었다) — 머리 줄이 받는 꼴이라 알림 없이 읽는다
    named = rules.replace('조치 = SOP-COOL-11, SOP-COOL-12;', '조치 = SOP-COOL-11 팬 최대 운전, SOP-COOL-12 팬 최대 운전과 부하 80 %;')
    assert named != rules, '이름을 함께 적을 자리를 찾지 못함'
    put(f / 'app/features/rules.csv', named)
    both = run(f, out=out, label='05_2_번호와이름')
    assert '알아 둘 것' not in both and '넣을 수 없는 줄' not in both, ('05_2 번호와 이름', both[:1500])
    assert table_of(f, '불리한 점은 없나')[1][0][1:3] == ['SOP-COOL-11 / 팬 최대 운전 / SOP-COOL-12 / 팬 최대 운전과 부하 80 %', '> 24'], ('05_2 번호와 이름 — 결정표', table_of(f, '불리한 점은 없나'))
    # 줄 끝에 쉼표를 하나 더 찍은 줄(가이드 부탁 v15에서 Codex가 「매뉴얼에 없음 — …,,」로 적었다) — 빈 칸이라 그냥 빼고, 근거 문장에 쉼표가 들어가지도 알림이 뜨지도 않는다
    put(f / 'app/features/rules.csv', rules)
    put(f / 'app/features/sop_table.csv', sop + 'SOP-COOL-12,금지_사항,,매뉴얼에 없음 — 금지 사항이 적혀 있지 않아서,,\n')
    trail = run(f, out=out, label='05_2_줄끝쉼표')
    assert '넣을 수 없는 줄' not in trail and '이어 읽었습니다' not in trail and '알아 둘 것' not in trail, ('05_2 줄 끝 쉼표', trail[:1500])
    shown = (f / 'output/result.html').read_text(encoding='utf-8')
    assert '금지 사항이 적혀 있지 않아서</td><td class="src">—</td>' in shown, ('05_2 줄 끝 쉼표 — 근거 문장이 빈 칸(—)이 아님', shown[-3000:])
    put(f / 'app/features/sop_table.csv', sop + 'SOP-COOL-11,담당자,,운전원,\nSOP-COOL-12,조치_종류,,정비 요청,\n')
    put(f / 'app/features/rules.csv', rules + csv_rows([('지금 해도 되나', '9', '운전모드 = 원격 자동', '허용', '', ''),
                                                        ('지금 해도 되나', '10', '팬100_연속_시간 >> 24', '감점', '1', ''),
                                                        ('없는 결정', '1', '조치_종류 = 정비 요청', '허용', '', '')]))
    broken = run(f, out=out, label='05_3_틀린줄넷', code=1)
    for where in ('sop_table.csv:', 'rules.csv:'):
        assert where in broken, ('05_3', where, broken[:1200])
    assert broken.count(' — ') >= 5 and '넣을 수 없는 줄이 5곳' in broken and '조치_종류가' in broken, ('05_3 알림 다섯', broken[:1200])
    # PowerShell 파이프로 쓴 표 — 한글이 ?로 바뀐 파일은 그 까닭과 함께 멈춘다(가이드 부탁 시험에서 Codex가 이렇게 썼다)
    cases = (f / 'app/features/expected_cases.csv').read_text(encoding='utf-8')
    put(f / 'app/features/expected_cases.csv', cases.encode('ascii', 'replace').decode('ascii'))
    garbled = run(f, out=out, label='05_4_물음표로깨진표', code=1)
    assert 'expected_cases.csv:1 한글이 「?」로 바뀌어' in garbled and '파이프' in garbled, ('05_4', garbled[:800])


def lab06(out):
    f = out / 'judgement-lab'
    B3.make(J, f, '통합반')
    first = run(f, out=out, label='06_1_빈판정기능', code=1)
    assert '판단 기능을 아직 쓸 수 없어요' in first and '알아 둘 것' not in first, first[:800]
    features = f / 'app/features'
    base = {n: (features / n).read_text(encoding='utf-8') for n in ('decisions.csv', 'rules.csv', 'expected_cases.csv', 'sop_table.csv')}

    def reset():
        for n, t in base.items():
            put(features / n, t)

    # 판단 기능 판마다 · 05 표 꼴마다 맞는 답 여섯
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE)):
        put(features / 'judge.py', code)
        same_as_expected(run(f, 'test', out=out, label=f'06_2_맞는답_{name}'), name)
        head = base['decisions.csv'].splitlines()[0]
        put(features / 'decisions.csv', head + '\n' + ','.join(A.COLUMNS['decisions.csv']) + '\n' + csv_rows(REF.ALT_DECISIONS))
        lines = base['rules.csv'].splitlines(keepends=True)
        put(features / 'rules.csv', ''.join(l for l in lines if not l.startswith('지금 해도 되나,2,')) + csv_rows(REF.ALT_RULE2_SPLIT))
        same_as_expected(run(f, 'test', out=out, label=f'06_2_맞는답_{name}_다른05표'), f'{name} · 다른 05 표')
        reset()
        put(features / 'decisions.csv', unique(base['decisions.csv']))
        same_as_expected(run(f, 'test', out=out, label=f'06_2_맞는답_{name}_Unique'), f'{name} · Unique')
        reset()

    # 적은 꼴이 다른 표(학생 Codex가 머리 줄과 조금 다르게 적은 경우) — 뜻으로 읽고 「알아 둘 것」에 밝히며, 판정은 강사 표와 같아야 한다
    put(features / 'judge.py', REF.JUDGE)
    cases = base['expected_cases.csv']
    loose_cases = cases.replace('SOP-COOL-11 팬 최대 운전,0,', 'SOP-COOL-11,0 h,').replace(',30,감점,', ',30시간,감점,')
    loose_rules = base['rules.csv'].replace('운전_모드 = 원격 자동; 조치_종류 = 원격 조치', '운전_모드 == 원격 자동 그리고 조치_종류 = "원격 조치"').replace(
        '운전_모드 = 원격 수동, 현장 제어', '운전_모드 = 원격 수동 또는 현장 제어').replace(
        'SOP-COOL-11, SOP-COOL-12', '"SOP-COOL-11 팬 최대 운전" 또는 "SOP-COOL-12 팬 최대 운전과 부하 80 %"').replace('팬100_연속_시간 > 24', '팬100_연속_시간 > 24시간')
    assert loose_cases != cases and loose_rules.count('그리고') == 1 and loose_rules.count('또는') == 2 and '24시간' in loose_rules, '꼴 바꾸기가 자리를 찾지 못함'
    put(features / 'expected_cases.csv', loose_cases)
    put(features / 'rules.csv', loose_rules)
    loose = run(f, 'test', out=out, label='06_2_맞는답_꼴이다른표')
    same_as_expected(loose, '꼴이 다른 표')
    assert '알아 둘 것' in loose and '넣을 수 없는' not in loose and loose.count('읽었습니다') >= 6, ('알아 둘 것', loose[:1500])
    reset()

    # 맞는 답 번호가 겹친 표 — 판정은 그대로 하고, 겹친 번호와 먼저 쓴 자리를 「알아 둘 것」에 알린다
    put(features / 'judge.py', REF.JUDGE)
    twice = ''.join('1,' + l[2:] if l.startswith('2,') else l for l in cases.splitlines(keepends=True))
    assert twice != cases, '번호 겹치기가 자리를 찾지 못함'
    put(features / 'expected_cases.csv', twice)
    dup = run(f, 'test', out=out, label='06_2_맞는답_번호겹침')
    assert '번호 1이' in dup and 'expected_cases.csv:' in dup and '에도 있습니다' in dup and '넣을 수 없는' not in dup, ('번호 겹침', dup[:1500])
    reset()

    # 결정마다 따로 판정을 내는 판단 기능 — 꼴이 다르다고 빠진 칸과 받은 칸을 알리고 멈춘다(가이드 부탁 시험에서 Codex가 이렇게 만들었다)
    put(features / 'judge.py', PER_DECISION)
    split = run(f, 'test', out=out, label='06_결정마다따로낸판정', code=1)
    assert '빠진 칸: 판정 · 감점액' in split and '받은 칸: 지금 해도 되나 · 불리한 점은 없나' in split, ('결정마다 따로', split[:1200])

    # 자가시험 ① — 맞는 규칙이 없을 때 허용으로 두는 판단 기능은, 제외 규칙 하나를 지운 표에서 맞는 답 대조가 어긋나야 한다
    assert BROKEN_NO_MATCH_ALLOWS != REF.JUDGE, '자가시험 판이 강사 판과 같음 — 바꿀 자리를 찾지 못함'
    put(features / 'judge.py', BROKEN_NO_MATCH_ALLOWS)
    put(features / 'rules.csv', ''.join(l for l in base['rules.csv'].splitlines(keepends=True) if not l.startswith('지금 해도 되나,2,')))
    got = verdicts(run(f, 'test', out=out, label='06_자가시험_맞는규칙없으면허용'))
    wrong = {k: v for k, v in got.items() if v[0] != v[1]}
    assert wrong, ('자가시험 실패 — 틀린 판단 기능을 맞는 답 대조가 잡지 못함', got)
    LOG.append(f'자가시험 ① 맞는 규칙 없으면 허용: 어긋난 줄 {sorted(wrong)} — 잡힘\n')
    reset()

    # 자기 프로젝트로 가져갈 수 있나(코딩랩 길 5 표 ①) — 판단 기능 판마다
    # ⓐ 결정표 한 줄(감점 규칙의 24시간 → 20시간)을 바꾸면 딱 24시간 상황(6번)만 답이 감점으로 바뀌는가 — 규칙이 코드에 박혔으면 그대로다
    # ⓑ 처음 보는 경보 상황 한 장(다른 설비 · 현장 제어 · 팬 60 %)에 고치지 않고 그대로 도는가 — 원격 조치 셋은 제외, 정비 요청은 허용
    alarm_path = f / 'data/alarm_case.json'
    alarm = alarm_path.read_text(encoding='utf-8')
    unseen = (alarm.replace('"설비코드": "HYD-01"', '"설비코드": "HYD-03"').replace('"운전_모드": "원격 자동"', '"운전_모드": "현장 제어"')
              .replace('"팬100_연속_시간": 30', '"팬100_연속_시간": 0').replace('"팬_속도": 100', '"팬_속도": 60').replace('"펌프_부하": 90', '"펌프_부하": 80')
              .replace('"유온": 62.0', '"유온": 56.0'))
    assert unseen.count('HYD-03') == 1 and '"팬_속도": 60' in unseen and '"운전_모드": "현장 제어"' in unseen, '처음 보는 경보 상황을 만들 자리를 찾지 못함'
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE)):
        put(features / 'judge.py', code)
        put(features / 'rules.csv', base['rules.csv'].replace('팬100_연속_시간 > 24', '팬100_연속_시간 > 20'))
        assert features.joinpath('rules.csv').read_text(encoding='utf-8') != base['rules.csv'], '표 한 줄 바꾸기가 자리를 찾지 못함'
        changed = verdicts(run(f, 'test', out=out, label=f'06_표한줄바꿈_{name}'))
        moved = {k: v for k, v in changed.items() if v[0] != v[1]}
        assert set(moved) == {'6'} and moved['6'][1] == '감점 200,000원', (name, '표 한 줄을 바꿨는데 6번만 감점으로 바뀌지 않음', changed)
        reset()
        put(alarm_path, unseen)
        other = judged(run(f, out=out, label=f'06_처음보는경보_{name}'))
        put(alarm_path, alarm)
        assert [other.get(s, ('없음',))[0] for s in ('SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14')] == ['제외', '제외', '제외', '허용'], (name, '처음 보는 경보', other)
    LOG.append('가져갈 수 있나: 표 한 줄 바꿈 → 6번만 감점으로 바뀜 · 처음 보는 경보(HYD-03 현장 제어) → 원격 조치 셋 제외 · 정비 요청 허용 — 두 판 모두\n')
    # 자가시험 ③ — 감점 규칙을 코드에 박은 판단 기능은 맞는 답 여섯을 지나가도, 표 한 줄 바꿈에서 6번이 바뀌지 않아 잡혀야 한다
    put(features / 'judge.py', HARDCODED)
    same_as_expected(run(f, 'test', out=out, label='06_자가시험_코드에박음_맞는답'), '코드에 박은 판 — 맞는 답')
    put(features / 'rules.csv', base['rules.csv'].replace('팬100_연속_시간 > 24', '팬100_연속_시간 > 20'))
    stuck = verdicts(run(f, 'test', out=out, label='06_자가시험_코드에박음_표한줄바꿈'))
    assert {k for k, v in stuck.items() if v[0] != v[1]} != {'6'}, ('자가시험 실패 — 규칙을 코드에 박은 판단 기능을 표 한 줄 바꿈이 잡지 못함', stuck)
    LOG.append(f"자가시험 ③ 코드에 박음: 맞는 답은 지나가고, 표 한 줄 바꿈에서 6번이 {stuck['6'][1]} 그대로 — 잡힘\n")
    reset()
    put(features / 'judge.py', REF.JUDGE)

    audit06(f, out, features, base, reset)

    before = run(f, out=out, label='06_3_경보상황_인터록전')
    seen = judged(before)
    assert seen['SOP-COOL-11'][0].startswith('감점') and set(seen) == {'SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14'}, seen
    assert '알아 둘 것' not in before and '후보에서 뺀 SOP: SOP-COOL-15' in before, ('06_3 늘 뜨는 알림 · 뺀 SOP', before[:1500])

    # 맞는 답 7 · 8을 먼저 더한다 — 인터록 규칙 전에는 그 둘만 기대와 달라야 한다
    head = base['expected_cases.csv'].splitlines()[0]
    hot = (head + '\n' + ','.join(A.COLUMNS['expected_cases.csv'] + ['예상_유온']) + '\n'
           + csv_rows([c + (REF.FAR,) for c in A.CASES] + [REF.INTERLOCK_CASE, REF.UNKNOWN_CASE]))
    put(features / 'expected_cases.csv', hot)
    early = verdicts(run(f, 'test', out=out, label='06_4_맞는답78먼저'))
    assert len(early) == 8 and {k for k, v in early.items() if v[0] != v[1]} == {'7', '8'}, ('06_4 7 · 8만 어긋남', early)
    put(features / 'rules.csv', base['rules.csv'] + csv_rows([REF.INTERLOCK_RULE]))
    put(features / 'decisions.csv', base['decisions.csv'].replace('운전_모드|조치_종류', '운전_모드|조치_종류|예상_유온'))
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE), ('Codex판', REF.CODEX_JUDGE)):
        put(features / 'judge.py', code)
        eight = run(f, 'test', out=out, label=f'06_5_인터록뒤_맞는답_{name}')
        same_as_expected(eight, f'인터록 뒤 {name}', n=8)
        # 판정할 수 없음은 무엇을 몰랐는지가 답이다 — Codex판처럼 맞은 규칙(원격 자동 · 원격 조치 → 허용)을 함께 내도 결과 화면에 까닭이 보여야 한다.
        # 터미널 표는 긴 칸을 잘라 보이므로 결과 화면의 그 줄을 본다.
        page_rows = [tr for tr in (f / 'output/result.html').read_text(encoding='utf-8').split('<tr>')[2:]]
        assert len(page_rows) == 8, (name, '결과 화면의 시험 표가 여덟 줄이 아님', len(page_rows))
        assert '까닭: ' in page_rows[7] and '예상_유온' in page_rows[7], (name, '8번 까닭에 모른 값', page_rows[7][:600])
        assert '까닭' not in page_rows[0], (name, '허용 줄에 까닭이 붙음', page_rows[0][:600])
        after = judged(run(f, out=out, label=f'06_5_인터록뒤_{name}'))
        assert after['SOP-COOL-11'][0] == '제외' and '예상 유온 65 ℃ 이상 → 제외' in after['SOP-COOL-11'][1], (name, after)
        assert [after[s][0] for s in ('SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14')] == ['감점 200,000원', '허용', '허용'], (name, after)
    # 자가시험 ② — Priority를 무시하고 허용이 이기는 판단 기능은 맞는 답 여섯을 통과한다(여섯 상황에는 허용 규칙과 제외 규칙이 함께 맞는 일이 없다).
    # 허용 규칙 1과 인터록 규칙 4가 함께 맞는 맞는 답 7과 경보 상황의 팬 최대 운전에서 잡혀야 한다.
    assert BROKEN_ALLOW_WINS != REF.JUDGE, '자가시험 판이 강사 판과 같음 — 바꿀 자리를 찾지 못함'
    put(features / 'judge.py', BROKEN_ALLOW_WINS)
    seven = verdicts(run(f, 'test', out=out, label='06_자가시험_허용이이김_맞는답'))
    caught = judged(run(f, out=out, label='06_자가시험_허용이이김'))
    assert seven['7'][1] != '제외' and caught['SOP-COOL-11'][0] != '제외', ('자가시험 실패 — Priority를 무시한 판단 기능을 잡지 못함', seven['7'], caught)
    LOG.append(f"자가시험 ② 허용이 이김: 맞는 답 7이 {seven['7'][1]}, 팬 최대가 {caught['SOP-COOL-11'][0]} — 잡힘\n")
    put(features / 'judge.py', REF.JUDGE)

    # 후보 고르기 — 이름을 담은 칸은 같은 것으로 읽고 알리며, 원인이 다른 근본 조치는 까닭과 함께 빼고, 후보가 없으면 그 까닭으로 멈춘다
    sop = base['sop_table.csv']
    wordy = sop.replace('SOP-COOL-14,없애는_원인,,쿨러 핀 오염,', 'SOP-COOL-14,없애는_원인,,쿨러 핀 오염(먼지 · 유막으로 핀이 막힘),').replace(
        'SOP-COOL-14,적용_대상,,쿨러 냉각 성능 상실,', 'SOP-COOL-14,적용_대상,,쿨러 냉각 성능 상실(오일 쿨러에서 생기는 고장),')
    assert wordy.count('(') - sop.count('(') == 2, '후보 고르기 시험의 바꿀 자리를 찾지 못함'
    put(features / 'sop_table.csv', wordy)
    text = run(f, out=out, label='06_6_후보_이름을담은칸')
    assert set(judged(text)) == {'SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14'} and text.count('들어 있어 같은') == 2, ('이름을 담은 칸', text[:1500])
    put(features / 'sop_table.csv', sop.replace('SOP-COOL-14,없애는_원인,,쿨러 핀 오염,', 'SOP-COOL-14,없애는_원인,,핀 오염,'))
    text = run(f, out=out, label='06_6_후보_원인이다름')
    assert 'SOP-COOL-14' not in judged(text) and '「핀 오염」이 진단된 원인 「쿨러 핀 오염」과 다르다' in text, ('원인이 다른 근본 조치', text[:1500])
    put(features / 'sop_table.csv', sop.replace(',적용_대상,,쿨러 냉각 성능 상실,', ',적용_대상,,쿨러 성능 저하 경보,'))
    text = run(f, out=out, label='06_6_후보_없음', code=1)
    assert '후보가 없어요' in text and '고장 유형 「쿨러 냉각 성능 상실」' in text, ('후보 없음', text[:1200])
    put(features / 'sop_table.csv', sop)

    # 견줄 성과 — 빈 표에 --set을 주면 쓸 곳이 없다고 알린다
    empty = run(f, '--set', '못_만든_개수=500', out=out, label='06_7_빈표에set')
    assert '견줄 성과 표가 비어 있어 --set으로 준 값을 쓸 곳이 없습니다' in empty, empty[-800:]
    meas = (features / 'compare_measures.csv').read_text(encoding='utf-8')
    put(features / 'compare_measures.csv', meas + csv_rows(REF.MEASURES))
    money = run(f, out=out, label='06_7_원으로견줌')
    assert ranking(money) == [('SOP-COOL-12', 645089), ('SOP-COOL-13', 888511), ('SOP-COOL-14', 1500300)], ranking(money)
    assert '경보 해제에 실패할 수 있다' in money and '알아 둘 것' not in money
    # 환산값을 「1,667원」으로 적어도 같은 수로 읽고 알린다
    put(features / 'compare_measures.csv', meas + csv_rows([(m[0], m[1], m[2], '1,667원' if m[3] else '', m[4]) for m in REF.MEASURES]))
    wonly = run(f, out=out, label='06_7_환산값에원')
    assert ranking(wonly) == ranking(money) and '「1,667원」 → 1,667원으로 읽었습니다' in wonly, ('1,667원', wonly[-1500:])
    # 환산값과 까닭에 천 단위 쉼표를 따옴표 없이 적은 줄(v16 실전반 시험에서 Codex가 쓴 꼴) — 짐작으로 잇지 않고 그 자리를 알리고 견주지 않는다
    bare = f'{REF.MEASURES[0][0]},{REF.MEASURES[0][1]},{REF.MEASURES[0][2]},1,667원/개,못 만든 개수를 원으로 바꿔 견준다. 한 개에 약 1,667원이다.\n'
    put(features / 'compare_measures.csv', meas + bare + csv_rows(REF.MEASURES[1:]))
    split_money = run(f, out=out, label='06_7_환산값에따옴표없는쉼표', code=1)
    assert '견주지 않았어요' in split_money and 'compare_measures.csv:' in split_money and '큰따옴표로 감싸야' in split_money and not ranking(split_money), split_money[-1500:]
    # 큰따옴표로 감싸면 천 단위 쉼표와 단위가 있어도 같은 수로 읽는다
    put(features / 'compare_measures.csv', meas + csv_rows([(*REF.MEASURES[0][:3], '1,667원/개', '한 개에 약 1,667원이다.'), *REF.MEASURES[1:]]))
    assert ranking(run(f, out=out, label='06_7_환산값에따옴표')) == ranking(money), '따옴표로 감싼 환산값'
    # 얻는 성과(인터록 여유)에 환산값을 주면 잃는 돈에서 뺀다 · 같은 성과(정비 작업비)는 순위를 바꾸지 않는다 · 겹치는 성과(설비 복구 시간)는 설비를 세우는 후보만 더 깎는다
    put(features / 'compare_measures.csv', meas + csv_rows([REF.MEASURES[0], ('안전(인터록 여유)', '내부 프로세스', '인터록_여유', '1000', '시험')]))
    gain = run(f, out=out, label='06_7_얻는성과를원으로')
    assert ranking(gain) == [('SOP-COOL-12', 638589), ('SOP-COOL-13', 874211), ('SOP-COOL-14', 1460300)] and '얻는 것이라 뺌' in gain, ranking(gain)
    put(features / 'compare_measures.csv', meas + csv_rows([REF.MEASURES[0], ('정비 작업비', '재무', '정비_작업비', '1', '시험'),
                                                          ('설비 복구 시간', '내부 프로세스', '설비_복구_시간', '500000', '시험')]))
    more = run(f, out=out, label='06_7_같은성과겹치는성과')
    assert ranking(more) == [('SOP-COOL-12', 1045089), ('SOP-COOL-13', 1288511), ('SOP-COOL-14', 3400300)], ranking(more)
    put(features / 'compare_measures.csv', meas + csv_rows(REF.MEASURES))
    own_data(f, out, features, base, ranking(money))
    flips = {}
    for value in (500, 740, 760, 3000):
        flips[value] = ranking(run(f, '--set', f'못_만든_개수={value}', out=out, label=f'06_8_환산{value}'))[0][0]
    assert flips == {500: 'SOP-COOL-13', 740: 'SOP-COOL-13', 760: 'SOP-COOL-12', 3000: 'SOP-COOL-12'}, flips
    back = run(f, out=out, label='06_9_표값으로돌아옴')
    assert ranking(back) == ranking(money)
    # 나-5 — 견줄 성과 표: 같은 계산 두 줄, 0보다 작은 환산값은 셀 수 없는 줄이고 견주지 않고 멈춘다(빼고 견주면 순위가 틀린 채 선다)
    for label, rows, said in (('같은계산두줄', REF.MEASURES + [('생산 차질 다시', '재무', '못_만든_개수', '1667', '시험')], '같은 계산은 한 줄로'),
                              ('음수환산값', [REF.MEASURES[0], ('안전(인터록 여유)', '내부 프로세스', '인터록_여유', '-1000', '시험')], '0보다 작을 수 없습니다')):
        put(features / 'compare_measures.csv', meas + csv_rows(rows))
        text = run(f, out=out, label=f'06_점검_{label}', code=1)
        assert said in text and '견주지 않았어요' in text and not ranking(text), (label, text[-1200:])
    # 칸 사이에 쉼표가 하나 더 든 견줄 성과 줄 — 까닭 칸의 글 속 쉼표로 짐작하지 않고 셀 수 없는 줄로 알리고 견주지 않는다
    m = REF.MEASURES[0]
    put(features / 'compare_measures.csv', meas + f'{m[0]},{m[1]},{m[2]},,1667,시험\n' + csv_rows(REF.MEASURES[1:]))
    text = run(f, out=out, label='06_점검_쉼표하나더', code=1)
    assert '칸이 칸 이름 줄보다 1개 많습니다' in text and '견주지 않았어요' in text and not ranking(text), ('쉼표 하나 더', text[-1200:])
    put(features / 'compare_measures.csv', meas + csv_rows(REF.MEASURES))


def own_data(f, out, features, base, expected):
    """학생이 자기 조치나 자기 경보 자료를 넣었을 때 — 되는 것은 돌고, 모자란 것은 파이썬 오류가 아니라 무엇이 어느 파일에 없는지로 멈추는가.
    예전 판은 설정 표에 없는 조치와 모자란 경보 자료에서 KeyError · ValueError가 그대로 쏟아졌다(2026-12-17)."""
    def stops(label, said, *args):
        text = run(f, *args, out=out, label=f'06_내자료_{label}', code=1)
        assert all(s in text for s in said) and 'Traceback' not in text and not ranking(text), (label, text[-1500:])

    # 자기 조치 — 설정 표에 없는 완화 조치를 SOP에 더하면 판정 화면부터 채울 자리를 알린다. 예상 유온을 보는 규칙(인터록)이 있으면 판정할 수 없음이라 견주기에서 빠지고,
    # 그 규칙이 없으면 허용으로 남으니 견주지 않고 멈춘다. 설정 한 줄을 더하면 함께 견준다
    settings = f / 'data/action_settings.csv'
    given = settings.read_text(encoding='utf-8')
    put(features / 'sop_table.csv', base['sop_table.csv'] + csv_rows([
        ('SOP-COOL-16', '이름', '', '이동식 송풍기 임시 냉각', '시험'), ('SOP-COOL-16', '적용_대상', '', '쿨러 냉각 성능 상실', '시험'),
        ('SOP-COOL-16', '조치_종류', '', '정비 요청', '시험'), ('SOP-COOL-16', '완화_근본', '', '완화', '시험')]))
    said = 'SOP-COOL-16 이동식 송풍기 임시 냉각의 줄이 data/action_settings.csv에 없습니다'
    text = run(f, out=out, label='06_내자료_설정없는조치_인터록규칙있음')
    assert judged(text)['SOP-COOL-16'][0] == '판정할 수 없음' and said in text and ranking(text) == expected, text[-2500:]
    now = {n: (features / n).read_text(encoding='utf-8') for n in ('rules.csv', 'decisions.csv')}
    for n in now:
        put(features / n, base[n])
    stops('설정없는조치', ('견주지 않았어요', said))
    for n, t in now.items():
        put(features / n, t)
    put(settings, given + csv_rows([('SOP-COOL-16', '그대로', '80', '아니오', '시험')]))
    added = ranking(run(f, out=out, label='06_내자료_설정더한조치'))
    assert ('SOP-COOL-16', 445089) in added and [r for r in added if r[0] != 'SOP-COOL-16'] == expected, added
    put(settings, given)
    put(features / 'sop_table.csv', base['sop_table.csv'])

    # 자기 경보 — data/와 같은 꼴이면 그대로 돌고, 모자라면 그 자리를 댄다
    folder = f / 'data/my_alarm'
    folder.mkdir(exist_ok=True)
    alarm, money = ((f / 'data' / n).read_text(encoding='utf-8') for n in ('alarm_case.json', 'business_values.csv'))

    def give(case, values):
        put(folder / 'alarm_case.json', case)
        put(folder / 'business_values.csv', values)

    def without(text, mark):
        return ''.join(l for l in text.splitlines(keepends=True) if not l.strip().startswith(mark))
    give(alarm, money)
    assert ranking(run(f, '--alarm', 'data/my_alarm', out=out, label='06_내자료_같은꼴')) == expected, '같은 꼴의 경보 자료'
    for label, case, values, said in (
            ('센서없는설비', alarm.replace('"HYD-01"', '"HYD-05"'), money, ('sensors.csv', 'HYD-05')),
            ('주변온도빠짐', without(alarm, '"주변_온도": 25'), money, ('alarm_case.json', '주변_온도')),
            ('설정빠짐', without(alarm, '"펌프_부하": 90').replace('"팬_속도": 100,', '"팬_속도": 100'), money, ('alarm_case.json', '지금_설정의 펌프_부하')),
            ('JSON쉼표빠짐', alarm.replace('"운전_모드": "원격 자동",', '"운전_모드": "원격 자동"'), money, ('alarm_case.json:', 'JSON으로 읽지 못했습니다')),
            ('업무값빠짐', alarm, without(money, '핀_세척_정지_시간,'), ('business_values.csv', '핀_세척_정지_시간')),
            ('업무값빈칸', alarm, money.replace('시간당_생산량,300,', '시간당_생산량,,'), ('business_values.csv:', '시간당_생산량'))):
        assert (case, values) != (alarm, money), (label, '바꿀 자리를 찾지 못함')
        give(case, values)
        stops(label, said, '--alarm', 'data/my_alarm')
    shutil.rmtree(folder)
    LOG.append('내 자료: 설정 없는 조치와 모자란 경보 자료 여섯 — 모두 자리를 대고 멈춤, 채우면 돈다\n')


def audit06(f, out, features, base, reset):
    """땜방 점검(작업 판정/땜방점검)이 찾은 꼴 — 고친 제공 코드가 그 꼴을 짐작으로 넘기지 않고 잡는가. 바탕은 인터록 전 표(답안지 여섯)."""
    cases, rules, decisions = base['expected_cases.csv'], base['rules.csv'], base['decisions.csv']
    alarm_path = f / 'data/alarm_case.json'
    alarm = alarm_path.read_text(encoding='utf-8')
    field = alarm.replace('"운전_모드": "원격 자동"', '"운전_모드": "현장 제어"')
    assert field != alarm, '현장 제어 경보를 만들 자리를 찾지 못함'

    # 가-1 — 「맞는 규칙이 없을 때」는 결정 이름이 아니라 Hit Policy로 가른다. 이름만 바꾸면 답이 같고,
    # 이름을 바꾸고 제외 규칙 하나를 지운 표로 현장 제어 경보를 돌리면 원격 조치 셋은 누락이라 판정할 수 없음이어야 한다(허용이 되면 안 된다)
    renamed = {'decisions.csv': decisions.replace('지금 해도 되나', '실행 가능한가'), 'rules.csv': rules.replace('지금 해도 되나', '실행 가능한가')}
    assert renamed['rules.csv'].count('실행 가능한가') == 3, '결정 이름 바꾸기가 자리를 찾지 못함'
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE), ('Codex판', REF.CODEX_JUDGE)):
        put(features / 'judge.py', code)
        for n, t in renamed.items():
            put(features / n, t)
        same_as_expected(run(f, 'test', out=out, label=f'06_점검_결정이름바꿈_{name}'), f'결정 이름 바꿈 · {name}')
        put(features / 'rules.csv', ''.join(l for l in renamed['rules.csv'].splitlines(keepends=True) if not l.startswith('실행 가능한가,2,')))
        put(alarm_path, field)
        gap = judged(run(f, out=out, label=f'06_점검_결정이름바꿈_누락_{name}'))
        put(alarm_path, alarm)
        assert [gap[s][0] for s in ('SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14')] == ['판정할 수 없음'] * 3 + ['허용'], (name, '이름을 바꾼 표의 누락', gap)
        reset()
    LOG.append('점검 가-1: 결정 이름을 바꿔도 답이 같고, 누락은 이름과 상관없이 판정할 수 없음 — 세 판 모두\n')

    # 가-2 — 판단 기능이 낸 값의 꼴이 다르면 그 자리를 짚어 멈춘다(짐작으로 0원 · 순위에서 빠짐이 되지 않게)
    put(features / 'judge.py', STRING_WON)
    text = run(f, out=out, label='06_점검_감점액이글', code=1)
    assert '감점액이 수가 아닙니다' in text and "'200,000원'" in text and 'app/features/judge.py' in text, ('감점액이 글', text[-1200:])
    put(features / 'judge.py', WORDY_VERDICT)
    text = run(f, 'test', out=out, label='06_점검_판정에덧말', code=1)
    assert '판정이 「감점(팬 수명)」입니다' in text, ('판정에 덧말', text[-1200:])

    # 가-7 — 채점은 감점이면 감점액까지 견준다
    put(features / 'judge.py', DOUBLE_WON)
    doubled = verdicts(run(f, 'test', out=out, label='06_점검_감점액두배'))
    assert {k for k, v in doubled.items() if v[0] != v[1]} == {'5'} and doubled['5'] == ('감점 200,000원', '감점 400,000원', doubled['5'][2]), ('감점액 두 배', doubled)
    put(features / 'judge.py', REF.JUDGE)

    # 가-3 · 나-1 — 넣을 수 없는 줄이 있으면 판단 기능을 부르지 않는다(읽은 조각만으로 넓혀 판정하지 않는다)
    for label, bad in (('입력이름오타', rules.replace('운전_모드 = -; 조치_종류 = 정비 요청', '운전_모드 = -; 조치종류 = 정비 요청')),
                       ('조치값에다른조건', rules.replace('"조치 = SOP-COOL-11, SOP-COOL-12; 팬100_연속_시간 > 24"', '"조치 = SOP-COOL-11, SOP-COOL-12 또는 예상_유온 >= 65"'))):
        assert bad != rules, (label, '바꿀 자리를 찾지 못함')
        put(features / 'rules.csv', bad)
        for cmd in ([], ['test']):
            text = run(f, *cmd, out=out, label=f'06_점검_{label}{"_채점" if cmd else ""}', code=1)
            assert '판정하지 않았어요' in text and 'rules.csv:' in text and '답안지 6줄 가운데' not in text and '[후보마다 판정]' not in text, (label, cmd, text[:1500])
    reset()

    # 가-4 — 감점액에 천 단위 쉼표를 따옴표 없이 적으면 칸이 밀린 줄이라 멈추고(예전에는 200원으로 읽었다), 큰따옴표로 감싸면 한 수로 읽는다
    put(features / 'rules.csv', rules.replace(',감점,200000,', ',감점,200,000,'))
    text = run(f, 'test', out=out, label='06_점검_감점액에따옴표없는쉼표', code=1)
    assert 'rules.csv:' in text and '큰따옴표로 감싸야' in text and '답안지 6줄 가운데' not in text, ('감점액 쉼표', text[:1500])
    put(features / 'rules.csv', rules.replace(',감점,200000,', ',감점,"200,000",'))
    same_as_expected(run(f, 'test', out=out, label='06_점검_감점액에따옴표'), '감점액 따옴표')
    # 가-5 · 가-6 · 나-4 — 0 이하의 감점액, 겹친 규칙 · 결정, 결정의 입력 데이터에 없는 입력은 넣을 수 없는 줄
    cases_of_bad = (
        ('감점액이음수', 'rules.csv', rules.replace(',감점,200000,', ',감점,-200000,'), '0보다 큰 수'),
        ('규칙겹침', 'rules.csv', rules + ''.join(l for l in rules.splitlines(keepends=True) if l.startswith('불리한 점은 없나,1,')), '규칙마다 다른 번호'),
        ('결정겹침', 'decisions.csv', decisions + ''.join(l for l in decisions.splitlines(keepends=True) if l.startswith('불리한 점은 없나,')), '결정마다 한 줄'),
        ('입력데이터에없는입력', 'rules.csv', rules + csv_rows([REF.INTERLOCK_RULE]), '입력 데이터에 없습니다'))
    for label, name, bad, said in cases_of_bad:
        assert bad != base[name], (label, '바꿀 자리를 찾지 못함')
        put(features / name, bad)
        text = run(f, 'test', out=out, label=f'06_점검_{label}', code=1)
        assert said in text and f'{name}:' in text, (label, text[:1500])
        reset()

    # 나-2 · 나-3 · 나-9 — 답안지: 고를 수 없는 운전 모드는 넣을 수 없는 줄, 빈 시간은 모름(판정할 수 없음), 빈 답안지는 멈춤
    put(features / 'expected_cases.csv', cases.replace(',원격 자동,SOP-COOL-11 팬 최대 운전,0,허용,', ',원격 자동(REMOTE_AUTO),SOP-COOL-11 팬 최대 운전,0,허용,', 1))
    text = run(f, 'test', out=out, label='06_점검_답안지운전모드', code=1)
    assert '운전_모드에는 원격 자동 · 원격 수동 · 현장 제어 가운데 하나' in text, text[:1500]
    put(features / 'expected_cases.csv', cases.replace('SOP-COOL-11 팬 최대 운전,0,허용,', 'SOP-COOL-11 팬 최대 운전,,허용,', 1))
    # 정비 요청(넷째 줄)의 빈 시간은 판정을 막지 않는다 — 팬 시간을 보는 규칙이 조치에서 이미 어긋난다(가이드 부탁 v18 05에서 Codex가 이렇게 비웠다) — 세 판 모두
    both = cases.replace('SOP-COOL-11 팬 최대 운전,0,허용,', 'SOP-COOL-11 팬 최대 운전,,허용,', 1).replace('SOP-COOL-14 쿨러 핀 세척,0,허용,', 'SOP-COOL-14 쿨러 핀 세척,,허용,', 1)
    assert both.count(',,허용,') == 2, '빈 시간 시험의 바꿀 자리를 찾지 못함'
    put(features / 'expected_cases.csv', both)
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE), ('Codex판', REF.CODEX_JUDGE)):
        put(features / 'judge.py', code)
        blank = verdicts(run(f, 'test', out=out, label=f'06_점검_답안지시간빔_{name}'))
        assert blank['1'][1] == '판정할 수 없음' and '팬100_연속_시간' in blank['1'][2], (name, '빈 시간은 모름', blank['1'])
        assert blank['4'][1] == '허용' and blank['4'][0] == '허용', (name, '정비 요청의 빈 시간은 판정을 막지 않는다', blank['4'])
    put(features / 'judge.py', REF.JUDGE)
    put(features / 'expected_cases.csv', '\n'.join(cases.splitlines()[:2]) + '\n')
    text = run(f, 'test', out=out, label='06_점검_빈답안지', code=1)
    assert '답안지에 적은 상황이 없어요' in text, text[:800]
    reset()

    # 나-7 — Priority는 제외 → 감점 → 허용 순위로 하나를 고른다(허용 규칙과 감점 규칙이 함께 맞으면 감점) — 세 판 모두
    more = rules + csv_rows([('지금 해도 되나', '6', '운전_모드 = 원격 자동; 조치_종류 = 원격 조치; 팬100_연속_시간 > 24', '감점', '300000', A.PENALTY)])
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE), ('Codex판', REF.CODEX_JUDGE)):
        put(features / 'judge.py', code)
        put(features / 'rules.csv', more)
        put(features / 'decisions.csv', decisions.replace('운전_모드|조치_종류,', '운전_모드|조치_종류|팬100_연속_시간,'))
        ranked = verdicts(run(f, 'test', out=out, label=f'06_점검_Priority순위_{name}'))
        assert ranked['5'][1] == '감점 500,000원', (name, 'Priority 순위', ranked['5'])
        reset()
    put(features / 'judge.py', REF.JUDGE)

    # 나-12 — UTF-8이 아닌 표는 쉬운 말로 멈춘다
    (features / 'rules.csv').write_bytes(rules.encode('cp949', 'replace'))
    text = run(f, 'test', out=out, label='06_점검_UTF8아닌표', code=1)
    assert 'rules.csv:' in text and 'UTF-8이 아닌 글자표' in text and 'Traceback' not in text, text[:800]
    reset()
    LOG.append('점검 가-2 ~ 가-7 · 나-1 ~ 나-4 · 나-7 · 나-9 · 나-12: 모두 잡힘\n')


def tree(folder):
    """폴더 안 파일 → 바이트(실행 결과 output/은 뺀다)."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if p.is_file() and 'output' not in p.relative_to(folder).parts}


def practical(out):
    """실전반 판(코딩랩 「실전반 덧붙임」) — 실전반 ZIP에서 실전반 몫을 빼면 통합반 ZIP과 같고, 추가 단계의 자료는 실전반 판의 랩 맨 위 extra/에만 있으며(data/ · app/ 밖),
    그 폴더에서 얹은 단계가 뜻대로 도는가."""
    allowed = {C.FOLDER: {f'{EXTRA_FOLDER}/{D.NEXT_REQUEST_FOLDER}/{D.OPS_REQUEST_FAN_NAME}'},
               J.FOLDER: {f'{EXTRA_FOLDER}/{D.NEXT_FOLDER}/alarm_case.json', f'{EXTRA_FOLDER}/{D.NEXT_FOLDER}/business_values.csv'}}
    made = {}
    for module in (C, J):
        folders = {course: out / 'K10' / course / module.FOLDER for course in ('통합반', '실전반')}
        base = B3.make(module, folders['통합반'], '통합반')[1]
        B3.make(module, folders['실전반'], '실전반')
        share = module.share()
        for course, folder in folders.items():      # 쉼표 줄은 두 반 · 두 랩 모두(공통 과정의 줄)
            rules = (folder / 'AGENTS.md').read_text(encoding='utf-8')
            assert rules.count(C.RULES) == 1 and (EXTRA_FOLDER + '/' in rules) == (course == '실전반'), (module.FOLDER, course, '규칙 파일의 쉼표 줄 · extra 줄', rules[-400:])
        left = integrated_errors(folders['통합반'], share, B3.EXTRA_MARKS[module.FOLDER])
        assert not left, (module.FOLDER, 'K-10 통합반 판에 실전반 몫이 남음', left)
        for folder in folders.values():
            pack(folder)
        same_zip(folders['실전반'].with_suffix('.zip'), folders['통합반'].with_suffix('.zip'), module.FOLDER, share)      # 다르면 다른 항목을 대며 멈춘다
        assert set(module.extra_files()) == allowed[module.FOLDER], (module.FOLDER, 'K-10 extra 파일', sorted(module.extra_files()))
        got = {k for k in tree(folders['실전반']) if k.startswith(EXTRA_FOLDER + '/')}
        assert got == allowed[module.FOLDER], (module.FOLDER, 'K-10 실전반 판의 extra/', sorted(got))
        page, extra = module.extra_guide()
        first = len(base) + 1
        new = lab_guide.headings(page)      # 새 틀(lab_guide) — 옛 틀(lab_frame.step_page)로 그린 랩은 아래 둘째 줄
        assert (new and lab_guide.first_number(page) == first and new == [s['name'] for s in extra]) or (
            f'<section id="s{first}"><h2>{first:02d} {extra[0]["name"]}' in page and '<section id="s1">' not in page), (module.FOLDER, 'K-10 실전반 가이드 절 번호', new)
        made[module.FOLDER] = folders
        LOG.append(f'\nK-10 {module.FOLDER}: 실전반 ZIP − 실전반 몫 = 통합반 ZIP · 통합반 판에 실전반 몫 없음 · extra 파일 {sorted(allowed[module.FOLDER])} · '
                   f'실전반 가이드 {first:02d}절부터 {len(extra)}개\n')

    # 05 — 팬 구동 불량의 SOP 둘을 같은 기준으로 더해도 넣을 수 없는 줄 없이 읽히고, 두 카드의 설비는 쿨러가 있는 세 대다
    P.check()
    f = made[C.FOLDER]['실전반']
    for name, text in P.tables().items():
        head = (f / 'app/features' / name).read_text(encoding='utf-8').splitlines()[0]
        put(f / 'app/features' / name, head + '\n' + text)
    shown = run(f, out=out, label='K10_05_실전반표')
    assert '넣을 수 없는 줄' not in shown and '알아 둘 것' not in shown and 'SOP 7개 · 결정 2개 · 규칙 4개 · 답안지 8줄' in shown, ('K10 05', shown[:1200])
    fans = [line for line in shown.splitlines() if '(수행 단계 ' in line and 'SOP-FAN-1' in line]
    assert len(fans) == 2 and all('이 SOP를 쓰는 설비: HYD-01, HYD-02, HYD-03)' in line for line in fans), ('K10 05 설비', fans)
    sop = (f / 'app/features/sop_table.csv').read_text(encoding='utf-8')
    other = sop.replace('SOP-FAN-11,구성_요소,,오일 쿨러,', 'SOP-FAN-11,구성_요소,,쿨러 팬,').replace('SOP-FAN-12,구성_요소,,오일 쿨러,', 'SOP-FAN-12,구성_요소,,쿨러 팬,')
    assert other.count('쿨러 팬,') - sop.count('쿨러 팬,') == 2, 'K10 05 다른 맞는 판의 바꿀 자리를 찾지 못함'
    put(f / 'app/features/sop_table.csv', other)
    alt = [line for line in run(f, out=out, label='K10_05_구성요소쿨러팬').splitlines() if '(수행 단계 ' in line and 'SOP-FAN-1' in line]
    assert [line.split('(')[1] for line in alt] == [line.split('(')[1] for line in fans], ('K10 05 쿨러 팬 판', alt)
    put(f / 'app/features/sop_table.csv', sop)
    # 결정표가 버티나 — 실전반 05의 표 넷을 06 바탕 판에 넣어 강사 판단 기능으로 돌리면 맞는 답 여덟이 모두 같고(7 · 8은 정비 요청 규칙), 경보 상황에서 두 SOP는 원인이 달라 빠진다
    probe = made[J.FOLDER]['통합반']
    for name in A.COLUMNS:
        shutil.copy(f / 'app/features' / name, probe / 'app/features' / name)
    put(probe / 'app/features/judge.py', REF.JUDGE)
    held = run(probe, 'test', out=out, label='K10_05_결정표가버팀')
    same_as_expected(held, 'K10 05 결정표가 버팀', n=8)
    assert all(verdicts(held)[n][2] == '정비 요청 → 허용' for n in ('7', '8')), ('K10 05 맞은 규칙', verdicts(held))
    picked = run(probe, out=out, label='K10_05_06에서두SOP')
    assert set(judged(picked)) == {'SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14'} and '없애는 원인 「팬 구동 불량」이 진단된 원인' in picked, ('K10 05 → 06', picked[:1500])

    # 06 — 1호기 끝 상태에서 2호기 경보를 돌린다. 환산값이 1호기 숫자면 2호기도 그 값으로 계산되고, 업무 값의 계산식이면 설비마다 그 설비의 값으로 계산한다
    g = made[J.FOLDER]['실전반']
    feat = g / 'app/features'
    put(feat / 'judge.py', REF.JUDGE)
    put(feat / 'rules.csv', (feat / 'rules.csv').read_text(encoding='utf-8') + csv_rows([REF.INTERLOCK_RULE]))
    put(feat / 'decisions.csv', (feat / 'decisions.csv').read_text(encoding='utf-8').replace('운전_모드|조치_종류', '운전_모드|조치_종류|예상_유온'))
    meas = (feat / 'compare_measures.csv').read_text(encoding='utf-8')
    put(feat / 'compare_measures.csv', meas + csv_rows(REF.MEASURES))
    assert ranking(run(g, out=out, label='K10_06_1호기_숫자')) == [('SOP-COOL-12', 645089), ('SOP-COOL-13', 888511), ('SOP-COOL-14', 1500300)]
    stale = run(g, '--alarm', NEXT, out=out, label='K10_06_2호기_1호기숫자')
    assert ranking(stale) == [('SOP-COOL-11', 0), ('SOP-COOL-12', 370074), ('SOP-COOL-13', 740148), ('SOP-COOL-14', 1250250)], ranking(stale)
    put(feat / 'compare_measures.csv', meas + csv_rows(REF.NEXT_MEASURES))
    again = run(g, out=out, label='K10_06_1호기_계산')
    assert ranking(again) == [('SOP-COOL-12', 645089), ('SOP-COOL-13', 888511), ('SOP-COOL-14', 1500300)] and '1,667원(시간당_생산_가치 ÷ 시간당_생산량)' in again, ranking(again)
    nxt = run(g, '--alarm', NEXT, out=out, label='K10_06_2호기_계산')
    assert ranking(nxt) == [('SOP-COOL-11', 0), ('SOP-COOL-12', 355200), ('SOP-COOL-13', 710400), ('SOP-COOL-14', 1200000)], ranking(nxt)
    assert 'HYD-02' in nxt and '1,600원(시간당_생산_가치 ÷ 시간당_생산량)' in nxt and [v[0] for v in judged(nxt).values()] == ['허용'] * 4, ('K10 06 2호기', nxt[:2000])
    assert '경보 해제에 실패할 수 있다' not in nxt and '알아 둘 것' not in nxt, ('K10 06 2호기 표시', nxt[-1500:])
    # 계산식을 다르게 적은 꼴 — 항목 이름을 빈칸으로 적으면 같은 항목으로 읽고 알리며, 계산할 수 없으면 그 까닭과 자리를 알린다. --set도 계산식을 받는다
    spaced = run(g, '--alarm', NEXT, '--set', '못_만든_개수=시간당 생산 가치 / 시간당 생산량', out=out, label='K10_06_빈칸이름')
    assert ranking(spaced) == ranking(nxt) and '「시간당 생산 가치」, 「시간당 생산량」을 업무 값의 항목 이름으로 읽었습니다' in spaced, ('K10 06 빈칸 이름', spaced[-1500:])
    for name, bad, said in (('없는이름', '시간당_생산_가치 ÷ 시간당_생산', '없는 항목 이름입니다: 「시간당_생산」'), ('0으로나눔', '시간당_생산_가치 ÷ 0', '0으로 나누는 계산식'),
                            ('계산식이아님', '약 1667', '계산식도 아닙니다')):
        text = run(g, '--alarm', NEXT, '--set', f'못_만든_개수={bad}', out=out, label=f'K10_06_{name}', code=1)
        assert '견줄 성과 표에서 셀 수 없는 줄' in text and said in text and 'compare_measures.csv:' in text, (name, text[-1200:])
    nofolder = run(g, '--alarm', 'no_such_alarm', out=out, label='K10_06_없는경보폴더', code=2)
    assert 'no_such_alarm 폴더에 alarm_case.json, business_values.csv이 없습니다' in nofolder, nofolder[-600:]
    wrongcmd = run(g, 'test', '--alarm', NEXT, out=out, label='K10_06_test에경보폴더', code=2)
    assert '--alarm은 경보 상황을 판정하는 python run.py에만 씁니다' in wrongcmd, wrongcmd[-600:]
    low = run(g, '--alarm', NEXT, '--set', '못_만든_개수=500', out=out, label='K10_06_2호기_set500')
    assert ranking(low) == [('SOP-COOL-11', 0), ('SOP-COOL-12', 111000), ('SOP-COOL-13', 222000), ('SOP-COOL-14', 375000)], ranking(low)


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1]).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    try:
        lab05(out)
        guide05(out)
        lab06(out)
        guide06(out)
        practical(out)
    finally:
        (out / 'log.txt').write_text(''.join(LOG), encoding='utf-8')
    print(f'통과 — 05 · 06 강사 참조 시험(학생 조건), 기록 {out / "log.txt"}')


if __name__ == '__main__':
    main()
