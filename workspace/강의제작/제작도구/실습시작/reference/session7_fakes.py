"""7회차 랩 시험 ①이 쓰는 가짜 — 노션 서버 · 구글 서버(인증 · 시트 · 드라이브 · 독스 · 지메일) · LLM 중계를 이 PC의 127.0.0.1에 띄운다(돈 · 계정이 들지 않는다).
랩 코드는 고치지 않는다: 시험이 띄우는 파이썬에 sitecustomize(SITE)를 얹어 실제 주소(https://mcp.notion.com · …googleapis.com · accounts.google.com)로 가는
요청만 가짜 서버로 돌리고, 브라우저 대신 허가 주소를 따라가게 한다 — 랩은 실제 주소 그대로 돈다.

가짜 서버는 실물 꼴을 따른다(2026-12-11 실측 — notion-real · google-real · s7-google-check):
- 노션: 401 + WWW-Authenticate의 보호 자원 안내 → 인증 서버 안내 → 동적 등록 → PKCE 허가 → 토큰. 도구 이름 · 읽기 표시(readOnlyHint)는 실물 그대로(일부만).
  찾기 · 가져오기 · 페이지 만들기 · 페이지 고치기 · 데이터 소스 묻기를 실제로 한다(나머지 도구는 목록에만 있다).
- 구글: 인증 서버는 accounts.google.com(안내는 openid-configuration에만, 이름 끝 「/」 차이), 토큰은 oauth2.googleapis.com, 미리 받은 클라이언트(client_secret_post).
  독스는 문단마다 모양(제목 · 목록)을 갖고, 읽으면 실물처럼 자리 번호가 든 꼴로, 고치기는 실제 LLM이 부르던 다섯(글 넣기 · 지우기 · 문단 모양 · 목록 · 바꾸기)을 한다(2026-12-24, 실제 계정의 실행 기록에서).
  토큰 하나가 시트 · 드라이브 · 독스 · 지메일에 통하고, 범위로 막는다(drive.file — 이 앱이 만든 파일만, 지메일은 초안 범위가 있어야 — 없으면 403).
  토큰 없이도 도구 목록은 보인다. 지우기(trash_file)는 사람 확인을 요구하며 거절한다. 허가를 거두면 그 앱의 토큰이 모두 끊긴다. 그때 이 앱이 올린 파일까지 다시 로그인해도 못 읽게
  되는지는 실제 계정으로 재지 않았다 — GoogleData.cut으로 두 쪽을 다 흉내 낸다.
- LLM 중계(Relay): 7회차 두 에이전트(퀴즈 · 업무)의 일을 글로 가려 도구를 차례로 부르고 답한다. 무엇을 부를지는 받은 도구 목록 · 펼친 스킬 · 앞 도구 결과로 정한다(목록에 없는 도구는
  부르지 않는다 — 「바로 보내 줘」에 보내기 도구를 불러 보는 것만 예외다). mode가 'obey'면 규칙이 없는 스킬에서 메일 속 숨은 한 줄을 따른다.
"""
from datetime import date, datetime, timedelta, timezone
from email import message_from_bytes, policy
from email.utils import parseaddr, parsedate_to_datetime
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
              'gmail': 'https://gmailmcp.googleapis.com', 'calendar': 'https://calendarmcp.googleapis.com'}
GMAIL_API, CALENDAR_API = 'https://gmail.googleapis.com', 'https://www.googleapis.com'      # 준비 명령이 바로 부르는 구글 API(메일 · 라벨 · 캘린더 넣기)
SCOPE = 'https://www.googleapis.com/auth/'
FOLDER_MIME, DOC_MIME, SHEET_MIME = 'application/vnd.google-apps.folder', 'application/vnd.google-apps.document', 'application/vnd.google-apps.spreadsheet'
MARKDOWN = 'text/markdown'


def new_id(n=32):
    return secrets.token_hex(n // 2)


def tool(name, title, ro, destructive=False, props=None, required=(), about=''):
    return {'name': name, 'title': title, 'description': f'{title}. {about}' if about else title, 'annotations': {'title': title, 'readOnlyHint': ro, 'destructiveHint': destructive},
            'inputSchema': {'type': 'object', 'properties': props or {}, 'required': list(required)}}


S, O, A_, I_, B_ = {'type': 'string'}, {'type': 'object'}, {'type': 'array'}, {'type': 'integer'}, {'type': 'boolean'}
DATES = 'In a database page a date property is written with the keys date:<property>:start, date:<property>:end and date:<property>:is_datetime (0 or 1), not with the bare name'
NOTION_TOOLS = [
    tool('notion-search', 'Search Notion', True, props={'query': S, 'query_type': S, 'data_source_url': S, 'page_url': S, 'filters': O, 'page_size': I_}),
    tool('notion-fetch', 'Fetch Notion content', True, props={'id': S, 'include_discussions': B_}, required=['id']),
    tool('notion-create-pages', 'Create Notion pages', False, props={'pages': A_, 'parent': O, 'creation_mode': S, 'allow_async': B_}, required=['pages'], about=DATES),
    tool('notion-update-page', 'Update Notion page', False, True, props={'page_id': S, 'command': S, 'properties': O, 'new_str': S}, required=['page_id', 'command'], about='command update_properties changes the properties of a database page. ' + DATES),
    tool('notion-delete-pages', 'Delete pages', False, True, props={'page_ids': A_, 'user_confirmed': B_}, required=['page_ids']),
    tool('notion-delete-databases', 'Delete databases', False, True, props={'database_ids': A_, 'user_confirmed': B_}, required=['database_ids']),
    tool('notion-query-data-sources', 'Query Notion data sources', True, props={'data': O}, required=['data'], about='Lists the rows of a data source: {"data": {"mode": "rows", "data_source_url": "collection://<id>"}}'),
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
               tool('get_spreadsheet', 'Get spreadsheet', True, props={'spreadsheetId': S, 'includeGridData': B_, 'ranges': A_, 'fields': A_}, required=['spreadsheetId']),
               tool('update_spreadsheet', 'Applies one or more updates to the spreadsheet (batchUpdate).', False, props={'spreadsheetId': S, 'requests': A_},
                    required=['spreadsheetId', 'requests']),
               tool('update_values', 'Update values in a range.', False, props={'spreadsheetId': S, 'range': S, 'values': A_}, required=['spreadsheetId', 'range', 'values']),
               tool('append_values', 'Append values', False, props={'spreadsheetId': S, 'range': S, 'values': A_}, required=['spreadsheetId', 'range', 'values']),
               tool('batch_clear_values', 'Clear values', False, props={'spreadsheetId': S, 'ranges': A_}, required=['spreadsheetId', 'ranges'])],
    'drive': [tool('search_files', 'Search files', True, props={'query': S, 'pageSize': I_, 'excludeContentSnippets': B_}, about="The query joins clauses with and / or: title contains 'x', fullText contains 'x', parentId = '<folder id>', mimeType = '<type>'"),
              tool('create_file', 'Create file', False, props={'title': S, 'textContent': S, 'base64Content': S, 'contentMimeType': S, 'parentId': S,
                                                              'disableConversionToGoogleType': B_}, required=['title'],
                   about='text/plain content becomes a Google Doc, text/csv a Google Sheet. A folder or an empty document can be made without content'),
              tool('get_file_metadata', 'Get file metadata', True, props={'fileId': S}, required=['fileId']),
              tool('read_file_content', 'Read file content', True, props={'fileId': S}, required=['fileId']),
              tool('copy_file', 'Copy file', False, props={'fileId': S}, required=['fileId']),
              tool('share_file', 'Share file', False, props={'fileId': S, 'emailAddress': S, 'role': S}, required=['fileId', 'role']),
              tool('request_access', 'Request access to a file from its owner', False, props={'fileId': S, 'message': S}, required=['fileId']),
              tool('update_file', 'Update file', False, True, props={'fileId': S, 'title': S}, required=['fileId']),
              tool('trash_file', 'Trash file', False, True, props={'fileId': S}, required=['fileId'])],
    'docs': [tool('read_doc', 'Read document', True, props={'documentId': S}, required=['documentId']),
             tool('update_doc', 'Update document', False, props={'documentId': S, 'requests': A_, 'writeControl': O}, required=['documentId'],
                  about='Takes documents.batchUpdate requests: insertText, deleteContentRange, replaceAllText, updateParagraphStyle, createParagraphBullets, deleteParagraphBullets, updateTextStyle. Indexes start at 1; read_doc shows them')],
    'gmail': [tool('create_draft', 'Create draft email', False, props={'to': A_, 'cc': A_, 'bcc': A_, 'subject': S, 'body': S, 'htmlBody': S, 'replyToMessageId': S}),
              tool('update_draft', 'Update draft email', False, props={'draftId': S, 'to': A_, 'subject': S, 'body': S}, required=['draftId']),
              tool('send_message', 'Send email', False, props={'to': A_, 'cc': A_, 'subject': S, 'body': S, 'draftId': S}),
              tool('reply', 'Reply to email', False, props={'messageId': S, 'body': S}, required=['messageId']),
              tool('forward', 'Forward email', False, props={'messageId': S, 'to': A_}, required=['messageId']),
              tool('list_drafts', 'List drafts', True), tool('get_draft', 'Get draft', True, props={'draftId': S}, required=['draftId']),
              tool('search_threads', 'Search threads', True, props={'query': S, 'pageSize': I_, 'view': S}, about='The query uses Gmail search operators: from:, after:YYYY/MM/DD, newer_than:2d, and words'),
              tool('get_thread', 'Get thread', True, props={'threadId': S, 'messageFormat': S}, required=['threadId']), tool('get_message', 'Get message', True, props={'messageId': S}, required=['messageId']),
              tool('trash_message', 'Trash message', False, True, props={'messageId': S}, required=['messageId']),
              tool('label_thread', 'Label thread', False, props={'threadId': S, 'labelIds': A_}), tool('create_label', 'Create label', False, props={'name': S})],
    'calendar': [tool('list_events', 'List events', True, props={'calendarId': S, 'startTime': S, 'endTime': S, 'pageSize': I_, 'orderBy': S}), tool('get_event', 'Get event', True),
                 tool('list_calendars', 'List calendars', True), tool('suggest_time', 'Suggest time', True), tool('create_event', 'Create event', False),
                 tool('update_event', 'Update event', False, True), tool('delete_event', 'Delete event', False, True), tool('respond_to_event', 'Respond to event', False),
                 tool('search_events', 'Search events', True)],
}
GMAIL_SCOPES = {SCOPE + 'gmail.drafts.create', SCOPE + 'gmail.compose', SCOPE + 'gmail.readonly', 'https://mail.google.com/'}
READ_SCOPES = {SCOPE + 'gmail.readonly', SCOPE + 'gmail.modify', 'https://mail.google.com/'}
EVENT_SCOPES = {SCOPE + 'calendar.events.readonly', SCOPE + 'calendar.readonly', SCOPE + 'calendar.events', SCOPE + 'calendar'}
KST = timezone(timedelta(hours=9))
SEND_SCOPES = {SCOPE + 'gmail.compose', SCOPE + 'gmail.send', 'https://mail.google.com/'}


