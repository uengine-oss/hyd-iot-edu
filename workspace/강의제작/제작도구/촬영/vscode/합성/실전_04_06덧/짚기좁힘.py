"""xl-08b — 답안지 파일(expected_answers.csv)을 연 장면에서 줄 전체를 칠하던 띠 둘을 조치 이름만큼으로 좁힌다. 자리는 편집기 화면을 확대해 잰 CSS px다.
언제: 이 구간을 다시 묶어 기다림줄이기.py까지 돌린 뒤 · 합성 앞에 한 번. 사용: <py> 짚기좁힘.py [--보기]"""
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
f = Path(__file__).resolve().parents[7] / '작업/촬영/vscode/k4_06p-xl-08b-줄임/timing.json'; d = json.loads(f.read_text(encoding='utf-8')); h = d['highlights']
새 = [[(575.1, 537.77, 185.7), (1038.2, 556.77, 68.7), (483.4, 575.76, 191.5), (539.6, 613.77, 223.2)],
     [(567.9, 138.77, 171.8), (585.7, 176.77, 257.7), (618.8, 214.76, 258.2), (1027.7, 252.77, 84.5), (483.4, 271.77, 78.7), (711.4, 309.77, 196.8)]]
if '--보기' in sys.argv:
    for x in h[:2]: print({k: (v if k != 'rects' else f'{len(v)}개 {v}') for k, v in x.items()})
    sys.exit()
for x, 줄 in zip(h, 새): x['rects'] = [[a, b, w, 18.99] for a, b, w in 줄]
f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n'); print('좁힘', [len(x['rects']) for x in h[:2]])
