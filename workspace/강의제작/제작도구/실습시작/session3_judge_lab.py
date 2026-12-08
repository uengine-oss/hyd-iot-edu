"""통합반 · 실전반 3회차 VS Code 06 — 판단 기능 만들기(judgement-lab).

목표 하나: 경보 상황 하나를 넣으면 후보마다 해도 되는지와 그 까닭, 해도 되는 것들의 순위와 까닭이 나오는 판단 기능을 만든다.
차례(진행안 정본 — 작업 폴더 흐름_초안.md 3절): 판정 기능(작게) → 정답 상황으로 시험 → 경보 상황 판정과 예상 유온 → 결정표에 인터록 행 더하기 →
견줄 성과 고르기(초안 → 강사가 고름) → 원으로 견주기 → 한 후보 손으로 확인 → 가정값 바꿔 보기.
- 자료: data_session3.write_judge(매뉴얼 · 설비 자료 · 경보 상황 · 업무 값 · 조치별 설정). 05 강사의 마지막 표 넷(session3_answers)은 app/features/에 넣는다 —
  학생이 결정표에 줄을 더하고, 자기 05 결과로 바꿔 넣어도 된다(코딩랩 K-9).
- 제공 코드: session3_shared/(표 읽기 · 화면), session3_judge/의 forecast.py(예상 유온 — 설비 모델과 같은 식, 상수는 main plant_model과 견줘 다르면 멈춤) ·
  money.py(성과 셈의 산수) · actions.py(후보 고르기 · 학생 판정 기능 부르기 · 견주기) · run.py. 빈 판정 기능은 judge_blank.py.
- 강사 참조: reference/session3_judge_answer.py.
build_session3_projects.py가 build(folder, course)를 부른다.
"""
from pathlib import Path
import re

import data_session3 as D
import lab_frame as F
import session2_project_guides as G
import session2_requests as R
import session3_answers as A
import session3_criteria_lab as C
from lab_package import system_root
from project_layout import write_metadata

HERE = Path(__file__).resolve().parent
SHARED = HERE / 'session3_shared'
PROVIDED = HERE / 'session3_judge'
FOLDER = 'judgement-lab'
TITLE = '설비 조건별 최적의 조치를 비교하는 판단 기능 만들기'
PURPOSE = ('앞 실습에서 만든 조치 기준 표(SOP 표와 결정표)를 읽어, 경보 상황 하나를 넣으면 조치 후보마다 해도 되는지와 그 까닭을 내는 판정 기능을 만듭니다. '
           '이어서 이론에서 배운 대로 안 되는 후보를 먼저 거르고, 남은 후보만 견줄 성과를 원으로 바꿔 순위를 냅니다. '
           '판단은 AI가 아니라 규칙과 지표로 합니다 — 같은 입력이면 누가 돌려도 같은 답이 나와야 하기 때문입니다. 온톨로지 → 에이전트 → 프로세스 가운데 '
           '온톨로지 단계에서 채운 판단 지식을, 뒤에서 에이전트가 도구로 쓸 수 있는 기능으로 만드는 자리입니다.')
MEASURES_HEAD = ('# 견줄 성과마다 한 줄 — 성과: 이름 · BSC_관점: 재무 · 고객 · 내부 프로세스 · 학습과 성장 · 셈: 제공 코드가 셀 줄 아는 셈 이름(app/utils/money.py 머리 설명) · '
                 '환산값: 셈이 세는 것 1단위에 몇 원(원으로 바꾸지 않고 따로 볼 성과면 비움) · 까닭: 그렇게 정한 까닭')
DATA_LINE = ('`data/`', '받은 자료. 경보 상황(`alarm_case.json`) · 업무 값(`business_values.csv`) · 조치별 설정(`action_settings.csv`) · 쿨러 매뉴얼 · 설비 자료(`plant/`)가 있다. 읽기만 한다')

