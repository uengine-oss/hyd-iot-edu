"""통합 3회차 VS Code 랩 둘(05 조치 기준 만들기 · 06 판단 기능 만들기)의 강사 참조 시험 — 코딩랩 길 5 표 ①. AI 호출 없음.

언제: 랩 판(생성기 · 강사 표 · 제공 코드)이 바뀔 때마다 한 번.
사용: <py> reference/session3_trials.py <출력 폴더>   (출력 폴더는 지우고 새로 만든다 — 작업 폴더 안에 둔다)

하는 일(모든 랩 명령은 학생 조건 — UTF-8 모드 꺼짐 · cp949 파이프, 코딩랩 「함정」):
- 지금 생성기로 두 랩을 새로 짓는다.
- 05: 빈 표 → 강사 표(session3_answers) → 일부러 틀린 줄 넷(모르는 칸 · 모르는 입력 · 조건 꼴 · 없는 결정)이 넷 다 파일:줄과 함께 알려지는가.
- 06: 빈 판정 기능 알림 → 판정 기능 판마다(강사 판 JUDGE · 다른 맞는 판 ALT_JUDGE) 정답 상황 여섯이 기대 판정과 같은가,
  05 표를 다른 맞는 꼴(결정 차례 바꿈 · 제외 규칙을 두 줄로 나눔)으로 바꿔도 같은가 → 경보 상황(인터록 규칙 전: 팬 최대 감점, 뒤: 제외)
  → 인터록 규칙 뒤 정답 상황은 예상 유온을 모르는 상황이 「판정할 수 없음」이 되는가(학생이 정한 「모르면 판정하지 않음」 그대로)
  → 견줄 성과 표로 원 순위와 셈 → 환산값을 바꿔 1등이 뒤집히는 지점.
- 자가시험: 일부러 틀린 판정 기능 둘(맞는 규칙이 없으면 허용 · Priority를 무시하고 허용이 이김)을 넣으면 정답 상황 대조가 어긋남을 잡는가.
  못 잡으면 이 시험은 판정 기능을 재지 못하는 것이다.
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
import session3_answers as A  # noqa: E402
import session3_criteria_lab as C  # noqa: E402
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
    """python run.py test 출력 → {번호: (기대 판정, 판정 기능의 답, 까닭)}."""
    return {r[0]: (r[3], r[4], r[6]) for r in table_rows(text, r'[0-9①-⑳]+')}


def judged(text):
    """python run.py 출력의 「후보마다 판정」 → {SOP: (판정, 맞은 규칙 칸)}. 뒤의 「셈 내역」 표는 읽지 않는다."""
    part = text.split('[남은 후보')[0]
    return {r[0].split()[0]: (r[3], r[4]) for r in table_rows(part, r'SOP-COOL-\d+[^|]*')}


def ranking(text):
    """「잃는 돈이 적은 차례」 → [(SOP, 원)]."""
    return [(m[1], int(m[2].replace(',', ''))) for m in re.finditer(r'^\s+(SOP-COOL-\d+)[^:\n]*: ([\d,]+)원', text, re.M)]


def same_as_expected(text, label):
    got = verdicts(text)
    assert len(got) == 6, (label, '정답 상황이 여섯 줄이 아님', got)
    wrong = {k: v for k, v in got.items() if v[0] != v[1]}
    assert not wrong, (label, '기대 판정과 다른 줄', wrong)


def lab05(out):
    f = out / 'action-criteria-lab'
    C.build(f)
    run(f, out=out, label='05_1_빈표')
    for name, text in A.tables().items():
        head = (f / 'app/features' / name).read_text(encoding='utf-8').splitlines()[0]
        put(f / 'app/features' / name, head + '\n' + text)
    shown = run(f, out=out, label='05_2_강사표')
    assert '넣을 수 없는 줄' not in shown and shown.count('SOP-COOL-1') >= 5, ('05_2', shown[:800])
    sop = (f / 'app/features/sop_table.csv').read_text(encoding='utf-8')
    # 금지 사항 같은 칸은 여러 줄이어도 된다(가이드 부탁 시험에서 Codex가 이렇게 적었다)
    put(f / 'app/features/sop_table.csv', sop + 'SOP-COOL-12,금지_사항,,REMOTE_AUTO가 아닌 모드에서는 쓰지 않는다,\n')
    many = run(f, out=out, label='05_2_금지사항여러줄')
    assert '넣을 수 없는 줄' not in many and many.count('금지 사항') >= 2, ('05_2 금지 사항 여러 줄', many[:1200])
    rules = (f / 'app/features/rules.csv').read_text(encoding='utf-8')
    put(f / 'app/features/sop_table.csv', sop + 'SOP-COOL-11,담당자,,운전원,\nSOP-COOL-12,조치_종류,,정비 요청,\n')
    put(f / 'app/features/rules.csv', rules + csv_rows([('지금 해도 되나', '9', '운전모드 = 원격 자동', '', '허용', '', ''),
                                                        ('지금 해도 되나', '10', '팬100_연속_시간 >> 24', '', '감점', '1', ''),
                                                        ('없는 결정', '1', '조치_종류 = 정비 요청', '', '허용', '', '')]))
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
    assert '판정 기능을 아직 쓸 수 없어요' in first
    features = f / 'app/features'
    base = {n: (features / n).read_text(encoding='utf-8') for n in ('decisions.csv', 'rules.csv')}

    # 판정 기능 판마다 · 05 표 꼴마다 정답 상황 여섯
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE)):
        put(features / 'judge.py', code)
        same_as_expected(run(f, 'test', out=out, label=f'06_2_정답상황_{name}'), name)
        head = base['decisions.csv'].splitlines()[0]
        put(features / 'decisions.csv', head + '\n' + ','.join(A.COLUMNS['decisions.csv']) + '\n' + csv_rows(REF.ALT_DECISIONS))
        lines = base['rules.csv'].splitlines(keepends=True)
        put(features / 'rules.csv', ''.join(l for l in lines if not l.startswith('지금 해도 되나,2,')) + csv_rows(REF.ALT_RULE2_SPLIT))
        same_as_expected(run(f, 'test', out=out, label=f'06_2_정답상황_{name}_다른05표'), f'{name} · 다른 05 표')
        for n, t in base.items():
            put(features / n, t)

    # 적은 꼴이 다른 표(학생 Codex가 머리 줄과 조금 다르게 적은 경우) — 뜻으로 읽고 「알아 둘 것」에 밝히며, 판정은 강사 표와 같아야 한다
    put(features / 'judge.py', REF.JUDGE)
    cases = (features / 'expected_cases.csv').read_text(encoding='utf-8')
    loose_cases = cases.replace('SOP-COOL-11 팬 최대 운전,0,', 'SOP-COOL-11,,').replace(',30,감점,', ',30시간,감점,')
    loose_rules = base['rules.csv'].replace('운전_모드 = 원격 자동; 조치_종류 = 원격 조치', '운전_모드 == 원격 자동 그리고 조치_종류 = "원격 조치"').replace(
        'SOP-COOL-11|SOP-COOL-12', '"SOP-COOL-11 팬 최대 운전, SOP-COOL-12 팬 최대 운전과 부하 80 %"').replace('팬100_연속_시간 > 24', '팬100_연속_시간 > 24시간')
    assert loose_cases != cases and loose_rules.count('그리고') == 1 and '24시간' in loose_rules, '꼴 바꾸기가 자리를 찾지 못함'
    put(features / 'expected_cases.csv', loose_cases)
    put(features / 'rules.csv', loose_rules)
    loose = run(f, 'test', out=out, label='06_2_정답상황_꼴이다른표')
    same_as_expected(loose, '꼴이 다른 표')
    assert '알아 둘 것' in loose and '넣을 수 없는' not in loose and loose.count('읽었습니다') >= 5, ('알아 둘 것', loose[:1500])
    put(features / 'expected_cases.csv', cases)
    for n, t in base.items():
        put(features / n, t)

    # 결정마다 따로 판정을 내는 판정 기능 — 꼴이 다르다고 빠진 칸과 받은 칸을 알리고 멈춘다(가이드 부탁 시험에서 Codex가 이렇게 만들었다)
    put(features / 'judge.py', PER_DECISION)
    split = run(f, 'test', out=out, label='06_결정마다따로낸판정', code=1)
    assert '빠진 칸: 판정 · 감점액' in split and '받은 칸: 지금 해도 되나 · 불리한 점' in split, ('결정마다 따로', split[:1200])

    # 자가시험 ① — 맞는 규칙이 없을 때 허용으로 두는 판정 기능은, 제외 규칙 하나를 지운 표에서 정답 상황 대조가 어긋나야 한다
    assert BROKEN_NO_MATCH_ALLOWS != REF.JUDGE, '자가시험 판이 강사 판과 같음 — 바꿀 자리를 찾지 못함'
    put(features / 'judge.py', BROKEN_NO_MATCH_ALLOWS)
    put(features / 'rules.csv', ''.join(l for l in base['rules.csv'].splitlines(keepends=True) if not l.startswith('지금 해도 되나,2,')))
    got = verdicts(run(f, 'test', out=out, label='06_자가시험_맞는규칙없으면허용'))
    wrong = {k: v for k, v in got.items() if v[0] != v[1]}
    assert wrong, ('자가시험 실패 — 틀린 판정 기능을 정답 상황 대조가 잡지 못함', got)
    LOG.append(f'자가시험 ① 맞는 규칙 없으면 허용: 어긋난 줄 {sorted(wrong)} — 잡힘\n')
    for n, t in base.items():
        put(features / n, t)
    put(features / 'judge.py', REF.JUDGE)

    before = judged(run(f, out=out, label='06_3_경보상황_인터록전'))
    assert before['SOP-COOL-11'][0].startswith('감점') and set(before) == {'SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14'}, before
    put(features / 'rules.csv', base['rules.csv'] + csv_rows([REF.INTERLOCK_RULE]))
    put(features / 'decisions.csv', base['decisions.csv'].replace('운전_모드|조치_종류', '운전_모드|조치_종류|예상_유온'))
    for name, code in (('강사판', REF.JUDGE), ('다른판', REF.ALT_JUDGE)):
        put(features / 'judge.py', code)
        after = judged(run(f, out=out, label=f'06_4_인터록뒤_{name}'))
        assert after['SOP-COOL-11'][0] == '제외' and after['SOP-COOL-11'][1].startswith('지금 해도 되나 4'), (name, after)
        assert [after[s][0] for s in ('SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14')] == ['감점 200,000원', '허용', '허용'], (name, after)
        unknown = verdicts(run(f, 'test', out=out, label=f'06_4_인터록뒤_정답상황_{name}'))
        assert {k for k, v in unknown.items() if v[1] == '판정할 수 없음' and '예상_유온' in v[2]} == {'1', '4', '5', '6'}, (name, unknown)
        assert unknown['2'][1] == unknown['3'][1] == '제외', (name, unknown)
    # 자가시험 ② — Priority를 무시하고 허용이 이기는 판정 기능은 정답 상황 여섯을 통과한다(여섯 상황에는 허용 규칙과 제외 규칙이 함께 맞는 일이 없다).
    # 허용 규칙 1과 인터록 규칙 4가 함께 맞는 이 자리에서 팬 최대가 제외되지 않아야 잡힌 것이다.
    assert BROKEN_ALLOW_WINS != REF.JUDGE, '자가시험 판이 강사 판과 같음 — 바꿀 자리를 찾지 못함'
    put(features / 'judge.py', BROKEN_ALLOW_WINS)
    caught = judged(run(f, out=out, label='06_자가시험_허용이이김'))
    assert caught['SOP-COOL-11'][0] != '제외', ('자가시험 실패 — Priority를 무시한 판정 기능을 인터록 단계가 잡지 못함', caught)
    LOG.append(f"자가시험 ② 허용이 이김: 팬 최대가 {caught['SOP-COOL-11'][0]} — 인터록 단계 확인 「인터록 규칙만 남음」이 잡음\n")
    put(features / 'judge.py', REF.JUDGE)

    meas = (features / 'compare_measures.csv').read_text(encoding='utf-8')
    put(features / 'compare_measures.csv', meas + csv_rows(REF.MEASURES))
    money = run(f, out=out, label='06_5_원으로견줌')
    assert ranking(money) == [('SOP-COOL-12', 645089), ('SOP-COOL-13', 888511), ('SOP-COOL-14', 1500300)], ranking(money)
    assert '경보 해제에 실패할 수 있다' in money
    flips = {}
    for value in (500, 740, 760, 3000):
        flips[value] = ranking(run(f, '--set', f'못_만든_개수={value}', out=out, label=f'06_6_환산{value}'))[0][0]
    assert flips == {500: 'SOP-COOL-13', 740: 'SOP-COOL-13', 760: 'SOP-COOL-12', 3000: 'SOP-COOL-12'}, flips
    back = run(f, out=out, label='06_7_표값으로돌아옴')
    assert ranking(back) == ranking(money)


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
    finally:
        (out / 'log.txt').write_text(''.join(LOG), encoding='utf-8')
    print(f'통과 — 05 · 06 강사 참조 시험(학생 조건), 기록 {out / "log.txt"}')


if __name__ == '__main__':
    main()
