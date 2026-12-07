"""명령 하나를 실행하고 실제 결과를 output/result.html에 표시한다.

python run.py               받은 모델(data/model)의 스키마와 개수
python run.py db            이 폴더 전용 랩 DB를 켜고, 받은 모델과 랩 DB의 개수를 짝지어 본다
python run.py constraints   app/features/constraints.cypher의 유일 제약을 건다
python run.py load          app/features/load.cypher로 모델을 넣고, 개수 · 관계 방향 · 자료형을 모델과 짝지어 본다
python run.py clear         이 폴더의 랩 DB에서 노드와 관계를 모두 지운다(유일 제약은 남는다) — 넣는 쿼리를 고친 뒤 다시 넣기 전에
python run.py ask [번호]     app/features/questions.cypher의 질문 쿼리를 돌려 기대 답과 견준다(번호를 빼면 모든 질문)
"""
from pathlib import Path
import argparse
import json
import os
import sys
import webbrowser

from app.utils import actions, results
from app.ui.render import page

#UTF8_OUT#
ROOT = Path(__file__).resolve().parent


def local(exc):
    """멈춘 까닭의 글에서 이 폴더의 절대 경로를 뗀다 — 화면과 터미널에 학생 PC의 경로를 보이지 않는다."""
    text = str(exc)
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text.replace('\\', '/')


def say(block):
    """터미널에도 화면의 글을 찍는다 — 학생이 터미널 출력을 Codex에게 붙여 주면 무엇이 걸렸는지 알게."""
    kind = block['kind']
    if kind == 'verdict':
        return [block['text'] + (' — ' + block['detail'] if block.get('detail') else '')]
    if kind in ('note', 'error'):
        return [(block.get('title') or '') + (': ' if block.get('title') else '') + block['text']]
    if kind == 'link':
        return [f'{block["text"]}: {block["url"]}']
    if kind == 'cards':
        out = [f'[{block["title"]}]'] if block.get('title') else []
        for c in block['items']:
            out.append(f'- {c["title"]}' + (f' ({c["badge"]})' if c.get('badge') else '') + (f': {c["text"]}' if c.get('text') else ''))
            out += [f'    {x[0]}: {x[1]}' if isinstance(x, (list, tuple)) else f'    {x}' for x in c.get('lines', [])]
        return out
    if kind == 'bars':
        return [f'[{block["title"]}] ' + ' ↔ '.join(block['heads'])] + [f'    {k}: {a} ↔ {b}' + ('' if a == b else '  (다름)') for k, a, b in block['items']]
    if kind == 'table':
        return [f'[{block["title"]}] {len(block["rows"])}줄'] + ['    ' + ' · '.join(str(c) for c in row) for row in block['rows'][:12]]
    return []


def main():
    parser = argparse.ArgumentParser(description=actions.TITLE)
    parser.add_argument('action', nargs='?', default='model', choices=actions.COMMANDS)
    parser.add_argument('number', nargs='?', type=int, help='ask에서 물을 질문 번호')
    parser.add_argument('--no-open', action='store_true', help='브라우저를 열지 않습니다')
    args = parser.parse_args()
    if args.number is not None and args.action != 'ask':
        parser.error('번호는 ask 뒤에만 씁니다.')
    title, function = actions.COMMANDS[args.action]
    summary, ok = {}, False
    try:
        out = function({'number': args.number})
        blocks, ok, summary = out['blocks'], out['ok'], out['summary']
    except results.Blank as exc:
        blocks = [results.note('아직 비어 있습니다: ' + local(exc))]
    except results.Stop as exc:
        blocks = [results.error('확인 필요', local(exc))]
    except Exception as exc:
        blocks = [results.error('실행 확인 필요 ' + results.where(exc), local(exc))]
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    target.write_text(page(actions.TITLE, title, blocks), encoding='utf-8', newline='\n')
    (output / 'result.json').write_text(json.dumps({'action': args.action, 'number': args.number, 'ok': ok, 'summary': summary, 'blocks': blocks},
                                                   ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(title)
    for block in blocks:
        for line in say(block):
            print(line)
    print('결과: output/result.html' + (' — 열린 화면에서 F5로 새로 고침합니다.' if not first else ''))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
