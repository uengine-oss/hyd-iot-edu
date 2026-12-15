"""간결한 학생 프로젝트의 안내·AI 설정·구조 검사. 기존 START 랩은 바꾸지 않는다."""
from pathlib import Path
import json
import re


# 모든 랩의 AGENTS.md는 같은 넷(코딩랩 K-6): 랩 구조와 실행 · 받은 자료와 제공 코드를 고치지 않기 · 부탁받은 것만 하고 다음 단계로 넘어가지 않기 · 정할 것을 넘기면 되묻기,
# 그리고 환경 사실 한 줄 — PowerShell 파이프가 한글을 ?로 바꾸니 파일은 편집 도구로 쓴다(2회차 「바꾼 부탁」 시험과 06-2 녹화에서 Codex가 파이썬 코드를 파이프로 넘겨
# 기대 답 표의 한글이 ??로 들어갔다, 부탁을 잘 써도 막을 수 없어 감독이 2026-12-08 더하기로 정함 — 07의 Docker 줄과 같은 종류). 옛 문장(「파이썬 코드는 파일로 써서
# 실행하거나 python -c로」)은 같은 부탁 넷 가운데 셋이 어겼고, 지금 문장은 셋 가운데 셋이 지켰다(3회차 시험 `작업/2026-12-08_통합3-실습-다시짜기/판정/파이프규칙_시험/`).
# 넷째 줄은 단계별로 진행하게 하는 연습용 장치라 짧게 둔다 — 장난감 시험이 「묻지 말고 다 만들어 줘」 같은 말로 비켜 갈 때마다 줄을 늘리지 않는다(코딩랩 K-6,
# 감독 2026-12-08: v93 · v94에서 늘린 문장을 되돌리고 감독이 준 문장으로. 「선택지 · 권장안을 까닭 없이 고르는 말」까지 막으면 가이드 07의 「나머지는 초안대로」처럼
# 분명히 시킨 말을 막는다. 이 줄의 진짜 시험은 가이드 부탁 그대로 시험 — 갖춰 부탁한 것을 하나도 막지 않는가).
# 한 부탁에 여러 일을 분명히 시키면(04의 표 넷 적기) 그대로 한다 — 「하나씩 하고 묻기」 줄은 분명히 시킨 일을 막아 뺐다(감독 멈춤 ① 판정, 2026-12-08).
# 결과가 잘 나오게 하는 것은 학생의 부탁이다. 그래서 결과의 모양 약속, 「검토 전에는 파일에 쓰지 않는다」 같은 관문, AI가 원래 하는 일은 적지 않는다.
# 「파일은 모두 UTF-8」은 랩 구조의 사실이다 — 한국어 Windows의 PowerShell 5.1은 BOM 없는 UTF-8을 cp949로 읽어 한글을 깨뜨린다(코딩랩 「함정」).
AI_RULES = '''# AI가 지킬 공통 규칙

- 랩 구조: `data/`는 받은 원자료, `app/ui/` · `app/utils/` · `run.py`는 미리 만들어 둔 코드, `app/features/`는 사용자와 함께 채우는 곳이고 작업은 이 안에서만 한다. `output/`에는 실행 결과가 생긴다. 실행은 `python run.py`로 하고, 쓸 수 있는 명령은 `run.py` 맨 위 설명에 있다. 파일은 모두 UTF-8이다.
- 받은 원자료(`data/`)와 미리 만들어 둔 코드는 고치지 않는다.
- 사용자가 부탁한 것만 하고, 부탁하지 않은 다음 단계로 넘어가지 않는다.
- 「다 해 줘」 · 「알아서 해 줘」 · 「권장안대로 해 줘」처럼 사용자가 정할 것을 정하지 않고 넘기면, 그 결과를 만들지 않고 무엇을 정해야 하는지와 고를 수 있는 것을 되묻는다. 사용자가 정해 말한 것은 그대로 한다.
- 파일을 만들거나 고칠 때는 파일 편집 도구로 쓰고, `@'…'@ | python -`처럼 파이프로 넘겨 쓰지 않는다 — Windows PowerShell은 파이프(`|`)로 넘기는 글의 한글을 `?`로 바꾼다.
'''
# 랩 DB를 쓰는 랩만 extra_rules에 더한다. 근거: Codex의 실행 환경(Windows 샌드박스)에서는 Docker에 닿지 못해 랩 DB를 쓰는 명령이 모두 실패한다
# (2026-12-08 `codex sandbox -- docker version` → permission denied, 작업/2026-12-07_통합2-설계랩-다시짜기/판정/근거_샌드박스_docker_v85.log).
DB_RULE = ('- 랩 DB에 닿는 명령은 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력으로 확인한다. '
           'AI의 실행 환경에서는 Docker에 닿지 못해 그 명령이 실패한다.')

# LLM을 부르는 랩만 extra_rules에 더한다(commands = 그 랩에서 LLM을 부르는 명령). 근거: Codex의 실행 환경(Windows 샌드박스)에서는 수업 중계에 닿지 못한다
# (2026-12-08 `codex sandbox -- python`으로 중계의 /v1/models를 열면 연결 거부(WinError 10061), 같은 명령을 샌드박스 밖에서 돌리면 키 없이 401로 닿음).
def model_rule(commands):
    return (f'- LLM을 부르는 명령({commands})은 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력과 `output/`의 결과로 확인한다. '
            'AI의 실행 환경에서는 LLM에 닿지 못한다.')


