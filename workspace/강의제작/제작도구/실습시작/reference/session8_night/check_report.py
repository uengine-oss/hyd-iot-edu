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
            if w['key'] not in want or any(w[k] != want[w['key']][k] for k in ('설비', '정비', '정비 시간')):
                found.append({'줄': line, '무엇이': '계산한 순서표와 설비 · 정비 · 시간이 다르다'})
            if any(r['설비'] in w['설비'] and r['정비'] == w['정비'] for r in facts['이미 등록된 요청']):
                found.append({'줄': line, '무엇이': '이미 등록된 정비 요청과 겹친다'})
    known = ' '.join([str(a['answer']) for a in facts['답']] + [a['answer'] for a in report['물은 것']] + facts['검토자가 본 자료'])
    numbers = lambda text: set(re.findall(r'\d+\.\d+(?!\d|\s*시간)', text))      # 시간은 순서표에서 코드가 옮긴 값이라 위에서 이미 봤다
    for line, text in facts['줄'].items():
        lost = sorted(numbers(text) - numbers(known))
        if lost:
            found.append({'줄': line, '무엇이': f'조사한 답에도 검토자가 본 자료에도 없는 숫자다 — {", ".join(lost)}'})
    return found