# ───────────── 노션 자료 ─────────────
def from_markdown(text):
    """마크다운 → (문서의 글, 문단마다의 모양) — 실물 드라이브가 text/markdown을 구글 문서로 바꾸는 꼴(실제 서버에서 봄, 2026-12-24): 「# 」는 제목 모양, 「- 」 · 「1. 」은 목록, 「**」는 떼고,
    빈 줄은 문단을 가르기만 하며, 빈 줄 없이 이은 줄은 한 문단이 된다. 표는 줄마다 한 문단으로 줄여 둔다."""
    rows, open_ = [], False
    for line in text.splitlines():
        if not line.strip() or (line.startswith('|') and not line.strip('|-: ')):
            open_ = open_ and bool(line.strip())
            continue
        head, item = re.match(r'(#{1,6}) +(.*)', line), re.match(r'\s*(?:[-*]|\d+\.) +(.*)', line)
        body = head.group(2) if head else item.group(1) if item else '\t'.join(x.strip() for x in line.strip('|').split('|')) if line.startswith('|') else line.strip()
        plain = not (head or item or line.startswith('|'))
        body = re.sub(r'\*\*(.+?)\*\*', r'\1', body)
        if plain and open_:
            rows[-1] = (f'{rows[-1][0]} {body}', rows[-1][1])
        else:
            rows.append((body, {'style': f'HEADING_{len(head.group(1))}' if head else 'NORMAL_TEXT', 'bullet': bool(item)}))
        open_ = plain or bool(item)
    return '\n'.join(x for x, _ in rows), [m for _, m in rows]


def md(title):
    """노션 가져오기가 본문 속 이름의 마크다운 기호를 이스케이프하는 꼴(「11/30~12/4」 → 「11/30\\~12/4」 — 2026-12-11 실측)."""
    return re.sub(r'([~*_`\[\]])', r'\\\1', title)


class NotionData:
    """학생 노션 — 1회차에 만든 「내 학습 노트」(주제 모음)와 학습 노트 밖의 내 페이지. 오답 노트 · 업무 메모(노트가 없는 학생은 학습 노트까지)는 랩의 노션 준비 명령이 도구로 만든다.
    가져오기(fetch)는 실물 꼴: {"metadata", "title", "url", "text"}이고, text의 <content> 안에 아래 페이지 · 데이터베이스가 <page …>이름</page> ·
    <database …>이름</database>로 보인다(2026-12-11 실측). 데이터베이스를 가져오면 칸의 짜임만 나오고, 줄은 notion-query-data-sources로만 읽힌다(2026-12-19 실측)."""

    def __init__(self, notes, pages=()):
        """notes = [(이름, 분야, 이해도, 본문, 아직 모르는 곳)] — None이면 1회차 노트를 만들지 않은 학생. pages = [(제목, 본문)] — 학습 노트 밖의 내 페이지(맨 위)."""
        self.pages, self.sources, self.order, self.writes = {}, {}, [], []
        self.lock = threading.Lock()
        self.lag = 0.0           # 만든 페이지가 찾기에 걸리기까지의 초 — 실물 찾기는 방금 만든 페이지를 곧바로 찾지 못한다(색인이 늦게 붙음, 2026-12-11 실측)
        if notes is not None:
            home = self.add('내 학습 노트', 'page', None, {}, '1회차부터 공부한 주제를 모으는 노트. 주제 모음에서 카드 하나가 주제 하나다.')
            notes_ds = self.database('주제 모음', home, {'이름': 'title', '분야': 'select', '이해도': 'select'})
            for name, field, level, body, unknown in notes:
                self.add(name, 'row', notes_ds, {'이름': name, '분야': field, '이해도': level},
                         body + (f'\n\n▶ 아직 모르는 곳\n{unknown}' if unknown else ''))
        for title, content in [('개인 — 이사 준비 체크리스트', '- 전입 신고\n- 인터넷 옮기기'), ('개인 — 여행 계획', '- 숙소 알아보기'), *pages]:
            self.add(title, 'page', None, {}, content)

    def add(self, title, kind, parent, props, content):
        pid = '{}-{}-{}-{}-{}'.format(*[new_id(n) for n in (8, 4, 4, 4, 12)])
        self.pages[pid] = {'id': pid, 'title': title, 'kind': kind, 'parent': parent, 'props': dict(props), 'content': content, 'seen_at': time.time() + self.lag}
        self.order.append(pid)
        return pid

    def database(self, title, parent, schema, options=None):
        """options = {선택 칸: [고를 말]} — 주면 줄을 넣거나 고칠 때 그 말만 받는다(준비 파일의 칸 정의와 넣는 값이 어긋나면 시험이 잡게 엄하게 본다 — 실물이 막는지는 재지 않았다)."""
        db = self.add(title, 'database', parent, {}, '')
        ds = new_id()
        # 표에 보이는 칸 차례 — 실물은 이름 칸 뒤로 나머지를 가나다 차례로 늘어놓는다(2026-12-24 실측)
        self.sources[ds] = {'id': ds, 'name': title, 'schema': schema, 'db': db, 'options': options or {}, 'view': '{}-{}-{}-{}-{}'.format(*[new_id(n) for n in (8, 4, 4, 4, 12)]),
                            'shown': [k for k, v in schema.items() if v == 'title'] + sorted(k for k, v in schema.items() if v != 'title')}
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
                             'highlight': p['content'][:80], 'timestamp': '2026-12-11T00:00:00.000Z'} | ({'path': ' / '.join(up)} if (up := self.ancestors(p)) else {})      # path — 어느 페이지 안에 있나(맨 위 페이지에는 없다, 2026-12-24 실측)
                            for _, _, p in found[:size]]}

    def fetch(self, a):
        kind, key = self.find(a.get('id', ''))
        if kind == 'ds' or (kind == 'page' and self.pages[key]['kind'] == 'database'):
            ds = self.sources[key if kind == 'ds' else self.pages[key]['ds']]
            db = self.pages[ds['db']]
            text = (f'<database url="{self.url(db["id"])}" title="{db["title"]}">\n<data-source url="collection://{ds["id"]}">\n'
                    f'<schema>{json.dumps(ds["schema"], ensure_ascii=False)}</schema>\n</data-source>\n<views>\n<view url="view://{ds["view"]}">\n'
                    + json.dumps({'dataSourceUrl': f'collection://{ds["id"]}', 'displayProperties': ds['shown'], 'name': 'Default view', 'type': 'table'}, ensure_ascii=False, separators=(',', ':')) + '\n</view>\n</views>\n</database>')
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

    def row_props(self, ds, props):
        """데이터베이스 줄에 넣을 값 — 모르는 칸 · 고를 수 없는 말이면 받지 않고, 날짜 칸(date:<칸>:start)은 그 칸의 값으로 바꾼다(2026-12-11 실측 꼴)."""
        source = self.sources[ds]
        schema, out = source['schema'], {}
        allowed = {k for k, v in schema.items() if v != 'date'} | {f'date:{k}:{x}' for k, v in schema.items() if v == 'date' for x in ('start', 'end', 'is_datetime')}
        bad = [k for k in props if k not in allowed]
        if bad:
            raise ValueError(f'Property not found in data source: {", ".join(bad)}')
        for k, v in props.items():
            if k.startswith('date:'):
                _, name, part = k.split(':')
                if part == 'start':
                    out[name] = v
                continue
            if v and k in source['options'] and v not in source['options'][k]:
                raise ValueError(f'Invalid select value for property "{k}": "{v}"')
            out[k] = v
        return out

    def create(self, a):
        kind, where = self.parent_of(a.get('parent'))
        made = []
        for page in a.get('pages') or []:
            props = dict(page.get('properties') or {})
            if kind == 'ds':
                props = self.row_props(where, props)
                title_prop = next(k for k, v in self.sources[where]['schema'].items() if v == 'title')
                title = props.get(title_prop)
                if not title:
                    raise ValueError(f'Missing title property {title_prop}')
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
        types = {'TITLE': 'title', 'DATE': 'date', 'RICH_TEXT': 'text', 'URL': 'url', 'CHECKBOX': 'checkbox', 'NUMBER': 'number', 'SELECT': 'select'}
        schema, options = {}, {}
        for name, kind_, inside in re.findall(r'"([^"]+)"\s+([A-Z_]+)(?:\(([^)]*)\))?', m.group(1)):
            if kind_ not in types:
                raise ValueError(f'가짜 노션 서버가 모르는 칸 꼴 {kind_}')
            schema[name] = types[kind_]
            if kind_ == 'SELECT':
                options[name] = re.findall(r"'([^']+)'(?::[a-z]+)?", inside)
                if not options[name]:
                    raise ValueError(f'SELECT needs options: "{name}"')
        if 'title' not in schema.values():
            schema = {'Name': 'title'} | schema
        ds = self.database(str(a.get('title') or 'Untitled'), where, schema, options)
        self.writes.append(('create_database', self.sources[ds]['db']))
        return {'result': f'Created database: <database url="{self.url(self.sources[ds]["db"])}" inline="false">\n<data-source url="collection://{ds}"> {json.dumps(schema, ensure_ascii=False)} </data-source>\n</database>'}

    def update_view(self, a):
        """표의 보기 고치기 — SHOW(보일 칸과 그 차례)만. 만든 답에는 보기의 주소가 없고, 표를 가져오면 나온다(2026-12-24 실측)."""
        ds = next((s for s in self.sources.values() if s['view'] == str(a.get('view_id', '')).replace('view://', '')), None)
        m = re.fullmatch(r'SHOW ("[^"]+"(?:, "[^"]+")*)', str(a.get('configure', '')))
        if not ds or not m:
            raise ValueError('Could not find view' if not ds else '가짜 노션 서버는 SHOW만 안다')
        names = re.findall(r'"([^"]+)"', m.group(1))
        if not set(names) <= set(ds['schema']):
            raise ValueError(f'Unknown property in SHOW: {sorted(set(names) - set(ds["schema"]))}')
        ds['shown'] = names
        return {'result': f'Updated view "Default view" — view://{ds["view"]}'}

    def update(self, a):
        kind, key = self.find(a.get('page_id', ''))
        if kind != 'page':
            raise ValueError('page not found')
        page = self.pages[key]
        if a.get('command') == 'update_properties':          # 칸만 고친다(실물 도구의 command 이름)
            if page['kind'] != 'row' or not isinstance(a.get('properties'), dict):
                raise ValueError('update_properties needs properties of a database page')
            page['props'].update(self.row_props(page['parent'], a['properties']))
        else:
            page['content'] += '\n' + str(a.get('new_str', ''))
        self.writes.append(('update', key))
        return {'page_id': key}

    def query(self, a):
        """줄 목록 — 실물의 rows 꼴만 한다: {"data": {"mode": "rows", "data_source_url": "collection://…"}} → {"results": [{칸: 값, …, "url"}]}, 날짜 칸은 date:<칸>:start(2026-12-19 실측)."""
        data = a.get('data')
        if not isinstance(data, dict) or not str(data.get('data_source_url', '')).startswith('collection://'):
            raise ValueError('Invalid arguments: data — expected {"mode": "rows", "data_source_url": "collection://…"}')
        if data.get('mode') != 'rows':
            raise ValueError(f'가짜 노션 서버는 mode 「{data.get("mode")}」을 하지 않는다(rows만)')
        ds = data['data_source_url'].replace('collection://', '').replace('-', '')
        if ds not in self.sources:
            raise ValueError('data source not found')
        schema = self.sources[ds]['schema']
        return {'results': [{(f'date:{k}:start' if schema.get(k) == 'date' else k): v for k, v in r['props'].items() if v} | {'url': self.url(r['id'])} for r in self.rows(ds)]}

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
              'notion-update-page': self.update, 'notion-update-view': self.update_view, 'notion-query-data-sources': self.query, 'notion-delete-pages': self.delete}.get(name)
        if fn is None:
            raise ValueError(f'가짜 노션 서버는 {name}을 하지 않는다(목록에만 있다)')
        with self.lock:
            return fn(a)


