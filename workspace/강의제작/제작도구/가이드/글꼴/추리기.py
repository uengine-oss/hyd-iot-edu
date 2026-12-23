"""가이드 안에 넣는 글꼴(guide-sans.woff2)을 만든다 — 포털이 쓰는 Pretendard(it/portal/www/vendor/pretendard, SIL OFL 1.1)에서 가이드에 쓰는 글자만 추린다.
언제: 가이드검사가 「글꼴에 없는 글자」를 대면 그 글자를 EXTRA에 더해 다시 돌린다. 함께 쓰는 글자.txt는 가이드검사가 읽는 글자 목록이다.
명령(저장소 루트에서): <py> workspace/강의제작/제작도구/가이드/글꼴/추리기.py <fontTools가 든 site-packages 폴더>
- fontTools는 .venv314에 없어 자리를 받는다(이 PC는 D:/work/claude-skills/.venv-stt/Lib/site-packages). brotli는 .venv314의 cramjam으로 대신한다."""
import sys, types, time
from pathlib import Path
if len(sys.argv) != 2 or not (Path(sys.argv[1]) / 'fontTools').is_dir(): raise SystemExit(__doc__)
sys.path.append(sys.argv[1])
import cramjam
b = types.ModuleType('brotli'); b.MODE_FONT = 2; b.MODE_GENERIC = 0; b.error = Exception
b.decompress = lambda d: bytes(cramjam.brotli.decompress(d)); b.compress = lambda d, mode=0, quality=11, **k: bytes(cramjam.brotli.compress(d, level=11)); sys.modules['brotli'] = b
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
t0 = time.time(); HERE = Path(__file__).resolve().parent; src = HERE.parents[4] / 'it/portal/www/vendor/pretendard'; out = HERE / 'guide-sans.woff2'
hangul = {bytes([a, c]).decode('euc-kr') for a in range(0xB0, 0xC9) for c in range(0xA1, 0xFF)}      # 한글 완성형 2,350자
EXTRA = set('펌엮햝뷁떄됬슾쯧쩜넣뺀뺄꿔꿨썼쌓옮뽑윗훑낱덧맨곧굳')
sym = {chr(c) for r in ((0x20, 0x7F), (0xA0, 0x100), (0x2010, 0x2028), (0x2030, 0x2034), (0x2190, 0x219A), (0x2460, 0x2474), (0x3000, 0x3016), (0x3131, 0x3164)) for c in range(*r)} | set('×÷±≤≥≠≈∞°℃㎜㎏▶▼▲◀●○■□◆◇★☆✓✕…·•—–−⋯₩')
f = TTFont(src / 'PretendardVariable.woff2', recalcTimestamp=False); print('축', [(a.axisTag, a.minValue, a.maxValue) for a in f['fvar'].axes])
o = subset.Options(); o.layout_features = ['kern', 'calt', 'ccmp', 'liga', 'mark', 'mkmk', 'case', 'tnum']; o.hinting = False; o.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]; o.notdef_outline = True
s = subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in hangul | EXTRA | sym]); s.subset(f)
f = instancer.instantiateVariableFont(f, {'wght': (400, 700)})
for r in f['name'].names:
    if r.nameID in (1, 3, 4, 6, 16): r.string = 'HYDGuideSans' if r.nameID == 6 else 'HYD Guide Sans'      # OFL의 이름 규칙 — 고친 글꼴은 원래 이름을 쓰지 않는다
f.flavor = 'woff2'; f.save(out); have = set(f.getBestCmap()); (HERE / '글자.txt').write_text(''.join(map(chr, sorted(have))), encoding='utf-8', newline=''); print(out.name, out.stat().st_size // 1024, 'KB', len(have), '자', round(time.time() - t0, 1), '초'); print('글꼴에 없는 글자', [c for c in sorted(sym | hangul) if ord(c) not in have and c.isprintable()][:40])
