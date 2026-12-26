"""내 계정 실습 도우미 — 에이전트가 내 노션 · 구글에서 일하는 랩(7회차)에 더하는 코드(미리 만들어 둔 것, 고치지 않는다). 랩에서는 app/utils/personal.py.
파이썬 3.13 이상 표준 라이브러리만 쓴다. run.py가 lab_agent.main(extensions=[…, personal])로 넘기고, 그 랩에서 쓸 명령과 설정을 이 모듈의 이름에 정해 준다:

    personal.COMMANDS = personal.commands('check', 'setup', 'upload', 'server-tools', 'tools')   그 랩의 명령(아래)
    personal.RECORDED = {'run_skill_script'}                   (있으면) 키가 있을 때 결과를 기록해 두고, 키 없이 다시 보일 때는 기록을 쓰는 도구 —
                                                               오늘 날짜처럼 다시 돌리면 결과가 달라지는 도구(app/utils/lab_agent.py 맨 위 「키가 없을 때」)
    personal.CONTACTS = 'app/features/contacts.json'          (있으면) 연락처 파일 — {"이름": "주소"}(_로 시작하는 이름은 메모). 값이 있는 이름을 지시 뒤에
                                                               「## 연락처」로 붙여 모델에 보낸다(모델은 파일을 읽지 못한다)
    personal.SETUP = 'data/notion_setup.json'                 노션 준비 파일 — 내 노션에 있어야 할 것과 준비 명령이 만들 것:
        {"찾을 것": ["내가 이미 만든 페이지 · 데이터베이스 이름", …],
         "만들 것": {"페이지": "<내 노션 맨 위에 둘 페이지 이름>", "설명": "<그 페이지 첫 줄>",
                    "데이터베이스": [{"제목": "…", "칸": "CREATE TABLE (\"칸 이름\" TITLE, …)", "카드": […]}, …],      칸은 노션 데이터베이스 만들기 도구의 꼴(SQL DDL),
                                  표에는 적은 차례로 보인다. 카드(없어도 됨)는 아래 「없으면 만들 것」의 카드와 같은 꼴이고, 칸 값의 {오늘} · {금요일} · {다음 주 월요일}은 준비 명령을 친 날에서 센 날짜로 바뀐다
                    "페이지들": [{"제목": "…", "본문": "…(노션 마크다운)"}, …]},
         "없으면 만들 것": [{"페이지": "<내가 앞 회차에 만든 페이지 이름>", "설명": "<그 페이지 첫 줄>",      (있으면) 그 이름의 페이지가 내 노션에 없을 때만
                          "데이터베이스": {"제목": "…", "칸": "CREATE TABLE (…)"},                  그 페이지 · 그 안의 데이터베이스 하나 · 카드들을 만든다.
                          "카드": [{"칸": {"칸 이름": "값", …}, "본문": "…"}, …],                         있으면 한 글자도 손대지 않는다.
                          "연습용": "<이름>"}, …]}                                                     (있으면) python run.py setup notes가 그 이름으로 하나 더 만든다
    personal.DRIVE_SETUP = 'data/drive_setup.json'            (있으면) 드라이브 준비 파일 — python run.py setup drive가 내 드라이브에 올릴 것:
        {"폴더": "<내 드라이브 맨 위에 둘 폴더 이름>", "파일들": [{"파일": "<랩 폴더 안 파일>", "제목": "<드라이브에 둘 제목>"}, …]}
    personal.MORE_SETUP = practice.prepare                    (있으면) 준비 명령이 노션 준비 뒤에 부를 그 랩의 준비 — again=True면 다시 넣기(python run.py setup again)
    personal.MORE_CHECKS = practice.check                     (있으면) 연결 점검이 그 준비를 보는 줄
    personal.LOGIN_CHECKS = practice.check_account            (있으면) 연결 점검이 구글 로그인을 본 뒤, 그 로그인으로 준비한 것이 열리는지 보는 줄

명령(사람이 자기 터미널에서 친다 — LLM을 부르지 않는다):
    python run.py check                연결 점검 — 파이썬 · LLM 키 · 로그인(서비스마다) · 구글 앱 신분증 · 준비한 것이 있는지를 있다 · 없다로 띄운다.
                                       줄은 해 나가는 차례다: 노션 로그인 → 준비 명령이 만드는 것 → 구글 범위 · 로그인 → 드라이브 자료. 그래서 「없다」를 위에서부터 채우면 된다.
                                       노션 쪽은 노션에, 드라이브 쪽은 구글에 로그인한 뒤에만 찾아본다(찾기 · 가져오기 도구를 직접 부른다).
    python run.py setup                노션 준비 — 「만들 것」을 내 노션에 만든다: 맨 위에 페이지 하나(부모 없이 — 내 개인 페이지), 그 안에 데이터베이스 · 페이지.
                                       같은 이름이 이미 있으면 만들지 않고 그대로 둔다(다시 쳐도 같은 결과 — 노션이 잠시 받지 않아 중간에 멈췄으면 다시 친다).
                                       맨 위 페이지는 만들거나 찾으면 이 PC의 내 홈 폴더(MEMORY — 랩 폴더 밖이라 두 랩이 함께 본다)에 기억해 두고 다음에는 그 페이지를
                                       가져와 쓴다 — 노션 찾기는 방금 만든 페이지를 곧바로 찾지 못한다(색인이 늦게 붙는다, 2026-12-11 실측). 기억이 없거나 기억한 페이지가
                                       노션에 없으면(지웠거나 다른 워크스페이스) 그렇게 알리고 찾기 도구로 이름이 같은 페이지를 찾는다. 휴지통에 든 페이지도 가져오기에는
                                       나오니(<page … deleted>, 2026-12-11 실측) 그것은 없는 것으로 본다 — 휴지통의 페이지에 이어 만들면 만든 것이 모두 휴지통에 든다.
                                       그 안의 것은 그 페이지를 가져와(fetch) 본다. 「없으면 만들 것」은 그 이름의 페이지를 찾기로 먼저 보고(만든 뒤에는 기억), 없을 때만
                                       그 페이지를 맨 위에 만든다(만들다 멈췄으면 다시 쳤을 때 그다음부터). 이름이 다른 내 노트는 찾지 못하니, 그때는 만든 연습용과 내 것 가운데
                                       쓸 것을 고른다.
    python run.py setup drive          드라이브 준비(DRIVE_SETUP이 있는 랩) — 그 폴더를 찾거나 만들고, 폴더 안에 없는 제목만 올린다(꼴은 아래 upload와 같다). 구글에 로그인한 뒤에 친다.
                                       setup과 가른 까닭: 「이 앱이 만든 파일만」 범위(drive.file)로는 이 앱이 올린 파일만 읽힌다. setup은 끝에 이 앱의 구글 허가를 통째로 거두므로
                                       (app/utils/practice.py), 그 앞에 올린 파일은 다시 로그인해도 읽히지 않을 수 있다. 그래서 에이전트가 쓸 로그인으로 올리고, 허가를 거둔 뒤
                                       다시 치면 못 읽게 된 것만 새로 올린다. 실습이 끝나면 그 폴더 하나만 지우면 된다.
    python run.py tools                에이전트가 받는 도구 목록 — 이름과 온 자리만 띄우고, 설명 전체는 output/tools.json에 쓴다(서버에 연결한다).
    python run.py setup notes          (「없으면 만들 것」에 「연습용」 이름이 있는 랩) 내 노트에 1회차에 만든 카드 세 장뿐일 때 — 연습용 노트를 다른 이름으로 하나 더 만든다.
                                       내 노트는 그대로 둔다.
    python run.py upload <파일> [제목]  내 파일을 드라이브 서버의 파일 만들기 도구(create_file)로 내 드라이브에 올린다 — .csv · .xlsx는 구글 시트로,
                                       .md · .txt는 구글 문서로 바뀐다(.md의 제목 · 목록 기호는 문서의 제목과 목록이 된다). 이 앱으로 올린 파일이라 「이 앱이 만든 파일만」 범위(drive.file)로도 읽힌다.
                                       제목을 쓰지 않으면 파일 이름을 제목으로 쓴다. 에이전트 설정의 드라이브 서버(UPLOAD_SERVER)를 쓰고, 허용 목록은 거치지 않는다
                                       (사람이 직접 부르는 도구 — call과 같다).

멈추는 때: 파일이 없거나 랩 폴더 밖이거나 올릴 수 없는 꼴, 설정에 노션 · 드라이브 서버가 없음, 로그인하지 않음, 서버에 닿지 못함, 서버가 오류로 답함,
연락처 · 준비 파일이 JSON이 아니거나 꼴이 틀림 — 무엇이 안 됐고 다음에 무엇을 하는지를 그 파일:줄과 함께 알린다.
"""
from base64 import b64encode
from datetime import date, timedelta
from pathlib import Path
import json
import re
import sys