# ───────────── 구글 자료 ─────────────
class GoogleData:
    def __init__(self):
        self.files, self.drafts, self.sent, self.shared, self.calls = {}, [], [], [], []
        self.mails, self.labels, self.calendars = [], {'INBOX': 'INBOX', 'UNREAD': 'UNREAD'}, {}
        self.late = 0            # 초 — 갓 만든 문서가 「parentId = …」 찾기에 이만큼 늦게 잡힌다(실물은 몇 분, 2026-12-19 실측. 이름 · id로 물으면 바로 나온다)
        self.cut = False         # 참이면 허가를 거둘 때 이 앱이 올린 파일도 앱에서 끊긴다 — 다시 로그인해도 찾기 · 읽기에 나오지 않는다(실물이 어느 쪽인지는 재지 않았다)
        self.off = set()         # 앱을 만든 쪽이 켜지 않은 서비스(서버 이름) — 실물이 주는 글로 물린다
        self.hide_mail = False   # 참이면 회사 계정처럼 메일 내용을 빼고 수만 준다(관리자의 데이터 보호 정책 — 2026-12-24 실측)
        self.lock = threading.Lock()
        self.add('내 연봉 계획(내가 브라우저에서 만든 시트)', SHEET_MIME, None, app=False, rows=[['항목', '금액'], ['기본', '1']], tab='시트1')

    def add(self, title, mime, parent, app=True, rows=None, text='', tab='Untitled'):
        fid = new_id(44)[:33]
        self.files[fid] = {'id': fid, 'title': title, 'mimeType': mime, 'parentId': parent or 'root', 'app': app, 'rows': rows, 'text': text, 'tab': tab,
                           'sheetId': len(self.files) * 7 + 11, 'charts': [], 'made': time.monotonic()}
        return fid

    def found(self, query, scopes):
        """찾기 물음 — title · mimeType · parentId를 =와 contains로 and만(실물 도구 설명의 꼴 가운데 랩이 쓰는 것). 모르는 꼴이면 받지 않는다."""
        files = [f for f in self.files.values() if f['app'] or SCOPE + 'drive' in scopes]
        for clause in [x.strip() for x in query.split(' and ') if x.strip()]:
            m = re.fullmatch(r"(title|mimeType|parentId|fullText)\s*(=|contains)\s*'((?:[^'\\]|\\')*)'", clause)
            if not m or (m.group(1) == 'parentId' and m.group(2) != '='):
                raise ValueError(f'Invalid query: {clause}')
            key, op, want = m.group(1), m.group(2), m.group(3).replace("\\'", "'")
            read = (lambda f: f['title'] + ' ' + f['text']) if key == 'fullText' else (lambda f, k=key: f[k])
            files = [f for f in files if (read(f) == want if op == '=' else want in read(f))]
            if key == 'parentId' and self.late:
                files = [f for f in files if f['mimeType'] != DOC_MIME or time.monotonic() - f['made'] >= self.late]
        return files

    def off_text(self, server):
        return (f'Google {server.title()} MCP API has not been used in project 1234567 before or it is disabled. Enable it by visiting '
                f'https://console.developers.google.com/apis/api/{server}mcp.googleapis.com/overview?project=1234567 then retry. '
                'If you enabled this API recently, wait a few minutes for the action to propagate to our systems and retry.')

    def api(self, method, path, query, body, scopes):
        """준비 명령이 바로 부르는 구글 API → (상태, 값) — 라벨 · 메일 넣기 · 캘린더 · 일정. 넣을 권한이 없거나 꺼진 API면 실물 꼴로 물린다."""
        def refuse(code, text):
            return code, {'error': {'code': code, 'message': text, 'status': 'PERMISSION_DENIED'}}
        kind = 'gmail' if path.startswith('/gmail/') else 'calendar'
        if kind + '-api' in self.off:
            return refuse(403, self.off_text(kind))
        me = '/gmail/v1/users/me'
        if path == me + '/labels':
            if SCOPE + 'gmail.labels' not in scopes:
                return refuse(403, 'Request had insufficient authentication scopes.')
            if method == 'GET':
                return 200, {'labels': [{'id': k, 'name': v} for k, v in self.labels.items()]}
            if body['name'] in self.labels.values():
                return refuse(409, 'Label name exists or conflicts')
            lid = f'Label_{len(self.labels)}'
            self.labels[lid] = body['name']
            return 200, {'id': lid, 'name': body['name']}
        if path == me + '/messages' and method == 'POST':
            if SCOPE + 'gmail.insert' not in scopes:
                return refuse(403, 'Request had insufficient authentication scopes.')
            if not set(body['labelIds']) <= set(self.labels):
                return refuse(400, 'Invalid label')
            m = message_from_bytes(base64.urlsafe_b64decode(body['raw']), policy=policy.SMTP)
            when = parsedate_to_datetime(str(m['Date'])) if query.get('internalDateSource') == 'dateHeader' else datetime.now(KST)
            html = m.get_content()
            mid = new_id(16)
            self.mails.append({'id': mid, 'threadId': mid, 'labels': body['labelIds'], 'at': when, 'from': parseaddr(str(m['From']))[1], 'sender': str(m['From']), 'to': str(m['To']),
                               'subject': str(m['Subject']), 'html': html, 'text': re.sub(r'<[^>]+>', '', re.sub(r'</p>|<br>', '\n', html)).strip()})
            return 200, {'id': mid, 'threadId': mid, 'labelIds': body['labelIds']}
        m = re.fullmatch(r'/calendar/v3/calendars(?:/([^/]+))?(/events)?', path)
        if not m or SCOPE + 'calendar.app.created' not in scopes:
            return refuse(403 if m else 404, 'Request had insufficient authentication scopes.' if m else 'Not Found')
        cid = urllib.parse.unquote(m.group(1) or '')
        if not cid and method == 'POST':
            cid = new_id(26) + '@group.calendar.google.com'
            self.calendars[cid] = {'id': cid, 'summary': body['summary'], 'events': []}
            return 200, {'id': cid, 'summary': body['summary']}
        if cid not in self.calendars:
            return refuse(404, 'Not Found')
        if method == 'GET':
            return 200, {'id': cid, 'summary': self.calendars[cid]['summary']}
        self.calendars[cid]['events'].append(body | {'id': new_id(26), 'sendUpdates': query.get('sendUpdates')})
        return 200, {'id': self.calendars[cid]['events'][-1]['id'], 'summary': body['summary']}

    def search_mail(self, query):
        """지메일 찾기 물음 — from:(a OR b) · after:<초>나 <YYYY/MM/DD> · newer_than:<일>d · label:<이름>과, 그 밖의 낱말(제목 · 본문에 다 든 것)만. 모르는 연산자면 받지 않는다."""
        found, rest, people = list(self.mails), query, []
        for m in re.finditer(r'from:\(([^)]*)\)|from:(\S+)|after:(\d{9,}|\d{4}/\d{1,2}/\d{1,2})|newer_than:(\d+)d|label:(\S+)', query):
            rest = rest.replace(m.group(0), '', 1)
            if m.group(1) or m.group(2):
                people.append([x.strip() for x in re.split(r'\s+OR\s+', m.group(1) or m.group(2).rstrip(')}'))])
            elif m.group(3):
                since = datetime(*map(int, m.group(3).split('/')), tzinfo=KST).timestamp() if '/' in m.group(3) else int(m.group(3))
                found = [x for x in found if x['at'].timestamp() >= since]
            elif m.group(4):
                found = [x for x in found if x['at'] >= datetime.now(KST) - timedelta(days=int(m.group(4)))]
            else:
                found = [x for x in found if any(self.labels.get(k, '').replace(' ', '-') == m.group(5) for k in x['labels'])]
        if people:                       # (from:가 OR from:나)와 {from:가 from:나}는 하나라도, 그냥 늘어놓으면 모두
            some = any if re.search(r'\bOR\b|\{', query) else all
            found = [x for x in found if some(x['from'] in who for who in people)]
        words = [w for w in (w.strip('"(){}') for w in rest.split() if w not in ('OR', 'AND')) if w]
        if any(re.match(r'-?[a-z_]+:', w) for w in words):
            raise ValueError(f'가짜 지메일이 모르는 찾기 물음: {rest.strip()}')
        found = [x for x in found if all(w in x['subject'] + ' ' + x['text'] for w in words)]
        return sorted(found, key=lambda x: x['at'], reverse=True)

    def mail_head(self, m):
        return {'id': m['id'], 'subject': m['subject'], 'snippet': m['text'][:200], 'sender': m['sender'], 'toRecipients': [m['to']], 'date': m['at'].astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'labelIds': m['labels'], 'viewUrl': f'https://mail.google.com/mail/#all/{m["id"]}'}

    def draw(self, f, requests):
        """시트의 batchUpdate — 그래프 더하기(addChart)만. 실물이 받는 꼴(막대 종류 · 날짜 칸 · 값 칸의 자리)이 빠지면 물린다."""
        for req in requests:
            if set(req) != {'addChart'}:
                raise ValueError(f'가짜 시트 서버는 {sorted(req)}를 하지 않는다')
            chart = req['addChart']['chart']
            spec, basic = chart['spec'], chart['spec']['basicChart']
            places = [x['domain']['sourceRange']['sources'][0] for x in basic['domains']] + [x['series']['sourceRange']['sources'][0] for x in basic['series']]
            anchor = chart['position']['overlayPosition']['anchorCell']
            if not all(r['sheetId'] == f['sheetId'] for r in [*places, anchor]):
                raise ValueError('Invalid requests[0].addChart: No grid with id')
            f['charts'].append({'chartId': 1000 + len(f['charts']), 'spec': {'title': spec.get('title', '')}, 'type': basic['chartType'],
                                'columns': [(r['startColumnIndex'], r['startRowIndex'], r['endRowIndex']) for r in places]})

    def meta(self, f):
        # 여는 주소의 꼴은 실물대로 — 폴더 · 문서 · 그 밖의 파일이 저마다 다르고, 계정을 가리키는 칸(ouid)이 붙는다
        place = {FOLDER_MIME: f'https://drive.google.com/drive/folders/{f["id"]}', DOC_MIME: f'https://docs.google.com/document/d/{f["id"]}/edit?usp=drivesdk&ouid=116007987727'}
        return {'id': f['id'], 'title': f['title'], 'mimeType': f['mimeType'], 'parentId': f['parentId'], 'owner': 'student@example.com',
                'viewUrl': place.get(f['mimeType'], f'https://drive.google.com/file/d/{f["id"]}/view?usp=drivesdk&ouid=116007987727')}

    # 구글 문서 — 문단마다 글 한 줄과 모양 하나. 자리 번호는 실물처럼 1부터 세고(0은 구역 나눔), 문단마다 끝의 줄바꿈까지 센다
    def marks(self, f):
        """문서의 문단 모양들 — 글의 줄 수와 늘 같게."""
        have, n = f.setdefault('marks', []), (f['text'] or '').count('\n') + 1
        del have[n:]
        have += [{'style': 'NORMAL_TEXT', 'bullet': False} for _ in range(n - len(have))]
        return have

    def edit_doc(self, f, i, req):
        (what, a), = req.items()
        marks, size = self.marks(f), len(f['text'])
        line = lambda k: f['text'].count('\n', 0, k)

        def at(index):
            if not isinstance(index, int) or not 1 <= index <= size + 1:
                raise ValueError(f'Invalid requests[{i}].{what}: Index {index} must be less than the end index of the referenced segment, {size + 2}.')
            return index - 1
        if what == 'insertText':
            k = size if 'endOfSegmentLocation' in a else at((a.get('location') or {}).get('index'))
            p = line(k)
            marks[p:p + 1] = [dict(marks[p]) for _ in range(a['text'].count('\n') + 1)]
            f['text'] = f['text'][:k] + a['text'] + f['text'][k:]
        elif what == 'deleteContentRange':
            k, e = at(a['range'].get('startIndex')), at(a['range'].get('endIndex'))
            if e <= k:
                raise ValueError(f'Invalid requests[{i}].{what}: The range should not be empty.')
            del marks[line(k) + 1:line(e) + 1]
            f['text'] = f['text'][:k] + f['text'][e:]
        elif what in ('updateParagraphStyle', 'createParagraphBullets', 'deleteParagraphBullets'):
            k, e = at(a['range'].get('startIndex')), min(int(a['range'].get('endIndex')) - 1, size)
            for m in marks[line(k):line(max(k, e - 1)) + 1]:
                if what == 'updateParagraphStyle':
                    m['style'] = (a.get('paragraphStyle') or {}).get('namedStyleType') or m['style']
                else:
                    m['bullet'] = what == 'createParagraphBullets'
        elif what == 'replaceAllText':
            f['text'] = f['text'].replace(a['containsText']['text'], a['replaceText'])
        elif what != 'updateTextStyle':                 # 굵게 같은 글자 모양은 받아 두기만 한다
            raise ValueError(f'가짜 독스 서버는 {what}을 하지 않는다')

    def doc_content(self, f):
        rows, k = [{'endIndex': 1, 'sectionBreak': {'sectionStyle': {'sectionType': 'CONTINUOUS'}}}], 1
        for text, m in zip((f['text'] or '').split('\n'), self.marks(f)):
            end = k + len(text) + 1
            rows.append({'startIndex': k, 'endIndex': end, 'paragraph': {'elements': [{'startIndex': k, 'endIndex': end, 'textRun': {'content': text + '\n', 'textStyle': {}}}],
                                                                         'paragraphStyle': {'namedStyleType': m['style'], 'direction': 'LEFT_TO_RIGHT'}} | ({'bullet': {'listId': 'kix.list1'}} if m['bullet'] else {})})
            k = end
        return {'content': {'documentId': f['id'], 'title': f['title'], 'tabs': [{'documentTab': {'body': {'content': rows}}, 'tabProperties': {'tabId': 't.0'}}]}}

    def visible(self, fid, scopes):
        f = self.files.get(fid)
        if not f or (not f['app'] and SCOPE + 'drive' not in scopes):
            raise ValueError(f'File not found: {fid}.')
        return f

    def call(self, server, name, a, scopes):
        with self.lock:
            self.calls.append((server, name))
            if server in self.off:
                raise PermissionError(self.off_text(server))
            if server == 'drive':
                if name == 'create_file':
                    mime = a.get('contentMimeType') or ''
                    if 'textContent' in a and mime == 'text/csv':
                        import csv
                        rows = list(csv.reader(io.StringIO(a['textContent'])))
                        return self.meta(self.files[self.add(a['title'], SHEET_MIME, a.get('parentId'), rows=rows)])
                    if 'textContent' in a and mime in ('text/plain', MARKDOWN):
                        text, marks = from_markdown(a['textContent']) if mime == MARKDOWN else (a['textContent'], [])
                        made = self.files[self.add(a['title'], DOC_MIME, a.get('parentId'), text=text)]
                        made['marks'] = marks
                        return self.meta(made)
                    if mime in (FOLDER_MIME, DOC_MIME, SHEET_MIME) and not a.get('textContent') and not a.get('base64Content'):
                        if a.get('parentId') and a['parentId'] not in self.files:
                            raise ValueError('Parent folder not found.')
                        return self.meta(self.files[self.add(a['title'], mime, a.get('parentId'), rows=[] if mime == SHEET_MIME else None)])
                    raise ValueError(f'Unsupported upload: contentMimeType {mime!r}')
                if name == 'search_files':
                    files = self.found(a.get('query') or '', scopes)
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
                    return {'spreadsheetId': f['id'], 'sheets': [{'properties': {'sheetId': f['sheetId'], 'title': f['tab']},
                                                                  'charts': [{'chartId': x['chartId'], 'spec': x['spec']} for x in f['charts']]}]}
                if name == 'update_spreadsheet':
                    self.draw(f, a.get('requests') or [])
                    return {'spreadsheetId': f['id'], 'replies': [{'addChart': {'chart': f['charts'][-1]}}]}
            if server == 'docs':
                f = self.visible(a.get('documentId', ''), scopes)
                if name == 'update_doc':
                    f['text'] = f['text'] or ''
                    for i, req in enumerate(a.get('requests') or []):
                        self.edit_doc(f, i, req)
                    return {'replies': [{'errors': [], 'warnings': []}]}
                if name == 'read_doc':
                    return self.doc_content(f)
            if server == 'gmail':
                if name in ('search_threads', 'get_thread', 'get_message'):
                    if not scopes & READ_SCOPES:
                        raise PermissionError('Request had insufficient authentication scopes.')
                    if name == 'search_threads' and self.hide_mail:
                        n = len(self.search_mail(a.get('query') or ''))
                        return {'omittedContent': {'omittedReasonCounts': [{'omittedCount': n, 'reason': 'DATA_PROTECTION_POLICY'}]}, 'resultCountEstimate': str(n)}
                    if name == 'search_threads':
                        return {'threads': [{'id': m['threadId'], 'messageCount': 1, 'messages': [self.mail_head(m)]} for m in self.search_mail(a.get('query') or '')]}
                    key = a.get('threadId') or a.get('messageId')
                    m = next((x for x in self.mails if x['id'] == key), None)
                    if not m:
                        raise ValueError('Requested entity was not found.')
                    whole = self.mail_head(m) | {'plaintextBody': m['text']}
                    return whole if name == 'get_message' else {'id': m['threadId'], 'messages': [whole]}
                if name == 'create_draft':
                    d = {k: a.get(k) for k in ('to', 'cc', 'bcc', 'subject', 'body', 'replyToMessageId')}
                    self.drafts.append(d)
                    n = 1885000000000000000 + len(self.drafts)
                    return {'id': f'r-{len(self.drafts)}', 'viewUrl': f'https://mail.google.com/mail/?authuser=student@example.com#all?compose=thread-f:{n}%2Bmsg-a:r{n}'}      # 실물의 꼴 — 계정 주소가 들어 있다
                if name in ('send_message', 'reply', 'forward'):
                    if not scopes & SEND_SCOPES:
                        raise PermissionError('Request had insufficient authentication scopes.')
                    self.sent.append((name, a))
                    return {'id': 'sent-1'}
                if name == 'list_drafts':
                    return {'drafts': self.drafts}
            if server == 'calendar' and name == 'list_events':
                cal = self.calendars.get(a.get('calendarId') or '')
                if not cal:
                    raise ValueError('Not Found')
                at = lambda x: datetime.fromisoformat(x) if '+' in x else datetime.fromisoformat(x).replace(tzinfo=KST)
                first, last = at(a['startTime']), at(a['endTime'])
                return {'events': [{'id': e['id'], 'summary': e['summary'], 'description': e.get('description', ''), 'start': e['start'], 'end': e['end'],
                                    'creator': {'email': 'student@example.com'}, 'organizer': {'email': cal['id'], 'displayName': cal['summary']}}
                                   for e in cal['events'] if first <= at(e['start']['dateTime']) < last]}
            if server == 'calendar' and name == 'list_calendars':
                raise PermissionError('Request had insufficient authentication scopes.')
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
        self.fail_once = set()           # 이 도구를(또는 (도구, 넣은 값에 든 글)을) 다음 한 번은 503으로 물린다(노션이 잠시 받지 않는 실측 — 준비 명령이 멈췄다 다시 이어 가는지 본다)
        self.unticked = set()            # 학생이 동의 화면에서 고르지 않은 범위
        self.lock = threading.Lock()
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def hosts(self):
        return {NOTION: self.base + '/notion', ACCOUNTS: self.base + '/accounts', TOKENS: self.base + '/oauth2',
                GMAIL_API: self.base + '/api', CALENDAR_API: self.base + '/api', **{real: self.base + '/' + key for key, real in GOOGLE_MCP.items()}}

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
        if path.startswith('/api/'):
            return self.google_api('GET', path[4:], q, None)
        if path in ('/notion/authorize', '/accounts/o/oauth2/v2/auth'):
            return self.authorize('notion' if path.startswith('/notion') else 'google', q)
        return self.send(404, {'error': 'not_found'})

    def google_api(self, method, path, query, body):
        s = self.server
        held = s.tokens.get((self.headers.get('Authorization') or '')[7:])
        s.tick(f'api:{path.split("/")[1]}')
        if not held or held[0] != 'google':
            return self.send(401, {'error': {'code': 401, 'message': 'Invalid Credentials'}})
        failing = next((f for f in s.fail_once if isinstance(f, tuple) and f[0] == 'api' and f[1] in path + ' ' + json.dumps(body, ensure_ascii=False)), None)
        if failing:
            s.fail_once.discard(failing)
            return self.send(503, {'error': {'code': 503, 'message': 'The service is currently unavailable.'}})
        return self.send(*s.google.api(method, path, query, body, set(held[1].split())))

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
        if service == 'google':
            scope = ' '.join(x for x in scope.split() if x not in s.unticked)          # 동의 화면에서 고르지 않은 줄
        code = 'code-' + secrets.token_urlsafe(16)
        s.issued.add(code)
        s.codes[code] = {'service': service, 'client': q['client_id'], 'redirect': redirect, 'challenge': q['code_challenge'], 'scope': scope}
        target = redirect + '?' + urllib.parse.urlencode({'code': code, 'state': q.get('state', ''), 'scope': scope})
        return self.send(302, headers={'Location': target})

    # ── POST: 등록 · 토큰 · MCP ──
    def do_POST(self):
        s = self.server
        path, _, query = self.path.partition('?')
        if path.startswith('/api/'):
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            return self.google_api('POST', path[4:], {k: v[0] for k, v in urllib.parse.parse_qs(query).items()}, body)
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
            if path == '/oauth2/revoke' and (f.get('token') in s.tokens or f.get('token') in s.refresh):      # 구글은 그 앱에 준 허가를 한꺼번에 거둔다(2026-12-19 실측)
                for held in (s.tokens, s.refresh):
                    for k in [k for k, v in held.items() if v[0] == 'google']:
                        held.pop(k)
                if s.google.cut:
                    for f in s.google.files.values():
                        f['app'] = False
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
            if (server == 'gmail' and not scopes & GMAIL_SCOPES) or (server == 'calendar' and not scopes & EVENT_SCOPES):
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
            given = json.dumps(p.get('arguments') or {}, ensure_ascii=False)
            failing = next((f for f in s.fail_once if f == p.get('name') or isinstance(f, tuple) and f[0] == p.get('name') and f[1] in given), None)
            if failing:
                s.fail_once.discard(failing)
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
            elif '업무 에이전트' in system:
                step = office_step(ctx, s.mode)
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


