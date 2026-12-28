"""그 현장 회의 실습 가이드와 실습자료를 한 쪽에 모은 PDF. 클래스룸 「현장 수업 교재」에서 그 회 교재 바로 옆에 붙인다.
쓰는 법: <py> 실습모음.py <나갈.pdf> <벌> <통합반|실전반> <현장 회 번호>
단추의 글과 주소는 교재 실습 장의 단추(`실습단추.py`)와 같은 데서 나온다. 드라이브 번호가 들어가니 저장소에 두지 않고 `작업/_로컬/배포/현장교재/`에 둔다."""
import html
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 원고 as 원고틀  # noqa: E402
from 강사용 import 가이드, 단추들  # noqa: E402
CSS = '''@page{size:320mm 180mm;margin:0}*{box-sizing:border-box;margin:0;padding:0}body{font-family:"Malgun Gothic",sans-serif;color:#1d2733;word-break:keep-all;-webkit-print-color-adjust:exact;print-color-adjust:exact}
main{width:320mm;height:180mm;padding:15mm 20mm 0;display:flex;flex-direction:column}h1{font-size:33pt;line-height:1.2;color:#12284B}
.how{font-size:15pt;color:#5D6876;margin:2.5mm 0 6mm}ol{list-style:none;border-top:.6mm solid #12284B}
li{display:grid;grid-template-columns:14mm 1fr 58mm 62mm;gap:6mm;align-items:center;height:var(--h);border-bottom:.3mm solid #cfd8e3}
.n{width:11mm;height:11mm;border-radius:50%;background:#e4eef9;color:#1B5FAA;font-size:15pt;font-weight:700;display:flex;align-items:center;justify-content:center}
h2{font-size:20pt;line-height:1.3;color:#12284B}.at{font-size:13pt;color:#5D6876;margin-top:.8mm}
a,.same{height:14mm;border-radius:2.6mm;display:flex;align-items:center;justify-content:center;font-size:14.5pt;font-weight:700;text-decoration:none}
a{border:.5mm solid #1A6FC4;color:#1A6FC4}a.main{background:#1A6FC4;color:#fff}.same{font-size:13pt;font-weight:400;color:#5D6876;text-align:center;line-height:1.4}'''


def 줄들(벌, 반):
    """실습마다 (교재 쪽, 이름, 가이드 단추, 자료 단추나 이어 쓰는 폴더 말)."""
    나온 = []
    for 쪽, 장 in enumerate(원고틀.읽기(벌).장들, 1):
        if 장.get('구분') != '실습':
            continue
        단추 = 단추들(장, 반)
        for n, (글, 주소, 가이드인가) in enumerate(단추):
            if not 가이드인가:
                continue
            번호 = re.match(r'\d+-\d+', 글)[0]
            _, 이름, 준비, _ = 가이드(번호, 반)
            자료 = 단추[n + 1] if n + 1 < len(단추) and not 단추[n + 1][2] else None
            이어 = re.match(r'(\d+-\d+)에서 쓰던 (\S+) 폴더', 준비)
            if not 자료 and not 이어:
                raise SystemExit(f'멈춤: {번호}는 받을 자료가 없는데, 가이드 준비물에 어느 폴더를 이어 쓰는지도 없다')
            나온.append((쪽, 이름, (글, 주소), 자료[:2] if 자료 else f'{이어[1]}에서 쓰던 폴더를\n이어서 써요'))
    return 나온


def main(argv):
    if len(argv) != 4 or argv[2] not in ('통합반', '실전반') or not argv[3].isdigit():
        raise SystemExit(__doc__)
    나갈, 벌, 반, 회 = Path(argv[0]), argv[1], argv[2], argv[3]
    줄, e = 줄들(벌, 반), html.escape
    칸 = ''.join(f'<li><span class="n">{n}</span><div><h2>{e(이름)}</h2><p class="at">교재 {쪽}쪽</p></div><a class="main" href="{e(가[1])}">{e(가[0])}</a>'
                + (f'<a href="{e(자[1])}">{e(자[0])}</a>' if isinstance(자, tuple) else f'<p class="same">{"<br>".join(map(e, 자.split(chr(10))))}</p>') + '</li>' for n, (쪽, 이름, 가, 자) in enumerate(줄, 1))
    글 = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>현장 {회}회 실습</title><style>{CSS}</style></head><body><main style="--h:{min(34, 118 / len(줄)):.1f}mm">'
          f'<h1>현장 {회}회 실습</h1><p class="how">실습자료를 받아 압축을 풀고, 가이드를 열어 따라 하세요.</p><ol>{칸}</ol></main></body></html>')
    나갈.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel='msedge')
        쪽판 = b.new_page()
        쪽판.set_content(글, wait_until='load')
        쪽판.pdf(path=str(나갈), prefer_css_page_size=True, print_background=True, tagged=True)
        b.close()
    print(나갈.name, '실습', len(줄), '개:', ' / '.join(f'{이름} [{가[0]}] [{자[0] if isinstance(자, tuple) else 자.replace(chr(10), " ")}]' for _, 이름, 가, 자 in 줄))


if __name__ == '__main__':
    main(sys.argv[1:])
