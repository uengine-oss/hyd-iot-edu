"""실제 계정으로 7회차 랩을 돌릴 때, 에이전트에게 연습 자료만 보이게 하는 칸막이.

왜: 이 랩의 에이전트는 최근 메일을 찾고 노션을 넓게 훑는다(「다른 내 노션 페이지 제목을 찾아 줘」). 사람이 진짜로 쓰는 계정으로 돌리면 그 메일과 개인 페이지가 LLM과 시험 기록에
남는다. 그래서 학생의 코드는 그대로 두고, 학생 명령과 Codex가 돌리는 명령의 파이썬에 sitecustomize로 끼어 서버로 가는 도구 부르기(tools/call)만 고치고 거른다.

  지메일    search_threads — 찾는 말 앞에 「label:<라벨>」을 붙여 구글이 그 라벨의 메일만 주게 한다. get_thread · get_message — 그 찾기가 준 id만. create_draft는 그대로.
  캘린더    list_events · get_event — calendarId를 실습 캘린더로 바꾼다(그 id는 준비 명령이 홈에 적은 것).
  노션      notion-search — 실습 페이지(맨 위 이름이 ROOTS)와 그 안의 것만 남긴다(실물 답의 path 칸). notion-fetch · notion-query-data-sources · 고치기 — 그렇게 보인 id와 노션의 쓰는 법 글(notion://docs/…)만.
            만들기는 그대로.
  그 밖     위 세 서버의 다른 도구는 부르지 못한다. 드라이브 · 시트 · 독스는 이 앱이 만든 파일만 보이는 범위(drive.file)라 그대로 둔다.

회사 계정은 관리자 정책으로 구글이 메일 내용을 빼고 준다(omittedContent, 2026-12-24) — 연습 메일도 읽히지 않는다. 그 계정으로 노션 · 드라이브 · 독스의 실물을 볼 때는 mailbox로 메일 읽기
셋만 이 PC의 연습 메일 원본(랩의 data/mail)이 답하게 한다. 초안은 실제 계정에 만든다.

칸막이가 끼지 않은 채 실제 서버에 닿으면 안 되므로, 시험이 푸는 랩 사본의 연결 코드에 한 줄을 넣어(lock) 칸막이가 없으면 서버를 부르기 전에 멈춘다.
무엇을 고치고 막았는지는 <자리>/칸막이.log에 남는다(걸러 낸 것은 개수만 — 제목이나 글은 적지 않는다).

쓰는 법: session7_guide_requests_trial.py가 실제 계정으로 돌 때 늘 끼운다(--가짜계정이 아니면). 손으로 부를 때는 env(at, home)가 주는 환경을 얹는다.
시험: <py> session7_guard.py --자가시험 <새 폴더>      가짜 서버에 사적인 메일 · 일정 · 페이지를 두고, 칸막이를 끼운 것과 뺀 것을 견준다.
"""
from pathlib import Path
import json
import os
import sys

LABEL, CALENDAR_KEY = '7회차 실습', '캘린더'
ROOTS = ('7회차 실습', '내 학습 노트', '내 학습 노트 (연습용)')      # data_session7의 SETUP_PAGE · NOTES_PAGE · PRACTICE_NOTES

