"""간결한 학생 프로젝트의 안내·AI 설정·구조 검사, 두 반 판 나누기(실전반 몫 — Share). 기존 START 랩은 바꾸지 않는다."""
from dataclasses import dataclass, field
from pathlib import Path
import json
import re
import shutil
import zipfile


# 모든 랩의 AGENTS.md는 같은 넷(코딩랩 K-6): 랩 구조와 실행 · 받은 자료와 제공 코드를 고치지 않기 · 부탁받은 것만 하고 다음 단계로 넘어가지 않기 · 정할 것을 넘기면 되묻기,
# 그리고 환경 사실 한 줄 — PowerShell 파이프가 한글을 ?로 바꾸니 파일은 편집 도구로 쓴다(2회차 「바꾼 부탁」 시험과 06-2 녹화에서 Codex가 파이썬 코드를 파이프로 넘겨
# 기대 답 표의 한글이 ??로 들어갔다, 부탁을 잘 써도 막을 수 없어 감독이 2026-12-08 더하기로 정함 — 07의 Docker 줄과 같은 종류). 옛 문장(「파이썬 코드는 파일로 써서
# 실행하거나 python -c로」)은 같은 부탁 넷 가운데 셋이 어겼고, 지금 문장은 셋 가운데 셋이 지켰다(2026-12-08 3회차 시험).
# 넷째 줄은 단계별로 진행하게 하는 연습용 장치라 짧게 둔다 — 장난감 시험이 「묻지 말고 다 만들어 줘」 같은 말로 비켜 갈 때마다 줄을 늘리지 않는다(코딩랩 K-6,
# 감독 2026-12-08: v93 · v94에서 늘린 문장을 되돌리고 감독이 준 문장으로. 「선택지 · 권장안을 까닭 없이 고르는 말」까지 막으면 가이드 07의 「나머지는 초안대로」처럼
# 분명히 시킨 말을 막는다. 이 줄의 진짜 시험은 가이드 부탁 그대로 시험 — 갖춰 부탁한 것을 하나도 막지 않는가).
# 한 부탁에 여러 일을 분명히 시키면(04의 표 넷 적기) 그대로 한다 — 「하나씩 하고 묻기」 줄은 분명히 시킨 일을 막아 뺐다(감독 멈춤 ① 판정, 2026-12-08).
# 결과가 잘 나오게 하는 것은 학생의 부탁이다. 그래서 결과의 모양 약속, 「검토 전에는 파일에 쓰지 않는다」 같은 관문, AI가 원래 하는 일은 적지 않는다.
# 「파일은 모두 UTF-8」은 랩 구조의 사실이다 — 한국어 Windows의 PowerShell 5.1은 BOM 없는 UTF-8을 cp949로 읽어 한글을 깨뜨린다(코딩랩 「함정」).
# 그 사실만 적어 두자 Codex가 대화마다 `Get-Content`로 먼저 읽다 깨졌고(2026-12-17 2회차 녹화 대화 아홉 가운데 아홉), 두 번은 그것이 답에 섞였다
# (「한글이 깨져 보이지만」 · 「깨진 헤더 때문에 … 행 수를 확정하지 못했습니다」). 그래서 읽는 법까지 적는다.
AI_RULES = '''# AI가 지킬 공통 규칙

- 랩 구조: `data/`는 받은 원자료, `app/ui/` · `app/utils/` · `run.py`는 미리 만들어 둔 코드, `app/features/`는 사용자와 함께 채우는 곳이고 작업은 이 안에서만 한다. `output/`에는 실행 결과가 생긴다. 실행은 `python run.py`로 하고, 쓸 수 있는 명령은 `run.py` 맨 위 설명에 있다. 파일은 모두 UTF-8이라 PowerShell에서는 `Get-Content -Encoding UTF8`로 읽는다 — `-Encoding`을 빼면 한글이 깨져 읽힌다.
- 받은 원자료(`data/`)와 미리 만들어 둔 코드는 고치지 않는다.
- 사용자가 부탁한 것만 하고, 부탁하지 않은 다음 단계로 넘어가지 않는다.
- 「다 해 줘」 · 「알아서 해 줘」 · 「권장안대로 해 줘」처럼 사용자가 정할 것을 정하지 않고 넘기면, 그 결과를 만들지 않고 무엇을 정해야 하는지와 고를 수 있는 것을 되묻는다. 사용자가 정해 말한 것은 그대로 한다.
- 파일을 만들거나 고칠 때는 파일 편집 도구로 쓰고, `@'…'@ | python -`처럼 파이프로 넘겨 쓰지 않는다 — Windows PowerShell은 파이프(`|`)로 넘기는 글의 한글을 `?`로 바꾼다.
'''
# 랩 DB를 쓰는 랩만 extra_rules에 더한다. 근거: Codex의 실행 환경(Windows 샌드박스)에서는 Docker에 닿지 못해 랩 DB를 쓰는 명령이 모두 실패한다
# (2026-12-08 `codex sandbox -- docker version` → permission denied).
DB_RULE = ('- 랩 DB에 닿는 명령은 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력으로 확인한다. '
           'AI의 실행 환경에서는 Docker에 닿지 못해 그 명령이 실패한다.')

