"""조치 검토 결과 — 경보 하나의 판정을 그 답을 받아 쓰는 사람이 읽는 한 장으로 옮긴다(제공 — 고치지 않는다).
판정 · 이유 · 출처 · 비교값 · 담당 역할은 output/judgement.json과 조치 기준에서 옮기고, 후보마다 추가로 확인할 것은 app/features/action_review.csv에서 읽는다."""
import json

from app.utils import actions as A
from app.utils import rules as R
from app.utils.results import Blank, Stop, cards, note, rel, verdict

COLUMNS = ['경보', '받는_사람', '후보', '추가_확인', '근거']
NOT_APPROVAL = '1순위는 내가 정한 기준으로 맨 앞에 내준 후보이고 실행 승인이 아닙니다. 실행은 SOP의 담당 역할이 승인합니다.'


def rows():
    """action_review.csv의 줄 — 경보 하나 · 받는 사람 하나, 후보마다 한 줄. 꼴이 어긋나면 그 줄을 짚고 멈춘다."""
    found = R.read_rows(A.FEATURES / 'action_review.csv', COLUMNS)
    if not found:
        raise Blank('app/features/action_review.csv에 아직 줄이 없습니다. 고른 경보의 후보마다 한 줄씩 적습니다.')
    for c in ('경보', '받는_사람'):
        empty = next((r for r in found if not r[c]), None)
        if empty:
            raise Stop(f'app/features/action_review.csv:{empty["_line"]}: {c} 칸이 비어 있습니다. 경보 하나를 받는 사람 한 명에게 넘기는 한 장이라 모든 줄에 같은 값을 적습니다.')
        odd = next((r for r in found if r[c] != found[0][c]), None)
        if odd:
            raise Stop(f'app/features/action_review.csv:{odd["_line"]}: {c} 칸이 첫 줄(「{found[0][c]}」)과 다른 「{odd[c]}」입니다. 경보 하나를 받는 사람 한 명에게 넘기는 한 장입니다.')
    for r in found:
        where = f'app/features/action_review.csv:{r["_line"]}'
        if not r['추가_확인']:
            raise Stop(f'{where}: 추가_확인 칸이 비어 있습니다. 받는 사람이 이 후보를 쓰거나 넘기기 전에 확인할 것을 적습니다.')
        R.check_evidence(r['근거'], where)
    return found


def build():
    """검토 결과 dict. judgement.json이 없거나 고른 경보 · 후보가 판정 결과와 맞지 않으면 그 줄을 짚고 멈춘다."""
    path = A.OUTPUT / 'judgement.json'
    if not path.is_file():
        raise Stop('output/judgement.json이 없습니다. 먼저 python run.py write로 판정 결과를 씁니다.')
    judged = json.loads(path.read_text(encoding='utf-8'))
    found = rows()
    alarm, person = found[0]['경보'], found[0]['받는_사람']
    event = next((e for e in judged['events'] if e['id'] == alarm), None)
    if event is None:
        raise Stop(f'app/features/action_review.csv:{found[0]["_line"]}: 경보 「{alarm}」가 output/judgement.json에 없습니다. data/alarms.csv의 경보_ID를 씁니다.')
    by = {j['sop']: j for j in event['candidates']}
    if not by:
        raise Stop(f'app/features/action_review.csv:{found[0]["_line"]}: 경보 {alarm}에는 조치 후보가 없습니다. 후보가 있는 경보를 고릅니다.')
    seen = {}
    for r in found:
        if r['후보'] not in by:
            raise Stop(f'app/features/action_review.csv:{r["_line"]}: 후보 「{r["후보"]}」는 경보 {alarm}의 조치 후보가 아닙니다. 후보: ' + ' · '.join(by))
        if r['후보'] in seen:
            raise Stop(f'app/features/action_review.csv:{r["_line"]}: 후보 「{r["후보"]}」가 {seen[r["후보"]]}줄에도 있습니다. 후보마다 한 줄입니다.')
        seen[r['후보']] = r['_line']
    missing = [s for s in by if s not in seen]
    if missing:
        raise Stop(f'app/features/action_review.csv: 경보 {alarm}의 후보 ' + ' · '.join(missing) + '의 줄이 없습니다. 제외된 후보도 받는 사람이 까닭을 알도록 한 줄씩 적습니다.')
    sops = {s['id']: s for s in A.load()[0]['sops']}

    def readable(text, sop):      # 비교값을 내지 못한 까닭의 칸 이름을 뜻으로 — 「예측_유온_SOP-…_C」 → 「조치 후 예측 유온」
        for column, _, label in R.INPUTS.values():
            text = text.replace(column.format(sop=sop), label)
        return text.replace('값이 없는 칸: ', '값이 비어 있음 — ')
    mine = {r['후보']: r for r in found}
    items = []
    for sop in [*event['order'], *[s for s in by if s not in event['order']]]:
        j, s = by[sop], sops[sop]
        reasons = [f'{h["rule_id"]} {h["result"]} — {h["reason"]}' for h in j['hits']]
        reasons += [f'{u["rule_id"]} {u["result"]} — 값이 빈 입력(' + ' · '.join(R.INPUTS[m][2] for m in u['missing']) + ')이 있어 맞는지 가리지 못함' for u in j['unknown']]
        roles = [t for it in s['items'] if it['item'] == '담당 역할' for t in it['text']]
        items.append({'sop': sop, 'name': s['name'], 'status': j['status'], 'place': event['order'].index(sop) + 1 if sop in event['order'] else None,
                      'reasons': reasons, 'sources': sorted({h['source'] for h in j['hits'] + j['unknown']} | {s['source_section']}),
                      'comparison': None if j['comparison'] is None else j['comparison']['비교값'], 'held_back': j['held_back'], 'not_compared': j['not_compared'] and readable(j['not_compared'], sop),
                      'role': roles, 'check': mine[sop]['추가_확인'], 'evidence': mine[sop]['근거']})
    return {'alarm': alarm, 'asset': event['asset'], 'reader': person, 'top': event['top'], 'decision': judged['decisions'][A.ORDER_POINT],
            'candidates': items, 'note': NOT_APPROVAL}