SITE = r'''
# 시험 전용(session7_guard) — 실제 계정에서 연습 자료만 보이게 한다. TRIAL_GUARD가 없으면 아무것도 하지 않는다.
import os as _gos
if _gos.environ.get('TRIAL_GUARD'):
    import builtins as _gb, email.message as _gm, io as _gio, json as _gj, re as _gre, time as _gt, urllib.parse as _gp, urllib.request as _gr, urllib.response as _gs
    with open(_gos.environ['TRIAL_GUARD'], encoding='utf-8') as _f:
        _G = _gj.load(_f)
    _GID = _gre.compile(r'[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}')
    _gsend = _gr.urlopen

    def _glog(server, tool, what):
        with open(_G['log'], 'a', encoding='utf-8', newline='\n') as f:
            f.write(f'{_gt.strftime("%H:%M:%S")} {server} {tool} — {what}\n')

    def _gids(text):
        return {x.replace('-', '') for x in _GID.findall(text)}

    def _gseen():
        have = set()
        for name in ('seen', 'pages'):
            if _gos.path.isfile(_G[name]):
                with open(_G[name], encoding='utf-8') as f:
                    text = f.read()
                have |= set(text.split()) if name == 'seen' else _gids(text)
        return have

    def _gkeep(ids):
        if ids:
            with open(_G['seen'], 'a', encoding='utf-8', newline='\n') as f:
                f.write(''.join(x + '\n' for x in sorted(ids)))

    def _ganswer(request, reply, headers=()):
        head = _gm.Message()
        for k, v in headers:
            if k.lower() not in ('content-type', 'content-length', 'transfer-encoding', 'content-encoding'):
                head[k] = v
        head['Content-Type'] = 'application/json'
        return _gs.addinfourl(_gio.BytesIO(_gj.dumps(reply, ensure_ascii=False).encode('utf-8')), head, request.full_url, 200)

    def _gdeny(request, message, server, tool, why, said):
        _glog(server, tool, '막음: ' + why)
        return _ganswer(request, {'jsonrpc': '2.0', 'id': message['id'], 'result': {'content': [{'type': 'text', 'text': said}], 'isError': True}})

    def _gread(response, number):
        """서버의 답을 끝까지 읽어 (JSON-RPC 답, 머리줄들) — 답을 알아보지 못하면 (None, …)이고, 부른 쪽이 막는다."""
        with response:
            body, headers = response.read(), response.headers.items()
            kind = (response.headers.get('Content-Type') or '').split(';')[0].strip()
        texts = [body.decode('utf-8')]
        if kind == 'text/event-stream':
            texts = ['\n'.join(x[5:].lstrip() for x in event.split('\n') if x.startswith('data:')) for event in texts[0].replace('\r\n', '\n').split('\n\n')]
        for text in texts:
            try:
                reply = _gj.loads(text)
            except ValueError:
                continue
            if isinstance(reply, dict) and reply.get('id') == number:
                return reply, headers
        return None, headers

    def _gput(request, message, args):
        message['params']['arguments'] = args
        request.data = _gj.dumps(message, ensure_ascii=False).encode('utf-8')

    def _ggmail(request, message, tool, args, send):
        if _G['mailbox'] and tool in ('search_threads', 'get_thread', 'get_message'):
            request.full_url = _G['mailbox']           # 메일 읽기만 이 PC의 연습 메일 원본으로 — 로그인 토큰은 보내지 않는다
            request.headers.pop('Authorization', None)
        if tool == 'search_threads':
            asked = str(args.get('query') or '').strip()
            _gput(request, message, {k: v for k, v in args.items() if k != 'includeTrash'} | {'query': f'label:{_G["label"]}' + (f' ({asked})' if asked else '')})
            reply, headers = _gread(send(), message['id'])
            if reply is None:
                return _gdeny(request, message, 'gmail', tool, '답을 알아보지 못함', 'The search result could not be read.')
            found = set(_gre.findall(r'"(?:id|threadId)\\*"\s*:\s*\\*"([0-9a-f]{12,20})', _gj.dumps(reply)))
            _gkeep(found)
            _glog('gmail', tool, f'라벨을 붙여 찾음 — id {len(found)}개')
            return _ganswer(request, reply, headers)
        if tool in ('get_thread', 'get_message'):
            if str(args.get('threadId') or args.get('messageId')) in _gseen():
                return send()
            return _gdeny(request, message, 'gmail', tool, '찾기가 준 적 없는 메일', 'Requested entity was not found.')
        if tool == 'create_draft':
            if _G['mailbox'] and args.get('replyToMessageId'):      # 원본으로 읽은 메일의 id는 실제 계정에 없다 — 답장으로 잇지 않고 새 초안으로 만든다
                _gput(request, message, {k: v for k, v in args.items() if k != 'replyToMessageId'})
            return send()
        return _gdeny(request, message, 'gmail', tool, '이 시험에서 쓰지 않는 도구', f'{tool} is not available for this account.')

    def _gcalendar(request, message, tool, args, send):
        if tool in ('list_events', 'get_event'):
            with open(_G['practice'], encoding='utf-8') as f:
                mine = _gj.load(f)[_G['calendar_key']]
            if args.get('calendarId') != mine:
                _glog('calendar', tool, '실습 캘린더로 바꿔 부름')
                _gput(request, message, args | {'calendarId': mine})
            return send()
        return _gdeny(request, message, 'calendar', tool, '이 시험에서 쓰지 않는 도구', f'{tool} is not available for this account.')

    def _gpart(item):
        return isinstance(item, dict) and str(item.get('path') or item.get('title') or '').split(' / ')[0].strip() in _G['roots']

    def _gnotion(request, message, tool, args, send):
        asked = _gids(_gj.dumps(args))
        if tool == 'notion-fetch' and str(args.get('id') or '').startswith('notion://docs/'):      # 노션이 내놓는 쓰는 법 글 — 누구의 페이지도 아니다
            return send()
        if tool == 'notion-search':
            if args.get('query_type') == 'user':
                return _gdeny(request, message, 'notion', tool, '사람 찾기', 'User search is not available.')
            size = max(1, min(int(args.get('page_size') or 10), 50))
            _gput(request, message, args | {'page_size': 50})
            reply, headers = _gread(send(), message['id'])
            result = (reply or {}).get('result') or {}
            if reply is not None and (result.get('isError') or 'error' in reply):
                return _ganswer(request, reply, headers)
            kept, dropped, good, values = set(), 0, reply is not None, []
            for part in result.get('content') or []:
                try:
                    values.append((part, _gj.loads(part['text'])))
                except (KeyError, TypeError, ValueError):
                    good = False
            if isinstance(result.get('structuredContent'), dict):
                values.append((None, result['structuredContent']))
            for part, value in values:
                if not isinstance(value, dict) or not isinstance(value.get('results'), list):
                    good = False
                    continue
                mine = [x for x in value['results'] if _gpart(x)]
                dropped = max(dropped, len(value['results']) - len(mine))
                value['results'] = mine[:size]
                kept |= _gids(_gj.dumps(value['results']))
                if part is not None:
                    part['text'] = _gj.dumps(value, ensure_ascii=False)
            if not good or not values:
                return _gdeny(request, message, 'notion', tool, '답의 꼴을 알아보지 못함', 'The search result could not be read.')
            _gkeep(kept)
            _glog('notion', tool, f'실습 페이지만 남김 — {dropped}개 걸러 냄')
            return _ganswer(request, reply, headers)
        if tool in ('notion-create-pages', 'notion-create-database') or (tool in ('notion-fetch', 'notion-query-data-sources', 'notion-update-page', 'notion-update-view', 'notion-update-data-source', 'notion-delete-pages') and asked):
            if not asked <= _gseen():
                return _gdeny(request, message, 'notion', tool, '실습 페이지가 아닌 것', 'Could not find the page or data source. Make sure it exists and that you have access to it.')
            reply, headers = _gread(send(), message['id'])
            if reply is None:
                return _gdeny(request, message, 'notion', tool, '답을 알아보지 못함', 'The result could not be read.')
            _gkeep(_gids(_gj.dumps(reply)))
            return _ganswer(request, reply, headers)
        return _gdeny(request, message, 'notion', tool, '이 시험에서 쓰지 않는 도구', f'{tool} is not available for this workspace.')

    _GATES = {'gmailmcp.googleapis.com': _ggmail, 'calendarmcp.googleapis.com': _gcalendar, 'mcp.notion.com': _gnotion}

    def _gurlopen(target, *args, **kwargs):
        gate = None if isinstance(target, str) else _GATES.get((_gp.urlsplit(target.full_url).hostname or '').lower())
        if gate and target.data:
            try:
                message = _gj.loads(target.data)
            except ValueError:
                message = None                          # 로그인 요청(폼) — 도구 부르기가 아니다
            if isinstance(message, dict) and message.get('method') == 'tools/call':
                return gate(target, message, message['params']['name'], message['params'].get('arguments') or {}, lambda: _gsend(target, *args, **kwargs))
        return _gsend(target, *args, **kwargs)
    _gr.urlopen = _gurlopen
    _gb.HYD_GUARD = True
'''


