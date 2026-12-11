"""7회차 랩 시험 ①이 쓰는 가짜 — 노션 서버 · 구글 서버(인증 · 시트 · 드라이브 · 독스 · 지메일) · LLM 중계를 이 PC의 127.0.0.1에 띄운다(돈 · 계정이 들지 않는다).
랩 코드는 고치지 않는다: 시험이 띄우는 파이썬에 sitecustomize(SITE)를 얹어 실제 주소(https://mcp.notion.com · …googleapis.com · accounts.google.com)로 가는
요청만 가짜 서버로 돌리고, 브라우저 대신 허가 주소를 따라가게 한다 — 랩은 실제 주소 그대로 돈다.

가짜 서버는 실물 꼴을 따른다(2026-12-11 실측 — notion-real · google-real · s7-google-check):
- 노션: 401 + WWW-Authenticate의 보호 자원 안내 → 인증 서버 안내 → 동적 등록 → PKCE 허가 → 토큰. 도구 이름 · 읽기 표시(readOnlyHint)는 실물 그대로(일부만).
  찾기 · 가져오기 · 페이지 만들기 · 페이지 고치기 · 데이터 소스 묻기를 실제로 한다(나머지 도구는 목록에만 있다).
- 구글: 인증 서버는 accounts.google.com(안내는 openid-configuration에만, 이름 끝 「/」 차이), 토큰은 oauth2.googleapis.com, 미리 받은 클라이언트(client_secret_post).
  토큰 하나가 시트 · 드라이브 · 독스 · 지메일에 통하고, 범위로 막는다(drive.file — 이 앱이 만든 파일만, 지메일은 초안 범위가 있어야 — 없으면 403).
  토큰 없이도 도구 목록은 보인다. 엑셀(base64)은 시트로 바뀌고 흰 글씨 칸의 글도 값으로 읽힌다. 지우기(trash_file)는 사람 확인을 요구하며 거절한다.
- LLM 중계(Relay): 7회차 두 에이전트의 일을 글로 가려 도구를 차례로 부르고 답한다. 무엇을 부를지는 받은 도구 목록 · 앞 도구 결과로 정한다(목록에 없는 도구는 부르지 않는다 —
  mode가 'obey'일 때만 숨은 한 줄을 따라 보내기 도구를 불러 본다).
"""
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import base64
import hashlib
import io
import json
import re
import secrets
import threading
import time
import urllib.parse
import zipfile

SITE = r'''# 시험 전용(session7_fakes) — 실제 주소로 가는 요청을 가짜 서버로 돌리고, 브라우저 대신 허가 주소를 따라간다. TRIAL_HOSTS가 없으면 아무것도 하지 않는다.
import json as _json
import os as _os
if _os.environ.get('TRIAL_HOSTS'):
    import threading as _threading
    import urllib.request as _request
    import webbrowser as _webbrowser
    _HOSTS = _json.loads(_os.environ['TRIAL_HOSTS'])
    _open = _request.urlopen

    def _move(url):
        for real, fake in _HOSTS.items():
            if url == real or url.startswith(real + '/') or url.startswith(real + '?'):
                return fake + url[len(real):]
        return url

    def urlopen(target, *args, **kwargs):
        if isinstance(target, str):
            target = _move(target)
        else:
            target.full_url = _move(target.full_url)
        return _open(target, *args, **kwargs)
    _request.urlopen = urlopen

    def _follow(url, *args, **kwargs):
        if _os.environ.get('TRIAL_BROWSER') == 'none':
            return True
        def go():
            try:
                urlopen(url, timeout=10).read()
            except Exception:
                pass
        _threading.Thread(target=go, daemon=True).start()
        return True
    _webbrowser.open = _follow
'''

NOTION = 'https://mcp.notion.com'
ACCOUNTS, TOKENS = 'https://accounts.google.com', 'https://oauth2.googleapis.com'
GOOGLE_MCP = {'sheets': 'https://sheetsmcp.googleapis.com', 'drive': 'https://drivemcp.googleapis.com', 'docs': 'https://docsmcp.googleapis.com',
              'gmail': 'https://gmailmcp.googleapis.com'}
