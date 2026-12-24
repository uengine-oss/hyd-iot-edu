"""스킬 자리 — 에이전트가 일하는 방법을 스킬로 꺼내 쓰게 하는 코드(미리 만들어 둔 것, 고치지 않는다). run.py가 lab_agent.main(extensions=[skills])로 넘긴다.

스킬은 한 가지 일을 하는 방법을 적어 둔 폴더 하나다. 이 랩의 스킬 자리는 app/features/skills/(사용자와 함께 채우는 app/features 안)이고, 이 랩의 에이전트가
여럿이면(run.py의 agents) 모두 같은 자리를 읽는다. 폴더 하나에 스킬 하나:

    app/features/skills/<스킬 이름>/SKILL.md            맨 위(--- 줄 사이)에 name · description, 그 아래 본문(그 일의 방법)
    app/features/skills/<스킬 이름>/result_fields.json  (있으면) 그 일의 결과의 형식 — {"이름": "거기에 적는 것 한 줄"}(_로 시작하는 이름은 메모)
    app/features/skills/<스킬 이름>/result.py           (있으면) 결과를 그 형식에 담는 코드 — make_result(answer, tool_runs)(꼴은 app/utils/lab_agent.py 맨 위 설명)
    app/features/skills/<스킬 이름>/<그 밖의 파일>        딸린 파일(참고 자료 · 작은 프로그램) — 본문이 가리킬 때만 읽거나 돌린다

    SKILL.md 맨 위는 이 꼴이다(공개 표준 Agent Skills의 꼴):
        ---
        name: my-task-name
        description: 무엇을 하는지와 언제 쓰는지를 한두 문장으로.
        ---
    name은 폴더 이름과 같고 영문 소문자 · 숫자 · 하이픈(-)만, 64자까지다. description은 1,024자까지다.

에이전트가 스킬을 쓰는 차례(필요한 만큼만 차례로 펼친다):
    1. 스킬마다 이름과 설명 한 줄이 지시 뒤에 「## 쓸 수 있는 스킬」로 붙어 걸음마다 모델에게 간다 — 모델이 평소에 보는 것은 이 한 줄뿐이다.
    2. 맡은 일이 어느 스킬의 설명과 맞으면 모델이 스킬 펼치기 도구(open_skill)를 불러 그 스킬의 본문을 받는다. 그 스킬에 결과의 형식이 있으면
       본문 뒤에 붙여 함께 준다. 펼친 걸음은 실행 기록과 결과 화면에 남는다.
    3. 본문이 딸린 파일을 가리키면 모델이 같은 도구(file에 파일 이름)로 읽는다. 딸린 파이썬 프로그램이 있으면 그것을 돌리는 도구(run_skill_script)가
       도구 목록에 함께 들어간다(프로그램이 하나도 없으면 목록에 없다). run.py가 RESULT_INPUT을 켠 랩에서는 그 도구에 input_from이 있어,
       앞서 부른 도구가 돌려준 결과를 고치지 않고 프로그램의 표준 입력으로 넘긴다(모델이 표 · 숫자를 옮겨 적지 않게). 그 도구를 이번 일에서 서로 다른 값으로
       여러 번 불렀으면(시트 둘을 읽은 것처럼) 어느 부름의 결과인지 input_match(부름마다 거기에 넣은 값 하나)로 가려야 한다 — 가리지 않으면 고르지 않고
       부름들을 보이며 되묻는다(엉뚱한 결과로 셈하지 않게). 값을 하나 적으면 그 결과가 그대로, 둘 이상 적으면(이번 주와 지난 주를 견주는 셈처럼) 적은 차례의
       목록 [결과, 결과, …]이 프로그램의 표준 입력으로 간다.
    4. 다 하고 나면, 펼친 스킬 가운데 결과의 형식을 가진 스킬의 형식으로 결과를 담고 견준다(result.py가 있으면 그것으로 담는다). 그런 스킬을 여럿 펼쳤으면
       마지막 답의 이름과 가장 많이 겹치는 형식으로(같으면 나중에 펼친 것) — 다른 에이전트의 스킬을 참고로 펼쳤다고 결과를 그 형식으로 견주지 않는다.

스킬 자리가 없거나 비었으면 이 코드는 아무것도 더하지 않는다. SKILL.md의 맨 위를 읽을 수 없으면 그 파일:줄과 까닭으로 멈춘다.
"""
from pathlib import Path
import json
import re
import subprocess
import sys