# ───────────── 부탁 글 ─────────────
JUDGE = R.ask('판정 기능을 만들려고 해. `app/features/judge.py`의 judge 함수를 채워 줘. 받는 것과 내는 것은 파일 머리에 적혀 있어. '
              '조치 하나와 그 조치의 입력 값(facts)을 받으면 판정 하나를 내는 함수야. '
              '`decisions.csv`의 결정마다, 그 조치에 걸리는 규칙(대상이 비었거나 대상에 그 조치가 든 규칙)의 tests를 facts와 견줘서 맞는 규칙을 찾아. '
              '결정의 「여러 규칙이 맞을 때」가 Priority면 제외가 먼저 이기고, Collect면 맞는 규칙을 모두 모아. 그렇게 모든 결정에서 맞은 규칙을 한데 묶어 판정 하나를 내면 돼. '
              '셋은 내가 정할게. 첫째, 「지금 해도 되나」에서 맞는 규칙이 하나도 없으면 허용으로 두지 말고 「판정할 수 없음」으로 해 — 모르면 안전한 쪽이야. '
              '둘째, 규칙이 보는 입력 값이 facts에 없으면 짐작하지 말고 「판정할 수 없음」으로 하고 어떤 값을 몰랐는지 까닭에 적어. '
              '셋째, 묶을 때 제외가 하나라도 있으면 판정은 제외, 아니면 감점이 있으면 감점이고 감점액은 감점 규칙의 감점액을 모두 더해, 둘 다 아니면 허용이야. '
              '맞은 규칙은 「결정 이름 규칙 번호」로, 근거 문장은 맞은 규칙의 근거 문장으로 담아 줘. 이 함수 하나만 고쳐 줘.',
              [('판정 하나를 내면 돼', '결정은 한 조치를 「해도 되나」 · 「손해가 있나」처럼 여러 물음으로 보는 것이고, 후보를 고를 때 쓰는 답은 그 물음들을 묶은 판정 하나입니다'),
               ('셋은 내가 정할게', '규칙이 비거나 값을 모를 때 어떻게 할지는 판단이라 사람이 정합니다. 정하지 않으면 AI가 짐작한 쪽으로 만들어집니다'),
               ('모르면 안전한 쪽이야', '맞는 규칙이 없을 때 허용으로 두면, 표에 빠진 경우가 모두 「해도 된다」가 됩니다'),
               ('이 함수 하나만', '일을 작게 맡겨야 바뀐 곳을 한눈에 확인할 수 있습니다')])
INTERLOCK = R.ask('예상 유온이 인터록 온도에 닿는 조치는 빼야 해. 매뉴얼 8.3에 유온이 65 ℃에 닿으면 인터록으로 설비가 선다고 돼 있어. '
                  '`rules.csv`의 「지금 해도 되나」에 규칙 4를 더해 줘 — 조건은 예상_유온 >= 65, 대상은 비워서 모든 조치, 판정은 제외, '
                  '근거 문장은 8.3에서 「이 상태로 두면 인터록 65 ℃에서 설비가 서고」로 시작하는 한 문장만 글자 그대로. 그리고 `decisions.csv`의 그 결정의 입력 데이터에 예상_유온도 더해 줘.',
                  [('대상은 비워서 모든 조치', '인터록은 어느 조치든 닿으면 설비가 서니 조치를 가리지 않습니다'),
                   ('입력 데이터에 예상_유온도', '결정이 무엇을 보고 판단하는지가 표에 드러나야 합니다')])
MEASURES = R.ask('이제 남은 후보 가운데 무엇이 나은지 견주려고 해. 견줄 성과를 BSC 네 관점에 놓아 빠짐없이 초안을 짜 줘. '
                 '후보마다 값이 달라지는 것만 남기고, 같아서 빼는 것은 왜 같은지 말해 줘. `app/utils/money.py`가 셀 줄 아는 셈이 무엇인지도 보고 맞춰 줘. '
                 '고르는 건 내가 할게. 아직 파일은 바꾸지 마.',
                 [('BSC 네 관점에 놓아 빠짐없이', '돈만 보면 놓치는 것이 생깁니다. 네 관점에 놓아 보면 빠진 성과가 드러납니다'),
                  ('값이 달라지는 것만', '모든 후보에서 같은 값은 순위를 바꾸지 못하니 견줄 까닭이 없습니다')])
PICK = R.ask('견줄 성과는 둘로 갈게. 생산 차질은 못 만든 개수를 원으로 바꿔 견주고, 환산값은 한 개에 1,667원이야 — 시간당 생산 가치 50만 원을 시간당 생산량 300개로 나눈 값이야. '
             '인터록 여유는 안전이라 돈과 맞바꾸지 않으니까 환산값을 비워 따로 보이게 해. `compare_measures.csv`에 두 줄로 적고, 까닭 칸에 지금 말한 까닭을 적어 줘.',
             [('한 개에 1,667원', '못 만든 개수를 돈으로 바꾸는 값은 사람이 근거를 대고 정합니다. 이 값이 결론을 좌우하므로 까닭을 표에 남깁니다'),
              ('돈과 맞바꾸지 않으니까', '안전은 원으로 바꾸면 돈만 많이 벌면 위험해도 된다는 셈이 됩니다')])
ASKS = (JUDGE, INTERLOCK, MEASURES, PICK)


