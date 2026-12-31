"""이론 교재 한 벌(PPTX와 강사 대본)을 짓는다. 무엇을 어떤 차례로 하는지는 지침 「이론교재」, 무엇이 잘된 것인지는 「교재기준」 「새 교재를 만드는 방식」이 갖고, 여기에는 명령과 파일의 꼴만 있다.
  <py> 교재.py 시작 <벌 폴더> "제목"        빈 벌을 연다(아래 네 파일의 틀)
  <py> 교재.py 보기 <벌> [--장=3,5]        그림 장만 크롬으로 빨리 찍는다 → 나온것/미리/pNN.png, 칸을 넘친 글
  <py> 교재.py 짓기 <벌 …>                 PPTX → 진짜 파워포인트 그림(한 벌 1분쯤) → 여섯 장씩 모은 그림 → 넘친 글 · 잘린 줄 · 영어 풀네임 · 노트 · 시간 확인
  <py> 교재.py 윤문묶기 <벌>               나온것/윤문/에 보낼 글과 장 그림(부탁의 틀은 검사/의뢰/의뢰_이론교재윤문.md). 이어서 보낼 명령을 알려 준다
  <py> 교재.py 윤문대조 <벌>               돌아온 판을 장마다 맞대 본다 — 길이, 사라지거나 새로 생긴 숫자 · 영어, 화면 고침, 남기는 말
  <py> 교재.py 윤문받기 <벌>               나온것/윤문/판단.py대로 이야기.txt · 그림.py · 차례.py에 넣는다. 늘 넣기 전 판에서 다시 시작하니, 고침은 파일이 아니라 판단.py에 적고 다시 돌린다
  <py> 교재.py 내기 <나갈 폴더> <벌 …>     PPTX · 대본 · 한눈에 보는 그림 · 학생이_물으면.txt. 덜 된 벌이면 멈춘다
벌 = 폴더 하나(현장 교재처럼 공개하지 않는 것은 작업 폴더나 작업/_로컬/이론교재/에 둔다):
  차례.py     이름 · 과정 · 마디(맨 아래에 지금 어디쯤인지 보이는 이름들) · 표지(제목, 아이콘, 부제) · 장들((그림 이름, 마디 번호, 제목, 답 한 문장) …)
              · 맺음(제목, 이어서 할 일 한 줄 — 강사가 말을 마친 뒤 화면에 남는 마지막 장)
              · 듣는사람 · 사정(윤문에 보낼 때만 쓴다). 더 둘 수 있는 것: 기관 = 표지 맨 위의 이름(없으면 경남대학교 피지컬AI 사관학교) · 줄임말 = {'줄임말': '영어 풀네임'} · 말투견본 = ('이야기.txt 자리', 첫 장, 끝 장)
  이야기.txt  강사가 처음부터 끝까지 하는 말 한 편. `[그림 이름]` 줄이 화면이 바뀌는 자리다(맨 앞은 [표지], 맨 끝은 [맺음])
  그림.py     장마다 함수 하나. 이름이 차례.py의 그림 이름이고, 새틀.py(짜임) · 꼴.py(조각)로 그린다
  물으면.md   첫 문단은 값의 출처, `| 장 | 물음 | 답 |` 표는 화면의 값이 어디서 왔는지와 물으면 답할 말
  나온것/     도구가 만드는 것(다시 만들 수 있다)
판단.py: 말 = [(지금 글, 새 글)] · 안 = {장: [받지 않는 화면 글]} · 새로 = {장: {지금 글: 내가 정한 글}} · 더 = {장: [(지금 글, 새 글)]}(윤문이 짚지 않은 고침)
화면 글의 약속: ` / `는 줄바꿈, `**굵게**`는 파랑. 화면 글은 작은따옴표로 적는다(윤문받기가 그 글을 찾아 바꾼다). 말에는 빗금과 별표를 쓰지 않는다."""
import json
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
도구 = HERE.parent
ROOT = next(p for p in HERE.parents if (p / '.claude').is_dir())
견본 = (ROOT / '작업/_로컬/이론교재/1_온톨로지/이야기.txt', 2, 14)          # 사용자가 좋다고 한 대본(2026-12-31)
파일들 = ('차례.py', '이야기.txt', '그림.py')
풀네임 = {'LLM': 'Large Language Model', 'RAG': 'Retrieval-Augmented Generation', 'MCP': 'Model Context Protocol', 'SDD': 'Spec-Driven Development', 'DB': 'Database', 'BPMN': 'Business Process Model and Notation',
       'BDD': 'Behavior-Driven Development', 'TDD': 'Test-Driven Development', 'MVP': 'Minimum Viable Product', 'DLC': 'AI-Driven Development Life Cycle', 'AX': 'AI Transformation', 'EV': 'Electric Vehicle',
       'DMN': 'Decision Model and Notation', 'CSV': 'Comma-Separated Values', 'SHACL': 'Shapes Constraint Language', 'SQL': 'Structured Query Language', 'RDF': 'Resource Description Framework',
       'OWL': 'Web Ontology Language', 'SPARQL': 'SPARQL Protocol and RDF Query Language', 'MES': 'Manufacturing Execution System'}
