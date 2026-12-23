"""문서를 청크로 나누는 기능 — python run.py chunks가 make_chunks(documents)를 부른다.

SOP마다 자르면 절 머리에 적힌 조건이 SOP와 떨어지므로 절(「## 」로 시작하는 줄) 하나를 한 청크로 둔다.
청크마다 어느 문서 몇 판의 몇 절인지 붙여, 나중에 지식마다 어디서 왔는지 되짚을 수 있게 한다.
"""
SECTION_MARK = '## '      # 절을 여는 줄의 머리 — 미리 준 두 판 견주기 · 근거 문장의 절 찾기(app/utils)도 「## 」 줄로 절을 가른다


def make_chunks(documents):
    chunks = []
    for doc in documents:
        title, body = None, []
        for line in doc['글'].splitlines():
            if line.startswith(SECTION_MARK):
                if title:
                    chunks.append(piece(doc, title, body, sum(1 for c in chunks if c['문서_번호'] == doc['문서_번호']) + 1))
                title, body = line[len(SECTION_MARK):].strip(), []
            elif title:
                body.append(line)
        if title:
            chunks.append(piece(doc, title, body, sum(1 for c in chunks if c['문서_번호'] == doc['문서_번호']) + 1))
    return chunks


def piece(doc, title, body, n):
    return {'청크_번호': f'{doc["문서_번호"]}-{doc["판"]}-{n:02d}', '문서_번호': doc['문서_번호'], '판': doc['판'],
            '절': title, '글': '## ' + title + '\n' + '\n'.join(body).strip()}