def markdown(r):
    lines = [f'# 경보 {r["alarm"]} 조치 검토 결과', '', f'- 설비: {r["asset"]}', f'- 받는 사람: {r["reader"]}',
             f'- 1순위: {" · ".join(r["top"]) or "없음"} — {r["note"]}', f'- 1순위로 내준 기준: {r["decision"]}', '']
    for c in r['candidates']:
        lines += [f'## {c["sop"]} {c["name"]} — {c["status"]}' + (f' · 내줄 차례 {c["place"]}' if c['place'] else ''), '',
                  '- 이유: ' + (' / '.join(c['reasons']) or '걸린 규칙 없음'), '- 출처: ' + ' · '.join(c['sources'])]
        if c['comparison'] is not None:
            lines.append(f'- 비교값: {c["comparison"]:.2f}만 원')
        if c['held_back']:
            lines.append('- 1순위로 내주지 않고 뒤에 둔 까닭: ' + c['held_back'])
        if c['not_compared']:
            lines.append('- 비교값을 내지 못한 까닭: ' + c['not_compared'])
        if c['role']:
            lines.append('- 담당 역할(SOP 원문): 「' + ' '.join(c['role']) + '」')
        lines += [f'- 추가로 확인할 것: {c["check"]}', f'- 근거: {c["evidence"]}', '']
    return '\n'.join(lines)


def review(_):
    r = build()
    A.OUTPUT.mkdir(exist_ok=True)
    (A.OUTPUT / 'action_review.json').write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    (A.OUTPUT / 'action_review.md').write_text(markdown(r), encoding='utf-8-sig', newline='\n')
    def state(c):
        return 'bad' if c['status'] == '제외' else 'warn' if c['comparison'] is None else 'ok'

    def badge(c):
        return c['status'] + (' · 비교값 없음' if c['status'] == '허용' and c['comparison'] is None else '') + (f' · 차례 {c["place"]}' if c['place'] else '')

    shown = [{'title': f'{c["sop"]} {c["name"]}', 'badge': badge(c), 'state': state(c), 'icon': state(c),
              'lines': [*([('비교값(만 원)', f'{c["comparison"]:.2f}', '글')] if c['comparison'] is not None else []),
                        ('이유', ' / '.join(c['reasons']) or '걸린 규칙 없음', '글'),
                        *([('1순위로 내주지 않고 뒤에 둔 까닭', c['held_back'], '글')] if c['held_back'] else []),
                        *([('비교값을 내지 못한 까닭', c['not_compared'], '글')] if c['not_compared'] else []),
                        ('출처', ' · '.join(c['sources'])), *([('담당 역할(SOP 원문)', ' '.join(c['role']), '글')] if c['role'] else []),
                        ('추가로 확인할 것', c['check'], '글'), ('근거', c['evidence'], '글')]} for c in r['candidates']]
    return [verdict('ok', f'경보 {r["alarm"]}({r["asset"]})의 조치 검토 결과를 {r["reader"]}에게 넘길 한 장으로 썼습니다.',
                    f'1순위 {" · ".join(r["top"]) or "없음"} — {NOT_APPROVAL}'),
            cards(f'경보 {r["alarm"]} 조치 검토 결과 — 받는 사람: {r["reader"]}', shown, wide=True,
                  note='카드 차례는 내줄 차례이고, 비교값을 내지 못한 후보는 맨 뒤에 둡니다.'),
            note(f'{rel(A.OUTPUT / "action_review.json")}과 {rel(A.OUTPUT / "action_review.md")}를 썼습니다. 받는 사람은 output/action_review.md 한 장을 읽습니다.')]


def check_output(judged, r):
    """구조 검사 — output/action_review.json의 모양만 본다. 경보와 후보 · 판정 · 1순위가 판정 결과와 같은지, 받는 사람과 추가 확인이 비지 않았는지."""
    event = next((e for e in judged['events'] if e['id'] == r.get('alarm')), None)
    if event is None:
        return [f'output/action_review.json: 경보 {r.get("alarm")}가 output/judgement.json에 없습니다.']
    errors = []
    want = {j['sop']: j['status'] for j in event['candidates']}
    got = {c['sop']: c['status'] for c in r.get('candidates', [])}
    if set(got) != set(want):
        errors.append(f'output/action_review.json: 경보 {event["id"]}의 후보 {sorted(got)}가 판정 결과의 후보 {sorted(want)}와 다릅니다.')
    for sop in sorted(set(got) & set(want)):
        if got[sop] != want[sop]:
            errors.append(f'output/action_review.json: 경보 {event["id"]} {sop}의 판정 「{got[sop]}」이 판정 결과 「{want[sop]}」와 다릅니다.')
    for c in r.get('candidates', []):
        if not str(c.get('check', '')).strip():
            errors.append(f'output/action_review.json: 경보 {event["id"]} {c["sop"]}의 추가로 확인할 것이 비어 있습니다.')
    if r.get('top') != event['top']:
        errors.append(f'output/action_review.json: 1순위 {r.get("top")}가 판정 결과의 1순위 {event["top"]}와 다릅니다.')
    if not str(r.get('reader', '')).strip():
        errors.append('output/action_review.json: 받는 사람이 비어 있습니다.')
    return errors