풀지않음 = {'AI', 'SK', 'HD', 'DL', 'BT', 'GPT', 'SKILL', 'AGENTS', 'CLAUDE', 'CREATE', 'MATCH', 'RETURN', 'WHERE'}   # 다 아는 말 · 회사와 제품 이름 · 파일 이름 · 쿼리의 낱말


def 멈춤(말):
    raise SystemExit('멈춤: ' + 말)


# ── 벌 읽기 ───────────────────────────────────────────────────────────────
def 벌자리(길):
    p = Path(길).resolve()
    if not (p / '차례.py').is_file():
        멈춤(f'{p}에 차례.py가 없다 — 새 벌이면 `교재.py 시작 {길} "제목"`')
    return p


def 차례(벌):
    d = runpy.run_path(str(벌 / '차례.py'))
    for k in ('이름', '과정', '마디', '표지', '장들', '맺음'):
        if k not in d:
            멈춤(f'{벌.name}/차례.py에 {k}가 없다')
    return d


def 나눔(글):
    """`[이름]` 줄로 나눈 {이름: 글}과, `# 남기는 말` 아래의 글."""
    몸, *끝 = re.split(r'^#+ *남기는 말.*$', 글.replace('\r', ''), flags=re.M)
    s = re.split(r'^\[([^\]\n]+)\][ \t]*\n', 몸, flags=re.M)[1:]
    return {k: v.strip() for k, v in zip(s[::2], s[1::2])}, '\n'.join(끝).strip()


def 이야기(벌):
    p = 벌 / '이야기.txt'
    return 나눔(p.read_text(encoding='utf-8'))[0] if p.is_file() else None


