"""통합 3회차 VS Code 랩 둘(05 조치 기준 만들기 · 06 판단 기능 만들기)의 강사 참조 시험 — 코딩랩 길 5 표 ①. AI 호출 없음.

언제: 랩 판(생성기 · 강사 표 · 제공 코드)이 바뀔 때마다 한 번.
사용: <py> reference/session3_trials.py <출력 폴더>   (출력 폴더는 지우고 새로 만든다 — 작업 폴더 안에 둔다)

하는 일(모든 랩 명령은 학생 조건 — UTF-8 모드 꺼짐 · cp949 파이프, 코딩랩 「함정」):
- 지금 생성기로 두 랩을 새로 짓는다.
- 05: 빈 표 → 강사 표(session3_answers — 이론의 꼴: 한 칸에 쉼표로 적은 「또는」 · 「-」 상관없음 · 조치 입력)가 알림 없이 읽히는가
  → Unique도 받는가 → 일부러 틀린 줄 다섯이 다섯 다 파일:줄과 함께 알려지는가 → 한글이 ?로 깨진 표는 그 까닭과 함께 멈추는가.
- 06: 빈 판정 기능 알림 → 판정 기능 판마다(강사 판 JUDGE · 다른 맞는 판 ALT_JUDGE) 맞는 답 여섯이 맞는 판정과 같은가,
  05 표를 다른 맞는 꼴(결정 차례 바꿈 · 제외 규칙을 두 줄로 나눔 · Unique)로 바꿔도 같은가 → 적은 꼴이 다른 표 → 결정마다 따로 낸 판정 기능
  → 자기 프로젝트로 가져갈 수 있나(코딩랩 길 5 표 ①): 결정표 한 줄(감점 24시간 → 20시간)을 바꾸면 딱 24시간 상황만 답이 바뀌는가 ·
    처음 보는 경보 상황(다른 설비 · 현장 제어)에 고치지 않고 도는가
  → 경보 상황(인터록 규칙 전: 팬 최대 감점) → 맞는 답 7 · 8(인터록에 닿음 · 예상 유온 모름)을 먼저 더하면 그 둘만 어긋나는가
  → 인터록 규칙 뒤 여덟이 모두 같고(세 판 — Codex가 만든 꼴 CODEX_JUDGE는 판정할 수 없음에도 맞은 규칙을 낸다), 결과 화면의 8번 줄에 모른 값의 까닭이 보이며
    허용 줄에는 까닭이 붙지 않는가, 경보 상황에서 팬 최대가 제외되는가 → 후보 고르기(이름을 담은 칸 · 원인이 다른 근본 조치 · 후보 없음)
  → 견줄 성과 표로 원 순위와 셈(빈 표에 --set, 「1,667원」, 얻는 성과 · 같은 성과 · 겹치는 성과) → 환산값을 바꿔 1등이 뒤집히는 지점.
- 자가시험: 일부러 틀린 판정 기능 셋(맞는 규칙이 없으면 허용 · Priority를 무시하고 허용이 이김 · 감점 규칙을 코드에 박음)을 넣으면 맞는 답 대조나 표 한 줄 바꿈이 어긋남을 잡는가.
  못 잡으면 이 시험은 판정 기능을 재지 못하는 것이다.
- 실전반(코딩랩 K-10): 같은 생성기로 지은 두 판이 얹은 단계 몫(05 운전팀 다음 요청 · 06 2호기 자료 · next 명령) 말고는 같고 바탕 단계가 글자까지 같은가
  → 05 팬 구동 불량의 SOP 둘(강사 판 · 구성 요소를 쿨러 팬으로 적은 판)이 알림 없이 읽히고, 그 표 넷을 06에 넣으면 결정표를 고치지 않아도 맞는 답 여덟이 같은가
  → 06 1호기 숫자 환산값으로 2호기를 돌리면 1호기 값으로 셈되고, 업무 값의 셈으로 바꾸면 1호기 · 2호기가 각자의 값으로 셈되는가(셈을 잘못 적은 꼴은 그 까닭과 자리를 알림).
결과: <출력 폴더>/log.txt(명령과 출력 전부)와 단계마다 결과 화면 html. 기대와 다르면 AssertionError로 멈춘다.
"""
from pathlib import Path
import csv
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

