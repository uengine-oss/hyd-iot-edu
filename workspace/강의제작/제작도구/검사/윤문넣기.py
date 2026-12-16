"""윤문 모델이 돌려준 이론 대본(장 구획만, `### 칸` 없이)을 원래 대본의 뼈대에 되붙인다.
언제: 이론 대본을 윤문 모델에 맡기고(일하는방식 3 — 묶음은 `검사/바깥검토.py`, 보내기는 `검사/아스트라보내기.py`) 돌아온 판을 대본 파일에 넣을 때. 손으로 옮겨 붙이다
  머리 · 표시 줄 · 꼬리가 바뀌거나 장이 밀리지 않게 하려고 쓴다(통합 4 · 5회차 이론에서 두 번 쓴 임시 도구를 정본으로 올림).
명령: <py> workspace/강의제작/제작도구/검사/윤문넣기.py <원래 대본.md> <결과.md> [--쓰기]
      <py> workspace/강의제작/제작도구/검사/윤문넣기.py --자가시험
- 원래 대본의 머리(첫 `# [` 앞) · 구간 줄 · 장 줄 · `>` 표시 줄 · `---` · 꼬리(`# 촬영 본문 끝` 뒤)는 원래대로 두고,
  장마다 표시 줄 사이의 낭독 문단만 결과의 같은 자리 문단으로 바꾼다. 결과가 원래와 같은 판이면 한 글자도 바뀌지 않는다.
- 장 줄 차례나 장 안의 `>` 표시 줄 차례가 결과와 다르면 장 번호를 대며 멈춘다(종료 2).
- 원래 비어 있던 칸(대기 · 제작 표시 뒤)에 결과 문단이 오면 멈춘다(종료 2).
- `> [핵심]` 칸은 여는 문단 하나만 두고, 결과가 둘 이상을 두면 나머지를 `> [풀이]` 앞머리로 옮긴다(풀이 표시가 없으면 만든다).
  결과의 풀이가 비면 `> [풀이]` 줄을 뺀다(풀이가 없는 장은 핵심만).
- 결과에서 마지막 장 뒤의 메모(장 줄 · 구간 줄이 아닌 `#` 머리, `---` 뒤의 글)는 버리지 않고 따로 찍는다.
- --쓰기가 없으면 바뀌는 장 수와 알림만 찍는다.
"""
import re
import sys
from pathlib import Path

SLIDE = re.compile(r'^## \[SLIDE (\d+)(?:~(\d+))?\]')
END = '# 촬영 본문 끝'


class 멈춤(Exception):
    pass


def boundary(line):
    return line.startswith('# ') or line.startswith('## ') or line.strip() == '---'


def paragraphs(lines):
    out, cur = [], []
    for l in lines:
        if l.strip():
            cur.append(l.rstrip())
        elif cur:
            out.append('\n'.join(cur))
            cur = []
    if cur:
        out.append('\n'.join(cur))
    return out


def slots(lines):
    """장 안 줄들을 [(표시 줄 또는 None, [문단…]), …]로 나눈다."""
    res = [(None, [])]
    buf = []
    for l in lines:
        if l.startswith('>'):
            res[-1] = (res[-1][0], paragraphs(buf))
            buf = []
            res.append((l.rstrip(), []))
        else:
            buf.append(l)
    res[-1] = (res[-1][0], paragraphs(buf))
    return res


def blocks(lines, stop=None):
    """[(장 줄 자리, 끝 자리(배타), 장 줄)]"""
    out = []
    n = len(lines) if stop is None else stop
    for i in range(n):
        if SLIDE.match(lines[i]):
            j = i + 1
            while j < n and not boundary(lines[j]):
                j += 1
            out.append((i, j, lines[i].rstrip()))
    return out


def merge(original, result):
    """돌려준다: (새 대본 글, 낭독이 바뀐 장 수, 알림 목록, 결과 꼬리 메모 줄 목록). 맞지 않으면 멈춤."""
    o = original.split('\n')
    r = result.split('\n')
    end = next((i for i, l in enumerate(o) if l.rstrip() == END), None)
    if end is None:
        raise 멈춤(f'원래 대본에 `{END}` 줄이 없다')
    ob = blocks(o, end)
    rb = blocks(r)
    if [b[2] for b in ob] != [b[2] for b in rb]:
        diff = next(((a, b) for a, b in zip([x[2] for x in ob], [x[2] for x in rb]) if a != b), None)
        raise 멈춤((f'장 줄이 다르다: {diff[0]} | {diff[1]}\n' if diff else '') + f'장 수 원래 {len(ob)} · 결과 {len(rb)}')
    tail = [l for l in r[rb[-1][1]:] if l.strip()] if rb else []
    warn = []
    new = list(o)
    for (oi, oj, head), (ri, rj, _) in reversed(list(zip(ob, rb))):
        os_, rs = slots(o[oi + 1:oj]), slots(r[ri + 1:rj])
        if [m for m, _ in os_] != [m for m, _ in rs]:
            raise 멈춤(f'표시 줄 차례가 다르다: {head}\n  원래: {[m for m, _ in os_]}\n  결과: {[m for m, _ in rs]}')
        merged = []
        for (m, op), (_, rp) in zip(os_, rs):
            if not op and rp and m not in ('> [핵심]', '> [풀이]'):
                raise 멈춤(f'원래 비어 있던 칸에 문단이 왔다: {head} {m} {rp[0][:60]}')
            merged.append([m, list(rp)])
        marks = [m for m, _ in merged]
        if '> [핵심]' in marks:
            k = marks.index('> [핵심]')
            if len(merged[k][1]) > 1:
                extra = merged[k][1][1:]
                merged[k][1] = merged[k][1][:1]
                if '> [풀이]' in marks:
                    p = marks.index('> [풀이]')
                    merged[p][1] = extra + merged[p][1]
                else:
                    merged.insert(k + 1, ['> [풀이]', extra])
                warn.append(f'{head[:20]}: 핵심 문단 {len(extra) + 1}개 → 첫 문단만 핵심에 두고 나머지를 풀이로')
        content = ['']
        for m, ps in merged:
            if m == '> [풀이]' and not ps:
                warn.append(f'{head[:20]}: 풀이가 비어 풀이 표시를 뺌')
                continue
            if m is not None:
                content += [m, '']
            for p in ps:
                content += [p, '']
        new[oi + 1:oj] = content
    changed = sum(1 for (oi, oj, _), (ri, rj, _) in zip(ob, rb)
                  if paragraphs([l for l in o[oi + 1:oj] if not l.startswith('>')]) != paragraphs([l for l in r[ri + 1:rj] if not l.startswith('>')]))
    return '\n'.join(new), changed, list(reversed(warn)), tail