from app.utils import lab_agent as A

UPLOAD_SERVER = 'gdrive'
DRIVE_MADE = 'output/setup/drive.json'      # 준비 명령이 만든 폴더 · 파일의 id(이름: id) — 드라이브의 폴더 찾기는 갓 만든 문서를 오래 빠뜨려서, 점검과 다시 치기는 이 id로 묻는다
SETUP = 'data/notion_setup.json'
DRIVE_SETUP = None
MORE_SETUP = MORE_CHECKS = LOGIN_CHECKS = None
FOLDER_MIME = 'application/vnd.google-apps.folder'
MEMORY = Path.home() / '.hyd-course' / 'notion_pages.json'     # 준비 명령이 쓰는 맨 위 페이지 {이름: {id, url}} — 머리 설명 setup
CONTACTS = None
RECORDED = set()
KINDS = {'.csv': ('text', 'text/csv', '구글 시트'), '.xlsx': ('base64', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', '구글 시트'),
         '.md': ('text', 'text/markdown', '구글 문서'), '.txt': ('text', 'text/plain', '구글 문서')}      # 드라이브가 .md의 「# 」 「## 」 「- 」를 문서의 제목과 목록으로 바꾼다
SHOWN = ('id', 'title', 'name', 'mimeType', 'parentId', 'webViewLink')      # 올린 결과에서 보이는 칸 — 주인 이메일 같은 칸은 화면에 찍지 않는다


def json_file(relative, what):
    p = A.ROOT / relative
    if not p.is_file():
        return None
    try:
        value = json.loads(p.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as exc:
        raise A.Stop(f'{relative}:{exc.lineno} — {what}이 JSON 꼴이 아닙니다: {exc.msg}')
    if not isinstance(value, dict):
        raise A.Stop(f'{relative} — {what}은 {{"이름": 값}} 꼴이어야 합니다.')
    return value


# ───────────── 확장 자리(lab_agent 머리 설명 「확장」) ─────────────
def recorded_tools():
    return set(RECORDED)


def instructions():
    """연락처 — 값이 있는 이름만 「## 연락처」로 지시 뒤에 붙인다. 파일이 없거나 값이 없으면 붙이지 않는다."""
    if not CONTACTS:
        return ''
    value = json_file(CONTACTS, '연락처 파일')
    if not value:
        return ''
    rows = [(k, v) for k, v in value.items() if not k.startswith('_')]
    bad = [k for k, v in rows if not isinstance(v, str)]
    if bad:
        raise A.Stop(f'{CONTACTS}의 {", ".join(bad)} — 주소는 글(「이름」: 「주소」)로 적습니다.')
    rows = [(k, v.strip()) for k, v in rows if v.strip()]
    if not rows:
        return ''
    return f'## 연락처 ({CONTACTS})\n' + '\n'.join(f'- {k}: {v}' for k, v in rows)


# ───────────── 걸음을 읽을 말로 — 터미널의 걸음 줄과 결과 화면의 「걸음 줄」 ─────────────
# 노션 · 구글 서버의 도구는 메일 · 페이지 · 파일을 번호(1a28b591085bc6a3)로 가리키고, 쓸 글을 JSON 안에 담아 보낸다. 그대로 늘어놓으면 지켜보는 사람이 무엇을 읽고 무엇을 썼는지
# 알 수 없다. 그래서 번호는 서버가 돌려준 결과에 든 그 이름으로 바꾸고, 묶음은 풀어 보인다. 이름을 못 찾은 번호는 그대로 둔다(지어내지 않는다). 넣은 값 그대로는 실행 기록에 있다.
SHOW = {}                    # 연결한 서버의 도구마다 show_call — start가 채운다(app/utils/lab_agent.py show_step)
UUID = re.compile(r'[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}')
CODE = re.compile(r'(?=\S*\d)[A-Za-z0-9_-]{15,}(?:@group\.calendar\.google\.com)?')
NAMED = ('title', 'subject', 'summary', 'displayName')                                      # 이름이 든 칸
CODED = ('id', 'threadId', 'messageId', 'documentId', 'spreadsheetId', 'url', 'email')     # 번호 · 주소가 든 칸
INNER = re.compile(r'(<(page|database)\b[^>]*>)\s*([^<]+?)\s*</\2>')                        # 노션 페이지 글 속의 아래 페이지 · 데이터베이스
TITLE_COLUMN = re.compile(r'"name":"([^"]+)","type":"title"')                              # 노션 데이터베이스에서 카드 이름이 든 칸
TITLE_MADE = re.compile(r'\\"([^"\\]+)\\" TITLE')                                             # 준비 파일(SETUP)이 만드는 데이터베이스에서 카드 이름이 든 칸 — CREATE TABLE (\"문제\" TITLE, …
SETTING = re.compile(r'[\d.]+|true|false|[A-Z]+(?:_[A-Z]+)*')                            # 개수 · 켜고 끔 · PLAIN_TEXT 같은 설정 값
MANY = 10                    # 넣은 값이 이보다 많으면 앞의 넷만 보인다(표에 그래프를 넣는 요청 같은 것)
_NAMES, _COLUMNS, _LEARNED = {}, set(), set()


def start(args, agent):
    SHOW.clear()
    SHOW.update(dict.fromkeys(reads(), show_call), run_skill_script=show_run)


def _marks():
    """연결한 서버의 도구마다 서버가 붙인 표시(annotations)."""
    from app.utils import mcp_client as M
    return {t['name']: t.get('annotations') or {} for name, server in M._SERVERS.items() for t in M.kept_tools(name, server)}


def reads():
    """연결한 서버의 도구마다 읽기만 하는지 — 서버의 표시(readOnlyHint) 그대로, 표시가 없으면 None."""
    return {name: marks.get('readOnlyHint') for name, marks in _marks().items()}


def code_of(text):
    """그 글이 무엇을 가리키는 번호 · 주소면 한 꼴로, 아니면 빈 글. 노션은 한 페이지를 줄표 든 번호 · 줄표 없는 번호 · 주소로 섞어 쓴다."""
    if not isinstance(text, str) or len(text) > 300 or ' ' in text:
        return ''
    found = UUID.search(text)
    return found[0].replace('-', '') if found else text if CODE.fullmatch(text) else ''


def _name(code, title):
    if code_of(code) and isinstance(title, str) and title.strip():
        _NAMES.setdefault(code_of(code), ' '.join(ESCAPED.sub(r'\1', title).split()))


def _learn(value):
    """도구가 돌려준 결과에서 번호와 이름의 짝을 모은다."""
    for x in value if isinstance(value, list) else value.values() if isinstance(value, dict) else ():
        _learn(x)
    if not isinstance(value, dict):
        return
    inside = value.get('properties') if isinstance(value.get('properties'), dict) else {}       # 노션이 새로 만든 페이지는 이름이 한 겹 안에 있다
    title = next((x[k] for x in (value, inside) for k in (*NAMED, *_COLUMNS) if isinstance(x.get(k), str) and x[k].strip()), '')
    mails, text = value.get('messages'), value.get('text')
    if not title and isinstance(mails, list) and mails and isinstance(mails[0], dict):      # 메일 묶음(thread)의 제목은 첫 메일에 있다
        title = mails[0].get('subject') or ''
    for k in CODED:
        _name(value.get(k), title)
    if isinstance(text, str):                                                              # 노션이 돌려준 페이지 · 데이터베이스 글
        _COLUMNS.update(TITLE_COLUMN.findall(text))
        for url in re.findall(r'<data-source url="([^"]+)"', text):
            _name(url, title)
        for tag, _, inner in INNER.findall(text):
            for url in re.findall(r'url="([^"]+)"', tag):
                _name(url, inner)


def _flat(value, key=''):
    """넣은 값 하나 → [(이름, 글)] — 묶음은 풀어 가장 안쪽 이름만 남긴다. 노션이 날짜 칸을 가르는 이름(date:기한:start)은 칸 이름으로."""
    if isinstance(value, dict):
        return [x for k, v in value.items() for x in _flat(v, k)]
    if isinstance(value, list) and any(isinstance(x, (dict, list)) for x in value):
        return [x for v in value for x in _flat(v, key)]
    date_part = re.fullmatch(r'date:(.+):(start|end|is_datetime)', key)
    if value is None or value == '' or value == [] or (date_part and date_part[2] == 'is_datetime'):
        return []
    key = date_part[1] + (' 끝' if date_part[2] == 'end' else '') if date_part else key
    said = lambda x: f'「{_NAMES[code_of(x)]}」' if code_of(x) in _NAMES else x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    return [(key, ', '.join(map(said, value)) if isinstance(value, list) else said(value))]


def in_words(record, trace):
    """도구에 넣은 값 → [[(이름, 글), …], …]. 첫 줄은 바로 넣은 값, 그 아래는 목록에 든 것 하나에 한 줄(만든 페이지 하나 · 고친 곳 하나). 값이 하나뿐이면 이름은 뺀다."""
    setup = A.ROOT / SETUP
    if not _LEARNED and setup.is_file():                                                    # 에이전트가 오답 노트를 열어 보지 않고 카드부터 넣어도 어느 칸이 이름인지 안다
        _COLUMNS.update(TITLE_MADE.findall(setup.read_text(encoding='utf-8')))
    for s in trace['steps']:
        for r in s.get('tool_runs', []):
            if id(r) not in _LEARNED:
                _LEARNED.add(id(r))
                _learn(r['result'])
    top, below = [], []
    for k, v in record['arguments'].items():
        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            for x in filter(None, v):
                (what, inside), *more = x.items()
                below.append(([(what, '')] if not more and isinstance(inside, dict) and what != 'properties' else []) + _flat(x))      # {"insertText": {…}} — 무엇을 하는 요청인지
        else:
            top += _flat(v, k)
    lines = [x if len(x) <= MANY else x[:4] + [('', f'외 {len(x) - 4}개')] for x in (top, *below) if x]
    return [[('', lines[0][0][1])]] if len(lines) == 1 and len(lines[0]) == 1 else lines


def made(trace):
    """이 실행에서 새로 만든 것 — [(어느 서버, 이름, 여는 주소)]. 결과 화면 맨 위에서 바로 열어 본다. 있던 것을 바꾸는 도구(서버의 표시 destructiveHint)는 빼고,
    서버가 주소를 돌려준 것만 싣는다. 이름은 돌려준 결과나 넣은 값(메일 제목)에서 온다."""
    out, adds = [], {name for name, marks in _marks().items() if marks.get('readOnlyHint') is False and marks.get('destructiveHint') is False}
    for s in trace['steps']:
        for r in s.get('tool_runs', []):
            if r['tool'] not in adds or r['status'] != 'ok' or not isinstance(r['result'], dict):
                continue
            in_words(r, trace)
            for x in r['result'].get('pages') or [r['result']]:
                url = x.get('viewUrl') or x.get('url') if isinstance(x, dict) else None
                name = _NAMES.get(code_of(x.get('id')) or '') or _NAMES.get(code_of(url)) or r['arguments'].get('subject') if url else None
                if name:
                    url = re.sub(r'(?<=[?&])(?:authuser|ouid)=[^#&]*&?', '', url)              # 가려 둔 내 계정이 든 칸은 뺀다
                    out.append((r.get('origin', ''), name, re.sub(r'[?&](?=#|$)', '', url)))
    return list(dict.fromkeys(out))


def show_call(record):
    """서버 도구의 걸음 두 줄 — 무엇을 가지고 불렀는지(번호는 이름으로), 그 아래 읽었는지 썼는지, 오류를 돌려받았으면 그 글. 뜻 모를 수 · 설정 값과 돌려받은 자세한 칸은 결과 화면과 실행 기록에서 본다."""
    run, value = A.RUNNING, record['result']
    said = ' / '.join(x for line in in_words(record, run) if (x := ' · '.join(text or name for name, text in line if not SETTING.fullmatch(text))))
    if isinstance(value, dict) and value.get('error'):      # 도구는 돌았지만 서버가 오류를 돌려줬다 — 에이전트가 읽고 고쳐 다시 부르곤 한다
        got = f'오류를 돌려받음 — {A.short(value["error"], 90)}'
    elif reads().get(record['tool']) is False:
        got = '썼습니다'
    else:                     # 여럿을 찾은 결과면 몇 개인지 — 하나를 연 결과(제 번호가 있다)에 딸린 목록은 세지 않는다
        rows = next((v for v in value.values() if isinstance(v, list)), None) if isinstance(value, dict) and not any(code_of(value.get(k)) for k in CODED) else None
        got = '받았습니다' if rows is None else f'{len(rows)}개를 받았습니다'
    A.say(f'  걸음 {run["steps"][-1]["step"]} · {record["tool"]}' + (f' — {A.short(said, 90)}' if said else ''))
    A.say('      → ' + ('영상 속 도구 결과 · ' if record.get('replayed') else '') + got)


def show_run(record):
    """스킬의 프로그램을 돌린 걸음 두 줄 — 넘긴 시트의 번호는 이름으로. 돌려받은 것(끝 코드와 찍은 글)은 다른 랩과 같은 꼴로."""
    said = ' · '.join(text for line in in_words(record, A.RUNNING) for _, text in line)
    A.say(f'  걸음 {A.RUNNING["steps"][-1]["step"]} · {record["tool"]}' + (f' — {A.short(said, 90)}' if said else ''))
    A.say('      → ' + ('영상 속 도구 결과 · ' if record.get('replayed') else '') + A.brief(record['result']))


# ───────────── 연결 점검 ─────────────
def line(found, what, note=''):
    A.say(f'  {"있다" if found else "없다"}  {what}' + (f' — {note}' if note else ''))


def command_check(args):
    if args.targets:
        raise A.Stop('check에는 다른 값을 주지 않습니다 — python run.py check')
    from app.utils import mcp_client as M
    A.say('연결 점검 — 있다 · 없다만 봅니다(고치지 않습니다). 「없다」는 위에서부터 차례로 채웁니다.')
    ok = sys.version_info >= (3, 13)
    line(ok, f'파이썬 3.13 이상(지금 {sys.version_info.major}.{sys.version_info.minor})', '' if ok else '파이썬을 새 판으로 설치합니다')
    services = list(dict.fromkeys(spec['auth'] for spec in M.configured().values() if spec.get('auth')))
    try:
        from app.utils import oauth
    except ModuleNotFoundError:
        raise A.Stop('로그인 코드 app/utils/oauth.py가 없습니다 — 받은 ZIP의 파일을 지우지 않습니다.')
    env = A.settings_env()
    titles = ' · '.join((oauth.SERVICES.get(s) or {}).get('title', s) for s in services)
    line(bool(env['LLM_API_KEY']), 'LLM 키(.env의 LLM_API_KEY — 값은 찍지 않습니다)',
         '' if env['LLM_API_KEY'] else '키가 없으면 LLM이 도는 단계는 따로 받는 완성본 폴더에서 봅니다. '
         + (f'{titles} 로그인과 ' if titles else '') + '도구 직접 부르기는 이 폴더에서 합니다')
    if 'notion' in services:                         # 준비 명령이 노션 로그인을 먼저 쓰고, 끝에 구글 허가를 거두니 구글 로그인은 그 뒤다
        check_notion(check_login('notion'))
    else:
        line(False, '에이전트 설정의 노션 서버', f'{A.FILES["settings"]}의 mcp_servers에 auth가 notion인 서버가 없습니다')
    if MORE_CHECKS:
        MORE_CHECKS()
    logged = {service: check_login(service) for service in services if service != 'notion'}
    if LOGIN_CHECKS and logged.get('google'):
        LOGIN_CHECKS()
    if DRIVE_SETUP:
        check_drive(logged.get('google'))
    return 0


def check_login(service):
    """그 서비스의 앱 신분증 · 고른 범위 · 로그인 줄 → 로그인해서 쓸 수 있는가."""
    from app.utils import oauth
    conf = oauth.SERVICES.get(service)
    if conf is None:
        line(False, f'{service} 로그인', f'{A.FILES["settings"]}의 auth 「{service}」는 로그인할 수 있는 서비스가 아닙니다')
        return False
    if conf.get('client_file'):
        try:
            oauth._client_file(conf)
            line(True, f'{conf["title"]} 앱 신분증({conf["client_file"]})')
        except oauth.LoginError as exc:
            line(False, f'{conf["title"]} 앱 신분증({conf["client_file"]})', exc.message)
    if conf.get('scopes_file'):
        try:
            chosen = oauth._scopes_of(conf)
            line(True, f'{conf["title"]} 로그인 범위({conf["scopes_file"]})', ' · '.join(oauth._short_scope(x) for x in chosen))
        except oauth.LoginError:
            line(False, f'{conf["title"]} 로그인 범위({conf["scopes_file"]})', f'아직 고르지 않았습니다 — {conf["title"]}에 로그인하기 전에 고릅니다')
    try:
        record = oauth._load(service, 'token')
        changed = oauth._scope_change(conf, record) if record else None
    except oauth.LoginError as exc:
        record, changed = None, exc.message
    if record and not changed and (lacking := oauth.lacking(service)):
        changed = f'동의 화면에서 고르지 않은 줄이 있습니다({" · ".join(lacking)}) — python run.py login {service}로 다시 로그인하고 줄을 모두 고릅니다'
    logged = bool(record) and not changed
    line(logged, f'{conf["title"]} 로그인', changed or ('' if record else f'python run.py login {service}'))
    return logged


def check_notion(logged):
    from app.utils import mcp_client as M
    spec = setup_spec()
    if not logged:
        A.say('  —   노션 준비물 — 노션에 로그인한 뒤 python run.py check로 다시 봅니다')
        return
    server = notion_server()
    try:
        server.connect()
        for title in spec['찾을 것']:
            hit = find_top(server, title, kinds=('page', 'database'))
            line(bool(hit), f'노션 「{title}」', '' if hit else '내가 앞 회차에 만든 것이라 이름이 같은지 봅니다. 방금 만들었으면 노션 찾기에 '
                                                                 '걸리기까지 몇 분 걸리니 잠시 뒤 다시 칩니다')
        for item in spec['없으면 만들 것']:
            hit = top_page(server, item['페이지'], remember=False)
            line(bool(hit) and not half_made(item['페이지'], hit), f'노션 「{item["페이지"]}」',
                  '' if hit and not half_made(item['페이지'], hit) else '만들다 멈췄습니다 — python run.py setup을 다시 칩니다' if hit
                  else 'python run.py setup이 만들어 줍니다')
        make = spec['만들 것']
        parent = top_page(server, make['페이지'], remember=False)
        line(bool(parent), f'노션 「{make["페이지"]}」 페이지', '' if parent else 'python run.py setup으로 만듭니다')
        inside = children(server, parent['id']) if parent else set()
        for kind, item in wanted_children(make):
            found = (kind, item['제목']) in inside
            line(found, f'노션 「{make["페이지"]}」 안의 「{item["제목"]}」', '' if found else 'python run.py setup으로 만듭니다')
    except (M.McpError, A.Stop) as exc:
        A.say(f'  —   노션 준비물 — 노션 서버에 닿지 못했습니다({getattr(exc, "message", exc)}). 잠시 뒤 다시 봅니다')
    finally:
        server.close()


def check_drive(logged):
    from app.utils import mcp_client as M
    want = drive_spec()
    if not logged:
        A.say('  —   드라이브 자료 — 구글에 로그인한 뒤 python run.py check로 다시 봅니다')
        return
    server = drive_server()
    try:
        server.connect()
        folder = drive_folder(server, want['폴더'])
        if not folder:                               # 아직 올리지 않았다 — 파일마다 「없다」를 늘어놓지 않는다
            line(False, f'내 드라이브의 「{want["폴더"]}」 폴더와 자료 {len(want["파일들"])}개', 'python run.py setup drive로 올립니다')
            return
        line(True, f'내 드라이브의 「{want["폴더"]}」 폴더')
        inside = drive_titles(server, folder['id'], [x['제목'] for x in want['파일들']])
        for item in want['파일들']:
            line(item['제목'] in inside, f'「{want["폴더"]}」 안의 「{item["제목"]}」', '' if item['제목'] in inside else 'python run.py setup drive로 올립니다')
    except (M.McpError, A.Stop) as exc:
        A.say(f'  —   드라이브 자료 — 드라이브 서버에 닿지 못했습니다({google_reason(getattr(exc, "message", exc))}). 잠시 뒤 다시 봅니다')
    finally:
        server.close()


# ───────────── 노션 준비 ─────────────
def setup_spec():
    """노션 준비 파일 — 꼴이 틀리면 그 자리를 대며 멈춘다."""
    value = json_file(SETUP, '노션 준비 파일')
    if value is None:
        raise A.Stop(f'{SETUP}이 없습니다 — 받은 ZIP의 파일을 지우지 않습니다.')
    make = value.get('만들 것')
    ok = (isinstance(value.get('찾을 것', []), list) and all(isinstance(x, str) for x in value.get('찾을 것', []))
          and isinstance(make, dict) and isinstance(make.get('페이지'), str) and make['페이지'].strip())
    for key, need in (('데이터베이스', ('제목', '칸')), ('페이지들', ('제목', '본문'))):
        items = make.get(key, []) if isinstance(make, dict) else None
        ok = ok and isinstance(items, list) and all(isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() for k in need) for x in items)
    spare = value.get('없으면 만들 것', [])
    cards_ok = lambda x: isinstance(x.get('카드', []), list) and all(isinstance(c, dict) and isinstance(c.get('칸'), dict) and c['칸'] for c in x.get('카드', []))
    ok = ok and all(cards_ok(x) for x in make.get('데이터베이스', [])) and isinstance(spare, list) and all(
        isinstance(x, dict) and isinstance(x.get('페이지'), str) and x['페이지'].strip() and isinstance(x.get('데이터베이스'), dict)
        and all(isinstance(x['데이터베이스'].get(k), str) and x['데이터베이스'][k].strip() for k in ('제목', '칸')) and cards_ok(x) for x in spare)
    if not ok:
        raise A.Stop(f'{SETUP} — 꼴이 맞지 않습니다: {{"찾을 것": [이름, …], "만들 것": {{"페이지": 이름, "데이터베이스": [{{"제목", "칸"}}], "페이지들": [{{"제목", "본문"}}]}}, '
                     '"없으면 만들 것": [{"페이지": 이름, "데이터베이스": {"제목", "칸"}, "카드": [{"칸", "본문"}]}]} '
                     '(꼴은 app/utils/personal.py 맨 위 설명).')
    return {'찾을 것': value.get('찾을 것', []), '만들 것': make, '없으면 만들 것': spare}


def wanted_children(make):
    return [('database', x) for x in make.get('데이터베이스', [])] + [('page', x) for x in make.get('페이지들', [])]


def notion_server():
    from app.utils import mcp_client as M
    servers = M.configured()
    name = next((n for n, s in servers.items() if s.get('auth') == 'notion'), None)
    if name is None:
        raise A.Stop(f'{A.FILES["settings"]}에 노션 서버(auth가 notion인 서버)가 없습니다.')
    return M.Server(name, servers[name])


def _call(server, tool, values):
    """서버의 도구 하나를 부른다 — 서버가 오류로 답하면 그 까닭으로 멈춘다(중간에 멈춰도 다시 치면 이어서 한다)."""
    from app.utils import mcp_client as M
    try:
        result = server.call(tool, values)
    except M.McpError as exc:
        raise A.Stop(f'노션이 {tool}{A.josa(tool, "을를")} 받지 않았습니다 — {exc}. 잠시 뒤 python run.py setup을 다시 칩니다(이미 만든 것은 그대로 두고 이어서 만듭니다).')
    if isinstance(result, dict) and 'error' in result:
        raise A.Stop(f'노션이 {tool}에 오류로 답했습니다 — {result["error"]}')
    return result


def _memory():
    try:
        value = json.loads(MEMORY.read_text(encoding='utf-8')) if MEMORY.is_file() else {}
    except ValueError:
        raise A.Stop(f'{MEMORY.name}(내 홈 폴더의 .hyd-course)을 읽지 못했습니다 — 그 파일을 지우고 python run.py setup을 다시 칩니다.')
    return value if isinstance(value, dict) else {}


def _remember(title, page):
    _keep(title, {k: page[k] for k in ('id', 'url', '만드는 중') if page.get(k)})


def _keep(key, item):
    """기억 파일의 한 칸을 바꾼다 — item이 None이면 지운다."""
    value = {k: v for k, v in (_memory() | {key: item}).items() if v is not None}
    MEMORY.parent.mkdir(parents=True, exist_ok=True)
    MEMORY.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')


def top_page(server, title, remember=True):
    """맨 위 페이지 {id, url} 또는 None — 기억해 둔 페이지를 먼저 가져오고, 없거나 노션에 없으면 찾기로 찾는다(머리 설명 setup). 찾으면 기억해 둔다."""
    from app.utils import mcp_client as M
    kept = _memory().get(title)
    if kept and kept.get('id'):
        try:
            got = server.call('notion-fetch', {'id': kept['id']})
        except M.McpError as exc:
            raise A.Stop(f'노션이 기억해 둔 「{title}」 페이지를 가져오는 요청을 받지 않았습니다 — {exc}. 잠시 뒤 다시 칩니다.')
        trashed = isinstance(got, dict) and bool(TRASHED.search(str(got.get('text', ''))[:600]))
        if isinstance(got, dict) and 'error' not in got and str(got.get('title', '')).strip() == title and not trashed:
            return {'id': kept['id'], 'url': got.get('url') or kept.get('url')}
        A.say(f'  기억해 둔 「{title}」 페이지가 ' + ('노션 휴지통에 있습니다(되살리려면 노션 휴지통에서 복원합니다)' if trashed else '지금 로그인한 노션에 없습니다(지웠거나 다른 워크스페이스)')
              + (' — 찾기로 다시 찾고, 없으면 새로 만듭니다.' if remember else ' — 찾기로 다시 찾아봅니다.'))
    found = find_top(server, title)
    if not found:
        return None
    if len(found) > 1:
        A.say(f'  같은 이름의 「{title}」 페이지가 {len(found)}개입니다 — 맨 앞의 것을 씁니다(나머지는 노션에서 지워도 됩니다).')
    if remember:
        _remember(title, found[0])
    return found[0]


def find_top(server, title, kinds=('page',)):
    """찾기 도구로 이름이 꼭 같은 페이지 · 데이터베이스 → [찾은 것]."""
    got = _call(server, 'notion-search', {'query': title})
    rows = got.get('results', []) if isinstance(got, dict) else []
    return [r for r in rows if isinstance(r, dict) and str(r.get('title', '')).strip() == title and r.get('type') in kinds]


ESCAPED = re.compile(r'\\(.)')
TRASHED = re.compile(r'<(?:page|database)\b[^>]*\sdeleted\b[^>]*>')      # 휴지통에 든 것을 가져오면 첫 태그에 deleted가 붙는다(2026-12-11 실측)
CHILD = re.compile(r'<(page|database)\b[^>]*>\s*(.*?)\s*</\1>', re.S)


def children(server, page_id):
    """그 페이지를 가져와(fetch) 본문 안의 페이지 · 데이터베이스 → {(종류, 이름)}. 노션은 본문 안의 아래 페이지를 <page …>이름</page>,
    데이터베이스를 <database …>이름</database>로 보이고, 이름 속 마크다운 기호는 \\로 이스케이프한다(~ → \\~ — 2026-12-11 실측)."""
    got = _call(server, 'notion-fetch', {'id': page_id})
    text = got.get('text', '') if isinstance(got, dict) else str(got)
    body = text.split('<content>', 1)[1].split('</content>', 1)[0] if '<content>' in text else ''
    return {(kind, ESCAPED.sub(r'\1', name.strip())) for kind, name in CHILD.findall(body)}       # 이름은 노션 마크다운으로 이스케이프돼 온다(~ → \~, 2026-12-11 실측)


def command_setup(args):
    spares = [x for x in setup_spec()['없으면 만들 것'] if x.get('연습용')]
    ways = {'notes': bool(spares) and '연습용 노트를 하나 더 받으려면 python run.py setup notes', 'again': bool(MORE_SETUP) and '넣은 연습 자료를 지웠으면 python run.py setup again',
            'drive': bool(DRIVE_SETUP) and '드라이브에 자료를 올리려면 python run.py setup drive'}
    if args.targets and (len(args.targets) > 1 or not ways.get(args.targets[0])):
        raise A.Stop('setup에는 다른 값을 주지 않습니다 — python run.py setup' + ''.join(f' ({x})' for x in ways.values() if x))
    way = args.targets[0] if args.targets else ''
    if way == 'notes':
        prepare_spares(spares)
        return 0
    if way == 'drive':
        prepare_drive()
        return 0
    prepare_notion()
    if MORE_SETUP:
        MORE_SETUP(again=way == 'again')
    if DRIVE_SETUP and not drive_made():
        A.say('드라이브에 둘 자료는 아직 올리지 않았습니다 — 구글에 로그인한 뒤 python run.py setup drive로 올립니다.')
    return 0


def connected_notion():
    from app.utils import mcp_client as M
    server = notion_server()
    try:
        server.connect()
    except M.McpError as exc:
        raise A.Stop(f'노션 서버에 연결하지 못했습니다 — {exc}')
    return server


def prepare_spares(items):
    """python run.py setup notes — 「없으면 만들 것」을 「연습용」 이름으로 하나 더 만든다. 같은 이름이 이미 있으면 그대로 둔다."""
    server = connected_notion()
    try:
        for item in items:
            A.say(f'연습용 노트 — 「{item["연습용"]}」{A.josa(item["연습용"], "을를")} 내 노션 맨 위에 만듭니다. 「{item["페이지"]}」{A.josa(item["페이지"], "은는")} 그대로 둡니다.')
            make_if_missing(server, item | {'페이지': item['연습용']}, spare=True)
    finally:
        server.close()


def prepare_notion():
    spec = setup_spec()
    make = spec['만들 것']
    server = connected_notion()
    try:
        A.say(f'노션 준비 — 내 노션 맨 위의 「{make["페이지"]}」 페이지와 그 안의 것을 봅니다({SETUP}).')
        parent = top_page(server, make['페이지'])
        if parent:
            A.say(f'  그대로  「{make["페이지"]}」 페이지 — 이미 있습니다')
        else:
            made = _call(server, 'notion-create-pages', {'pages': [{'properties': {'title': make['페이지']}, 'content': make.get('설명', '')}]})
            parent = (made.get('pages') or [{}])[0] if isinstance(made, dict) else {}
            if not parent.get('id'):
                raise A.Stop(f'노션이 「{make["페이지"]}」 페이지를 만들었다는 답에 id가 없습니다 — 노션에서 그 페이지가 생겼는지 보고 python run.py setup을 다시 칩니다.')
            _remember(make['페이지'], parent)
            A.say(f'  만듦    「{make["페이지"]}」 페이지 — 내 노션 맨 위(내 개인 페이지)')
        inside = children(server, parent['id'])
        for kind, item in wanted_children(make):
            if (kind, item['제목']) in inside and not _memory().get(_filling(parent['id'], item['제목'])):
                day = _memory().get(_dated(parent['id'], item['제목']))
                A.say(f'  그대로  「{item["제목"]}」 — ' + ('이미 있습니다' if day in (None, date.today().isoformat()) else
                      f'{day}에 만든 것이라 날짜가 그날에 맞춰져 있습니다. 오늘에 맞추려면 노션에서 「{item["제목"]}」{A.josa(item["제목"], "을를")} 지우고 python run.py setup을 다시 칩니다'))
                continue
            if kind == 'database':
                make_database(server, parent['id'], item, item.get('카드', []))
            else:
                _call(server, 'notion-create-pages', {'parent': {'page_id': parent['id']},
                                                       'pages': [{'properties': {'title': item['제목']}, 'content': item['본문']}]})
            A.say(f'  만듦    「{item["제목"]}」 {"데이터베이스" if kind == "database" else "페이지"} — 「{make["페이지"]}」 안')
        for item in spec['없으면 만들 것']:
            make_if_missing(server, item)
        A.say(f'노션 준비를 마쳤습니다 — 노션 왼쪽 「개인 페이지」의 「{make["페이지"]}」{A.josa(make["페이지"], "을를")} 엽니다' + (f': {parent["url"]}' if parent.get('url') else '.'))
    finally:
        server.close()


DATA_SOURCE = re.compile(r'collection://([0-9a-fA-F-]{32,36})')      # 데이터베이스를 만든 답에 든 그 데이터 소스의 주소(2026-12-11 실측)


def _filling(page_id, title):
    """카드를 넣다 멈춘 데이터베이스를 기억해 두는 칸 이름."""
    return f'{page_id} 안의 {title}'


def _dated(page_id, title):
    """카드의 날짜를 센 날(준비 명령이 그 데이터베이스를 만든 날)을 기억해 두는 칸 이름 — 다른 날 다시 치면 옛 날짜라고 알린다."""
    return f'{page_id} 안의 {title} 만든 날'


def day_words(value):
    """칸 값의 날짜 자리({오늘} · {금요일} · {다음 주 월요일})를 준비 명령을 친 날에서 센 날짜로 바꾼다. {금요일}은 오늘이 금요일이면 오늘, 주말이면 다음 금요일."""
    today = date.today()
    days = {'{오늘}': today, '{금요일}': today + timedelta(days=(4 - today.weekday()) % 7), '{다음 주 월요일}': today + timedelta(days=7 - today.weekday())}
    if isinstance(value, str):
        for word, day in days.items():
            value = value.replace(word, day.isoformat())
    return value


def make_database(server, page_id, db, cards):
    """페이지 안에 데이터베이스 하나와 카드들을 만든다. 데이터베이스만 만들고 멈췄으면 그 자리를 기억해 두고, 다시 부르면 카드부터 넣는다(빈 데이터베이스로 남지 않게)."""
    key = _filling(page_id, db['제목'])
    source = _memory().get(key)
    if not source:
        answer = _call(server, 'notion-create-database', {'parent': {'page_id': page_id}, 'title': db['제목'], 'schema': db['칸']})
        order_columns(server, answer, db)
        if not cards:
            return
        found = DATA_SOURCE.search(answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False))
        if not found:
            raise A.Stop(f'노션이 「{db["제목"]}」 데이터베이스를 만들었다는 답에서 카드 넣을 자리를 찾지 못했습니다 — 노션에서 「{db["제목"]}」을 지우고 python run.py setup을 다시 칩니다.')
        source = found.group(1)
        _keep(key, source)
    _call(server, 'notion-create-pages', {'parent': {'data_source_id': source},
                                           'pages': [{'properties': {k: day_words(v) for k, v in c['칸'].items()}, 'content': c.get('본문', '')} for c in cards]})
    _keep(key, None)
    if any(day_words(v) != v for c in cards for v in c['칸'].values()):
        _keep(_dated(page_id, db['제목']), date.today().isoformat())


