"""회차 구성표(구성표.md)를 구성.json에서 만든다(대본 S-13). 손으로 고치지 않는다.

python workspace/강의제작/제작도구/구성/구성표.py workspace/강의제작/제작도구/구성/통합반/<NN>회차/구성.json

- 낭독 추정은 실제 강사 복제 음성으로 맞춘 계수(workspace/강의제작/제작도구/촬영/시간계수.json)로 잰다(시간계산.py script_seconds — 대본시간.py와 같은 함수).
- 학습 대기는 대본의 `> [대기 N초]`를 따로 센다. 실습 대본(kind practice)은 실습 큐로 재므로(시간계산.py estimate) 여기서 재지 않는다.
- 구성.json의 `rows`(실라버스 행: kind · title · minutes · slides)가 있으면 행별 배정과 범위 전체의 낭독을 나란히 낸다. 본문만의 하한은 덱측정.py에서 확인한다.
- pptx_sha256은 지금 PPTX의 해시로 다시 적는다. 이론 영상이 없는 회차(실습만 — 7회차, 2026-12-18)는 pptx · slide_count · deck · 행의 slides를 두지 않고 단위에 실습 대본만 적는다. 그러면 행 표는 배정만 내고, 셋 가운데 하나라도 남아 있으면 멈춘다.
- 머리 제목은 구성.json 경로의 <과정>/<NN>회차에서 만든다(`통합반 5회차`). 경로가 그 꼴이 아니면 멈춘다.
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'workspace/강의제작/제작도구/촬영'))
from 시간계산 import load_coef, script_seconds  # noqa: E402

COURSES = ('통합반',)   # 이론 교재는 두 반 · 온라인 · 현장 수업이 같이 쓰는 한 벌이라 구성은 통합반 자리에만 있다(공통 C-4)


def heading(cfg_path: Path) -> str:
    course, session = cfg_path.parent.parent.name, cfg_path.parent.name
    m = re.fullmatch(r'(\d{2})회차', session)
    if course not in COURSES or not m:
        raise SystemExit(f"{cfg_path}: 경로가 <과정>/<NN>회차/구성.json 꼴이 아니다 — 과정 「{course}」(허용 {' · '.join(COURSES)}), 회차 폴더 「{session}」")
    return f'{course} {int(m[1])}회차'


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    cfg_path = Path(sys.argv[1]).resolve()
    title = heading(cfg_path)
    cfg = json.loads(cfg_path.read_text('utf8'))
    base = cfg_path.parent
    k = load_coef()
    theory = 'pptx' in cfg   # 이론 영상이 없는 회차(실습만)는 pptx · slide_count · 행의 slides를 두지 않는다
    if theory:
        pptx = (base / cfg['pptx']).resolve()
        cfg['pptx_sha256'] = hashlib.sha256(pptx.read_bytes()).hexdigest()
    elif any(u['kind'] == 'pptx' for u in cfg['units']) or 'slide_count' in cfg or any('slides' in r for r in cfg.get('rows', [])):
        raise SystemExit(f'{cfg_path}: pptx가 없는데 이론 단위 · slide_count · 행의 slides가 있다 — 이론이 있으면 pptx를, 실습만이면 그 셋을 빼라')
    sec = {}  # 장 번호 → 낭독 초
    unit_rows, wait_total = [], 0
    for u in cfg['units']:
        f = (base / u['file']).resolve()
        rel = Path(u['file']).as_posix()
        if u['kind'] != 'pptx':
            label = '실습 대본'
            if u.get('status'):
                label += f" · {u['status']}"
            unit_rows.append(f"| [{f.name}]({rel}) | {label} | 실습 큐로 잼 | — |")
            continue
        body = f.read_text('utf8')
        slides = script_seconds(body, k)
        total = 0.0
        for n, (s, _) in slides.items():
            sec[n] = s
            total += s
        wait = sum(int(x) for x in re.findall(r'^> \[대기 (\d+)초\]', body, re.M))
        wait_total += wait
        a, b = u['slides']
        if sorted(slides) != list(range(a, b + 1)):
            raise SystemExit(f'{f}: [SLIDE NN]이 구성.json의 {a}~{b}장과 다르다 — {sorted(slides)}')
        unit_rows.append(f"| [{f.name}]({rel}) | {a}~{b} | {total / 60:.1f}분 | {wait}초 |")
    if theory and sorted(sec) != list(range(1, cfg['slide_count'] + 1)):
        raise SystemExit(f'{cfg_path}: 대본이 덮는 장이 1~{cfg["slide_count"]}장이 아니다')
    out = [f"# {title} — 구성표", '',
           '`workspace/강의제작/제작도구/구성/구성표.py`가 구성.json에서 만든다. 손으로 고치지 않는다. 분할 대본이 수정 원본이고 제목 · 제작 표시는 낭독하지 않는다.', '',
           '| 단위 파일 | PPTX 장 / 상태 | 낭독 추정 | 학습 대기 |', '|---|---|---:|---:|', *unit_rows, '',
           f"진행 순서: {cfg['playback']}", '']
    if cfg.get('rows') and theory:
        out += ['| 구분 | 실라버스 행 | 배정 | 장 | 행 전체 낭독 추정 |', '|---|---|---:|---|---:|']
        for r in cfg['rows']:
            a, b = r['slides']
            s = sum(sec[n] for n in range(a, b + 1))
            out.append(f"| {r['kind']} | {r['title']} | {r['minutes']}분 | {a}~{b} | {s / 60:.1f}분 |" if r.get('minutes') is not None
                       else f"| {r['kind']} | {r['title']} | — | {a}~{b} | {s / 60:.1f}분 |")
        out.append('')
    elif cfg.get('rows'):
        out += ['| 구분 | 실라버스 행 | 배정 |', '|---|---|---:|']
        out += [f"| {r['kind']} | {r['title']} | {r['minutes']}분 |" if r.get('minutes') is not None
                else f"| {r['kind']} | {r['title']} | — |" for r in cfg['rows']]
        out.append('')
    lc = k['lecture']
    out += [f"PPTX {cfg['slide_count']}장. 이론 대본 낭독 추정 합 {sum(sec.values()) / 60:.1f}분, 학습 대기 {wait_total}초 별도. "
            f"계수는 강사 복제 음성 이론 영상 {lc['slides']}장으로 맞춘 값(장 시간 = {lc['scale']}×말 길이 + {lc['per_slide']}초)이고, "
            '낭독 추정이지 조작 · AI 대기 · 실습 진행 시간이 아니다. 실습 행은 간지와 소개 장의 낭독만 센다. 행 전체 낭독에는 간지 등 본문 밖 장도 들어간다. 이론 본문 시간 하한은 덱측정.py로 확인한다.', ''] if theory else \
           ['이론 영상이 없는 회차다(실습만). 실습 대본의 길이는 실습 큐로 잰다(`촬영/vscode/대본도구.py 길이`).', '']
    (base / '구성표.md').write_text('\n'.join(out), encoding='utf8', newline='\n')
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
    print(f"{base / '구성표.md'}: 낭독 {sum(sec.values()) / 60:.1f}분, 대기 {wait_total}초")


if __name__ == '__main__':
    main()
