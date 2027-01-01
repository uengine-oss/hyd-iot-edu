"""강사가 현장 수업에서 노트북에 띄우는 한 페이지 — 장 그림과 할 말이 차례로 나오고, 실습 차례에는 가이드의 그 단계를 바로 열고 실습자료 · 완성본을 바로 받는다.
쓰는 법: <py> 강사용.py <나갈.html> <벌> <그림 폴더(wNN.png)> <통합반|실전반> <현장 회>
가이드의 준비물 · 단계 이름은 학생이 보는 웹 가이드에서 그때 읽어 온다(실전반은 추가 단계까지 이은 -plus 쪽이 있으면 그쪽).
클래스룸 주소가 들어가니 나온 파일은 저장소에 두지 않는다(작업/_로컬/현장강의/). 그림이 파일 안에 있어 한 파일만 옮기면 다른 PC에서도 열린다."""
import base64
import html
import io
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import 원고 as 원고틀  # noqa: E402
웹 = 'https://uengine-oss.github.io/hyd-iot-edu/'


def 글만(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).replace('\u2060', '').strip()


def 받기(번호):
    try:
        with urllib.request.urlopen(웹 + 번호, timeout=40) as r:
            return r.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def 가이드읽기(s, 어디):
    """가이드 쪽의 글에서 (제목, 준비물 첫 문단, [(장 이름, [(단계 번호, 앵커, 이름)])]). 웹에 낸 것과 한 파일로 주는 것이 같은 틀이다."""
    nav = re.search(r'(?s)<nav aria-label="목차">(.*?)</nav>', s)
    준비 = re.search(r'(?s)<h2>준비물</h2><p>(.*?)</p>', s)
    if not nav or not 준비:
        raise SystemExit(f'멈춤: 가이드 {어디}의 목차나 준비물을 찾지 못했다 — 가이드 틀이 바뀌었는지 본다')
    장들 = []
    for b, 앵커, n, 이름 in re.findall(r'(?s)<b>(.*?)</b>|<a href="#(s\d+)"><i>(\d+)</i><span>(.*?)</span></a>', nav[1]):
        if b:
            장들.append((글만(b), []))
        else:
            장들[-1][1].append((n, 앵커, 글만(이름)))
    장들 = [x for x in 장들 if x[1]]
    if not 장들:
        raise SystemExit(f'멈춤: 가이드 {어디}에서 단계를 하나도 읽지 못했다')
    return 글만(re.search(r'(?s)<h1>(.*?)</h1>', s)[1]), 글만(준비[1]), 장들


def 가이드(번호, 반):
    """(주소, 제목, 준비물 첫 문단, [(장 이름, [(단계 번호, 앵커, 이름)])])"""
    쪽 = 번호 + '-plus' if 반 == '실전반' else 번호
    s = 받기(쪽)
    if s is None and 쪽 != 번호:          # 추가 단계가 없는 편은 두 반이 같은 쪽을 쓴다
        쪽 = 번호
        s = 받기(쪽)
    if s is None:
        raise SystemExit(f'멈춤: 가이드 {번호}가 웹에 없다({웹}{번호})')
    return 웹 + 쪽, *가이드읽기(s, 쪽)


def 파일주소(반, 종류, 번호):
    """누르면 바로 받아지는 드라이브 주소. 파일 번호는 올린 날 적어 둔 `작업/_로컬/배포/드라이브_*.json`에서 찾고, 그 반만 받는 파일이 없으면 두 반이 같이 쓰는 통합반 파일이다."""
    표 = {}

    def 펴기(d, 앞):
        for k, v in d.items():
            펴기(v, f'{앞}{k}/') if isinstance(v, dict) else 표.update({f'{앞}{k}': v})
    for p in sorted((ROOT / '작업/_로컬/배포').glob('드라이브_*.json')):
        펴기(json.loads(p.read_text(encoding='utf-8')), '')
    for b in dict.fromkeys((반, '통합반')):
        맞 = {v for k, v in 표.items() if k.startswith(b + '/') and k.rsplit('/', 1)[-1].startswith(f'{종류} · {번호} 실습')}
        if len(맞) == 1:
            return 'https://drive.google.com/uc?export=download&id=' + 맞.pop()
        if 맞:
            raise SystemExit(f'멈춤: {b} {종류} {번호}의 파일이 둘 이상이다 — 작업/_로컬/배포/드라이브_*.json을 본다')
    return None