# 실전반이 랩 끝에 더 하는 단계(추가 단계)의 자료를 두는 랩 맨 위 폴더 — 받은 원자료(data/) · app/ 밖. 두 반이 바이트까지 같은 실습 ZIP을 받으니 통합반 폴더에도 있다(코딩랩 「실전반 덧붙임」).
# 그 단계의 자료를 data/ · app/에 처음부터 두자 공통 단계에서 Codex가 짠 코드가 그것까지 읽었다(2회차 리허설 — 코딩랩 물음 5). 자리를 뺀 것이 주된 막음이고,
# EXTRA_RULE은 그 랩의 extra_rules에 더하는 보조 줄이다 — 사용자 「규칙파일에 못으로 단단히 고정해두면도잖아 이거까지 하지말라」 · 「사용자가 하겠다고 안하면 언급 x」(2026-12-15).
# 공통 단계에 새어 드는지는 리허설로 잰다. 추가 단계에서 받은 파일을 새 판으로 바꾸는 랩은 그 다루는 법을 그 랩의 줄에 더 적는다(2회차 session2_design_lab.EXTRA_RULE — 첫 문장이 이 줄과 같다).
EXTRA_FOLDER = 'extra'
EXTRA_RULE = (f'- `{EXTRA_FOLDER}/`는 이 랩을 마친 뒤 하는 추가 단계의 자료다. '
              '사용자가 추가 단계를 하자고 하기 전에는 이 폴더를 열지도, 읽지도, 말하지도 않는다.')


HIDDEN = {'.vscode': True,
          '**/__pycache__': True, '**/*.pyc': True}


def is_project(folder):
    folder = Path(folder)
    return (folder / 'run.py').is_file() and (folder / 'app/features').is_dir()


def readme(title, purpose, command='python run.py'):
    return (f'# {title}\n\n{purpose}\n\n'
            '```text\n'
            'data/           실습 자료\n'
            'app/features/   AI와 구현할 핵심 기능\n'
            'app/ui/         결과 화면 — 제공\n'
            'app/utils/      공통 처리 — 제공\n'
            'output/         실행 후 생기는 결과\n'
            'AGENTS.md       AI가 지킬 공통 규칙\n'
            '```\n\n'
            + ('실행:\n\n```text\n' + command.strip() + '\n```\n' if '\n' in command.strip() else f'실행: `{command}`\n'))


def write_metadata(folder, title, purpose, command='python run.py', extra_rules='', readme_file=True):
    """AGENTS는 보이며 도구별 설정·캐시만 숨긴다.

    readme_file=False — 랩 폴더에 규칙 · 입력 · 로직 · 실행 파일만 두고 학생 안내는 바깥 가이드 하나가 맡는 랩(코딩랩 K-5).
    아직 다시 만들지 않은 랩의 생성기는 기본값으로 README 하나를 쓴다(남은일 「랩 폴더의 md 정리」).
    extra_rules는 두지 않는 것이 기본이다. 둘 때는 없으면 학생이 막히거나 랩이 깨진다는 시험 근거가 있는 줄만 받는다(코딩랩 K-6). 정답·단계표·꼴 약속·제작 지시는 넣지 않는다.
    이미 있는 VS Code 설정은 보존하고 이 프로젝트의 파일 숨김만 합친다.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if readme_file:
        (folder / 'README.md').write_text(readme(title, purpose, command), encoding='utf-8-sig', newline='\n')
    rules = AI_RULES + ('\n' + extra_rules.strip() + '\n' if extra_rules.strip() else '')
    for relative in ('AGENTS.md',):
        p = folder / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(rules, encoding='utf-8', newline='\n')
    settings = folder / '.vscode/settings.json'
    value = json.loads(settings.read_text(encoding='utf-8-sig')) if settings.exists() else {}
    value['files.exclude'] = value.get('files.exclude', {}) | HIDDEN
    value['files.exclude'].pop('AGENTS.md', None)
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def root_errors(name):
    return [] if re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', name) else [f'프로젝트 폴더는 영문 kebab-case여야 함: {name}']


def errors(files, root=None):
    """프로젝트 안 상대 경로→바이트. ZIP과 원본에 같은 검사를 적용한다."""
    out = root_errors(root) if root is not None else []
    for name in ('run.py', 'AGENTS.md'):   # README는 두지 않아도 된다(코딩랩 K-5) — 둔 랩은 아래에서 루트 하나만 받는다
        if name not in files:
            out.append(f'프로젝트 필수 파일 없음: {name}')
    for prefix in ('data/', 'app/features/', 'app/ui/', 'app/utils/'):
        if not any(n.startswith(prefix) for n in files):
            out.append(f'역할별 파일 없음: {prefix}')
    for name in files:
        p = Path(name)
        if not name.isascii():
            out.append(f'영문이 아닌 경로: {name}')
        if p.name == 'README.md' and name != 'README.md':
            out.append(f'중복 학생 안내: {name}')
        if p.name in ('START.md', '준비_안내.md', 'CLAUDE.md'):
            out.append(f'이전 안내·규칙 사본: {name}')
        if name.startswith(('.claude/', '.github/')):
            out.append(f'사용하지 않는 AI 도구 설정: {name}')
        if name.startswith('output/'):
            out.append(f'시작본에 실행 결과 포함: {name}')
    return out
