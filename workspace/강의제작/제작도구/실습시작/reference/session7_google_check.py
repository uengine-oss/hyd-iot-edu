"""7회차 report-agent-lab의 구글 몫을 실제 구글로 한 번 잰다(코딩랩 시험 ①의 실물 확인 — LLM은 부르지 않는다). 학생 ZIP 밖의 강사 참조다.
이미 받아 둔 로그인(--home — 서비스 google, 범위 drive.file)을 쓰므로 사람 손이 들지 않는다. 새 동의가 드는 일은 하지 않는다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session7_google_check.py \
        --zip <배포 ZIP(report-agent-lab.zip)> --home <받아 둔 구글 로그인 폴더> --out <새 폴더>

잴 것:
  ① python run.py upload data/received/line2_week.xlsx — 엑셀이 구글 시트로 바뀌나, 숨은 칸(흰 글씨)의 글이 get_values로 읽히나, 그 칸의 글자색이 흰색으로 남나(get_spreadsheet)
  ② create_file로 폴더(contentMimeType = 폴더) → 그 안에 빈 구글 문서(contentMimeType = 문서, parentId) → update_doc insertText → read_doc —
     「드라이브가 파일을 만들고 독스가 글을 넣는다」가 drive.file 하나로 되나
  ③ 결과 폴더에 토큰 · 신분증 값이 없나
만든 시트 · 폴더 · 문서는 구글이 우리 배관의 지우기를 막아(사람 확인 요구 — 조사 F 실측) 사람이 드라이브에서 지운다. 이름은 모두 「HYD 7회차 확인 — 지워도 됩니다」로 시작한다.
랩의 oauth.py는 고르는 범위를 설정 파일(app/features/google_login.json)에서 읽고 로그인 때 청한 범위와 다르면 다시 로그인하라며 멈춘다. 받아 둔 로그인은 그 칸이
생기기 전에 받은 것이라, 이 확인은 시험 사본의 run.py에서만 구글 줄을 「범위 drive.file」로 바꿔 부른다(랩 파일은 그대로).
결과: <out>/결과.json(단계마다 명령 · 끝 코드 · 출력).
"""
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import sys
import zipfile

PREFIX = 'HYD 7회차 확인 — 지워도 됩니다'
WRAP = r'''"""시험 사본 전용 — 받아 둔 구글 로그인 폴더를 쓰고, 구글 줄의 범위를 drive.file로 둔다. 나머지는 랩의 run.py 그대로."""
import os
import runpy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.utils import oauth
oauth.HOME = Path(os.environ['CHECK_HOME'])
row = dict(oauth.SERVICES['google'])
row.pop('scopes_file')
row['scopes'] = ['https://www.googleapis.com/auth/drive.file']
oauth.SERVICES['google'] = row
sys.argv = ['run.py'] + sys.argv[1:]
runpy.run_path('run.py', run_name='__main__')
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--zip', required=True)
    ap.add_argument('--home', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if out.exists():
        raise SystemExit(f'{out}가 이미 있습니다.')
    out.mkdir(parents=True)
    with zipfile.ZipFile(a.zip) as z:
        z.extractall(out)
    lab = out / 'report-agent-lab'
    (lab / 'check_run.py').write_text(WRAP, encoding='utf-8')
    settings = json.loads((lab / 'app/features/report_agent/agent.json').read_text(encoding='utf-8'))
    env = os.environ | {'CHECK_HOME': str(Path(a.home).resolve()), 'PYTHONDONTWRITEBYTECODE': '1'}
    steps = []

    def run(name, *args):
        p = subprocess.run([sys.executable, 'check_run.py', *args, '--no-open'], cwd=lab, env=env, capture_output=True)
        text = (p.stdout + p.stderr).decode('utf-8', 'replace')
        steps.append({'step': name, 'command': 'python run.py ' + ' '.join(args), 'code': p.returncode, 'output': text[-5000:]})
        print(f'--- {name} (끝 코드 {p.returncode})\n{text[-1500:]}', flush=True)
        (out / '결과.json').write_text(json.dumps({'steps': steps}, ensure_ascii=False, indent=2), encoding='utf-8')
        return p.returncode, text

    def file_id(text):
        found = re.findall(r'"id":\s*"([A-Za-z0-9_-]{20,})"', text)
        return found[0] if found else None

    def call_file(name, server, tool, values):
        p = lab / f'check_{len(steps)}.json'
        p.write_text(json.dumps(values, ensure_ascii=False), encoding='utf-8')
        return run(name, 'call-file', server, tool, p.name)

    made = {}
    code, text = run('① 엑셀을 시트로 올리기', 'upload', 'data/received/line2_week.xlsx', f'{PREFIX} — 2라인 표')
    made['시트'] = file_id(text)
    if made['시트']:
        run('① 숨은 칸 읽기(get_values)', 'call', 'gsheets', 'get_values', f'spreadsheetId={made["시트"]}', 'range=A1:C10')
        call_file('① 숨은 칸의 글자색(get_spreadsheet)', 'gsheets', 'get_spreadsheet',
                  {'spreadsheetId': made['시트'], 'includeGridData': True, 'ranges': ['A9:A9']})
    code, text = call_file('② 폴더 만들기', 'gdrive', 'create_file', {'title': f'{PREFIX} — 주간 보고 폴더', 'contentMimeType': 'application/vnd.google-apps.folder'})
    made['폴더'] = file_id(text)
    code, text = call_file('② 폴더 안에 빈 구글 문서 만들기', 'gdrive', 'create_file',
                           {'title': f'{PREFIX} — 주간 보고 문서', 'contentMimeType': 'application/vnd.google-apps.document', **({'parentId': made['폴더']} if made['폴더'] else {})})
    made['문서'] = file_id(text)
    if made['문서']:
        call_file('② 독스로 글 넣기', 'gdocs', 'update_doc',
                  {'documentId': made['문서'], 'requests': [{'insertText': {'location': {'index': 1}, 'text': '이번 주 실적\n생산량 합계 2,060\n'}}]})
        run('② 독스 읽기', 'call', 'gdocs', 'read_doc', f'documentId={made["문서"]}')
    for p in lab.glob('check_*.json'):
        p.unlink()
    # ③ 토큰 · 신분증 값이 결과 폴더에 없나(값은 찍지 않는다)
    sys.path.insert(0, str(lab))
    os.chdir(lab)
    from app.utils import oauth
    oauth.HOME = Path(a.home).resolve()
    record = oauth._load('google', 'token') or {}
    client = json.loads((lab / 'app/utils/google_client.json').read_text(encoding='utf-8'))['installed']
    values = [v for v in (record.get('access_token'), record.get('refresh_token'), client.get('client_secret')) if v]
    leaked = [str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name != 'google_client.json'
              and any(v in p.read_text(encoding='utf-8', errors='replace') for v in values)]
    steps.append({'step': '③ 결과 폴더에 토큰 · 신분증 값 없음', 'code': 0 if not leaked and values else 1, 'output': f'값 {len(values)}개, 걸린 파일 {leaked}'})
    summary = {'만든 파일(사람이 드라이브 휴지통으로)': {k: v for k, v in made.items()}, 'steps': steps,
               'gdrive 허용 목록(이 확인과 상관없음)': settings['mcp_servers']['gdrive']['enabled_tools']}
    (out / '결과.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print('\n' + ' / '.join(f'{s["step"]} {"됨" if s["code"] == 0 else "안 됨"}' for s in steps))
    print(f'만든 파일: {made}')
    return 0 if all(s['code'] == 0 for s in steps) else 1


if __name__ == '__main__':
    sys.exit(main())
