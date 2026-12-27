"""명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다.

python run.py          받은 원자료 표마다 열 이름 · 줄 수 · 앞의 몇 줄(짧은 표는 모두)
python run.py draft    스키마 초안을 내는 기능을 실행한다 — app/features/draft_schema.py의 make_request(data_folder, features_folder)가 만든 글을
                       LLM에 한 번 보내고(접속 값과 키는 .env), 받은 답을 스키마 표 넷으로 output/schema/에 적은 뒤,
                       스키마의 꼴과 app/features/questions.md의 질문마다 스키마에서 답할 길이 있는지 보인다.
                       같은 글이면 다시 보내지 않고 받아 둔 답(output/model_responses/)을 쓴다. 받아 둔 답이 쓸 수 없는 초안(표에 읽을 수 없는 줄이 있거나
                       답할 길이 없는 질문이 있음)이면 같은 글로 새로 받는다 — 같은 글은 두 번까지 보내고, 그 뒤에는 글이 바뀌어야 새로 받는다.

LLM에게 받을 답의 꼴(스키마 표 꼴 — JSON 하나)은 미리 들어 있는 코드(app/utils/draft.py의 ANSWER_FORMAT)가 정하고,
draft_schema.py가 만든 글 끝에 그 글을 그대로 붙여 보낸다. 그래서 draft_schema.py는 보낼 것(원자료의 생김새 · 질문 목록 · 기준)만 모은다.
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import llm_client
from app.utils.tables import ANSWER_TOKENS

# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent
# 학생이 Codex에 치는 글을 「부탁」이라 부르는 랩이라, LLM에 보내는 것은 터미널에서 「글」 · 「요청」으로 부른다(강사말 「이름」 — 한 낱말이 두 대상을 가리키지 않게,
# 2회차 확정 대본 wd0404 「request는 우리가 보낼 요청」 · wd0602 「모아 놓은 글을 LLM한테 보냈다는 줄」)
ANNOUNCE = 'LLM에 글을 보냅니다(요청 해시 {digest}, 이 폴더 기록 {n}번째 · 안내용 상한 {cap}개) — 첫 요청은 1분쯤 걸릴 수 있습니다.'
llm_client.configure(ROOT, project=True, max_tokens=ANSWER_TOKENS, announce=ANNOUNCE, word='요청')      # 응답 기록은 output/model_responses/, 접속 값과 키는 이 폴더의 .env

from app.utils import actions      # noqa: E402 — llm_client를 이 폴더로 맞춘 뒤 불러온다
from app.utils.tables import Stop      # noqa: E402
from app.ui.render import page, lines      # noqa: E402


def local(text):
    """글에서 이 폴더의 절대 경로를 뗀다 — 화면과 터미널에 PC의 경로를 보이지 않는다."""
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text


def main():
    parser = argparse.ArgumentParser(description=actions.TITLE)
    parser.add_argument('action', nargs='?', default='look', choices=list(actions.COMMANDS))
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않습니다')
    args = parser.parse_args()
    name, action = actions.COMMANDS[args.action]
    try:
        title, blocks = action(None)
    except Stop as stop:      # 어느 명령에서든 표를 읽지 못하면 그 자리로 멈춘다
        title, blocks = name, actions.DR.stopped('읽지 못한 파일이 있어요', stop)
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    command = 'python run.py' + (f' {args.action}' if args.action != 'look' else '')
    target.write_text(local(page(f'{actions.TITLE} — {title}', f'방금 실행한 명령: {command}', blocks)), encoding='utf-8', newline='\n')
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    stopping = any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks)
    sys.exit(1 if stopping else 0)


if __name__ == '__main__':
    main()