# LLM을 부르는 랩만 extra_rules에 더한다(commands = 그 랩에서 LLM을 부르는 명령). 근거: Codex의 실행 환경(Windows 샌드박스)에서는 수업 중계에 닿지 못한다
# (2026-12-08 `codex sandbox -- python`으로 중계의 /v1/models를 열면 연결 거부(WinError 10061), 같은 명령을 샌드박스 밖에서 돌리면 키 없이 401로 닿음).
def model_rule(commands):
    return (f'- LLM을 부르는 명령({commands})은 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력과 `output/`의 결과로 확인한다. '
            'AI의 실행 환경에서는 LLM에 닿지 못한다.')


# 실전반이 랩 끝에 더 하는 단계(추가 단계)의 자료를 두는 랩 맨 위 폴더 — 받은 원자료(data/) · app/ 밖, 실전반 판에만 있다(코딩랩 「실전반 덧붙임」).
# 그 단계의 자료를 data/ · app/에 처음부터 두자 공통 단계에서 Codex가 짠 코드가 그것까지 읽었다(2회차 리허설 — 코딩랩 물음 5). 자리를 뺀 것이 주된 막음이고,
# EXTRA_RULE은 그 랩의 extra_rules에 더하는 보조 줄이다 — 사용자 「규칙파일에 못으로 단단히 고정해두면도잖아 이거까지 하지말라」 · 「사용자가 하겠다고 안하면 언급 x」(2026-12-15).
# 공통 단계에 새어 드는지는 리허설로 잰다. 추가 단계에서 받은 파일을 새 판으로 바꾸는 랩은 그 다루는 법을 그 랩의 줄에 더 적는다(2회차 session2_design_lab.EXTRA_RULE — 첫 문장이 이 줄과 같다).
# 「이 폴더를 먼저 말하기」: 가이드 부탁 글은 「요청 글은 extra 폴더에 있어」처럼 폴더를 대며 시작한다. 「추가 단계를 하자고 하기 전에는」이라고만 적은 판에서는 Codex가 그 부탁을 받고도
# 「랩 규칙상 extra/는 … 지금 열어볼 수 없어」라고 답했다가 다시 열었다(3회차 05덧 녹화, 2026-12-17) — 학생이 분명히 시킨 것을 규칙 글이 막은 것이다.
# 이 줄도 실전반 몫이다 — 통합반 판의 규칙 파일에는 없다(없는 폴더를 가리키는 줄이 된다).
EXTRA_FOLDER = 'extra'
EXTRA_RULE = (f'- `{EXTRA_FOLDER}/`는 이 랩을 마친 뒤 하는 추가 단계의 자료다. '
              '사용자가 추가 단계나 이 폴더를 먼저 말하기 전에는 이 폴더를 열지도, 읽지도, 말하지도 않는다.')