def order_columns(server, answer, db):
    """갓 만든 표의 칸을 준비 파일에 적은 차례로 — 그냥 두면 노션이 이름의 가나다 차례로 늘어놓아, 오답 노트는 「바른 답」 · 「해설」이 맨 오른쪽 화면 밖으로 밀린다(2026-12-24 실측).
    만든 답에는 보기의 주소가 없어 표를 한 번 가져와 찾는다. 보기 좋으라고 맞추는 것이라, 노션이 받지 않으면 알리고 이어 간다."""
    words = lambda value: value if isinstance(value, str) else '\n'.join(str(v) for v in value.values()) if isinstance(value, dict) else ''
    want = re.findall(r'"([^"]+)"', db['칸'])
    try:
        made = re.search(r'<database url="([^"]+)"', words(answer))
        shown = words(_call(server, 'notion-fetch', {'id': made.group(1)})) if made else ''
        view, now = re.search(r'view://[0-9a-f-]{32,36}', shown), re.search(r'"displayProperties":\s*(\[[^\]]*\])', shown)
        if view and not (now and json.loads(now.group(1)) == want):
            _call(server, 'notion-update-view', {'view_id': view.group(0), 'configure': 'SHOW ' + ', '.join(f'"{x}"' for x in want)})
    except A.Stop:
        A.say(f'          「{db["제목"]}」의 칸 차례는 맞추지 못했습니다 — 노션이 이름 차례로 보여 줍니다. 쓰는 데는 지장이 없습니다')


