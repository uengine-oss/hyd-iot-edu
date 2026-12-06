"""3회차 코딩 랩 생성 진입점 — 지정한 랩 하나만 build_session3_lab.py로 만든다. 다른 랩 · 강사 참조는 다시 만들지 않는다.

criteria  통합반 조치 기준 만들기 action-criteria-lab(실전반도 이 ZIP을 그대로 받는다 — 코딩랩 K-10)
judge     통합반 판단 기능 만들기 judgement-lab
review    실전반 판단 기능 만들기 judgement-lab — 통합반 판에 끝 한 단계 「조치 검토 결과」만 얹은 판(코딩랩 K-10)

python build_session3_projects.py criteria|judge|review --dest 작업/<작업 폴더>/검사/<새 폴더> [--completed]
python build_session3_projects.py criteria|judge|review --apply [--completed]
  --dest  검증 사본(package-index에 등록하지 않음)   --apply  검증 사본을 만든 뒤 그 랩 하나만 정본 자리에 바꿔 끼우고 등록
  --completed  학생용 완성본(실습 ZIP 밖의 별도 묶음)도 강사 참조 기본 갈래 채움으로 실제 실행해 만든다(유료 AI 호출 없음)
강사 참조 시험: python reference/session3/project_trials.py <통합반 --dest 폴더> [--practical <실전반 --dest 폴더>] --out <판정 폴더>
"""
from pathlib import Path
import argparse
import sys

import build_session3_lab

LABS = {'criteria': ('criteria', '통합반'), 'judge': ('judge', '통합반'), 'review': ('judge', '실전반')}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=sorted(LABS))
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('--dest', type=Path, help='작업/ 아래 새 검증용 부모 폴더; 목록은 등록하지 않음')
    dest.add_argument('--apply', action='store_true', help='검증 사본을 만든 뒤 그 랩 하나만 정본 자리에 바꿔 끼우고 등록')
    parser.add_argument('--completed', action='store_true')
    args = parser.parse_args()
    kind, course = LABS[args.lab]
    return build_session3_lab.generate(kind, dest=args.dest, apply=args.apply, with_completed=args.completed, course=course)


if __name__ == '__main__':
    sys.exit(main())
