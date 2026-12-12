"""7회차 구글 실제 시험 — 강사 구글 클라우드의 데스크톱 클라이언트(External · Testing) 하나로 로그인 도우미(실습시작/lab_oauth.py)가 구글 공식 MCP
서버 넷(시트 · 드라이브 · 독스 · 지메일)에 실제로 붙는지 잰다. 학생 ZIP 밖의 강사 참조다. 사람이 브라우저에서 「허용」을 두 번 누른다(작업자가 대신 돌리지 않는다).

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session7_google_trials.py \
        --out <새 폴더> --home <토큰 둘 폴더> [--env 작업/_로컬/google.env] [--sheet <내가 만든 시트 id>] [--scopes drive.file,…] [--wait 초] [--skip-draft-only] [--relogin] [--then-logout]

준비(사람): 구글 클라우드 프로젝트에 MCP 서비스 넷 · API 넷을 켜고, Google Auth Platform에서 사용자 유형 External · 게시 상태 Testing · 테스트 사용자에
내 gmail을 넣고, 클라이언트 유형 「데스크톱 앱」을 만든다(「Use this client for an AI-powered agent」가 보이면 켠다). 받은 값은 --env 파일에
GOOGLE_CLIENT_ID= · GOOGLE_CLIENT_SECRET= 두 줄로 둔다. 이 시험은 그 두 이름의 값만 시험 랩의 .env로 옮기고, 끝나면 그 .env를 지운다. 값은 화면 ·
결과 어디에도 찍지 않는다.

잴 것 — 과정이 만든 데스크톱 클라이언트 하나로 학생이 개인 gmail에 로그인만 하면 구글 공식 MCP 서버 넷을 쓸 수 있나(2026-12-11 이 길로 정하기 전에 잰 것):
  ① 로그인: 「테스트 중인 앱」 경고 · 동의 화면이 뜨고, 루프백(127.0.0.1 아무 포트) · PKCE · resource 값을 실은 요청이 받아지나, 실제로 받은 범위(세분 동의)
  ② 한 번 받은 토큰이 서버 넷(시트 주소로 로그인 — resource가 시트)에 다 통하나, 서버마다 도구 목록(v1 · v1self)
  ③ drive.file로: 드라이브에 문서 · 시트 만들기 → 독스에 글 넣기 · 읽기 → 시트 읽기, 그리고 (--sheet가 있으면) 내가 브라우저에서 만든 시트를
     spreadsheets.readonly로 읽기
  ④ gmail.compose로 초안 만들기(보내기는 부르지 않는다 — 이 범위는 보내기도 열리기 때문이다)
  ⑤ (--skip-draft-only가 없으면) 둘째 로그인: 범위 gmail.drafts.create 하나 — 구글이 이 범위를 받나, 받은 토큰으로 초안이 만들어지나. 보내기 도구가 받는
     범위(mail.google.com · compose · modify · send · send.self — send_message 도구 쪽 원문)에 이 범위가 없음을 받은 범위로 확인한다(보내기는 부르지 않는다)
  ⑥ 결과 폴더에 토큰 · 비밀 글이 없나 → (--then-logout이면) 두 로그인 끊기
만든 문서 · 시트는 시험이 휴지통으로 보낸다. 초안은 지울 도구가 없어 지메일 초안함에 남는다(제목 「HYD 로그인 시험 … 지워도 됩니다」).
결과: <out>/google_result.json(단계마다 명령 · 종료 코드 · 출력), <out>/tools_<서버>.json.
"""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from session7_login_trials import OAUTH, PIPES, STUDENT, BARE   # 노션 시험과 같은 배관 · 학생 조건

