"""명령 하나를 실행하고 실제 결과를 output/result.html에 표시한다.

python run.py              받은 원자료 표마다 칸 이름 · 줄 수 · 앞의 줄
python run.py build        내 표대로 인스턴스와 연결을 만들고 넣기 전 검증 — 통과하면 output/schema.json · output/graph.json
python run.py ask [번호]    질문마다 길을 찾아 답을 모으고 기대 답과 견준다(번호를 빼면 모든 질문)
"""
from pathlib import Path
import argparse
import json
import os
import sys
import webbrowser

from app.utils import actions, results
from app.ui.render import page

# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent


def local(exc):
    """멈춘 까닭의 글에서 이 폴더의 절대 경로를 뗀다 — 화면과 터미널에 학생 PC의 경로를 보이지 않는다."""
    text = str(exc)
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text.replace('\\', '/')


def say(block):
    """터미널에도 화면의 글을 찍는다 — Codex가 터미널 출력만 보고도 무엇이 걸렸는지 알게."""
    kind = block['kind']
    if kind == 'verdict':
        return [block['text'] + (' — ' + block['detail'] if block.get('detail') else '')]
    if kind in ('note', 'error'):
        return [(block.get('title') or '') + (': ' if block.get('title') else '') + block['text']]
    if kind == 'cards':
        out = [f'[{block["title"]}]'] if block.get('title') else []
        for c in block['items']:
            out.append(f'- {c["title"]}' + (f' ({c["badge"]})' if c.get('badge') else '') + (f': {c["text"]}' if c.get('text') else ''))
            out += [f'    {x[0]}: {x[1]}' if isinstance(x, (list, tuple)) else f'    {x}' for x in c.get('lines', [])]
        return out
    if kind == 'table':
        return [f'[{block["title"]}] {len(block["rows"])}줄'] + ['    ' + ' · '.join(str(c) for c in row) for row in block['rows'][:12]]
    if kind == 'pair':
        return ([f'[{block["title"]}]'] if block.get('title') else []) + [line for item in block['items'] for line in say(item)] + ([block['note']] if block.get('note') else [])
    if kind == 'graph':      # 그림도 글로 — 노드와 관계 줄(A -REL→ B). 관계가 없으면 노드만
        shown = {n['id']: n['text'] for n in block['nodes']}
        links = [f'    {shown.get(x["a"], x["a"])} -{x["text"]}→ {shown.get(x["b"], x["b"])}' for x in block['links']]
        return [f'[{block["title"]}]'] + (links[:12] + (['    …'] if len(links) > 12 else []) if links else ['    ' + ' · '.join(shown.values())])
    if kind == 'source':
        return [f'[{block["title"]}]'] + [f'    {n}: {t}' for n, t in block['lines']]
    return []


def main():
    parser = argparse.ArgumentParser(description=actions.TITLE)
    parser.add_argument('action', nargs='?', default='sources', choices=actions.COMMANDS)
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