def half_made(title, page):
    """준비 명령이 그 페이지를 만들다 멈췄는가 — 다 만들었거나 내가 만든 페이지면 False."""
    kept = _memory().get(title)
    return bool(page and isinstance(kept, dict) and kept.get('id') == page['id'] and kept.get('만드는 중'))


def make_if_missing(server, item, spare=False):
    """그 이름의 페이지가 내 노션에 없을 때만 페이지 하나 · 그 안의 데이터베이스 하나 · 카드들을 만든다(머리 설명 setup 「없으면 만들 것」). 있으면 손대지 않는다.
    만들다 멈추면 다시 쳤을 때 그다음부터 만든다(빈 페이지를 「이미 있습니다」로 지나치지 않게)."""
    title, db, cards = item['페이지'], item['데이터베이스'], item.get('카드', [])
    page = top_page(server, title)
    if page and not half_made(title, page):
        A.say(f'  그대로  「{title}」 — 이미 있습니다(' + ('다시 만들지 않습니다)' if spare else '내 노트라 한 글자도 바꾸지 않습니다)'))
        if item.get('연습용') and not spare:
            A.say('          1회차에 만든 카드 세 장뿐이면 python run.py setup notes로 연습용 노트를 하나 더 받습니다')
        return
    if not page:
        made = _call(server, 'notion-create-pages', {'pages': [{'properties': {'title': title}, 'content': item.get('설명', '')}]})
        page = (made.get('pages') or [{}])[0] if isinstance(made, dict) else {}
        if not page.get('id'):
            raise A.Stop(f'노션이 「{title}」 페이지를 만들었다는 답에 id가 없습니다 — 노션에서 그 페이지가 생겼는지 보고 python run.py setup을 다시 칩니다.')
        _remember(title, page | {'만드는 중': True})
    make_database(server, page['id'], db, cards)
    _remember(title, page)
    A.say(f'  만듦    「{title}」 — ' + ('연습용으로' if spare else '내 노션에 없어서') + f' 만들었습니다(「{db["제목"]}」 카드 {len(cards)}장)')


