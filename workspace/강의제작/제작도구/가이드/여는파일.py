"""가이드 원고를 웹을 만드는 서버와 같은 조건으로 지어 본다. 서버는 저장소를 다 받지 않고 `.github/workflows/guide-web.yml`의 sparse-checkout에 적힌 자리만 받는다.
원고가 그 밖의 파일을 꼭 읽어야 하면 이 PC에서는 잘 지어지지만 내는 날 서버에서 멈춰, 다른 회차 쪽까지 하나도 바뀌지 않는다(4회차 원고가 녹화 단계표를 읽어 걸릴 뻔했다 — 2026-12-24).
언제: 새 번호를 `웹에낼것.txt`에 더하기 전에. 걸리면 그 자리를 yml에 더하거나 원고가 그 파일을 읽지 않게 한다.
사용: <py> 여는파일.py <N-M | N-M-plus> …        멈추거나, 이 PC에서 지은 쪽과 다르게 지어지면 종료 1
하는 일: 같은 원고를 두 번 짓는다 — 그대로 한 번, 서버에 없는 저장소 파일이 이 PC에도 없는 것처럼 숨기고 한 번. 없으면 건너뛰게 쓴 원고는 두 쪽이 같아 지나간다."""
import os, re, runpy, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parents[3]; YML = ROOT / '.github/workflows/guide-web.yml'
sys.path.insert(0, str(H)); sys.stdout.reconfigure(encoding='utf-8')
from 웹쪽만들기 import script


def 받는자리():
    글 = YML.read_text(encoding='utf-8'); m = re.search(r'sparse-checkout: \|\n((?: +/.*\n)+)', 글)
    if not m: raise SystemExit(f'{YML}: sparse-checkout 목록을 찾지 못했다')
    return [l.strip().strip('/') for l in m[1].splitlines()]


def 숨기기(자리):
    """서버에 없는 저장소 파일 · 폴더를 없는 것으로 보이게 한다. 여는 것은 듣는 고리가, 있는지 묻는 것은 아래 다섯 함수가 막는다."""
    뿌리 = os.path.normcase(str(ROOT)) + os.sep
    꼴 = [re.compile(re.escape(os.path.normcase(x)).replace(r'\*', r'[^\\/]*') + r'(?:$|[\\/])') for x in 자리]
    위 = {os.path.normcase('/'.join(x.split('/')[:i])) for x in 자리 for i in range(1, len(x.split('/')))}      # 받는 자리로 내려가는 길의 폴더는 서버에도 있다

    def 없다(p):
        try: q = os.path.normcase(os.path.abspath(os.fsdecode(p)))
        except (TypeError, ValueError): return False
        if not q.startswith(뿌리): return False
        r = q[len(뿌리):]
        return not (r.startswith('.venv') or r in 위 or any(k.match(r) for k in 꼴))

    def 듣기(이름, 값):
        if 이름 in ('open', 'os.listdir', 'os.scandir') and 값 and isinstance(값[0], (str, bytes, os.PathLike)) and 없다(값[0]):
            raise FileNotFoundError(2, '웹을 만드는 서버에 없는 파일', os.path.relpath(os.fsdecode(값[0]), ROOT))
    for 이름, 없을때 in (('exists', False), ('lexists', False), ('isfile', False), ('isdir', False)):
        setattr(os.path, 이름, (lambda f, v: lambda p: v if 없다(p) else f(p))(getattr(os.path, 이름), 없을때))
    원 = os.stat

    def 상태(p, *a, **k):
        if 없다(p): raise FileNotFoundError(2, '웹을 만드는 서버에 없는 파일', str(p))
        return 원(p, *a, **k)
    os.stat = 상태; sys.addaudithook(듣기)


def 짓기(no, 숨김, d):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', __file__, '--짓기', no, d, *(['--숨김'] if 숨김 else [])], capture_output=True, text=True, encoding='utf-8')
    f = script(no); plus = '-plus' if no.endswith('-plus') else ''
    return r, (Path(d) / f'{f.stem}{plus}.html')


if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    if sys.argv[1] == '--짓기':
        no, d = sys.argv[2:4]; f = script(no); 자리 = 받는자리(); 숨김 = '--숨김' in sys.argv
        sys.argv = [str(f), '--나갈곳', d, *(['--실전반'] if no.endswith('-plus') else [])]
        if 숨김: 숨기기(자리)
        runpy.run_path(str(f), run_name='__main__'); sys.exit()
    걸림 = 0
    for no in sys.argv[1:]:
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            r, 그대로 = 짓기(no, False, a)
            if r.returncode: raise SystemExit(f'{no}: 이 PC에서도 지어지지 않는다\n{r.stderr[-1500:]}')
            r, 서버 = 짓기(no, True, b)
            if r.returncode: 걸림 += 1; print(f'{no}: 서버에서 멈춘다 — {r.stderr.strip().splitlines()[-1][:400]}')
            elif 그대로.read_bytes() != 서버.read_bytes(): 걸림 += 1; print(f'{no}: 지어지지만 이 PC에서 지은 쪽과 다르다 — 서버에 없는 파일이 글이나 사진에 쓰인다')
            else: print(f'{no}: 서버에서도 똑같이 지어진다')
    sys.exit(bool(걸림))
