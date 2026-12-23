"""#DOC#
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import llm_client
from app.utils.common import ANNOUNCE, ANSWER_TOKENS, MAX_REQUESTS, NO_KEY

#UTF8_OUT#
ROOT = Path(__file__).resolve().parent
llm_client.configure(ROOT, project=True, max_tokens=ANSWER_TOKENS, max_sent=MAX_REQUESTS, announce=ANNOUNCE, no_key=NO_KEY, word='요청', piece=('청크', '청크를'))      # LLM의 답 기록은 output/model_responses/, 접속 값과 키는 이 폴더의 .env

from app.utils import actions      # noqa: E402 — llm_client를 이 폴더로 맞춘 뒤 불러온다
from app.utils.common import Blank, lead, model_message      # noqa: E402
from app.utils.docs import Stop      # noqa: E402
from app.utils.graph import Off      # noqa: E402
from app.utils.db import DockerOff      # noqa: E402
from app.ui.render import page, lines      # noqa: E402


def local(text):
    """글에서 이 폴더의 절대 경로를 뗀다 — 화면과 터미널에 PC의 경로를 보이지 않는다."""
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text


def main():
    if sys.argv[1:2] and sys.argv[1] in ('--paste', '--count'):      # 키 없이 채팅으로 받은 답 남기기 · 받은 답 기록 수 보기 — LLM이 멈출 때 이 명령을 알려 준다
        try:
            sys.exit(llm_client.main(sys.argv[1:]))
        except llm_client.Stop as stop:      # 멈춘 까닭은 여기서 한 번만 찍는다(명령 실행 중의 멈춤은 결과 블록이 찍는다)
            print(stop.message)
            sys.exit(stop.code)
    if sys.argv[1:] == ['show']:      # 닫은 결과 화면을 다시 연다 — 명령은 실행하지 않는다
        target = ROOT / 'output' / 'result.html'
        if not target.exists():
            print('아직 결과 화면이 없어요 — 명령을 하나 실행하면 output/result.html이 생깁니다')
            sys.exit(1)
        print('결과 화면: output/result.html — 브라우저로 엽니다')
        webbrowser.open(target.as_uri())
        sys.exit(0)
    parser = argparse.ArgumentParser(description=actions.TITLE)
    parser.add_argument('action', nargs='?', default='look', choices=list(actions.COMMANDS))
    parser.add_argument('documents', nargs='*', help='extract만 — 돌릴 문서 번호(비우면 넣는 문서 모두)')
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않습니다')
    parser.add_argument('--anyway', action='store_true', help='load만 — 빠지는 줄이 있어도 그대로 넣습니다')
    args = parser.parse_args()
    name, action = actions.COMMANDS[args.action]
    try:
        title, blocks = action(args)
    except Blank as blank:
        title, blocks = name, [lead('아직 만들지 않은 기능이에요', 'info', str(blank))]
    except Stop as stop:
        title, blocks = name, [lead('멈춘 곳이 있어요', 'stop'), {'kind': 'problems', 'title': '자리와 까닭', 'items': stop.problems}]
    except llm_client.Stop as stop:
        title, blocks = name, [lead('LLM에 보내지 못했어요', 'stop', model_message(stop))]
    except (Off, DockerOff) as off:
        title, blocks = name, [lead(getattr(off, 'head', Off.head), 'stop', str(off))]
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    command = 'python run.py' + (f' {args.action}' if args.action != 'look' else '') + ''.join(f' {d}' for d in args.documents)
    target.write_text(local(page(f'{actions.TITLE} — {title}', f'방금 실행한 명령: {command}', blocks)), encoding='utf-8', newline='\n')
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다(닫았으면 python run.py show)'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    sys.exit(1 if any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks) else 0)


if __name__ == '__main__':
    main()