# 학생 조건 — reference/session2_project_trials.py의 STUDENT와 같은 값(한국어 Windows에서 Codex가 명령을 대신 돌릴 때).
STUDENT = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp949', 'PYTHONWARNDEFAULTENCODING': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
LOG = []

BROKEN_NO_MATCH_ALLOWS = REF.JUDGE.replace(
    "if d['결정'] == '지금 해도 되나' and not chosen:", "if False:")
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
    "chosen = [r for r in matched if r['판정'] == '제외'][:1] or matched[:1]",
    "chosen = [r for r in matched if r['판정'] == '허용'][:1] or matched[:1]")


def run(folder, *args, out, label, code=0):
    """랩 명령 하나를 학생 조건으로 돌리고 결과 화면을 남긴다. 출력이 UTF-8이 아니거나 글자표 문제가 보이면 멈춘다."""
    extra = ['--no-open'] if folder.name == 'judgement-lab' else []
    p = subprocess.run([sys.executable, 'run.py', *args, *extra], cwd=folder, capture_output=True, env=os.environ | STUDENT)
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


def table_rows(text, first):
    """터미널 표에서 첫 칸이 first(정규식)에 맞는 줄을 칸 목록으로."""
    return [[c.strip() for c in line.split('|')] for line in text.splitlines() if re.match(rf'\s+{first}\s*\|', line)]


def verdicts(text):
    """python run.py test 출력 → {차례 번호: (맞는 판정, 판정 기능의 답, 맞은 규칙 칸 — 맞은 규칙이 없으면 까닭)}.
    표는 expected_cases.csv의 차례대로 나오고 번호 칸이 없다. 맞는 판정은 「맞는 답과」 칸(✓ 같음 · ✗ 맞는 답은 …)에서 읽는다. 칸 자리는 머리 줄에서 찾는다(예상 유온 칸이 있을 수 있다)."""
    lines = text.splitlines()
    at = next((i for i, line in enumerate(lines) if re.match(r'\s+상황\s*\|', line) and '맞는 답과' in line), None)
    assert at is not None, ('시험 표의 머리 줄이 없음', text[-800:])
    head = [c.strip() for c in lines[at].split('|')]
    col = {name: head.index(name) for name in ('판정', '맞는 답과', '맞은 규칙')}
    out = {}
    for line in lines[at + 1:]:
        if not line.strip():
            break
        r = [c.strip() for c in line.split('|')]
        got, mark = r[col['판정']], r[col['맞는 답과']]
        assert mark.startswith('✓') or '맞는 답은' in mark, ('맞는 답과 칸을 읽지 못함', line)
        out[str(len(out) + 1)] = (got if mark.startswith('✓') else mark.split('맞는 답은', 1)[1].strip(), got, r[col['맞은 규칙']])
    return out


def judged(text):
    """python run.py 출력의 「후보마다 판정」 → {SOP: (판정, 맞은 규칙 칸)}. 뒤의 「셈 내역」 표는 읽지 않는다."""
    part = text.split('[남은 후보')[0]
    return {r[0].split()[0]: (r[3], r[4]) for r in table_rows(part, r'SOP-COOL-\d+[^|]*')}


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