SCOPE = 'https://www.googleapis.com/auth/'
DRAFT_ONLY = [SCOPE + 'gmail.drafts.create']
SEND_NEEDS = {'https://mail.google.com/', SCOPE + 'gmail.compose', SCOPE + 'gmail.modify', SCOPE + 'gmail.send', SCOPE + 'gmail.send.self'}
ENV_NAMES = ('GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET')
SERVERS = {'gsheets': ('https://sheetsmcp.googleapis.com/mcp/v1', 'google'),
           'gdrive': ('https://drivemcp.googleapis.com/mcp/v1', 'google'),
           'gdocs': ('https://docsmcp.googleapis.com/mcp/v1', 'google'),
           'gmail': ('https://gmailmcp.googleapis.com/mcp/v1', 'google'),
           'gmail_self': ('https://gmailmcp.googleapis.com/mcp/v1self', 'google'),
           'gmail_draft': ('https://gmailmcp.googleapis.com/mcp/v1', 'google_draft')}

RUN_PY = r'''"""구글 실제 시험용 랩 — session7_google_trials.py가 짓는다(학생 랩이 아니다). 배관은 공용 파일 그대로, 서비스 줄만 여기서 더한다."""
import sys
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
import json
import os
from pathlib import Path

from app.utils import lab_agent as A, mcp_client, oauth

oauth.HOME = Path(os.environ['TRIAL_HOME'])
if os.environ.get('TRIAL_WAIT_S'):                 # 학생 역 계정에 처음 로그인하는 사람이 2단계 인증까지 마칠 시간
    oauth.WAIT_S = float(os.environ['TRIAL_WAIT_S'])
GOOGLE = {'client_id_env': 'GOOGLE_CLIENT_ID', 'client_secret_env': 'GOOGLE_CLIENT_SECRET',
          'authorize_params': {'access_type': 'offline', 'prompt': 'consent'}}   # 구글은 이 둘이 있어야 리프레시 토큰을 준다
oauth.SERVICES['google'] = {'title': '구글', 'url': 'https://sheetsmcp.googleapis.com/mcp/v1', 'scopes': json.loads(os.environ['TRIAL_MAIN_SCOPES']), **GOOGLE}
oauth.SERVICES['google_draft'] = {'title': '구글(초안만)', 'url': 'https://gmailmcp.googleapis.com/mcp/v1',
                                  'scopes': json.loads(os.environ['TRIAL_DRAFT_SCOPES']), **GOOGLE}


def granted(args):
    """(시험) 그 로그인이 실제로 받은 범위와 끝나는 때 — 토큰 값은 찍지 않는다."""
    record = oauth._load(args.targets[0], 'token') or {}
    A.say(json.dumps({'service': args.targets[0], 'scope': record.get('scope'), 'resource': record.get('resource'), 'issuer': record.get('issuer'),
                      'has_refresh': bool(record.get('refresh_token')),
                      **{k: v for k, v in record.items() if k in ('expires_at', 'refresh_expires_at')}}, ensure_ascii=False))
    return 0 if record else 1


def leak_scan(args):
    """(시험) 둔 토큰 · 클라이언트 비밀 글이 준 폴더의 파일에 있는지 — 파일 이름만 알린다(값은 찍지 않는다)."""
    *services, folder = args.targets
    folder = Path(folder)
    values = []
    for service in services:
        record = oauth._load(service, 'token') or {}
        values += [v for v in (record.get('access_token'), record.get('refresh_token')) if v]
    values += [v for v in oauth._dotenv(['GOOGLE_CLIENT_SECRET']).values() if v]
    files = [p for p in folder.rglob('*') if p.is_file() and p.name != '.env']
    leaked = [str(p.relative_to(folder)) for p in files if any(v in p.read_text(encoding='utf-8', errors='replace') for v in values)]
    A.say(f'토큰 글 검사: 값 {len(values)}개, 파일 {len(files)}개(.env 빼고) — ' + ('없음' if not leaked else '있음: ' + ', '.join(leaked)))
    return 1 if leaked or not values else 0


sys.exit(A.main(more={'granted': ('(시험) 받은 범위', granted, 'args'), 'leak-scan': ('(시험) 토큰 글 검사', leak_scan, 'args')},
                extensions=[mcp_client, oauth], agents={'bare': 'app/features/bare'}))
'''


