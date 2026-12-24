"""연습 자료 넣기 — 아침 브리핑을 해 볼 메일과 일정을 내 지메일 · 캘린더에 채우는 준비(미리 만들어 둔 것, 고치지 않는다). 랩에서는 app/utils/practice.py.
파이썬 3.13 이상 표준 라이브러리만 쓴다. run.py가 personal.MORE_SETUP · MORE_CHECKS · LOGIN_CHECKS에 넣어, 준비 명령과 연결 점검이 함께 부른다. LLM은 부르지 않는다.

    python run.py setup          오늘 쓸 연습 자료를 넣는다. 오늘 이미 다 넣었으면 로그인 없이 그대로 둔다. 다른 날 다시 치면 그날 것으로 새로 넣는다.
    python run.py setup again    오늘 넣은 것을 지웠을 때 — 메일과 일정을 다시 넣는다

차례(중간에 멈춰도 6은 꼭 하고, 다시 치면 넣지 못한 것만 이어서 넣는다):
    1. 넣는 데만 쓰는 구글 로그인(SERVICE)을 한 번 한다 — 범위 셋: 메일 넣기(gmail.insert) · 라벨 만들기(gmail.labels) · 이 앱이 만든 캘린더 다루기(calendar.app.created).
       에이전트가 쓰는 로그인(google)과 범위도 토큰 자리도 따로다. 에이전트는 이 권한을 갖지 않는다.
    2. 라벨을 만든다(있으면 그대로) — 실습 뒤에 연습 메일을 한 번에 찾아 지우기 위한 표시다.
    3. 연습 메일(data/mail/*.eml)을 받은편지함에 넣는다. 어제 저녁부터 오늘 아침 사이에 온 것처럼 온 때를 적는다(아직 오지 않은 시각이면 지금 바로 앞으로).
       메일을 보내는 것이 아니라 내 메일함에 바로 넣는 것이라, 아무에게도 가지 않는다. 보낸 사람은 모두 연습용 주소(example.com)다.
    4. 캘린더를 만들고(있으면 그대로) 오늘 일정을 넣는다. 알림 · 초대는 없다.
    5. 그 캘린더의 id를 에이전트 설정(agent.json)의 calendars에 적는다. 에이전트의 「일정 보기」 범위로는 내 캘린더 목록을 볼 수 없어서다.
       calendars에 적힌 것은 지시 뒤에 「## 캘린더」로 붙어 LLM에게 간다.
    6. 넣는 데 쓴 허가를 거둔다. 구글은 한 앱에 준 허가를 한꺼번에 거두므로, 에이전트가 쓰던 구글 로그인도 함께 끊긴다 — 그 토큰도 이 PC에서 지우고 다시 로그인하라고 알린다.
       드라이브에 자료를 올려 둔 뒤라면 다시 로그인하고 python run.py setup drive도 한 번 더 치라고 알린다(허가가 끊기면 이 앱이 올린 파일도 못 읽게 될 수 있다 — app/utils/personal.py).

어디까지 넣었는지는 랩 폴더 밖 내 홈(MEMORY)에 적어 둔다. 로그인한 계정에 그 라벨이 없으면(다른 계정이거나 라벨을 지웠음) 처음부터 넣는다.

넣을 것의 정의 — data/practice_setup.json:
    {"이름": "<라벨 · 캘린더 이름>",
     "메일": [{"파일": "data/mail/<이름>.eml", "온 때": ["어제" 또는 "오늘", "HH:MM"]}, …],
     "일정": [{"제목": "…", "시작": "HH:MM", "끝": "HH:MM", "메모": "…"}, …]}
"""
from datetime import datetime, timedelta, timezone
from email import message_from_bytes, policy
from email.utils import format_datetime, parseaddr
from pathlib import Path
import base64
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from app.utils import lab_agent as A
from app.utils import oauth, personal

