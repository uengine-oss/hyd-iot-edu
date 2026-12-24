"""웹 VS Code 실습 대본의 표에서 큐 JSON을 만든다. 큐 JSON은 손으로 고치지 않고 대본을 고친 뒤 이 도구로 다시 만든다.
언제: 실습 대본(코딩 랩 영상)의 발화를 고친 뒤 · 음성 견적과 녹화 전에.
사용: <py> 큐만들기.py <대본.md> <큐 파일 이름(이 폴더)> [--목소리 <음성 ID>]
- 대본의 `# 촬영 본문 끝` 앞에 있는 표 줄 `| <큐 id> | 발화 | 조작 |`이 큐 하나이고, 글은 발화 칸 그대로다(큐 id 꼴은 `<영문 접두><장 2자리><번호 2자리>`, 예: wv0601).
- 구간(segment)은 녹화 모듈 파일 이름 `<접두>-<장 2자리>.mjs`이다. 장은 그 표가 놓인 절 제목 `## <장 번호>. …`의 번호다 — 음성을 다시 쓰려고 앞 판 id를 지닌 채
  다른 장으로 옮긴 큐가 있어 큐 id의 장 자리로 가르지 않는다(예: 06-2 4장의 wo0395). 한 장을 둘 이상의 구간으로 찍으면, 새 구간을 여는 큐 id를 대본의 `# 촬영 본문 끝` 아래
  한 줄 `구간 나눔: <큐 id> <큐 id> …`에 적는다(대본이 이 값의 한 곳이다 — 명령에 손으로 옮겨 치지 않는다). 그 장의 구간은 차례로 `<접두>-<장>a.mjs` · `b` · `c`가 된다
  (예: Codex 요청과 그 답 보기를 나눠 찍는 장 — 촬영준비 길 9). 녹화하다 중간에 끼워 찍어 글자가 차례와 다른 구간은 `ib0916=g`처럼 글자를 함께 적는다 —
  그 구간은 `<접두>-<장>g`가 되고, 나머지는 그 구간이 없는 것처럼 a · b · c로 이어진다(찍은 take와 단계표의 이름이 그대로 맞는다).
- 목소리는 영상 V-4가 정한다. 큐 파일이 이미 있으면 그 파일의 목소리를 그대로 쓴다(한 편 안에서는 목소리가 하나여야 한다). 새 편은 지금 계정의 목소리이고,
  그 계정의 키가 없어 옛 계정 목소리로 사는 새 편만 --목소리로 준다. 이미 있는 큐 파일과 다른 --목소리를 주면 멈춘다 — 편의 목소리를 바꾸면 음성을 전부 다시 사야 하기 때문이다.
- read_as: 「DB」는 음성에 「디비」로 보낸다(포털 voice.py 머리말 — 끊어 읽는 목소리).
- 조작 칸이 「<구절>」에서 하라고 적은 구절이 그 큐의 발화에 없으면 멈춘다 — 말을 고치다 조작 신호 구절을 지우면 녹화 모듈이 그 자리를 못 찾기 때문이다.
- 큐 id가 겹치거나, 발화가 비었거나, 절 제목에 장 번호가 없거나, 구간 나눔의 큐가 대본에 없거나, 대본에 구간 나눔 줄이 없는데 지금 큐 파일은 장을 나눠 두었으면
  그 자리를 대며 멈춘다.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VOICE_NOW, MODEL = '1PdAOcPlPTz12RwMyFVp', 'eleven_v4'      # 지금 계정의 강사 목소리(강의 README 「이 강의」 영상 줄)
READ_AS = {'DB': '디비', 'db': '디비', 'Neo4j': '네오포제이', 'make-document': '메이크 다큐먼트'}  # make-document: 목소리가 줄표를 「대시」로 읽거나 「메이크 디스 문서」로 뭉갬(7회차, 큐듣기) · Neo4j: 사용자 2026-11-30 「네오포제이로」(목소리가 「네오포지」로 읽음)
CHAPTER = re.compile(r'^## (\d+)\. ')
ROW = re.compile(r'^\|\s*([a-z]+)(\d{2})(\d{2})\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$')


def opt_values(args, name, many=False):
    out = []
    while name in args:
        i = args.index(name)
        if i + 1 >= len(args):
            sys.exit(f'{name} 뒤에 값이 없다')
        out.append(args[i + 1]); del args[i:i + 2]
        if not many:
            break
    return out


def 큐목록(src, old=None, name=''):
    """대본 → [{id, segment, text, op, chapter}](chapter는 큐가 놓인 `## N. …` 줄의 글). 흐름html.py도 이것으로 구간마다 대본의 말을 싣는다.
    old · name은 지금 큐 파일(있으면)과 그 이름 — 구간 나눔 줄이 없는데 그 파일이 장을 나눠 두었으면 멈추는 데만 쓴다."""
    src = Path(src)
    text_all = src.read_text(encoding='utf-8')
    if '# 촬영 본문 끝' not in text_all:
        sys.exit(f'{src}: `# 촬영 본문 끝` 줄이 없다')
    body, tail = text_all.split('# 촬영 본문 끝', 1)
    split_lines = [l for l in tail.splitlines() if l.startswith('구간 나눔:')]
    if len(split_lines) > 1:
        sys.exit(f'{src}: `구간 나눔:` 줄이 둘 이상이다')
    named = dict(x.split('=', 1) if '=' in x else (x, '') for x in (split_lines[0].split(':', 1)[1].split() if split_lines else []))      # 나눔 큐 id → 정해 둔 구간 글자(없으면 차례대로)
    splits = set(named)
    if wrong := [f'{k}={v}' for k, v in named.items() if v and not re.fullmatch('[a-z]', v)]:
        sys.exit(f'{src}: 구간 나눔의 글자는 영어 소문자 하나다 — {", ".join(wrong)}')
    if not split_lines and old and any(c['segment'][:-4][-1].isalpha() for c in old['cues']):
        sys.exit(f'{src}: 대본에 `구간 나눔:` 줄이 없는데 지금 {name}은 장을 구간으로 나눠 두었다 — 나눔을 대본에 적는다')
    rows, seen, ch, head, bad = [], set(), None, '', []      # rows = (접두, 장, 큐 id, 발화, 조작, 장 제목)
    for n, line in enumerate(body.splitlines(), 1):
        if line.startswith('## '):
            h = CHAPTER.match(line)
            ch, head = (f'{int(h.group(1)):02}' if h else None), line[3:].strip()
        m = ROW.match(line)
        if not m:
            continue
        pre, text = m.group(1), m.group(4)
        cid = pre + m.group(2) + m.group(3)
        if cid in seen:
            sys.exit(f'{src}:{n}: 큐 id가 겹친다 — {cid}')
        if not text:
            sys.exit(f'{src}:{n}: 발화가 비었다 — {cid}')
        if ch is None:
            sys.exit(f'{src}:{n}: 큐가 놓인 절 제목이 `## <장 번호>. …` 꼴이 아니다 — {cid}')
        seen.add(cid)
        rows.append((pre, ch, cid, text, m.group(5), head))
        bad += [f'{src}:{n}: {cid} 조작 칸의 신호 「{ph}」가 발화에 없다' for ph in re.findall(r'「([^」]+)」에서', m.group(5)) if ph not in text]
    if bad:
        sys.exit('\n'.join(bad))
    cues = []
    part = {}      # 장 → 지금 구간 글자(나눔이 있는 장만)
    split_ch = {r[1] for r in rows if r[2] in splits}
    for pre, ch, cid, text, op, head in rows:
        if ch in split_ch:
            last, now = part.get(ch, (None, None))      # (차례대로 센 마지막 글자, 지금 구간 글자)
            if named.get(cid):
                now = named[cid]
            elif last is None or cid in splits:
                last = now = chr(ord(last) + 1) if last else 'a'
            part[ch] = last, now
            seg = f'{pre}-{ch}{now}.mjs'
        else:
            seg = f'{pre}-{ch}.mjs'
        cues.append({'id': cid, 'segment': seg, 'text': text, 'op': op, 'chapter': head})
    if not cues:
        sys.exit(f'{src}: 큐 표 줄이 없다')
    given = {f'{pre}-{ch}{named[cid]}.mjs' for pre, ch, cid, *_ in rows if named.get(cid)}
    opened = [c['segment'] for i, c in enumerate(cues) if i == 0 or cues[i - 1]['segment'] != c['segment'] or c['id'] in splits]
    if twice := sorted(x for x in given if opened.count(x) > 1):
        sys.exit(f'{src}: 구간 나눔에 적은 글자가 차례대로 센 글자와 겹친다 — {", ".join(twice)}')
    missing = sorted(splits - seen)
    if missing:
        sys.exit(f'{src}: 구간 나눔의 큐가 대본에 없다 — {", ".join(missing)}')
    return cues


def main(argv):
    args = list(argv)
    given_voice = (opt_values(args, '--목소리') or [None])[0]
    if len(args) != 2 or any(a.startswith('--') for a in args):
        sys.exit(__doc__.split('\n')[2] + ('\n--나눔은 없앴다 — 구간 나눔은 대본의 `구간 나눔:` 줄에 적는다' if '--나눔' in args else ''))
    src, name = Path(args[0]), args[1]
    out = HERE / name
    old = json.loads(out.read_text(encoding='utf-8')) if out.exists() else None
    if old and given_voice and given_voice != old['voice_id']:
        sys.exit(f'{out.name}: 이 편의 목소리는 {old["voice_id"]}인데 --목소리 {given_voice}를 받았다 — 편 안에서 목소리를 바꾸지 않는다(영상 V-4)')
    voice = old['voice_id'] if old else (given_voice or VOICE_NOW)
    cues = [{k: c[k] for k in ('id', 'segment', 'text')} for c in 큐목록(src, old, out.name)]
    data = {'voice_id': voice, 'model_id': MODEL, 'read_as': READ_AS, 'cues': cues}
    with open(out, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    segs = {}
    for c in cues:
        segs[c['segment']] = segs.get(c['segment'], 0) + 1
    print(f'{out.name}: 큐 {len(cues)}개 · 구간 {len(segs)}개 · 목소리 {voice}')
    print(' · '.join(f'{k} {v}' for k, v in segs.items()))


if __name__ == '__main__':
    main(sys.argv[1:])
