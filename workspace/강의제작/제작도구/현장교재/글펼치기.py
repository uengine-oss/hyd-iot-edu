"""원고의 글을 장마다 줄로 펼친다: [장 열쇠] 글. 윤문을 보내고 되받을 때 쓴다. 쓰는 법: <py> 글펼치기.py <벌> [화면|노트]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import 원고 as 원고틀  # noqa: E402
뺄 = {'그림', '자리', '꼴', '번호', '아이콘', '과정', '구분', '단들', '머리들', '쓰는것', '고른것'}


def 펼침(값, 길=()):
    if isinstance(값, str):
        yield 길, 값
    elif isinstance(값, dict):
        for k, v in 값.items():
            if k not in 뺄 and k != '노트':
                yield from 펼침(v, 길 + (k,))
    elif isinstance(값, list):
        for i, v in enumerate(값):
            yield from 펼침(v, 길 + (i,))


def 줄들(장들, 무엇=None):
    for n, 장 in enumerate(장들, 1):
        out = []
        if 무엇 != '노트':
            out += [('.'.join(map(str, 길)), 글) for 길, 글 in 펼침(장)]
        if 무엇 != '화면':
            out += [(f'노트 {i}', 말) for i, 말 in enumerate(장['노트'], 1)]
        yield n, 장, out


if __name__ == '__main__':
    for n, 장, out in 줄들(원고틀.읽기(sys.argv[1]).장들, sys.argv[2] if len(sys.argv) > 2 else None):
        print(f'\n## {n}장. {장["제목"]}  ({장.get("꼴") or 장["그림"]})')
        for k, 글 in out:
            print(f'[{k}] {글}')
