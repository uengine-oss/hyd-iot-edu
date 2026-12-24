"""노트와 화면 글을 윤문에 보낼 묶음을 만들고, 돌아온 글을 원고에 되넣는다.
벌마다 다른 것(듣는 사람의 사정 · 말투 본보기 · 앞뒤 수업)은 <벌>/윤문.json이 갖는다.
쓰는 법:
  <py> 윤문묶음.py 묶기 <벌> <묶음 폴더> <장 그림 폴더(wNN.png)>   → 묶음 폴더에 보낸글.md 와 그림. 보내기: 저장소 루트에서 아스트라보내기.py <묶음 폴더> --글 보낸글.md --기다림
  <py> 윤문묶음.py 넣기 <벌> <묶음 폴더> [--쓰기] [--결과=<파일>]  → 묶음 폴더의 결과.md 를 원고.json 에 맞춰 본다. --쓰기면 되넣는다.
노트가 빠진 장, 그림의 번호가 달라진 장, 노트 안의 빗금이 하나라도 있으면 쓰지 않고 멈춘다. 화면 글이 길어진 줄은 알리기만 하니 점검.py로 넘침을 본다."""
import json
import re
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 원고 as 원고틀  # noqa: E402
import 글펼치기  # noqa: E402
ROOT = next(p for p in HERE.parents if (p / '.claude/skills/hyd-course-deck').is_dir())
대본 = ROOT / 'workspace/강의제작/산출물/통합반/이론'
할일, 벌, 묶음 = sys.argv[1], sys.argv[2], Path(sys.argv[3])
맥락 = json.loads((원고틀.자리(벌) / '윤문.json').read_text(encoding='utf-8'))

