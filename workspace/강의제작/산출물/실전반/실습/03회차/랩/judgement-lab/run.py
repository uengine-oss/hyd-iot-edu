"""명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다.

python run.py                        경보 상황(data/alarm_case.json)의 후보마다 판정하고, 남은 후보를 견줄 성과 표대로 원으로 견준다
python run.py test                   답안지(app/features/expected_cases.csv)의 상황마다 판단 기능의 답을 답안지의 판정 옆에 나란히 보인다
python run.py --set 계산이름=값       견줄 성과의 환산값을 이번 실행에만 바꿔 본다(표는 그대로). 여럿이면 --set을 거듭 쓴다
python run.py --alarm 폴더            경보 상황(alarm_case.json)과 업무 값(business_values.csv)을 data/ 대신 그 폴더에서 읽어, 같은 판단 기능 · 같은 표로 판정하고 견준다
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
    parser.add_argument('action', nargs='?', default='show', choices=list(actions.COMMANDS))
    parser.add_argument('--set', action='append', default=[], metavar='계산이름=값', help='환산값을 이번 실행에만 바꿉니다')
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않습니다')
    parser.add_argument('--alarm', metavar='폴더', help='경보 상황과 업무 값을 data/ 대신 이 폴더에서 읽습니다')
    args = parser.parse_args()
    overrides = {}
    for item in args.set:
        key, _, value = item.partition('=')
        if not key or not value:
            parser.error(f'--set은 「계산이름=값」 꼴입니다 — 「{item}」')
        overrides[key.strip()] = value.strip()
    folder = None
    if args.alarm:
        if args.action != 'show':
            parser.error(f'--alarm은 경보 상황을 판정하는 python run.py에만 씁니다 — {args.action}은 경보 상황을 읽지 않습니다.')
        folder = (ROOT / args.alarm).resolve()
        missing = [n for n in ('alarm_case.json', 'business_values.csv') if not (folder / n).is_file()]
        if missing:
            parser.error(f'{args.alarm} 폴더에 {", ".join(missing)}이 없습니다 — 경보 상황과 업무 값이 든 폴더를 줍니다.')
    name, action = actions.COMMANDS[args.action]
    try:
        blocks = action(overrides) if folder is None else action(overrides, folder)
    except Stop as stop:
        blocks = actions.stopped('읽지 못한 자료가 있어요', stop)
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    command = ('python run.py' + ('' if args.action == 'show' else f' {args.action}') + (f' --alarm {args.alarm}' if args.alarm else '')
               + ''.join(f' --set {s}' for s in args.set))
    target.write_text(local(page(f'{actions.TITLE} — {name}', f'방금 실행한 명령: {command}', blocks)), encoding='utf-8', newline='\n')
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    sys.exit(1 if any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks) else 0)


if __name__ == '__main__':
    main()
