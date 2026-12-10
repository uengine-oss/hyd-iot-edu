"""3회차 실전반이 랩 끝에 얹는 단계의 강사 표(코딩랩 K-10) — 강사 참조라 reference/에만 둔다(코딩랩 K-4).

- 05: 운전팀의 다음 요청(팬 진동이 함께 오를 때)에 강사가 더하는 SOP 둘(매뉴얼 8.1 · 8.2)과 맞는 답 7 · 8.
  바탕 표(session3_answers)에 이 줄을 더한 것이 실전반 05의 마지막 표다. 결정표는 고치지 않는다 — 「지금 해도 되나」 규칙 3(정비 요청)이 두 SOP에 그대로 맞는다.
  구성 요소는 첫 SOP의 기준(그 고장이 생기는 구성 요소 — 오일 쿨러)대로 둔다. 쿨러 팬으로 적은 판도 「이 SOP를 쓰는 설비」가 같아 맞는 판이다(ALT_COMPONENT).
06 실전반의 강사 몫(환산값을 업무 값의 계산식으로)은 reference/session3_judge_answer.py의 NEXT_MEASURES다.
근거 문장은 랩 판 매뉴얼 글자 그대로여야 한다(check — 강사 참조 시험이 부른다).
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_session3 as D  # noqa: E402
import session3_answers as A  # noqa: E402

NONE = A.NONE
FAN_CAUSE = '팬 구동 불량(벨트 슬립 · 베어링 마모)은 사전 확률 0.2로 본다.'
FAN_NEXT = '최근 2분 팬 진동 VS1 평균이 0.9 mm/s 이상이면 HM-8.1 점검으로 넘어간다.'
BELT_WHEN = '벨트 처짐이 기준을 벗어나거나 균열이 보이면 교체한다.'
APPROVER = '승인은 설비보전팀장이 한다.'

_FAN_COMMON = [
    ('적용_대상', '', '쿨러 냉각 성능 상실', A.FAILURE),
    ('구성_요소', '', '오일 쿨러', A.FAILURE),
    ('조치_종류', '', '정비 요청', A.ROOT_ORDER),
    ('완화_근본', '', '근본', FAN_NEXT),
    ('없애는_원인', '', '팬 구동 불량', FAN_CAUSE),
    ('담당_역할', '', '설비보전팀장', APPROVER),
]
SOPS = {
    'SOP-FAN-11': [('이름', '', '쿨러 팬 점검', 'SOP-FAN-11 쿨러 팬 점검 절차')] + _FAN_COMMON + [
        ('작업_전제_조건', '', '매뉴얼에 없음 — 설비를 세워야 하는 작업이라 언제 세울지는 생산 일정과 맞춰 정한다', NONE),
        ('안전_조건', '', '설비를 세우고 현장 패널에서 LOCAL로 바꾼다 — 잠금은 매뉴얼에 없음 — 매뉴얼 담당에게 확인', '설비를 정지하고 현장 패널에서 LOCAL로 전환한다.'),
        ('준비사항', '', '매뉴얼에 없음 — 챙길 도구 · 부품이 적혀 있지 않다', NONE),
        ('수행_단계', '1', '설비를 세우고 현장 패널에서 LOCAL로 바꾼다', '설비를 정지하고 현장 패널에서 LOCAL로 전환한다.'),
        ('수행_단계', '2', '벨트 처짐을 잰다(기준 10~15 mm)', '벨트 처짐을 측정한다 (기준 10~15 mm).'),
        ('수행_단계', '3', '베어링 소음과 표면 온도를 확인한다(60 ℃ 이하)', '베어링 소음과 표면 온도를 확인한다 (60 ℃ 이하).'),
        ('수행_단계', '4', '재가동 뒤 팬 진동 VS1이 0.9 mm/s 아래로 내려왔는지 확인한다', '재가동 후 VS1이 0.9 mm/s 아래로 내려왔는지 확인한다.'),
        ('금지_사항', '', '매뉴얼에 없음 — 하지 말아야 할 일이 적혀 있지 않다', NONE),
        ('완료_확인_기준', '', '재가동 뒤 팬 진동 VS1이 0.9 mm/s 아래', '재가동 후 VS1이 0.9 mm/s 아래로 내려왔는지 확인한다.'),
    ],
    'SOP-FAN-12': [('이름', '', '벨트 교체', 'SOP-FAN-12 벨트 교체 절차')] + _FAN_COMMON + [
        ('작업_전제_조건', '', '점검에서 벨트 처짐이 기준을 벗어났거나 균열을 찾았다', BELT_WHEN),
        ('안전_조건', '', '현장 패널에서 LOCAL로 바꾸고 잠근 것을 확인한다', 'LOCAL 전환과 잠금(LOTO)을 확인한다.'),
        ('준비사항', '', '새 벨트', '새 벨트를 걸고 처짐을 12 mm로 맞춘다.'),
        ('수행_단계', '1', 'LOCAL로 바꾸고 잠근 것을 확인한다', 'LOCAL 전환과 잠금(LOTO)을 확인한다.'),
        ('수행_단계', '2', '옛 벨트를 떼고 풀리 정렬을 점검한다', '구 벨트를 분리하고 풀리 정렬을 점검한다.'),
        ('수행_단계', '3', '새 벨트를 걸고 처짐을 12 mm로 맞춘다', '새 벨트를 걸고 처짐을 12 mm로 맞춘다.'),
        ('수행_단계', '4', '30분 시운전 뒤 냉각 효율 CE가 80 % 이상인지 확인한다', '30분 시운전 뒤 냉각 효율 CE가 80 % 이상인지 확인한다.'),
        ('금지_사항', '', '매뉴얼에 없음 — 하지 말아야 할 일이 적혀 있지 않다', NONE),
        ('완료_확인_기준', '', '30분 시운전 뒤 냉각 효율 CE가 80 % 이상', '30분 시운전 뒤 냉각 효율 CE가 80 % 이상인지 확인한다.'),
    ],
}
CASES = [
    ('7', '원격 자동일 때 쿨러 팬 점검을 정비 요청으로 내기', '원격 자동', 'SOP-FAN-11 쿨러 팬 점검', '0', '허용', '', A.ROOT_ORDER),
    ('8', '현장 패널에서 조작하는 중에 벨트 교체를 정비 요청으로 내기', '현장 제어', 'SOP-FAN-12 벨트 교체', '0', '허용', '', A.ROOT_ORDER),
]
ALT_COMPONENT = ('오일 쿨러', '쿨러 팬')      # 다른 맞는 판 — 구성 요소를 그 SOP가 손대는 쿨러 팬으로 적은 판

def tables():
    """{파일 이름: CSV 글} — 바탕 강사 표(session3_answers)에 실전반 줄을 더한 05의 마지막 표."""
    base = A.tables()
    sop_rows = [(sop, slot, order, text, src) for sop, rows in SOPS.items() for slot, order, text, src in rows]
    return dict(base, **{
        'sop_table.csv': base['sop_table.csv'] + D.csv_text(A.COLUMNS['sop_table.csv'], sop_rows).split('\n', 1)[1],
        'expected_cases.csv': base['expected_cases.csv'] + D.csv_text(A.COLUMNS['expected_cases.csv'], CASES).split('\n', 1)[1]})


def check():
    """근거 문장이 랩 판 매뉴얼 글자 그대로인지, 칸 이름이 제공 코드와 같은지 — 어긋나면 멈춘다."""
    sentences, text = D.manual_sentences(), D.manual_text()
    srcs = [src for rows in SOPS.values() for *_, src in rows] + [c[-1] for c in CASES]
    bad = [src for src in srcs if src and src not in sentences and src not in text]
    unknown = sorted({slot for rows in SOPS.values() for slot, *_ in rows} - set(A.SLOTS))
    if bad or unknown:
        raise SystemExit(f'실전반 강사 표 검사 실패 — 매뉴얼에 없는 근거 문장 {bad} · 모르는 칸 {unknown}')
    return True