SPEC = 'data/practice_setup.json'
MEMORY = Path.home() / '.hyd-course' / 'practice.json'
SERVICE = 'google-setup'
AUTH = 'https://www.googleapis.com/auth/'
SCOPES = (AUTH + 'gmail.insert', AUTH + 'gmail.labels', AUTH + 'calendar.app.created')
GMAIL = 'https://gmail.googleapis.com/gmail/v1/users/me'
CALENDAR = 'https://www.googleapis.com/calendar/v3'
KST = timezone(timedelta(hours=9))
TIMEOUT_S = 60
SETTINGS_KEYS = ('calendars',)
CLOCK = re.compile(r'([01]?\d|2[0-3]):([0-5]\d)')

oauth.SERVICES[SERVICE] = {k: v for k, v in oauth.SERVICES['google'].items() if k != 'scopes_file'} | {
    'title': '구글(연습 자료 넣기)', 'scopes': list(SCOPES), 'again': 'python run.py setup'}


# ───────────── 정의 · 기억 ─────────────
def spec():
    """넣을 것의 정의 — 꼴이 틀리거나 메일 파일이 없으면 로그인하기 전에 그 자리를 대며 멈춘다."""
    value = personal.json_file(SPEC, '연습 자료 파일')
    if value is None:
        raise A.Stop(f'{SPEC}이 없습니다 — 받은 ZIP의 파일을 지우지 않습니다.')
    mails, events = value.get('메일'), value.get('일정')
    ok = (isinstance(value.get('이름'), str) and value['이름'].strip() and isinstance(mails, list) and isinstance(events, list)
          and all(isinstance(m, dict) and isinstance(m.get('파일'), str) and isinstance(m.get('온 때'), list) and len(m['온 때']) == 2
                  and m['온 때'][0] in ('어제', '오늘') and CLOCK.fullmatch(str(m['온 때'][1])) for m in mails)
          and all(isinstance(e, dict) and isinstance(e.get('제목'), str) and e['제목'].strip()
                  and all(CLOCK.fullmatch(str(e.get(k, ''))) for k in ('시작', '끝')) for e in events))
    if not ok:
        raise A.Stop(f'{SPEC} — 꼴이 맞지 않습니다: {{"이름", "메일": [{{"파일", "온 때": ["어제"|"오늘", "HH:MM"]}}], "일정": [{{"제목", "시작", "끝", "메모"}}]}} '
                     '(꼴은 app/utils/practice.py 맨 위 설명).')
    for m in mails:
        if not (A.ROOT / m['파일']).is_file():
            raise A.Stop(f'{m["파일"]}이 없습니다 — 받은 ZIP의 파일을 지우지 않습니다.')
    return value


def memory():
    try:
        value = json.loads(MEMORY.read_text(encoding='utf-8')) if MEMORY.is_file() else {}
    except ValueError:
        raise A.Stop(f'{MEMORY.name}(내 홈 폴더의 .hyd-course)을 읽지 못했습니다 — 그 파일을 지우고 python run.py setup을 다시 칩니다.')
    return value if isinstance(value, dict) else {}


def remember(state):
    MEMORY.parent.mkdir(parents=True, exist_ok=True)
    MEMORY.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')


def now():
    return datetime.now(KST).replace(microsecond=0)


def left(want, state):
    """오늘 아직 넣지 않은 (메일, 일정)."""
    done = state if state.get('날짜') == now().date().isoformat() else {}
    return ([m for m in want['메일'] if m['파일'] not in done.get('메일', [])], [e for e in want['일정'] if e['제목'] not in done.get('일정', [])])


# ───────────── 에이전트 설정의 캘린더 ─────────────
def calendars():
    """에이전트 설정에 적힌 {캘린더 이름: id} — 없으면 {}."""
    value = A.read_settings().get('calendars', {})
    if not isinstance(value, dict) or not all(isinstance(v, str) for v in value.values()):
        raise A.Stop(f'{A.FILES["settings"]}의 calendars는 {{"캘린더 이름": "캘린더 id"}} 꼴이어야 합니다 — 준비 명령(python run.py setup)이 적습니다.')
    return {k: v for k, v in value.items() if v.strip()}