def read_env(path):
    """--env 파일에서 두 이름의 값 — 값은 돌려주기만 하고 찍지 않는다."""
    found = {}
    if not Path(path).is_file():
        raise SystemExit(f'{path}가 없습니다 — 구글 클라우드에서 받은 클라이언트 ID · 비밀을 GOOGLE_CLIENT_ID= · GOOGLE_CLIENT_SECRET= 두 줄로 넣어 만듭니다.')
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        key, sep, value = line.strip().partition('=')
        if sep and key.strip() in ENV_NAMES:
            found[key.strip()] = value.strip().strip('"\'')
    missing = [n for n in ENV_NAMES if not found.get(n)]
    if missing:
        raise SystemExit(f'{path}에 {", ".join(missing)} 값이 없습니다 — 구글 클라우드에서 받은 값을 「이름=값」 줄로 넣고 다시 돌립니다.')
    return found


def build_lab(folder, env_values):
    if folder.exists():
        shutil.rmtree(folder)
    (folder / 'app/features/bare').mkdir(parents=True)
    (folder / 'app/utils').mkdir(parents=True, exist_ok=True)
    for place, source in PIPES.items():
        (folder / place).write_bytes(source.read_bytes())
    (folder / 'app/utils/oauth.py').write_bytes(OAUTH.read_bytes())
    (folder / 'run.py').write_text(RUN_PY, encoding='utf-8', newline='\n')
    servers = {name: {'url': url, 'auth': service} for name, (url, service) in SERVERS.items()}
    (folder / 'app/features/agent.json').write_text(json.dumps({'max_turns': 3, 'mcp_servers': servers}, ensure_ascii=False, indent=2),
                                                    encoding='utf-8', newline='\n')
    (folder / 'app/features/bare/agent.json').write_text('{"max_turns": 1}\n', encoding='utf-8', newline='\n')
    (folder / '.env').write_text(''.join(f'{k}={v}\n' for k, v in env_values.items()), encoding='utf-8', newline='\n')


def file_id(text):
    """도구 결과 글에서 드라이브 파일 id(구글 id는 영숫자 · - · _ 25자 넘게)."""
    after = text.partition('돌려준 것:')[2]
    try:
        value = json.loads(after)
    except ValueError:
        value = None
    if isinstance(value, dict):
        for key in ('id', 'fileId', 'file_id'):
            if isinstance(value.get(key), str):
                return value[key]
    found = re.findall(r'"(?:id|fileId)"\s*:\s*"([A-Za-z0-9_-]{20,})"', after)
    return found[0] if found else None


