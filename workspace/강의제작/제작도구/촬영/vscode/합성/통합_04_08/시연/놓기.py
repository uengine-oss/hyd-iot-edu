"""VS Code 5 「매뉴얼 열아홉 편으로 돌려 보기」를 다시 찍을 때, 미리 돌려 둔 결과 화면을 구간마다 촬영 폴더에 놓는다. 이 영상은 학생이 보기만 하고 Codex가 나오지 않는다.

    <py> 놓기.py <구간> <촬영 폴더>      그 구간의 화면을 촬영 폴더의 output/result.html에 놓는다
    <py> 놓기.py 멈춤 <촬영 폴더>        is-01c를 찍은 뒤, 그 폴더에서 돌고 있는 추출(python run.py)만 끄고 .env를 지운다

촬영 폴더는 LABS의 is 줄(segs/lab-common.mjs)이다. 찍는 차례는 이 폴더의 README.md에 있다."""
import shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
화면 = Path(__file__).resolve().parent / '화면'
같은화면 = {'is-02c': 'is-02a', 'is-04a': 'is-03a'}      # 앞 구간의 화면으로 돌아가는 구간


def 놓기(구간, 랩):
    f = 화면 / f'{같은화면.get(구간, 구간)}.html'
    if not f.is_file():
        raise SystemExit(f'{구간}은 결과 화면 구간이 아니다 — ' + ' · '.join(sorted([p.stem for p in 화면.glob('*.html')] + list(같은화면))))
    (랩 / 'output').mkdir(exist_ok=True)
    shutil.copy(f, 랩 / 'output/result.html')
    print(f'{구간} 화면을 놓았다')


def 멈춤(랩):
    import psutil
    끈 = []
    for p in psutil.process_iter(['name', 'cmdline']):
        try:
            if 'run.py' in ' '.join(p.info['cmdline'] or []) and 'python' in (p.info['name'] or '').lower() and Path(p.cwd()).resolve() == 랩.resolve():
                p.kill(); p.wait(10); 끈.append(p.pid)
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            continue
    (랩 / '.env').unlink(missing_ok=True)
    print(f'끈 실행 {끈 or "없음"} · .env {"남음" if (랩 / ".env").exists() else "없음"}')


if __name__ == '__main__':
    if len(sys.argv) != 3 or not (랩 := Path(sys.argv[2])).joinpath('run.py').is_file():
        raise SystemExit(__doc__)
    멈춤(랩) if sys.argv[1] == '멈춤' else 놓기(sys.argv[1], 랩)