from app.utils import lab_agent as A

FOLDER = 'app/features/skills'
SKILL_FILE = 'SKILL.md'
FORMAT_FILE = 'result_fields.json'
RESULT_CODE = 'result.py'
HARNESS_FILES = (SKILL_FILE, FORMAT_FILE, RESULT_CODE)        # 이 코드가 읽는 파일 — 딸린 파일 목록에 넣지 않는다
NAME_RE = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
ORIGIN = '스킬 자리'
SCRIPT_TIMEOUT_S = 60
RESULT_INPUT = False         # True면 run_skill_script가 input_from · input_match(앞 도구의 결과를 고치지 않고 프로그램의 표준 입력으로)를 받는다 — 그 랩의 run.py가 켠다.
                             # 끈 랩은 도구 설명이 그대로라, 그 설명으로 받아 둔 답 기록(완성본)의 열쇠가 바뀌지 않는다
_SKILLS = None               # start()가 읽은 스킬 {이름: {...}}


def root():
    return A.ROOT / FOLDER


def _value(raw, lines, i):
    """머리의 「이름: 값」 한 줄의 값. 따옴표는 벗기고, | · >이면 다음 들여 쓴 줄들을 모은다 → (값, 다음 줄 번호)."""
    raw = raw.strip()
    if raw in ('|', '>', '|-', '>-', '|+', '>+'):
        block = []
        while i < len(lines) and (not lines[i].strip() or lines[i][:1].isspace()):
            block.append(lines[i].strip())
            i += 1
        joiner = '\n' if raw.startswith('|') else ' '
        return joiner.join(block).strip(), i
    if raw[:1] in '"\'' and raw[-1:] == raw[:1] and len(raw) > 1:
        return raw[1:-1].replace('\\"', '"').replace("''", "'"), i
    more = []
    while i < len(lines) and lines[i][:1].isspace() and lines[i].strip():     # 들여 써서 이어 쓴 줄
        more.append(lines[i].strip())
        i += 1
    return ' '.join([raw] + more).strip(), i


def read_skill(folder):
    """스킬 폴더 하나 → {'name', 'description', 'body', 'folder'(랩 폴더 기준), 'files'}. 맨 위를 읽을 수 없으면 그 파일:줄로 멈춘다."""
    p = folder / SKILL_FILE
    rel = A.rel(p)
    if not p.is_file():
        raise A.Stop(f'{A.rel(folder)}/ — 스킬 폴더에 {SKILL_FILE}{A.josa(SKILL_FILE, "이가")} 없습니다(스킬 하나 = 폴더 하나 + 그 안의 {SKILL_FILE}).')
    text = p.read_text(encoding='utf-8-sig')
    lines = text.split('\n')
    if not lines or lines[0].strip() != '---':
        raise A.Stop(f'{rel}:1 — 맨 위가 --- 줄로 시작하지 않습니다. 맨 위 --- 줄과 --- 줄 사이에 name · description을 적습니다.')
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == '---'), None)
    if end is None:
        raise A.Stop(f'{rel}:1 — 맨 위를 닫는 --- 줄이 없습니다.')
    head, i = {}, 1
    while i < end:
        line = lines[i]
        if not line.strip() or line.lstrip().startswith('#'):
            i += 1
            continue
        m = re.match(r'([A-Za-z_][\w-]*)\s*:(.*)$', line)
        if not m or line[:1].isspace():
            raise A.Stop(f'{rel}:{i + 1} — 맨 위의 줄을 읽지 못했습니다: 「{line.strip()}」 — 「이름: 값」 꼴로 씁니다.')
        head[m.group(1)], i = _value(m.group(2), lines[:end], i + 1)
    name, description = head.get('name', ''), head.get('description', '')
    if not name:
        raise A.Stop(f'{rel} — 맨 위에 name이 없습니다.')
    if not (NAME_RE.fullmatch(name) and len(name) <= 64):
        raise A.Stop(f'{rel} — name 「{name}」: 영문 소문자 · 숫자 · 하이픈(-)만, 64자까지 씁니다(하이픈으로 시작 · 끝나거나 두 번 잇지 않는다).')
    if name != folder.name:
        raise A.Stop(f'{rel} — name 「{name}」이 폴더 이름 「{folder.name}」과 다릅니다. 두 이름을 같게 맞춥니다.')
    if not description:
        raise A.Stop(f'{rel} — 맨 위에 description이 없습니다. 무엇을 하는지와 언제 쓰는지를 적습니다.')
    if len(description) > 1024:
        raise A.Stop(f'{rel} — description이 {len(description)}자입니다(1,024자까지).')
    files = sorted(x.relative_to(folder).as_posix() for x in folder.rglob('*')
                   if x.is_file() and '__pycache__' not in x.parts and x.suffix != '.pyc' and x.relative_to(folder).as_posix() not in HARNESS_FILES)
    return {'name': name, 'description': ' '.join(description.split()), 'body': '\n'.join(lines[end + 1:]).strip(),
            'folder': A.rel(folder), 'files': files}


