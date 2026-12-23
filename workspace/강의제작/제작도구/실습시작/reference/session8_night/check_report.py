"""보고서를 코드로 확인하는 곳 — 늘 같은 답이 나와야 하는 것만 본다."""
import re


def check(report, facts):
    found, answers = [], {a['incident']: a for a in facts['답']}
    seen = {w['사건'] for name in ('오늘', '미룸') for w in report[name]} | {w['사건'] for w in facts['순서']['이미 잡힘']}
    for i in facts['사건']:
        if i['incident'] not in seen and answers.get(i['incident'], {}).get('work'):
            found.append({'줄': '보고서', '무엇이': f'사건 {i["incident"]}(경보 {i["alarms"]})이 보고서에 없다'})
    for name in ('오늘', '미룸'):
        want = {w['key']: w for w in facts['순서'][name]}
        for w in report[name]:
            line = f'{name} {w["key"]}'
            told = want.get(w['key'])
            if told is None:
                found.append({'줄': line, '무엇이': f'{w["설비"]} {w["정비"]} — 계산한 순서표의 「{name}」에 없는 줄이다'})
            for k in ('설비', '정비', '정비 시간') if told else ():
                if w[k] != told[k]:
                    found.append({'줄': line, '무엇이': f'{told["설비"]} {told["정비"]} — {k}: 순서표 {told[k]} · 보고서 {w[k]}'})
            for r in facts['이미 등록된 요청']:
                if r['설비'] in w['설비'] and r['정비'] == w['정비']:
                    found.append({'줄': line, '무엇이': f'{w["설비"]} {w["정비"]} — 이미 등록된 정비 요청 {r["번호"]}과 겹친다'})
    ours = {f'{int(a["asset"][4:])}호기' for a in facts['경보']}
    known = ' '.join([str(a['answer']) for a in facts['답']] + [a['answer'] for a in report['물은 것']] + facts['검토자가 본 자료'])
    numbers = lambda text: set(re.findall(r'\d+\.\d+(?!\d|\s*시간)', text))      # 시간은 순서표에서 코드가 옮긴 값이라 위에서 이미 봤다
    for line, text in facts['줄'].items():
        strange = sorted(set(re.findall(r'\d+호기', text)) - ours)
        if strange:
            found.append({'줄': line, '무엇이': f'그 밤에 경보가 울리지 않은 설비다 — {", ".join(strange)}'})
        lost = sorted(numbers(text) - numbers(known))
        if lost:                                                      # 여러 값으로 계산해 낸 숫자일 수 있어, 틀렸다고 하지 않고 검토자에게 넘긴다
            found.append({'줄': line, '무엇이': f'조사한 답에 없는 숫자다 — {", ".join(lost)}', '따져 볼 것': True})
    return found
