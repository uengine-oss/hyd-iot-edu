"""명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다.

python run.py                        경보 상황(data/alarm_case.json)의 후보마다 판정하고, 남은 후보를 견줄 성과 표대로 원으로 견준다
python run.py test                   정답 상황(app/features/expected_cases.csv)마다 판정 기능의 답을 기대 판정 옆에 나란히 보인다
python run.py --set 셈이름=값         견줄 성과의 환산값을 이번 실행에만 바꿔 본다(표는 그대로). 여럿이면 --set을 거듭 쓴다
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

#UTF8_OUT#
ROOT = Path(__file__).resolve().parent


def local(text):
    """글에서 이 폴더의 절대 경로를 뗀다 — 화면과 터미널에 PC의 경로를 보이지 않는다."""
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text


def main():
    parser = argparse.ArgumentParser(description=actions.TITLE)
    parser.add_argument('action', nargs='?', default='show', choices=list(actions.COMMANDS))
    parser.add_argument('--set', action='append', default=[], metavar='셈이름=값', help='환산값을 이번 실행에만 바꿉니다')
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않습니다')
    args = parser.parse_args()
    overrides = {}
    for item in args.set:
        key, _, value = item.partition('=')
        if not key or not value:
            parser.error(f'--set은 「셈이름=값」 꼴입니다 — 「{item}」')
        overrides[key.strip()] = value.strip()
    name, action = actions.COMMANDS[args.action]
    try:
        blocks = action(overrides)
    except Stop as stop:
        blocks = actions.stopped('읽지 못한 표가 있어요', stop)
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    command = 'python run.py' + ('' if args.action == 'show' else f' {args.action}') + ''.join(f' --set {s}' for s in args.set)
    target.write_text(local(page(f'{actions.TITLE} — {name}', f'방금 실행한 명령: {command}', blocks)), encoding='utf-8', newline='\n')
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    sys.exit(1 if any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks) else 0)


if __name__ == '__main__':
    main()