def steps(practical=False):
    S = G.section
    return [
        G.setup(FOLDER, DATA_LINE, '경보 상황과 「판정 기능을 아직 쓸 수 없어요」가', again=True),
        S('판정 기능 만들기', [G.plan(
            '앞 실습의 결정표를 읽어 조치 하나를 판정하는 기능을 작게 만든다.',
            ['`app/features/`에 앞 실습의 조치 기준 표 넷이 들어 있다(내 05 결과로 바꿔 넣어도 된다)', '`judge.py`(판정 기능)는 비어 있다 — 머리에 받는 것과 내는 것이 적혀 있다'],
            ['결정마다 그 조치에 걸리는 규칙을 입력 값과 견주게 한다', '여러 규칙이 맞을 때는 결정에 적은 방식대로',
             '맞는 규칙이 없을 때, 값을 모를 때, 결정 둘의 답을 합칠 때를 내가 정해 말한다', '코드는 다 읽지 않고 「맞는 규칙이 없을 때」 부분만 본다'])],
            asks=(JUDGE,), ai=1),
        S('정답 상황으로 시험하기', [G.plan(
            '앞 실습에서 먼저 적어 둔 정답 상황마다 판정 기능의 답을 옆에 나란히 본다.',
            ['판정 기능을 채웠다', '정답 상황 여섯이 있다 — 딱 24시간인 경계 상황도 있다'],
            ['아래 명령으로 시험한다', '기대 판정과 판정 기능의 답이 같은지 줄마다 본다', '다르면 입력 · 기대 · 실제를 함께 보여 원인부터 묻는다'], ai=False)],
            cmd='python run.py test', check=G.ok('여섯 줄 모두 기대 판정과 판정 기능의 답이 같으면 됩니다.')),
        S('경보 상황 판정하기', [G.plan(
            '경보 상황 한 장으로 후보마다 판정과 예상 유온을 본다.',
            ['`alarm_case.json` — 1호기, 팬을 30시간째 최대로 돌렸는데 유온이 다시 오른다, 원인은 쿨러 핀 오염',
             '예상 유온은 그 조치의 설정을 그대로 두면 닿는 유온이다(미리 만들어 둔 셈)'],
            ['아래 명령을 실행한다', '후보가 어떻게 골라졌는지 본다 — 근본 조치는 원인이 맞는 것만', '조치마다 예상 유온을 본다 — 팬이 이미 최대라면 팬 최대 운전은 무엇을 바꾸나'],
            ai=False)],
            cmd='python run.py', check=G.ok('후보 넷이 나오고, 팬 최대 운전의 예상 유온이 인터록 온도(65 ℃)보다 높은데도 아직 감점으로만 판정된 것을 확인하면 됩니다.')),
        S('결정표에 인터록 규칙 더하기', [G.plan(
            '예상 유온이 인터록 온도에 닿는 조치를 빼는 규칙을 결정표에 더한다. 안 되는 후보를 먼저 거른다.',
            ['팬 최대 운전은 이대로면 인터록에 닿는다', '매뉴얼 8.3에 인터록 65 ℃가 있다'],
            ['「지금 해도 되나」에 예상 유온으로 제외하는 규칙을 더하게 한다', '결정의 입력 데이터에도 더하게 한다', '다시 실행해 허용 규칙과 제외 규칙이 함께 맞을 때 어느 쪽이 이기는지 본다'])],
            asks=(INTERLOCK,), cmd='python run.py', check=G.ok('팬 최대 운전이 제외되고, 맞은 규칙에 허용 규칙과 인터록 규칙 가운데 인터록 규칙만 남으면 됩니다.'), ai=1),
        S('견줄 성과 고르기', [G.plan(
            '남은 후보 셋 가운데 무엇이 나은지 견줄 성과를 고른다. 초안은 Codex가, 고르는 것은 내가 한다.',
            ['남은 후보는 셋이다 — 팬 최대와 부하 80 %(감점), 부하 70 %와 야간 세척, 핀 세척(설비를 세움)', '`compare_measures.csv`(견줄 성과 표)는 비어 있다',
             '`business_values.csv` — 시간당 생산량 · 시간당 생산 가치 · 핀 세척에 세우는 시간'],
            ['BSC 네 관점에 놓아 견줄 성과의 초안을 받는다', '후보마다 값이 같은 것은 빼고 까닭을 듣는다', '돈으로 바꿀 성과와 따로 볼 성과를 정하고, 환산값과 그 까닭을 정한다'])],
            asks=(MEASURES, PICK), cmd='python run.py',
            check=G.ok('「남은 후보를 원으로 견주기」에 막대 셋이 잃는 돈이 적은 차례로 나오고, 인터록 여유와 경보 해제 실패 표시가 막대 옆에 따로 보이면 됩니다.'), ai=2),
        S('한 후보만 손으로 확인하기', [G.plan(
            '화면의 셈을 믿지 않고 한 후보만 자료 값으로 직접 셈해 본다.',
            ['「셈 내역」 표에 후보마다 양 · 환산값 · 원이 있다'],
            ['부하 70 %와 야간 세척의 못 만든 개수를 업무 값과 경보 상황으로 셈한다 — 시간당 생산량 × (1 − 새 부하 ÷ 지금 부하) × 야간 정비까지 남은 시간',
             '그 값에 환산값을 곱해 화면의 원과 같은지 본다'], ai=False)],
            check=G.ok('손으로 셈한 값과 화면의 값이 같으면 됩니다.')),
        S('가정값 바꿔 보기', [G.plan(
            '결론이 어느 가정값에 기대는지, 환산값을 바꿔 1등이 뒤집히는 지점을 찾는다.',
            ['1등은 환산값 「못 만든 개수 한 개에 1,667원」에 기댄다', '표는 그대로 두고 이번 실행에만 값을 바꿀 수 있다'],
            ['환산값을 낮게 · 높게 두세 번 바꿔 다시 실행한다', '1등이 바뀌는 지점을 찾는다', '이 값부터 확인해야 한다는 것과, 실행 전 예상이라 실행 뒤 다시 잰 값으로 확인해야 한다는 한계를 정리한다'],
            ai=False)],
            cmd='python run.py --set 못_만든_개수=500', check=G.ok('환산값을 낮추면 1등이 바뀌면 됩니다.'),
            followup=[('python run.py --set 못_만든_개수=3000', G.ok('높이면 1등이 그대로인지 보고, 어느 값 언저리에서 1등이 바뀌는지 말할 수 있으면 됩니다.')),
                      ('python run.py', G.ok('표에 적은 환산값으로 돌아온 화면이면 됩니다 — 표는 바뀌지 않았습니다.'))]),
    ]