# ───────────── 드라이브 준비 · 올리기 ─────────────
API_OFF = re.compile(r'(?:has not been used in project|it is disabled|SERVICE_DISABLED)')
API_PAGE = re.compile(r'https://console\.\S+?(?=[\s"\'}]|\.?\s|\.?$)')


def google_reason(text):
    """구글이 받지 않은 까닭 — 앱을 만든 쪽이 그 기능(API)을 켜지 않았으면 영어 글 대신 무엇을 어디서 켜는지로 바꿔 알린다."""
    text = str(text)
    if not API_OFF.search(text):
        return text
    page = API_PAGE.search(text)
    return ('이 앱을 만든 구글 클라우드 프로젝트에 이 서비스의 기능(API)이 꺼져 있습니다' + (f' — {page.group(0)} 에서 「사용」을 누르고 몇 분 뒤 다시 합니다' if page else '')
            + '. 수업에서 받은 랩이면 강사에게 이 글을 보입니다')


def drive_spec():
    """드라이브 준비 파일 — 꼴이 틀리거나 올릴 파일이 없으면 그 자리를 대며 멈춘다."""
    value = json_file(DRIVE_SETUP, '드라이브 준비 파일')
    if value is None:
        raise A.Stop(f'{DRIVE_SETUP}이 없습니다 — 받은 ZIP의 파일을 지우지 않습니다.')
    items = value.get('파일들')
    if not (isinstance(value.get('폴더'), str) and value['폴더'].strip() and isinstance(items, list) and items
            and all(isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() for k in ('파일', '제목')) for x in items)):
        raise A.Stop(f'{DRIVE_SETUP} — 꼴이 맞지 않습니다: {{"폴더": 이름, "파일들": [{{"파일", "제목"}}, …]}} (꼴은 app/utils/personal.py 맨 위 설명).')
    for x in items:
        upload_values(x['파일'], x['제목'])
    return value


