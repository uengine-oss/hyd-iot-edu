"""다 만든 가이드 HTML을 크롬으로 열어 본다 — 폭 1440(큰 화면) · 900(반쪽 창) · 500(휴대폰)에서 복사 단추 · 그림 확대 · 가로 넘침 · 오른쪽 칸의 너비를 재고, 1440에서 한 화면(900)보다 긴 단계를 대며,
실제 크기로 찍은 그림을 남긴다. 사용: <py> 가이드검사.py <가이드.html> [--그림 <폴더>]  — 걸린 것이 있으면 종료 1. 글이 쉬운지 · 테두리가 맞는 자리인지는 재지 못하니 남긴 그림을 한 장씩 본다.
「결과에 전체 화면만 있는 단계」는 틀렸다는 뜻이 아니라 볼 곳이다 — 학생이 거기서 글자를 읽어야 하면 바로 아래에 크게 한 번 더 둔다(4 · 5 · 6회차 포털 가이드가 이것을 놓쳐, 답과 표의 글자가 11화소쯤으로 보였다).
글꼴을 안에 넣은 가이드(가이드틀 face)는 그 글꼴에 없는 한글도 댄다 — 그 글자만 다른 글꼴로 보인다(글꼴/추리기.py에 더한다).
「사진 자리」(가이드틀 later)가 남았으면 그 자리를 다 대고 종료 1 — 못 찍은 화면이 남은 가이드는 학생에게 내지 않는다. 견본을 볼 때는 --견본을 붙인다."""
import argparse, html, json, re, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageChops
CH = next(p for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe') if Path(p).exists())
T = r'''<script>(async()=>{const w=ms=>new Promise(z=>setTimeout(z,ms)),r={};let got='';Object.defineProperty(navigator,'clipboard',{value:{writeText:async x=>{got=x}}});const N=e=>+e.closest('.step').id.slice(1);
r.높이=document.documentElement.scrollHeight;r.긴단계=[...document.querySelectorAll('.step')].filter(x=>x.offsetHeight>innerHeight).map(x=>+x.id.slice(1));
r.복사=[];for(const b of document.querySelectorAll('.cp')){b.click();await w(12);if(got!==b.previousElementSibling.textContent||!got.trim())r.복사.push(N(b));got=''}
r.확대=[];const D=document.querySelector('dialog');for(const f of document.querySelectorAll('main .shot')){f.click();await w(8);if(!D.open)r.확대.push(N(f));D.click()}
r.칸=[...new Set([...document.querySelectorAll('.side>*')].map(e=>Math.round(e.getBoundingClientRect().width)))];r.빈오른쪽=[...document.querySelectorAll('.side')].filter(e=>!e.children.length).map(N);
r.전체만=[...document.querySelectorAll('.step')].filter(s=>{const f=[...s.querySelectorAll('.out .shot')].map(e=>e.style);return f.length&&f.every(c=>c.getPropertyValue('--w')===c.getPropertyValue('--W'))}).map(x=>+x.id.slice(1));
r.넘침=[...document.querySelectorAll('.step *')].filter(e=>!e.closest('.shot,.fig')&&e.getBoundingClientRect().right>e.closest('.step').getBoundingClientRect().right+1).map(N).filter((x,i,a)=>a.indexOf(x)===i);
document.title='R'+JSON.stringify(r)})()</script></body>'''
def chrome(prof, w, h, url, *a): return subprocess.run([CH, '--headless=new', '--disable-gpu', f'--user-data-dir={prof}', '--hide-scrollbars', f'--window-size={w},{h}', '--virtual-time-budget=20000', *a, url], capture_output=True, timeout=180).stdout
a = argparse.ArgumentParser(); a.add_argument('html', type=Path); a.add_argument('--그림', type=Path); a.add_argument('--견본', action='store_true'); o = a.parse_args(); bad = 0
page = o.html.read_text(encoding='utf-8'); left = re.findall(r'<div class="later">(.*?)</div>', page)
if left: print(f'아직 못 찍은 화면 {len(left)}곳' + ''.join('\n- ' + x for x in left)); bad += not o.견본
if 'font-family:GuideSans;' in page:
    said = html.unescape(re.sub(r'<style.*?</style>|<script.*?</script>|<[^>]+>', '', page, flags=re.S)); lost = sorted(set(re.findall('[가-힣]', said)) - set((Path(__file__).resolve().parent / '글꼴/글자.txt').read_text(encoding='utf-8')))
    if lost: print('글꼴에 없는 글자', ' '.join(lost)); bad += 1
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    q = Path(d) / 't.html'; q.write_text(o.html.read_text(encoding='utf-8').replace('</body>', T), encoding='utf-8'); H = {}
    frame = 1440 - int(re.search(r'<title>(\d+)', chrome(d + '/p', 1440, 900, 'data:text/html,<title>-</title><script>document.title=innerWidth</script>', '--dump-dom').decode('utf-8', 'replace'))[1])      # 잴 때는 창틀만큼 좁고 찍을 때는 그대로라, 더하지 않으면 높이를 짧게 재서 쪽 끝이 잘린다
    for w in (1440, 900, 500):
        m = re.search(r'<title>R(.*?)</title>', chrome(d + '/p', w + frame, 900, q.as_uri(), '--dump-dom').decode('utf-8', 'replace'))
        if not m: raise SystemExit(f'{o.html.name}: 폭 {w}에서 쪽이 끝까지 열리지 않았다')
        r = json.loads(m[1]); H[w] = r.pop('높이'); wrong = [k for k in ('복사', '확대', '넘침', '빈오른쪽') if r[k]] + (['칸'] if len(r['칸']) > 1 else []); bad += len(wrong)
        print(w, '걸림 ' + ' · '.join(f'{k} {r[k]}' for k in wrong) if wrong else '이상 없음', '· 한 화면보다 긴 단계', r['긴단계'] or '없음', *(('· 결과에 전체 화면만 있는 단계', r['전체만'] or '없음') if w == 1440 else ()))
    if o.그림:
        o.그림.mkdir(parents=True, exist_ok=True)
        for w in (1440, 500):
            n = 0; p = Path(d) / 's.png'; part = Path(d) / 'part.html'
            for top in range(0, H[w], 12000):      # 크롬은 16,384화소보다 긴 그림의 뒤쪽을 하얗게 비운다 — 쪽을 위로 밀어 올리며 나눠 찍는다
                last = top + 12000 >= H[w]; tall = H[w] - top + 600 if last else 12000; part.write_text(page.replace('</head>', f'<style>body{{margin-top:-{top}px}}</style></head>', 1), encoding='utf-8')
                chrome(d + '/p', w, tall + 40, part.as_uri(), f'--screenshot={p}'); im = Image.open(p).convert('RGB')
                if last:
                    found = ImageChops.difference(im, Image.new('RGB', im.size, im.getpixel((w - 1, im.height - 1)))).getbbox()
                    if not found: break      # 마지막 조각이 쪽 끝의 빈 여백뿐이면 남길 그림이 없다
                    tall = found[3]; im = im.crop((0, 0, w, min(im.height, tall + 40)))
                for y in range(0, tall, 1500): n += 1; im.crop((0, y, w, min(y + 1540, im.height))).save(o.그림 / f'{o.html.stem}_{w}_{n:02d}.jpg', quality=88)
            print(f'그림 폭 {w}: {n}장')
raise SystemExit(1 if bad else 0)
