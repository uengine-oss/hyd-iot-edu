"""넣을 문서를 고르는 기능 — python run.py sources가 choose_sources(data_folder, features_folder)를 부른다.

무엇을 넣고 뺄지는 사람이 source_choice.csv에 까닭과 함께 적고, 이 기능은 그 파일과 문서 목록을 읽어 고른다.
같은 문서가 여러 판이면 문서 목록에서 상태가 「사용 중」인 판만 넣는다. 새 문서가 오면 source_choice.csv에 한 줄만 더한다.
"""
import csv
from pathlib import Path


def rows(path):
    lines = [l for l in Path(path).read_text(encoding='utf-8-sig').splitlines() if not l.lstrip().startswith('#')]
    return list(csv.DictReader(lines))


def choose_sources(data_folder, features_folder):
    choice = {r['문서_번호']: r for r in rows(Path(features_folder) / 'source_choice.csv')}
    out = []
    for doc in rows(Path(data_folder) / 'document_list.csv'):
        picked = choice.get(doc['문서_번호'])
        if picked is None:
            put, why = False, 'source_choice.csv에 아직 정하지 않은 문서'
        elif picked['넣음'] != '넣음':
            put, why = False, picked['까닭']
        elif doc['상태'] != '사용 중':
            put, why = False, f'지금 쓰는 판이 아님(문서 목록 상태: {doc["상태"]})'
        else:
            put, why = True, picked['까닭']
        out.append({'문서_번호': doc['문서_번호'], '판': doc['판'], '파일': doc['파일'], '넣음': put, '까닭': why})
    return out