def self_test():
    """일부러 깨뜨린 결과가 모두 걸리고, 같은 판은 한 글자도 바뀌지 않는지 본다."""
    script = ('# 제목\n\n## 촬영 전 안내 — 낭독하지 않음\n\n머리 글.\n\n# [도입] 표지\n\n## [SLIDE 01] 표지\n\n> [핵심]\n\n첫 장 낭독.\n\n---\n\n'
              '# [이론] 본문 · 10분\n\n## [SLIDE 02] 본문 장\n\n> [핵심]\n\n둘째 장 핵심.\n\n> [풀이]\n\n둘째 장 풀이.\n\n'
              '## [SLIDE 03] 대기 장\n\n> [핵심]\n\n셋째 장 낭독.\n\n> [대기 10초]\n\n# 촬영 본문 끝\n\n## 제작 확인용 — 낭독하지 않음\n\n근거 줄.\n')
    body = script[script.index('# [도입]'):script.index('# 촬영 본문 끝')]
    fails = []
    out, changed, _, tail = merge(script, body)
    if out != script or changed or tail:
        fails.append('같은 판인데 대본이 바뀌었다')
    out, changed, _, _ = merge(script, body.replace('둘째 장 풀이.', '둘째 장 풀이를 다시 썼다.'))
    if changed != 1 or '둘째 장 풀이를 다시 썼다.' not in out or '머리 글.' not in out or '근거 줄.' not in out:
        fails.append('풀이 한 문단을 바꾼 결과가 그 자리에만 들어가지 않았다')
    out, _, warn, _ = merge(script, body.replace('둘째 장 핵심.', '둘째 장 핵심.\n\n핵심에 붙은 둘째 문단.'))
    if not warn or out.index('핵심에 붙은 둘째 문단.') < out.index('> [풀이]'):
        fails.append('핵심의 둘째 문단이 풀이 앞머리로 옮겨지지 않았다')
    _, _, _, tail = merge(script, body + '\n---\n\n윤문 모델의 메모.\n')
    if tail != ['---', '윤문 모델의 메모.']:
        fails.append(f'결과 꼬리 메모를 따로 내지 않았다 — {tail}')
    for label, bad in (('장 줄 다름', body.replace('[SLIDE 03] 대기 장', '[SLIDE 03] 다른 장')),
                       ('장 빠짐', body[:body.index('## [SLIDE 03]')]),
                       ('표시 줄 차례 다름', body.replace('> [대기 10초]', '> [대기 20초]')),
                       ('빈 칸에 문단', body.replace('> [대기 10초]\n', '> [대기 10초]\n\n대기 칸에 들어간 말.\n'))):
        try:
            merge(script, bad)
            fails.append(f'{label}: 멈추지 않았다')
        except 멈춤:
            pass
    if fails:
        print('윤문넣기 자가시험: 실패', *fails, sep='\n  ')
        sys.exit(1)
    print('윤문넣기 자가시험: 통과 — 같은 판 1 · 바꾼 문단 1 · 핵심 옮김 1 · 꼬리 메모 1 · 깨뜨린 결과 4')


def main():
    if sys.argv[1:] == ['--자가시험']:
        return self_test()
    args = [a for a in sys.argv[1:] if a != '--쓰기']
    if len(args) != 2:
        sys.exit(__doc__)
    src, res = Path(args[0]), Path(args[1])
    try:
        out, changed, warn, tail = merge(src.read_text(encoding='utf-8'), res.read_text(encoding='utf-8'))
    except 멈춤 as e:
        print(f'윤문넣기: {e}')
        sys.exit(2)
    for w in warn:
        print('알림:', w)
    if tail:
        print('--- 결과 꼬리 메모(대본에 넣지 않음) ---')
        print('\n'.join(tail))
    print(f'장 {len(blocks(src.read_text(encoding="utf-8").split(chr(10))))}개 가운데 낭독이 바뀐 장 {changed}개')
    if '--쓰기' in sys.argv:
        src.write_text(out, encoding='utf-8', newline='')
        print('씀:', src)


if __name__ == '__main__':
    main()