def lab05(out):
    f = out / 'action-criteria-lab'
    C.build(f)
    run(f, out=out, label='05_1_빈표')
    for name, text in A.tables().items():
        head = (f / 'app/features' / name).read_text(encoding='utf-8').splitlines()[0]
        put(f / 'app/features' / name, head + '\n' + text)
    shown = run(f, out=out, label='05_2_강사표')
    # 강사 표는 이론의 꼴(한 칸에 쉼표로 여럿 · 「-」 · 조치 입력)이고 머리 줄대로 적었다 — 넣을 수 없는 줄도, 늘 뜨는 알아 둘 것도 없어야 한다
    assert '넣을 수 없는 줄' not in shown and '알아 둘 것' not in shown and shown.count('SOP-COOL-1') >= 5, ('05_2', shown[:800])
    assert shown.index('[결정과 결정표]') < shown.index('[SOP 카드]') and '조치 종류(SOP 표에서)' in shown, ('05_2 차례 · 조치 종류 칸', shown[:1500])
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
    # 따옴표 없이 쉼표가 든 조건 · 상황 칸(가이드 부탁 v4에서 Codex가 이렇게 적었다) — 칸이 밀리지 않게 읽고 알아 둘 것에 알린다
    put(f / 'app/features/sop_table.csv', sop)
    put(f / 'app/features/rules.csv', rules.replace('불리한 점은 없나,1,"조치 = SOP-COOL-11, SOP-COOL-12; 팬100_연속_시간 > 24"', '불리한 점은 없나,1,조치 = SOP-COOL-11, SOP-COOL-12; 팬100_연속_시간 > 24'))
    put(f / 'app/features/expected_cases.csv', cases + '7,원격 자동, 팬 30시간째에 팬 최대 운전,원격 자동,SOP-COOL-11,30,감점,이미 24시간을 넘겼다면 팬 최대 운전 조치는 팬 수명 손실로 20만 원을 감점해서 비교한다.\n')
    assert (f / 'app/features/rules.csv').read_text(encoding='utf-8') != rules, '쉼표 시험의 바꿀 자리를 찾지 못함'
    commas = run(f, out=out, label='05_2_따옴표없는쉼표')
    assert '넣을 수 없는 줄' not in commas and commas.count('이어 읽었습니다') == 2 and '조치 = SOP-COOL-11, SOP-COOL-12; 팬100_연속_시' in commas, ('05_2 쉼표', commas[:2000])
    put(f / 'app/features/expected_cases.csv', cases)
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
    J.build(f)
    first = run(f, out=out, label='06_1_빈판정기능', code=1)
    assert '판정 기능을 아직 쓸 수 없어요' in first and '알아 둘 것' not in first, first[:800]
    features = f / 'app/features'
    base = {n: (features / n).read_text(encoding='utf-8') for n in ('decisions.csv', 'rules.csv', 'expected_cases.csv', 'sop_table.csv')}

    def reset():
        for n, t in base.items():
            put(features / n, t)

    # 판정 기능 판마다 · 05 표 꼴마다 맞는 답 여섯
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
    loose_cases = cases.replace('SOP-COOL-11 팬 최대 운전,0,', 'SOP-COOL-11,,').replace(',30,감점,', ',30시간,감점,')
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

    # 결정마다 따로 판정을 내는 판정 기능 — 꼴이 다르다고 빠진 칸과 받은 칸을 알리고 멈춘다(가이드 부탁 시험에서 Codex가 이렇게 만들었다)
    put(features / 'judge.py', PER_DECISION)
    split = run(f, 'test', out=out, label='06_결정마다따로낸판정', code=1)
    assert '빠진 칸: 판정 · 감점액' in split and '받은 칸: 지금 해도 되나 · 불리한 점은 없나' in split, ('결정마다 따로', split[:1200])

    # 자가시험 ① — 맞는 규칙이 없을 때 허용으로 두는 판정 기능은, 제외 규칙 하나를 지운 표에서 맞는 답 대조가 어긋나야 한다
    assert BROKEN_NO_MATCH_ALLOWS != REF.JUDGE, '자가시험 판이 강사 판과 같음 — 바꿀 자리를 찾지 못함'
    put(features / 'judge.py', BROKEN_NO_MATCH_ALLOWS)
    put(features / 'rules.csv', ''.join(l for l in base['rules.csv'].splitlines(keepends=True) if not l.startswith('지금 해도 되나,2,')))
    got = verdicts(run(f, 'test', out=out, label='06_자가시험_맞는규칙없으면허용'))
    wrong = {k: v for k, v in got.items() if v[0] != v[1]}
    assert wrong, ('자가시험 실패 — 틀린 판정 기능을 맞는 답 대조가 잡지 못함', got)
    LOG.append(f'자가시험 ① 맞는 규칙 없으면 허용: 어긋난 줄 {sorted(wrong)} — 잡힘\n')
    reset()

    # 자기 프로젝트로 가져갈 수 있나(코딩랩 길 5 표 ①) — 판정 기능 판마다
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
        assert set(moved) == {'6'} and moved['6'][1] == '감점', (name, '표 한 줄을 바꿨는데 6번만 감점으로 바뀌지 않음', changed)
        reset()
        put(alarm_path, unseen)
        other = judged(run(f, out=out, label=f'06_처음보는경보_{name}'))
        put(alarm_path, alarm)
        assert [other.get(s, ('없음',))[0] for s in ('SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14')] == ['제외', '제외', '제외', '허용'], (name, '처음 보는 경보', other)
    LOG.append('가져갈 수 있나: 표 한 줄 바꿈 → 6번만 감점으로 바뀜 · 처음 보는 경보(HYD-03 현장 제어) → 원격 조치 셋 제외 · 정비 요청 허용 — 두 판 모두\n')
    # 자가시험 ③ — 감점 규칙을 코드에 박은 판정 기능은 맞는 답 여섯을 지나가도, 표 한 줄 바꿈에서 6번이 바뀌지 않아 잡혀야 한다
    put(features / 'judge.py', HARDCODED)
    same_as_expected(run(f, 'test', out=out, label='06_자가시험_코드에박음_맞는답'), '코드에 박은 판 — 맞는 답')
    put(features / 'rules.csv', base['rules.csv'].replace('팬100_연속_시간 > 24', '팬100_연속_시간 > 20'))
    stuck = verdicts(run(f, 'test', out=out, label='06_자가시험_코드에박음_표한줄바꿈'))
    assert {k for k, v in stuck.items() if v[0] != v[1]} != {'6'}, ('자가시험 실패 — 규칙을 코드에 박은 판정 기능을 표 한 줄 바꿈이 잡지 못함', stuck)
    LOG.append(f"자가시험 ③ 코드에 박음: 맞는 답은 지나가고, 표 한 줄 바꿈에서 6번이 {stuck['6'][1]} 그대로 — 잡힘\n")
    reset()
    put(features / 'judge.py', REF.JUDGE)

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
    # 자가시험 ② — Priority를 무시하고 허용이 이기는 판정 기능은 맞는 답 여섯을 통과한다(여섯 상황에는 허용 규칙과 제외 규칙이 함께 맞는 일이 없다).
    # 허용 규칙 1과 인터록 규칙 4가 함께 맞는 맞는 답 7과 경보 상황의 팬 최대 운전에서 잡혀야 한다.
    assert BROKEN_ALLOW_WINS != REF.JUDGE, '자가시험 판이 강사 판과 같음 — 바꿀 자리를 찾지 못함'
    put(features / 'judge.py', BROKEN_ALLOW_WINS)
    seven = verdicts(run(f, 'test', out=out, label='06_자가시험_허용이이김_맞는답'))
    caught = judged(run(f, out=out, label='06_자가시험_허용이이김'))
    assert seven['7'][1] != '제외' and caught['SOP-COOL-11'][0] != '제외', ('자가시험 실패 — Priority를 무시한 판정 기능을 잡지 못함', seven['7'], caught)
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
    # 환산값과 까닭에 천 단위 쉼표를 따옴표 없이 적은 줄(v16 실전반 시험에서 Codex가 쓴 꼴 — 예전 판은 환산값을 「1」로 읽고 알리지 않아 1등이 바뀌었다)도
    # 같은 수로 읽고, 어떻게 읽었는지 두 칸 다 알린다
    bare = f'{REF.MEASURES[0][0]},{REF.MEASURES[0][1]},{REF.MEASURES[0][2]},1,667원/개,못 만든 개수를 원으로 바꿔 견준다. 한 개에 약 1,667원이다.\n'
    put(features / 'compare_measures.csv', meas + bare + csv_rows(REF.MEASURES[1:]))
    split_money = run(f, out=out, label='06_7_환산값에따옴표없는쉼표')
    assert ranking(split_money) == ranking(money), ('따옴표 없는 쉼표', ranking(split_money))
    assert '환산값 칸의 수 「1,667원/개」를 따옴표 없이 적어' in split_money and '까닭 칸의 글에 따옴표 없이 쉼표가 있어' in split_money, split_money[-1500:]
    # 얻는 성과(인터록 여유)에 환산값을 주면 잃는 돈에서 뺀다 · 같은 성과(정비 작업비)는 순위를 바꾸지 않는다 · 겹치는 성과(설비 복구 시간)는 설비를 세우는 후보만 더 깎는다
    put(features / 'compare_measures.csv', meas + csv_rows([REF.MEASURES[0], ('안전(인터록 여유)', '내부 프로세스', '인터록_여유', '1000', '시험')]))
    gain = run(f, out=out, label='06_7_얻는성과를원으로')
    assert ranking(gain) == [('SOP-COOL-12', 638589), ('SOP-COOL-13', 874211), ('SOP-COOL-14', 1460300)] and '얻는 것이라 뺌' in gain, ranking(gain)
    put(features / 'compare_measures.csv', meas + csv_rows([REF.MEASURES[0], ('정비 작업비', '재무', '정비_작업비', '1', '시험'),
                                                          ('설비 복구 시간', '내부 프로세스', '설비_복구_시간', '500000', '시험')]))
    more = run(f, out=out, label='06_7_같은성과겹치는성과')
    assert ranking(more) == [('SOP-COOL-12', 1045089), ('SOP-COOL-13', 1288511), ('SOP-COOL-14', 3400300)], ranking(more)
    put(features / 'compare_measures.csv', meas + csv_rows(REF.MEASURES))
    flips = {}
    for value in (500, 740, 760, 3000):
        flips[value] = ranking(run(f, '--set', f'못_만든_개수={value}', out=out, label=f'06_8_환산{value}'))[0][0]
    assert flips == {500: 'SOP-COOL-13', 740: 'SOP-COOL-13', 760: 'SOP-COOL-12', 3000: 'SOP-COOL-12'}, flips
    back = run(f, out=out, label='06_9_표값으로돌아옴')
    assert ranking(back) == ranking(money)