def 단추들(장, 반):
    """실습 장 하나의 단추 [(글, 주소, 가이드인가)] — 교재와 강사용 페이지가 같은 말을 쓴다. 자료 번호는 원고의 「자료」가 정한다(앞 실습의 폴더를 이어 쓰는 실습은 비운다)."""
    자료, 줄 = re.findall(r'\d+-\d+', 장['자료']), []
    번호들 = re.findall(r'\d+-\d+', 장['가이드'])
    for b in 번호들:
        줄.append((f'{b} 가이드 열기', 가이드(b, 반)[0], True))
        for z in 자료 if len(번호들) == 1 else [x for x in 자료 if x == b]:
            주소 = 파일주소(반, '실습자료', z)
            if not 주소:
                raise SystemExit(f'멈춤: {반} 실습자료 {z}의 드라이브 번호가 없다')
            줄.append((f'{z} 실습자료 받기', 주소, False))
    return 줄


def 그림(p):
    b = io.BytesIO()
    im = Image.open(p).convert('RGB')
    im.thumbnail((1280, 720))
    im.save(b, 'JPEG', quality=82)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def 실습칸(번호, 반, 단추):
    주소, 제목, 준비, 장들 = 가이드(번호, 반)
    완성 = 파일주소(반, '완성본', 번호)
    단추 = 단추 + ([(f'{번호} 완성본 받기', 완성, False)] if 완성 else [])
    e = html.escape
    단계 = ''.join(f'<h4>{e(장)}</h4><ol>' + ''.join(f'<li value="{n}"><a href="{주소}#{a}" target="_blank" rel="noopener">{e(이름)}</a></li>' for n, a, 이름 in 줄) + '</ol>' for 장, 줄 in 장들)
    return (f'<div class="lab"><h3>{번호} 실습 · {e(제목)}</h3><p class="go">'
            + ''.join(f'<a{" class=main" if 큰 else ""} href="{u}" target="_blank" rel="noopener">{e(글)}</a>' for 글, u, 큰 in 단추) + f'</p><p><b>준비물</b> {e(준비)}</p>'
            f'<div class="steps">{단계}</div></div>')


CSS = '''*{box-sizing:border-box}html{scroll-padding-top:14px}body{margin:0;font:18px/1.75 "Malgun Gothic","맑은 고딕",sans-serif;color:#1d2733;background:#fff;word-break:keep-all}
a{color:#1B5FAA}aside{position:fixed;inset:0 auto 0 0;width:290px;overflow:auto;padding:20px 14px 40px;border-right:1px solid #dce3ea;background:#f7f9fb;font-size:14.5px;line-height:1.45}
aside b{display:block;font-size:17px;color:#12284B;margin:0 8px 12px}aside a{display:flex;gap:8px;padding:6px 8px;border-radius:6px;color:inherit;text-decoration:none}aside a i{flex:none;width:22px;color:#5D6876;font-style:normal;text-align:right}
aside a.lab{font-weight:700;color:#1B5FAA}aside a.on{background:#dfeaf6}main{margin-left:290px;padding:26px 34px 60vh;max-width:1500px}
h1{font-size:27px;line-height:1.35;margin:0 0 14px;color:#12284B}.how{margin:0 0 30px;padding:0 0 22px 24px;border-bottom:2px solid #12284B;font-size:17px}.how li{margin:4px 0}
article{display:grid;grid-template-columns:minmax(0,46fr) minmax(0,54fr);gap:8px 30px;padding:26px 0;border-bottom:1px solid #dce3ea;align-items:start}article h2{grid-column:1/-1;margin:0;font-size:20px;color:#12284B}article h2 span{color:#5D6876;font-weight:400;margin-right:10px}
article>img{width:100%;border:1px solid #dce3ea;border-radius:6px}.say p{margin:0 0 14px;font-size:19.5px;line-height:1.8}
.lab-row{grid-column:1/-1;display:grid;gap:22px;margin-top:10px}div.lab{border:2px solid #1B5FAA;border-radius:10px;padding:18px 24px 20px}div.lab h3{margin:0 0 8px;font-size:20px;color:#12284B}div.lab p{margin:0 0 10px;font-size:16.5px}
div.lab p.go{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 14px}.go a{padding:8px 18px;border:1px solid #1B5FAA;border-radius:8px;text-decoration:none;font-weight:700}.go a.main{background:#1B5FAA;color:#fff}
.steps{columns:3 260px;column-gap:34px;font-size:16px;line-height:1.55}.steps h4{margin:0 0 4px;font-size:16px;color:#12284B;break-after:avoid}.steps ol{margin:0 0 14px;padding-left:30px}.steps li{margin:2px 0;break-inside:avoid}.steps a{color:inherit;text-decoration-color:#b8c6d6;text-underline-offset:3px}
@media(max-width:900px){aside{display:none}main{margin:0;padding:18px 16px 40vh}article{grid-template-columns:1fr}.say p{font-size:18px}}
@media print{aside{display:none}main{margin:0;padding:0}article{break-inside:avoid}}'''
JS = '''const A=[...document.querySelectorAll('article')],L=[...document.querySelectorAll('aside a')];let at=-1;
const mark=()=>{let k=-1;A.forEach((a,i)=>{if(a.getBoundingClientRect().top<innerHeight*.35)k=i});if(k===at)return;at=k;L.forEach((x,i)=>x.classList.toggle('on',i===k));L[Math.max(0,k)].scrollIntoView({block:'nearest'})};
addEventListener('scroll',mark,{passive:true});mark();
addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(!d||e.ctrlKey||e.altKey||e.metaKey)return;e.preventDefault();const n=at+d;if(n<0)scrollTo(0,0);else A[Math.min(A.length-1,n)].scrollIntoView();mark()});'''