def drive_server():
    from app.utils import mcp_client as M
    servers = M.configured()
    if UPLOAD_SERVER not in servers:
        raise A.Stop(f'{A.FILES["settings"]}에 드라이브 서버 「{UPLOAD_SERVER}」가 없습니다 — 올리기는 그 서버의 파일 만들기 도구를 부릅니다.')
    return M.Server(UPLOAD_SERVER, servers[UPLOAD_SERVER])


def drive_call(server, tool, values, doing):
    from app.utils import mcp_client as M
    try:
        result = server.call(tool, values)
    except M.McpError as exc:
        raise A.Stop(f'{doing} — {google_reason(exc)}')
    if isinstance(result, dict) and 'error' in result:
        raise A.Stop(f'{doing} — {google_reason(result["error"])}')
    return result if isinstance(result, dict) else {}


def drive_files(server, query):
    got = drive_call(server, 'search_files', {'query': query, 'pageSize': 50, 'excludeContentSnippets': True}, '드라이브에서 찾지 못했습니다')
    return [f for f in got.get('files') or [] if isinstance(f, dict) and f.get('id')]


def drive_made():
    """준비 명령이 만들며 적어 둔 {이름: id} — 없으면 빈 것(다른 폴더에 새로 푼 랩은 검색으로 찾는다)."""
    p = A.ROOT / DRIVE_MADE
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}