def instructions():
    """캘린더 — 준비 명령이 적은 것을 「## 캘린더」로 지시 뒤에 붙인다."""
    found = calendars()
    return '## 캘린더 (이름: calendarId)\n' + '\n'.join(f'- {k}: {v}' for k, v in found.items()) if found else ''


def write_calendar(name, calendar_id):
    p = A.ROOT / A.FILES['settings']
    value = A.read_settings()
    if value.get('calendars', {}).get(name) == calendar_id:
        return
    value['calendars'] = {**value.get('calendars', {}), name: calendar_id}
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    A.say(f'  적음    에이전트 설정({A.FILES["settings"]})에 「{name}」 캘린더')


# ───────────── 구글에 넣기 ─────────────
def api(method, url, body=None, params=None, missing=None):
    """구글 API 한 번 → 답(dict). missing을 주면 404일 때 멈추지 않고 그 값을 돌려준다. 받지 않으면 그 까닭으로 멈춘다."""
    if params:
        url += '?' + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, data=json.dumps(body).encode('utf-8') if body is not None else None, method=method,
                                     headers={'Authorization': f'Bearer {oauth.token(SERVICE)}', 'Content-Type': 'application/json'})
    try:
        with A.open_url(request, timeout=TIMEOUT_S) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        said = exc.read().decode('utf-8', 'replace')
        if exc.code == 404 and missing is not None:
            return missing
        try:
            said = json.loads(said)['error']['message']
        except (ValueError, KeyError, TypeError):
            pass
        raise A.Stop(f'구글이 받지 않았습니다({exc.code}) — {personal.google_reason(said)[:400]}. 고친 뒤 python run.py setup을 다시 치면 넣지 못한 것만 이어서 넣습니다.')
    except (urllib.error.URLError, OSError) as exc:
        raise A.Stop(f'구글에 닿지 못했습니다({getattr(exc, "reason", exc)}) — 인터넷 연결을 보고 python run.py setup을 다시 칩니다. 넣지 못한 것만 이어서 넣습니다.')
    return json.loads(raw) if raw else {}


def prepare(again=False):
    want, state = spec(), memory()
    if again:
        state = {k: v for k, v in state.items() if k not in ('날짜', '메일', '일정')}
    name = want['이름']
    A.say(f'연습 자료 — 내 받은편지함에 메일 {len(want["메일"])}통, 「{name}」 캘린더에 오늘 일정 {len(want["일정"])}개를 넣습니다({SPEC}).')
    if not any(left(want, state)) and state.get('캘린더'):
        A.say('  그대로  오늘 쓸 메일과 일정을 이미 넣었습니다(지웠으면 python run.py setup again)')
        write_calendar(name, state['캘린더'])
        return
    A.say('  넣는 데만 쓰는 구글 로그인을 한 번 합니다. 다 넣으면 이 허가를 바로 거둡니다.')
    held = oauth.signed_in('google')                 # 에이전트가 쓰던 구글 로그인 — 아래에서 함께 끊긴다
    oauth.login(SERVICE)
    try:
        lacking = oauth.lacking(SERVICE)
        if lacking:
            raise A.Stop(f'동의 화면에서 {" · ".join(lacking)} 권한을 허용하지 않아 넣지 못합니다 — python run.py setup을 다시 치고, 동의 화면의 칸을 모두 고른 뒤 「계속」을 누릅니다.')
        fill(want, state)
    finally:
        A.say('  넣는 데 쓴 허가를 거둡니다.')
        oauth.logout(SERVICE)
        if held:
            oauth.forget('google')
            A.say('  구글은 한 계정이 이 앱에 준 허가를 한꺼번에 거둡니다. 그래서 앞서 한 구글 로그인도 이 PC에서 지웠습니다 — python run.py login google로 다시 로그인합니다.')
            if personal.drive_made():
                A.say('  드라이브에 올린 자료는 이제 에이전트가 읽지 못할 수 있습니다. 다시 로그인한 뒤 python run.py setup drive를 한 번 더 치면, 못 읽게 된 것만 새로 올립니다.')
    A.say('연습 자료를 다 넣었습니다 — 지메일 받은편지함과 구글 캘린더를 열어 봅니다.')