def main(argv):
    if len(argv) != 5 or argv[3] not in ('통합반', '실전반'):
        raise SystemExit(__doc__)
    나갈, 벌, 폴더, 반, 회 = Path(argv[0]), argv[1], Path(argv[2]), argv[3], argv[4]
    장들 = 원고틀.읽기(벌).장들
    주소표 = json.loads((ROOT / '작업/_로컬/배포/클래스룸주소.json').read_text(encoding='utf-8'))
    e, 몸, 목 = html.escape, [], []
    for n, 장 in enumerate(장들, 1):
        t = 장['제목'].replace(' / ', ' ')
        실습 = 장.get('구분') == '실습'
        말 = ''.join(f'<p>{e(x)}</p>' for x in 장['노트'])
        칸 = ''
        if 실습:
            번호들, 줄 = re.findall(r'\d+-\d+', 장['가이드']), 단추들(장, 반)
            자리 = [i for i, x in enumerate(줄) if x[2]] + [len(줄)]
            칸 = '<div class="lab-row">' + ''.join(실습칸(b, 반, 줄[자리[i]:자리[i + 1]]) for i, b in enumerate(번호들)) + '</div>'
        목.append(f'<a{" class=lab" if 실습 else ""} href="#p{n}"><i>{n}</i><span>{e(t)}</span></a>')
        몸.append(f'<article id="p{n}"><h2><span>{n}</span>{e(t)}</h2><img src="{그림(폴더 / f"w{n:02d}.png")}" alt="{n}번째 화면"><div class="say">{말}</div>{칸}</article>')
    이름 = f'{반} 현장 {회}회'
    교재 = f'https://classroom.google.com/c/{주소표[반]["course"]}/m/{주소표[반]["extra"]["현장 수업 교재"]["교재"]}/details'
    how = (f'<ol class="how"><li>빔에는 교재를 띄웁니다. <a href="{교재}" target="_blank" rel="noopener">클래스룸 현장 수업 교재</a>에서 「현장 {회}회 교재」를 받아 파워포인트로 열고 슬라이드 쇼를 시작합니다.</li>'
           '<li>노트북에는 이 페이지를 띄웁니다. 왼쪽이 지금 빔에 나온 화면이고 오른쪽이 할 말입니다. 키보드의 → 를 누르면 다음 장으로 갑니다.</li>'
           '<li>파란 테두리가 나오면 실습입니다. 파란 단추로 연 가이드를 빔에 띄우고 학생과 같이 1번부터 따라갑니다. 단계마다 있는 「설명」이 실습 때 할 말입니다. 단계 이름을 누르면 가이드의 그 자리가 바로 열립니다.</li></ol>')
    page = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{이름} 강의</title><style>{CSS}</style></head>'
            f'<body><aside><b>{이름}</b>{"".join(목)}</aside><main><h1>{이름} 강의</h1>{how}{"".join(몸)}</main><script>{JS}</script></body></html>')
    나갈.parent.mkdir(parents=True, exist_ok=True)
    나갈.write_bytes(page.encode('utf-8'))
    print(나갈.name, f'{나갈.stat().st_size / 1e6:.1f}MB', len(장들), '장, 실습', sum(m.count('<div class="lab">') for m in 몸))


if __name__ == '__main__':
    main(sys.argv[1:])