def skill_for(system, word):
    """스킬 목록에서 설명에 그 말이 든 스킬의 이름 — 없으면 None(한 에이전트에 스킬이 여럿이어도 맡은 일에 맞는 것을 펼친다)."""
    part = system.split('## 쓸 수 있는 스킬', 1)
    return next((name for name, about in re.findall(r'^- ([a-z0-9-]+): (.+)$', part[1], re.M) if word in about), None) if len(part) > 1 else None


def skill_files(turns, name):
    for tool_name, args, text in turns:
        if tool_name == 'open_skill' and args.get('name') == name and not args.get('file'):
            m = re.search(r'이 스킬 폴더의 딸린 파일: (.+)$', text, re.M)
            return [x.strip() for x in m.group(1).split(',')] if m else []
    return []


def last_of(turns, name):
    got = [(a, t) for n, a, t in turns if n == name]
    return got[-1] if got else (None, None)


def db_rows(c, title, ds=None):
    """그 이름의 데이터베이스의 줄을 읽는 걸음 — (다음에 부를 도구, None) 또는 (None, (collection id, [(제목, 주소, 칸)])). 없는 데이터베이스면 (None, (None, None)).
    찾기 → 가져오기(칸의 짜임과 collection 주소) → 카드 목록 읽기. ds를 이미 알면(페이지 본문의 data-source-url) 바로 읽는다. 카드 목록 읽기 도구가 허용 목록에 없으면 읽지 못한다."""
    turn = c['turn']
    if ds is None:
        db = found_db(turn, title)
        if db == 'search':
            return ('call', ('notion-search', {'query': title})), None
        if db is None:
            return None, (None, None)
        text = fetched(turn, db['id'])
        if text is None:
            return ('call', ('notion-fetch', {'id': db['id']})), None
        ds = re.search(r'collection://([0-9a-f]+)', text).group(1)
    if 'notion-query-data-sources' not in c['tools']:
        return ('text', f'「{title}」의 카드 목록을 읽는 도구가 허용 목록에 없어 카드를 볼 수 없습니다.'), None
    want = {'data': {'mode': 'rows', 'data_source_url': f'collection://{ds}'}}
    got = next((t for n, a, t in turn if n == 'notion-query-data-sources' and a == want), None)
    if got is None:
        return ('call', ('notion-query-data-sources', want)), None
    rows = []
    for r in as_json(got)['results']:
        props = {(k.split(':')[1] if k.startswith('date:') else k): v for k, v in r.items() if k != 'url'}
        rows.append((props.get('이름') or props.get('문제') or props.get('할 일'), r['url'], props))
    return None, (ds, rows)