def fill(want, state):
    name, today = want['이름'], now().date()
    label = next((x for x in api('GET', GMAIL + '/labels').get('labels', []) if x.get('name') == name), None)
    if state.get('라벨') and (not label or label['id'] != state['라벨']):
        state = {}                                   # 기억한 것은 다른 계정(또는 지운 라벨)의 것이다
    if label:
        A.say(f'  그대로  「{name}」 라벨 — 이미 있습니다')
    else:
        label = api('POST', GMAIL + '/labels', {'name': name, 'labelListVisibility': 'labelShow', 'messageListVisibility': 'show'})
        A.say(f'  만듦    「{name}」 라벨')
    if state.get('날짜') != today.isoformat():
        state = {k: v for k, v in state.items() if k == '캘린더'}
    state |= {'날짜': today.isoformat(), '라벨': label['id'], '메일': state.get('메일', []), '일정': state.get('일정', [])}
    remember(state)
    mails, events = left(want, state)
    for i, item in enumerate(mails):
        raw, who, title, when = mail(item, len(mails) - i)
        api('POST', GMAIL + '/messages', {'raw': raw, 'labelIds': ['INBOX', 'UNREAD', label['id']]}, {'internalDateSource': 'dateHeader'})
        state['메일'].append(item['파일'])
        remember(state)
        A.say(f'  넣음    메일 「{title}」 — {who}, {"오늘" if when.date() == today else "어제"} {when:%H:%M}')
    found = api('GET', f'{CALENDAR}/calendars/{urllib.parse.quote(state["캘린더"])}', missing={}) if state.get('캘린더') else {}
    if found.get('id'):
        A.say(f'  그대로  「{name}」 캘린더 — 이미 있습니다')
    else:
        found = api('POST', CALENDAR + '/calendars', {'summary': name, 'timeZone': 'Asia/Seoul'})
        state['캘린더'] = found['id']
        remember(state)
        A.say(f'  만듦    「{name}」 캘린더')
    for item in events:
        start, end = (datetime.combine(today, datetime.strptime(item[k], '%H:%M').time(), KST) for k in ('시작', '끝'))
        api('POST', f'{CALENDAR}/calendars/{urllib.parse.quote(state["캘린더"])}/events',
            {'summary': item['제목'], 'description': item.get('메모', ''), 'start': {'dateTime': start.isoformat()}, 'end': {'dateTime': end.isoformat()},
             'reminders': {'useDefault': False, 'overrides': []}}, {'sendUpdates': 'none'})
        state['일정'].append(item['제목'])
        remember(state)
        A.say(f'  넣음    일정 「{item["제목"]}」 — 오늘 {item["시작"]}~{item["끝"]}')
    write_calendar(name, state['캘린더'])


def mail(item, after):
    """메일 파일 하나 → (넣을 값, 보낸 사람 이름, 제목, 온 때). 온 때가 아직 오지 않은 시각이면 지금 바로 앞으로 당긴다(after = 이 메일부터 남은 수 — 차례가 바뀌지 않게)."""
    message = message_from_bytes((A.ROOT / item['파일']).read_bytes(), policy=policy.SMTP)
    day, clock = item['온 때']
    when = datetime.combine(now().date() - timedelta(days=day == '어제'), datetime.strptime(clock, '%H:%M').time(), KST)
    when = min(when, now() - timedelta(minutes=2 * after))
    del message['Date']
    message['Date'] = format_datetime(when)
    who, address = parseaddr(str(message['From']))
    return base64.urlsafe_b64encode(message.as_bytes()).decode('ascii'), who or address, str(message['Subject']), when


