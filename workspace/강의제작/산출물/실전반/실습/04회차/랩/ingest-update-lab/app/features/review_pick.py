"""사람이 볼 줄을 고르는 기능 — python run.py pick이 pick_rows(rows, links, quotes)를 부른다.

볼 것 기준: 틀렸을 때 위험한 줄 — 근거 문장이 원문에서 안 찾아진 것, 못 이었거나 새로 세운 이름이 든 것,
적용 대상이나 완화 · 근본이 「매뉴얼에 없음」이라 어느 고장에 어떻게 이을지 모르는 SOP의 그 두 항목 줄(그대로 넣으면 고장 유형에서 그 조치를 찾아가지 못한다),
안전 조건과 금지 사항은 「매뉴얼에 없음」인 줄까지 모두(하나만 잘못 적혀도 사람이 다칠 수 있다 — 빠진 말이나 뒤집힌 뜻은 낱말을 견주는 일로 다 잡히지 않는다),
그 밖의 항목은 근거 문장과 견줘 부정(않는다 · 금지)이 달라졌거나 근거 문장에 없는 숫자 · 단위가 든 것(부정이나 숫자가 들기만 한 줄은 절반 가까이라 고르는 뜻이 없다)
— 그리고 나머지에서 무작위로 몇 줄(나머지가 괜찮은지 보려고). 줄마다 고른 까닭을 붙인다.
"""
import random
import re

NEGATIVE = re.compile(r'않|금지|말고|없으면|없이')
VALUE = re.compile(r'\d+(?:[.,]\d+)?\s*(?:%|℃|°C|분|시간|h\b|bar|mm/s|l/min|µm|L\b|명|개)?')      # 숫자와 붙은 단위
SAMPLE = 5


def values(text):
    return {v.replace(' ', '') for v in VALUE.findall(text)}


def pick_rows(rows, links, quotes):
    loose = {l['줄'] for l in links if l['방법'] in ('남김', '새로')}
    unsure = {r['SOP'] for r in rows if r['항목'] in ('적용_대상', '완화_근본') and r['내용'].startswith('매뉴얼에 없음')}
    picked, rest = [], []
    for row in rows:
        why = []
        if quotes.get(row['줄']) is False:
            why.append('근거 문장이 원문에 없음')
        if row['줄'] in loose:
            why.append('못 이었거나 새로 세운 이름')
        if row['SOP'] in unsure and row['항목'] in ('적용_대상', '완화_근본'):
            why.append('어느 고장에 어떻게 이을지 모름')
        if row['항목'] in ('안전_조건', '금지_사항'):
            why.append(row['항목'].replace('_', ' '))
        if row['근거_문장'] and bool(NEGATIVE.search(row['내용'])) != bool(NEGATIVE.search(row['근거_문장'])):
            why.append('근거 문장과 부정이 다름')
        if row['근거_문장'] and values(row['내용']) - values(row['근거_문장']):
            why.append('근거 문장에 없는 숫자')
        (picked if why else rest).append((row, why))
    chooser = random.Random(4)
    extra = chooser.sample(rest, min(SAMPLE, len(rest)))
    return [{'줄': r['줄'], '까닭': ' · '.join(w)} for r, w in picked] + [{'줄': r['줄'], '까닭': '나머지에서 무작위로'} for r, _ in extra]