부탁 = '''AI가 쓴 이 글을 사람이 쓴 것처럼 더 자연스럽게 다듬어줘.

이 글은 현장 수업에서 쓰는 교재야. 장마다 두 가지가 있어. 화면 글은 강사와 학생이 함께 보는 글이고, 노트는 강사가 그 장을 띄워 놓고 하는 말이야. 그림에는 남색 번호가 찍혀 있고, 노트의 [1] [2]는 그 번호를 짚으면서 하는 말이야. 이 교재를 오늘 처음 받은 강사가 노트를 그대로 읽으면 수업이 되고, 노트 없이 화면만 봐도 무엇을 설명할지 알 수 있어야 해.

노트는 장마다 끊어 하는 설명이 아니라, 처음부터 끝까지 쉬지 않고 이어 가는 하나의 이야기여야 해. 앞 장에서 생긴 물음을 다음 장이 받아서 답하고, 처음에 던진 질문이 끝에서 풀려. 장이 바뀌는 자리도 말이 끊기지 않게 해 줘.

듣는 사람은 코딩을 배운 적이 거의 없는 학생이야. 온라인 영상으로 이 내용을 한 번 듣고 왔고, 현장에서는 원리만 다시 짚은 다음 바로 실습해. 그래서 이야기를 길게 끌지 않고 원리를 바로 말해.

바라는 건 반에서 가장 못 따라오는 학생도 강사 말을 한 번 듣고 끝까지 따라오는 거야. 앞에 서서 학생 얼굴을 보며 하는 말처럼 들려야 해. 만든 사람이 소리 내 읽어 보니 아직 거기에 못 미친대. 그러니 봐주지 말고, 문장 하나 낱말 하나까지 처음 듣는 사람의 귀로 의심해 줘. 여기 적지 않은 것이라도 걸리는 게 있으면 다 잡아서 직접 고쳐 줘. 문장째 빼도, 순서를 바꿔도, 새로 써도 돼. 다 고쳤으면 고친 글을 처음부터 다시 들어 보고, 또 걸리는 데를 고쳐 줘.

무엇을 빼고 무엇을 넣을지는 정해 주지 않을게. 모든 문장에 같은 기준을 대지도 말아 줘. 같은 말도 어떤 자리에서는 꼭 필요하고 어떤 자리에서는 군더더기야. 앞뒤 장과 그 장의 그림을 먼저 보고, 듣는 사람이 지금 무엇을 알고 무엇을 하는 중인지 이해한 다음 그 자리에 맞게 판단해 줘.

바꾸지 않는 건 넷이야.
- 이 과정에서 배운 이름은 그대로 둬. 배운 이름을 쉬운 말로 바꿔 부르면 학생에게는 처음 듣는 말이 돼.
- 노트의 번호는 그림의 번호와 짝이야. 번호를 빼거나 새로 만들지 말고, 번호마다 하는 말은 그 번호의 그림에서 벗어나지 않게 해 줘.
- 화면 글은 그림 속 정해진 자리에 들어가 있어서, 지금보다 길어지면 넘쳐. 「 / 」와 「 // 」는 그 자리에서 줄을 바꾼다는 표시고, **두 별표** 사이는 파란 글씨야. 노트는 길이가 달라져도 괜찮아.
- 사실(값 · 이름 · 동작)은 바꾸지 마. 붙인 자료로 알 수 없는 까닭은 지어 넣지 말고 맨 끝에 적어 줘.
말로는 고칠 수 없는 데 — 그림이 말과 어긋나거나 학생을 헷갈리게 하는 곳, 없어도 될 장, 미심쩍은 사실 — 만 맨 끝에 `# 남기는 말` 아래에 장 번호와 까닭을 적어 줘.

{사정}

말투 본보기(사용자가 좋다고 한 온라인 강의 대본)는 아래 「붙인 자료」에 있어. 문장을 잇는 법과 끝맺음을 이 말투에 맞춰 줘. 현장은 온라인보다 짧게 말하니, 본보기의 길이나 이야기까지 따라 하지는 마.

돌려줄 때는 장마다 이렇게 적어 줘.
## 4장
### 화면
[열쇠] 고친 화면 글      ← 고친 줄만. 고친 게 없으면 이 칸을 빼도 돼
### 노트
그 장의 노트 전체        ← 고치지 않은 장도 노트는 전부. 문단은 줄을 바꿔 나누고, 노트에는 빗금(/)을 쓰지 말아 줘
'''
def 말만(파일, 부터, 까지):
    """대본에서 그 장들의 말만(표시 줄은 뺀다)."""
    s = (대본 / 파일).read_text(encoding='utf-8')
    out, 켬 = [], False
    for ln in s.splitlines():
        m = re.match(r'## \[SLIDE (\d+)', ln)
        if m:
            켬 = 부터 <= int(m[1]) <= 까지
            if 켬:
                out.append('\n' + ln)
            continue
        if ln.startswith('# '):
            켬 = False
        if 켬 and ln.strip() and not ln.startswith(('>', '---', '|')):
            out.append(ln)
    assert out, 파일
    return '\n'.join(out)


번호들 = lambda 문단들: re.findall(r'\[(\d)\]', ' '.join(문단들))      # noqa: E731


def 묶기(그림폴더):
    from PIL import Image
    묶음.mkdir(parents=True, exist_ok=True)
    assert not (묶음 / '결과.md').exists(), '이미 받은 판이 있다 — 같은 판을 다시 보내지 않는다'
    글 = [부탁.replace('{사정}', 맥락['사정']), '\n# 붙인 자료: 말투 본보기\n']
    for 이름, *자리 in 맥락['본보기']:
        글.append(f'\n## {이름}\n' + 말만(*자리))
    for 다른, 까지, 설명 in 맥락['앞뒤']:
        글.append(f'\n# 붙인 자료: {설명} — 무엇을 배웠고 어떤 이름을 쓰는지 보는 자료야. 다듬을 글이 아니야\n')
        글 += ['\n'.join([f'\n[{n}번째 장]', *장['노트']]) for n, 장 in enumerate(원고틀.읽기(다른).장들, 1) if n <= 까지]
    글.append('\n# 다듬을 글\n')
    for n, 장, 줄 in 글펼치기.줄들(원고틀.읽기(벌).장들):
        im = Image.open(Path(그림폴더) / f'w{n:02d}.png').convert('RGB')
        im.resize((1100, round(im.height * 1100 / im.width)), Image.LANCZOS).save(묶음 / f's-{n:02d}.jpg', quality=88)
        글 += [f'\n## {n}장', f'![{n}장 화면](s-{n:02d}.jpg)', '### 화면', *[f'[{k}] {말}' for k, 말 in 줄 if not k.startswith('노트 ')], '### 노트', *장['노트']]
    (묶음 / '보낸글.md').write_text('\n'.join(글), encoding='utf-8', newline='')
    print(묶음 / '보낸글.md', len('\n'.join(글)), '자', len(list(묶음.glob('s-*.jpg'))), '그림')


