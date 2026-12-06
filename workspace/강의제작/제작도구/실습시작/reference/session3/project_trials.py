"""3회차 코딩 랩의 강사 참조 시험 — 갈래 실행 · 랩 사슬 · 검사기 고의 손상 · 완성본 새 폴더 실행 · 경계와 가이드. 학생 ZIP에 넣지 않는다.

사용: HYD_MAIN_ROOT=<main 체크아웃> python project_trials.py <통합반 두 랩과 완성본이 든 --dest 폴더> [--practical <실전반 판단 기능 랩과 완성본이 든 --dest 폴더>] --out <판정 폴더>
판정은 lab_trials.py에 있다: 통합반 두 랩(제공 설비 모델 바이트 대조, 적용 범위 · 1순위 기준 갈래마다 학생 경로로 실행해 손으로 정한 기대와 견주기, 빈 결정 줄에서 멈추기,
랩 사슬, 검사기 고의 손상, 완성본 새 폴더, 경계 · 가이드)과 실전반 판(통합반 판과 얹은 단계 말고는 같은가, 갈래마다 조치 검토 결과, 어긋난 입력에서 멈추기,
검사기 고의 손상, 완성본 새 폴더, 학생 폴더 경계). 어긋나면 「불일치」 줄을 찍고 종료 코드 1 — 결과를 맞추지 말고 원인을 고친다.
"""
from pathlib import Path
import argparse
import json
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import build_session3_lab as L  # noqa: E402
import lab_trials  # noqa: E402

failures, report = [], {}


def fail(msg):
    failures.append(msg)
    print('불일치:', msg.splitlines()[0])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('dest', type=Path)
    ap.add_argument('--practical', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    L.WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=L.WORK, prefix='trials-') as tmp:
        lab_trials.run_all(a.dest.resolve(), Path(tmp), fail, report, practical=a.practical.resolve() if a.practical else None)
    report['불일치'] = failures
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'project_trials.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'불일치 {len(failures)}건 — {a.out / "project_trials.json"}')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
