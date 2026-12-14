"""학생이 링크로 여는 가이드 웹 쪽을 모은다 — 다 쓴 원고마다 `<N-M>.html` 하나(주소가 짧게 `…/2-2`로 끝나게 이름을 뺀다).
이름이 `_앞부분`으로 끝나는 원고는 아직 다 쓰지 않은 것이라 뺀다. 사용: <py> 웹쪽만들기.py --나갈곳 <폴더>"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path
a = argparse.ArgumentParser(); a.add_argument('--나갈곳', type=Path, required=True); out = a.parse_args().나갈곳.resolve(); out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    for f in sorted(Path(__file__).resolve().parent.glob('[0-9]*-[0-9]*_*.py')):
        if f.stem.endswith('_앞부분'): continue
        subprocess.run([sys.executable, '-X', 'utf8', str(f), '--나갈곳', d], check=True); shutil.copyfile(Path(d) / f'{f.stem}.html', out / f'{f.stem.split("_")[0]}.html')
print(sorted(x.name for x in out.iterdir()))
