"""명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다.

python run.py              받은 원자료 표마다 칸 이름 · 줄 수 · 앞의 몇 줄
python run.py build        스키마 표(app/features/의 classes · properties · relations)대로 원자료를 인스턴스와 연결로 넣는다
python run.py ask [번호]    질문 표(questions.csv)의 질문마다 답을 꺼내 기대 답(expected.csv) 옆에 나란히 보인다(번호를 빼면 모든 질문)
python run.py add          나중에 받은 자료(data/new_unit/)의 줄을 받은 표 끝에 붙인다
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import actions
from app.utils.design import Stop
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
    parser.add_argument('action', nargs='?', default='look', choices=list(actions.COMMANDS))
    parser.add_argument('number', nargs='?', type=int, help='ask에서 물을 질문 번호')
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않습니다')
    args = parser.parse_args()
    name, action = actions.COMMANDS[args.action]
    try:
        title, blocks = action(args.number)
    except Stop as stop:      # 어느 명령에서든 표를 읽지 못하면 그 자리로 멈춘다
        title, blocks = name, actions.stopped('읽지 못한 표가 있어요', stop)
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    command = 'python run.py' + (f' {args.action}' if args.action != 'look' else '') + (f' {args.number}' if args.number is not None else '')
    target.write_text(local(page(f'{actions.TITLE} — {title}', f'방금 실행한 명령: {command}', blocks)), encoding='utf-8', newline='\n')
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    stopping = any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks)
    sys.exit(1 if stopping else 0)


if __name__ == '__main__':
    main()
