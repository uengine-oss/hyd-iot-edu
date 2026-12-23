"""Immutable manual originals and extraction coordinates, separate from graph commit.

The archive is tenant scoped. A filename never identifies a document. Uploading a
revision requires an existing document UUID; a new upload creates a new document.
PDF coordinates refer to extracted text, not visual bounding boxes or OCR truth.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4


MAX_BYTES = 30 * 1024 * 1024
MAX_PAGES = 500
MAX_CHARS = 2_000_000          # 글자 수 한도: 500쪽을 빽빽하게 채운 문서만큼. AI는 8만 자씩 나눠 읽는다(manual_segments) — 글 파일에는 쪽수 한도가 없어 글자로 잰다
LIMITS = f'{MAX_PAGES}쪽 · 30 MB까지'
OPENING_LINES, OPENING_WIDTH = 6, 90          # 올린 직후 보여 주는 읽은 글의 첫 부분


def _hash(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Extraction:
    pages: tuple[str, ...]
    extractor: str
    media_type: str
    warnings: tuple[str, ...] = ()
    status: str = 'READY'
    table_pages: tuple[int, ...] = ()


PRIVATE_USE = re.compile('[-]')


def normalize_glyphs(text: str) -> str:
    """A094 (real Daikin manual): symbol-font bullets come out of pypdf as private-use code points (U+F06C …) that carry
    no text, are invisible to a reader and get dropped from an agent's quote — which then fails the exact-citation
    contract and costs a correction round. They become a visible bullet at archive time, so anchors are deterministic
    on what the agent actually reads. text-v2 of the extractor; a replayed source keeps its old extraction by design."""
    return PRIVATE_USE.sub('•', text)


def text_missing_pages(pages) -> list[int]:
    """1-based numbers of the pages whose extracted text is empty (a picture-only page, a blank page or a scanned page)."""
    return [i for i, page in enumerate(pages, 1) if not (page['text'] if isinstance(page, dict) else page).strip()]


def status_of(empty: list[int], total: int) -> str:
    """P13 (2026-10-23 검수): a PDF with some text-less pages used to be OCR_REQUIRED as a whole, which switched off agent
    extraction and loading with no way to finish (manuals often carry picture-only pages). Now only a document with no text
    at all needs OCR first; the text-less pages of any other document are marked (text_missing_pages, the warning, the
    review notes) and the rest is extracted and reviewed — those pages have nothing a citation could point at, so their
    content is never loaded, and the reviewer sees which pages to check against the original PDF."""
    return 'OCR_REQUIRED' if total and len(empty) == total else 'READY'


def empty_page_warning(empty: list[int], total: int) -> str:
    if total and len(empty) == total:
        return SCANNED
    return (f"글자가 없는 쪽({page_list(empty)}): 그림이나 스캔한 쪽, 빈 쪽입니다. 이 쪽의 내용은 AI가 읽지 못합니다. 원본 PDF에서 직접 확인하고, "
            "글자가 있는 스캔이면 글자 인식(OCR)한 PDF로 다시 올리세요.")


SCANNED = '이 PDF에는 읽을 글자가 없습니다(스캔한 PDF로 보입니다). 글자 인식(OCR)한 PDF로 다시 올리세요.'


def page_list(pages) -> str:
    """[2, 5, 6, 7] → '2 · 5–7쪽'."""
    runs = []
    for page in pages:
        if runs and page == runs[-1][1] + 1:
            runs[-1][1] = page
        else:
            runs.append([page, page])
    return ' · '.join(str(a) if a == b else f'{a}–{b}' for a, b in runs) + '쪽'


def table_page_warning(pages) -> str:
    return (f"표가 있는 쪽({page_list(pages)}): 표의 빈칸은 글로 읽을 때 사라져, 값이 옆 칸의 것으로 읽힐 수 있습니다. 이 쪽에서 뽑은 내용은 원본 PDF의 표와 "
            "비교하세요.")


#: 읽지 않는 파일: 확장자 → (부르는 이름, PDF로 만드는 법). 이 표에 없는 확장자는 받는 형식만 말한다
OTHER_FORMATS = {
    **dict.fromkeys(('.hwp', '.hwpx'), ('한글 문서', '한글에서 PDF로 저장해')),
    **dict.fromkeys(('.doc', '.docx', '.rtf', '.odt'), ('워드 문서', '워드에서 PDF로 저장해')),
    **dict.fromkeys(('.xls', '.xlsx', '.xlsm', '.ods', '.csv'), ('엑셀 문서', '엑셀에서 필요한 시트를 PDF로 저장해')),
    **dict.fromkeys(('.ppt', '.pptx', '.odp'), ('파워포인트 문서', '파워포인트에서 PDF로 저장해')),
    **dict.fromkeys(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tif', '.tiff', '.webp', '.heic'), ('그림 파일', '글자 인식(OCR)한 PDF로 만들어')),
}


def format_refusal(suffix: str) -> str:
    """읽지 않는 형식의 까닭과 할 일 — 그 파일에 맞게."""
    if suffix in OTHER_FORMATS:
        what, how = OTHER_FORMATS[suffix]
        return f'{what}({suffix})는 읽지 않습니다. {how} 올리세요({LIMITS}).'
    return f"{f'{suffix} 파일은' if suffix else '이름에 확장자가 없는 파일은'} 읽지 않습니다. PDF · Markdown(.md) · 텍스트(.txt) 파일을 올리세요({LIMITS})."


#: 문서에 나오는 글자: 한글 · 영문 · 한자 · 가나 · 문장 부호 · 단위(℃ · ㎜). 글자 방식을 잘못 짚으면 이 밖의 글자가 쏟아진다
TEXTUAL = re.compile('[가-힣ㄱ-ㅎㅏ-ㅣ\x20-\x7e\\s\u00a0-\u00ff\u2000-\u2bff\u3000-\u30ff\u3200-\u33ff\u4e00-\u9fff\uff00-\uff60]')


def _reads_as_text(text: str) -> bool:
    return bool(text) and '\x00' not in text and len(TEXTUAL.findall(text)) >= len(text) * 0.8


def decode_text(raw: bytes) -> tuple[str, str]:
    """글 파일의 바이트 → (글, 글자 방식). 문서와 표 정의가 함께 쓴다. UTF-8 · 윈도우 한글(CP949) · 메모장의 「유니코드」(UTF-16)를 읽는다.
    읽지 못한 글자를 다른 글자로 바꿔 받지 않는다."""
    marked = raw.startswith((b'\xff\xfe', b'\xfe\xff'))
    if marked or b'\x00' in raw:             # UTF-16 — 앞머리 표시(BOM)가 있거나, 표시 없이 저장해 빈 바이트가 섞인 파일. 글로 읽히는 쪽만 받는다
        for encoding in ('utf-16',) if marked else ('utf-16-le', 'utf-16-be'):
            try:
                text = raw.decode(encoding)
            except UnicodeDecodeError:
                continue
            if _reads_as_text(text):
                return text, encoding
        raise ValueError('글이 아닌 내용이 섞인 파일입니다. 확장자만 바꾼 파일이면 원래 프로그램에서 다시 저장해 올리세요.')
    for encoding in ('utf-8-sig', 'cp949'):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise ValueError('글자를 읽지 못했습니다. 메모장에서 파일을 열어 「다른 이름으로 저장」의 인코딩을 UTF-8로 바꿔 저장한 뒤 올리세요.')


def lost_letters(text: str) -> str | None:
    """이미 깨져서 저장된 글(「�」)이 있으면 그 까닭과 할 일. 깨진 글자는 되살릴 수 없다."""
    count = text.count('\ufffd')
    if not count:
        return None
    lines = [i for i, line in enumerate(text.splitlines(), 1) if '\ufffd' in line]
    where = ' · '.join(map(str, lines[:5])) + ('번째 줄' if len(lines) <= 5 else f'번째 줄 등 {len(lines):,}줄')
    return f'글자가 깨진 채 저장된 파일입니다({where}에 「�」 {count:,}개). 깨지기 전의 원본 파일을 올리거나, 그 줄을 고쳐 저장한 뒤 올리세요.'


def _current(extraction: dict) -> dict:
    """The archived extraction under today's page rule (P13): an archive written as OCR_REQUIRED because one page had no text
    reads as READY with that page marked; the stored text and its hashes are untouched (status and warning are policy).
    A document whose pages all have text is returned unchanged, so a source pinned in an earlier run still compares equal."""
    pages = extraction.get('pages') or []
    empty = text_missing_pages(pages)
    if not empty:
        return extraction
    out = dict(extraction, status=status_of(empty, len(pages)) if extraction.get('status') in ('READY', 'OCR_REQUIRED') else extraction.get('status'),
               text_missing_pages=empty)
    if extraction.get('media_type') == 'application/pdf':
        # 앞 판이 보관한 문장(「텍스트가 없는 페이지 …」)도 지금 문장으로 읽는다
        out['warnings'] = [empty_page_warning(empty, len(pages)), *(w for w in extraction.get('warnings') or []
                                                                    if not w.startswith(('텍스트가 없는 페이지', '모든 페이지에 텍스트가', '글자가 없는 쪽', SCANNED)))]
    return out


def extract(raw: bytes, filename: str, tell=lambda done, total: None) -> Extraction:
    """원본 바이트 → 쪽마다의 글. 받을 수 없으면 ValueError(까닭과 할 일). tell(읽은 쪽, 전체 쪽)은 PDF를 한 쪽 읽을 때마다 부른다."""
    if not raw:
        raise ValueError('빈 파일입니다. 내용이 있는 문서를 고르세요.')
    if len(raw) > MAX_BYTES:
        raise ValueError(size_refusal(len(raw)))
    suffix = Path(filename).suffix.lower()
    if suffix == '.pdf' or raw.startswith(b'%PDF-'):
        return _checked(_extract_pdf(raw, tell))
    if suffix not in ('.md', '.txt', '.markdown'):
        raise ValueError(format_refusal(suffix))
    text, encoding = decode_text(raw)
    if not text.strip():
        raise ValueError('내용이 없는 파일입니다. 글이 있는 문서를 고르세요.')
    problem = lost_letters(text)
    if problem:
        raise ValueError(problem)
    return _checked(Extraction((text,), f'text:{encoding}:v1', 'text/markdown' if suffix != '.txt' else 'text/plain'))


def size_refusal(size: int) -> str:
    told = f'{size / 1024 / 1024:.1f} MB'
    return ('파일이 30 MB를 조금 넘습니다. ' if told == '30.0 MB' else f'파일이 {told}입니다. 30 MB까지 올립니다. ') + '필요한 장만 나눠 저장해 올리세요.'


def _checked(extraction: Extraction) -> Extraction:
    chars = sum(map(len, extraction.pages))
    if chars > MAX_CHARS:
        raise ValueError(f'글이 {chars:,}자입니다. {MAX_CHARS // 10_000}만 자까지 읽습니다. 장마다 나눠 저장해 올리세요.')
    return extraction


def _extract_pdf(raw: bytes, tell) -> Extraction:
    if not raw.startswith(b'%PDF-'):
        raise ValueError('이름은 .pdf지만 PDF 파일이 아닙니다. 원래 프로그램에서 열어 PDF로 저장해 올리세요.')
    from . import manual_pdf
    import pypdf
    read = manual_pdf.read(raw, MAX_PAGES, tell)
    if read.broken:
        # 깨진 글을 받으면 AI가 그 글을 읽어 비용만 쓰거나 엉뚱한 절차를 낸다 — 받기 전에 쪽 번호와 할 일을 말한다
        whole = len(read.broken) == len(read.pages)
        raise ValueError(('이 PDF의 글자를 읽지 못했습니다' if whole else f'이 PDF의 {page_list(read.broken)}에서 글자를 읽지 못했습니다') +
                         '. 화면에는 보여도 글자 정보가 PDF에 들어 있지 않습니다. 원래 문서를 한글이나 워드에서 열어 PDF로 다시 저장해 올리세요.' +
                         ('' if whole else ' 원래 문서가 없으면 그 쪽을 뺀 PDF를 올리세요.'))
    pages = tuple(normalize_glyphs(text) for text in read.pages)
    empty = text_missing_pages(pages)
    return Extraction(pages, f'pypdf:{pypdf.__version__}:text-v3', 'application/pdf',
                      ((empty_page_warning(empty, len(pages)),) if empty else ()) + ((table_page_warning(read.tables),) if read.tables else ()),
                      status_of(empty, len(pages)), read.tables)


#: 제공 문서 원문의 첫 제목 끝에 붙은 출처 괄호(「(HM-8, 교육용 예시)」 꼴 — 문서 번호와 「교육용 예시」)는 문서 제목이 아니다. 원문은 서명 묶음 ·
#: 정답표가 그 바이트에 걸려 고치지 않으므로 이름을 지을 때 이 꼴 하나만 뗀다 — 학생 문서 제목의 다른 괄호는 그대로 둔다. 올리기 전에 그리는
#: 제공 문서 목록은 서버를 거치지 않아 화면(it/portal/www/hitl.js PROVIDED_NOTE)이 같은 꼴을 뗀다.
PROVIDED_NOTE = re.compile(r'\s*\([A-Z]+-\d+, 교육용 예시\)$')


def heading(text: str) -> str:
    """Markdown 문서가 첫 제목 줄(# …)로 밝힌 제목. 없으면 ''."""
    for line in text.splitlines():
        title = PROVIDED_NOTE.sub('', line[2:].strip()) if line.startswith('# ') else ''
        if title:
            return title[:120]
    return ''


def opening(source: dict) -> list[str]:
    """읽은 글의 첫 몇 줄 — 올린 사람이 글자가 제대로 읽혔는지 바로 본다."""
    out = []
    for page in source['pages']:
        for line in page['text'].splitlines():
            line = ' '.join(line.split())
            if line:
                out.append(line[:OPENING_WIDTH] + ('…' if len(line) > OPENING_WIDTH else ''))
            if len(out) == OPENING_LINES:
                return out
    return out


def _document_id(value: str) -> str:
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError('문서 ID는 UUID여야 합니다') from exc


def _source_id(document_id: str, sha256: str) -> str:
    return f'manual:{document_id}:{sha256}'


class ManualSources:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS manual_documents (
                    tenant TEXT NOT NULL, id TEXT NOT NULL, created_at TEXT NOT NULL,
                    PRIMARY KEY (tenant, id));
                CREATE TABLE IF NOT EXISTS manual_sources (
                    tenant TEXT NOT NULL, document_id TEXT NOT NULL, sha256 TEXT NOT NULL,
                    filename TEXT NOT NULL, original BLOB NOT NULL, extraction TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (tenant, document_id, sha256),
                    FOREIGN KEY (tenant, document_id) REFERENCES manual_documents (tenant, id));
            ''')

    @contextmanager
    def _connection(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def save(self, tenant: str, filename: str, raw: bytes, *, document_id: str | None = None, tell=lambda done, total: None) -> dict:
        if not isinstance(tenant, str) or not tenant.strip():
            raise ValueError('tenant가 필요합니다')
        if not isinstance(filename, str) or not filename.strip() or len(filename) > 255:
            raise ValueError('파일 이름이 없거나 255자를 넘습니다')
        if not isinstance(raw, bytes) or not raw or len(raw) > MAX_BYTES:
            raise ValueError('빈 파일입니다. 내용이 있는 문서를 고르세요.' if not raw else size_refusal(len(raw)))
        supplied = document_id is not None
        document_id = _document_id(document_id) if supplied else str(uuid4())
        sha256 = _hash(raw)
        if supplied:
            # A retry uses the old extraction, even after the extractor is upgraded.
            with self._connection() as db:
                if not db.execute('SELECT 1 FROM manual_documents WHERE tenant=? AND id=?',
                                  (tenant, document_id)).fetchone():
                    raise KeyError('문서를 찾을 수 없습니다')
                old = db.execute('SELECT * FROM manual_sources WHERE tenant=? AND document_id=? AND sha256=?',
                                 (tenant, document_id, sha256)).fetchone()
                if old:
                    return self._view(old) | {'replayed': True}
        extracted = extract(raw, filename, tell)
        pages = [{'page': i, 'text': text, 'sha256': _hash(text.encode('utf-8'))}
                 for i, text in enumerate(extracted.pages, 1)]
        payload = {'pages': pages, 'extractor': extracted.extractor, 'media_type': extracted.media_type,
                   'warnings': list(extracted.warnings), 'status': extracted.status,
                   **({'table_pages': list(extracted.table_pages)} if extracted.table_pages else {})}
        at = datetime.now(timezone.utc).isoformat()
        with self._connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if not supplied:
                db.execute('INSERT INTO manual_documents VALUES (?,?,?)', (tenant, document_id, at))
            cur = db.execute('INSERT OR IGNORE INTO manual_sources VALUES (?,?,?,?,?,?,?)',
                             (tenant, document_id, sha256, filename, raw,
                              json.dumps(payload, ensure_ascii=False), at))
            row = db.execute('SELECT * FROM manual_sources WHERE tenant=? AND document_id=? AND sha256=?',
                             (tenant, document_id, sha256)).fetchone()
            return self._view(row) | {'replayed': cur.rowcount == 0}

    def documents_of(self, tenant: str, sha256: str, filename: str, limit: int = 50) -> list[str]:
        """같은 바이트(sha256) · 같은 파일 이름으로 이미 보관한 원문의 문서 id — 최근에 올린 것부터. 새 문서로 올린 파일이 이미 보관돼 있는지
        (manual_api.upload 이 적재된 판이 없는 문서를 다시 쓴다) 묻는 데 쓴다. 보관소는 적재 여부(그래프)를 모른다."""
        with self._connection() as db:
            rows = db.execute('SELECT document_id FROM manual_sources WHERE tenant=? AND sha256=? AND filename=? '
                              'ORDER BY created_at DESC,document_id LIMIT ?', (tenant, sha256, filename, limit)).fetchall()
        return [row['document_id'] for row in rows]

    @staticmethod
    def _view(row) -> dict:
        if _hash(row['original']) != row['sha256']:
            raise ValueError('보관한 원본이 바뀌어 열 수 없습니다. 원본 파일을 다시 올리세요')
        extraction = json.loads(row['extraction'])
        for page in extraction['pages']:
            if _hash(page['text'].encode('utf-8')) != page['sha256']:
                raise ValueError('보관한 원문의 글이 바뀌어 열 수 없습니다. 원본 파일을 다시 올리세요')
        extraction = _current(extraction)
        return {'source_id': _source_id(row['document_id'], row['sha256']),
                'document_id': row['document_id'], 'sha256': row['sha256'],
                'filename': row['filename'], 'size': len(row['original']), 'created_at': row['created_at'],
                **extraction}

    def _read(self, tenant: str, source_id: str):
        parts = source_id.split(':') if isinstance(source_id, str) else []
        if len(parts) != 3 or parts[0] != 'manual':
            raise KeyError('문서 판본을 찾을 수 없습니다')
        with self._connection() as db:
            row = db.execute('SELECT * FROM manual_sources WHERE tenant=? AND document_id=? AND sha256=?',
                             (tenant, parts[1], parts[2])).fetchone()
        if row is None:
            raise KeyError('문서 판본을 찾을 수 없습니다')
        if _hash(row['original']) != row['sha256']:
            raise ValueError('보관한 원본이 바뀌어 열 수 없습니다. 원본 파일을 다시 올리세요')
        return row

    def get(self, tenant: str, source_id: str) -> dict:
        return self._view(self._read(tenant, source_id))

    def original(self, tenant: str, source_id: str) -> bytes:
        return bytes(self._read(tenant, source_id)['original'])

    def list(self, tenant: str, limit: int = 50, offset: int = 0) -> dict:
        if not 1 <= limit <= 100 or offset < 0:
            raise ValueError('목록은 한 번에 1개에서 100개까지 읽습니다')
        with self._connection() as db:
            total = db.execute('SELECT count(*) FROM manual_sources WHERE tenant=?', (tenant,)).fetchone()[0]
            rows = db.execute('SELECT document_id,sha256,filename,created_at,length(original) AS size,extraction '
                              'FROM manual_sources WHERE tenant=? ORDER BY created_at DESC,document_id,sha256 LIMIT ? OFFSET ?',
                              (tenant, limit, offset)).fetchall()
        items = []
        for row in rows:
            extraction = _current(json.loads(row['extraction']))
            items.append({key: row[key] for key in ('document_id', 'sha256', 'filename', 'created_at', 'size')} |
                         {'source_id': _source_id(row['document_id'], row['sha256']), 'status': extraction['status'],
                          **({'text_missing_pages': extraction['text_missing_pages']} if extraction.get('text_missing_pages') else {})})
        return dict(items=items, total=total, offset=offset, limit=limit,
                    next_offset=offset + limit if offset + limit < total else None)

    def titles(self, tenant: str) -> dict[str, str]:
        """원문 id → 문서가 스스로 밝힌 제목(Markdown 의 첫 제목). 목록이 파일 이름만 보이면 같은 문서가 위 목록의 제목과 다른 문서로 읽힌다."""
        with self._connection() as db:
            rows = db.execute("SELECT document_id,sha256,substr(json_extract(extraction,'$.pages[0].text'),1,4000) AS opening FROM manual_sources "
                              "WHERE tenant=? AND json_extract(extraction,'$.media_type')='text/markdown'", (tenant,)).fetchall()
        return {_source_id(row['document_id'], row['sha256']): heading(row['opening'] or '') for row in rows}

    def validate_anchor(self, tenant: str, anchor: dict) -> dict:
        if not isinstance(anchor, dict):
            raise ValueError('인용 좌표가 필요합니다')
        return self.anchor_in_source(self.get(tenant, anchor.get('source_id')), anchor)

    @staticmethod
    def anchor_in_source(source: dict, anchor: dict) -> dict:
        """Validate against a source already loaded and hash-checked for this request.

        No global cache: the next review rechecks the archive and tenant again.
        """
        if not isinstance(anchor, dict):
            raise ValueError('인용 좌표가 필요합니다')
        if anchor.get('source_id') != source['source_id']:
            raise ValueError('다른 문서 판본의 인용을 섞을 수 없습니다')
        page, start, end = (anchor.get(key) for key in ('page', 'start', 'end'))
        if any(type(value) is not int for value in (page, start, end)):
            raise ValueError('페이지/문자 좌표는 정수여야 합니다')
        if not 1 <= page <= len(source['pages']):
            raise ValueError('인용 페이지가 범위를 벗어났습니다')
        text = source['pages'][page - 1]['text']
        if not 0 <= start < end <= len(text) or anchor.get('quote') != text[start:end]:
            raise ValueError('인용한 글이 원문과 다릅니다. 문서를 다시 열어 검토하세요')
        result = {key: anchor[key] for key in ('source_id', 'page', 'start', 'end', 'quote')}
        if anchor.get('located') in ('exact', 'normalized', 'loose'):
            result['located'] = anchor['located']
        return result
