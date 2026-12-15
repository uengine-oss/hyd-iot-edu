"""명령마다 결과 화면에 그릴 것 — python run.py · draft. 값은 모두 방금 실행한 결과다. 미리 만들어 둔 코드 — 고치지 않는다."""
from app.utils import draft as DR
from app.utils.tables import DATA, Stop, data_tables, rel

TITLE = '온톨로지 설계'      # 결과 화면 머리글 — 학생이 클래스룸 · 노션에서 보는 실습 이름(노션 학생글 「온톨로지 설계」). 녹화 도구가 F5 뒤 이 제목을 본다(단계표 「결과 화면」 · F5)


def look(_=None):
    """받은 원자료 — 표마다 열 이름 · 줄 수 · 앞의 몇 줄과, 함께 온 파일."""
    try:
        tables = data_tables()
    except Stop as stop:
        return '받은 원자료', DR.stopped('원자료 표를 읽지 못했어요', stop)
    total = sum(len(t.rows) for t in tables.values())
    blocks = [DR.block('lead', text=f'받은 원자료 표 {len(tables)}개 · 모두 {total}줄', tone='info')]
    for name, t in tables.items():
        note = (f'앞의 3줄만 보입니다. 표 전체는 편집기에서 {rel(t.path)}를 엽니다.' if len(t.rows) > 3 else
                '줄이 하나도 없어요 — 열 이름만 있는 표예요.' if not t.rows else '')
        blocks.append(DR.block('table', title=f'{name} — {len(t.rows)}줄', header=t.header,
                               rows=[[row[h] for h in t.header] for _, row in t.rows[:3]], note=note))
    others = [p for p in sorted(DATA.iterdir()) if p.is_file() and p.suffix != '.csv']
    if others:
        blocks.append(DR.block('text', text='표 말고 함께 온 파일: ' + ', '.join(rel(p) for p in others) + ' — 편집기에서 엽니다.'))
    return '받은 원자료', blocks


COMMANDS = {'look': ('받은 원자료 보기', look), 'draft': ('스키마 초안 받기', DR.draft)}