def load():
    """스킬 자리의 스킬 모두(이름 차례) — 자리가 없거나 비었으면 빈 dict."""
    base = root()
    if not base.is_dir():
        return {}
    skills = {}
    for folder in sorted(x for x in base.iterdir() if x.is_dir() and x.name != '__pycache__'):
        s = read_skill(folder)
        skills[s['name']] = s
    return skills


def skills():
    global _SKILLS
    if _SKILLS is None:
        _SKILLS = load()
    return _SKILLS


def scripts(skill):
    """스킬 폴더의 딸린 파이썬 프로그램(결과 코드 result.py는 빼고)."""
    return [f for f in skill['files'] if f.endswith('.py')]


# ───────────── 확장 자리(lab_agent 머리 설명 「확장」) ─────────────
def start(args, agent):
    global _SKILLS
    _SKILLS = load()


def instructions():
    """지시 뒤에 붙는 스킬 목록 — 스킬마다 이름과 설명 한 줄. 스킬이 없으면 붙이지 않는다."""
    found = skills()
    if not found:
        return ''
    return (f'## 쓸 수 있는 스킬 ({FOLDER}/)\n'
            '스킬은 한 가지 일을 하는 방법을 적어 둔 것이다. 아래는 스킬마다 이름과 설명이다. 맡은 일이 어느 스킬의 설명과 맞으면, '
            '일을 시작하기 전에 그 스킬을 open_skill 도구로 펼쳐 본문을 읽고 본문대로 한다. 맞는 스킬이 없으면 펼치지 않는다.\n'
            + '\n'.join(f'- {s["name"]}: {s["description"]}' for s in found.values()))


def open_skill(name: str, file: str | None = None) -> str:
    """스킬 하나를 펼친다 — 이름을 넣으면 그 스킬의 본문(SKILL.md에서 맨 위 이름 · 설명을 뺀 나머지)을 돌려준다. 그 스킬에 결과의 형식이 있으면 본문 뒤에 함께 준다.
    본문이 딸린 파일을 가리키면 file에 그 파일 이름을 넣어 그 파일을 읽는다. 맡은 일이 스킬 목록의 설명과 맞을 때, 일을 시작하기 전에 쓴다.

    Args:
        name: 펼칠 스킬의 이름(스킬 목록에 적힌 이름 그대로).
        file: 딸린 파일을 읽을 때만 그 스킬 폴더 안의 파일 이름(예: references/codes.md). 비우면 본문을 돌려준다.
    """
    found = skills()
    if name not in found:
        return f'[없는 스킬] 「{name}」라는 스킬은 없습니다. 있는 스킬: {", ".join(found) or "없음"}.'
    s = found[name]
    if file:
        # 스킬 폴더 안에 실제로 있는 파일은 무엇이든 읽어 준다 — 결과의 형식(result_fields.json)처럼 이 코드가 함께 읽는 파일도 모델이 이름을 보고 찾으면 그대로 준다
        target = (A.ROOT / s['folder'] / file).resolve()
        if not target.is_relative_to((A.ROOT / s['folder']).resolve()) or not target.is_file():
            return f'[없는 파일] 스킬 {name} 폴더에 「{file}」 파일이 없습니다. 딸린 파일: {", ".join(s["files"]) or "없음"}.'
        return target.read_text(encoding='utf-8-sig')
    text = s['body'] or '(본문이 비어 있습니다)'
    form = A.load_format(f'{s["folder"]}/{FORMAT_FILE}')
    if form:
        text += '\n\n' + A.format_text(form, f'{s["folder"]}/{FORMAT_FILE}')
    if s['files']:
        text += '\n\n이 스킬 폴더의 딸린 파일: ' + ', '.join(s['files'])
    return text