def tree(folder):
    """폴더 안 파일 → 바이트(실행 결과 output/은 뺀다)."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if p.is_file() and 'output' not in p.relative_to(folder).parts}


def practical(out):
    """실전반 판(코딩랩 K-10) — 같은 생성기의 두 판은 얹은 단계 몫 말고는 같고 바탕 단계는 글자까지 같은가, 얹은 단계가 뜻대로 도는가."""
    allowed = {C.FOLDER: ({'data/' + D.OPS_REQUEST_FAN_NAME}, set()),
               J.FOLDER: ({f'data/{D.NEXT_FOLDER}/alarm_case.json', f'data/{D.NEXT_FOLDER}/business_values.csv'}, {'app/utils/actions.py', 'run.py'})}
    made = {}
    for module in (C, J):
        folders, lab_steps = {}, {}
        for course in ('통합반', '실전반'):
            folders[course] = out / 'K10' / course / module.FOLDER
            lab_steps[course] = module.build(folders[course], course)[1]
        a, b = tree(folders['통합반']), tree(folders['실전반'])
        extra, changed = allowed[module.FOLDER]
        assert set(b) - set(a) == extra and not set(a) - set(b), (module.FOLDER, 'K-10 더한 파일', sorted(set(a) ^ set(b)))
        assert {k for k in a if a[k] != b[k]} == changed, (module.FOLDER, 'K-10 달라진 파일', sorted(k for k in a if a[k] != b[k]))
        assert all(b[k].startswith(a[k].split(b'\n', 4)[0]) for k in changed), (module.FOLDER, 'K-10 달라진 파일의 첫머리가 다름')
        base, more = lab_steps['통합반'], lab_steps['실전반']
        assert more[:len(base)] == base and len(more) > len(base), (module.FOLDER, 'K-10 바탕 단계가 두 판에서 다름')
        made[module.FOLDER] = folders
        LOG.append(f'\nK-10 {module.FOLDER}: 더한 파일 {sorted(extra)} · 달라진 파일 {sorted(changed)} · 바탕 단계 {len(base)}개 같음 · 얹은 단계 {len(more) - len(base)}개\n')
    # 실전반 06의 actions.py는 바탕 판 끝에 다음 경보 몫만 붙인 것이다
    acts = {course: (made[J.FOLDER][course] / 'app/utils/actions.py').read_text(encoding='utf-8') for course in ('통합반', '실전반')}
    assert acts['실전반'].startswith(acts['통합반']) and "COMMANDS['next']" in acts['실전반'][len(acts['통합반']):], 'K-10 06 actions.py'

    # 05 — 팬 구동 불량의 SOP 둘을 같은 기준으로 더해도 넣을 수 없는 줄 없이 읽히고, 두 카드의 설비는 쿨러가 있는 세 대다
    P.check()
    f = made[C.FOLDER]['실전반']
    for name, text in P.tables().items():
        head = (f / 'app/features' / name).read_text(encoding='utf-8').splitlines()[0]
        put(f / 'app/features' / name, head + '\n' + text)
    shown = run(f, out=out, label='K10_05_실전반표')
    assert '넣을 수 없는 줄' not in shown and '알아 둘 것' not in shown and 'SOP 7개 · 결정 2개 · 규칙 4개 · 맞는 답 8개' in shown, ('K10 05', shown[:1200])
    fans = [line for line in shown.splitlines() if '(수행 단계 ' in line and 'SOP-FAN-1' in line]
    assert len(fans) == 2 and all('이 SOP를 쓰는 설비: HYD-01, HYD-02, HYD-03)' in line for line in fans), ('K10 05 설비', fans)
    sop = (f / 'app/features/sop_table.csv').read_text(encoding='utf-8')
    other = sop.replace('SOP-FAN-11,구성_요소,,오일 쿨러,', 'SOP-FAN-11,구성_요소,,쿨러 팬,').replace('SOP-FAN-12,구성_요소,,오일 쿨러,', 'SOP-FAN-12,구성_요소,,쿨러 팬,')
    assert other.count('쿨러 팬,') - sop.count('쿨러 팬,') == 2, 'K10 05 다른 맞는 판의 바꿀 자리를 찾지 못함'
    put(f / 'app/features/sop_table.csv', other)
    alt = [line for line in run(f, out=out, label='K10_05_구성요소쿨러팬').splitlines() if '(수행 단계 ' in line and 'SOP-FAN-1' in line]
    assert [line.split('(')[1] for line in alt] == [line.split('(')[1] for line in fans], ('K10 05 쿨러 팬 판', alt)
    put(f / 'app/features/sop_table.csv', sop)
    # 결정표가 버티나 — 실전반 05의 표 넷을 06 바탕 판에 넣어 강사 판정 기능으로 돌리면 맞는 답 여덟이 모두 같고(7 · 8은 정비 요청 규칙), 경보 상황에서 두 SOP는 원인이 달라 빠진다
    probe = made[J.FOLDER]['통합반']
    for name in A.COLUMNS:
        shutil.copy(f / 'app/features' / name, probe / 'app/features' / name)
    put(probe / 'app/features/judge.py', REF.JUDGE)
    held = run(probe, 'test', out=out, label='K10_05_결정표가버팀')
    same_as_expected(held, 'K10 05 결정표가 버팀', n=8)
    assert all(verdicts(held)[n][2] == '정비 요청 → 허용' for n in ('7', '8')), ('K10 05 맞은 규칙', verdicts(held))
    picked = run(probe, out=out, label='K10_05_06에서두SOP')
    assert set(judged(picked)) == {'SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14'} and '없애는 원인 「팬 구동 불량」이 진단된 원인' in picked, ('K10 05 → 06', picked[:1500])

    # 06 — 1호기 끝 상태에서 2호기 경보를 돌린다. 환산값이 1호기 숫자면 2호기도 그 값으로 셈되고, 업무 값의 셈이면 설비마다 그 설비의 값으로 셈한다
    g = made[J.FOLDER]['실전반']
    feat = g / 'app/features'
    put(feat / 'judge.py', REF.JUDGE)
    put(feat / 'rules.csv', (feat / 'rules.csv').read_text(encoding='utf-8') + csv_rows([REF.INTERLOCK_RULE]))
    put(feat / 'decisions.csv', (feat / 'decisions.csv').read_text(encoding='utf-8').replace('운전_모드|조치_종류', '운전_모드|조치_종류|예상_유온'))
    meas = (feat / 'compare_measures.csv').read_text(encoding='utf-8')
    put(feat / 'compare_measures.csv', meas + csv_rows(REF.MEASURES))
    assert ranking(run(g, out=out, label='K10_06_1호기_숫자')) == [('SOP-COOL-12', 645089), ('SOP-COOL-13', 888511), ('SOP-COOL-14', 1500300)]
    stale = run(g, 'next', out=out, label='K10_06_2호기_1호기숫자')
    assert ranking(stale) == [('SOP-COOL-11', 0), ('SOP-COOL-12', 370074), ('SOP-COOL-13', 740148), ('SOP-COOL-14', 1250250)], ranking(stale)
    put(feat / 'compare_measures.csv', meas + csv_rows(REF.NEXT_MEASURES))
    again = run(g, out=out, label='K10_06_1호기_셈')
    assert ranking(again) == [('SOP-COOL-12', 645089), ('SOP-COOL-13', 888511), ('SOP-COOL-14', 1500300)] and '1,667원(시간당_생산_가치 ÷ 시간당_생산량)' in again, ranking(again)
    nxt = run(g, 'next', out=out, label='K10_06_2호기_셈')
    assert ranking(nxt) == [('SOP-COOL-11', 0), ('SOP-COOL-12', 355200), ('SOP-COOL-13', 710400), ('SOP-COOL-14', 1200000)], ranking(nxt)
    assert 'HYD-02' in nxt and '1,600원(시간당_생산_가치 ÷ 시간당_생산량)' in nxt and [v[0] for v in judged(nxt).values()] == ['허용'] * 4, ('K10 06 2호기', nxt[:2000])
    assert '경보 해제에 실패할 수 있다' not in nxt and '알아 둘 것' not in nxt, ('K10 06 2호기 표시', nxt[-1500:])
    # 셈을 다르게 적은 꼴 — 항목 이름을 빈칸으로 적으면 같은 항목으로 읽고 알리며, 셈할 수 없으면 그 까닭과 자리를 알린다. --set도 셈을 받는다
    spaced = run(g, 'next', '--set', '못_만든_개수=시간당 생산 가치 / 시간당 생산량', out=out, label='K10_06_빈칸이름')
    assert ranking(spaced) == ranking(nxt) and '「시간당 생산 가치」, 「시간당 생산량」을 업무 값의 항목 이름으로 읽었습니다' in spaced, ('K10 06 빈칸 이름', spaced[-1500:])
    for name, bad, said in (('없는이름', '시간당_생산_가치 ÷ 시간당_생산', '없는 항목 이름입니다: 「시간당_생산」'), ('0으로나눔', '시간당_생산_가치 ÷ 0', '0으로 나누는 셈'),
                            ('셈이아님', '약 1667', '셈도 아닙니다')):
        text = run(g, 'next', '--set', f'못_만든_개수={bad}', out=out, label=f'K10_06_{name}')
        assert '견줄 성과 표에서 셀 수 없는 줄' in text and said in text and 'compare_measures.csv:' in text, (name, text[-1200:])
    low = run(g, 'next', '--set', '못_만든_개수=500', out=out, label='K10_06_2호기_set500')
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
        lab06(out)
        practical(out)
    finally:
        (out / 'log.txt').write_text(''.join(LOG), encoding='utf-8')
    print(f'통과 — 05 · 06 강사 참조 시험(학생 조건), 기록 {out / "log.txt"}')


if __name__ == '__main__':
    main()