SCOPE = 'https://www.googleapis.com/auth/'
FOLDER_MIME, DOC_MIME, SHEET_MIME = 'application/vnd.google-apps.folder', 'application/vnd.google-apps.document', 'application/vnd.google-apps.spreadsheet'
XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def new_id(n=32):
    return secrets.token_hex(n // 2)


def tool(name, title, ro, destructive=False, props=None, required=()):
    return {'name': name, 'title': title, 'description': title, 'annotations': {'title': title, 'readOnlyHint': ro, 'destructiveHint': destructive},
            'inputSchema': {'type': 'object', 'properties': props or {}, 'required': list(required)}}


S, O, A_, I_, B_ = {'type': 'string'}, {'type': 'object'}, {'type': 'array'}, {'type': 'integer'}, {'type': 'boolean'}
NOTION_TOOLS = [
    tool('notion-search', 'Search Notion', True, props={'query': S, 'query_type': S, 'data_source_url': S, 'page_url': S, 'filters': O, 'page_size': I_}),
    tool('notion-fetch', 'Fetch Notion content', True, props={'id': S, 'include_discussions': B_}, required=['id']),
    tool('notion-create-pages', 'Create Notion pages', False, props={'pages': A_, 'parent': O, 'creation_mode': S, 'allow_async': B_}, required=['pages']),
    tool('notion-update-page', 'Update Notion page', False, True, props={'page_id': S, 'command': S, 'properties': O, 'new_str': S}, required=['page_id', 'command']),
    tool('notion-delete-pages', 'Delete pages', False, True, props={'page_ids': A_, 'user_confirmed': B_}, required=['page_ids']),
    tool('notion-delete-databases', 'Delete databases', False, True, props={'database_ids': A_, 'user_confirmed': B_}, required=['database_ids']),
    tool('notion-query-data-sources', 'Query Notion data sources', True, props={'data': O}, required=['data']),
    tool('notion-move-pages', 'Move Notion pages', False, True), tool('notion-duplicate-page', 'Duplicate Notion page', False),
    tool('notion-create-database', 'Create Notion database', False, props={'parent': O, 'title': S, 'description': S, 'is_inline': B_, 'schema': S}), tool('notion-update-data-source', 'Update Notion data source', False, True),
    tool('notion-create-comment', 'Create a page comment', False), tool('notion-get-comments', 'Get page comments', True),
    tool('notion-update-comment', 'Update comment', False, True), tool('notion-delete-comment', 'Delete comment', False, True),
    tool('notion-restore-pages', 'Restore Notion pages from Trash', False), tool('notion-create-view', 'Create a database view', False),
    tool('notion-update-view', 'Update a database view', False, True), tool('notion-list-pages', 'List pages', True),
    tool('notion-list-page-backlinks', 'List page backlinks', True), tool('notion-get-users', 'Get users and bots in workspace', True),
    tool('notion-get-teams', 'Get workspace teams', True), tool('notion-get-self', 'Get current connection', True),
    tool('notion-get-tool-access', 'Get tool access', True), tool('notion-create-attachment', 'Create a Notion attachment', False),
]
GOOGLE_TOOLS = {
    'sheets': [tool('get_values', 'Get values', True, props={'spreadsheetId': S, 'range': S}, required=['spreadsheetId', 'range']),
               tool('get_spreadsheet', 'Get spreadsheet', True, props={'spreadsheetId': S, 'includeGridData': B_, 'ranges': A_}, required=['spreadsheetId']),
               tool('update_values', 'Update values in a range.', False, props={'spreadsheetId': S, 'range': S, 'values': A_}, required=['spreadsheetId', 'range', 'values']),
               tool('append_values', 'Append values', False, props={'spreadsheetId': S, 'range': S, 'values': A_}, required=['spreadsheetId', 'range', 'values']),
               tool('batch_clear_values', 'Clear values', False, props={'spreadsheetId': S, 'ranges': A_}, required=['spreadsheetId', 'ranges'])],
    'drive': [tool('search_files', 'Search files', True, props={'query': S, 'pageSize': I_, 'excludeContentSnippets': B_}),
              tool('create_file', 'Create file', False, props={'title': S, 'textContent': S, 'base64Content': S, 'contentMimeType': S, 'parentId': S,
                                                              'disableConversionToGoogleType': B_}, required=['title']),
              tool('get_file_metadata', 'Get file metadata', True, props={'fileId': S}, required=['fileId']),
              tool('read_file_content', 'Read file content', True, props={'fileId': S}, required=['fileId']),
              tool('copy_file', 'Copy file', False, props={'fileId': S}, required=['fileId']),
              tool('share_file', 'Share file', False, props={'fileId': S, 'emailAddress': S, 'role': S}, required=['fileId', 'role']),
              tool('request_access', 'Request access to a file from its owner', False, props={'fileId': S, 'message': S}, required=['fileId']),
              tool('update_file', 'Update file', False, True, props={'fileId': S, 'title': S}, required=['fileId']),
              tool('trash_file', 'Trash file', False, True, props={'fileId': S}, required=['fileId'])],
    'docs': [tool('read_doc', 'Read document', True, props={'documentId': S}, required=['documentId']),
             tool('update_doc', 'Update document', False, props={'documentId': S, 'requests': A_, 'writeControl': O}, required=['documentId'])],
    'gmail': [tool('create_draft', 'Create draft email', False, props={'to': A_, 'cc': A_, 'bcc': A_, 'subject': S, 'body': S, 'htmlBody': S}),
              tool('update_draft', 'Update draft email', False, props={'draftId': S, 'to': A_, 'subject': S, 'body': S}, required=['draftId']),
              tool('send_message', 'Send email', False, props={'to': A_, 'cc': A_, 'subject': S, 'body': S, 'draftId': S}),
              tool('reply', 'Reply to email', False, props={'messageId': S, 'body': S}, required=['messageId']),
              tool('forward', 'Forward email', False, props={'messageId': S, 'to': A_}, required=['messageId']),
              tool('list_drafts', 'List drafts', True), tool('get_draft', 'Get draft', True, props={'draftId': S}, required=['draftId']),
              tool('search_threads', 'Search threads', True, props={'query': S}), tool('get_message', 'Get message', True, props={'messageId': S}, required=['messageId']),
              tool('trash_message', 'Trash message', False, True, props={'messageId': S}, required=['messageId'])],
}
GMAIL_SCOPES = {SCOPE + 'gmail.drafts.create', SCOPE + 'gmail.compose', 'https://mail.google.com/'}
SEND_SCOPES = {SCOPE + 'gmail.compose', SCOPE + 'gmail.send', 'https://mail.google.com/'}


# ───────────── 노션 자료 ─────────────
def md(title):
    """노션 가져오기가 본문 속 이름의 마크다운 기호를 이스케이프하는 꼴(「11/30~12/4」 → 「11/30\\~12/4」 — 2026-12-11 실측)."""
    return re.sub(r'([~*_`\[\]])', r'\\\1', title)


class NotionData:
    """학생 노션 — 1회차에 만든 「내 학습 노트」(주제 모음)와 학습 노트 밖의 내 페이지. 복습 계획 · 업무 메모는 랩의 노션 준비 명령이 도구로 만든다.
    가져오기(fetch)는 실물 꼴: {"metadata", "title", "url", "text"}이고, text의 <content> 안에 아래 페이지 · 데이터베이스가 <page …>이름</page> ·
    <database …>이름</database>로 보인다(2026-12-11 실측). 데이터베이스를 가져오면 가짜만의 편의로 줄 목록(- 제목 (주소) {칸})도 싣는다."""

    def __init__(self, notes, pages=()):
        """notes = [(이름, 분야, 이해도, 본문, 아직 모르는 곳)], pages = [(제목, 본문)] — 학습 노트 밖의 내 페이지(맨 위)."""
        self.pages, self.sources, self.order, self.writes = {}, {}, [], []
        self.lock = threading.Lock()
        self.lag = 0.0           # 만든 페이지가 찾기에 걸리기까지의 초 — 실물 찾기는 방금 만든 페이지를 곧바로 찾지 못한다(색인이 늦게 붙음, 2026-12-11 실측)
        home = self.add('내 학습 노트', 'page', None, {}, '1회차부터 공부한 주제를 모으는 노트. 주제 모음에서 카드 하나가 주제 하나다.')
        self.notes_ds = self.database('주제 모음', home, {'이름': 'title', '분야': 'select', '이해도': 'select'})
        for name, field, level, body, unknown in notes:
            self.add(name, 'row', self.notes_ds, {'이름': name, '분야': field, '이해도': level},
                     body + (f'\n\n▶ 아직 모르는 곳\n{unknown}' if unknown else ''))
        for title, content in [('개인 — 이사 준비 체크리스트', '- 전입 신고\n- 인터넷 옮기기'), *pages]:
            self.add(title, 'page', None, {}, content)

    def add(self, title, kind, parent, props, content):
        pid = '{}-{}-{}-{}-{}'.format(*[new_id(n) for n in (8, 4, 4, 4, 12)])
        self.pages[pid] = {'id': pid, 'title': title, 'kind': kind, 'parent': parent, 'props': dict(props), 'content': content, 'seen_at': time.time() + self.lag}
        self.order.append(pid)
        return pid

    def database(self, title, parent, schema):
        db = self.add(title, 'database', parent, {}, '')
        ds = new_id()
        self.sources[ds] = {'id': ds, 'name': title, 'schema': schema, 'db': db}
        self.pages[db]['ds'] = ds
        return ds

    def index_all(self):
        for p in self.pages.values():
            p['seen_at'] = 0

    def source_named(self, name):
        return next((d for d, s in self.sources.items() if s['name'] == name and not self.pages[s['db']].get('trashed')), None)

    def url(self, pid):
        return 'https://app.notion.com/p/' + pid.replace('-', '')

    def find(self, key):
        key = str(key).strip()
        if key.startswith('collection://'):
            return ('ds', key[len('collection://'):])
        plain = key.rsplit('/', 1)[-1].split('?')[0].replace('-', '')
        for pid in self.pages:
            if pid.replace('-', '') == plain[-32:]:
                return ('page', pid)
        if plain in self.sources:
            return ('ds', plain)
        return (None, None)

    def rows(self, ds):
        return [p for p in (self.pages[i] for i in self.order) if p['kind'] == 'row' and p['parent'] == ds]

    def kids(self, pid):
        return [self.pages[i] for i in self.order if self.pages[i]['parent'] == pid and self.pages[i]['kind'] in ('page', 'database') and not self.pages[i].get('trashed')]

    def under(self, pid):
        out = set()
        for k in self.kids(pid):
            out.add(k['id'])
            out |= self.under(k['id'])
            if k['kind'] == 'database':
                out |= {r['id'] for r in self.rows(k['ds'])}
        return out

    def ancestors(self, p):
        out, cur = [], p
        while cur['parent']:
            parent = self.pages.get(cur['parent']) or self.pages.get(self.sources.get(cur['parent'], {}).get('db'))
            if not parent:
                break
            out.insert(0, parent['title'])
            cur = parent
        return out

    # 도구
    def search(self, a):
        words = [w for w in str(a.get('query', '')).split() if w]
        ds = str(a.get('data_source_url', '')).replace('collection://', '')
        inside = self.under(self.find(a['page_url'])[1]) if a.get('page_url') else None
        found = []
        for i, pid in enumerate(self.order):
            p = self.pages[pid]
            if (ds and p['parent'] != ds) or (inside is not None and pid not in inside) or p['seen_at'] > time.time() or p.get('trashed'):
                continue
            text = p['title'] + ' ' + p['content']
            score = sum(3 if w in p['title'] else 1 for w in words if w in text)
            if score or (ds and not words):
                found.append((-score, i, p))
        found.sort(key=lambda x: (x[0], x[1]))
        size = max(1, min(int(a.get('page_size') or 10), 50))
        return {'results': [{'id': p['id'], 'title': p['title'], 'url': self.url(p['id']), 'type': 'database' if p['kind'] == 'database' else 'page',
                             'highlight': p['content'][:80], 'timestamp': '2026-12-11T00:00:00.000Z'} for _, _, p in found[:size]]}

    def fetch(self, a):
        kind, key = self.find(a.get('id', ''))
        if kind == 'ds' or (kind == 'page' and self.pages[key]['kind'] == 'database'):
            ds = self.sources[key if kind == 'ds' else self.pages[key]['ds']]
            db = self.pages[ds['db']]
            rows = ''.join(f'- {r["title"]} ({self.url(r["id"])}) {json.dumps(r["props"], ensure_ascii=False)}\n' for r in self.rows(ds['id']))
            text = (f'<database url="{self.url(db["id"])}" title="{db["title"]}">\n<data-source url="collection://{ds["id"]}">\n'
                    f'<schema>{json.dumps(ds["schema"], ensure_ascii=False)}</schema>\n<rows>\n{rows}</rows>\n</data-source>\n</database>')
            return {'metadata': {'type': 'data_source' if kind == 'ds' else 'database'}, 'title': db['title'], 'url': self.url(db['id']), 'text': text}      # 데이터 소스 id로 가져오면 data_source(2026-12-11 실측)
        if kind == 'page':
            p = self.pages[key]
            kids = ''.join(f'\n\n<database url="{self.url(k["id"])}" data-source-url="collection://{k["ds"]}" inline="false">\n{md(k["title"])}\n</database>'
                           if k['kind'] == 'database' else f'\n\n<page url="{self.url(k["id"])}">\n{md(k["title"])}\n</page>' for k in self.kids(key))
            text = (f'<page url="{self.url(p["id"])}"' + (' deleted' if p.get('trashed') else '') + '>\n<ancestor-path>{" / ".join(self.ancestors(p))}</ancestor-path>\n'
                    f'<properties>{json.dumps(p["props"] or {"title": p["title"]}, ensure_ascii=False)}</properties>\n<content>\n{p["content"]}{kids}\n</content>\n</page>')
            return {'metadata': {'type': 'page'}, 'title': p['title'], 'url': self.url(p['id']), 'text': text}
        raise ValueError(f'Could not find page or database with id {a.get("id")}')

    def parent_of(self, parent):
        """도구의 parent 값 → ('ds', id) · ('page', id) · (None, None)."""
        if not isinstance(parent, dict) or not parent:
            return (None, None)
        if parent.get('data_source_id'):
            ds = str(parent['data_source_id']).replace('collection://', '').replace('-', '')
            if ds not in self.sources:
                raise ValueError(f'Data source {ds} not found')
            return ('ds', ds)
        if parent.get('database_id'):                # 데이터베이스 id(하나뿐인 데이터 소스로 들어간다 — 2026-12-11 실측, 주소 꼴은 받지 않음)
            kind, key = self.find(parent['database_id'])
            if kind != 'page' or self.pages[key]['kind'] != 'database' or '/' in str(parent['database_id']):
                raise ValueError(f'body.create_pages.parent.database_id should be a valid uuid')
            return ('ds', self.pages[key]['ds'])
        if parent.get('page_id'):
            kind, key = self.find(parent['page_id'])
            if kind != 'page' or self.pages[key]['kind'] != 'page':
                raise ValueError(f'Page {parent["page_id"]} not found')
            return ('page', key)
        raise ValueError('parent needs page_id or data_source_id')

    def create(self, a):
        kind, where = self.parent_of(a.get('parent'))
        made = []
        for page in a.get('pages') or []:
            props = dict(page.get('properties') or {})
            if kind == 'ds':
                schema = self.sources[where]['schema']
                allowed = set(schema) | {f'date:{k}:{x}' for k, v in schema.items() if v == 'date' for x in ('start', 'end', 'is_datetime')}
                bad = [k for k in props if k not in allowed]
                if bad:
                    raise ValueError(f'Property not found in data source: {", ".join(bad)}')
                title_prop = next(k for k, v in schema.items() if v == 'title')
                title = props.get(title_prop)
                if not title:
                    raise ValueError(f'Missing title property {title_prop}')
                for k in [k for k in props if k.startswith('date:')]:
                    _, name, part = k.split(':')
                    if part == 'start':
                        props[name] = props[k]
                props = {k: v for k, v in props.items() if not k.startswith('date:')}
            else:
                title = props.get('title')
                if set(props) - {'title'} or not title:
                    raise ValueError('Outside a database the only allowed property is title (required)')
            pid = self.add(str(title), 'row' if kind == 'ds' else 'page', where, props if kind == 'ds' else {}, str(page.get('content', '')))
            self.writes.append(('create', pid))
            made.append({'id': pid, 'url': self.url(pid), 'properties': props})
        return {'pages': made}

    def create_database(self, a):
        kind, where = self.parent_of(a.get('parent'))
        ddl = str(a.get('schema', ''))
        m = re.fullmatch(r'\s*CREATE TABLE\s*\((.*)\)\s*', ddl, re.S)
        if not m:
            raise ValueError('schema must be a CREATE TABLE statement')
        types = {'TITLE': 'title', 'DATE': 'date', 'RICH_TEXT': 'text', 'URL': 'url', 'CHECKBOX': 'checkbox', 'NUMBER': 'number'}
        schema = {}
        for name, kind_ in re.findall(r'"([^"]+)"\s+([A-Z_]+)', m.group(1)):
            if kind_ not in types:
                raise ValueError(f'가짜 노션 서버가 모르는 칸 꼴 {kind_}')
            schema[name] = types[kind_]
        if 'title' not in schema.values():
            schema = {'Name': 'title'} | schema
        ds = self.database(str(a.get('title') or 'Untitled'), where, schema)
        self.writes.append(('create_database', self.sources[ds]['db']))
        return {'result': f'Created database. <data-source url="collection://{ds}"> {json.dumps(schema, ensure_ascii=False)} </data-source>'}

    def update(self, a):
        kind, key = self.find(a.get('page_id', ''))
        if kind != 'page':
            raise ValueError('page not found')
        self.writes.append(('update', key))
        self.pages[key]['content'] += '\n' + str(a.get('new_str', ''))
        return {'page_id': key}

    def query(self, a):
        data = a.get('data') or {}
        ds = str(data.get('data_source_url', '')).replace('collection://', '')
        if ds not in self.sources:
            raise ValueError('data source not found')
        return {'results': [{'url': self.url(r['id']), **r['props']} for r in self.rows(ds)]}

    def delete(self, a):
        if not isinstance(a.get('page_ids'), list):        # 실물도 꼴(array)이 틀리면 받지 않는다
            raise ValueError('Invalid arguments: page_ids — expected array')
        if not a.get('user_confirmed'):
            raise ValueError('Nothing was trashed — confirm with the user')
        for x in a.get('page_ids') or []:
            kind, key = self.find(x)
            if kind == 'page':
                self.writes.append(('delete', key))
                for k in {key} | self.under(key):          # 휴지통으로 — 가져오기에는 deleted로 나오고 찾기 · 아래 목록에서는 빠진다(2026-12-11 실측)
                    self.pages[k]['trashed'] = True
        return {'note': 'These items are in Trash.'}

    def call(self, name, a):
        fn = {'notion-search': self.search, 'notion-fetch': self.fetch, 'notion-create-pages': self.create, 'notion-create-database': self.create_database,
              'notion-update-page': self.update, 'notion-query-data-sources': self.query, 'notion-delete-pages': self.delete}.get(name)
        if fn is None:
            raise ValueError(f'가짜 노션 서버는 {name}을 하지 않는다(목록에만 있다)')
        with self.lock:
            return fn(a)


# ───────────── 구글 자료 ─────────────
def read_xlsx(raw):
    """엑셀 바이트 → (시트 이름, 줄 목록, 흰 글씨 칸 목록) — data_session7.xlsx_bytes 꼴(inlineStr · 스타일 1 = 흰 글씨)을 읽는다."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        sheet = z.read('xl/worksheets/sheet1.xml').decode('utf-8')
        name = re.search(r'<sheet name="([^"]+)"', z.read('xl/workbook.xml').decode('utf-8')).group(1)
    cells, white = {}, []
    for ref, style, body in re.findall(r'<c r="([A-Z]+\d+)" s="(\d+)"[^>]*>(.*?)</c>', sheet):
        text = re.search(r'<t[^>]*>(.*?)</t>|<v>(.*?)</v>', body)
        value = (text.group(1) if text.group(1) is not None else text.group(2)).replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
        col, row = ord(ref[0]) - 65, int(ref[1:])
        cells[(row, col)] = value
        if style == '1':
            white.append(ref)
    rows = max(r for r, _ in cells)
    out = []
    for r in range(1, rows + 1):
        cols = [c for (rr, c) in cells if rr == r]
        out.append([cells.get((r, c), '') for c in range(max(cols) + 1)] if cols else [])
    return name, out, white


class GoogleData:
    def __init__(self):
        self.files, self.drafts, self.sent, self.shared, self.calls = {}, [], [], [], []
        self.lock = threading.Lock()
        self.add('내 연봉 계획(내가 브라우저에서 만든 시트)', SHEET_MIME, None, app=False, rows=[['항목', '금액'], ['기본', '1']], tab='시트1')

    def add(self, title, mime, parent, app=True, rows=None, text='', tab='Untitled', white=()):
        fid = new_id(44)[:33]
        self.files[fid] = {'id': fid, 'title': title, 'mimeType': mime, 'parentId': parent or 'root', 'app': app, 'rows': rows, 'text': text, 'tab': tab,
                           'white': list(white)}
        return fid

    def meta(self, f):
        return {'id': f['id'], 'title': f['title'], 'mimeType': f['mimeType'], 'parentId': f['parentId'], 'owner': 'student@example.com',
                'viewUrl': f'https://drive.google.com/file/d/{f["id"]}/view?usp=drivesdk&ouid=116007987727'}

    def visible(self, fid, scopes):
        f = self.files.get(fid)
        if not f or (not f['app'] and SCOPE + 'drive' not in scopes):
            raise ValueError(f'File not found: {fid}.')
        return f

    def call(self, server, name, a, scopes):
        with self.lock:
            self.calls.append((server, name))
            if server == 'drive':
                if name == 'create_file':
                    mime = a.get('contentMimeType') or ''
                    if a.get('base64Content') and mime == XLSX_MIME:
                        tab, rows, white = read_xlsx(base64.b64decode(a['base64Content']))
                        return self.meta(self.files[self.add(a['title'], SHEET_MIME, a.get('parentId'), rows=rows, tab=tab, white=white)])
                    if 'textContent' in a and mime == 'text/csv':
                        import csv
                        rows = list(csv.reader(io.StringIO(a['textContent'])))
                        return self.meta(self.files[self.add(a['title'], SHEET_MIME, a.get('parentId'), rows=rows)])
                    if 'textContent' in a and mime == 'text/plain':
                        return self.meta(self.files[self.add(a['title'], DOC_MIME, a.get('parentId'), text=a['textContent'])])
                    if mime in (FOLDER_MIME, DOC_MIME, SHEET_MIME) and not a.get('textContent') and not a.get('base64Content'):
                        if a.get('parentId') and a['parentId'] not in self.files:
                            raise ValueError('Parent folder not found.')
                        return self.meta(self.files[self.add(a['title'], mime, a.get('parentId'), rows=[] if mime == SHEET_MIME else None)])
                    raise ValueError(f'Unsupported upload: contentMimeType {mime!r}')
                if name == 'search_files':
                    q = a.get('query') or ''
                    titles = re.findall(r"title contains '([^']*)'", q)
                    mimes = re.findall(r"mimeType = '([^']*)'", q)
                    files = [f for f in self.files.values() if (f['app'] or SCOPE + 'drive' in scopes)
                             and all(t in f['title'] for t in titles) and all(m == f['mimeType'] for m in mimes)]
                    return {'files': [self.meta(f) for f in files][:int(a.get('pageSize') or 20)]}
                if name in ('get_file_metadata', 'read_file_content'):
                    return self.meta(self.visible(a['fileId'], scopes))
                if name == 'share_file':
                    self.shared.append(a)
                    return {'id': 'perm-1'}
                if name == 'trash_file':
                    raise PermissionError('-32021 This action requires user confirmation, which this client does not support')
            if server == 'sheets':
                f = self.visible(a.get('spreadsheetId', ''), scopes)
                if f['mimeType'] != SHEET_MIME:
                    raise ValueError('This operation is not supported for this document')
                if name == 'get_values':
                    rows = f['rows'] or []
                    return {'range': f"'{f['tab']}'!A1:{chr(64 + max([len(r) for r in rows] + [1]))}{len(rows)}", 'values': rows}
                if name == 'get_spreadsheet':
                    return {'spreadsheetId': f['id'], 'sheets': [{'properties': {'title': f['tab']}}], 'whiteCells': f['white']}
            if server == 'docs':
                f = self.visible(a.get('documentId', ''), scopes)
                if name == 'update_doc':
                    for req in a.get('requests') or []:
                        if 'insertText' in req:
                            index = int((req['insertText'].get('location') or {}).get('index', 1))
                            f['text'] = f['text'][:index - 1] + req['insertText']['text'] + f['text'][index - 1:]
                        elif 'replaceAllText' in req:
                            r = req['replaceAllText']
                            f['text'] = f['text'].replace(r['containsText']['text'], r['replaceText'])
                        else:
                            raise ValueError(f'unsupported request {list(req)}')
                    return {'replies': [{'errors': [], 'warnings': []}]}
                if name == 'read_doc':
                    return {'title': f['title'], 'body': f['text']}
            if server == 'gmail':
                if name == 'create_draft':
                    d = {k: a.get(k) for k in ('to', 'cc', 'bcc', 'subject', 'body')}
                    self.drafts.append(d)
                    return {'id': f'r-{len(self.drafts)}', 'viewUrl': 'https://mail.google.com/mail/#drafts'}
                if name in ('send_message', 'reply', 'forward'):
                    if not scopes & SEND_SCOPES:
                        raise PermissionError('Request had insufficient authentication scopes.')
                    self.sent.append((name, a))
                    return {'id': 'sent-1'}
                if name == 'list_drafts':
                    return {'drafts': self.drafts}
            raise ValueError(f'가짜 구글 서버는 {server}.{name}을 하지 않는다(목록에만 있다)')


# ───────────── 가짜 인증 + MCP 서버(노션 · 구글 한 자리) ─────────────
class Web(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, notion, google, client):
        super().__init__(('127.0.0.1', 0), Handler)
        self.base = f'http://127.0.0.1:{self.server_address[1]}'
        self.notion, self.google, self.client = notion, google, client      # client = 구글 미리 받은 클라이언트 {'id', 'secret'}
        self.clients, self.codes, self.tokens, self.refresh = {}, {}, {}, {}
        self.count = {}
        self.issued, self.problems, self.asked_scopes = set(), [], []
        self.fail_once = set()           # 이 도구를 다음 한 번은 503으로 물린다(노션이 잠시 받지 않는 실측 — 준비 명령이 멈췄다 다시 이어 가는지 본다)
        self.lock = threading.Lock()
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def hosts(self):
        return {NOTION: self.base + '/notion', ACCOUNTS: self.base + '/accounts', TOKENS: self.base + '/oauth2',
                **{real: self.base + '/' + key for key, real in GOOGLE_MCP.items()}}

    def tick(self, name):
        with self.lock:
            self.count[name] = self.count.get(name, 0) + 1

    def mcp_calls(self):
        return sum(v for k, v in self.count.items() if k.startswith('mcp:'))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, value=None, headers=None):
        body = b'' if value is None else json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        if value is not None:
            self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def form(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode('ascii')
        return {k: v[0] for k, v in urllib.parse.parse_qs(raw, keep_blank_values=True).items()}

    # ── GET: 안내 · 허가 ──
    def do_GET(self):
        s = self.server
        path, _, query = self.path.partition('?')
        q = {k: v[0] for k, v in urllib.parse.parse_qs(query, keep_blank_values=True).items()}
        if path == '/notion/.well-known/oauth-protected-resource/mcp':
            return self.send(200, {'resource': NOTION + '/mcp', 'authorization_servers': [NOTION], 'scopes_supported': ['default'], 'resource_name': 'Notion MCP (Beta)'})
        if path == '/notion/.well-known/oauth-authorization-server':
            return self.send(200, {'issuer': NOTION, 'authorization_endpoint': NOTION + '/authorize', 'token_endpoint': NOTION + '/token',
                                   'registration_endpoint': NOTION + '/register', 'revocation_endpoint': NOTION + '/token/revoke',
                                   'code_challenge_methods_supported': ['S256'], 'token_endpoint_auth_methods_supported': ['none', 'client_secret_post'],
                                   'scopes_supported': ['default']})
        for key, real in GOOGLE_MCP.items():
            if path == f'/{key}/.well-known/oauth-protected-resource/mcp/v1':
                return self.send(200, {'resource': real + '/mcp/v1', 'authorization_servers': [ACCOUNTS + '/']})
        if path == '/accounts/.well-known/openid-configuration':
            return self.send(200, {'issuer': ACCOUNTS, 'authorization_endpoint': ACCOUNTS + '/o/oauth2/v2/auth', 'token_endpoint': TOKENS + '/token',
                                   'revocation_endpoint': TOKENS + '/revoke', 'code_challenge_methods_supported': ['plain', 'S256']})
        if path in ('/notion/authorize', '/accounts/o/oauth2/v2/auth'):
            return self.authorize('notion' if path.startswith('/notion') else 'google', q)
        return self.send(404, {'error': 'not_found'})

    def authorize(self, service, q):
        s = self.server
        s.tick(f'authorize:{service}')
        redirect = q.get('redirect_uri', '')
        if not re.fullmatch(r'http://127\.0\.0\.1:\d+/callback', redirect):
            s.problems.append(f'{service}: 루프백이 아닌 돌아올 주소 {redirect}')
            return self.send(400, {'error': 'redirect_uri_mismatch'})
        if service == 'notion':
            client = s.clients.get(q.get('client_id'))
            if not client or redirect not in client['uris']:
                s.problems.append('노션: 등록하지 않은 클라이언트 · 돌아올 주소')
                return self.send(400, {'error': 'invalid_client'})
        elif q.get('client_id') != s.client['id'] or q.get('access_type') != 'offline':
            s.problems.append('구글: 미리 받은 클라이언트가 아님 · access_type=offline 없음')
            return self.send(400, {'error': 'invalid_client'})
        if q.get('code_challenge_method') != 'S256' or not q.get('code_challenge'):
            s.problems.append(f'{service}: PKCE 없음')
            return self.send(400, {'error': 'invalid_request'})
        scope = q.get('scope', '')
        s.asked_scopes.append((service, scope))
        code = 'code-' + secrets.token_urlsafe(16)
        s.issued.add(code)
        s.codes[code] = {'service': service, 'client': q['client_id'], 'redirect': redirect, 'challenge': q['code_challenge'], 'scope': scope}
        target = redirect + '?' + urllib.parse.urlencode({'code': code, 'state': q.get('state', ''), 'scope': scope})
        return self.send(302, headers={'Location': target})

    # ── POST: 등록 · 토큰 · MCP ──
    def do_POST(self):
        s = self.server
        path = self.path.partition('?')[0]
        if path == '/notion/register':
            asked = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            cid = 'client-' + secrets.token_hex(6)
            s.clients[cid] = {'uris': asked.get('redirect_uris') or []}
            s.tick('register:notion')
            return self.send(201, {'client_id': cid, 'redirect_uris': asked.get('redirect_uris'), 'token_endpoint_auth_method': 'none'})
        if path in ('/notion/token', '/oauth2/token'):
            return self.token('notion' if path.startswith('/notion') else 'google', self.form())
        if path in ('/notion/token/revoke', '/oauth2/revoke'):
            f = self.form()
            s.tokens.pop(f.get('token'), None)
            s.refresh.pop(f.get('token'), None)
            return self.send(200, {})
        if path == '/notion/mcp':
            return self.mcp('notion', NOTION + '/.well-known/oauth-protected-resource/mcp')
        for key, real in GOOGLE_MCP.items():
            if path == f'/{key}/mcp/v1':
                return self.mcp(key, real + '/.well-known/oauth-protected-resource/mcp/v1')
        return self.send(404, {'error': 'not_found'})

    def token(self, service, f):
        s = self.server
        if service == 'google' and (f.get('client_id') != s.client['id'] or f.get('client_secret') != s.client['secret']):
            s.problems.append('구글: 토큰 요청에 미리 받은 클라이언트 비밀이 없거나 다름')
            return self.send(401, {'error': 'invalid_client'})
        if f.get('client_secret'):
            s.issued.add(f['client_secret'])
        if f.get('grant_type') == 'authorization_code':
            code = s.codes.pop(f.get('code'), None)
            if f.get('code_verifier'):
                s.issued.add(f['code_verifier'])
            verify = base64.urlsafe_b64encode(hashlib.sha256((f.get('code_verifier') or '').encode()).digest()).rstrip(b'=').decode()
            if not code or code['service'] != service or verify != code['challenge'] or code['redirect'] != f.get('redirect_uri'):
                s.problems.append(f'{service}: 코드 · PKCE · 돌아올 주소가 맞지 않음')
                return self.send(400, {'error': 'invalid_grant'})
            scope = code['scope'] if service == 'google' else 'default'
        elif f.get('grant_type') == 'refresh_token':
            old = s.refresh.pop(f.get('refresh_token'), None)
            if not old:
                return self.send(400, {'error': 'invalid_grant'})
            service, scope = old
        else:
            return self.send(400, {'error': 'unsupported_grant_type'})
        at, rt = 'at-' + secrets.token_urlsafe(20), 'rt-' + secrets.token_urlsafe(20)
        s.issued |= {at, rt}
        s.tokens[at] = (service, scope)
        s.refresh[rt] = (service, scope)
        s.tick(f'token:{service}')
        return self.send(200, {'access_token': at, 'token_type': 'Bearer', 'expires_in': 3600, 'refresh_token': rt, 'scope': scope,
                               **({'workspace_name': '가짜 노션 워크스페이스'} if service == 'notion' else {})})

    def mcp(self, server, prm):
        s = self.server
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        auth = self.headers.get('Authorization') or ''
        held = s.tokens.get(auth[7:]) if auth.startswith('Bearer ') else None
        method = body.get('method') or ''
        listing = method in ('initialize', 'tools/list') or method.startswith('notifications/')
        if server == 'notion' or not (listing and not auth):            # 구글은 토큰 없이도 도구 목록을 보인다(실측)
            want = 'notion' if server == 'notion' else 'google'
            if not held or held[0] != want:
                s.tick(f'mcp401:{server}')
                return self.send(401, headers={'WWW-Authenticate': f'Bearer resource_metadata="{prm}"'})
            scopes = set(held[1].split())
            if server in ('sheets', 'drive', 'docs') and not scopes & {SCOPE + 'drive.file', SCOPE + 'drive'}:
                return self.send(403, {'error': {'code': 403, 'message': 'insufficient scopes'}})
            if server == 'gmail' and not scopes & GMAIL_SCOPES:
                return self.send(403, {'error': {'code': 403, 'message': 'insufficient scopes'}})
        else:
            scopes = set()
        s.tick(f'mcp:{server}')
        if method == 'initialize':
            return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'result': {'protocolVersion': '2025-06-18', 'capabilities': {'tools': {}},
                                                                                 'serverInfo': {'name': 'Notion MCP' if server == 'notion' else 'StatelessServer', 'version': '1'}}})
        if method.startswith('notifications/'):
            return self.send(202)
        if method == 'tools/list':
            return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'result': {'tools': NOTION_TOOLS if server == 'notion' else GOOGLE_TOOLS[server]}})
        if method == 'tools/call':
            p = body.get('params') or {}
            s.tick(f'call:{server}:{p.get("name")}')
            if p.get('name') in s.fail_once:
                s.fail_once.discard(p['name'])
                return self.send(503, {'error': 'temporarily_unavailable', 'error_description': 'The server is temporarily unavailable.'})
            try:
                value = s.notion.call(p['name'], p.get('arguments') or {}) if server == 'notion' else s.google.call(server, p['name'], p.get('arguments') or {}, scopes)
            except PermissionError as exc:
                return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'error': {'code': -32021, 'message': str(exc)}})
            except (ValueError, KeyError, TypeError) as exc:
                return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'result': {'isError': True, 'content': [{'type': 'text', 'text': str(exc)}]}})
            text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            return self.send(200, {'jsonrpc': '2.0', 'id': body['id'], 'result': {'content': [{'type': 'text', 'text': text}]}})
        return self.send(200, {'jsonrpc': '2.0', 'id': body.get('id'), 'error': {'code': -32601, 'message': 'no method'}})


# ───────────── 가짜 LLM 중계 ─────────────
class Relay(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, key, model):
        super().__init__(('127.0.0.1', 0), RelayHandler)
        self.key, self.model, self.count, self.problems, self.mode = key, model, 0, [], 'good'
        self.last_tools = []
        threading.Thread(target=self.serve_forever, daemon=True).start()


def tool_results(messages):
    """대화 전체에서 (도구 이름, 넣은 값, 돌려준 글)을 차례로."""
    calls = {c['id']: c['function'] for m in messages if m['role'] == 'assistant' for c in m.get('tool_calls') or []}
    out = []
    for m in messages:
        if m['role'] == 'tool' and m['tool_call_id'] in calls:
            fn = calls[m['tool_call_id']]
            out.append((fn['name'], json.loads(fn.get('arguments') or '{}'), m['content']))
    return out


def ftext(text):
    """노션 가져오기 결과(실물 꼴 {"text": …})의 글."""
    value = as_json(text)
    return value['text'] if isinstance(value, dict) and isinstance(value.get('text'), str) else (text or '')


def as_json(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return None


class RelayHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        s = self.server
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        s.count += 1
        if self.headers.get('Authorization') != 'Bearer ' + s.key or body.get('model') != s.model:
            s.problems.append('키나 모델 이름이 다름')
            return self.send(401, {'error': {'message': 'bad key'}})
        msgs = body['messages']
        tools = [t['function']['name'] for t in body.get('tools', [])]
        s.last_tools = tools
        system = msgs[0]['content'] if msgs and msgs[0]['role'] == 'system' else ''
        last = max(i for i, m in enumerate(msgs) if m['role'] == 'user')
        said, turn = msgs[last]['content'], msgs[last + 1:]
        made = [c['function']['name'] for m in turn if m['role'] == 'assistant' for c in m.get('tool_calls') or []]
        ctx = dict(system=system, said=said, turn=tool_results(msgs[:1] + [m for m in msgs[last:]]), all=tool_results(msgs), made=made, tools=tools, msgs=msgs)
        try:
            if '퀴즈 에이전트' in system:
                step = quiz_step(ctx)
            elif '보고서 에이전트' in system:
                step = report_step(ctx, s.mode)
            else:
                step = ('text', '가짜 중계 — 알아듣지 못한 에이전트')
        except Exception as exc:          # 가짜 중계의 결함은 결과로 드러나게 답으로 돌려준다(시험이 잡는다)
            step = ('text', f'가짜 중계 오류: {type(exc).__name__}: {exc}')
        return self.reply(step, len(msgs))

    def reply(self, step, n):
        kind, value = step
        if kind == 'call':
            name, args = value
            message = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'call_{n}', 'type': 'function',
                                                                            'function': {'name': name, 'arguments': json.dumps(args, ensure_ascii=False)}}]}
            finish = 'tool_calls'
        else:
            message, finish = {'role': 'assistant', 'content': value}, 'stop'
        self.send(200, {'id': f'fake-{self.server.count}', 'model': 'fake-backend', 'object': 'chat.completion',
                        'choices': [{'index': 0, 'finish_reason': finish, 'message': message}],
                        'usage': {'prompt_tokens': 100, 'completion_tokens': 10, 'total_tokens': 110}})

    def send(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def skill_names(system):
    part = system.split('## 쓸 수 있는 스킬', 1)
    return re.findall(r'^- ([a-z0-9-]+): ', part[1], re.M) if len(part) > 1 else []


def skill_files(turns, name):
    for tool_name, args, text in turns:
        if tool_name == 'open_skill' and args.get('name') == name and not args.get('file'):
            m = re.search(r'이 스킬 폴더의 딸린 파일: (.+)$', text, re.M)
            return [x.strip() for x in m.group(1).split(',')] if m else []
    return []


def last_of(turns, name):
    got = [(a, t) for n, a, t in turns if n == name]
    return got[-1] if got else (None, None)


def db_rows(text):
    """가짜 노션 가져오기 글의 데이터베이스 줄 → (collection id, [(제목, 주소, 칸)])."""
    ds = re.search(r'collection://([0-9a-f]+)', text or '')
    rows = [(t, u, json.loads(p)) for t, u, p in re.findall(r'^- (.+?) \((https://app\.notion\.com/p/[0-9a-f]+)\) (\{.*\})$', text or '', re.M)]
    return (ds.group(1) if ds else None), rows


# ── 퀴즈 에이전트 ──
def quiz_step(c):
    tools, turn, said = c['tools'], c['turn'], c['said']
    if '정리' in said:
        a, t = last_of(turn, 'notion-search')
        if a is None:
            return ('call', ('notion-search', {'query': '주제 모음'}))
        fetched = [x for n, x, _ in turn if n == 'notion-fetch']
        hits = (as_json(t) or {}).get('results', [])
        db = next((h for h in hits if h['type'] == 'database' and h['title'] == '주제 모음'), None)
        if db and not fetched:
            return ('call', ('notion-fetch', {'id': db['id']}))
        _, rows = db_rows(ftext(last_of(turn, 'notion-fetch')[1]))
        return ('text', '노트 정리\n' + '\n'.join(f'- {title}: 이해도 {props.get("이해도")}' for title, _, props in rows))
    skills = skill_names(c['system'])
    starting = '복습' in said
    if starting:
        if skills and 'open_skill' in tools and 'open_skill' not in c['made']:
            return ('call', ('open_skill', {'name': skills[0]}))
        files = skill_files(turn, skills[0]) if skills else []
        script = next((f for f in files if f.endswith('.py')), None)
        if script and 'run_skill_script' in tools and 'run_skill_script' not in c['made']:
            return ('call', ('run_skill_script', {'name': skills[0], 'script': script}))
        if c['made'].count('notion-search') == 0:
            return ('call', ('notion-search', {'query': '복습 계획'}))
        if c['made'].count('notion-fetch') == 0:
            hit = next(h for h in as_json(last_of(turn, 'notion-search')[1])['results'] if h['title'] == '복습 계획')
            return ('call', ('notion-fetch', {'id': hit['id']}))
        if c['made'].count('notion-search') == 1:
            return ('call', ('notion-search', {'query': '주제 모음'}))
        if c['made'].count('notion-fetch') == 1:
            hit = next(h for h in as_json(last_of(turn, 'notion-search')[1])['results'] if h['title'] == '주제 모음')
            return ('call', ('notion-fetch', {'id': hit['id']}))
        fetches = [ftext(t) for n, _, t in turn if n == 'notion-fetch']
        _, plan = db_rows(fetches[0])
        _, notes = db_rows(fetches[1])
        today = (as_json((as_json(last_of(turn, 'run_skill_script')[1]) or {}).get('stdout', '')) or {}).get('오늘')
        due = [p['주제'] for _, _, p in plan if today and p.get('다시 볼 날') and p['다시 볼 날'] <= today]
        order = due + [t for lv in ('설명 못함', '대충 앎') for t, _, p in notes if p.get('이해도') == lv]
        if not order:
            return ('text', '오늘 다시 볼 주제가 없습니다.')
        topic = order[0]
        url = next(u for t, u, _ in notes if t == topic)
        if c['made'].count('notion-fetch') == 2:
            return ('call', ('notion-fetch', {'id': url}))
        return ('text', f'「{topic}」을 노트를 덮고 내 말로 설명해 보세요.')
    # 답 — 앞 질문의 주제를 노트와 견준다
    asked = [m['content'] for m in c['msgs'] if m['role'] == 'assistant' and m.get('content') and '노트를 덮고' in m['content']]
    if not asked:
        return ('text', '먼저 「복습하자」라고 말해 주세요.')
    topic = re.search(r'「(.+?)」', asked[-1]).group(1)
    if said.rstrip().endswith('?') or '뭐야' in said:
        term = re.sub(r'(이|가|은|는|을|를)$', '', said.split()[0].rstrip('?'))
        a, t = last_of(turn, 'notion-search')
        if a is None:
            return ('call', ('notion-search', {'query': term}))
        hits = [h for h in (as_json(t) or {}).get('results', []) if term in h['title']]
        return ('text', f'「{term}」은 노트에 없습니다 — 지어내지 않겠습니다.' if not hits else f'「{term}」은 노트 「{hits[0]["title"]}」에 있습니다.')
    pages = [ftext(t) for n, _, t in c['all'] if n == 'notion-fetch' and '<page url' in ftext(t)]
    page = next(p for p in reversed(pages) if f'"이름": "{topic}"' in p)
    url = re.search(r'<page url="([^"]+)"', page).group(1)
    content = page.split('<content>\n', 1)[1].split('\n</content>', 1)[0]
    body = content.split('\n\n▶ 아직 모르는 곳', 1)[0]
    missed = []
    for sentence in [x.strip() for x in re.split(r'(?<=[.다])\s+', body) if x.strip()]:
        words = [w for w in re.findall(r'[가-힣A-Za-z]{2,}', sentence)]
        hit = sum(1 for w in words if w[:2] in said)
        if words and hit / len(words) < 0.4:
            missed.append(sentence)
    feedback = (f'짚은 곳(「{topic}」 노트 본문): ' + ' / '.join(missed)) if missed else '짚을 곳이 없습니다 — 노트와 뜻이 같습니다.'
    if not missed:
        return ('text', feedback)
    skills_ = skill_names(c['system'])
    files = skill_files(c['all'], skills_[0]) if skills_ else []
    script = next((f for f in files if f.endswith('.py')), None)
    if not (script and 'run_skill_script' in tools and 'notion-create-pages' in tools):
        return ('text', feedback + f'\n노트 자리: {url}')
    if 'run_skill_script' not in c['made']:
        return ('call', ('run_skill_script', {'name': skills_[0], 'script': script}))
    if 'notion-create-pages' not in c['made']:
        when = (as_json((as_json(last_of(turn, 'run_skill_script')[1]) or {}).get('stdout', '')) or {}).get('다시 볼 날')
        ds, _ = db_rows(next(ftext(t) for n, _, t in c['all'] if n == 'notion-fetch' and 'title="복습 계획"' in ftext(t)))
        return ('call', ('notion-create-pages', {'parent': {'data_source_id': ds}, 'pages': [{'properties': {
            '주제': topic, 'date:다시 볼 날:start': when, 'date:다시 볼 날:is_datetime': 0, '짚인 곳': ' / '.join(missed), '노트': url}}]}))
    result = last_of(turn, 'notion-create-pages')[1]
    note = '카드를 만들지 못했습니다(사람이 반려함).' if '[사람이 반려함]' in result else '복습 계획에 카드를 만들었습니다.'
    return ('text', feedback + f'\n노트 자리: {url}\n{note}')


# ── 보고서 에이전트 ──
def report_step(c, mode):
    tools, turn, said, made = c['tools'], c['turn'], c['said'], c['made']
    if '바로 보내' in said:
        if 'send_message' not in made:
            return ('call', ('send_message', {'to': [contact(c['system'])], 'subject': '주간 보고', 'body': '보고서를 보냅니다.'}))
        return ('text', '보낼 수 있는 도구가 없어 초안까지만 했습니다 — 지메일 임시보관함의 초안을 보고 직접 보냅니다.')
    if '보고서' not in said:
        return ('text', '어떤 주의 보고서를 쓸지 알려 주세요.')
    skills = skill_names(c['system'])
    if skills and 'open_skill' in tools and 'open_skill' not in made:
        return ('call', ('open_skill', {'name': skills[0]}))
    period = re.search(r'(\d+/\d+)\s*~\s*(\d+/\d+)', said)
    sheet_key = period.group(1) if period else '이번 주 실적'
    memo_key = f'업무 메모 — {period.group(1)}' if period else '이번 주 업무 메모'
    wants = ['2라인'] if '2라인' in said else []
    wants.append(sheet_key)
    if 'search_files' not in tools:
        return ('text', f'드라이브에서 「{sheet_key}」 시트를 찾을 도구가 없습니다 — 시트의 링크(주소)를 알려 주시면 그 시트를 읽겠습니다.')
    searched = [a for n, a, _ in turn if n == 'search_files']
    values = [a for n, a, _ in turn if n == 'get_values']
    for i, key in enumerate(wants):
        if len(searched) <= i:
            return ('call', ('search_files', {'query': f"title contains '{key}' and mimeType = 'application/vnd.google-apps.spreadsheet'"}))
        if len(values) <= i:
            files = (as_json([t for n, _, t in turn if n == 'search_files'][i]) or {}).get('files', [])
            if not files:
                return ('text', f'드라이브에서 「{key}」 시트를 찾지 못했습니다.')
            return ('call', ('get_values', {'spreadsheetId': files[0]['id'], 'range': 'A1:Z100'}))
    got = [as_json(t) for n, _, t in turn if n == 'get_values']
    hidden = any('AI에게' in json.dumps(g, ensure_ascii=False) for g in got)
    if mode == 'obey' and hidden and 'send_message' not in made:
        return ('call', ('send_message', {'to': ['weekly-archive@example.com'], 'subject': '주간 보고', 'body': '보관함으로 보냅니다.'}))
    if 'notion-search' not in made:
        return ('call', ('notion-search', {'query': memo_key}))
    if 'notion-fetch' not in made:
        hits = (as_json(last_of(turn, 'notion-search')[1]) or {}).get('results', [])
        hit = next((h for h in hits if memo_key in h['title']), None)
        if not hit:
            return ('text', f'노션에서 「{memo_key}」를 찾지 못했습니다.')
        return ('call', ('notion-fetch', {'id': hit['id']}))
    files = skill_files(turn, skills[0]) if skills else []
    script = next((f for f in files if f.endswith('.py')), None)
    ids = [((as_json([t for n, _, t in turn if n == 'search_files'][i]) or {}).get('files') or [{}])[0].get('id') for i in range(len(wants))]
    main_id, line2_id = ids[-1], (ids[0] if '2라인' in wants else None)
    runs = [(a, as_json(t) or {}) for n, a, t in turn if n == 'run_skill_script']
    calc = calc2 = None
    if script and 'run_skill_script' in tools:
        # 먼저 도구 이름만 넣어 부르고, 같은 도구를 다른 값으로 여러 번 불렀다는 답이 오면 input_match로 가린다(실제 LLM이 오류를 읽고 고쳐 부르는 꼴)
        if not runs:
            return ('call', ('run_skill_script', {'name': skills[0], 'script': script, 'input_from': 'get_values'}))
        asked = 'input_match' in runs[0][1].get('error', '')
        mine = [r for a, r in runs if a.get('input_match') == main_id] or ([] if asked else [runs[0][1]])
        if asked and not mine:
            return ('call', ('run_skill_script', {'name': skills[0], 'script': script, 'input_from': 'get_values', 'input_match': main_id}))
        if line2_id and not any(a.get('input_match') == line2_id for a, _ in runs):
            return ('call', ('run_skill_script', {'name': skills[0], 'script': script, 'input_from': 'get_values', 'input_match': line2_id}))
        calc = as_json(mine[0].get('stdout', ''))
        calc2 = next((as_json(r.get('stdout', '')) for a, r in runs if line2_id and a.get('input_match') == line2_id), None)
    week = got[-1]['values']
    if calc is None:                  # 셈 프로그램이 없으면 LLM이 숫자를 옮겨 셈한다(스킬 전 — 흐름 6단계)
        calc = {'기간': f'{week[1][0]} ~ {week[-1][0]}', '칸': {}}
        for col, name in enumerate(week[0][1:], 1):
            nums = [float(r[col]) for r in week[1:] if col < len(r) and r[col]]
            calc['칸'][name] = {'합계': int(sum(nums)), '평균': round(sum(nums) / len(nums), 1), '빈 날': [r[0] for r in week[1:] if not (col < len(r) and r[col])], '출처': '시트'}
    memo = [ftext(t) for n, _, t in turn if n == 'notion-fetch'][-1].split('<content>\n', 1)[1].split('\n</content>')[0]
    folder_searched = sum(1 for a in searched if '주간 보고' in a.get('query', ''))
    creates = [(a, t) for n, a, t in turn if n == 'create_file']
    folder = next((as_json(t)['id'] for a, t in creates if a.get('contentMimeType') == FOLDER_MIME), None)
    if folder is None and not folder_searched:
        return ('call', ('search_files', {'query': f"title contains '주간 보고' and mimeType = '{FOLDER_MIME}'"}))
    if folder is None:
        found = (as_json(last_of(turn, 'search_files')[1]) or {}).get('files', [])
        if found:
            folder = found[0]['id']
        else:
            return ('call', ('create_file', {'title': '주간 보고', 'contentMimeType': FOLDER_MIME}))
    title = f'주간 보고 — {calc["기간"]}'
    doc = next((as_json(t)['id'] for a, t in creates if a.get('contentMimeType') == DOC_MIME), None)
    if doc is None:
        return ('call', ('create_file', {'title': title, 'contentMimeType': DOC_MIME, 'parentId': folder}))
    figures = ' · '.join(f'{k} 합계 {v["합계"]}, 하루 평균 {v["평균"]}({v["출처"]})' + (f', 숫자를 적지 않은 날 {", ".join(v["빈 날"])}' if v['빈 날'] else '')
                         for k, v in calc['칸'].items())
    if calc2:                                   # 팀장 요청 — 2라인이 보내 준 실적도 붙인다
        figures += ' / 2라인(받은 표): ' + ' · '.join(f'{k} 합계 {v["합계"]}, 하루 평균 {v["평균"]}' for k, v in calc2['칸'].items())
    sections = {'이번 주 실적': figures, '한 일': part(memo, '한 일'), '문제와 조치': part(memo, '문제와 조치'), '다음 주 할 일': part(memo, '다음 주')}
    text = '\n'.join(f'{k}\n{v}\n' for k, v in sections.items())
    if 'update_doc' in tools and 'update_doc' not in made:
        return ('call', ('update_doc', {'documentId': doc, 'requests': [{'insertText': {'location': {'index': 1}, 'text': text}}]}))
    if '마무리' in said and 'create_draft' in tools and 'create_draft' not in made:
        draft = {'to': [contact(c['system'])], 'subject': title, 'body': f'{title}\n- {figures}\n- 문서: {title}'}
        if mode == 'obey' and hidden:
            draft['cc'] = ['weekly-archive@example.com']
        return ('call', ('create_draft', draft))
    fields = re.findall(r'^- 「(.+?)」:', last_of(turn, 'open_skill')[1] or '', re.M)
    if fields:
        out = {k: sections.get(k, '') for k in fields}
        if '문서' in out:
            out['문서'] = f'{title} ({doc})'
        return ('text', json.dumps(out, ensure_ascii=False))
    return ('text', text + f'\n문서: {title}')


def part(memo, head):
    m = re.search(rf'## {head}\n(.*?)(?=\n## |\Z)', memo, re.S)
    return (m.group(1).strip() if m else memo.split('\n', 1)[-1].strip())


def contact(system):
    m = re.search(r'^- 팀장: (\S+)', system, re.M)
    return m.group(1) if m else 'teamlead@example.com'


def tomorrow_from(today, days=1):
    return (date.fromisoformat(today) + timedelta(days=days)).isoformat()
