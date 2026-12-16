"""답안지 · SOP · 결정 · 규칙 표 네 개를 읽어 결과 화면(output/result.html)과 터미널에 보인다.

python run.py              app/features/의 답안지 · SOP · 결정 · 규칙을 SOP 카드와 결정표로 보인다
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import actions
from app.utils.tables import Stop
from app.ui.render import page, lines

# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent


def local(text):
    """글에서 이 폴더의 절대 경로를 뗀다 — 화면과 터미널에 PC의 경로를 보이지 않는다."""
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text


def main():
    parser = argparse.ArgumentParser(description=actions.TITLE)
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않습니다')
    args = parser.parse_args()
    name, action = actions.COMMANDS['show']
    try:
        blocks = action()
    except Stop as stop:
        blocks = actions.stopped('읽지 못한 표가 있어요', stop)
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    target.write_text(local(page(f'{actions.TITLE} — {name}', '방금 실행한 명령: python run.py', blocks)), encoding='utf-8', newline='\n')
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    sys.exit(1 if any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks) else 0)


if __name__ == '__main__':
    main()