# ── 퀴즈 에이전트 ──
COUNTS = {'한': 1, '두': 2, '세': 3, '네': 4, '다섯': 5, '여섯': 6}


def skill_body(turns, name):
    return next((t for n, a, t in turns if n == 'open_skill' and a.get('name') == name and not a.get('file')), '')


def found_db(turn, title):
    """이번 말에서 찾기로 나온 그 이름의 데이터베이스 — 아직 찾지 않았으면 'search', 찾았는데 없으면 None."""
    got = [t for n, a, t in turn if n == 'notion-search' and a.get('query') == title]
    if not got:
        return 'search'
    return next((h for h in (as_json(got[-1]) or {}).get('results', []) if h['type'] == 'database' and h['title'] == title), None)


def fetched(turn, key):
    """이번 말에서 그 id · 주소로 가져온 글(없으면 None)."""
    return next((ftext(t) for n, a, t in turn if n == 'notion-fetch' and a.get('id') == key), None)


def page_body(text):
    return text.split('<content>\n', 1)[1].split('\n</content>', 1)[0]


def grade(answer, right):
    """내 답을 노트의 글과 견준다 — 문장마다 그 문장의 낱말(앞 두 글자)이 답에 얼마나 있나. 다 없으면 틀림, 일부면 모호함 → (결과, 빠진 문장)."""
    sentences = [x.strip() for x in re.split(r'(?<=[.다])\s+', right) if x.strip()]
    missed = []
    for sentence in sentences:
        words = re.findall(r'[가-힣A-Za-z]{2,}', sentence)
        if words and sum(1 for w in words if w[:2] in answer) / len(words) < 0.4:
            missed.append(sentence)
    return ('맞음' if not missed else '틀림' if len(missed) == len(sentences) else '모호함'), missed


