"""이미 있는 양식(.hwpx · .docx)의 빈칸을 채운다. 양식의 글과 모양은 건드리지 않는다."""
import re
from pathlib import Path

from common import Stop

MARK = re.compile(r'\{\{\s*([^{}]+?)\s*\}\}')


def place(t, r, c):
    return f'표{t} {r}행 {c}열'


class WordForm:
    def __init__(self, path):
        from docx import Document
        self.doc = Document(path)
        self.cells = {}
        for t, table in enumerate(self.doc.tables, 1):
            seen = set()
            for r, row in enumerate(table.rows, 1):
                for c, cell in enumerate(row.cells, 1):
                    if cell._tc not in seen:                    # 합쳐진 칸은 한 번만
                        seen.add(cell._tc)
                        self.cells[place(t, r, c)] = cell
        self.fields = {}

    def text(self, cell):
        return cell.text.strip()

    def paragraphs(self):
        yield from self.doc.paragraphs
        for cell in self.cells.values():
            yield from cell.paragraphs

    def write(self, cell, value):
        """칸에 이미 정해 둔 글자 모양을 그대로 쓴다."""
        first, *rest = str(value).split('\n')
        p = cell.paragraphs[0]
        if p.runs:
            p.runs[0].text = first
            for r in p.runs[1:]:
                r.text = ''
        else:
            p.add_run(first)
        for line in rest:
            q = cell.add_paragraph(style=p.style)
            q.alignment = p.alignment
            q.add_run(line)

    def replace(self, p, values):
        """{{이름}}이 여러 조각으로 나뉘어 있어도 첫 조각의 모양으로 바꾼다."""
        text = p.text
        if not MARK.search(text):
            return
        done = MARK.sub(lambda m: str(values.get(m[1], m[0])), text)
        if done != text:
            p.runs[0].text = done
            for r in p.runs[1:]:
                r.text = ''

    def save(self, target):
        self.doc.save(target)


class HangulForm:
    def __init__(self, path):
        from hwpx import HwpxDocument
        self.doc = HwpxDocument.open(path)
        self.cells = {}
        tables = [t for p in self.doc.paragraphs for t in p.tables]
        for t, table in enumerate(tables, 1):
            for r in range(table.row_count):
                for c in range(table.column_count):
                    cell = table.cell(r, c)
                    if tuple(cell.address) == (r, c):           # 합쳐진 칸은 한 번만
                        self.cells[place(t, r + 1, c + 1)] = cell
        self.fields = {f.name: f for f in self.doc.fields.all() if getattr(f, 'name', None)} if callable(getattr(self.doc.fields, 'all', None)) else {}

    def text(self, cell):
        return (cell.text or '').strip()

    def paragraphs(self):
        yield from self.doc.paragraphs
        for cell in self.cells.values():
            yield from cell.paragraphs

    def write(self, cell, value):
        cell.set_text(str(value), preserve_format=True, split_paragraphs=True)

    def replace(self, p, values):
        text = p.text or ''
        if MARK.search(text):
            done = MARK.sub(lambda m: str(values.get(m[1], m[0])), text)
            if done != text:
                p.set_text_preserving_runs(done)

    def save(self, target):
        self.doc.reset_caret()
        self.doc.save(target)


def open_form(path):
    kind = Path(path).suffix.lower()
    if kind == '.hwp':
        raise Stop('.hwp는 바로 채울 수 없습니다. 한글에서 열어 「다른 이름으로 저장」으로 .hwpx로 바꾼 뒤 다시 합니다.')
    if kind not in ('.hwpx', '.docx'):
        raise Stop('양식은 .hwpx나 .docx 파일이어야 합니다.')
    return HangulForm(path) if kind == '.hwpx' else WordForm(path)


def look(path):
    """양식에 어떤 칸이 있고 어디가 비었는지 보여 준다."""
    form, table = open_form(path), None
    blank = 0
    for at, cell in form.cells.items():
        t, row, _ = at.split()
        if t != table:
            table = t
            print(f'\n[{t}]')
        text = form.text(cell)
        blank += not text
        print(f'  {row} {at.split()[2]}: {text.replace(chr(10), " / ")[:60] if text else "(빈칸)"}')
    marks = dict.fromkeys(m for p in form.paragraphs() for m in MARK.findall(p.text or ''))
    if marks:
        print('\n[글 속에서 채울 이름] ' + ' · '.join(marks))
    if form.fields:
        print('\n[누름틀] ' + ' · '.join(form.fields))
    sample = ', '.join(f'"{x}": "…"' for x in [next((a for a, c in form.cells.items() if not form.text(c)), '표1 1행 2열')] + list(marks)[:1])
    print(f'\n빈칸 {blank}개. 채울 것은 {{{sample}}} 꼴로 적습니다.')


def crowded(values):
    """여러 가지를 한 줄에 이어 적은 칸 — 결재하는 사람이 한 덩어리로 읽게 된다. 「~다 · ~요」로 끝나는 글(자기소개서 같은 것)은 문단이라 그대로 둔다."""
    out = []
    for spot, text in values.items():
        for line in str(text).split('\n'):
            parts = [x for x in re.split(r'[.;]\s+', line.strip(' .')) if x]
            if len(line) > 90 and len(parts) > 2 and sum(x[-1] in '다요죠까' for x in parts) < len(parts) / 2:
                out.append(f'「{spot}」 — 여러 가지를 한 줄에 이어 적었습니다({len(line)}글자). 한 가지를 한 줄에 적고 사이에 줄바꿈(\\n)을 넣습니다. 「{line[:30]}…」')
    return out


def fill(path, values, target):
    """걸린 곳과, 아직 빈 곳을 돌려준다. 이미 글이 있는 칸은 덮어쓰지 않는다."""
    if Path(path).resolve() == Path(target).resolve():
        raise Stop('양식 파일에 덮어쓰지 않습니다. 결과 이름을 다르게 적습니다.')
    if Path(path).suffix.lower() != Path(target).suffix.lower():
        raise Stop(f'양식과 같은 종류로 저장합니다: {Path(path).suffix}')
    form, errors = open_form(path), []
    marks = {m for p in form.paragraphs() for m in MARK.findall(p.text or '')}
    for name, value in values.items():
        if name in form.cells:
            now = form.text(form.cells[name])
            if now and not MARK.search(now):
                errors.append(f'{name} — 이미 「{now[:20]}」이라고 적힌 칸입니다. 양식의 글은 바꾸지 않습니다.')
        elif name not in marks and name not in form.fields:
            errors.append(f'{name} — 양식에 이런 칸이 없습니다. read로 칸 이름을 봅니다.')
        if not str(value).strip():
            errors.append(f'{name} — 채울 말이 비어 있습니다. 모르는 칸은 아예 적지 않습니다.')
    if errors:
        return errors, []
    for p in list(form.paragraphs()):
        form.replace(p, values)
    for name, value in values.items():
        if name in form.cells:
            form.write(form.cells[name], value)
        elif name in form.fields:
            form.doc.fields.fill(name, str(value))
    form.save(target)
    again = open_form(target)
    left = [f'{at}' + (f' (왼쪽 칸: {again.text(again.cells[beside])[:16]})' if (beside := re.sub(r'(\d+)열', lambda m: f'{int(m[1]) - 1}열', at)) in again.cells and again.text(again.cells[beside]) else '')
            for at, cell in again.cells.items() if not again.text(cell)]
    left += [f'{{{{{m}}}}}' for m in dict.fromkeys(m for p in again.paragraphs() for m in MARK.findall(p.text or ''))]
    return [], left
