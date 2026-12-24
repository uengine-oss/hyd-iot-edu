"""한 벌을 짓는다. 쓰는 법: <py> 짓기.py <벌> <나갈.pptx> [--장=3,5]  → pptx와 걸린 글 목록(겹침 후보 — 파워포인트 그림에서 눈으로 가린다). 그림과 덱 MD는 나갈 파일 옆에 둔다."""
import re
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 틀  # noqa: E402
import 원고 as 원고틀  # noqa: E402
새꼴 = sys.modules['새꼴']
벌, 나갈 = sys.argv[1], Path(sys.argv[2]).resolve()
작업 = 나갈.parent
원고 = 원고틀.읽기(벌)
그림 = 원고틀.그림(벌)
볼장 = {int(x) for a in sys.argv if a.startswith('--장=') for x in a[4:].split(',')} or None
원래 = 새꼴.빌더


def 빌더():          # 설명을 화면에 싣는 교재라 삽화 장의 글 수 제한만 넓힌다(공용 빌더는 고치지 않는다)
    b = 원래()
    b.COUNTS['삽화'] = (0, 90)
    return b


새꼴.빌더 = 빌더
(작업 / 'figures').mkdir(parents=True, exist_ok=True)
out, 모양, 쪽, 자리, n = [], {}, {}, {}, 0
for 번, 장 in enumerate(원고.장들, 1):
    if 볼장 and 번 not in 볼장:
        continue
    n += 1
    쪽[n], 자리[n] = 번, 장.get('자리')
    노트 = ' / '.join(장['노트'])          # 이어 말하는 문단들. 글 안의 [1]은 그림의 번호
    assert 노트.count(' / ') == len(장['노트']) - 1, (장['제목'], '노트에 빗금이 있다')
    if 장.get('꼴') == '표지':
        out.append('\n'.join([f'## SLIDE {n:02d} — {장["제목"]}', '### 화면 내용', '- 유형: 표지', '- 기관: 경남대학교 피지컬AI 사관학교', f'- 과정: {장["과정"]}', f'- 부제: {장["부제"]}', f'- 아이콘: {장["아이콘"]}',
                              f'- 노트: {노트}', '### 화면 구성', '기본 배치', '### 제작 기준', '현장 교재', '']))
        continue
    if 장.get('꼴'):          # 간지 · 카드 · 목차 · 흐름 · 문답 · 표는 공용 빌더의 유형 그대로(지금 교재와 같은 꼴)
        줄 = [f'- 유형: {장["꼴"]}']
        if 장['꼴'] == '간지':
            줄 += ([f'- 구분: {장["구분"]}'] if 장.get('구분') else []) + [f'- 부제: {장["부제"]}']
        elif 장['꼴'] == '문답':
            줄 += [f'- 메시지: {장["메시지"]}', f'- 문장: {장["문장"]}', '- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(장['보기'], 1)]
        elif 장['꼴'] in ('카드', '흐름', '목차'):
            줄 += ([] if 장['꼴'] == '목차' else [f'- 아이콘: {장["아이콘"]}', f'- 메시지: {장["메시지"]}']) + ['- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(장['요소'], 1)]
        else:
            줄 += [f'- 메시지: {장["메시지"]}', f'- 머리: {장["머리"]}', '- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(장['요소'], 1)]
        out.append('\n'.join([f'## SLIDE {n:02d} — {장["제목"]}', '### 화면 내용'] + 줄 + [f'- 노트: {노트}', '### 화면 구성', '기본 배치', '### 제작 기준', '현장 교재', '']))
        continue
    함 = getattr(그림, 장['그림'])
    f = 함(장)
    f.write(작업 / 'figures')
    모양[f.name] = f.styles
    out.append('\n'.join([f'## SLIDE {n:02d} — {장["제목"]}', '### 화면 내용', '- 유형: 삽화', f'- 메시지: {장["메시지"]}', f'- 그림: figures/{f.name}', '- 요소:'] + [f'  {k}. {t}' for k, t in enumerate(f.items, 1)]
                         + [f'- 노트: {노트}', '### 화면 구성', re.sub(r'\s+', ' ', 함.__doc__.strip()), '### 제작 기준', '현장 교재', '']))
md = 작업 / f'덱_{벌}.md'
md.write_bytes((f'# {원고.이름}\n\n' + '\n'.join(out)).encode('utf-8'))
코드꼴 = re.compile(r"^(MATCH \(|CREATE \(|MERGE \(|\(a:Asset\)|\(c:Component\)|c\.name$|s\.tag$|s\.limit$)")


def 뒤(prs):
    b = sys.modules['deck2pptx']
    prs.core_properties.title, prs.core_properties.comments = 원고.장들[0]['제목'].replace(' / ', ' '), ''          # 파일 정보에 도구 이름이 남지 않게
    for n, sl in enumerate(prs.slides, 1):
        for sh in sl.shapes:
            if not sh.has_text_frame:
                continue
            글 = sh.text_frame.text
            if 쪽[n] == 1 and '\n' not in 원고.장들[0]['부제'] and 글.replace('\v', ' ').startswith(re.sub(r'\*\*', '', 원고.장들[0]['부제'].split(' / ')[0])):
                for q in sh.text_frame.paragraphs:
                    q.line_spacing = 1.25
                    for r in q.runs:
                        r.font.color.rgb = b.RGBColor.from_string('8FCFF8' if r.font.bold else 'FFFFFF')
            if 코드꼴.match(글):
                for q in sh.text_frame.paragraphs:
                    for r in q.runs:
                        r.font.name = 'Consolas'
        if 쪽[n] == 1:
            continue
        if 가이드 := 원고.장들[쪽[n] - 1].get('가이드'):
            글 = f'가이드 {가이드}'
            w = b.text_w(글, 13) + 0.44
            b.add_box(sl, b.MX + b.CW - w, 0.48, w, 0.36, b.SKY_SOFT, radius=0.5).name = '가이드 칸'
            b.add_text(sl, b.MX + b.CW - w, 0.5, w, 0.32, 글, 13, b.SKY_D, bold=True, align=b.PP_ALIGN.CENTER, name='가이드 번호', slide_no=n, max_lines=1)
        if 자리[n]:
            w, g = 1.0, 0.06
            x0 = b.MX + b.CW - (len(원고.눈금) * w + (len(원고.눈금) - 1) * g)
            for i, t in enumerate(원고.눈금):
                지금 = i + 1 in 자리[n]
                b.add_box(sl, x0 + i * (w + g), 0.86, w, 0.05, b.SKY_D if 지금 else b.LINE, shape=b.MSO_SHAPE.RECTANGLE).name = f'자리 눈금 {i + 1}'
                b.add_text(sl, x0 + i * (w + g), 0.5, w, 0.32, t, 12, b.SKY_D if 지금 else b.MUTED, bold=지금, align=b.PP_ALIGN.CENTER, name=f'자리 {t}', slide_no=n, max_lines=1)


if __name__ == '__main__':
    걸림 = 새꼴.짓기(md, 나갈, 모양, 쪽=쪽, 뒤=뒤)[1]
    print(원고.이름, '장', len(out), '걸림', len(걸림))
    print('\n'.join(걸림 + 틀.넘침))
    sys.exit(bool(걸림 or 틀.넘침))