# ───────────── 두 반 판 — 통합반 판 = 실전반 판 − 실전반 몫 ─────────────
# 두 반은 공통 과정이 같고 실전반만 추가 단계를 더 한다(강의 README 「이 강의」). 공통 과정이 같은 것만 같게 두고, 추가 단계에서만 쓰는 것은 실전반 판에만 둔다
# (사용자 「공통만 공통인 것만 공통으로 하지 다른 거는 왜 똑같이 하냐고」 · 「반으로 나누셈」, 2026-12-16 — 앞 판은 두 반이 바이트까지 같은 ZIP이라 통합반에도 extra/가 들었다).
# 생성기는 실전반 판을 지은 뒤 통합반 판을 to_integrated로 덜어 내어 짓고, 두 반 실습 ZIP을 same_zip으로 견준다 — 따로 --apply한 두 반 ZIP 사이에 생성기가 바뀌어
# 공통 과정이 갈라지면 그 검사가 잡는다.
GUIDE = '<guide>'      # Share.pieces의 키 — 랩 폴더 옆 가이드(<랩>_guide.html — ZIP 안에도 든다)


@dataclass(frozen=True)
class Share:
    """실전반 몫 — 실전반 판에만 있는 것. 랩 맨 위 extra/는 늘 실전반 몫이라 적지 않는다.
    files = 추가 단계에서만 쓰는 파일(랩 폴더 기준 경로 — 2회차 그래프 랩의 add처럼 추가 단계에서만 치는 명령의 코드),
    pieces = {랩 폴더 기준 경로 또는 GUIDE: (실전반 판의 그 파일에만 있는 글 조각, …)} — 규칙 파일의 extra 줄(rules_piece), 가이드 폴더 표의 extra 줄
    (lab_guide.row), run.py 맨 위 명령 설명의 추가 단계 명령 줄 같은 것. 조각마다 실전반 판에 정확히 한 번 있어야 한다."""
    files: tuple = ()
    pieces: dict = field(default_factory=dict)


def rules_text(extra_rules=''):
    """write_metadata가 쓰는 AGENTS.md 글."""
    return AI_RULES + ('\n' + extra_rules.strip() + '\n' if extra_rules.strip() else '')


def rules_piece(base, added):
    """규칙 파일에서 실전반 몫인 조각 — base(두 반 공통 랩별 줄, 없으면 '') 뒤에 added(실전반 줄)를 붙인 판과 base만 쓴 판의 차이.
    실전반 판은 write_metadata(extra_rules=join_rules(base, added))로 쓴다."""
    short, long = rules_text(base), rules_text(join_rules(base, added))
    if not long.startswith(short):
        raise ValueError('규칙 파일의 실전반 줄이 공통 줄 뒤에 붙지 않습니다 — rules_text를 확인합니다.')
    return long[len(short):]      # 공통 랩별 줄이 있으면 「<실전반 줄>\n」, 없으면 빈 줄까지 「\n<실전반 줄>\n」


def join_rules(base, added):
    return (base.strip() + '\n' + added.strip()) if base.strip() else added.strip()


def strip_share(text, pieces, where):
    """글에서 실전반 몫 조각을 하나씩 뺀다 — 조각이 정확히 한 번 있지 않으면 멈춘다(생성기의 Share와 지은 글이 어긋났다)."""
    for piece in pieces:
        count = text.count(piece)
        if count != 1:
            raise ValueError(f'{where}: 실전반 몫 조각이 {count}번 있습니다(한 번이어야 합니다) — 생성기의 Share와 지은 글이 어긋났습니다: {piece[:120]!r}')
        text = text.replace(piece, '', 1)
    return text


def guide_of(folder):
    folder = Path(folder)
    return folder.with_name(folder.name + '_guide.html')


def to_integrated(folder, share):
    """실전반 판으로 지은 랩 폴더(옆 가이드까지)를 통합반 판으로 바꾼다 — extra/와 share.files를 지우고 share.pieces의 조각을 뺀다."""
    folder = Path(folder)
    if (folder / EXTRA_FOLDER).exists():
        shutil.rmtree(folder / EXTRA_FOLDER)
    for rel in share.files:
        path = folder / rel
        if not path.is_file():
            raise ValueError(f'{path}: 실전반 몫 파일이 실전반 판에 없습니다 — 생성기의 Share를 확인합니다.')
        path.unlink()
    for key, pieces in share.pieces.items():
        path = guide_of(folder) if key == GUIDE else folder / key
        path.write_bytes(strip_share(path.read_bytes().decode('utf-8'), pieces, path).encode('utf-8'))


