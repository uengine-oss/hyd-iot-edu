"""문서 · 표 읽기와 쓰기 — 누가 해도 결과가 같은 일만 한다. 미리 만들어 둔 코드 — 고치지 않는다.

- 문서 목록(data/document_list.csv)과 매뉴얼 글을 읽는다.
- app/features/의 표는 맨 위 # 줄(칸 뜻)을 건너뛰고 읽는다. 넣을 수 없는 줄은 버리지 않고 그 파일:줄을 짚어 알린다(Stop).
- 근거 문장이 원문에 글자 그대로 있는지 본다(번호 · 줄머리 표시와 띄어쓰기 차이만 무시한다).
- 두 판을 절마다 견준다(절은 「## 」로 시작하는 줄 아래 글).
"""
from pathlib import Path
import csv
import io
import json
import re

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data'
FEATURES = ROOT / 'app' / 'features'
OUTPUT = ROOT / 'output'


class Stop(Exception):
    """읽거나 넣을 수 없는 곳 — problems는 (자리, 까닭) 목록."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__('; '.join(f'{at} — {what}' for at, what in self.problems))


def rel(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def read_text(path):
    path = Path(path)
    if not path.exists():
        raise Stop([(rel(path), '파일이 없습니다')])
    text = path.read_bytes().decode('utf-8-sig', errors='replace')
    if '�' in text:
        raise Stop([(rel(path), 'UTF-8로 읽지 못한 글자가 있습니다 — 파일을 UTF-8로 다시 저장합니다')])
    return text


def table(path, required=()):
    """CSV 하나 — 맨 위 # 줄을 건너뛰고 [(줄 번호, 줄 dict)]를 돌려준다. 칸이 모자라면 멈춘다."""
    text = read_text(path)
    lines = text.splitlines()
    skip = 0
    while skip < len(lines) and lines[skip].lstrip().startswith('#'):
        skip += 1
    reader = csv.reader(io.StringIO('\n'.join(lines[skip:])))
    rows = list(reader)
    if not rows:
        return []
    head = [h.strip() for h in rows[0]]
    missing = [c for c in required if c not in head]
    if missing:
        raise Stop([(f'{rel(path)}:{skip + 1}', f'머리 줄에 없는 열이 있습니다: {", ".join(missing)}')])
    out = []
    for n, row in enumerate(rows[1:], skip + 2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) > len(head):
            raise Stop([(f'{rel(path)}:{n}', f'이 줄은 값이 {len(row)}개인데 머리 줄의 열은 {len(head)}개입니다 — 글에 쉼표가 있으면 그 값을 따옴표로 감쌉니다')])
        out.append((n, {h: (row[i].strip() if i < len(row) else '') for i, h in enumerate(head)}))
    return out


def write_table(path, columns, rows):
    """줄 dict 목록을 CSV로 — columns에 없는 키는 뒤에 붙인다."""
    keys = list(columns)
    for row in rows:
        for k in row:
            if k not in keys:
                keys.append(k)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(keys)
    for row in rows:
        w.writerow([row.get(k, '') if not isinstance(row.get(k), (list, dict)) else json.dumps(row.get(k), ensure_ascii=False) for k in keys])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(buf.getvalue(), encoding='utf-8', newline='')


def document_list():
    """문서 목록 — [줄 dict](문서_번호 · 제목 · 판 · 시행일 · 상태 · 파일)."""
    return [r for _, r in table(DATA / 'document_list.csv', ('문서_번호', '판', '상태', '파일'))]


def document_text(file):
    """data/ 안 경로(문서 목록의 파일 칸)의 글."""
    return read_text(DATA / file)


def squash(text):
    """견줄 때 쓰는 글 — 줄머리 표시(#, 1., -, |)와 띄어쓰기 차이를 없앤다."""
    text = re.sub(r'(?m)^\s*(#+|\d+\.|-|\|)\s*', '', str(text))
    return re.sub(r'\s+', '', text.replace('|', ''))


def quoted(sentence, text):
    """근거 문장이 원문에 글자 그대로 있나 — 빈 근거는 None(볼 것 없음)."""
    if not str(sentence).strip():
        return None
    return squash(sentence) in squash(text)


def sections(text):
    """[(절 머리 줄, 절 글)] — 「## 」로 시작하는 줄마다 한 절(그 아래 ### 줄은 그 절에 든다). 첫 ## 앞 글은 머리말로 둔다."""
    out, title, body = [], '머리말', []
    for line in text.splitlines():
        if line.startswith('## '):
            if title != '머리말' or ''.join(body).strip():
                out.append((title, '\n'.join(body).strip()))
            title, body = line[3:].strip(), []
        else:
            body.append(line)
    out.append((title, '\n'.join(body).strip()))
    return out


def compare(old_text, new_text):
    """두 판을 절마다 견준다 — [(절 머리, '같음' · '바뀜' · '새로' · '빠짐', 옛 글, 새 글)]."""
    old, new = dict(sections(old_text)), dict(sections(new_text))
    out = []
    for title, body in sections(new_text):
        if title not in old:
            out.append((title, '새로', '', body))
        else:
            out.append((title, '같음' if old[title] == body else '바뀜', old[title], body))
    out += [(title, '빠짐', body, '') for title, body in sections(old_text) if title not in new]
    return out


def read_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='')
