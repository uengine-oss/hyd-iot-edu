"""명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다.

python run.py          받은 원자료 표마다 칸 이름 · 줄 수 · 앞의 몇 줄
python run.py draft    스키마 초안을 내는 기능을 실행한다 — app/features/draft_schema.py의 make_request(data_folder, features_folder)가 만든 부탁을
                       수업 모델에 한 번 보내고(접속 값과 키는 .env), 받은 답을 스키마 표 넷으로 output/schema/에 적은 뒤,
                       스키마의 꼴과 app/features/questions.md의 질문마다 스키마에서 답할 길이 있는지 보인다.
                       같은 부탁이면 다시 보내지 않고 받아 둔 답(output/model_responses/)을 쓴다.

수업 모델에게 받을 답의 꼴(스키마 표 꼴) — JSON 하나:
{
  "클래스": [{"이름": "클래스 이름", "의미": "어떤 대상이 들어가는지 한 문장", "식별자": "인스턴스 하나만 가리키는 값(속성 하나나 여럿의 짝)", "까닭": "그렇게 정한 까닭"}],
  "속성": [{"클래스": "클래스 이름", "이름": "속성 이름", "자료형": "글자 · 수 · 날짜 가운데 하나", "필수": "예 또는 아니오", "까닭": "그렇게 정한 까닭"}],
  "관계": [{"이름": "관계 이름", "시작": "시작 클래스", "종료": "종료 클래스", "카디널리티": "1:1 · 1:N · N:1 · N:M 가운데 하나", "까닭": "그렇게 정한 까닭"}],
  "질문": [{"번호": 1, "출발": "물을 값과 견줄 클래스.속성(앞뒤를 견주면 뒤에 < 나 >)", "따라갈_관계": ["출발에서 답까지 따라갈 관계 이름", "…"],
           "조건": ["더 거는 조건 — 클래스.속성 있음 · 클래스.속성 = 값"], "볼_것": ["답으로 볼 클래스.속성", "…"]}]
}
"질문"에는 questions.md의 질문마다 하나씩, 그 질문의 답을 스키마에서 찾아갈 길을 적는다.
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import llm_client

#UTF8_OUT#
ROOT = Path(__file__).resolve().parent
llm_client.configure(ROOT, project=True)      # 응답 기록은 output/model_responses/, 접속 값과 키는 이 폴더의 .env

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