def run_skill_script(name: str, script: str, args: list[str] | None = None, input_from: str | None = None, input_match: list[str] | None = None) -> dict:
    """스킬 폴더에 든 파이썬 프로그램 하나를 돌려, 끝 코드와 출력을 돌려준다. 스킬 본문이 그 프로그램을 돌려 결과를 쓰라고 적은 계산에 쓴다.

    Args:
        name: 그 프로그램이 든 스킬의 이름.
        script: 스킬 폴더 안 프로그램 파일 이름(예: scripts/calc.py).
        args: 프로그램에 넘길 값들(명령줄에 띄어 쓰는 차례대로). 없으면 비운다.
        input_from: 이번 일에서 앞서 부른 도구의 이름. 그 도구가 돌려준 결과를 고치지 않고 그대로 프로그램의 표준 입력으로 넘긴다
            (표 · 숫자를 옮겨 적지 않고 프로그램이 직접 읽게). 넘길 것이 없으면 비운다.
        input_match: input_from의 도구를 이번 일에서 서로 다른 값으로 여러 번 불렀을 때, 넘길 결과를 낸 부름마다 거기에 넣은 값 하나를 그대로(예: 시트 id). 둘 이상 적으면
            그 결과들을 적은 차례의 목록으로 함께 넘긴다(두 시트를 견주는 셈처럼). 한 번만 불렀으면 비운다.
    """
    found = skills()
    if name not in found:
        return {'error': f'「{name}」라는 스킬은 없습니다. 있는 스킬: {", ".join(found) or "없음"}.'}
    s = found[name]
    if script not in scripts(s):
        return {'error': f'스킬 {name} 폴더에 돌릴 수 있는 프로그램 「{script}」가 없습니다. 있는 프로그램: {", ".join(scripts(s)) or "없음"}.'}
    stdin = ''
    if input_from:
        # 그 도구가 결과를 돌려준 부름만 — 오류로 답한 부름(범위를 못 읽음 같은)은 넘길 결과가 없어 고를 거리에서 뺀다(③ 2026-12-11: 실패한 부름이 끼어 되물음이 이어졌다)
        runs = [r for st in (A.RUNNING or {}).get('steps', []) for r in st.get('tool_runs', [])
                if r['tool'] == input_from and r['status'] == 'ok' and not (isinstance(r.get('result'), dict) and 'error' in r['result'])]
        if not runs:
            return {'error': f'이번 일에서 {input_from} 도구가 돌려준 결과가 아직 없습니다 — 그 도구를 먼저 부르고, input_from에는 그 도구 이름을 그대로 넣습니다.'}
        marks = [input_match] if isinstance(input_match, str) else list(input_match or [])      # 값 하나를 글로 준 부름도 받는다
        shown = lambda r: json.dumps(r['arguments'], ensure_ascii=False)
        values = []
        for mark in marks or [None]:
            picked = runs
            if mark is not None:                     # 그 부름에 넣은 값 가운데 하나와 글자까지 같은 부름(일부만 같으면 다른 부름과 헷갈린다 — 「A1:C6」과 「Sheet1!A1:C6」)
                picked = [r for r in runs if str(mark).strip() in {str(v).strip() for v in leaves(r['arguments'])}]
                if not picked:
                    return {'error': f'이번 일에서 {input_from}에 「{mark}」를 그대로 넣어 부른 결과가 없습니다 — input_match에는 그 부름에 넣은 값 하나를 그대로 적습니다. '
                                     '부른 값: ' + ' / '.join(dict.fromkeys(shown(r) for r in runs))}
            calls = list(dict.fromkeys(shown(r) for r in picked))
            if len(calls) > 1:                       # 다른 값으로 여러 번 불렀다 — 마지막 것을 고르면 엉뚱한 결과로 셈할 수 있으니 고르지 않고 되묻는다
                return {'error': f'이번 일에서 {input_from}{A.josa(input_from, "을를")} 서로 다른 값으로 {len(calls)}번 불렀습니다 — 어느 부름의 결과를 넘길지 '
                                 f'input_match에 그 부름에 넣은 값 하나를 그대로 적습니다(예: 시트 id — 둘을 함께 넘기려면 둘 다). 부른 값: '
                                 + ' / '.join(f'{i}) {c}' for i, c in enumerate(calls, 1))}
            values.append(picked[-1]['result'])
        value = values[0] if len(values) == 1 else values
        stdin = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    command = [sys.executable, '-X', 'utf8', str(A.ROOT / s['folder'] / script), *[str(x) for x in (args or [])]]
    try:
        done = subprocess.run(command, cwd=A.ROOT, input=stdin.encode('utf-8'), capture_output=True, timeout=SCRIPT_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return {'error': f'프로그램이 {SCRIPT_TIMEOUT_S}초 안에 끝나지 않아 멈췄습니다.'}
    out = {'exit_code': done.returncode, 'stdout': done.stdout.decode('utf-8', 'replace').strip()}
    err = done.stderr.decode('utf-8', 'replace').strip()
    if err:
        out['stderr'] = err[-2000:]
    return out


def leaves(value):
    """넣은 값 안의 글 · 숫자 하나하나(목록 · 객체는 펼친다) — input_match를 견줄 값들."""
    if isinstance(value, dict):
        return [x for v in value.values() for x in leaves(v)]
    if isinstance(value, list):
        return [x for v in value for x in leaves(v)]
    return [value]


def tools():
    """스킬이 있으면 스킬 펼치기 도구를, 딸린 파이썬 프로그램이 있는 스킬이 하나라도 있으면 그것을 돌리는 도구도 더한다."""
    found = skills()
    if not found:
        return []
    out = [(open_skill, A.describe(open_skill), ORIGIN)]
    if any(scripts(s) for s in found.values()):
        spec = A.describe(run_skill_script)
        if not RESULT_INPUT:                         # 끈 랩은 input_from 없는 도구 설명 그대로(RESULT_INPUT 옆 설명)
            for key in ('input_from', 'input_match'):
                del spec['function']['parameters']['properties'][key]
        out.append((run_skill_script, spec, ORIGIN))
    return out


def opened(trace):
    """그 실행에서 펼친 스킬 이름(차례대로, 본문을 펼친 것만)."""
    out = []
    for s in trace['steps']:
        for r in s.get('tool_runs', []):
            args = r['arguments'] if isinstance(r['arguments'], dict) else {}
            if r['tool'] == 'open_skill' and r['status'] == 'ok' and args.get('name') in skills() and not args.get('file'):
                out.append(args['name'])
    return out


def answer_names(trace):
    """마지막 답이 JSON 객체면(답 전체를 감싼 울타리 하나 · 답 글 사이의 ```json 상자 하나도) 그 이름들 — 아니면 빈 집합."""
    answer = A.unfence(trace.get('final_answer') or '')
    for text in [answer] + [b for b in A.BOX.findall(answer) if b.strip().startswith('{')][:1]:
        try:
            value = json.loads(text)
        except ValueError:
            continue
        if isinstance(value, dict):
            return set(value)
    return set()


def result_files(trace):
    """그 실행의 결과의 형식 · 결과 코드 — 펼친 스킬 가운데 결과의 형식을 가진 스킬의 것. 그런 스킬을 여럿 펼쳤으면 마지막 답의 이름과 가장 많이
    겹치는 형식(같으면 나중에 펼친 것) — 고칠 때 남의 스킬(검토 기준 같은)을 참고로 펼쳤다고 결과를 그 스킬의 형식으로 견주지 않게. 없으면 None(그러면 app/features의 것)."""
    found = []
    for name in dict.fromkeys(reversed(opened(trace))):          # 나중에 펼친 것부터, 한 번씩
        folder = skills()[name]['folder']
        if (A.ROOT / folder / FORMAT_FILE).is_file():
            found.append(folder)
    if not found:
        return None
    names = answer_names(trace) if len(found) > 1 else set()
    folder = max(found, key=lambda f: (len(names & {k for k, _ in (A.load_format(f'{f}/{FORMAT_FILE}') or ([], []))[0]}), -found.index(f)))
    code = f'{folder}/{RESULT_CODE}'
    return f'{folder}/{FORMAT_FILE}', code if (A.ROOT / code).is_file() else None
