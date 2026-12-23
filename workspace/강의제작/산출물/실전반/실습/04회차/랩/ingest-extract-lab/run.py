"""명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다.

python run.py                 폴더의 문서 목록(data/document_list.csv)을 보인다
python run.py show            닫은 결과 화면(output/result.html)을 브라우저로 다시 연다 — 명령은 실행하지 않는다
python run.py sources         넣을 문서를 고르는 기능 — app/features/sources.py의 choose_sources(data_folder, features_folder)를 부른다.
                              돌려줄 것: 문서마다 dict 하나 {'문서_번호', '판', '파일'(data/ 안의 경로), '넣음'(True · False, 또는 표에 적는 말 「넣음」 · 「뺌」), '까닭'} — 빼는 문서도 함께
python run.py chunks          청크로 나누는 기능 — 넣는 문서(choose_sources에서 넣음이 True인 것)를 app/features/chunks.py의 make_chunks(documents)에 넘긴다.
                              documents: 넣는 문서마다 choose_sources가 돌려준 dict에 '글'(파일 내용 전체)을 더한 것
                              돌려줄 것: 청크마다 dict 하나 {'청크_번호'(겹치지 않게), '문서_번호', '판', '절'(절 번호와 제목), '글'}
python run.py extract [문서 번호 …]
                              청크마다 SOP를 뽑는 기능 — 청크(문서 번호를 주면 그 문서의 청크만)를 app/features/extract.py의 extract(chunks, ask)에 넘긴다.
                              ask(글, 형식)을 부르면 그 글을 LLM에 한 번 보내고 답 글을 돌려준다(같은 글 · 같은 형식이면 다시 보내지 않고 받아 둔 답을 쓴다).
                              형식은 받을 답의 JSON 스키마(dict)다 — 넘기면 요청에 함께 실려 LLM이 거기 적은 칸 이름과 꼴대로만 답한다(구조화 출력). 맨 바깥은 object로 두고
                              목록은 칸 하나에 담는다. 적은 칸은 모두 채워져 온다(값이 없을 수 있는 칸은 무엇을 적을지 지시에 적는다). 넘기지 않으면 보통 글로 답한다.
                              돌려줄 것: SOP 표의 줄마다 dict 하나 {'SOP', '항목', '순서', '내용', '근거_문장', '청크_번호'} — 내용 · 근거_문장은 글 하나(없으면 빈 글,
                              근거 문장이 여럿이면 한 칸에 이어 적는다)
                              — 항목 이름과 뜻은 data/session3_sop_table.csv 맨 윗줄과 같다. 더 적을 것이 있으면 키를 더하면 결과 화면에 칸으로 보인다.
                              결과는 output/sop_rows.csv에 쓴다(이번에 돌린 문서의 줄만 바꾼다). 3회차 SOP 표에 같은 SOP가 있으면 항목마다 나란히 보이고,
                              근거 문장마다 원문에 글자 그대로 있는지 보인다.
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import llm_client
from app.utils.common import ANNOUNCE, ANSWER_TOKENS, MAX_REQUESTS, NO_KEY

# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent
llm_client.configure(ROOT, project=True, max_tokens=ANSWER_TOKENS, max_sent=MAX_REQUESTS, announce=ANNOUNCE, no_key=NO_KEY, word='요청', piece=('청크', '청크를'))      # LLM의 답 기록은 output/model_responses/, 접속 값과 키는 이 폴더의 .env

from app.utils import actions      # noqa: E402 — llm_client를 이 폴더로 맞춘 뒤 불러온다
from app.utils.common import Blank, lead, model_message      # noqa: E402
from app.utils.docs import Stop      # noqa: E402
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