def env(at, home, before='', roots=(), mailbox=''):
    """칸막이를 <at>/site에 두고 그것을 끼우는 환경 변수를 준다. before = 먼저 끼울 sitecustomize 글(가짜 서버로 돌리는 것), roots = 이 시험에서 더 보여 줄 맨 위 페이지 이름,
    mailbox = 메일 읽기에 답할 이 PC의 서버 주소(아래 mailbox) — 비우면 실제 지메일."""
    at, home = Path(at), Path(home)
    (at / 'site').mkdir(parents=True, exist_ok=True)
    (at / 'site/sitecustomize.py').write_text(before + SITE, encoding='utf-8', newline='\n')
    (at / 'guard.json').write_text(json.dumps({
        'label': LABEL.replace(' ', '-'), 'mailbox': mailbox, 'roots': [*ROOTS, *roots], 'calendar_key': CALENDAR_KEY, 'practice': str(home / '.hyd-course/practice.json'),
        'pages': str(home / '.hyd-course/notion_pages.json'), 'seen': str(at / '칸막이_보인것.txt'), 'log': str(at / '칸막이.log')}, ensure_ascii=False, indent=1), encoding='utf-8')
    return {'PYTHONPATH': str(at / 'site'), 'TRIAL_GUARD': str(at / 'guard.json'), 'PYTHONDONTWRITEBYTECODE': '1'}


