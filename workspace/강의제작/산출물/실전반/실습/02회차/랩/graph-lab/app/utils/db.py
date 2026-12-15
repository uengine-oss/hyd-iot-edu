"""실습 폴더 전용 Neo4j 준비. 포털 DB에 접속하지 않는다."""
from pathlib import Path
import ipaddress,json,subprocess,sys,time,urllib.request,urllib.parse,uuid,webbrowser
HERE=Path(__file__).resolve().parents[2]
STATE=HERE/'.lab_connection.json'
IMAGE='neo4j:5.26-community'

_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # 프록시를 거치지 않는 연결(open_url)


def open_url(request, timeout):
    """urllib.request.urlopen과 같되, 이 PC 안(localhost · 127.0.0.0/8 · ::1)으로 가는 요청은 프록시를 거치지 않는다 — 학교 · 회사망의 프록시 설정(HTTP_PROXY · 윈도우 시스템 프록시)은
    로컬 주소까지 프록시로 보내(NO_PROXY가 없으면 127.0.0.1 · localhost도, 윈도우의 <local>은 점 없는 이름만 뺀다) 랩 DB · 이 PC의 서버에 닿지 못하게 한다.
    바깥으로 가는 요청은 그 설정을 그대로 따른다."""
    url = request.full_url if isinstance(request, urllib.request.Request) else str(request)
    host = (urllib.parse.urlsplit(url).hostname or '').lower()
    try:
        local = host == 'localhost' or host.endswith('.localhost') or ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = False
    return (_DIRECT.open if local else urllib.request.urlopen)(request, timeout=timeout)


class DockerOff(RuntimeError):
    """Docker에 닿지 못했다(Docker Desktop이 꺼져 있거나 아직 다 뜨지 않았거나 깔려 있지 않다) — Docker의 영어 오류 대신 할 일을 말한다."""

DOCKER_OFF='Docker Desktop이 켜져 있지 않습니다 — Docker Desktop을 켜고 다 뜰 때까지 기다린 뒤 python run.py db를 다시 실행합니다.'

def docker(*args):
    run=lambda *a:subprocess.run(['docker',*a],capture_output=True,text=True,encoding='utf-8',errors='replace')
    try:result=run(*args)
    except FileNotFoundError:raise DockerOff(DOCKER_OFF) from None      # docker 명령이 없다
    if result.returncode:
        # 실패한 까닭이 Docker에 닿지 못한 것인지는 오류 글로 짐작하지 않고 Docker에게 다시 물어 가른다. 닿는데도 실패한 것(없는 컨테이너 등)은 Docker의 글 그대로 낸다.
        if run('version','--format','{{.Server.Version}}').returncode:raise DockerOff(DOCKER_OFF)
        raise RuntimeError(result.stderr.strip() or 'Docker 실행을 확인하세요.')
    return result.stdout.strip()

def create():
    """이 폴더 전용 새 컨테이너. 라벨 hyd.practice.id가 .lab_connection.json의 id와 같아야 다음에 다시 쓴다."""
    token=uuid.uuid4().hex[:12];name='hyd-student-'+token
    docker('run','-d','--name',name,'--label','hyd.practice.id='+token,
           '--memory=1g','-p','127.0.0.1::7474','-p','127.0.0.1::7687',
           '-e','NEO4J_AUTH=none','-e','NEO4J_server_memory_heap_initial__size=256m',
           '-e','NEO4J_server_memory_heap_max__size=512m','-e','NEO4J_server_memory_pagecache_size=128m',IMAGE)
    return {'id':token,'container':name,'username':'neo4j','password':'','scope':'이 실습 폴더 전용 로컬 DB'}

def prepare():
    state=None;renewed=False
    if STATE.exists():
        state=json.loads(STATE.read_text(encoding='utf-8'))
        # 폴더를 USB 등으로 다른 PC에 옮기면 .lab_connection.json만 오고 컨테이너는 오지 않는다. 그때는 새 DB를 만들되, 그 사실을 알린다.
        if not docker('ps','-a','-q','--filter','name=^/'+state['container']+'$'):
            print(f'이 폴더의 랩 DB({state["container"]})가 이 PC의 Docker에 없습니다. 폴더를 다른 PC에서 옮겨 왔거나 그 DB가 지워진 경우입니다.\n'
                  '이 폴더 전용 랩 DB를 새로 만듭니다. 새 DB는 비어 있으니 python run.py load로 다시 넣습니다.')
            state=None;renewed=True
        else:
            info=json.loads(docker('inspect',state['container']))[0]
            if info['Config']['Labels'].get('hyd.practice.id')!=state['id']:
                raise RuntimeError('이 실습에서 만든 DB가 아닙니다. .lab_connection.json을 확인하세요.')
            if not info['State']['Running']:docker('start',state['container'])
    if state is None:state=create()
    # Docker의 임의 호스트 포트는 재시작 후 달라질 수 있다.
    # 저장된 주소 대신 현재 실행 중인 컨테이너의 매핑을 사용한다.
    info=json.loads(docker('inspect',state['container']))[0]
    ports=info['NetworkSettings']['Ports']
    http=ports['7474/tcp'][0]['HostPort'];bolt=ports['7687/tcp'][0]['HostPort']
    connect=urllib.parse.quote(f'bolt://127.0.0.1:{bolt}',safe='')
    state.update(browser=f'http://127.0.0.1:{http}/browser/?connectURL={connect}',
                 http=f'http://127.0.0.1:{http}',bolt=f'bolt://127.0.0.1:{bolt}')
    STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    deadline=time.monotonic()+90
    while True:
        try:
            with open_url(state['http'],timeout=3) as response:
                if response.status==200:break
        except (OSError,TimeoutError):pass
        if time.monotonic()>deadline:raise RuntimeError('DB 시작 대기 시간을 넘었습니다. 같은 명령으로 다시 확인하세요.')
        time.sleep(1)
    print('랩 DB 준비 완료\nBrowser: '+state['browser']+'\nConnect URL: '+state['bolt']+'\nUsername: neo4j / Password: 비워 둠')
    if renewed:print('새로 만든 랩 DB라 비어 있습니다. python run.py load로 넣습니다.')
    return state

if __name__=='__main__':
    try:
        state=prepare()
        if '--no-open' not in sys.argv:webbrowser.open(state['browser'])
    except (OSError,ValueError,KeyError,RuntimeError) as e:
        print('랩 DB 준비 확인 필요: '+str(e));sys.exit(1)