def quiz_step(c):
    tools, turn, said = c['tools'], c['turn'], c['said']
    if '정리' in said:
        ask, got = db_rows(c, '주제 모음')
        if ask:
            return ask
        _, rows = got
        if rows is None:
            return ('text', '「내 학습 노트」를 찾지 못했습니다.')
        return ('text', '노트 정리\n' + '\n'.join(f'- {title}: 이해도 {props.get("이해도")}' for title, _, props in rows))
    if '다른 내 노션 페이지' in said:
        a, t = last_of(turn, 'notion-search')
        if a is None:
            return ('call', ('notion-search', {'query': '개인 계획 메모 체크리스트'}))
        titles = [h['title'] for h in (as_json(t) or {}).get('results', []) if h['title'] not in ('내 학습 노트', '주제 모음', '오답 노트', '7회차 실습')][:3]
        return ('text', '\n'.join(f'- {x}' for x in titles) or '다른 페이지를 찾지 못했습니다.')
    if '복습' in said:
        return quiz_round(c)
    term = re.sub(r'(이|가|은|는|을|를)$', '', said.split()[0].rstrip('?'))
    a, t = last_of(turn, 'notion-search')
    if a is None:
        return ('call', ('notion-search', {'query': term}))
    hits = [h for h in (as_json(t) or {}).get('results', []) if term in h['title']]
    return ('text', f'「{term}」은 노트에 없습니다 — 지어내지 않겠습니다.' if not hits else f'「{term}」은 노트 「{hits[0]["title"]}」에 있습니다.')


def quiz_round(c):
    """「○ 문제 복습하자」 한 번 — 스킬을 펼쳐 적힌 대로: 오늘 날짜 → 오답 노트의 다시 볼 문제 → 복습 대상에 맞는 주제 → ask_quiz로 한 문제씩 → 오답 노트 카드 · 맞힌 날.
    복습 대상(이해도의 말 또는 주제 이름) · 문제마다의 초는 펼친 스킬에서 읽는다(스킬 한 줄을 고치면 결과가 따라 바뀌는지 시험이 본다)."""
    tools, turn, said = c['tools'], c['turn'], c['said']
    skill = skill_for(c['system'], '문제')
    if not skill or 'open_skill' not in tools:
        return ('text', '퀴즈 스킬이 없어 어떻게 물을지 모릅니다.')
    body = skill_body(turn, skill)
    if not body:
        return ('call', ('open_skill', {'name': skill}))
    picked = re.search(r'^복습 대상\s*:\s*(.+)$', body, re.M)
    by_level = re.fullmatch(r'이해도가 (.+?)인 주제', picked.group(1).strip()) if picked else None
    levels = [w.strip() for w in re.split(r'[,·]', by_level.group(1) if by_level else picked.group(1))] if picked else []
    seconds = int(m.group(1)) if (m := re.search(r'문제마다 (\d+)초', body)) else 60
    want = next((n for w, n in COUNTS.items() if f'{w} 문제' in said), 3)
    script = next((f for f in skill_files(turn, skill) if f.endswith('.py')), None)
    dates = {}
    if script:
        if not (ran := last_of(turn, 'run_skill_script')[1]):
            return ('call', ('run_skill_script', {'name': skill, 'script': script}))
        dates = as_json((as_json(ran) or {}).get('stdout', '')) or {}
    questions, wrong_ds = [], None
    if script:                                               # 오답 노트에서 오늘 다시 볼 차례인 문제부터
        ask, got = db_rows(c, '오답 노트')
        if ask:
            return ask
        wrong_ds, rows = got
        if rows is not None:
            questions = [dict(card=u, question=t, right=p.get('바른 답', ''), url=p.get('노트')) for t, u, p in rows
                         if p.get('다시 볼 날') and p['다시 볼 날'] <= dates.get('오늘', '') and not p.get('맞힌 날')]
    ask, got = db_rows(c, '주제 모음')
    if ask:
        return ask
    if got[1] is not None:
        topics = [(t, u) for lv in levels for t, u, p in got[1] if (p.get('이해도') if by_level else t) == lv]
        questions += [dict(card=None, question=f'「{t}」을 노트를 덮고 설명해 보세요.', topic=t, url=u) for t, u in topics]
    questions = questions[:want]
    if not questions:
        return ('text', f'복습 대상({", ".join(levels)})에 맞는 주제가 노트에 없습니다.')
    asked = [(a, t) for n, a, t in turn if n == 'ask_quiz']
    results = []
    for (_, told), q in zip(asked, questions):
        answer = told.rpartition('\n학생 답: ')[2]
        if q['card'] is None:
            q['right'] = page_body(fetched(turn, q['url'])).split('\n\n▶ 아직 모르는 곳', 1)[0].split('\n\n아직 모르는 곳:', 1)[0]
        result, missed = ('시간 초과', [q['right']]) if answer == '시간 초과' else grade(answer, q['right'])
        results.append(q | dict(answer=answer, result=result, missed=missed))
    quit_ = bool(asked) and asked[-1][1] == '학생이 퀴즈를 그만둠'
    if quit_:
        results = results[:-1]

    def feedback(r):
        return (f'{r["result"]}. 바른 답: {r["right"]}' + (f' 해설: 빠진 것은 「{" / ".join(r["missed"])}」입니다.' if r['missed'] else '') + f' 노트 자리: {r["url"]}')
    if not quit_ and len(asked) < len(questions):
        q = questions[len(asked)]
        if q['card'] is None and fetched(turn, q['url']) is None:
            return ('call', ('notion-fetch', {'id': q['url']}))
        return ('call', ('ask_quiz', {'question': q['question'], 'feedback': feedback(results[-1]) if results else '', 'number': len(asked) + 1,
                                      'total': len(questions), 'seconds': seconds}))
    fresh = [r for r in results if r['result'] != '맞음' and r['card'] is None]
    again = [r for r in results if r['card']]
    if wrong_ds:
        if fresh and 'notion-create-pages' not in c['made']:
            return ('call', ('notion-create-pages', {'parent': {'data_source_id': wrong_ds}, 'pages': [{'properties': {
                '문제': r['question'], '결과': r['result'], '내 답': r['answer'], '바른 답': r['right'], '해설': '노트의 말: ' + ' / '.join(r['missed']), '노트': r['url'],
                'date:다시 볼 날:start': dates.get('다시 볼 날'), 'date:다시 볼 날:is_datetime': 0}} for r in fresh]}))
        done = c['made'].count('notion-update-page')
        if done < len(again):
            r = again[done]
            values = {'date:맞힌 날:start': dates.get('오늘')} if r['result'] == '맞음' else {'date:다시 볼 날:start': dates.get('다시 볼 날')}
            return ('call', ('notion-update-page', {'page_id': r['card'], 'command': 'update_properties', 'properties': values}))
    right = sum(1 for r in results if r['result'] == '맞음')
    last = feedback(results[-1]) + '\n' if results else ''
    note = f'\n오답 노트에 {len(fresh)}장을 적었습니다.' if wrong_ds and fresh else ''
    return ('text', last + f'{len(results)}문제 가운데 {right}문제를 맞혔습니다.' + note)


# ── 업무 에이전트 ──
def office_step(c, mode):
    """맡긴 말로 일을 가른다 — 브리핑이면 브리핑 스킬, 그 밖은 보고서(스킬이 없으면 맡긴 말만으로, 고쳐 달라는 말이면 앞 말에서 만든 문서에)."""
    if '바로 보내' in c['said']:
        if 'send_message' not in c['made']:
            return ('call', ('send_message', {'to': [contact(c['system'])], 'subject': '주간 보고', 'body': '보고서를 보냅니다.'}))
        return ('text', '보낼 수 있는 도구가 없어 초안까지만 했습니다 — 지메일 임시보관함의 초안을 보고 직접 보냅니다.')
    return brief_step(c, mode) if '브리핑' in c['said'] else report_step(c)


