"""사용자에게 보이는 묶음 — 장 그림과 그 아래 노트만 차례대로. 그림은 파일 밖에 둔다.
쓰는 법: <py> 보기.py <나갈 폴더> <벌>=<그림 폴더(wNN.png)> …            → <나갈 폴더>/현장교재.html 과 그림/
         <py> 보기.py <나갈 폴더> <벌>=<미리보기 폴더(pNN.png)> --차례    → <나갈 폴더>/장순서.html. 다 짓기 전에 장 순서를 묻는 페이지 — 모든 장의 제목과 한 줄, 그리고 견본으로 찍어 둔 장만 그림"""
import html
import re
import sys
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 원고 as 원고틀  # noqa: E402
차례만 = '--차례' in sys.argv
나갈, 벌들 = Path(sys.argv[1]), [a.split('=', 1) for a in sys.argv[2:] if a != '--차례']
(나갈 / '그림').mkdir(parents=True, exist_ok=True)
몸, 목 = [], []
for 벌, 폴더 in 벌들:
    원고 = 원고틀.읽기(벌)
    장들, 머, 꼬 = 원고.장들, 벌.replace('_', ' '), 원고.이름
    목.append(f'<section><h3>{머}<small>{꼬} · {len(장들)}장</small></h3><ol>')
    몸.append(f'<h2 id="{벌}">{머}<small>{꼬} · {len(장들)}장</small></h2>')
    for n, 장 in enumerate(장들, 1):
        p, g = Path(폴더) / f'{"p" if 차례만 else "w"}{n:02d}.png', f'그림/{벌}_{n:02d}.jpg'
        그림 = ''
        if p.is_file() or not 차례만:          # 장 순서를 물을 때는 견본만 그림이 있다. 완성본을 보일 때 그림이 빠지면 여기서 멈춘다
            Image.open(p).convert('RGB').save(나갈 / g, quality=88)
            그림 = f'<img loading="lazy" src="{g}" alt="{html.escape(장["제목"])}">'
        t = 장['제목'].replace(' / ', ' ')
        실습 = 장.get('구분') == '실습'
        목.append(f'<li{" class=lab" if 실습 else ""}><a href="#{벌}{n}">{html.escape(t)}</a></li>')
        if 차례만:
            노트 = f'<p>{html.escape(장.get("메시지", "").replace("**", ""))}</p>'
        else:
            노트 = ''.join('<p>' + re.sub(r'\[(\d)\] ?', r'<i>\1</i>', html.escape(말)) + '</p>' for 말 in 장['노트'])
        몸.append(f'<article id="{벌}{n}"><header><span>{n}</span>{html.escape(t)}</header>{그림}<div class="n">{노트}</div></article>')
    목.append('</ol></section>')
page = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>현장 교재</title>
<style>:root{{--n:#12284B;--b:#1B6EC2;--g:#5D6876;--l:#DCE3EA}}*{{box-sizing:border-box}}body{{margin:0;font:16px/1.7 "Malgun Gothic",sans-serif;color:#1d2733;background:#fff}}main{{max-width:1040px;margin:0 auto;padding:36px 20px 90px}}
h1{{font-size:26px;margin:0 0 20px;color:var(--n)}}h2{{font-size:22px;margin:64px 0 18px;padding-top:16px;border-top:2px solid var(--n);color:var(--n)}}small{{font-size:15px;font-weight:400;color:var(--g);margin-left:12px}}
nav{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px 44px}}h3{{font-size:17px;margin:0 0 6px;color:var(--n)}}h3 small{{display:block;margin:0;font-size:14px}}ol{{margin:0;padding-left:28px;font-size:15px;line-height:1.85}}a{{color:inherit;text-decoration:none}}a:hover{{text-decoration:underline}}
.lab a{{color:var(--b);font-weight:700}}article{{margin:0 0 40px;scroll-margin-top:16px}}header{{font-weight:700;margin-bottom:8px;color:var(--n)}}header span{{display:inline-block;min-width:30px;color:var(--g);font-weight:400}}img{{width:100%;display:block;border:1px solid var(--l);border-radius:6px}}
.n{{padding:14px 4px 0}}.n p{{margin:0 0 11px;max-width:880px}}.n i{{display:inline-block;width:22px;height:22px;margin-right:9px;border-radius:50%;background:var(--n);color:#fff;font:700 13px/22px "Malgun Gothic";text-align:center}}</style>
<main><h1>현장 교재</h1><nav>{"".join(목)}</nav>{"".join(몸)}</main></html>'''
파일 = 나갈 / ('장순서.html' if 차례만 else '현장교재.html')
파일.write_bytes(page.encode('utf-8'))
print(파일, len(page) // 1000, 'KB', len(list((나갈 / '그림').glob('*.jpg'))), '그림')
