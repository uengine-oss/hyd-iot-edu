"""통합반 · 실전반 3회차 VS Code 06 — 판단 기능 만들기(judgement-lab).

목표 하나: 경보 상황 하나를 넣으면 후보마다 해도 되는지와 그 까닭, 해도 되는 것들의 순위와 까닭이 나오는 판단 기능을 만든다.
차례(진행안 정본 — 작업 폴더 흐름_초안.md 3절): 판정 기능(작게) → 기대 답으로 시험 → 경보 상황 판정과 예상 유온 → 인터록에 닿는 기대 답 먼저 →
결정표에 인터록 규칙 더하기 → 견줄 성과 고르기(초안 → 강사가 고름) → 원으로 견주기 → 한 후보 손으로 확인 → What-if 분석.
- 자료: data_session3.write_judge(매뉴얼 · 설비 자료 · 경보 상황 · 업무 값 · 조치별 설정). 05 강사의 마지막 표 넷(session3_answers)은 app/features/에 넣는다 —
  학생이 결정표에 줄을 더하고, 자기 05 결과로 바꿔 넣어도 된다(코딩랩 K-9).
- 제공 코드: session3_shared/(표 읽기 · 화면), session3_judge/의 forecast.py(예상 유온 — 설비 모델과 같은 식, 상수는 main plant_model과 견줘 다르면 멈춤) ·
  money.py(성과 셈의 산수) · actions.py(후보 고르기 · 학생 판정 기능 부르기 · 견주기) · run.py. 빈 판정 기능은 judge_blank.py.
- 강사 참조: reference/session3_judge_answer.py.
- 실전반(코딩랩 K-10): 같은 폴더에 끝 단계 몫만 더한다 — 2호기의 경보 상황과 업무 값(data/next_alarm/), `python run.py next`(session3_judge/next_alarm.py를
  actions.py 끝에 붙임), 가이드 끝 단계 「다음 경보에 같은 판단 기능 쓰기」. 판정 기능과 표는 그대로 쓰고, 1호기 자료로 정한 값(환산값)을 2호기에서 다시 본다.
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
           '이론에서 본 DMN 엔진이 결정표대로 답을 내는 일을 작게 직접 만들어 보는 것입니다. '
           '이어서 이론에서 배운 대로 판단 규칙으로 안 되는 후보를 먼저 거르고(허용 조건), 남은 후보만 예상 득실을 원으로 바꿔 견줘 순위를 냅니다(선택 근거). '
           '판단은 AI가 아니라 규칙과 지표로 합니다 — 같은 입력이면 누가 돌려도 같은 답이 나와야 하기 때문입니다. 온톨로지 → 에이전트 → 프로세스 가운데 '
           '온톨로지 단계에서 채운 판단 지식을, 뒤에서 에이전트가 도구로 쓸 수 있는 기능으로 만드는 자리입니다.')


def head(name, old, new):
    """05 빈 표의 머리 줄을 06에 맞게 한 곳 바꾼다 — 바꿀 글이 없으면 멈춘다(05 머리 줄이 바뀐 것을 놓치지 않게)."""
    text = C.TEMPLATES[name]
    if old not in text:
        raise ValueError(f'05 빈 표 {name}의 머리 줄에 「{old}」가 없습니다 — session3_criteria_lab.TEMPLATES를 보고 HEADS를 고칩니다')
    return text.replace(old, new)


HEADS = dict(C.TEMPLATES, **{
    'expected_cases.csv': head('expected_cases.csv', '기대_판정: 허용 · 제외 · 감점 가운데 하나 · 근거_문장: 그렇게 판정하는 매뉴얼 문장(글자 그대로)',
                               '기대_판정: 허용 · 제외 · 감점 · 판정할 수 없음 가운데 하나 · 근거_문장: 그렇게 판정하는 매뉴얼 문장(글자 그대로, 판정할 수 없음이면 비움) · '
                               '예상_유온: 맨 뒤에 더해도 되는 칸 — 그 조치를 하면 유온이 어디까지 갈지(℃, 모르면 비움)'),
    'decisions.csv': head('decisions.csv', '조치_종류 · 팬100_연속_시간)', '조치_종류 · 팬100_연속_시간 · 예상_유온)'),
})
MEASURES_HEAD = ('# 견줄 성과마다 한 줄 — 성과: 이름 · BSC_관점: 재무 · 고객 · 내부 프로세스 · 학습과 성장 · 셈: 제공 코드가 셀 줄 아는 셈 이름(app/utils/money.py 머리 설명) · '
                 '환산값: 셈이 세는 것 1단위에 몇 원(원으로 바꾸지 않고 따로 볼 성과면 비움) · 까닭: 그렇게 정한 까닭')
DATA_LINE = ('`data/`', '받은 자료. 경보 상황(`alarm_case.json`) · 업무 값(`business_values.csv`) · 조치별 설정(`action_settings.csv`) · 쿨러 매뉴얼 · 설비 자료(`plant/`)가 있다. 읽기만 한다')
INTERLOCK_SENTENCE = '8.3에서 「이 상태로 두면 인터록 65 ℃에서 설비가 서고」로 시작하는 한 문장만 글자 그대로'

# ───────────── 부탁 글 ─────────────
JUDGE = R.ask('판정 기능을 만들려고 해. `app/features/judge.py`의 judge 함수를 채워 줘. 받는 것과 내는 것은 파일 머리에 적혀 있어. '
              '조치 하나와 그 조치의 입력 값(facts)을 받아서, `decisions.csv`의 결정마다 그 결정의 규칙을 facts와 견줘 맞는 규칙을 찾아. '
              '결정의 Hit Policy가 Priority면 이긴 규칙 하나만(제외가 먼저), Collect면 맞는 규칙을 모두, Unique면 맞는 규칙이 하나여야 해. '
              '그렇게 모든 결정에서 맞은 규칙을 한데 묶어서, 조치 하나에 판정 하나를 내면 돼. '
              '셋은 내가 정할게. 첫째, 「지금 해도 되나」에서 맞는 규칙이 하나도 없으면 허용으로 두지 말고 「판정할 수 없음」으로 해 — 모르면 안전한 쪽이야. '
              '둘째, 규칙이 보는 입력 값이 facts에 없으면 짐작하지 말고 「판정할 수 없음」으로 하고 어떤 값을 몰랐는지 까닭에 적어. 다만 다른 규칙에서 이미 제외가 나왔으면 제외야. '
              '셋째, 묶을 때 제외가 하나라도 있으면 판정은 제외, 아니면 감점이 있으면 감점이고 감점액은 감점 규칙의 감점액을 모두 더해, 둘 다 아니면 허용이야. '
              '맞은 규칙은 「결정 이름 규칙 번호」로, 근거 문장은 맞은 규칙의 근거 문장으로 담아 줘. 이 함수 하나만 고쳐 줘.',
              [('조치 하나에 판정 하나', '결정은 한 조치를 「지금 해도 되나」 · 「불리한 점은 없나」처럼 여러 물음으로 보는 것이고, 후보를 고를 때 쓰는 답은 그 물음들을 묶은 판정 하나입니다'),
               ('셋은 내가 정할게', '규칙이 비거나 값을 모를 때 어떻게 할지는 판단이라 사람이 정합니다. 정하지 않으면 AI가 짐작한 쪽으로 만들어집니다'),
               ('모르면 안전한 쪽이야', '맞는 규칙이 없을 때 허용으로 두면, 표에 빠진 경우가 모두 「해도 된다」가 됩니다'),
               ('이미 제외가 나왔으면 제외야', '안 되는 까닭이 하나라도 확실하면, 나머지 값을 몰라도 답은 달라지지 않습니다'),
               ('이 함수 하나만', '일을 작게 맡겨야 바뀐 곳을 한눈에 확인할 수 있습니다')])
INTERLOCK_EXPECT = R.ask('인터록 규칙을 더하기 전에 기대 답부터 더해 두려고 해. 매뉴얼 8.3에 유온이 65 ℃에 닿으면 인터록으로 설비가 선다고 돼 있어. '
                         '`expected_cases.csv` 맨 뒤에 예상_유온 칸을 더하고, 이미 적은 줄은 모두 인터록과 먼 50으로 적어 줘. 그리고 맨 뒤 번호에 이어서 두 줄을 더해 줘. '
                         '첫 줄은 원격 자동에서 팬을 30시간째 최대로 돌린 채 SOP-COOL-12 팬 최대 운전과 부하 80 %를 하는데 예상 유온이 67 ℃인 상황 — 기대 판정은 제외, '
                         f'근거 문장은 {INTERLOCK_SENTENCE}. '
                         '둘째 줄은 첫 줄과 같은데 예상 유온을 모르는 상황 — 기대 판정은 판정할 수 없음이고, 예상 유온과 근거 문장은 비워 둬.',
                         [('기대 답부터', '앞 실습에서 한 그대로입니다. 규칙을 더하기 전에 기대를 적어 두어야 더한 규칙이 맞게 가르는지 견줄 수 있습니다'),
                          ('인터록과 먼 50', '이미 적은 상황은 인터록과 상관없는 상황이라는 것을 값으로 밝혀 둡니다'),
                          ('예상 유온을 모르는 상황', '값을 모를 때 판정하지 않기로 정한 것이 실제로 그렇게 도는지 볼 수 있습니다')])
INTERLOCK = R.ask('이제 `rules.csv`의 「지금 해도 되나」에 규칙 4를 더해 줘 — 조건은 예상_유온 >= 65, 판정은 제외, '
                  f'근거 문장은 {INTERLOCK_SENTENCE}. 조치는 가리지 않아 — 어느 조치든 인터록에 닿으면 설비가 서니까. '
                  '그리고 `decisions.csv`의 그 결정의 입력 데이터에 예상_유온도 더해 줘.',
                  [('조치는 가리지 않아', '인터록은 어느 조치든 닿으면 설비가 서니 조치를 조건에 넣지 않습니다'),
                   ('입력 데이터에 예상_유온도', '결정이 무엇을 보고 판단하는지가 표에 드러나야 합니다')])
MEASURES = R.ask('이제 남은 후보 가운데 무엇이 나은지 견주려고 해. 견줄 성과를 BSC 네 관점에 놓아 빠짐없이 초안을 짜 줘. '
                 '성과마다 후보마다 값이 달라지는지, 이 자료로 셀 수 있는지, 다른 성과와 겹치지 않는지도 말해 줘. '
                 '`app/utils/money.py`가 셀 줄 아는 셈이 무엇인지도 보고 맞춰 줘. 고르는 건 내가 할게. 아직 파일은 바꾸지 마.',
                 [('BSC 네 관점에 놓아 빠짐없이', '돈만 보면 놓치는 것이 생깁니다. 네 관점에 놓아 보면 빠진 성과가 드러납니다'),
                  ('후보마다 값이 달라지는지', '모든 후보에서 같은 값은 순위를 바꾸지 못하니 견줄 까닭이 없습니다'),
                  ('겹치지 않는지', '같은 손해를 두 성과로 세면 그 후보만 두 번 깎입니다')])
PICK = R.ask('견줄 성과는 둘로 갈게. 생산 차질은 못 만든 개수를 원으로 바꿔 견주고, 환산값은 한 개에 1,667원이야 — 시간당 생산 가치 50만 원을 시간당 생산량 300개로 나눈 값이야. '
             '안전은 인터록 여유로 보되 환산값은 비워 — 넘으면 안 되는 인터록 선은 앞에서 규칙으로 이미 걸렀고, 남은 여유는 ℃당 몇 원으로 칠 근거가 없으니까 원으로 바꾸지 않고 따로 봐. '
             '정비 작업비는 어느 후보든 쿨러 핀 세척을 결국 하니까 같아서 빼고, 설비 복구 시간은 세워 두는 동안 못 만드는 개수로 이미 셌으니 겹쳐서 빼. '
             '전력비와 품질은 이 자료로 셀 수 없어서 이번에는 빼. `compare_measures.csv`에 두 줄로 적고, 까닭 칸에 지금 말한 까닭을 적어 줘.',
             [('한 개에 1,667원', '못 만든 개수를 돈으로 바꾸는 값은 사람이 근거를 대고 정합니다. 이 값이 결론을 좌우하므로 까닭을 표에 남깁니다'),
              ('규칙으로 이미 걸렀고', '안전에서 맞바꾸면 안 되는 것은 선이고, 그 선은 견주기 전에 판단 규칙이 거릅니다. 선 안쪽의 여유는 견줄 수 있지만 원으로 바꿀 근거가 없습니다'),
              ('겹쳐서 빼', '같은 손해를 두 성과로 세면 그 후보만 두 번 깎입니다')])
NEXT_LOOK = R.ask('2호기에도 같은 쿨러 성능 저하 경보가 떴어(`data/next_alarm/`). 판정 기능과 조치 기준 표, 견줄 성과 표를 그대로 써서 판단하려고 해. '
                  '돌리기 전에, 내 표에 1호기 자료로 정한 값이 있으면 짚고 2호기 자료로도 그대로 맞는지 말해 줘. '
                  '맞지 않는 값은 어떻게 적어 두면 어느 설비의 경보에도 맞는지도 말해 줘. '
                  '그리고 2호기 경보 상황이 1호기와 어디가 다른지, 그래서 후보마다 판정과 1등이 1호기와 같을지도 돌리기 전에 짐작해 줘. 아직 파일은 바꾸지 마.',
                  [('1호기 자료로 정한 값', '판단 기능은 한 경보만을 위해 만든 것이 아닙니다. 다른 설비에 쓰기 전에 그 설비의 자료로 근거를 다시 봅니다'),
                   ('어느 설비의 경보에도 맞는지', '숫자만 남겨 두면 다음 설비에서 틀린 줄 모르고 그대로 씁니다'),
                   ('돌리기 전에 짐작해', '결과를 보기 전에 기대를 세워 두어야, 결과가 다를 때 어디서 갈렸는지 찾을 수 있습니다')])
NEXT_FIX = R.ask('환산값은 수 대신 셈으로 적어 줘 — 시간당 생산 가치를 시간당 생산량으로 나누는 셈을 업무 값의 항목 이름으로. '
                 '그러면 어느 설비의 경보든 그 설비의 업무 값으로 셈하게 돼. 까닭 칸도 그 뜻으로 고쳐 주고, 다른 칸과 다른 줄은 그대로 둬.',
                 [('업무 값의 항목 이름으로', '값이 어디서 왔는지가 표에 남아, 다음 설비에서 사람이 따로 셈하지 않아도 됩니다'),
                  ('다른 칸과 다른 줄은 그대로', '1호기 숫자로 정한 것은 환산값 하나뿐입니다. 고칠 까닭이 없는 곳까지 건드리면 무엇이 바뀌었는지 보기 어렵습니다')])
ASKS = (JUDGE, INTERLOCK_EXPECT, INTERLOCK, MEASURES, PICK)
PRACTICAL_ASKS = (NEXT_LOOK, NEXT_FIX)


def steps(practical=False):
    S = G.section
    last = S('What-if 분석 — 가정값 바꿔 보기', [G.plan(
        '결론이 어느 가정값에 기대는지, 환산값을 바꿔 1등이 뒤집히는 지점을 찾는다.',
        ['지금 순위는 내가 정한 환산값(못 만든 개수 한 개에 몇 원)으로 셈한 것이다', '표는 그대로 두고 이번 실행에만 값을 바꿀 수 있다'],
        ['환산값을 낮게 · 높게 두세 번 바꿔 다시 실행한다', '1등이 바뀌는 지점을 찾는다',
         '1등에 붙은 표시를 읽는다 — 순위만으로 정하지 않고, 담당자가 무엇을 보고 승인할지',
         '이 값부터 확인해야 한다는 것과, 실행 전 예상이라 실행 뒤 다시 잰 값으로 확인해야 한다는 한계를 정리한다'], ai=False)],
        cmd='python run.py --set 못_만든_개수=500', check=G.ok('환산값을 낮추면 1등이 바뀌면 됩니다.'),
        followup=[('python run.py --set 못_만든_개수=3000', G.ok('높이면 1등이 그대로인지 보고, 어느 값 언저리에서 1등이 바뀌는지 말할 수 있으면 됩니다.')),
                  ('python run.py', G.ok('표에 적은 환산값으로 돌아온 화면이면 됩니다 — 표는 바뀌지 않았습니다.'))])
    return [
        G.setup(FOLDER, DATA_LINE, '경보 상황과 「판정 기능을 아직 쓸 수 없어요」가', again=True),
        S('판정 기능 만들기', [G.plan(
            '결정표의 규칙대로 조치 하나를 판정하는 기능을 작게 만든다. 이론에서 본 DMN 엔진이 하는 일이다.',
            ['`app/features/`에 앞 실습의 조치 기준 표 넷이 들어 있다(앞 실습에서 만든 내 표로 바꿔 넣어도 된다)',
             '`judge.py`(판정 기능)는 비어 있다 — 머리에 받는 것과 내는 것이 적혀 있다'],
            ['결정마다 규칙을 입력 값과 견줘 맞는 규칙을 찾게 한다', '여러 규칙이 맞을 때는 결정에 적은 Hit Policy대로',
             '맞는 규칙이 없을 때, 값을 모를 때, 결정들의 답을 하나로 묶을 때를 내가 정해 말한다', '코드는 다 읽지 않고 결정들의 답을 하나로 묶는 부분만 본다'])],
            asks=(JUDGE,), ai=1),
        S('기대 답으로 시험하기', [G.plan(
            '앞 실습에서 먼저 적어 둔 기대 답마다 판정 기능의 답을 옆에 나란히 본다.',
            ['판정 기능을 채웠다', '앞 실습에서 먼저 적은 기대 답이 있다 — 딱 24시간인 경계 상황도 있다'],
            ['아래 명령으로 시험한다', '기대 판정과 판정 기능의 답이 같은지 줄마다 본다', '다르면 입력 · 기대 · 실제를 함께 보여 원인부터 묻는다'], ai=False)],
            cmd='python run.py test', check=G.ok('모든 줄에서 기대 판정과 판정 기능의 답이 같으면 됩니다.')),
        S('경보 상황 판정하기', [G.plan(
            '경보 상황 한 장으로 후보마다 판정과 예상 유온을 본다.',
            ['`alarm_case.json` — 1호기, 팬을 30시간째 최대로 돌렸는데 유온이 다시 오른다, 진단된 원인은 쿨러 핀 오염',
             '예상 유온은 그 조치의 설정을 그대로 두면 닿는 유온이다(미리 만들어 둔 셈)'],
            ['아래 명령을 실행한다', '후보가 어떻게 골라졌는지 본다 — 근본 조치는 원인이 맞는 것만, 뺀 SOP는 표 아래에 까닭과 함께 나온다',
             '조치마다 예상 유온을 본다 — 팬이 이미 최대라면 팬 최대 운전은 무엇을 바꾸나'], ai=False)],
            cmd='python run.py',
            check=G.ok('후보 넷이 나오고, SOP-COOL-11 팬 최대 운전의 예상 유온이 인터록 온도(65 ℃)보다 높은데도 아직 감점으로만 판정된 것을 확인하면 됩니다.')),
        S('인터록에 닿는 기대 답 먼저 적기', [G.plan(
            '예상 유온이 인터록 온도에 닿는 조치를 빼는 규칙을 더하기 전에, 그 규칙이 가를 상황의 기대 답부터 적는다.',
            ['매뉴얼 8.3 — 유온이 65 ℃에 닿으면 인터록으로 설비가 선다', '기대 답에는 예상 유온 칸이 없다'],
            ['기대 답에 예상 유온 칸을 더한다 — 이미 적은 상황은 인터록과 먼 값으로', '인터록에 닿는 상황과, 예상 유온을 모르는 상황을 더한다',
             '시험해서 지금 결정표로는 새 두 상황의 답이 기대와 다른 것을 본다'])],
            asks=(INTERLOCK_EXPECT,), cmd='python run.py test',
            check=G.ok('이미 있던 줄은 그대로 같고, 새로 더한 두 줄은 판정 기능의 답이 아직 기대 판정과 다르면 됩니다.'), ai=1),
        S('결정표에 인터록 규칙 더하기', [G.plan(
            '「지금 해도 되나」에 인터록 규칙을 더해, 안 되는 후보를 견주기 전에 거른다.',
            ['새로 더한 두 줄은 지금 결정표로 기대한 답이 나오지 않는다', '「지금 해도 되나」의 Hit Policy는 Priority(제외 먼저)다'],
            ['「지금 해도 되나」에 예상 유온으로 제외하는 규칙을 더하게 한다', '결정의 입력 데이터에도 더하게 한다',
             '다시 시험해 모든 줄이 기대와 같은지 본다', '경보 상황을 다시 판정해 허용 규칙과 제외 규칙이 함께 맞을 때 어느 쪽이 이기는지 본다'])],
            asks=(INTERLOCK,), cmd='python run.py test', check=G.ok('모든 줄에서 기대 판정과 판정 기능의 답이 같으면 됩니다.'),
            followup=[('python run.py', G.ok('SOP-COOL-11 팬 최대 운전이 제외되고, 맞은 규칙에 인터록 규칙이 있으면 됩니다.'))], ai=1),
        S('견줄 성과 고르기', [G.plan(
            '남은 후보 셋 가운데 무엇이 나은지 견줄 성과를 고른다 — 이론에서 본 예상 득실이다. 초안은 Codex가, 고르는 것은 내가 한다.',
            ['남은 후보는 셋이다 — SOP-COOL-12 팬 최대 운전과 부하 80 %(감점), SOP-COOL-13 부하 70 %와 야간 핀 세척, SOP-COOL-14 쿨러 핀 세척(설비를 세움)',
             '`compare_measures.csv`(견줄 성과 표)는 비어 있다',
             '`business_values.csv` — 시간당 생산량 · 시간당 생산 가치 · 남은 주문 · 핀 세척에 세우는 시간 · 핀 세척 작업비'],
            ['BSC 네 관점에 놓아 견줄 성과의 초안을 받는다', '후보마다 값이 같은 것, 다른 성과와 겹치는 것, 이 자료로 셀 수 없는 것은 빼고 까닭을 듣는다',
             '원으로 바꿀 성과와 따로 볼 성과를 정하고, 환산값과 그 까닭을 정한다'])],
            asks=(MEASURES, PICK), cmd='python run.py',
            check=G.ok('「남은 후보를 원으로 견주기」에 막대 셋이 잃는 돈이 적은 차례로 나오고, 「셈 내역」에 고른 성과마다 양과 원이 보이면 됩니다.'), ai=2),
        S('한 후보만 손으로 확인하기', [G.plan(
            '화면의 셈을 믿지 않고 한 후보만 자료 값으로 직접 셈해 본다.',
            ['「셈 내역」 표에 후보마다 양 · 환산값 · 원이 있다', '못 만든 개수는 개 단위로 반올림해 셈한다'],
            ['SOP-COOL-13 부하 70 %와 야간 핀 세척의 못 만든 개수를 업무 값과 경보 상황으로 셈한다 — 시간당 생산량 × (1 − 새 부하 ÷ 지금 부하) × 야간 정비까지 남은 시간',
             '그 개수를 반올림해 환산값을 곱하고 화면의 원과 같은지 본다'], ai=False)],
            check=G.ok('손으로 셈한 개수가 셈 내역의 개수와 같고, 그 개수 × 환산값이 화면의 원과 같으면 됩니다.')),
        G.closing(last, G.paragraph('**내 말로** 판정 기능에서 정한 셋(맞는 규칙이 없을 때 · 값을 모를 때 · 결정들의 답을 묶을 때)을 왜 그렇게 정했는지, '
                                    '인터록 규칙을 왜 견주기 전에 더했는지, 무엇을 원으로 바꾸고 무엇을 따로 봤는지, 1등이 왜 그 후보이고 환산값이 어디쯤이면 바뀌는지 말해 봅니다. '
                                    '1등에 붙은 「경보 해제에 실패할 수 있다」 표시는 순위로 덮지 않고 담당자가 다른 후보와 견줘 승인할 거리라는 것, '
                                    '완화 조치를 골라도 원인은 남아 쿨러 핀 세척은 정비 요청으로 따로 남는다는 것도 함께 말해 봅니다.')
                  + G.paragraph('**저장** 판정 기능(`app/features/judge.py`)과 고친 표는 `app/features/`에 있습니다. 이 폴더를 USB나 개인 클라우드에 따로 보관합니다.')),
    ] + (next_steps() if practical else [])


def next_steps():
    """실전반 끝(코딩랩 K-10) — 2호기에도 같은 경보가 떴다. 판정 기능과 표는 그대로 쓰고, 1호기 자료로 정한 값을 2호기 자료로 다시 본 뒤 같은 판단을 돌린다."""
    step = G.section('다음 경보에 같은 판단 기능 쓰기', [G.plan(
        '2호기에도 같은 경보가 떴다. 판정 기능과 표는 그대로 쓰되, 1호기 경보로 정한 값 가운데 2호기에서 다시 볼 것을 먼저 찾아 고친 뒤 같은 판단을 돌린다.',
        ['`data/next_alarm/` — 2호기의 경보 상황(`alarm_case.json`)과 업무 값(`business_values.csv` — 2호기의 생산 오더 · 정비 기준)',
         '판정 기능 · 조치 기준 표 · 견줄 성과 표는 1호기 경보로 만들었다'],
        ['돌리기 전에 내 표에서 1호기 자료로 정한 값을 Codex에게 짚게 하고, 2호기 자료로도 맞는지 묻는다 — 파일은 아직 바꾸지 않는다',
         '2호기 경보 상황이 1호기와 어디가 다른지 보고, 판정과 1등이 같을지 돌리기 전에 먼저 짐작해 둔다',
         '2호기에서 맞지 않는 값은 어느 설비의 경보에도 맞게 적어 두는 길을 정해 고치게 한다',
         '첫 명령으로 1호기를 다시 돌려 1등이 그대로인지 보고, 둘째 명령으로 2호기를 돌린다',
         '돌린 결과를 먼저 한 짐작과 견주고, 다른 곳은 그 까닭을 경보 상황과 예상 유온에서 찾는다'])],
        asks=PRACTICAL_ASKS, cmd='python run.py',
        followup=[('python run.py next', G.ok('「셈 내역」의 환산값이 2호기 업무 값으로 셈한 값이고, 후보마다 판정과 1등을 돌리기 전에 한 짐작과 견줘 '
                                              '다른 곳의 까닭을 예상 유온과 경보 상황(팬 속도 · 팬 100 % 연속 시간)으로 말할 수 있으면 됩니다.'))],
        check=G.ok('1호기의 1등이 그대로이고, 「셈 내역」의 환산값 옆에 그 셈이 보이면 됩니다.'), ai=2)
    return [G.closing(step, G.paragraph('**내 말로** 1호기 자료로 정한 값 가운데 무엇을 왜 셈으로 바꿨는지, 2호기의 1등이 왜 그 후보인지를 '
                                        '경보 상황과 예상 유온으로 말해 봅니다.')
                      + G.paragraph('**저장** 환산값을 셈으로 바꾼 견줄 성과 표는 `app/features/compare_measures.csv`에 있습니다. 이 폴더를 USB나 개인 클라우드에 따로 보관합니다.'))]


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
    """학생 폴더 하나를 쓴다. 실전반 = 같은 폴더에 끝 단계 몫(data/next_alarm/ · `python run.py next` · 가이드 끝 한 단계)만 더한다(코딩랩 K-10)."""
    if course not in ('통합반', '실전반'):
        raise ValueError(f'과정 「{course}」 — 통합반 · 실전반 가운데 하나입니다.')
    practical = course == '실전반'
    A.check()
    check_model()
    folder = Path(folder)
    D.write_judge(folder / 'data', practical)
    for name, text in A.tables().items():
        F.write(folder / 'app/features' / name, HEADS[name] + '\n' + text)
    F.write(folder / 'app/features/compare_measures.csv', MEASURES_HEAD + '\n' + ','.join(['성과', 'BSC_관점', '셈', '환산값', '까닭']) + '\n')
    F.write(folder / 'app/features/judge.py', (PROVIDED / 'judge_blank.py').read_text(encoding='utf-8'))
    run = (PROVIDED / 'run.py').read_text(encoding='utf-8')
    actions = (PROVIDED / 'actions.py').read_text(encoding='utf-8')
    if practical:
        actions += (PROVIDED / 'next_alarm.py').read_text(encoding='utf-8')
        doc = 'python run.py test'
        line = next(x for x in run.splitlines() if x.startswith(doc))
        run = run.replace(line, line + '\npython run.py next                   다음 경보(data/next_alarm/)의 경보 상황과 업무 값으로 같은 판정 기능 · 같은 표를 돌린다', 1)
    if run.count('#UTF8_OUT#\n') != 1:
        raise ValueError('session3_judge/run.py의 #UTF8_OUT# 자리가 하나가 아닙니다.')
    F.write(folder / 'run.py', run.replace('#UTF8_OUT#\n', F.UTF8_OUT))
    F.write(folder / 'app/utils/tables.py', (SHARED / 'tables.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/utils/actions.py', actions)
    for name in ('forecast.py', 'money.py'):
        F.write(folder / 'app/utils' / name, (PROVIDED / name).read_text(encoding='utf-8'))
    F.write(folder / 'app/ui/render.py', (SHARED / 'render.py').read_text(encoding='utf-8'))
    write_metadata(folder, TITLE, PURPOSE, readme_file=False)
    lab_steps = steps(practical)
    F.write_guide(folder, G.render(TITLE, PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'judge-v1'}, lab_steps