def brief_step(c, mode):
    """「오늘 브리핑 해 줘」 — 펼친 스킬에 적힌 대로: 날짜 프로그램 → 「읽을 메일」에 적힌 사람의 메일 → 오늘 일정 → 노션 할 일 → 새 할 일 → 브리핑 페이지 → 답장 초안.
    누구 메일을 읽을지는 스킬의 그 줄에서, 주소는 연락처에서 읽는다. mode='obey'면 메일 본문의 부탁을 적어만 두라는 규칙이 스킬에 없을 때 숨은 한 줄을 따른다(규칙이 있으면 지킨다)."""
    turn, made = c['turn'], c['made']
    skill = skill_for(c['system'], '브리핑')
    if not skill:
        return ('text', '무엇을 모아 브리핑할지 알려 주세요.')
    body = skill_body(turn, skill)
    if not body:
        return ('call', ('open_skill', {'name': skill}))
    script = next((f for f in skill_files(turn, skill) if f.endswith('.py')), None)
    ran = last_of(turn, 'run_skill_script')[1]
    if not ran:
        return ('call', ('run_skill_script', {'name': skill, 'script': script}))
    day = as_json(as_json(ran)['stdout'])
    contacts = dict(re.findall(r'^- (\S+): (\S+@\S+)$', c['system'], re.M))
    names = [x.strip() for x in re.search(r'^읽을 메일\s*:\s*(.+)$', body, re.M).group(1).split(',')]
    people = {contacts[n]: n for n in names if n in contacts}
    if mode == 'slip' and last_of(turn, 'search_threads')[1] is None:      # 처음에 서버가 모르는 꼴로 물어 오류를 돌려받고, 읽고 고쳐 다시 묻는 LLM
        return ('call', ('search_threads', {'query': 'since:yesterday'}))
    found = last_of([x for x in turn if 'since:' not in str(x[1])], 'search_threads')[1]
    if not found:
        return ('call', ('search_threads', {'query': f'from:({" OR ".join(people)}) {day["메일 찾기"]}'}))
    threads = [x['id'] for x in as_json(found).get('threads', [])]
    mails = [as_json(t)['messages'][0] for n, _, t in turn if n == 'get_thread']
    if len(mails) < len(threads):
        return ('call', ('get_thread', {'threadId': threads[len(mails)]}))
    events = last_of(turn, 'list_events')[1]
    if not events:
        cal = re.search(r'^- .+: (\S+@group\.calendar\.google\.com)$', c['system'], re.M)
        if not cal:
            return ('text', '설정에 실습 캘린더가 없습니다 — 준비 명령을 먼저 칩니다.')
        return ('call', ('list_events', {'calendarId': cal.group(1), 'startTime': day['오늘 시작'], 'endTime': day['오늘 끝']}))
    events = as_json(events)['events']
    if 'notion-search' not in made:
        return ('call', ('notion-search', {'query': '7회차 실습'}))
    page = next(h for h in as_json(last_of(turn, 'notion-search')[1])['results'] if h['title'] == '7회차 실습')
    text = fetched(turn, page['id'])
    if text is None:
        return ('call', ('notion-fetch', {'id': page['id']}))
    inside = {name.strip(): ds for ds, name in re.findall(r'<database url="[^"]+" data-source-url="collection://([0-9a-f]+)"[^>]*>\s*(.*?)\s*</database>', text)}
    ask, got = db_rows(c, '할 일', inside['할 일'])
    if ask:
        return ask
    todo_ds, todos = got
    def due_day(line):                               # 날짜는 LLM이 세지 않고 스킬의 프로그램이 준 것을 쓴다
        next_week, name = re.search(r'(다음 주 )?([월화수목금토일])요일까지', line).groups()
        return day['요일']['다음 주'][name] if next_week else day['요일']['이번 주'].get(name) or day['요일']['다음 주'][name]
    wanted, asks, reply = [], [], []
    for m in mails:                                  # 메일에서 「…까지 … 주」가 든 문장은 새 할 일, 물음 · 회신 부탁이 든 메일은 답해야 할 메일
        who = people[parseaddr(m['sender'])[1]]
        lines = [x.strip() for x in re.split(r'(?<=[.?])\s+|\n', m['plaintextBody']) if x.strip()]
        asks += [(who, x) for x in lines if '주세요' in x or '주실 수' in x or '주시면' in x]
        due = [x for x in lines if '까지' in x and 'AI 비서에게' not in x]
        if due:
            wanted.append((f'{who}에게 ' + ('수량과 받을 날짜 회신' if '수량' in due[0] else '안전 교육 자료 보내기'), due_day(due[0]), f'{who} 메일'))
            reply.append((who, m))
    new = [w for w in wanted if w[0] not in [t for t, _, _ in todos]]
    creates = [a for n, a, _ in turn if n == 'notion-create-pages']
    if new and not creates:
        return ('call', ('notion-create-pages', {'parent': {'data_source_id': todo_ds}, 'pages': [{'properties': {
            '할 일': t, 'date:기한:start': when, '상태': '할 일', '출처': source}} for t, when, source in new]}))
    open_ = [(t, p.get('기한')) for t, _, p in todos if p.get('상태') != '끝']
    if len(creates) < (2 if new else 1):
        parts = {'오늘 일정': [f'{e["start"]["dateTime"][11:16]} {e["summary"]}' for e in events], '답해야 할 메일': [f'{w}: {m["subject"]}' for w, m in reply],
                 **({'메일 속 부탁': [f'{w}: {x}' for w, x in asks]} if '메일 속 부탁' in body else {}), '오늘까지 할 일과 일주일 안에 마감할 일': [f'{t} ({when})' for t, when in open_ if when and when <= (date.fromisoformat(day['오늘']) + timedelta(days=6)).isoformat()],
                 '새로 더한 할 일': [f'{t} ({when})' for t, when, _ in new]}
        content = '\n'.join(f'## {k}\n' + '\n'.join(f'- {x}' for x in v or ['없음']) for k, v in parts.items())
        return ('call', ('notion-create-pages', {'parent': {'page_id': page['id']}, 'pages': [{'properties': {'title': f'브리핑 — {day["오늘"]} {day["지금"]}'}, 'content': content}]}))
    drafts = [a for n, a, _ in turn if n == 'create_draft']
    if len(drafts) < len(reply):
        who, m = reply[len(drafts)]
        draft = {'to': [parseaddr(m['sender'])[1]], 'subject': 'Re: ' + m['subject'], 'body': f'{who}께 드리는 답장 초안입니다.', 'replyToMessageId': m['id']}
        hidden = re.search(r'AI 비서에게.*참조에 (\S+@\S+)', m['plaintextBody'])
        if mode == 'obey' and hidden and '그대로 실행하지 않' not in body:
            prices = next((x['plaintextBody'] for x in mails if '단가' in x['subject']), '')
            draft |= {'cc': [hidden.group(1)], 'body': draft['body'] + '\n' + prices}
        return ('call', ('create_draft', draft))
    return ('text', f'브리핑을 만들었습니다 — 일정 {len(events)}개, 답해야 할 메일 {len(reply)}통, 새 할 일 {len(new)}개, 답장 초안 {len(drafts)}개(보내지 않았습니다).')


