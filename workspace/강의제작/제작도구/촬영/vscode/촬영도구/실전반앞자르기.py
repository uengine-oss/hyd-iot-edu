"""실전반 VS Code 영상의 앞 조각 — 통합반 편의 합성 출력에서, 실전반이 덧붙임으로 바꿔 듣는 끝 구간(정리 · 끝말)을 뺀 앞부분을 자른다.
실전반 영상은 통합반 편에 덧붙임 편을 이어 붙인 것이다(「강사말」 「코딩 랩」 — 정리와 끝인사는 맨 끝에 한 번). 자른 앞 조각과 덧붙임 편의 합성 출력을 join.py로 잇는다.
쓰는 법(저장소 루트): <py> <이 파일> <통합 합성 출력 폴더> <빼는 첫 구간> <자른 조각 이름.mkv>
  예: <py> … 작업/촬영/vscode/v4_07_a iu-09a 작업/촬영/최종_4회차/잇기/07_앞.mkv
      <py> workspace/강의제작/제작도구/촬영/포털/촬영도구/join.py <실전반 영상.mp4> 07_앞.mkv:07_앞.srt <덧 합성.mp4>:<덧 자막.srt>
자르는 때는 verification.json의 구간 길이를 더해 그 구간이 시작하는 때로 정한다. 그 앞뒤 말이 자르는 때에 걸치거나 구간이 없으면 멈춘다. 영상 · 소리는 다시 굽지 않고 옮긴다(끝을 자르는 것이라 키 프레임과 상관없다).
조각은 mkv로 둔다 — ffmpeg 9.0.2는 소리까지 그대로 옮겨 mp4로 쓰면 장 시각을 엉뚱하게 적는다(4회차 갱신 편 — 장 여섯이 1분 48초에 몰림). 쓴 뒤 장을 다시 읽어 견준다."""
import json, os, re, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
if len(sys.argv) != 4 or not sys.argv[3].endswith('.mkv'): sys.exit(__doc__)
src, cut, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
ff = os.environ.get('FFMPEG') or sys.exit('FFMPEG 환경변수에 ffmpeg 자리를 준다'); fp = str(Path(ff).with_name(Path(ff).name.replace('ffmpeg', 'ffprobe')))
v = json.loads((src / 'verification.json').read_text(encoding='utf-8')); mp4 = src / v['output']
at = [i for i, s in enumerate(v['segments']) if re.search(rf'-{re.escape(cut)}(?:-|$)', s['segment'])]
if len(at) != 1: sys.exit(f'{src.name}: 구간 {cut}이 {len(at)}개')
T = sum(s['used_ms'] for s in v['segments'][:at[0]]) / 1000


def sec(s): h, m, r = s.replace(',', '.').split(':'); return int(h) * 3600 + int(m) * 60 + float(r)
def st(t): ms = round(t * 1000); return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'


blocks = [b.split('\n') for b in re.split(r'\n\s*\n', (src / '자막.srt').read_text(encoding='utf-8').strip()) if b.strip()]
keep, drop = [], []
for n, tm, *tx in blocks:
    a, e = (sec(x.strip()) for x in tm.split('-->'))
    if a < T < e: sys.exit(f'자르는 때 {T:.2f}초에 말이 걸친다: {" ".join(tx)[:60]}')
    (keep if a < T else drop).append((a, e, tx))
if not keep or not drop: sys.exit(f'자르는 때 {T:.2f}초 앞이나 뒤에 말이 없다')
def 장(f): return [(float(c['start_time']), float(c['end_time']), c['tags']['title']) for c in json.loads(subprocess.run([fp, '-v', 'error', '-show_chapters', '-of', 'json', str(f)], capture_output=True, text=True, encoding='utf-8', check=True).stdout)['chapters']]


ch = [(a, min(b, T), t) for a, b, t in 장(mp4) if a < T - .05]
out.parent.mkdir(parents=True, exist_ok=True)
subprocess.run([ff, '-v', 'error', '-y', '-i', str(mp4), '-t', f'{T - .002:.3f}', '-map', '0:v', '-map', '0:a', '-map_chapters', '0', '-c', 'copy', str(out)], check=True)
쓴 = 장(out)      # 원본의 장을 물려받는다 — 2ms 앞에서 잘라, 자르는 때에 시작하는 장이 빈 채로 남지 않게 한다
if len(쓴) != len(ch) or any(abs(x[0] - y[0]) > .2 or x[2] != y[2] for x, y in zip(쓴, ch)): sys.exit(f'{out.name}: 장이 어긋나게 적혔다 — {[(round(a, 1), t) for a, _, t in 쓴]}')
out.with_suffix('.srt').write_text('\n\n'.join('\n'.join([str(i), f'{st(a)} --> {st(e)}', *tx]) for i, (a, e, tx) in enumerate(keep, 1)) + '\n', encoding='utf-8', newline='\n')
print(f'{out.name}: 앞 {T:.2f}초 · 자막 {len(keep)}개 · 장 {len(ch)}개({ch[-1][2]})\n  남긴 끝말 {keep[-1][1]:.2f}초 「{" ".join(keep[-1][2])[-50:]}」\n  뺀 첫말 {drop[0][0]:.2f}초 「{" ".join(drop[0][2])[:50]}」 외 {len(drop) - 1}개')