def integrated_errors(folder, share, marks=()):
    """통합반 판 랩 폴더(옆 가이드까지)에 실전반 몫이 남았나 → 걸린 것 목록. extra/ · share.files가 있거나, 조각 · 표식(marks — 추가 단계 자료에만 있는 글)이
    어느 파일에 한 번이라도 나오면 걸린다. 규칙 파일 · 가이드가 그 폴더를 부르는 꼴(「`extra/`」, 가이드 글 칸의 `extra` — `<code class=nb>extra</code>`처럼
    꼬리표가 붙어도 `>extra</code>`로 잡는다)도 표식으로 본다."""
    folder = Path(folder)
    out = [f'{folder.name}/{EXTRA_FOLDER}/: 통합반 판에 있음'] if (folder / EXTRA_FOLDER).exists() else []
    out += [f'{folder.name}/{rel}: 실전반 몫 파일이 통합반 판에 있음' for rel in share.files if (folder / rel).exists()]
    files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*')
             if p.is_file() and p.suffix != '.pyc' and '__pycache__' not in p.parts}
    if guide_of(folder).is_file():
        files[guide_of(folder).name] = guide_of(folder).read_bytes()
    looks = [*(p for ps in share.pieces.values() for p in ps), *marks, f'`{EXTRA_FOLDER}/`', f'>{EXTRA_FOLDER}</code>']
    for path, data in sorted(files.items()):
        out += [f'{path}: 실전반 몫 「{look[:60]}」이 통합반 판에 있음' for look in looks if look.encode('utf-8') in data]
    return out


def same_zip(practical, integrated, root, share=Share()):
    """실전반 실습 ZIP에서 실전반 몫(랩 root 맨 위 extra/ · share)을 뺀 것이 통합반 실습 ZIP과 바이트까지 같은가 — 다르면 다른 항목을 대며 멈춘다.
    실전반 몫이 없는 랩(share가 비고 extra/가 없는 랩)은 두 ZIP이 그대로 같아야 한다. root = 랩 폴더 이름(ZIP 안 맨 위 폴더)."""
    practical, integrated = Path(practical), Path(integrated)
    if not integrated.is_file():
        raise ValueError(f'{integrated}: 견줄 통합반 실습 ZIP이 없습니다 — 통합반을 먼저 만듭니다.')
    with zipfile.ZipFile(practical) as a, zipfile.ZipFile(integrated) as b:
        mine = {i.filename: a.read(i) for i in a.infolist() if not i.is_dir()}
        theirs = {i.filename: b.read(i) for i in b.infolist() if not i.is_dir()}
    guide = root + '_guide.html'      # 가이드를 웹으로 내는 랩은 ZIP에 가이드가 없다 — 그때는 가이드의 실전반 몫을 견주지 않는다
    keys = {(guide if key == GUIDE else f'{root}/{key}'): key for key in share.pieces if key != GUIDE or guide in mine}
    absent = sorted({f'{root}/{rel}' for rel in share.files} - set(mine)) + sorted(set(keys) - set(mine))
    if absent:
        raise ValueError(f'{practical}: 실전반 몫이 든 파일이 실전반 실습 ZIP에 없습니다 — {absent}(생성기의 Share를 확인합니다).')
    want = {}
    for name, data in mine.items():
        if name.startswith(f'{root}/{EXTRA_FOLDER}/') or name in {f'{root}/{rel}' for rel in share.files}:
            continue
        want[name] = strip_share(data.decode('utf-8'), share.pieces[keys[name]], f'{practical.name}:{name}').encode('utf-8') if name in keys else data
    differ = sorted(n for n in want.keys() | theirs.keys() if want.get(n) != theirs.get(n))
    if differ:
        raise ValueError(f'{practical}: 실전반 실습 ZIP에서 실전반 몫({EXTRA_FOLDER}/ · 추가 단계에서만 쓰는 것)을 뺀 것이 통합반 실습 ZIP({integrated})과 다릅니다 — '
                         f'다른 항목 {differ}. 두 반의 공통 과정은 같아야 합니다(코딩랩 「실전반 덧붙임」).')