# ───────────── 연결 점검 ─────────────
def check():
    """연결 점검의 줄 — 오늘 쓸 연습 자료를 넣었는지, 에이전트 설정에 캘린더가 적혔는지."""
    want, state = spec(), memory()
    waiting = any(left(want, state))
    other = state.get('날짜') if state.get('날짜') != now().date().isoformat() else None
    personal.line(not waiting, '오늘 쓸 연습 메일 · 일정', '' if not waiting else f'{other}에 넣은 것이 있습니다. 브리핑을 오늘 것으로 다시 하려면 python run.py setup을 칩니다' if other
                  else 'python run.py setup으로 넣습니다')
    known = calendars().get(want['이름'])
    personal.line(bool(known), f'에이전트 설정의 「{want["이름"]}」 캘린더', '' if known else 'python run.py setup이 적습니다')


def check_account():
    """구글에 로그인한 뒤의 연결 점검 — 오늘 쓸 자료를 넣었으면, 그 로그인으로 실습 캘린더가 열리고 연습 메일이 읽히는지 본다. 둘 다 로그인과 도구 목록은 멀쩡해 보여, 여기서 알리지 않으면
    에이전트가 「일정이 없다 · 온 메일이 없다」고 답한 뒤에야 안다."""
    want, state = spec(), memory()
    known = calendars().get(want['이름'])
    if known and not any(left(want, state)):
        same_account(want['이름'], known)
        mail_shown(want['이름'])


def asked(word, tool, values):
    """에이전트 설정에서 이름에 word가 든 서버의 도구를 한 번 부른다 → (결과, 문제의 글). 그런 서버가 설정에 없으면 None."""
    from app.utils import mcp_client as M
    servers = M.configured()
    found = next((n for n in servers if word in n), None)
    if not found:
        return None
    server = M.Server(found, servers[found])
    try:
        server.connect()
        got = server.call(tool, values)
        return got, str(got['error']) if isinstance(got, dict) and 'error' in got else ''
    except M.McpError as exc:
        return None, str(exc)
    finally:
        server.close()


def same_account(name, calendar_id):
    """에이전트의 구글 로그인으로 그 캘린더가 열리는지 — 준비 명령과 다른 계정으로 로그인했으면 열리지 않는다."""
    day = now().date()
    answer = asked('calendar', 'list_events', {'calendarId': calendar_id, 'startTime': f'{day}T00:00:00+09:00', 'endTime': f'{day}T23:59:59+09:00'})
    if answer:
        problem = answer[1]
        personal.line(not problem, f'구글 로그인으로 「{name}」 캘린더 열기',
                      f'열리지 않았습니다({personal.google_reason(problem)[:160]}). 준비 명령에서 고른 계정과 다른 계정으로 로그인했으면 python run.py login google로 다시 로그인합니다' if problem else '')


def mail_shown(name):
    """에이전트의 구글 로그인으로 연습 메일이 읽히는지 — 회사나 학교가 준 계정은 관리자 정책으로 구글이 메일 내용을 빼고 줄 수 있다(찾은 수와 omittedContent만 온다 — 2026-12-24 회사 계정에서 봄)."""
    answer = asked('gmail', 'search_threads', {'query': f'label:{name.replace(" ", "-")} newer_than:2d', 'pageSize': 5})
    if answer:
        got, problem = answer
        hidden = isinstance(got, dict) and got.get('omittedContent')
        personal.line(not problem and not hidden, '구글 로그인으로 연습 메일 읽기',
                      '구글이 메일 내용을 가리고 줍니다. 회사나 학교에서 받은 계정은 관리자 정책으로 이럴 수 있습니다. python run.py setup again을 치고 개인 gmail 계정을 고른 다음, '
                      'python run.py login google도 그 계정으로 다시 합니다' if hidden else f'읽지 못했습니다({personal.google_reason(problem)[:160]})' if problem else '')
