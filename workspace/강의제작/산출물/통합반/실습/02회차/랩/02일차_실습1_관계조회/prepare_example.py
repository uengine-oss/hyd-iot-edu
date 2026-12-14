"""관계 조회 실습의 제공 예제만 적재한다. 학생이 작성할 조회문은 만들지 않는다."""
from pathlib import Path
import json,sys,urllib.request
from lab_db import DockerOff,open_url,prepare
HERE=Path(__file__).resolve().parent

def main():
    state=prepare()
    marker=HERE/'예제_준비.json'
    if marker.exists() and json.loads(marker.read_text(encoding='utf-8')).get('id')==state['id']:
        print('기존 실습 DB를 엽니다.')
        return
    def run(statement):
        req=urllib.request.Request(state['http']+'/db/neo4j/tx/commit',json.dumps({'statements':[{'statement':statement}]}).encode(),{'Content-Type':'application/json'})
        with open_url(req,timeout=30) as response:data=json.load(response)
        if data['errors']:raise RuntimeError(data['errors'])
        return [x['row'] for x in data['results'][0]['data']]
    # 이 패키지의 고정 예제에는 문자열 내부 세미콜론이 없다.
    source='\n'.join(line for line in (HERE/'예제_적재.cypher').read_text(encoding='utf-8-sig').splitlines() if not line.strip().startswith('//'))
    for statement in source.split(';'):
        if statement.strip():run(statement)
    counts={'nodes':run('MATCH (n) RETURN count(n)')[0][0],'relationships':run('MATCH ()-[r]->() RETURN count(r)')[0][0]}
    if counts!={'nodes':20,'relationships':19}:raise RuntimeError('예제 수량 확인 필요: '+str(counts))
    marker.write_text(json.dumps({'id':state['id'], **counts},indent=2),encoding='utf-8')
    print('예제 준비 완료: 노드 20개 · 관계 19개.')

if __name__=='__main__':
    try:main()
    except DockerOff:      # lab_db의 글은 lab_db.py를 다시 치라고 한다 — 여기서 그대로 따르면 예제 없이 빈 DB가 열린다
        print('예제 준비 확인 필요: Docker Desktop이 켜져 있지 않습니다. Docker Desktop을 켜고 다 뜰 때까지 기다린 뒤 python prepare_example.py 를 다시 실행하세요.');sys.exit(1)
    except (OSError,ValueError,KeyError,RuntimeError) as e:
        print('예제 준비 확인 필요: '+str(e)+' — Docker Desktop이 켜져 있는지 보고 다시 실행하세요.');sys.exit(1)