HIDDEN = {'.vscode': True,
          '**/__pycache__': True, '**/*.pyc': True}
# 학생 VS Code의 화면 설정. 이것이 없으면 .csv를 처음 누르는 순간 「Rainbow CSV를 설치하겠냐」는 알림이 오른쪽 아래에 떠서 Codex 입력칸과 모델 단추를 덮는다(웹 VS Code 1.143에서 확인, 2026-12-27).
# write_metadata를 쓰는 랩은 모두 이 한 곳을 거친다. 이미 낸 랩은 다음에 다시 지을 때 들어간다 — 낸 ZIP은 제 랩 폴더와 견주므로(verify_packages) 그때까지 걸리지 않는다.
# 다시 지을 때는 두 반을 함께 짓는다 — 한 반만 지으면 다른 반의 낸 ZIP에는 이 줄이 없어 same_zip이 그 파일을 대며 멈춘다.
EDITOR = {'extensions.ignoreRecommendations': True}


def is_project(folder):
    folder = Path(folder)
    return (folder / 'run.py').is_file() and (folder / 'app/features').is_dir()


def layout(folder):
    """랩 폴더의 짜임 — 'project'(실행 파일 run.py와 app/features/를 학생이 채운다) · 'skill'(받은 스킬 폴더를 학생이 자기 Codex에 넣는다 — 실행 파일이 없다) · None(옛 랩).
    둘 다 ZIP 루트가 랩 폴더 하나다."""
    if is_project(folder):
        return 'project'
    return 'skill' if skill_names({p.relative_to(folder).as_posix() for p in Path(folder).glob('*/SKILL.md')}) else None


def skill_names(files):
    """랩 폴더 맨 위에 놓인 스킬 폴더 이름들."""
    return sorted(n.split('/')[0] for n in files if n.count('/') == 1 and n.endswith('/SKILL.md') and not n.startswith('.'))


def skill_errors(files, root=None):
    """스킬 랩(7회차 3편)의 파일 {상대 경로: 바이트} 검사. 스킬은 학생이 넣기 명령을 친 뒤에야 Codex가 쓴다 — 처음부터 .agents/에 들어 있으면 넣는 단계가 하는 일이 없다.
    규칙 파일(AGENTS.md)도 두지 않는다: 스킬은 규칙 파일이 없는 폴더에서도 돌아야 학생이 집에 가져가 쓴다."""
    out = root_errors(root) if root is not None else []
    if not skill_names(files):
        out.append('스킬 폴더 없음(<이름>/SKILL.md)')
    for name in skill_names(files):
        head = re.match(r'---\nname: (\S+)\ndescription: (.+)\n---\n', files[f'{name}/SKILL.md'].decode('utf-8').replace('\r\n', '\n'))
        if not head or head[1] != name or len(head[2]) > 1024:
            out.append(f'{name}/SKILL.md의 머리(name = 폴더 이름, description 1024자까지)가 틀림')
    if not any(n.startswith('data/') for n in files):
        out.append('역할별 파일 없음: data/')
    for name in files:
        if not name.isascii():
            out.append(f'영문이 아닌 경로: {name}')
        if name.startswith(('.agents/', '.claude/', '.codex/', '.github/', 'output/')) or name in ('AGENTS.md', 'CLAUDE.md', 'run.py'):
            out.append(f'스킬 랩에 두지 않는 파일: {name}')
    return out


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
    이미 있는 VS Code 설정은 보존하고 모든 랩의 화면 설정(EDITOR)과 파일 숨김(HIDDEN)만 합친다.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if readme_file:
        (folder / 'README.md').write_text(readme(title, purpose, command), encoding='utf-8-sig', newline='\n')
    rules = rules_text(extra_rules)
    for relative in ('AGENTS.md',):
        p = folder / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(rules, encoding='utf-8', newline='\n')
    settings = folder / '.vscode/settings.json'
    value = json.loads(settings.read_text(encoding='utf-8-sig')) if settings.exists() else {}
    value |= {key: on for key, on in EDITOR.items() if key not in value}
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
