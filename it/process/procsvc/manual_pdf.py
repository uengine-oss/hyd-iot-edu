"""PDF에서 쪽마다 글을 읽는다(pypdf) — 한글 글자표를 채우고, 읽지 못한 글과 표가 있는 쪽을 가린다.

- 한글 글자표: 글꼴을 심지 않은 옛 한글 PDF는 글자를 KSCms-UHC-H(=CP949) 같은 이름의 글자표로 적는다. pypdf 5.1.0은 그 이름들을 몰라 「유온이」를
  「À¯¿ÂÀÌ」로 돌려줬고, 이 서비스는 그 글을 정상으로 받았다. CMAPS가 그 이름을 파이썬이 아는 글자 방식에 잇는다.
- 글꼴 하나의 글자 대응표는 문서에서 한 번만 읽는다. pypdf는 쪽마다 다시 읽어, 글꼴을 심은 한글 PDF 150쪽에 42초가 걸렸다(걸린 시간의 90 %).
- 읽지 못한 글: 글자 대응표가 없는 글꼴의 글, 빈 글자(NUL)와 제어 문자, 라틴 부호만 이어지는 글(깨진 한글). 쪽에 이런 글이 많으면 그 쪽은 깨진 쪽이다.
- 표가 있는 쪽: PDF는 표의 칸이 아니라 글자의 자리만 갖고 있어, 글로 뽑으면 빈칸이 사라진다(「온도 | 55 ℃ | (빈칸) | 운전원」 → 「온도 55 ℃ 운전원」).
  pypdf의 layout 읽기는 실제 한글 PDF에서 낱글자 사이를 벌려 인용을 찾을 수 없게 했다(2026-12-23 잼). 그래서 글은 그대로 읽고 쪽 번호를 알린다.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass

#: PDF 표준 글자표 이름 → 파이썬 글자 방식. 이름 끝의 -H · -V 는 가로쓰기 · 세로쓰기다
CMAPS = {name + way: codec for codec, names in {
    'cp949': ('/KSCms-UHC', '/KSCms-UHC-HW'), 'euc_kr': ('/KSC-EUC', '/KSCpc-EUC'), 'johab': ('/KSC-Johab',),
    'cp932': ('/90ms-RKSJ', '/90msp-RKSJ', '/90pv-RKSJ', '/83pv-RKSJ'), 'euc_jp': ('/EUC',),
    'utf-16-be': ('/UniKS-UTF16', '/UniJIS-UTF16', '/UniJIS2004-UTF16', '/UniGB-UTF16'),
}.items() for name in names for way in ('-H', '-V')}

BROKEN_SHARE = 0.3       # 쪽의 보이는 글자 가운데 읽지 못한 글자가 이만큼이면 깨진 쪽
BROKEN_MIN = 8           # 그보다 적은 글자는 기호 몇 개일 수 있어 깨진 쪽으로 보지 않는다
GRID_LINES = 3           # 세로줄을 이만큼 가로지르는 가로줄이 이만큼이면 표
LATIN_RUN = re.compile('[\u0080-\u00ff]{2,}')      # 강세 붙은 라틴 글자는 한두 글자씩 섞인다 — 이어지면 다른 글자가 깨진 것이다
HANGUL = re.compile('[가-힣]')
UNSEEN = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffd\ud800-\udfff]')      # 보이지 않는 글자와 짝 잃은 글자 — 글로 남기지 않는다


@dataclass(frozen=True)
class Pdf:
    pages: tuple[str, ...]
    broken: tuple[int, ...]          # 글자가 깨진 쪽 번호
    tables: tuple[int, ...]          # 줄로 그린 표가 있는 쪽 번호


def _install():
    """pypdf에 한글 · 일본어 글자표를 더하고, 글꼴의 글자 대응표를 글꼴마다 한 번만 읽게 한다. 고치는 자리가 없으면 여기서 멈춘다(판을 올렸을 때)."""
    from pypdf import _cmap, _page
    read = _page.build_char_map
    if getattr(read, 'once', False):
        return
    _cmap._predefined_cmap.update(CMAPS)

    def build_char_map(font_name, space_width, obj):
        font = obj['/Resources']['/Font'][font_name]
        held = getattr(font, '_hyd_char_map', None)
        if held is None or held[0] != space_width:
            held = (space_width, read(font_name, space_width, obj))
            font._hyd_char_map = held      # 글꼴 객체는 문서(reader)가 갖고 있어 문서와 함께 사라진다
        return held[1]
    build_char_map.once = True
    _page.build_char_map = build_char_map


def _value(font, key):
    value = font.get(key)
    value = value.get_object() if hasattr(value, 'get_object') else value
    return None if type(value).__name__ == 'NullObject' else value


def _unmapped(font) -> bool:
    """글자 번호만 있고 어느 글자인지는 적혀 있지 않은 글꼴 — 화면에는 그려지지만 글로는 읽을 수 없다."""
    if not font or _value(font, '/Subtype') != '/Type0' or _value(font, '/ToUnicode') is not None:
        return False
    from pypdf import _cmap
    name = _value(font, '/Encoding')
    return not isinstance(name, str) or name.startswith('/Identity') or (name not in _cmap._predefined_cmap and '-UCS2-' not in name)


def _is_broken(chunks) -> bool:
    """chunks = [(글, 글꼴)] — 한 쪽을 이루는 글 조각."""
    seen = bad = 0
    for text, font in chunks:
        visible = len(re.sub(r'\s', '', text))
        seen += visible
        # 대응표 없는 글꼴이라도 글자 번호를 유니코드로 적은 문서는 바르게 읽힌다 — 절반 넘게 한글이면 읽은 것이다
        unread = _unmapped(font) and len(HANGUL.findall(text)) * 2 < visible
        bad += visible if unread else min(visible, len(UNSEEN.findall(text)) + sum(len(run) for run in LATIN_RUN.findall(text)))
    return bad >= BROKEN_MIN and bad >= seen * BROKEN_SHARE


class _Lines:
    """쪽에 그려진 가로줄 · 세로줄. 줄 하나가 세로줄 셋 이상을 가로지르는 가로줄이 셋 이상이면 표다(나란한 카드의 테두리는 저마다 세로줄 둘뿐이다)."""

    def __init__(self):
        self.rows, self.columns, self.at = {}, {}, None      # 자리 → [(시작, 끝)]

    def __call__(self, operator, operands, cm, _tm):
        if operator == b're':
            x, y, w, h = map(float, operands)
            for a, b in (((x, y), (x + w, y)), ((x, y + h), (x + w, y + h)), ((x, y), (x, y + h)), ((x + w, y), (x + w, y + h))):
                self.line(cm, a, b)
        elif operator in (b'm', b'l'):
            point = tuple(map(float, operands))
            if operator == b'l' and self.at:
                self.line(cm, self.at, point)
            self.at = point

    def line(self, cm, a, b):
        (x1, y1), (x2, y2) = ((cm[0] * x + cm[2] * y + cm[4], cm[1] * x + cm[3] * y + cm[5]) for x, y in (a, b))
        if abs(y1 - y2) < 1 < abs(x1 - x2):
            self.rows.setdefault(round(y1 / 3), []).append((min(x1, x2), max(x1, x2)))
        elif abs(x1 - x2) < 1 < abs(y1 - y2):
            self.columns.setdefault(round(x1 / 3), []).append((min(y1, y2), max(y1, y2)))

    @staticmethod
    def joined(parts):
        """칸마다 끊어 그린 줄을 한 줄로 잇는다."""
        out = []
        for start, end in sorted(parts):
            if out and start <= out[-1][1] + 3:
                out[-1][1] = max(out[-1][1], end)
            else:
                out.append([start, end])
        return out

    @property
    def grid(self) -> bool:
        columns = [(x * 3, self.joined(parts)) for x, parts in self.columns.items()]
        crossed = 0
        for at, parts in self.rows.items():
            y = at * 3
            met = [x for x, spans in columns if any(low - 4 <= y <= high + 4 for low, high in spans)]
            crossed += any(sum(start - 4 <= x <= end + 4 for x in met) >= GRID_LINES for start, end in self.joined(parts))
        return crossed >= GRID_LINES


def read(raw: bytes, max_pages: int, tell=lambda done, total: None) -> Pdf:
    """PDF 바이트 → 쪽마다의 글. 열 수 없으면 ValueError(학생이 읽을 까닭과 할 일). tell(읽은 쪽, 전체 쪽)은 한 쪽을 읽을 때마다 부른다."""
    import pypdf
    _install()

    def unreadable():
        # 손상 · 내려받다 만 파일 · 지원하지 않는 구조. pypdf 는 깨진 구조에서 PyPdfError 밖의 예외(KeyError('/Kids') · AttributeError · TypeError …)도
        # 내므로(2026-11 실측 — 300번 중 29번이 학생 문장 없이 404 · 500) 모두 같은 문장으로 거절하고, 파서의 원문은 원인 체인에 둔다
        return ValueError('PDF를 열 수 없습니다. 파일이 손상됐거나 끝까지 받지 못한 파일입니다. 원본 PDF를 다시 받아 올리세요.')
    try:
        reader = pypdf.PdfReader(io.BytesIO(raw))
        encrypted = reader.is_encrypted
        count = 0 if encrypted else len(reader.pages)
    except Exception as exc:  # noqa: BLE001 — 위와 같은 까닭
        raise unreadable() from exc
    if encrypted:
        raise ValueError('암호가 걸린 PDF입니다. 암호를 푼 PDF로 다시 저장해 올리세요.')
    if not count:
        raise unreadable()
    if count > max_pages:
        raise ValueError(f'PDF가 {count:,}쪽입니다. {max_pages}쪽까지 읽습니다. 필요한 장만 PDF로 나눠 저장해 올리세요.')
    pages, broken, tables = [], [], []
    tell(0, count)
    try:
        for number, page in enumerate(reader.pages, 1):
            lines, chunks = _Lines(), []
            text = page.extract_text(visitor_operand_before=lines, visitor_text=lambda t, _cm, _tm, font, _size: chunks.append((t, font))) or ''
            pages.append(UNSEEN.sub('', text))
            if _is_broken(chunks):
                broken.append(number)
            if lines.grid and text.strip():
                tables.append(number)
            tell(number, count)
    except Exception as exc:  # noqa: BLE001 — 위와 같은 까닭
        raise unreadable() from exc
    return Pdf(tuple(pages), tuple(broken), tuple(tables))