def check_model():
    """forecast.py의 상수가 main 설비 모델(common/hydcommon/plant_model.py)과 같은지 — 다르면 멈춘다(포털 판단 카드의 예측 평형 유온과 같아야 한다)."""
    model = (system_root() / 'common/hydcommon/plant_model.py').read_text(encoding='utf-8')
    mine = (PROVIDED / 'forecast.py').read_text(encoding='utf-8')
    for name in ('K_HEAT', 'K_BASE', 'K_COOL'):
        want = re.search(rf'^{name} = ([0-9.]+)', model, re.M)
        have = re.search(rf'^{name} = ([0-9.]+)', mine, re.M)
        if not want or not have or float(want[1]) != float(have[1]):
            raise SystemExit(f'forecast.py의 {name}이 설비 모델과 다릅니다(설비 모델 {want and want[1]}, forecast.py {have and have[1]})')


def build(folder, course='통합반'):
    """학생 폴더 하나를 쓴다. 실전반이 얹을 단계는 실전반 작업이 정한다(코딩랩 K-10)."""
    if course not in ('통합반', '실전반'):
        raise ValueError(f'과정 「{course}」 — 통합반 · 실전반 가운데 하나입니다.')
    A.check()
    check_model()
    folder = Path(folder)
    D.write_judge(folder / 'data')
    for name, text in A.tables().items():
        F.write(folder / 'app/features' / name, C.TEMPLATES[name] + '\n' + text)
    F.write(folder / 'app/features/compare_measures.csv', MEASURES_HEAD + '\n' + ','.join(['성과', 'BSC_관점', '셈', '환산값', '까닭']) + '\n')
    F.write(folder / 'app/features/judge.py', (PROVIDED / 'judge_blank.py').read_text(encoding='utf-8'))
    run = (PROVIDED / 'run.py').read_text(encoding='utf-8')
    if run.count('#UTF8_OUT#\n') != 1:
        raise ValueError('session3_judge/run.py의 #UTF8_OUT# 자리가 하나가 아닙니다.')
    F.write(folder / 'run.py', run.replace('#UTF8_OUT#\n', F.UTF8_OUT))
    F.write(folder / 'app/utils/tables.py', (SHARED / 'tables.py').read_text(encoding='utf-8'))
    for name in ('actions.py', 'forecast.py', 'money.py'):
        F.write(folder / 'app/utils' / name, (PROVIDED / name).read_text(encoding='utf-8'))
    F.write(folder / 'app/ui/render.py', (SHARED / 'render.py').read_text(encoding='utf-8'))
    write_metadata(folder, TITLE, PURPOSE, readme_file=False)
    lab_steps = steps(course == '실전반')
    F.write_guide(folder, G.render(TITLE, PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'judge-v1'}, lab_steps