def trial(out, home, env_file, sheet, skip_draft_only, then_logout, relogin, main_scopes, wait_s):
    out.mkdir(parents=True, exist_ok=True)
    lab = out / 'lab'
    build_lab(lab, read_env(env_file))
    env = os.environ | STUDENT | {'TRIAL_HOME': str(home), 'TRIAL_MAIN_SCOPES': json.dumps(main_scopes), 'TRIAL_DRAFT_SCOPES': json.dumps(DRAFT_ONLY),
                                  'TRIAL_WAIT_S': str(wait_s)}
    steps = []

    def run(name, *args, live=False):
        print(f'\n$ python run.py {" ".join(args)}', flush=True)
        if live:
            proc = subprocess.run([sys.executable, 'run.py', *args], cwd=lab, env=env)
            text = '(터미널에 바로 보임)'
        else:
            proc = subprocess.run([sys.executable, 'run.py', *args], cwd=lab, env=env, capture_output=True)
            text = proc.stdout.decode('utf-8', 'replace') + proc.stderr.decode('utf-8', 'replace')
            print(text, flush=True)
        steps.append({'step': name, 'command': 'python run.py ' + ' '.join(args), 'code': proc.returncode, 'output': text[-6000:]})
        (out / 'google_result.json').write_text(json.dumps({'steps': steps}, ensure_ascii=False, indent=2), encoding='utf-8')
        return proc.returncode, text

    def scopes_of(service):
        code, text = run(f'받은 범위 — {service}', 'granted', service, *BARE)
        try:
            return set((json.loads(text.strip().splitlines()[-1]).get('scope') or '').split())
        except (ValueError, IndexError):
            return set()

    try:
        if relogin or not (home / 'google/token.json').is_file():
            print('\n>>> 곧 브라우저에 구글 로그인이 뜹니다 — 테스트 사용자로 넣은 계정을 고르고, 「테스트 중인 앱」 경고는 계속, 동의 화면은 모두 체크하고 '
                  '「계속」(허용)을 누르면 이 터미널이 이어 갑니다(5분 안에).', flush=True)
            if run('첫 로그인(시트 · 드라이브 파일 · 메일 초안)', 'login', 'google', *BARE, live=True)[0] != 0:
                print('로그인이 되지 않아 여기서 멈춥니다 — 위의 안내 글을 봅니다.', flush=True)
                return 1
        else:
            print('이미 로그인돼 있어 첫 로그인을 건너뜁니다(다시 하려면 --relogin).', flush=True)
        got = scopes_of('google')
        steps[-1]['note'] = '청한 범위 중 받지 못한 것: ' + (', '.join(sorted(set(main_scopes) - got)) or '없음')
        for name in SERVERS:
            if name == 'gmail_draft':
                continue
            code, _ = run(f'도구 목록 — {name}', 'server-tools', name)
            listed = lab / f'output/server_tools/{name}.json'
            if code == 0 and listed.is_file():
                shutil.copy(listed, out / f'tools_{name}.json')
        code, text = run('드라이브에 문서 만들기(drive.file)', 'call', 'gdrive', 'create_file', 'title=HYD 로그인 시험 문서 — 지워도 됩니다',
                         'textContent="로그인 시험이 만든 문서입니다."', 'contentMimeType=text/plain')
        doc = file_id(text) if code == 0 else None
        made = [doc] if doc else []
        if doc:
            run('독스에 글 넣기(drive.file만으로)', 'call', 'gdocs', 'update_doc', f'documentId={doc}',
                'requests=' + json.dumps([{'insertText': {'location': {'index': 1}, 'text': '에이전트가 넣은 줄입니다.\n'}}], ensure_ascii=False))
            run('독스 읽기', 'call', 'gdocs', 'read_doc', f'documentId={doc}')
        code, text = run('드라이브에 시트 만들기(drive.file)', 'call', 'gdrive', 'create_file', 'title=HYD 로그인 시험 시트 — 지워도 됩니다',
                         'textContent="이름,값\\n가,1\\n나,2"', 'contentMimeType=text/csv')
        made_sheet = file_id(text) if code == 0 else None
        if made_sheet:
            made.append(made_sheet)
            run('앱이 만든 시트 읽기', 'call', 'gsheets', 'get_values', f'spreadsheetId={made_sheet}', 'range=A1:B3')
        if sheet:
            run('내가 브라우저에서 만든 시트 읽기(spreadsheets.readonly)', 'call', 'gsheets', 'get_values', f'spreadsheetId={sheet}', 'range=A1:C5')
        run('드라이브 찾기 — drive.file로 보이는 것', 'call', 'gdrive', 'search_files', 'pageSize=5', 'excludeContentSnippets=true')
        if SCOPE + 'gmail.compose' in main_scopes:
            run('메일 초안 만들기(gmail.compose, v1)', 'call', 'gmail', 'create_draft', 'subject=HYD 로그인 시험 초안 — 지워도 됩니다',
                'body=로그인 시험이 만든 초안입니다. 보내지 않습니다.')
        for fid in made:
            run('시험 파일 휴지통으로', 'call', 'gdrive', 'trash_file', f'fileId={fid}')
        if not skip_draft_only and not relogin and (home / 'google_draft/token.json').is_file():
            print('이미 둘째 로그인이 돼 있어 건너뜁니다(다시 하려면 --relogin).', flush=True)
            code = 0
        elif not skip_draft_only:
            print('\n>>> 둘째 로그인 — 「초안 만들기만」 범위 하나로 다시 허용을 묻습니다. 구글이 이 범위를 받지 않으면 브라우저에 오류가 뜹니다(그것도 결과입니다).',
                  flush=True)
            code, _ = run('둘째 로그인(gmail.drafts.create 하나)', 'login', 'google_draft', *BARE, live=True)
        if not skip_draft_only and code == 0:
            got = scopes_of('google_draft')
            steps[-1]['note'] = ('받은 범위로 보내기 도구를 부를 수 있나: ' + ('예 — ' + ', '.join(sorted(got & SEND_NEEDS)) if got & SEND_NEEDS else '아니오') +
                                 ' (send_message 도구 쪽 원문이 적은 범위와 견줌, 보내기는 부르지 않음)')
            run('초안 전용 범위로 초안 만들기', 'call', 'gmail_draft', 'create_draft', 'subject=HYD 초안 전용 범위 시험 — 지워도 됩니다',
                'body=gmail.drafts.create 범위 하나로 만든 초안입니다.')
        run('결과에 토큰 글 없음', 'leak-scan', 'google', 'google_draft', str(out), *BARE)
        if then_logout:
            run('로그아웃(허가 끊기) — google', 'logout', 'google', *BARE)
            if not skip_draft_only:
                run('로그아웃(허가 끊기) — google_draft', 'logout', 'google_draft', *BARE)
    finally:
        (lab / '.env').unlink(missing_ok=True)       # 클라이언트 값은 시험 동안만 랩에 둔다
    print(f'\n단계 {len(steps)}개 — ' + ' / '.join(f'{s["step"]} {"됨" if s["code"] == 0 else "안 됨"}' for s in steps), flush=True)
    print(f'결과: {out / "google_result.json"}', flush=True)
    return 0 if all(s['code'] == 0 for s in steps) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out', required=True, help='결과를 쓸 새 폴더(연습 폴더 아래)')
    parser.add_argument('--home', required=True, help='토큰을 둘 폴더(도우미의 HOME을 바꾼다)')
    parser.add_argument('--env', default=str(HERE.parents[4] / '작업/_로컬/google.env'), help='GOOGLE_CLIENT_ID · GOOGLE_CLIENT_SECRET 두 줄이 든 파일')
    parser.add_argument('--sheet', help='내가 브라우저에서 만든 시트 id — 있으면 spreadsheets.readonly로 읽어 본다')
    parser.add_argument('--skip-draft-only', action='store_true', help='둘째 로그인(초안 전용 범위)을 하지 않는다')
    parser.add_argument('--then-logout', action='store_true', help='끝에 두 로그인을 끊는다')
    parser.add_argument('--relogin', action='store_true', help='이미 로그인돼 있어도 다시 로그인한다')
    parser.add_argument('--scopes', default='drive.file,spreadsheets.readonly,gmail.compose', help='첫 로그인에 청할 범위(…/auth/ 뒤 이름, 쉼표로)')
    parser.add_argument('--wait', type=float, default=300, help='허가 화면에서 돌아오기를 기다리는 초')
    args = parser.parse_args()
    return trial(Path(args.out).resolve(), Path(args.home).resolve(), args.env, args.sheet, args.skip_draft_only, args.then_logout, args.relogin,
                 [SCOPE + s.strip() for s in args.scopes.split(',') if s.strip()], args.wait)


if __name__ == '__main__':
    sys.exit(main())