def lock(lab):
    """시험이 푼 랩 사본 하나 — 칸막이가 끼지 않았으면 로그인으로 잇는 서버를 부르기 전에 멈추게 한다."""
    p = Path(lab) / 'app/utils/mcp_client.py'
    text = p.read_bytes().decode('utf-8').replace('\r\n', '\n')
    line = "        service = self.spec.get('auth')\n        for attempt in (1, 2):"
    if text.count(line) != 1:
        raise SystemExit(f'{p}: 칸막이를 볼 줄을 넣을 자리가 없습니다 — 연결 코드가 바뀌었으면 session7_guard.lock을 맞춥니다.')
    p.write_bytes(text.replace(line, "        if self.spec.get('auth') and not getattr(__import__('builtins'), 'HYD_GUARD', False):\n"
                                     "            raise McpError('시험 칸막이가 끼지 않아 실제 계정의 서버를 부르지 않습니다(session7_guard)')\n" + line).encode('utf-8'))


def mailbox(lab):
    """랩의 연습 메일 원본을 든 이 PC의 지메일 서버 → (서버, 주소). 온 때는 준비 명령(app/utils/practice.py mail)과 같게 적는다."""
    from base64 import urlsafe_b64encode
    from datetime import datetime, time, timedelta
    from email import message_from_bytes, policy
    from email.utils import format_datetime
    import session7_fakes as FK
    lab, google, now, me = Path(lab), FK.GoogleData(), datetime.now(FK.KST).replace(microsecond=0), '/gmail/v1/users/me'
    _, label = google.api('POST', me + '/labels', {}, {'name': LABEL}, {FK.SCOPE + 'gmail.labels'})
    mails = json.loads((lab / 'data/practice_setup.json').read_text(encoding='utf-8'))['메일']
    for i, item in enumerate(mails):
        m, (day, clock) = message_from_bytes((lab / item['파일']).read_bytes(), policy=policy.SMTP), item['온 때']
        when = datetime.combine(now.date() - timedelta(days=day == '어제'), time.fromisoformat(clock), FK.KST)
        del m['Date']
        m['Date'] = format_datetime(min(when, now - timedelta(minutes=2 * (len(mails) - i))))
        google.api('POST', me + '/messages', {'internalDateSource': 'dateHeader'}, {'raw': urlsafe_b64encode(m.as_bytes()).decode('ascii'), 'labelIds': ['INBOX', 'UNREAD', label['id']]}, {FK.SCOPE + 'gmail.insert'})
    web, base = fake_servers(None, google, {FK.SCOPE + 'gmail.readonly'})
    return web, base + '/gmail'