def 원고쓰기(벌):
    """차례.py와 이야기.txt를 현장교재 빌더가 읽는 원고.json으로 잇는다. 이야기가 아직 없으면 화면만 먼저 볼 수 있게 자리표시를 넣는다(내기는 멈춘다)."""
    d, 말 = 차례(벌), 이야기(벌)
    이름들 = ['표지'] + [j[0] for j in d['장들']] + ['맺음']
    if 말 is not None and 이름들 != list(말):
        멈춤(f'{벌.name}: 차례.py와 이야기.txt의 장 차례가 다르다 — 먼저 어긋난 곳 {[(a, b) for a, b in zip(이름들, 말) if a != b][:2]}, 한쪽에만 있는 장 {sorted(set(이름들) ^ set(말))}')
    노트 = lambda k: [x.strip() for x in 말[k].split('\n') if x.strip()] if 말 else ['대본은 아직 쓰지 않았습니다. 화면을 먼저 확인하는 판입니다.']   # noqa: E731
    제, 아, 부 = d['표지']
    장들 = [{'꼴': '표지', '제목': 제, '과정': d['과정'], '아이콘': 아, '부제': 부, '노트': 노트('표지')} | ({'기관': d['기관']} if d.get('기관') else {})]
    장들 += [{'그림': g, '제목': t, '메시지': m, '마디': [list(d['마디']), n], '노트': 노트(g)} for g, n, t, m in d['장들']]
    장들 += [{**장들[0], '제목': d['맺음'][0], '과정': 제.replace(' / ', ' '), '부제': d['맺음'][1], '노트': 노트('맺음')}]          # 표지와 짝이 되는 같은 꼴
    (벌 / '원고.json').write_text(json.dumps({'이름': d['이름'], '장들': 장들}, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    return 장들


def _돌리기(이름, 벌, *나머지):
    """현장교재/의 도구를 이 벌로 돌린다(그 도구들은 벌을 제 폴더 아래 이름으로 찾는다)."""
    sys.path[:0] = [str(도구 / '현장교재'), str(HERE)]
    import 원고
    원고.HERE = Path(벌).parent
    sys.argv = [이름, Path(벌).name, *나머지]
    runpy.run_path(str(도구 / f'현장교재/{이름}.py'), run_name='__main__')


def 돌리기(이름, 벌, *나머지):
    r = subprocess.run([sys.executable, '-X', 'utf8', __file__, '_돌리기', 이름, str(벌), *map(str, 나머지)], capture_output=True, text=True, encoding='utf-8')
    if 'Traceback' in r.stderr:
        멈춤(f'{벌.name} {이름}\n{r.stderr[-2500:]}')
    return [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]


# ── 짓기와 확인 ─────────────────────────────────────────────────────────────
def 보기(벌, *나머지):
    벌 = 벌자리(벌); 원고쓰기(벌)
    print('\n'.join(돌리기('미리보기', 벌, 벌 / '나온것/미리', *나머지)), '\n그림', 벌 / '나온것/미리')


def 짓기(*벌들):
    나쁨 = 0
    for 벌 in map(벌자리, 벌들):          # 공용 빌더가 임시 폴더를 함께 써서 한 번에 하나씩 짓는다
        원고쓰기(벌)
        나온, p = 벌 / '나온것', 벌 / '나온것' / f'{벌.name}.pptx'
        p.unlink(missing_ok=True); shutil.rmtree(나온 / '그림', ignore_errors=True); 나온.mkdir(exist_ok=True)          # 앞서 지은 파일이 남아 성공처럼 보이지 않게
        줄 = 돌리기('짓기', 벌, p)
        넘친 = [l for l in 줄[1:] if '겹치거나 붙음' not in l]          # 붙음은 그림 위에 얹은 글까지 세는 후보라, 모은 그림에서 눈으로 가린다
        if not p.is_file():
            멈춤(f'{벌.name}: PPTX가 나오지 않았다\n' + '\n'.join(줄[-12:]))
        r = subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', str(도구 / '검사/파포검사.ps1'), str(p), str(나온 / '그림')], capture_output=True)
        파포 = (r.stdout + r.stderr).decode('cp949', 'replace').split('\n')
        print(f'\n■ {벌.name}\n' + '\n'.join(넘친 + [x.strip() for x in 파포 if x.strip()]))
        나쁨 += len(넘친) + bool(r.returncode) + 확인(벌)
        모음(나온)
    print('\n모은 그림은 나온것/모음_N.jpg — 0은 도구가 재는 것뿐이니 그림을 눈으로 본다. 걸린 것', 나쁨)
    return 나쁨


def 모음(나온):
    from PIL import Image
    for x in 나온.glob('모음_*.jpg'):
        x.unlink()
    g = sorted((나온 / '그림').glob('w*.png'))
    for k in range(0, len(g), 6):
        W = Image.new('RGB', (2 * 888 + 8, 3 * 503 + 8), '#777')
        for i, q in enumerate(g[k:k + 6]):
            W.paste(Image.open(q).convert('RGB').resize((880, 495)), (8 + (i % 2) * 888, 8 + (i // 2) * 503))
        W.save(나온 / f'모음_{k // 6 + 1}.jpg', quality=88)


def _글들(shapes):
    for s in shapes:
        if s.shape_type == 6:
            yield from _글들(s.shapes)
        elif s.has_text_frame:
            yield s.text_frame.text
        elif getattr(s, 'has_table', False) and s.has_table:
            yield from (c.text for r in s.table.rows for c in r.cells)


def 확인(벌):
    """구운 PPTX에서 노트가 이야기와 같은지, 줄임말이 처음 나오는 장에 풀네임이 함께 있는지(화면과 말을 따로), 말하면 몇 분인지."""
    from pptx import Presentation
    sys.path.insert(0, str(도구 / '촬영'))
    from 시간계산 import load_coef, script_seconds
    장들 = json.loads((벌 / '원고.json').read_text(encoding='utf-8'))['장들']
    S = list(Presentation(벌 / '나온것' / f'{벌.name}.pptx').slides)
    풀, 나쁨 = 풀네임 | 차례(벌).get('줄임말', {}), 0
    납 = lambda s: re.sub(r'\s+', '', s.replace('**', ''))   # noqa: E731
    다른 = [n for n, (s, j) in enumerate(zip(S, 장들, strict=True), 1) if 납(''.join(j['노트'])) not in 납(s.notes_slide.notes_text_frame.text)]
    if 다른:
        나쁨 += 1; print('노트가 이야기와 다른 장', 다른)
    for 곳, 뽑 in (('화면', lambda s: ' '.join(_글들(s.shapes))), ('말', lambda s: s.notes_slide.notes_text_frame.text)):
        본 = set()
        for n, s in enumerate(S, 1):
            글 = re.sub(r'\s+', ' ', 뽑(s))
            for w in sorted(set(re.findall(r'(?<![A-Za-z])[A-Z]{2,}(?![A-Za-z])', 글)) - 풀지않음 - 본):
                본.add(w)
                if 풀.get(w, '\0') not in 글:
                    나쁨 += 1; print(f'{n}장 {곳}: {w} —', f'「{풀[w]}」이 처음 나오는 장에 없다' if w in 풀 else '풀네임을 모른다(차례.py의 줄임말에 더한다)')
    r = script_seconds('\n\n'.join(f'## [SLIDE {n:02d}] 장\n' + '\n\n'.join(j['노트']) for n, j in enumerate(장들, 1)), load_coef())
    초 = [r[n][0] for n in sorted(r)]
    print(f'{len(S)}장 · {sum(len(" ".join(j["노트"])) for j in 장들):,}자 · 말로 {sum(초) / 60:.1f}분(긴 장 {max(초):.0f}초 · 짧은 장 {min(초):.0f}초)')
    return 나쁨


# ── 윤문 ────────────────────────────────────────────────────────────────
def 화면칸(벌):
    """지은 덱에서 장마다 화면에 적힌 글을 하나씩(제목 · 답 · 그림 속 글). 번호와 기호만 있는 것은 뺀다."""
    칸 = []
    for 장 in re.split(r'^## SLIDE \d+ — ', (벌 / '나온것' / f'덱_{벌.name}.md').read_text(encoding='utf-8'), flags=re.M)[1:]:
        m = re.search(r'^- 메시지: (.*)$', 장, flags=re.M)
        글 = [장.split('\n', 1)[0]] + ([m[1]] if m else [])
        for m in re.finditer(r'^  \d+\. (.*?) \| ?(.*?) \| [\d., -]+$', 장, flags=re.M):
            글 += [m[1].replace(' // ', ' / '), m[2]]
        칸.append(list(dict.fromkeys(x.strip() for x in 글 if re.search('[가-힣]', x))))
    return 칸


def 윤문묶기(벌):
    from PIL import Image
    벌 = 벌자리(벌); d, 말, 묶음 = 차례(벌), 이야기(벌), 벌 / '나온것/윤문'
    if (묶음 / '결과.md').exists():
        멈춤(f'{묶음}에 이미 받은 판이 있다 — 윤문은 편마다 한 번이다')
    if 말 is None or not d.get('듣는사람') or not d.get('사정'):
        멈춤('이야기.txt와 차례.py의 듣는사람 · 사정을 먼저 채운다')
    if [' '.join(j['노트']).split() for j in 원고쓰기(벌)] != [v.split() for v in 말.values()] or not (벌 / '나온것/그림/w01.png').exists():
        멈춤('지금 글로 `짓기`를 먼저 돌린다(장 그림이 함께 간다)')
    길, 첫, 끝 = d.get('말투견본', 견본)
    if not Path(길).is_file():
        멈춤(f'말투 견본 {길}이 없다 — 차례.py의 말투견본에 사용자가 좋다고 한 이야기.txt를 적는다')
    결 = list(나눔(Path(길).read_text(encoding='utf-8'))[0].values())[첫 - 1:끝]
    틀 = re.sub(r'<!--.*?-->\s*', '', (도구 / '검사/의뢰/의뢰_이론교재윤문.md').read_text(encoding='utf-8'), flags=re.S)
    길이 = sum(map(len, 말.values()))
    for k, v in {'듣는사람': d['듣는사람'], '사정': d['사정'], '길이': f'{round(길이, -2):,}', '분': str(round(길이 / 395))}.items():
        if '{' + k + '}' not in 틀:
            멈춤(f'의뢰_이론교재윤문.md에 {{{k}}} 칸이 없다')
        틀 = 틀.replace('{' + k + '}', v)
    글 = [틀, '\n# 붙인 자료: 말하는 결을 참고할 대본\n', '\n\n'.join(결), '\n# 다시 말해 줄 글\n']
    묶음.mkdir(parents=True, exist_ok=True)
    for n, ((k, v), 화) in enumerate(zip(말.items(), 화면칸(벌), strict=True), 1):
        im = Image.open(벌 / '나온것/그림' / f'w{n:02d}.png').convert('RGB')
        im.resize((1100, round(im.height * 1100 / im.width)), Image.LANCZOS).save(묶음 / f's-{n:02d}.jpg', quality=86)
        글 += [f'\n[{k}]', f'![{n}번째 화면](s-{n:02d}.jpg)', '화면 글', *('- ' + x for x in 화), '할 말', v]
    (묶음 / '보낸글.md').write_text('\n'.join(글), encoding='utf-8', newline='\n')
    print(벌.name, n, '장 · 말', f'{길이:,}자 · 보낼 글', f'{len(chr(10).join(글)):,}자\n보내기(저장소 루트에서, 5 ~ 15분이라 뒤에서): <py> workspace/강의제작/제작도구/검사/아스트라보내기.py "{묶음}" --글 보낸글.md --기다림')


def _돌아온(묶음):
    """장마다 (화면 고침 [(지금, 새)], 말)과 남기는 말."""
    d, 끝 = 나눔(re.sub(r'^\[그림 \d+: .*\]\n', '', (묶음 / '결과.md').read_text(encoding='utf-8'), flags=re.M)); o = {}
    for k, v in d.items():
        줄 = [l.strip() for l in v.split('\n') if l.strip()]
        고침 = [re.match(r'화면:\s*(.+?)\s*=>\s*(.+?)$', l) for l in 줄]
        o[k] = [(m[1], m[2]) for m in 고침 if m], '\n'.join(l for l in 줄 if not l.startswith('화면:'))
    return o, 끝


def _보낸(벌, 묶음, k='이야기.txt'):
    p = 묶음 / f'전_{k}'
    return (p if p.exists() else 벌 / k).read_text(encoding='utf-8')


def 윤문대조(벌):
    벌 = 벌자리(벌); 묶음 = 벌 / '나온것/윤문'; 전, 후끝 = 나눔(_보낸(벌, 묶음))[0], _돌아온(묶음); 후, 끝 = 후끝
    if list(전) != list(후):
        멈춤(f'장이 다르다 — 한쪽에만 있는 장 {sorted(set(전) ^ set(후))}')
    꺼 = lambda t: set(re.findall(r'[A-Za-z][A-Za-z0-9-]+(?: [A-Z][A-Za-z-]+)*|\d[\d,]*', t))   # noqa: E731
    for k, (화, 말) in 후.items():
        print(f'\n[{k}] {len(전[k])} → {len(말)}자 | 사라짐 {sorted(꺼(전[k]) - 꺼(말))} | 새로 {sorted(꺼(말) - 꺼(전[k]))}', *(f'  화면 {a} => {c}' for a, c in 화), sep='\n')
        print('  전:', 전[k].replace('\n', ' '), '\n  후:', 말.replace('\n', ' '))
    print('\n모두', sum(map(len, 전.values())), '→', sum(len(v[1]) for v in 후.values()), '\n\n# 남기는 말\n' + 끝)


def 윤문받기(벌):
    벌 = 벌자리(벌); 묶음 = 벌 / '나온것/윤문'
    if not (묶음 / '판단.py').is_file():
        멈춤(f'{묶음 / "판단.py"}가 없다 — 윤문대조를 읽고 말 · 안 · 새로 · 더를 정한다')
    판 = runpy.run_path(str(묶음 / '판단.py')); 안, 새로 = {k: list(v) for k, v in 판['안'].items()}, {k: dict(v) for k, v in 판['새로'].items()}
    for k in 파일들:
        if not (묶음 / f'전_{k}').exists():
            shutil.copyfile(벌 / k, 묶음 / f'전_{k}')
    글들 = {k: _보낸(벌, 묶음, k) for k in 파일들}
    후, _ = _돌아온(묶음); 못 = []
    if list(나눔(글들['이야기.txt'])[0]) != list(후) or not all(v[1] for v in 후.values()):
        멈춤('돌아온 판의 장이 보낸 판과 다르거나 말이 빈 장이 있다')
    말 = '\n\n'.join(f'[{k}]\n{v[1]}' for k, v in 후.items()) + '\n'
    for a, c in 판['말']:
        if 말.count(a) != 1:
            못.append(f'말에서 {말.count(a)}번 나옴: {a[:70]}')
        else:
            말 = 말.replace(a, c)

    def 바꿈(k, a, c):
        g = 글들['그림.py']; m = re.search(rf'^def {re.escape(k)}\(.*?(?=^def |\Z)', g, flags=re.M | re.S); 몸 = m[0] if m else ''
        if f"'{a}'" in 몸:
            글들['그림.py'] = g[:m.start()] + 몸.replace(f"'{a}'", f"'{c}'") + g[m.end():]
        elif 글들['차례.py'].count(a) == 1:
            글들['차례.py'] = 글들['차례.py'].replace(a, c)
        else:
            못.append(f'[{k}] 화면 글을 못 찾음: {a}'); return 0
        return 1
    받 = 안받 = 0
    for k, (화, _) in 후.items():
        for a, c in 화:
            if a in 안.get(k, []):
                안[k].remove(a); 안받 += 1
            else:
                받 += 바꿈(k, a, 새로.get(k, {}).pop(a, c))
    for k, L in 판['더'].items():
        for a, c in L:
            받 += 바꿈(k, a, c)
    남은 = {k: v for k, v in (안 | {f'{k}(새로)': v for k, v in 새로.items()}).items() if v}
    못 += [f'쓰이지 않은 판단 {남은}'] if 남은 else []
    if 못:
        멈춤('아무것도 넣지 않았다\n' + '\n'.join(못))
    for k, v in {**글들, '이야기.txt': 말}.items():
        (벌 / k).write_text(v, encoding='utf-8', newline='\n')
    print(벌.name, '화면 받음', 받, '· 안 받음', 안받, '· 말', len(말), '자 — 이어서 `짓기`')


# ── 내기 ────────────────────────────────────────────────────────────────
def 물음글(벌, 제목):
    """물으면.md를 강사가 읽을 글로. 실험 파일 이름 같은 제작 사정은 뺀다."""
    머리, 줄 = [], []
    for l in (벌 / '물으면.md').read_text(encoding='utf-8').splitlines():
        m = re.match(r'\| ([\d ·]+|-) \| (.*?) \| (.*) \|$', l)
        t = re.sub(r'\(`[^)]*`(, )?', '(', re.sub(r'\([^()]*`(?:실험|작업)/[^`]*`\)', '', m[3] if m else l)).replace('()', '').replace('`', '')
        if m:
            줄 += [('[그 밖에] ' if m[1] == '-' else f'[{m[1]}장] ') + m[2], '  ' + t, '']
        elif l.strip() and not l.startswith(('#', '|')):
            머리.append(t.strip())
    return ['', '=' * 8 + f' {제목} ' + '=' * 8, '', *머리, '', *줄]


def 내기(나갈, *벌들):
    나갈 = Path(나갈).resolve(); 나갈.mkdir(parents=True, exist_ok=True)
    물음 = ['학생이 물으면', '', '화면의 숫자가 어디서 나왔는지, 자주 나올 물음에 어떻게 답하면 되는지 적었습니다. 읽지 않고 두었다가 물으면 찾아보세요.', '']
    for 벌 in map(벌자리, 벌들):
        나온 = 벌 / '나온것'; p = 나온 / f'{벌.name}.pptx'
        if 이야기(벌) is None or not p.is_file() or p.stat().st_mtime < max((벌 / k).stat().st_mtime for k in 파일들):
            멈춤(f'{벌.name}: 이야기가 없거나 고친 뒤 짓지 않았다 — `짓기`를 먼저 돌린다')
        if 확인(벌):
            멈춤(f'{벌.name}: 위에 걸린 것을 먼저 고친다')
        장들, 이름 = json.loads((벌 / '원고.json').read_text(encoding='utf-8'))['장들'], 차례(벌)['이름']
        줄 = [이름, '']
        for i, j in enumerate(장들, 1):
            줄 += [f'[{i}장] ' + j['제목'].replace(' / ', ' '), '', *sum(([re.sub(r'\*\*', '', n), ''] for n in j['노트']), []), '']
        shutil.copy2(p, 나갈 / p.name)
        (나갈 / f'{벌.name}_대본.txt').write_text('\n'.join(줄), encoding='utf-8-sig', newline='\r\n')
        돌리기('한눈에', 벌, 나온 / '그림', 나갈 / f'{벌.name}_한눈에.jpg')
        물음 += 물음글(벌, 장들[0]['제목'].replace(' / ', ' '))
        print(' →', 나갈 / p.name)
    (나갈 / '학생이_물으면.txt').write_text('\n'.join(물음), encoding='utf-8-sig', newline='\r\n')


# ── 새 벌 ────────────────────────────────────────────────────────────────
빈차례 = '''"""{제목}. 말은 이야기.txt, 화면은 그림.py, 값의 출처는 물으면.md."""
이름 = '{제목}'
과정 = '이론'
마디 = ('○○이란', '구성', '쓰기')
표지 = ('{제목}', 'box, link, robot', '무엇을 배우는지 / 두 줄로')
장들 = (          # (그림 이름, 마디 번호, 제목, 답 한 문장)
    ('무엇', 1, '○○이란?', '**○○**(English Name)은 ~이다.'),
)
맺음 = ('감사합니다', '이제 실습에서 ○○을 직접 만듭니다')
듣는사람 = ''     # 윤문에 보낼 때, 반말로: 무엇까지 배웠고 무엇을 처음 배우나(「온톨로지까지 배웠고 에이전트는 처음 배워」)
사정 = ''         # 윤문에 보낼 때: 이 시간이 끝나면 무엇을 하나, 예시는 어느 세계 하나로 가나, 부르지 않을 이름
'''
빈그림 = '''"""{제목} — 화면. 핵심이 넓은 자리, 예시는 곁."""
from 새틀 import *   # noqa: F401,F403
from 새틀 import Fig


def 무엇(장):
    """핵심 셋이 넓은 왼쪽, 같은 줄의 예가 오른쪽."""
    f = Fig('무엇.svg')
    머리글(f, ((26, '○○에 담는 내용'), (826, '예: ')))
    줄셋(f, (('box', '첫째', '무엇인지 한 줄', '예시 하나'), ('link', '둘째', '무엇인지 한 줄', '예시 하나'), ('target', '셋째', '무엇인지 한 줄', '예시 하나')))
    return f.내림(4)
'''
빈이야기 = '''[표지]
오늘은 ○○을 배우겠습니다.

[무엇]
○○은 ~입니다.

[맺음]
○○ 이론은 여기까지입니다. 수고 많으셨습니다.
'''
빈물음 = '''# {제목} — 물으면 답할 말

(값의 출처 한 문단 — 무엇이 지은 자료이고, 무엇을 언제 어떻게 직접 재었는지)

| 장 | 물음 | 답 |
|---|---|---|
'''


def 시작(벌, 제목):
    벌 = Path(벌).resolve()
    if 벌.exists() and any(벌.iterdir()):
        멈춤(f'{벌}이 비어 있지 않다')
    벌.mkdir(parents=True, exist_ok=True)
    for k, v in (('차례.py', 빈차례), ('그림.py', 빈그림), ('이야기.txt', 빈이야기), ('물으면.md', 빈물음)):
        (벌 / k).write_text(v.replace('{제목}', 제목), encoding='utf-8', newline='\n')
    print(벌, '— 차례.py부터 채운다')


if __name__ == '__main__':
    일 = {f.__name__: f for f in (시작, 보기, 짓기, 윤문묶기, 윤문대조, 윤문받기, 내기, _돌리기)}
    if len(sys.argv) < 3 or sys.argv[1] not in 일:
        raise SystemExit(__doc__)
    sys.exit(bool(일[sys.argv[1]](*sys.argv[2:])))
