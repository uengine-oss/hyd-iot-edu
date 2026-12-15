"""정비 요청 초안 검사 — 초안 목록을 받아, 코드로 딱 떨어지게 대 볼 수 있는 것만 본다. 같은 초안이면 늘 같은 결과를 낸다.

    python check_drafts.py '<초안 목록 JSON>'

초안 목록: [{"초안": 1, "도구": "create_request", "값": {"asset": …, "task": …, "source": …}}, …] — 값만 든 목록([{"asset": …}, …])도 읽는다.
보는 것(설비마다 점검 기록 서버 · 정비 요청 서버의 읽는 도구로 원문을 읽는다 — 에이전트 설정 app/features/agent.json의 서버에 잇는다):
  1. 근거(source)에 적은 「파일:줄」이 그 설비의 점검 기록에 있고, 그 줄 가운데 하나에 할 일(task)이 적혀 있는가
  2. 같은 설비에 같은 할 일의 정비 요청이 이미 걸려 있는가(상태 대기 · 진행 중)
  3. 정비 시간(hours)과 부품(parts)이 정비 표준 작업 표(랩 맨 위 extra/standard_work.csv — 추가 단계의 자료)의 그 정비와 같은가
결과: 짚은 자리 목록 JSON을 표준 출력에 — [{"초안": 번호, "칸": …, "짚은 것": …, "본 것": …}, …]. 짚을 것이 없으면 [].
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]          # 랩 폴더(app/features/skills/<스킬>/scripts/ 위)
sys.path.insert(0, str(ROOT))
from app.utils import mcp_client as M              # noqa: E402

REF = re.compile(r'([^\s:·,;()]+\.md):(\d+)')
OPEN = ('대기', '진행 중')
STANDARD = ROOT / 'extra/standard_work.csv'


def standard():
    """정비 표준 작업 표 → {정비: (정비 시간, 부품)}."""
    import csv
    lines = [x for x in STANDARD.read_text(encoding='utf-8').splitlines() if x.strip() and not x.startswith('#')]
    return {r['정비']: (float(r['정비 시간']), r['부품'].strip()) for r in csv.DictReader(lines)}


def norm(text):
    return re.sub(r'[\s()\[\]·,.:;\-]+', '', str(text or ''))


def read_tool(tool, arguments, servers):
    """설정의 서버 가운데 그 도구를 내놓는 서버에 이어 한 번 부른다."""
    for name, spec in servers.items():
        server = M.Server(name, spec)
        try:
            server.connect()
            if tool in [t['name'] for t in M.kept_tools(name, server)]:
                return server.call(tool, arguments)
        finally:
            server.close()
    raise SystemExit(f'{tool} 도구를 내놓는 서버가 설정에 없습니다(app/features/agent.json의 mcp_servers).')


def main():
    if len(sys.argv) != 2:
        raise SystemExit("초안 목록 JSON 하나를 넣어 돌립니다: python check_drafts.py '[{\"초안\": 1, \"값\": {…}}]'")
    items = json.loads(sys.argv[1])
    drafts = [(x.get('초안', i), x['값']) if isinstance(x, dict) and '값' in x else (i, x) for i, x in enumerate(items, 1)]
    servers = M.configured(json.loads((ROOT / 'app/features/agent.json').read_text(encoding='utf-8')))
    records, requests, found = {}, {}, []
    table = standard()
    for number, value in drafts:
        asset, task = value.get('asset', ''), value.get('task', '')
        if asset not in records:
            got = read_tool('find_inspections', {'asset': asset}, servers)
            records[asset] = {r['file']: dict(line.split(': ', 1) if ': ' in line else (line.rstrip(':'), '') for line in r['text'].split('\n'))
                              for r in got.get('records', [])} if isinstance(got, dict) else {}
            got = read_tool('list_requests', {'asset': asset}, servers)
            requests[asset] = got.get('requests', []) if isinstance(got, dict) else []
        refs = REF.findall(str(value.get('source') or ''))
        if not refs:
            found.append({'초안': number, '칸': 'source', '짚은 것': '근거에 「파일:줄」이 없습니다', '본 것': str(value.get('source') or '(빈 칸)')})
        else:
            lines = []
            for name, no in refs:
                text = records[asset].get(name, {}).get(no)
                if text is None:
                    found.append({'초안': number, '칸': 'source', '짚은 것': f'{asset}의 점검 기록에 {name}:{no} 줄이 없습니다', '본 것': f'{name}:{no}'})
                else:
                    lines.append((f'{name}:{no}', text))
            if lines and not any(norm(task) and (norm(task) in norm(text) or norm(text) in norm(task)) for _, text in lines):
                found.append({'초안': number, '칸': 'source', '짚은 것': '근거 줄에 이 할 일이 적혀 있지 않습니다',
                              '본 것': ' · '.join(f'{ref} 「{text}」' for ref, text in lines)})
        for r in requests[asset]:
            if r.get('status') in OPEN and norm(task) and (norm(task) in norm(r.get('task')) or norm(r.get('task')) in norm(task)):
                found.append({'초안': number, '칸': 'task', '짚은 것': '같은 설비에 같은 일의 정비 요청이 이미 걸려 있습니다',
                              '본 것': f'{r["request_id"]} {r["task"]}({r["status"]})'})
        row = next((v for k, v in table.items() if norm(k) == norm(task)), None)
        if row is None:
            found.append({'초안': number, '칸': 'task', '짚은 것': '정비 표준 작업 표에 이 정비가 없어 정비 시간 · 부품을 대 보지 못했습니다', '본 것': str(STANDARD.name)})
        else:
            hours, parts = row
            got = value.get('hours')
            try:
                same_hours = got not in (None, '') and abs(float(got) - hours) < 1e-9
            except (TypeError, ValueError):
                same_hours = False
            if not same_hours:
                found.append({'초안': number, '칸': 'hours', '짚은 것': f'정비 시간이 표와 다릅니다 — 표 {hours:g}시간 · 초안 {got if got not in (None, "") else "(빈 칸)"}',
                              '본 것': f'{STANDARD.name} 「{task}」'})
            if (value.get('parts') or '').strip() != parts:
                found.append({'초안': number, '칸': 'parts', '짚은 것': f'부품이 표와 다릅니다 — 표 {parts or "(없음)"} · 초안 {value.get("parts") or "(빈 칸)"}',
                              '본 것': f'{STANDARD.name} 「{task}」'})
    print(json.dumps(found, ensure_ascii=False))


if __name__ == '__main__':
    main()