def keep_made(title, made):
    if made.get('id'):
        p = A.ROOT / DRIVE_MADE
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(drive_made() | {title: made['id']}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def drive_alive(server, title):
    """적어 둔 id로 바로 물은 그 파일 — 적어 둔 것이 없거나, 지웠거나, 휴지통에 있으면 None."""
    from app.utils import mcp_client as M
    file_id = drive_made().get(title)
    if not file_id:
        return None
    try:
        got = server.call('get_file_metadata', {'fileId': file_id})
    except M.McpError as exc:
        raise A.Stop(f'드라이브에서 「{title}」을 보지 못했습니다 — {google_reason(exc)}')
    if isinstance(got, dict) and 'error' in got:
        if 'not found' in str(got['error']).lower():
            return None
        raise A.Stop(f'드라이브에서 「{title}」을 보지 못했습니다 — {google_reason(got["error"])}')
    return got if isinstance(got, dict) and str(got.get('title', '')).strip() == title and not got.get('trashed') else None


def drive_folder(server, title):
    """내 드라이브에서 이름이 꼭 같은, 이 앱이 만든 폴더(없으면 None)."""
    quoted = title.replace("'", "\\'")
    found = [f for f in drive_files(server, f"title = '{quoted}' and mimeType = '{FOLDER_MIME}'") if str(f.get('title', '')).strip() == title]
    if len(found) > 1:
        A.say(f'  같은 이름의 「{title}」 폴더가 {len(found)}개입니다 — 맨 앞의 것을 씁니다(나머지는 드라이브에서 지워도 됩니다).')
    return found[0] if found else drive_alive(server, title)


def drive_titles(server, folder_id, wanted):
    """그 폴더 안에 있는 wanted의 이름들. 폴더로 한 번에 찾고, 안 잡힌 것은 적어 둔 id로, 그래도 없으면 이름으로 하나씩 다시 찾는다 —
    드라이브의 폴더 찾기(parentId)는 갓 만든 문서 몇을 30분이 지나도 빠뜨렸고, 이름과 id로는 나왔다(2026-12-19 실측)."""
    inside = {str(f.get('title', '')).strip() for f in drive_files(server, f"parentId = '{folder_id}'")}
    for title in wanted:
        if title in inside:
            continue
        kept, quoted = drive_alive(server, title), title.replace("'", "\\'")
        found = [kept] if kept else drive_files(server, f"title = '{quoted}'")
        if any(str(f.get('title', '')).strip() == title and f.get('parentId') == folder_id for f in found):
            inside.add(title)
    return inside


def prepare_drive():
    from app.utils import mcp_client as M
    want = drive_spec()
    name, server = want['폴더'], drive_server()
    try:
        server.connect()
    except M.McpError as exc:
        raise A.Stop(f'{UPLOAD_SERVER} 서버에 연결하지 못했습니다 — {google_reason(exc)}')
    try:
        A.say(f'드라이브 준비 — 내 드라이브의 「{name}」 폴더와 그 안의 것을 봅니다({DRIVE_SETUP}).')
        folder = drive_folder(server, name)
        if folder:
            A.say(f'  그대로  「{name}」 폴더 — 이미 있습니다')
        else:
            folder = drive_call(server, 'create_file', {'title': name, 'contentMimeType': FOLDER_MIME}, f'「{name}」 폴더를 만들지 못했습니다')
            if not folder.get('id'):
                raise A.Stop(f'드라이브가 「{name}」 폴더를 만들었다는 답에 id가 없습니다 — 드라이브에서 그 폴더가 생겼는지 보고 python run.py setup drive를 다시 칩니다.')
            keep_made(name, folder)
            A.say(f'  만듦    「{name}」 폴더 — 내 드라이브 맨 위')
        inside = drive_titles(server, folder['id'], [x['제목'] for x in want['파일들']])
        for item in want['파일들']:
            title = item['제목']
            if title in inside:
                A.say(f'  그대로  「{title}」 — 이미 있습니다')
                continue
            values, becomes, _ = upload_values(item['파일'], title)
            made = drive_call(server, 'create_file', values | {'parentId': folder['id']}, f'「{title}」을 올리지 못했습니다(python run.py setup drive를 다시 치면 남은 것만 이어서 올립니다)')
            keep_made(title, made)
            A.say(f'  올림    「{title}」 — {becomes}')
        A.say(f'드라이브 준비를 마쳤습니다 — 내 드라이브의 「{name}」 폴더를 엽니다: https://drive.google.com/drive/folders/{folder["id"]}')
    finally:
        server.close()


def words_in(p):
    """글 파일 → 글. 한국어 엑셀이 「CSV(쉼표로 분리)」로 저장한 파일은 UTF-8이 아니라 윈도우 한글(cp949)이라 그 꼴로도 읽는다."""
    for code in ('utf-8-sig', 'cp949'):
        try:
            return p.read_text(encoding=code)
        except UnicodeDecodeError:
            continue
    raise A.Stop(f'{A.rel(p)}: 글자를 읽지 못했습니다 — 엑셀이면 .xlsx로, 글이면 메모장에서 인코딩을 UTF-8로 골라 다시 저장한 뒤 올립니다.')


def upload_values(relative, title):
    """랩 폴더 안의 파일 하나 → (드라이브 파일 만들기 도구에 넣을 값, 무엇으로 바뀌나, 화면에 보일 값). 올릴 수 없으면 그 까닭으로 멈춘다."""
    p = (A.ROOT / relative).resolve()
    if not p.is_relative_to(A.ROOT.resolve()):
        raise A.Stop(f'{relative}: 랩 폴더 안의 파일만 올립니다.')
    if not p.is_file():
        raise A.Stop(f'{relative}: 그런 파일이 없습니다(랩 폴더 기준 자리로 씁니다 — 예: data/weekly/this_week.csv).')
    kind = KINDS.get(p.suffix.lower())
    if kind is None:
        raise A.Stop(f'{relative}: 올릴 수 있는 꼴이 아닙니다 — {" · ".join(KINDS)} 가운데 하나입니다.')
    how, mime, becomes = kind
    if how == 'text':
        text = words_in(p)
        return {'title': title, 'textContent': text, 'contentMimeType': mime}, becomes, f'textContent={A.rel(p)}의 글 {len(text.splitlines())}줄'
    raw = p.read_bytes()
    return {'title': title, 'base64Content': b64encode(raw).decode('ascii'), 'contentMimeType': mime}, becomes, f'base64Content={A.rel(p)}({len(raw):,}바이트)'


def command_upload(args):
    from app.utils import mcp_client as M
    if not 1 <= len(args.targets) <= 2:
        raise A.Stop('upload에는 올릴 파일과 (쓰면) 제목을 줍니다 — python run.py upload data/weekly/this_week.csv "이번 주 실적"')
    relative = args.targets[0]
    title = (args.targets[1] if len(args.targets) > 1 else Path(relative).stem).strip()
    values, becomes, shown = upload_values(relative, title)
    server = drive_server()
    try:
        server.connect()
        A.say(f'{M.label(UPLOAD_SERVER, server)}의 create_file을 부릅니다 — title={title} · contentMimeType={values["contentMimeType"]} · {shown}')
        result = drive_call(server, 'create_file', values, '올리지 못했습니다')
    except M.McpError as exc:
        raise A.Stop(f'{UPLOAD_SERVER} 서버에 연결하지 못했습니다 — {google_reason(exc)}')
    finally:
        server.close()
    picked = {k: result[k] for k in SHOWN if k in result}
    A.say(f'내 드라이브에 올렸습니다({becomes}로) — ' + json.dumps(picked, ensure_ascii=False))
    return 0


def command_tools(args):
    """에이전트가 받는 도구 목록 — 이름과 온 자리만 띄우고, 도구마다의 설명 전체는 파일에 쓴다. 공용 명령(lab_agent.command_tools)은 설명 전체도 화면에 찍는데, 내 계정 서버의
    도구는 설명이 길어(퀴즈 여섯 개가 1,097줄) VS Code 터미널이 남기는 1,000줄을 넘겨, 정작 볼 목록이 위로 사라진다(2026-12-19)."""
    A.ext_call('start', args, A.AGENT)               # 서버에 연결하는 확장은 여기서 잇는다
    try:
        setup = A.prepare(args.without)
        if not setup['all_specs']:
            raise A.Stop(A.empty_tools('도구가 아직 없습니다'))
        A.write_json(A.ROOT / 'output/tools.json', setup['specs'])
        for note in setup.get('notes', []):
            A.say(note)
        names = [s['function']['name'] for s in setup['specs']]
        A.say(f'LLM에게 보내는 도구 목록입니다(도구 {len(names)}개' + (f', 뺀 도구 {", ".join(setup["removed"])}' if setup['removed'] else '') + ').')
        for name in names:
            A.say(f'  {name:<{max(map(len, names))}}  ' + (setup['origins'].get(name) or '에이전트 안 도구'))
        A.say('도구마다의 설명 전체: output/tools.json')
    finally:
        A.ext_call('finish')
    return 0


def command_server_tools(args):
    """그 서버가 내놓는 도구 목록 — 이름과 설명의 첫 문장만 띄우고, 설명 전체와 넣을 값은 파일에 쓴다. 공용 명령(mcp_client.command_server_tools)은 다 화면에 찍는데,
    노션 · 지메일은 그 글이 1,400줄을 넘어 VS Code 터미널이 남기는 1,000줄에서 맨 위 도구부터 사라진다 — 지메일은 첫째인 초안 만들기를 볼 수 없었다."""
    from app.utils import mcp_client as M
    if not args.targets:
        raise A.Stop('server-tools에는 서버 이름을 줍니다(예: python run.py server-tools notion). 여럿이면 띄어 씁니다.')
    for name in args.targets:
        server_tools(M, name)
    return 0


def server_tools(M, name):
    """서버 하나의 도구 목록."""
    server = M.target(name)
    if M.service_conf(server.spec.get('auth')).get('open_tools'):      # 로그인 없이도 목록을 내주는 서버 — 목록을 보고 범위와 도구를 고른 다음 로그인한다
        server.spec = {k: v for k, v in server.spec.items() if k != 'auth'}
    try:
        server.connect()
    except M.McpError as exc:
        raise A.Stop(f'{name}에 연결하지 못했습니다 — {exc}')
    finally:
        server.close()
    A.say(f'{server.name} 서버가 내놓는 도구 {len(server.tools)}개입니다(설명은 첫 문장만).')      # 서버가 적어 보낸 제 이름은 구글이 「StatelessServer」라 쓰지 않는다
    for t in server.tools:
        about = (t.get('description') or '').strip() or '(설명 없음)'
        A.say(f'■ {t["name"]}')
        A.say('  ' + ' '.join(re.split(r'(?<=[.!?])\s|\n', about, maxsplit=1)[0].split()))
    A.say(f'\n도구 {len(server.tools)}개를 다 띄웠습니다.')
    A.say(f'설명 전체와 넣을 값: {A.rel(M.keep_server_tools(server))}\n')


ALL = {'server-tools': ('그 서버가 내놓는 도구 목록을 띄운다(이름과 설명 첫 문장)', command_server_tools, 'args'),
       'tools': ('LLM에게 보내는 도구 목록을 띄운다(도구마다 어디서 왔는지)', command_tools, 'args'),
       'check': ('연결 점검 — 파이썬 · LLM 키 · 로그인 · 앱 신분증 · 노션 준비물이 있는지', command_check, 'args'),
       'setup': ('실습 준비 — 실습에 쓸 것을 내 계정에 만들어 둔다(이미 있으면 그대로)', command_setup, 'args'),
       'upload': ('내 파일을 드라이브 서버의 파일 만들기 도구로 내 드라이브에 올린다', command_upload, 'args')}
COMMANDS = {}


def commands(*names):
    unknown = [n for n in names if n not in ALL]
    if unknown:
        raise ValueError(f'personal.commands: 없는 명령 {unknown} — 있는 명령: {list(ALL)}')
    return {n: ALL[n] for n in names}
