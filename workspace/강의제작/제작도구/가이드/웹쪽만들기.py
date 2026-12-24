"""학생이 링크로 여는 가이드 웹 쪽을 모은다 — `웹에낼것.txt`에 적힌 번호마다 `<N-M>.html` 하나(주소가 짧게 `…/2-2`로 끝나게 이름을 뺀다). `2-8-plus`처럼 적은 줄은
실전반이 더 하는 단계까지 이은 판이다(같은 원고를 `--실전반`으로 짓는다).
GitHub에서 `.github/workflows/guide-web.yml`이 부르고, 이 PC에서는 내기 전에 볼 때 쓴다. 사용: <py> 웹쪽만들기.py --나갈곳 <폴더>"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent
a = argparse.ArgumentParser(); a.add_argument('--나갈곳', type=Path, required=True); out = a.parse_args().나갈곳.resolve(); out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    for no in [x.split()[0] for x in (H / '웹에낼것.txt').read_text(encoding='utf-8').splitlines() if x.strip() and not x.startswith('#')]:
        base = no.removesuffix('-plus'); f = list(H.glob(f'{base}_*.py'))
        if len(f) != 1: raise SystemExit(f'웹에낼것.txt의 {no}: 원고가 {len(f)}개다 — {[x.name for x in f]}')
        subprocess.run([sys.executable, '-X', 'utf8', str(f[0]), '--나갈곳', d, *(['--실전반'] if no != base else [])], check=True); shutil.copyfile(Path(d) / f'{f[0].stem}{no[len(base):]}.html', out / f'{no}.html')
print(sorted(x.name for x in out.iterdir()))
