"""가이드 원고가 지어질 때 여는 파일이 모두 웹을 만드는 서버에도 있는지 본다. 서버는 저장소를 다 받지 않고 `.github/workflows/guide-web.yml`의 sparse-checkout에 적힌 자리만 받는다.
그 밖의 파일을 하나라도 열면 이 PC에서는 잘 지어지지만, 내는 날 서버에서 멈춰 다른 회차 쪽까지 하나도 바뀌지 않는다(4회차 원고가 녹화 단계표를 읽어 걸렸다 — 2026-12-24).
언제: 새 번호를 `웹에낼것.txt`에 더하기 전에. 걸리면 그 자리를 yml에 더하거나 원고가 그 파일을 읽지 않게 한다.
사용: <py> 여는파일.py <N-M | N-M-plus> …        걸린 것이 있으면 종료 1"""
import os, re, runpy, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parents[3]; YML = ROOT / '.github/workflows/guide-web.yml'
sys.path.insert(0, str(H)); sys.stdout.reconfigure(encoding='utf-8')
from 웹쪽만들기 import script


def 받는자리():
    글 = YML.read_text(encoding='utf-8'); m = re.search(r'sparse-checkout: \|\n((?: +/.*\n)+)', 글)
    if not m: raise SystemExit(f'{YML}: sparse-checkout 목록을 찾지 못했다')
    return [re.compile(re.escape(l.strip().lstrip('/')).replace(r'\*', '[^/]*') + ('.*' if l.strip().endswith('/') else '$')) for l in m[1].splitlines()]


def 한쪽(no):
    """원고 하나를 지으며 연 저장소 파일을 한 줄에 하나씩 찍는다(듣는 고리는 뗄 수 없어 프로세스를 따로 쓴다)."""
    뿌리 = os.path.normcase(str(ROOT)) + os.sep; 본 = set()
    def 듣기(이름, 값):
        if 이름 in ('open', 'os.listdir', 'os.scandir') and 값 and isinstance(값[0], (str, bytes, os.PathLike)):
            p = os.path.abspath(os.fsdecode(값[0]))
            if os.path.normcase(p).startswith(뿌리): 본.add(p[len(뿌리):].replace('\\', '/') + ('' if 이름 == 'open' else '/'))
    sys.dont_write_bytecode = True; sys.addaudithook(듣기); f = script(no)
    with tempfile.TemporaryDirectory() as d:
        sys.argv = [str(f), '--나갈곳', d, *(['--실전반'] if no.endswith('-plus') else [])]
        with open(os.devnull, 'w', encoding='utf-8') as 버림: 말, sys.stdout = sys.stdout, 버림; runpy.run_path(str(f), run_name='__main__'); sys.stdout = 말
    print('\n'.join(sorted(x for x in 본 if not x.startswith('.venv') and '__pycache__' not in x)))


if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    if sys.argv[1] == '--한쪽': 한쪽(sys.argv[2]); sys.exit()
    자리, 걸림 = 받는자리(), 0
    for no in sys.argv[1:]:
        r = subprocess.run([sys.executable, '-X', 'utf8', __file__, '--한쪽', no], capture_output=True, text=True, encoding='utf-8')
        if r.returncode: raise SystemExit(f'{no}: 원고가 지어지지 않았다\n{r.stderr[-1500:]}')
        연 = r.stdout.split('\n')[:-1]; 밖 = [x for x in 연 if not any(p.match(x) for p in 자리)]; 걸림 += len(밖)
        print(f'{no}: 연 저장소 파일 {len(연)}개 · 서버에 없는 것 {len(밖)}개' + ''.join('\n  ' + x for x in 밖))
    sys.exit(bool(걸림))