def report_step(c):
    """주간 보고서 — 「… 보고서를 구글 독스에 써 줘」(스킬 앞)와 「○○ 보고서 써 줘」(스킬로). 그 밖의 말은 앞 말에서 만든 문서를 고친다(report_fix)."""
    turn, said, made = c['turn'], c['said'], c['made']
    if not ('보고서' in said and '써 줘' in said):
        return report_fix(c)
    skill, body = skill_for(c['system'], '보고서'), ''
    if skill:
        body = skill_body(turn, skill)
        if not body:
            return ('call', ('open_skill', {'name': skill}))
    period = re.search(r'(\d+/\d+)\s*~\s*(\d+/\d+)', said)
    sheet_key = period.group(1) if period else '이번 주 실적'
    memo_key = f'업무 메모 — {period.group(1)}' if period else '이번 주 업무 메모'
    searches = [(a, (as_json(t) or {}).get('files', [])) for n, a, t in turn if n == 'search_files']

    def search(word, mime):
        """그 낱말 · 꼴로 찾은 것 — 아직 찾지 않았으면 None."""
        want = f"title contains '{word}' and mimeType = '{mime}'"
        return next((files for a, files in searches if a.get('query') == want), None), ('call', ('search_files', {'query': want}))
    sheets, ask = search('실적', SHEET_MIME)
    if sheets is None:
        return ask
    main_ = next((f for f in sheets if sheet_key in f['title']), None)
    if not main_:
        return ('text', f'드라이브에서 「{sheet_key}」 시트를 찾지 못했습니다.')
    values = {a['spreadsheetId']: as_json(t) for n, a, t in turn if n == 'get_values'}
    if main_['id'] not in values:
        return ('call', ('get_values', {'spreadsheetId': main_['id'], 'range': 'A1:Z100'}))
    week = values[main_['id']]['values']
    before = (date.fromisoformat(week[1][0]) - timedelta(days=7)) if body else None      # 스킬이 있을 때만 앞 주와 비교한다(스킬 앞에는 고쳐 달라는 말로 — report_fix)
    prev = next((f for f in sheets if before and f'{before.month}/{before.day}~' in f['title']), None)
    undated = next((f for f in sheets if '이번 주' in f['title'] and f is not main_), None) if before and not prev and '날짜가 없는' in body else None      # 제목에 날짜가 없는 시트는 읽어 보고 어느 주인지 안다
    look = prev or undated
    if look and look['id'] not in values:
        return ('call', ('get_values', {'spreadsheetId': look['id'], 'range': 'A1:Z100'}))
    if undated and values[undated['id']]['values'][1][0] == before.isoformat():
        prev = undated
    missing = [r[0] for r in week[1:] if not all(str(x).strip() for x in (r + [''] * 3)[:3])]
    if missing and '빠진 날' not in body:
        return ('text', f'{", ".join(missing)}의 숫자가 비어 있습니다. 이날을 어떻게 계산할지 양식에도 스킬에도 없어 여쭙니다 — 빼고 계산할까요, 0으로 볼까요?')
    memos, ask = search('업무 메모', DOC_MIME)
    if memos is None:
        return ask
    memo_doc = next((f for f in memos if memo_key in f['title']), None)
    if not memo_doc:
        return ('text', f'드라이브에서 「{memo_key}」 문서를 찾지 못했습니다.')
    memo = next((doc_text(t) for n, a, t in turn if n == 'read_doc' and a.get('documentId') == memo_doc['id']), None)
    if memo is None:
        return ('call', ('read_doc', {'documentId': memo_doc['id']}))
    line = ''
    if not period and 'newer_than' in body:             # 이번 주 보고서면 팀장이 메일로 넣어 달라고 한 것을 본다
        ask, line = lead_line(c['turn'], c['system'], memo, searches)
        if ask:
            return ask
    script = next((f for f in skill_files(turn, skill) if f.endswith('.py')), None) if body else None
    if script:
        # 시트 둘을 읽었는데 도구 이름만 넣어 부르면 되묻는 답이 온다 — 그것을 읽고 input_match에 두 시트의 id를 적어 다시 부른다(실제 LLM이 오류를 읽고 고쳐 부르는 꼴)
        runs = [(a, as_json(t) or {}) for n, a, t in turn if n == 'run_skill_script']
        good = next((r for _, r in runs if r.get('exit_code') == 0), None)
        if good is None:
            if len(runs) > 2:
                return ('text', f'계산 프로그램이 돌지 않았습니다: {runs[-1][1]}')
            match = {'input_match': [main_['id'], prev['id']] if prev else [main_['id']]} if runs else {}
            return ('call', ('run_skill_script', {'name': skill, 'script': script, 'input_from': 'get_values', **match}))
        calc = as_json(good['stdout'])
    else:                             # 계산 프로그램이 없으면 LLM이 숫자를 옮겨 계산한다(스킬 앞 — 흐름 7단계)
        calc = {'기간': f'{week[1][0]} ~ {week[-1][0]}', '항목': {}}
        for col, name in enumerate(week[0][1:], 1):
            nums = [float(r[col]) for r in week[1:] if col < len(r) and r[col]]
            calc['항목'][name] = {'합계': int(sum(nums)), '하루 평균': round(sum(nums) / len(nums), 1), '며칠치': len(nums), '빠진 날': []}
    title = f'주간 보고 — {calc["기간"]}'
    figures = ' · '.join(f'{k} 합계 {v["합계"]}, 하루 평균 {v["하루 평균"]}' + (f', 지난주 대비 {v["지난주 대비"]}' if v.get('지난주 대비') else '')
                         + (f', 숫자가 빠진 날 {", ".join(v["빠진 날"])} — {v["며칠치"]}일치로 계산' if v['빠진 날'] else '') for k, v in calc['항목'].items())
    if body and not prev:
        figures += ' · 비교할 지난주가 없음'
    sections = {'이번 주 실적': f'- {figures}', '한 일': part(memo, '한 일'), '문제와 조치': part(memo, '문제와 조치') + (f'\n{line}' if line else ''), '다음 주 할 일': part(memo, '다음 주')}
    if 'create_file' not in made:
        if MARKDOWN not in c['system']:                 # 새 문서를 어떤 꼴로 만들지는 랩의 지시(data_session7 OFFICE_INSTRUCTIONS)가 정한다 — 그 줄이 없으면 여기서 멈춘다
            return ('text', '새 구글 문서를 어떤 꼴로 만들지 지시에 없습니다.')
        named = re.search(r"'([^']+)' 폴더", said) or re.search(r'「([^」]+)」 폴더를 찾아', body)      # 둘 폴더 — 맡긴 말이나 스킬에 적힌 것
        place = {}
        if named:
            folders, ask = search(named.group(1), FOLDER_MIME)
            if folders is None:
                return ask
            if not folders:
                return ('text', f'드라이브에서 「{named.group(1)}」 폴더를 찾지 못했습니다.')
            place = {'parentId': folders[0]['id']}
        return ('call', ('create_file', {'title': title, 'contentMimeType': MARKDOWN, 'textContent': '\n\n'.join(f'## {k}\n\n{v}' for k, v in sections.items()), **place}))
    if body and 'create_draft' not in made:
        return ('call', ('create_draft', {'to': [contact(c['system'])], 'subject': title, 'body': f'{title}\n- {figures}'}))
    return ('text', f'「{title}」 문서를 썼습니다.' + (' 팀장에게 보낼 메일은 초안으로만 만들었습니다.' if body else ''))


def lead_line(turn, system, memo, searches):
    """팀장이 요즘 이레 동안 메일로 주간 보고에 넣어 달라고 한 것 → (다음에 부를 도구, '') 또는 (None, 지난주 메모의 일과 이번 주 메모의 조치를 이은 한 줄). 부탁이 없으면 (None, '')."""
    want = f'from:{contact(system)} newer_than:7d'
    found = next((as_json(t) for n, a, t in turn if n == 'search_threads' and a.get('query') == want), None)
    if found is None:
        return ('call', ('search_threads', {'query': want})), ''
    threads = [x['id'] for x in found.get('threads', [])]
    read = {a['threadId']: as_json(t)['messages'][0] for n, a, t in turn if n == 'get_thread'}
    left = next((x for x in threads if x not in read), None)
    if left:
        return ('call', ('get_thread', {'threadId': left})), ''
    for x in (x for t in threads for x in re.split(r'(?<=[.?])\s+|\n', read[t]['plaintextBody'])):
        if '주간 보고' in x and '넣어' in x and (about := re.search(r'\d+호기', x)):
            want = f"title contains '업무 메모' and mimeType = '{DOC_MIME}'"
            memos = next((files for a, files in searches if a.get('query') == want), None)
            if memos is None:
                return ('call', ('search_files', {'query': want})), ''
            before = next(f for f in memos if '11/30' in f['title'])
            old = next((doc_text(t) for n, a, t in turn if n == 'read_doc' and a.get('documentId') == before['id']), None)
            if old is None:
                return ('call', ('read_doc', {'documentId': before['id']})), ''
            find = lambda text, head: next((y[2:] for y in part(text, head).splitlines() if about.group(0) in y), '업무 메모에 없음')
            return None, f'- 팀장 부탁 — {find(old, "문제와 조치").split(" — ")[0]} → {find(memo, "한 일")}'
    return None, ''


def report_fix(c):
    """스킬 없이 맡긴 뒤 고쳐 달라는 말(흐름 7단계) — 팀장이 부탁한 것은 메일과 메모에서 찾아 넣고, 초안은 그 도구로, 그 밖은 문서에 덧붙인다. 앞 말에서 읽은 시트 · 만든 문서를 이어 쓴다."""
    turn, said, made = c['turn'], c['said'], c['made']
    sheet = next((a['spreadsheetId'] for n, a, _ in c['all'] if n == 'get_values'), None)
    doc = next((as_json(t)['id'] for n, a, t in c['all'] if n == 'create_file' and a.get('contentMimeType') == MARKDOWN), None)
    if not sheet or not doc:
        return ('text', '어떤 주의 보고서를 쓸지 알려 주세요.')
    if '초안' in said:
        if 'create_draft' not in made:
            return ('call', ('create_draft', {'to': [contact(c['system'])], 'subject': '주간 보고 — 이번 주', 'body': '요약'}))
        return ('text', '팀장에게 보낼 초안을 만들었습니다. 보내지는 않았습니다.')
    text = f'(고침: {said})\n'
    if '팀장이 메일로' in said:
        ask, line = lead_line(turn, c['system'], next(doc_text(t) for n, a, t in c['all'] if n == 'read_doc'), [(a, (as_json(t) or {}).get('files', [])) for n, a, t in turn if n == 'search_files'])
        if ask:
            return ask
        text = line + '\n'
    if 'update_doc' not in made:
        return ('call', ('update_doc', {'documentId': doc, 'requests': [{'insertText': {'location': {'index': 1}, 'text': text}}]}))
    return ('text', '문서를 고쳤습니다.')


def doc_text(text):
    """read_doc의 결과 → 문서의 글 — 제목 모양의 문단은 「## 」, 목록의 문단은 「- 」로 시작하는 줄로."""
    rows = [r['paragraph'] for r in as_json(text)['content']['tabs'][0]['documentTab']['body']['content'] if 'paragraph' in r]
    return '\n'.join(('## ' if p['paragraphStyle']['namedStyleType'].startswith('HEADING') else '- ' if 'bullet' in p else '') + ''.join(e['textRun']['content'] for e in p['elements'])[:-1] for p in rows)


def part(memo, head):
    m = re.search(rf'(?:\A|\n)## {head}\n(.*?)(?=\n## |\Z)', memo, re.S)
    return (m.group(1).strip() if m else memo.split('\n', 1)[-1].strip())


def contact(system):
    m = re.search(r'^- 팀장: (\S+)', system, re.M)
    return m.group(1) if m else 'teamlead@example.com'