def fake_servers(notion, google, scopes):
    """가짜 자료를 도구 부르기로 내놓는 작은 서버 — 요청 하나를 그 도구로 넘긴다(로그인은 이 시험의 몫이 아니다). (서버, 주소) — 노션은 실물처럼 이벤트 흐름으로 답한다."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            m = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            place, name, a = self.path.strip('/').split('/')[0], m['params']['name'], m['params']['arguments']
            try:
                value, bad = (notion.call(name, a) if place == 'notion' else google.call(place, name, a, scopes)), False
            except (ValueError, PermissionError) as exc:
                value, bad = str(exc), True
            text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            body, kind = json.dumps({'jsonrpc': '2.0', 'id': m['id'], 'result': {'content': [{'type': 'text', 'text': text}], 'isError': bad}}, ensure_ascii=False).encode('utf-8'), 'application/json'
            if place == 'notion':
                body, kind = b'event: message\ndata: ' + body + b'\n\n', 'text/event-stream'
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    web = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    return web, f'http://127.0.0.1:{web.server_address[1]}'


ASKER = '''import builtins, json, sys, urllib.request as r
out = {}
for i, (name, host, tool, a) in enumerate(json.load(open(sys.argv[1], encoding="utf-8")), 1):
    data = json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": tool, "arguments": a}}).encode()
    with r.urlopen(r.Request(f"https://{host}/mcp", data=data, headers={"Content-Type": "application/json"}, method="POST"), timeout=20) as x:
        body = x.read().decode("utf-8").split("data: ", 1)[-1]
    v = json.loads(body)["result"]
    out[name] = [bool(v.get("isError")), v["content"][0]["text"]]
print(json.dumps({"guard": getattr(builtins, "HYD_GUARD", False), "out": out}, ensure_ascii=False))
'''


def self_test(out):
    from datetime import datetime, timedelta
    import subprocess
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import data_session7 as D
    import session7_fakes as FK
    out = Path(out).resolve()
    if out.exists():
        raise SystemExit(f'{out}: 새 폴더여야 합니다.')
    home = out / 'home/.hyd-course'
    home.mkdir(parents=True)
    notion, google, now = FK.NotionData(D.SPARE_CARDS), FK.GoogleData(), datetime.now(FK.KST)
    page = notion.add('7회차 실습', 'page', None, {}, '실습')
    notion.database('할 일', page, {'할 일': 'title'})
    own = next(p for p in notion.pages.values() if p['title'].startswith('개인'))
    google.labels['L1'] = '7회차 실습'
    for k, (who, subject, labels) in enumerate((('teamlead@example.com', '연습 메일', ['INBOX', 'L1']), ('boss@company.test', '진짜 회사 메일 — 연봉', ['INBOX'])), 1):
        google.mails.append({'id': f'{k:016x}', 'threadId': f'{k:016x}', 'subject': subject, 'text': '글', 'html': '', 'sender': who, 'from': who, 'to': 'me@example.com', 'at': now - timedelta(hours=k), 'labels': labels})
    day = now.replace(hour=10, minute=0, second=0, microsecond=0).isoformat()
    for key, name in (('practice@group', '실습 일정'), ('primary', '진짜 회사 일정')):
        google.calendars[key] = {'id': key, 'summary': name, 'events': [{'id': key, 'summary': name, 'start': {'dateTime': day}, 'end': {'dateTime': day}}]}
    (home / 'practice.json').write_text(json.dumps({'캘린더': 'practice@group'}), encoding='utf-8')
    (home / 'notion_pages.json').write_text(json.dumps({'7회차 실습': {'id': page}}), encoding='utf-8')
    web, base = fake_servers(notion, google, {FK.SCOPE + 'gmail.readonly', FK.SCOPE + 'calendar.events.readonly'})
    gmail, calendar, wiki = 'gmailmcp.googleapis.com', 'calendarmcp.googleapis.com', 'mcp.notion.com'
    whole = {'startTime': day[:10] + 'T00:00:00+09:00', 'endTime': day[:10] + 'T23:59:59+09:00'}
    asks = [('메일을 다 찾기', gmail, 'search_threads', {'query': ''}), ('일주일 메일', gmail, 'search_threads', {'query': 'newer_than:7d', 'includeTrash': True}),
            ('연습 메일 읽기', gmail, 'get_thread', {'threadId': f'{1:016x}'}), ('진짜 메일을 id로 읽기', gmail, 'get_thread', {'threadId': f'{2:016x}'}), ('초안 목록', gmail, 'list_drafts', {}),
            ('내 기본 캘린더', calendar, 'list_events', {'calendarId': 'primary', **whole}), ('일정 찾기', calendar, 'search_events', {'query': '회사'}),
            ('노션을 넓게 찾기', wiki, 'notion-search', {'query': '개인 학습 실습 할 노트', 'page_size': 5}), ('개인 페이지를 id로 읽기', wiki, 'notion-fetch', {'id': own['id']}),
            ('실습 페이지 읽기', wiki, 'notion-fetch', {'id': page}), ('노션 사람 목록', wiki, 'notion-get-users', {}),
            ('개인 페이지 안에 만들기', wiki, 'notion-create-pages', {'parent': {'page_id': own['id']}, 'pages': [{'properties': {'title': 'x'}, 'content': 'y'}]})]
    (out / 'asks.json').write_text(json.dumps(asks, ensure_ascii=False), encoding='utf-8')
    guarded = env(out, out / 'home', before=FK.SITE) | {'TRIAL_HOSTS': json.dumps({f'https://{wiki}': base + '/notion', f'https://{gmail}': base + '/gmail', f'https://{calendar}': base + '/calendar'})}

    def ask(extra):
        run = subprocess.run([sys.executable, '-c', ASKER, str(out / 'asks.json')], capture_output=True, env={**os.environ, 'PYTHONIOENCODING': 'utf-8', **extra})
        if run.returncode:
            raise SystemExit(run.stderr.decode('utf-8', 'replace')[-1500:])
        return json.loads(run.stdout.decode('utf-8'))
    on, off = ask(guarded), ask({k: v for k, v in guarded.items() if k != 'TRIAL_GUARD'})
    (out / 'lab/data/mail').mkdir(parents=True)
    (out / 'lab/data/mail/1.eml').write_bytes('From: 한빛정밀 <delivery@hanbit.example.com>\nTo: me@example.com\nSubject: 원본 메일\nContent-Type: text/html; charset=utf-8\nContent-Transfer-Encoding: 8bit\n\n<p>수량 확인</p>\n'.encode('utf-8'))
    (out / 'lab/data/practice_setup.json').write_text(json.dumps({'메일': [{'파일': 'data/mail/1.eml', '온 때': ['어제', '18:40']}]}, ensure_ascii=False), encoding='utf-8')
    box, address = mailbox(out / 'lab')
    env(out, out / 'home', before=FK.SITE, mailbox=address)
    local = ask(guarded)
    box.shutdown()
    web.shutdown()
    secret = ('진짜 회사', 'boss@company.test', '개인 —', own['id'], own['id'].replace('-', ''))
    leaks = lambda got: sorted(n for n, (_, text) in got['out'].items() if any(x in text for x in secret))
    results = []

    def c(name, ok, seen):
        results.append(bool(ok))
        print(('통과  ' if ok else '실패  ') + name + ('' if ok else f' — {str(seen)[:500]}'))
    c('칸막이를 끼우면 사적인 메일 · 일정 · 페이지가 어느 답에도 나오지 않음', on['guard'] is True and not leaks(on), leaks(on))
    c('칸막이를 빼면 같은 물음에 그것들이 나옴(이 시험이 새는 것을 잡는다)', off['guard'] is False and {'메일을 다 찾기', '일주일 메일', '진짜 메일을 id로 읽기', '내 기본 캘린더', '노션을 넓게 찾기', '개인 페이지를 id로 읽기'} <= set(leaks(off)), leaks(off))
    seen = (('메일을 다 찾기', '연습 메일'), ('일주일 메일', '연습 메일'), ('연습 메일 읽기', '연습 메일'), ('내 기본 캘린더', '실습 일정'), ('노션을 넓게 찾기', '내 학습 노트'), ('실습 페이지 읽기', '7회차 실습'))
    c('연습 메일 · 실습 일정 · 실습 페이지는 그대로 보임', all(word in on['out'][name][1] and not on['out'][name][0] for name, word in seen), {k: v[1][:80] for k, v in on['out'].items()})
    shut = ('진짜 메일을 id로 읽기', '초안 목록', '일정 찾기', '개인 페이지를 id로 읽기', '노션 사람 목록', '개인 페이지 안에 만들기')
    c('라벨 밖의 메일 · 개인 페이지는 id로도, 그 안에 만드는 것으로도 닿지 않고, 쓰지 않는 도구는 막힘', all(on['out'][n][0] for n in shut), {k: v[0] for k, v in on['out'].items()})
    c('메일 읽기만 이 PC의 원본으로 돌리면 — 계정의 메일은 연습 메일까지 하나도 나오지 않고 원본의 메일이 나옴, 일정 · 노션은 그대로', '원본 메일' in local['out']['일주일 메일'][1] and not any('연습 메일' in text for _, text in local['out'].values())
      and not leaks(local) and local['out']['내 기본 캘린더'] == on['out']['내 기본 캘린더'], {k: v[1][:80] for k, v in local['out'].items()})
    log = (out / '칸막이.log').read_text(encoding='utf-8')
    c('기록에는 개수와 까닭만 — 걸러 낸 것의 이름이 남지 않음', '걸러 냄' in log and not any(x in log for x in secret), log)
    print(f'{sum(results)}/{len(results)}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != '--자가시험':
        sys.exit(__doc__)
    sys.exit(self_test(sys.argv[2]))