def 읽기(글):
    """돌아온 글 → {장: {'화면': {열쇠: 글}, '노트': [문단]}}, 남기는 말."""
    받은, n, 칸, 끝말 = {}, None, None, []
    for ln in 글.splitlines():
        ln = ln.strip()
        if m := re.match(r'##\s*(\d+)장', ln):
            n, 칸 = int(m[1]), None
            받은[n] = {'화면': {}, '노트': []}
        elif re.match(r'#\s*남기는 말', ln):
            n, 칸 = None, '끝'
        elif ln.startswith('###'):
            칸 = '노트' if '노트' in ln else '화면'
        elif not ln or ln.startswith('!['):
            continue
        elif 칸 == '화면' and (m := re.match(r'\[([^\]]+)\]\s*(.*)', ln)):
            받은[n]['화면'][m[1]] = m[2]
        elif 칸 == '노트':
            받은[n]['노트'].append(ln)
        else:
            끝말.append(ln)
    return 받은, 끝말


def 넣기(쓰기):
    p = 원고틀.자리(벌) / '원고.json'
    자료 = json.loads(p.read_text(encoding='utf-8'))
    결과 = next((Path(a[5:]) for a in sys.argv if a.startswith('--결과=')), 묶음 / '결과.md')
    받은, 끝말 = 읽기(결과.read_text(encoding='utf-8'))
    멈춤, 알림, 바뀐 = [], [], [0, 0]
    for n, 장, 줄 in 글펼치기.줄들(자료['장들']):
        r = 받은.get(n, {'화면': {}, '노트': []})
        if not r['노트']:
            멈춤.append(f'{n}장: 노트가 없다')
        elif 번호들(r['노트']) != 번호들(장['노트']):
            멈춤.append(f'{n}장: 번호가 달라졌다 {번호들(장["노트"])} → {번호들(r["노트"])}')
        if any('/' in t for t in r['노트']):
            멈춤.append(f'{n}장: 노트에 빗금이 있다')
        바뀐[1] += r['노트'] != 장['노트']
        있던 = {k: v for k, v in 줄 if not k.startswith('노트 ')}
        for k, 새 in r['화면'].items():
            if k not in 있던:
                멈춤.append(f'{n}장: 모르는 열쇠 [{k}]')
                continue
            if 새 == 있던[k]:
                continue
            바뀐[0] += 1
            알림.append(f'{n}장 [{k}] {있던[k]}\n      → {새}' + (f'   (길어짐 {len(있던[k])} → {len(새)})' if len(새) > len(있던[k]) + 2 else ''))
            a = 자료['장들'][n - 1]
            *길, 끝 = [int(x) if x.isdigit() else x for x in k.split('.')]
            for x in 길:
                a = a[x]
            a[끝] = 새
        자료['장들'][n - 1]['노트'] = r['노트']
    print(f'바뀐 화면 줄 {바뀐[0]} · 바뀐 노트 {바뀐[1]}장')
    print('\n'.join(알림))
    print('\n# 멈출 까닭', len(멈춤), *멈춤, sep='\n')
    print('\n# 남기는 말', *끝말, sep='\n')
    if 쓰기:
        if 멈춤:
            raise SystemExit('위를 먼저 고친다 — 쓰지 않았다')
        p.write_bytes((json.dumps(자료, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        print('썼다', p.name)


if __name__ == '__main__':
    묶기(sys.argv[4]) if 할일 == '묶기' else 넣기('--쓰기' in sys.argv)
