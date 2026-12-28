# 눈앞에서 움직이는 AI — 로봇 · 드론 · 자동차 · 가상 생물 (7회차 1시간 실습 후보, 장치 없이)

조사일 2026-12-27. 괄호 안 날짜는 마지막 커밋이나 마지막 판이 나온 날이다.

- **[직접]** 강사 PC에서 이날 직접 돌려 확인했다. i5-1335U, 내장 그래픽(Iris Xe), 메모리 16GB, Windows 11, Python 3.14, Node 26.13이라 학생 노트북과 거의 같은 조건이다.
- **[문서]** 공식 문서나 저장소 글에서 읽었고, 돌려 보지는 않았다.
- **[짐작]** 조사한 사람의 판단이다.

**먼저 알아 둘 것 셋**

1. 가장 앞선 후보는 「로봇 개에게 말로 심부름 시키기」(후보 1)와 「상 주고 벌 주며 걷기 가르치기」(후보 2)다. 둘 다 핵심이 되는 것을 직접 확인했고, 0원이며, 학생 묶음에 넣어 나눠 줘도 되는 라이선스다. 앞에서 배운 MCP 서버와 스킬을 그대로 쓴다.
2. 가장 큰 함정은 파이썬이다. 파이썬용 로봇 시뮬레이터는 Windows 11의 「스마트 앱 컨트롤」이 켜진 이 PC에서 통째로 막혔다. 브라우저나 Node에서 도는 판은 같은 PC에서 문제없이 돌았다.
3. 아직 안 해 본 것이 있다. Codex에 실제로 붙이지는 않고, Codex가 부를 명령을 명령줄에서 대신 불러 확인했다. 후보 1의 3D 화면도 아직 없고 숫자로만 확인했다.

## 브라우저에서 바로 도는 로봇 · 물리 시뮬레이터 가운데 설치가 가볍고 LLM이 명령을 보낼 수 있는 것은? 로봇 모델을 무료로 쓸 수 있나?

### Takeaway

Windows 노트북에서는 구글 딥마인드의 물리 엔진 MuJoCo를 **브라우저 · Node용 공식 판**(WebAssembly)으로 쓰는 것이 가장 안전하다. 로봇팔 · 로봇 개 · 휴머노이드 · 드론 모델은 딥마인드의 무료 모음(MuJoCo Menagerie)에 있고, 로봇마다 BSD · Apache · MIT 같은 너그러운 라이선스가 붙어 있다.

### Cited Findings

**MuJoCo 브라우저 · Node용 판은 이 조건에서 잘 돈다**

- 딥마인드가 직접 만들고 관리하며 `npm install @mujoco/mujoco` 한 줄로 깐다. — [공식 설명](https://github.com/google-deepmind/mujoco/blob/main/wasm/README.md)
- 최신 판은 4.2.0(2026-12-16), Apache-2.0이다. — [npm](https://www.npmjs.com/package/@mujoco/mujoco)
- [직접] 설치 6초, 불러오기 0.1초. 상자 하나를 떨어뜨리는 장면을 1초에 약 9만 걸음 계산했다.
- [직접] 딥마인드 저장소에는 「이미 걷기를 배운」 로봇 개 두뇌가 들어 있다([go1_policy.onnx, Apache-2.0, 2026-12-23](https://github.com/google-deepmind/mujoco_playground/tree/main/rss2025/mujoco_playground/experimental/sim2sim)). Node에서 돌리자 「초속 0.8m로 앞으로 3초」에 2.34m를 걷고, 「왼쪽 돌기 2초」에 약 168도를 돌았다. 옆걸음과 뒷걸음도 됐다. 10초 분량을 0.17초에 계산했다(약 60배 빠름).
- [직접] 무료 드론 모델([Crazyflie 2, MIT](https://github.com/google-deepmind/mujoco_menagerie/tree/main/bitcraze_crazyflie_2))도 「이륙 1m → 앞으로 2m → 왼쪽 1m에 높이 1.5m → 제자리 → 착륙」을 그대로 따라 했다. 자세를 잡는 조종기는 직접 짰고, 모델의 비트는 힘 한계를 100배로 키워야 했다.

**파이썬용 판은 Windows 보안 기능에 막혔다**

- [직접] `mujoco` 4.2.0과 3.11.0을 깔고 불러오자 둘 다 「애플리케이션 제어 정책에서 이 파일을 차단했습니다」(WinError 4551)로 멈췄다. Windows 기록에는 스마트 앱 컨트롤이 서명 없는 `mujoco.dll`을 막았다고 남았다. `pymunk`와 `pygame-ce`도 똑같이 막혔고, `numpy`와 `onnxruntime`은 통과했다.
- 스마트 앱 컨트롤은 알려지지 않은 서명 없는 코드를 기본으로 막는다. — [마이크로소프트 문서(2026-10-06 갱신)](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/overview)
- [직접] `pybullet`은 Windows용으로 미리 만든 파일이 없어, 컴파일러 없이는 깔 수 없다. 마지막 판이 3.2.7(2025-01-30)이다. — [PyPI](https://pypi.org/project/pybullet/)
- [직접] 강화학습 입문 묶음 `gymnasium[box2d]`도 Python 3.14에서는 같은 문제가 있다. 필요한 `box2d` 2.3.10이 3.13용까지만 있다. — [PyPI](https://pypi.org/project/box2d/)
- MuJoCo 파이썬 판은 4.0.1(2026-11-11)부터 브라우저로 보는 화면이 Windows에서도 된다고 한다. — [변경 기록](https://mujoco.readthedocs.io/en/4.2.0/changelog.html). 이 PC에서는 위 차단 때문에 확인하지 못했다.

**무료 로봇 모델 — MuJoCo Menagerie(2026-12-22)**

- 로봇 개: Unitree Go1 · Go2, Boston Dynamics Spot(모두 BSD-3). 휴머노이드: Unitree G1(BSD-3), Apptronik Apollo(Apache-2.0). 팔: Franka Panda, SO-ARM100, SO-101(모두 Apache-2.0). 드론: Crazyflie 2(MIT), Skydio X2(Apache-2.0). — [Menagerie 목록](https://github.com/google-deepmind/mujoco_menagerie)

**설치 없이 바로 열리는 로봇**

- [직접] [Microduck 시뮬레이터](https://pollen-robotics-microduck-simulator.hf.space/)(허깅페이스의 로봇 회사 폴렌이 만든 25cm 오리 로봇)가 이 PC에서 초당 54~63장으로 돌았다. 앱 코드는 Apache-2.0이고 2026-12-07에 갱신됐다. — [스페이스](https://huggingface.co/spaces/pollen-robotics/microduck-simulator)
- [직접] [mjswan 데모](https://ttktjmt.github.io/mjswan/)에서 휴머노이드 G1과 로봇 개 Go1을 속도 칸으로 움직일 수 있다. 배운 횟수별 두뇌(model_0 ~ model_2000)도 골라 끼울 수 있다. 앞으로 속도 1을 주자 2000번 배운 두뇌는 다리를 바꿔 디디며 걸었다. 0번 배운 두뇌는 가만히 서 있었다(이쪽에는 속도를 주지 않고 봤다). Apache-2.0, 2026-12-24. — [저장소](https://github.com/ttktjmt/mjswan)

**그 밖의 시뮬레이터**

- 가상 아두이노 Wokwi에는 「실험적」 MCP 서버가 있고 계정 토큰이 필요하다. — [문서](https://docs.wokwi.com/wokwi-ci/mcp-support). 무료 사용자는 최근 30일 동안 50분, 한 번에 5분까지다. — [문서](https://docs.wokwi.com/wokwi-ci/getting-started). VS Code에서는 코드를 먼저 컴파일해야 돈다. — [문서](https://docs.wokwi.com/vscode/getting-started)
- Webots(Apache-2.0, 2026-12-25)는 R2025a Windows 설치 파일이 약 263MB다. — [내려받기](https://github.com/cyberbotics/webots/releases). MCP 서버로는 R2025b를 Windows에서 시험했다는 [mcp_webots](https://github.com/colin-live/mcp_webots)(2026-10-27)가 있다(검색 결과 요약으로만 봤다).
- 물리 놀이를 직접 만들 재료로는 three.js 0.188(2026-12-21, MIT)과 물리 엔진 Rapier 0.21(2026-09-25, Apache-2.0)이 살아 있다. — [three](https://www.npmjs.com/package/three), [rapier](https://www.npmjs.com/package/@dimforge/rapier3d-compat)

### Inferences

- [짐작] 파이썬 시뮬레이터를 고르면 반에서 몇 명은 첫 화면도 보기 전에 「파일을 차단했습니다」에서 멈춘다. 보안 기능을 끄라고 시키는 것은 피하고 브라우저 · Node 판으로 고르는 편이 낫다.
- [직접 + 문서] 인터넷에 떠 있는 https 페이지에서 내 PC의 프로그램으로 곧장 잇는 길은 막혔다. 크롬은 이런 연결에 허락 창을 띄운다([크롬 문서](https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access)). 같은 페이지를 내 PC의 `localhost` 주소로 비춰 주자 바로 이어졌다.

### Gaps

- 학생 PC 가운데 스마트 앱 컨트롤이 켜진 비율은 모른다.
- Webots가 내장 그래픽에서 얼마나 부드러운지, Gazebo 웹 화면이 Windows에서 되는지는 근거를 찾지 못했다.
- three.js와 Rapier로 만든 「말로 조종하는 로봇」 완성 예제는 확인하지 못했다.

## 「빨간 블록을 파란 상자에 넣어 줘」처럼 말로 시키면 움직이는 LLM 로봇 예제는 무엇이 살아 있고, 초보가 따라 할 만한 것은?

### Takeaway

유명한 원조(Code as Policies, ROS-LLM)는 멈췄고, 지금은 로봇을 MCP 도구로 내놓는 방식이 살아 있다. Codex가 가상 로봇팔 과제 7개를 모두 첫 시도에 해낸 공개 기록도 있다. 다만 공개된 것은 대부분 Linux나 파이썬용이거나 갓 만든 개인 저장소라, 1시간 수업에는 도구 서너 개짜리 작은 판을 우리가 만들어 주는 편이 낫다.

### Cited Findings

**Codex가 실제로 로봇팔을 움직인 기록**

- 버튼 누르기, 블록 정리, 탑 쌓기, 「hello world」 쓰기 등 7개 과제를 GPT-6.2 Sol이 모두 첫 시도에 100점으로 해냈다. 한 과제에 14초~4분이 걸렸다. 과제마다 한 번씩만 해 본 기록이고, Linux에서만 돌며 라이선스 표시가 없다(2026-11-19). — [codex-mujoco-robotics](https://github.com/thunderrun/codex-mujoco-robotics)
- 같은 실험의 구슬 붓기는 처음에 21개 중 10개만 들어갔다. **요령서(SKILL.md)와 움직임 조절기를 함께** 고치자 같은 모델이 21개를 다 넣었다. 만든 사람도 둘을 합친 결과라고 밝힌다. — [같은 곳](https://github.com/thunderrun/codex-mujoco-robotics)
- 움직이는 컨베이어에서 불량을 골라내는 일은 Codex가 16개 중 6개, 전통 방식이 15개였다. 시간을 맞추지 못한 것이 까닭이다. — [mujoco_llm_experiments](https://github.com/tpp6me/mujoco_llm_experiments)

**우리 조건에 가까운 것**

- `benchtop-mcp`: 책상 로봇팔(SO-ARM100)을 MCP 도구 13개로 움직인다. Node만 있으면 되고 파이썬과 그래픽카드가 필요 없다. 브라우저에 3D 화면이 뜬다. 옮기기 · 쌓기 · 색깔 분류 · 벽 넘기기 과제가 있고 성공을 자동으로 판정한다. 작은 모델(claude-haiku-5-5)이 위치를 숫자로 받을 때 20번 중 20번, 카메라만 볼 때 16번 성공했다. MIT(2026-12-17). — [benchtop-mcp](https://github.com/4kwang17/benchtop-mcp)
  - 약점: 만든 지 열흘 남짓이고 별이 0개다. Linux에서만 시험했다. Windows용 코드는 들어 있으나 만든 사람도 「시험 안 함」이라고 적었다. 모르는 사람의 새 저장소라 실행하지 않고, 설명과 Windows 관련 코드만 읽었다.
- Microduck용 MCP 서버가 둘 있다. [joeynyc 판](https://github.com/joeynyc/microduck-mcp)(Apache-2.0, 2026-10-31)은 Codex 등록 명령까지 [문서](https://github.com/joeynyc/microduck-mcp/blob/main/docs/clients.md)에 있지만, Windows에서는 WSL로 돌리라고 하고, 움직이는 화면 창에 대한 설명이 없다. [aj-dev-smith 판](https://github.com/aj-dev-smith/microduck-mcp)(Apache-2.0, 2026-12-23)은 브라우저 화면이 있지만 저장소 셋과 `uv`가 필요하다.
- [직접] 공식 Microduck 페이지는 걷기 · 차기 · 위치 읽기를 밖에서 부를 수 있게 열어 둔다([game.js의 `window.rl`](https://huggingface.co/spaces/pollen-robotics/microduck-simulator/blob/main/app/src/game/game.js)). 이 페이지를 `localhost`로 비추고 짧은 연결 조각을 끼우자, 브라우저를 건드리지 않고 명령줄만으로 오리가 걷고 돌았다. 「위치 보기 → 조금 움직이기 → 다시 보기」를 23번 되풀이해 공을 1.5m 보냈다. 처음 두 번의 차기는 헛발이었다.
- 로블록스 스튜디오에는 공식 MCP 서버가 들어 있고 「빠른 연결」 목록에 Codex CLI가 있다. AI가 코드 실행, 플레이 시작 · 멈춤, 화면 찍기, 오류 읽기를 할 수 있다. — [로블록스 문서](https://create.roblox.com/docs/studio/mcp)

**화면만 살아 있거나 멈춘 것**

- [직접] [LLM Trajectory](https://llm-trajectory.boesch.dev/)는 브라우저에서 Franka 팔이 뜨고 「빨간 블록을 접시에」를 시키는 꼴이다. 오늘 한국어로 시키자 두뇌 쪽이 「모델 없음(404)」 오류를 냈다. 두뇌 주소는 바꿀 수 있지만 라이선스 파일이 없다(2026-07-26). — [저장소](https://github.com/Encrux/llm_trajectory)
- [직접] [ArmPilot](https://redchar1992.github.io/armpilot/)은 웹 데모가 열린다. 웹에서는 AI가 아니라 정해진 문장(중국어 · 영어)만 알아듣는다. MIT(2026-08-19). — [저장소](https://github.com/Redchar1992/armpilot)
- [직접] [BamBot](https://bambot.org)은 첫 화면만 열리고 로봇 조종 화면은 서버 오류(500)였다. 저장소는 2025-07-14에 멈췄다. — [저장소](https://github.com/timqian/bambot)
- [Code as Policies](https://github.com/google-research/google-research/tree/master/code_as_policies)는 2024-02-16, [ROS-LLM](https://github.com/Auromix/ROS-LLM)은 2023-07-10이 마지막이다.

**살아 있지만 초보 노트북에는 무거운 것**

- [ros-mcp-server](https://github.com/robotmcp/ros-mcp-server)(별 1,615, Apache-2.0, 2026-12-26)는 Codex CLI를 지원하지만 로봇 운영체제 ROS가 깔려 있어야 한다.
- [isaac-sim-mcp](https://github.com/omni-mcp/isaac-sim-mcp)(MIT, 2026-10-13)는 NVIDIA Isaac Sim이 필요하다.
- 딥마인드의 [로봇 스킬 묶음](https://github.com/google-deepmind/robotics-antigravity-plugin)(Apache-2.0, 별 639, 2026-12-18)은 `npx skills add`로 받는다. 이것을 옮긴 [open-robotics-plugin](https://github.com/eust-w/open-robotics-plugin)(별 334, 2026-12-06)은 Codex CLI에서 스킬 27개가 모두 불러와졌다고 적었다. 재미있지만 파이썬 MuJoCo가 필요해 위의 차단에 걸린다.

### Inferences

- [짐작] 초보에게 맞는 짜임은 도구 서너 개다(지금 위치 보기, 걷기, 돌기, 멈추기). AI는 「어디로 얼마나」만 정하고, 다리를 움직이는 빠른 일은 이미 배운 두뇌가 맡는다. 컨베이어 기록이 그 까닭을 보여 준다.
- [짐작] 「스킬을 고치면 로봇이 나아진다」는 앞 회차에서 배운 스킬을 눈으로 보는 좋은 장면이다. 같은 심부름을 스킬 없이 한 번, 스킬을 쓴 뒤 한 번 시켜 부른 횟수를 견줄 수 있다.
- [짐작] 위치를 숫자로 알려 주면 강의에서 주는 작은 모델 키로도 될 가능성이 크다(작은 모델의 20번 중 20번 기록).

### Gaps

- Codex에 MCP로 직접 붙여 본 것은 아니다. 명령줄에서 같은 명령을 불러 대신 확인했다.
- `benchtop-mcp`가 Windows에서 도는지는 모른다.
- 「빨간 블록을 파란 상자에」를 이 PC에서 끝까지 해내는 것은 아직 못 봤다.
- 원조 가운데 SayCan 저장소의 지금 상태는 확인하지 않았다. [LeRobot](https://pypi.org/project/lerobot/)(0.7.1, 2026-12-10)은 살아 있지만 실제 로봇팔을 가르치는 도구로 보고 깊이 보지 않았다.

## 스스로 배우는 것을 CPU만으로 몇 분 안에 눈에 보이게 하는 예제는? LLM이 상벌을 고쳐 주는 방식은 초보가 할 수 있나?

### Takeaway

된다. 이 노트북에서 작은 생물이 **약 15초** 만에 걷기를 배웠고, 상벌을 한 줄 바꾸자 「뒤집혀서 기기」가 「서서 걷기」로 바뀌었다. 상벌 식은 학생이 말로 바라는 모습을 쓰고 Codex가 고치면 되므로 초보도 할 수 있다. 3D 로봇이 맨 처음부터 걷기를 배우는 것은 여전히 그래픽카드로 1~2시간 걸리는 일이다.

### Cited Findings

**직접 잰 것: 다리 둘 달린 옆모습 생물(직접 짠 짧은 코드, Node + MuJoCo)**

약 4,800번 시도하는 데 14~15초가 걸렸다. 거리는 5초 동안 간 거리이고, 서로 다른 출발점으로 두 번 돌렸다.

| 준 상벌 | 배운 뒤 거리 | 몸이 뒤집힌 시간 | 눈에 보이는 모습 |
|---|---|---|---|
| 앞으로 간 만큼 상 | 2.8m, 2.4m | 86%, 82% | 벌렁 뒤집혀서 기어간다 |
| 앞으로 간 만큼 상 + 기울거나 주저앉으면 벌 | 5.5m, 4.1m | 0%, 0% | 똑바로 서서 걷는다 |
| 몸이 높은 만큼 상 | 0.0m, 0.1m | 0%, 0% | 꼿꼿이 서 있기만 한다 |

- 상을 엉성하게 주면 뒤집혀 달리는 일은 널리 알려진 현상이다. 한 연구자는 가상 치타가 뒤로 벌렁 넘어진 채 달리기를 배운 사례를 적었다. — [Alex Irpan(2018)](https://www.alexirpan.com/2018/02/14/rl-hard.html)

**설치 없이 브라우저에서 배우는 것**

- [직접] 한국어 강좌 [studyMicroDuck](https://samcho93.github.io/studyMicroDuck/)의 「강화학습」 탭에서 오리 로봇의 균형 잡기를 학습시켰다. 단추 하나로 96초 만에 300번이 끝났다. 버티는 시간이 121번째에 1.9초, 끝에 6.4초로 늘며 그래프가 올라갔다. 사이트는 「CPU라 보행까지는 어렵지만 균형은 수 분 안에 오른다」고 적었다. 28강, 코드 Apache-2.0, 오리 모양 파일은 비상업 전용(2026-12-04). — [저장소](https://github.com/samcho93/studyMicroDuck)
- [Microduck School](https://huggingface.co/spaces/ysharma/gr-workflow-microduck-school)은 「뒤에 있는 표시까지 걸어가」처럼 쓰면 오리가 160~200번 해 보며 30~60초에 배운다. 걷기 자체는 그대로 두고 「어디로 얼마나 걸을지」를 정하는 숫자 15개만 찾는다. 목표까지 가기, 멀리 가기, 제자리 돌기, 동그라미 돌기, 공 밀기 다섯 가지다. 라이선스 표시가 없고 조사 때는 잠든 상태였다(2026-09-01).
- [주차를 배우는 자동차](https://trekhleb.dev/self-parking-car-evolution)는 [직접] 이 PC에서 바로 돌았다(MIT, 2025-11-23). 기본값이 100대를 2대씩 17초라 한 세대에 약 14분이 걸린다. 만든 사람은 약 40세대부터 주차할 기미가 보이고 몇 시간이 필요하다고 적었다. — [만든 사람 글](https://trekhleb.dev/blog/2021/self-parking-car-evolution)

**LLM이 상벌을 고치는 방식**

- 원조 [Eureka](https://github.com/eureka-research/Eureka)는 NVIDIA의 IsaacGym이 필요하고 2024-05-03에 멈췄다.
- CPU로 하는 작은 판이 있다. 골짜기에서 차를 끌어올리는 문제에서 원래 상으로는 0%, 사람이 짠 상으로는 36%, Claude가 첫 차례에 짠 상으로는 100% 깃발에 닿았다. 전체가 23분 걸렸다. — [Union.ai 튜토리얼](https://www.union.ai/docs/v2/union/tutorials/reinforcement-learning/eureka-reward-design/)
- [Microduck Academy](https://huggingface.co/spaces/tfrere/microduck-academy-WIP)는 문장을 쓰면 AI가 상벌 코드를 짜고 오리를 학습시킨다. 본인 허깅페이스 계정으로 돈이 들고 한 번에 5달러까지다.

**이 조건에 안 맞는 것**

- Microduck의 공식 걷기 학습은 NVIDIA 그래픽카드로 1~2시간 걸린다. — [microduck_rl](https://github.com/pollen-robotics/microduck_rl)
- CPU로 3D 로봇을 걷게 하는 [walkbook](https://github.com/nothingcanstopp/walkbook)(MIT, 2026-12-22)은 M4 Pro 맥에서 약 10분이다. 파이썬 묶음이 필요하고 Windows 언급이 없다.
- AWS DeepRacer(상벌로 자동차 가르치기)는 2025-12-15에 AWS 화면에서 사라졌다. — [AWS](https://aws.amazon.com/deepracer/faqs/)

### Inferences

- [짐작] 한 번 배우는 데 15초라, 1시간 안에 「말로 바라는 모습 쓰기 → Codex가 상벌 고치기 → 다시 배우게 하기」를 스무 번도 되풀이할 수 있다. 학생은 식을 몰라도 「뒤집혔네, 뒤집히면 벌을 줘」라고 말할 수 있다.
- [짐작] 「AI는 시킨 것이 아니라 상 준 것을 한다」가 1시간짜리 핵심 문장이 된다. 앞에서 배운 검사 · 승인과도 이어진다.

### Gaps

- Codex가 고친 상벌로 끝까지 돌려 본 것은 아니다. 위 표의 상벌은 직접 썼다.
- 움직이는 그림으로 보여 주는 화면은 아직 없다. 숫자로만 확인했다.

## 휴대폰을 센서로 쓰는 것이나 1만 원 안팎의 장치로 되는 것은?

### Takeaway

휴대폰 앱 phyphox가 가장 현실적이다. 무료이고, 휴대폰이 잰 값을 주소 하나로 읽을 수 있어 Codex가 곧장 받아 본다. 1만 원 안팎에 「움직이는」 장치는 찾지 못했다.

### Cited Findings

- phyphox는 안드로이드와 아이폰에서 무료다. — [phyphox](https://phyphox.org/). 1.3.0이 2026-12-03에 나왔고 GPL-3.0이다. — [저장소](https://github.com/phyphox/phyphox-android)
- 「원격 접속 허용」을 켜면 휴대폰이 작은 웹 서버가 된다. `/get`으로 값을 읽고 `/control?cmd=start`로 재기 시작한다. 아이폰은 포트 80, 안드로이드 예시는 8080이다. — [원격 문서](https://phyphox.org/docs/remote-interface/)
- 두 기기가 같은 네트워크에 있어야 한다. 학교나 회사 와이파이는 기기끼리의 통신을 막는 곳이 많아, 만든 쪽은 휴대폰 핫스팟에 노트북을 붙이라고 권한다. — [원격 안내](https://phyphox.org/remote-control/)
- 세탁기 탈수가 분당 1,200바퀴면 떨림이 20Hz로 나온다. 아이폰은 보통 50Hz까지, 안드로이드는 250Hz까지인 것이 많다. — [phyphox 회전수 재기](https://phyphox.org/expdb/a9bc91393d87df6ddaea56fbbc9d60b723b4e7cd/instructions/rotational-frequency)
- 핀란드 위배스퀼래 대학교의 실습 자료에 휴대폰으로 세탁기 탈수를 재는 과제가 있다. 분당 400바퀴 설정에서 약 396이 나왔다(검색 결과 요약으로만 봤다). — [학생용 자료](https://www.jyu.fi/sites/default/files/2023-06/DigitalSignalProcessing_Student_English.pdf)
- 말하는 소형 로봇 [XiaoZhi](https://github.com/78/xiaozhi-esp32)는 2026-12-27에도 갱신됐다. 부품 묶음은 가장 싼 것이 2만 5천 원대에 배송비 별도였다(검색 결과 요약으로만 봤다). — [Fruugo](https://www.fruugo.kr/ai-voice-chat-xiaozhi-esp32-s3-154-inch-lcd-kit-n16r8-development-board-diy/p-419080643-883394767)

### Inferences

- [짐작] 이 과정의 유압 설비가 떨림과 온도를 보던 것과 똑같은 일을 자기 집 선풍기나 세탁기로 해 보게 된다. 「공장 센서가 이거였구나」가 와닿기 쉽다. 다만 눈앞에서 AI가 무언가를 움직이지는 않는다.
- [짐작] 숙제나 보너스 활동으로 더 잘 맞는다. 강의실에는 떨리는 물건과 핫스팟이 필요하다.

### Gaps

- phyphox용 MCP 서버는 찾지 못했다. Codex가 주소를 읽는 짧은 코드를 쓰면 된다고 보지만 해 보지 않았다.
- 마이크로비트의 국내 가격과 1만 원 안팎 로봇 부품은 확인하지 못했다.

## 게임으로 로봇 제어를 배우는 사이트나 대회, 초보 반응이 좋았던 것은?

### Takeaway

반 대회로는 탱크 로봇끼리 싸우는 Robocode Tank Royale이 가장 활발하고, 한 AI 동아리가 컴퓨터실 대회용으로 만든 도구도 공개돼 있다. 초보 대학생의 반응을 잰 연구는 거의 없어, 「반응이 좋았다」는 근거는 약하다.

### Cited Findings

- Robocode Tank Royale 1.7.0이 2026-12-21에 나왔다. Java 11 이상이 필요하고, 설치 파일은 서명이 없지만 24.8MB짜리 JAR 파일로도 된다. — [판 목록](https://github.com/robocode-dev/tank-royale/releases). 탱크 두뇌는 [Python](https://pypi.org/project/robocode-tank-royale/)이나 [JavaScript](https://www.npmjs.com/package/@robocode.dev/tank-royale-bot-api)로 쓴다. Apache-2.0.
- OIT AI 동아리가 컴퓨터실 대회용 도구를 공개했다. 팀마다 짧은 파이썬 탱크를 만들어 Windows PC에서 시험하고 웹에 올리면 큰 화면에서 겨룬다. MIT(2026-11-04). — [robocode-tourney](https://github.com/FrostedAuto/robocode-tourney)
- LLM끼리 탱크 전술을 써서 겨루게 한 [AgenticRoboCode](https://github.com/tutkowskim/AgenticRoboCode)(2026-12-24)도 있다. Windows에서는 시험하지 않았다고 적었다.
- [Microduck Arena](https://huggingface.co/spaces/pollen-robotics/microduck-arena)는 로봇 없이 참가하는 무료 온라인 경주다. 2m 달리기, 언덕 오르기, 줄다리기가 있다. — [제품 소개](https://pollen-robotics.com/microduck/). 참가하려면 오리를 직접 학습시켜야 한다.
- [GearsBot](https://gears.aposteriori.com.sg/)은 브라우저에서 레고 로봇을 블록이나 파이썬으로 움직인다. GPLv3(2026-12-22). — [저장소](https://github.com/QuirkyCort/gears)
- VEXcode VR은 계정 없이 쓰지만 무료판은 블록만 되고 파이썬은 유료라고 나온다(페이지가 막혀 검색 결과 요약으로만 봤다). — [VEX](https://www.vexrobotics.com/vexcode/vr)
- 엘리베이터를 코드로 움직이는 [Elevator Saga](https://play.elevatorsaga.com/)는 지금도 열리지만 만든 사람이 「더 관리하지 않는다」고 적었다(2022-11-21). — [저장소](https://github.com/magwo/elevatorsaga)
- 뼈와 근육으로 생물을 만들어 달리기를 가르치는 [Evolution](https://keiwan.itch.io/evolution)은 웹에서 무료다. 코드는 개인 · 교육용으로만 쓸 수 있다(2025-10-03). — [저장소](https://github.com/keiwando/evolution)
- 상벌을 배우는 브라우저 게임 RewardGarden을 중학생 92명에게 시험한 연구는 여러 번에 나눠 하는 것과 단계별 도움이 중요하다고 했다(2026-07). — [논문 소개](https://par.nsf.gov/biblio/10679499-play-explore-reward-introducing-reinforcement-learning-concepts-through-game-based-learning-middle-school)
- 관심은 뜨겁다. Microduck은 399달러인데 출시 며칠 만에 1만 대 넘게 팔렸다. — [CNBC(2026-09-01)](https://www.cnbc.com/2026/09/01/hugging-faces-new-duck-robot-is-selling-fast-a-chinese-chip-powers-it.html)

### Inferences

- [짐작] 후보 2의 끝을 「우리 반 생물 달리기 대회(5초에 몇 m)」로 두면, 따로 설치하는 것 없이 대회의 재미를 얻는다.

### Gaps

- 비전공 대학생이 이런 실습을 하고 남긴 후기나 만족도 자료는 한국어로도 영어로도 찾지 못했다.

## 후보마다: 무엇이고, 처음 10분에 무엇을 보고, 무엇이 남고, 어디서 막히나?

### Takeaway

후보 11개 가운데 1과 2를 권한다. 3은 가장 귀엽고 설치도 없지만 오리 모양 파일이 비상업 전용이라, 강의 영상이나 나눠 주는 파일에 넣기 전에 확인이 필요하다. 5는 「빨간 블록」 꼴에 가장 가깝지만 Windows에서 먼저 시험해야 한다.

### Cited Findings

**한눈에 보기**

| 순서 | 후보 | 말로 조종 / 스스로 배움 | 학생이 깔 것 | 그래픽카드 없는 Windows | 확인한 정도 |
|---|---|---|---|---|---|
| 1 | 로봇 개 심부름 | 말로 조종 | npm 묶음 하나 | 됨 | 직접(화면 빼고) |
| 2 | 상벌로 걷기 가르치기 | 스스로 배움 | npm 묶음 하나 | 됨, 한 번에 15초 | 직접(화면 빼고) |
| 3 | 오리 로봇 부리기 | 말로 조종 | npm 묶음 하나 | 됨 | 직접 |
| 4 | 오리에게 재주 가르치기 | 스스로 배움 | 없음(브라우저) | 됨, 96초 | 직접(균형만) |
| 5 | 책상 로봇팔 정리 | 말로 조종 | npm 묶음 하나 | 될 것으로 보임 | 문서 + 코드 일부 |
| 6 | 드론 배달 | 말로 조종 | npm 묶음 하나 | 됨 | 직접(화면 빼고) |
| 7 | 로블록스에 로봇 만들기 | 말로 만들기 | 스튜디오, 계정 | 될 것으로 보임 | 문서 |
| 8 | 탱크 로봇 대회 | AI가 두뇌를 씀 | Java, JAR | 될 것으로 보임 | 문서 |
| 9 | 휴대폰 떨림 탐정 | 센서 읽기 | 휴대폰 앱 | 상관없음 | 문서 |
| 10 | 주차를 배우는 자동차 | 스스로 배움 | 없음(브라우저) | 되지만 느림 | 직접 |
| 11 | 가상 회로 만들기 | 말로 만들기 | 확장, 계정, 컴파일러 | 될 것으로 보임 | 문서 |

근거 링크는 위 다섯 물음에 있고, 아래에는 새로 나오는 것만 붙인다.

#### 후보 1. 로봇 개에게 말로 심부름 시키기

- **한 문장:** 화면 속 로봇 개에게 「빨간 깃발까지 갔다가 돌아와」라고 쓰면, AI가 지금 자리를 확인하고 걷기 명령을 몇 번 내려 정말 다녀온다.
- **처음 10분:** 화면에 선 로봇 개를 자판으로 걸려 본다. [공개 데모](https://ttktjmt.github.io/mjswan/)에서 「0번 배운 두뇌」와 「2000번 배운 두뇌」를 바꿔 끼워 본다.
- **1시간 뒤:** 내 PC에서 도는 로봇 개, Codex에 붙인 조종 도구, 심부름 요령을 적은 스킬 파일 하나.
- **설치 · 비용:** `npm install` 한 번(이 PC에서 6초, 약 166MB이고 필요한 파일만 추리면 줄일 수 있다). 0원(Codex 사용량만).
- **Windows 근거:** 보안 기능이 켜진 이 PC에서 앞 · 뒤 · 옆 · 돌기 명령대로 움직였다.
- **라이선스:** 물리 엔진과 걷기 두뇌는 Apache-2.0, 로봇 개 모델은 [BSD-3](https://github.com/google-deepmind/mujoco_menagerie/blob/main/unitree_go1/LICENSE). 저작권 표시만 남기면 나눠 줘도 된다.
- **막히기 쉬운 곳:** 3D 화면을 우리가 만들어야 한다. AI가 한 번에 너무 오래 걷게 하면 벽을 지나친다. 짧게 걷고 다시 보게 시켜야 한다.
- **채팅만으로 안 되는 까닭:** 채팅은 말만 한다. 로봇을 움직이고, 어디까지 갔는지 다시 읽고, 틀리면 고치는 일은 도구가 있어야 한다.

#### 후보 2. 상 주고 벌 주며 걷기 가르치기

- **한 문장:** 걸을 줄 모르는 생물에게 점수를 주면 15초 만에 움직이는 법을 스스로 찾는데, 점수를 엉성하게 주면 뒤집혀서 기어간다.
- **처음 10분:** 단추를 누르고 15초 뒤, 벌렁 뒤집힌 채 기어가는 생물을 본다.
- **1시간 뒤:** 내가 가르친 걸음걸이와 그 상벌 식. 「뒤집혀 기기 → 서서 걷기」 앞뒤 비교.
- **설치 · 비용:** `npm install` 한 번. 0원.
- **Windows 근거:** 이 PC에서 14~15초에 4,800번 시도.
- **라이선스:** 직접 짠 코드와 MuJoCo(Apache-2.0)라 걸림돌이 없다.
- **막히기 쉬운 곳:** 움직이는 화면을 만들어야 한다. 출발점에 따라 결과가 조금씩 달라 「내 것은 왜 달라요?」가 나온다(같은 상벌로 5.5m와 4.1m).
- **채팅만으로 안 되는 까닭:** 상벌이 좋은지는 수천 번 돌려 봐야 안다. 채팅은 식을 써 주지만 돌려 보고 뒤집힌 것을 알아채지 못한다.

#### 후보 3. 오리 로봇 Microduck 부리기

- **한 문장:** 실제로 팔리는 25cm 오리 로봇의 가상판에게 「공까지 걸어가서 차」라고 시킨다.
- **처음 10분:** 주소만 열면 오리가 나오고, 자판으로 걷고 앉고 찬다. 같은 때 접속한 사람의 오리도 최대 셋까지 비쳐 보인다. — [설명](https://huggingface.co/spaces/pollen-robotics/microduck-simulator)
- **1시간 뒤:** Codex가 오리를 움직이는 도구와 「몇 번 만에 찼나」 기록.
- **설치 · 비용:** 구경은 설치 없음. 조종은 작은 연결 프로그램 하나. 0원.
- **Windows 근거:** 이 PC에서 명령줄만으로 걷고 돌고, 23번 만에 공을 1.5m 보냈다.
- **라이선스:** 앱 코드는 Apache-2.0이지만 오리의 3D 모양 파일은 [CC BY-NC-SA 4.0(비상업)](https://github.com/pollen-robotics/microduck_rl/blob/develop/LICENSE-MODELS.md)이다. 다른 강좌도 이 모델로 만든 움직이는 그림을 나누면 같은 조건이 붙는다고 안내한다. — [LearnRLWithMicroDuck](https://github.com/JianZhongDev/LearnRLWithMicroDuck)
- **막히기 쉬운 곳:** 회사 서버에 기대므로 페이지가 바뀌면 깨진다. 조종 창구는 원래 자동 시험용이다. 발 앞에 공을 정확히 놓지 않으면 헛발질한다.
- **채팅만으로 안 되는 까닭:** 후보 1과 같다.

#### 후보 4. 오리에게 새 재주 가르치기

- **한 문장:** 오리가 넘어지고 버티기를 되풀이하며 균형 잡는 법을 배우는 과정을 그래프와 함께 본다.
- **처음 10분:** 한국어 화면에서 「학습 시작」을 누르고 그래프가 오르는 것을 본다.
- **1시간 뒤:** 내가 학습시킨 균형 두뇌(파일로 저장됨)와 배우기 전후 비교.
- **설치 · 비용:** 없음, 0원.
- **Windows 근거:** 이 PC에서 96초.
- **라이선스:** 코드 Apache-2.0, 오리 모양은 비상업 전용.
- **막히기 쉬운 곳:** 브라우저만으로 걷기까지는 못 배운다. 「균형」은 「걷기」보다 덜 신난다. AI 에이전트가 낄 자리는 우리가 만들어야 한다.
- **채팅만으로 안 되는 까닭:** 후보 2와 같다.

#### 후보 5. 책상 로봇팔에게 정리 시키기

- **한 문장:** 「빨간 블록은 빨간 쟁반에, 파란 블록은 파란 쟁반에」라고 쓰면 작은 로봇팔이 집어서 옮긴다.
- **처음 10분:** 브라우저에 로봇팔과 블록이 뜨고 첫 명령에 팔이 움직인다.
- **1시간 뒤:** 색깔 분류나 탑 쌓기에 성공한 기록. 과제마다 성공 · 실패가 자동으로 나온다.
- **설치 · 비용:** [benchtop-mcp](https://github.com/4kwang17/benchtop-mcp)를 `npx`로 받는다(약 70MB). 0원.
- **Windows 근거:** 없음. 다만 이 PC에서 확인한 것과 같은 물리 엔진(Node용 MuJoCo)을 쓴다.
- **라이선스:** 코드 MIT, 팔 모델 Apache-2.0.
- **막히기 쉬운 곳:** 새 개인 저장소라 먼저 시험해야 한다. 만든 사람은 첫 실행이 23~51초 걸렸다고 적었는데 Codex의 기본 시작 제한은 10초다([Codex 설정 예](https://github.com/joeynyc/microduck-mcp/blob/main/docs/clients.md)). 미리 깔고 제한을 늘려야 한다.
- **채팅만으로 안 되는 까닭:** 블록이 정말 쟁반에 들어갔는지 확인하고, 떨어뜨리면 다시 집어야 한다.

#### 후보 6. 드론 배달

- **한 문장:** 「2층 창문 높이로 떠서 노란 지붕에 내려 줘」라고 쓰면 가상 드론이 날아간다.
- **처음 10분:** 드론이 떠올라 한 바퀴 돌고 내려앉는다.
- **1시간 뒤:** 배달 경로를 도는 드론과, 날기 전에 AI가 보여 주는 비행 계획.
- **설치 · 비용:** npm 묶음 하나, 0원.
- **Windows 근거:** 이 PC에서 이륙 · 이동 · 착륙이 정확히 맞았다.
- **라이선스:** 드론 모델 MIT, 물리 엔진 Apache-2.0.
- **막히기 쉬운 곳:** 화면과 도시 배경을 만들어야 한다. 너무 잘 날아서 후보 1보다 「다시 보고 고치기」의 재미가 적다.
- **채팅만으로 안 되는 까닭:** 후보 1과 같다.

#### 후보 7. 로블록스 안에 움직이는 로봇 만들기

- **한 문장:** 「바퀴 넷 달린 로봇을 만들어 장애물을 넘게 해 줘」라고 쓰면 AI가 로블록스 안에 로봇을 만들고 직접 돌려 본다.
- **처음 10분:** 빈 땅에 AI가 만든 물건이 나타난다.
- **1시간 뒤:** 작은 게임 속에서 움직이는 내 로봇.
- **설치 · 비용:** 로블록스 스튜디오(무료)와 계정. 최소 Windows 10, 메모리 3GB. — [설치 안내](https://create.roblox.com/docs/studio/setup)
- **Windows 근거:** 공식 문서에 Windows 실행 경로와 Codex CLI 연결이 있다.
- **라이선스:** 로블록스 이용 약관을 따른다(읽지 않음).
- **막히기 쉬운 곳:** 계정 만들기와 로그인에 시간이 든다. 연결된 AI는 내가 열 수 있는 모든 게임을 고칠 수 있다고 문서가 경고한다. 「게임 만들기」로 흘러 피지컬 AI와의 이어짐이 흐려질 수 있다.
- **채팅만으로 안 되는 까닭:** AI가 게임 안에 물건을 놓고, 돌려 보고, 화면과 오류를 읽어 고친다.

#### 후보 8. 탱크 로봇 대회

- **한 문장:** Codex에게 탱크 로봇의 두뇌를 쓰게 하고 반 친구들의 탱크와 겨룬다.
- **처음 10분:** 기본 탱크끼리 싸우는 화면을 본다.
- **1시간 뒤:** 내 탱크의 두뇌 파일과 대회 순위.
- **설치 · 비용:** Java 11 이상과 24.8MB JAR 파일. 0원.
- **Windows 근거:** 공식 Windows 설치 파일이 있고, 동아리 대회 도구도 Windows PC를 쓴다고 적었다.
- **라이선스:** Apache-2.0.
- **막히기 쉬운 곳:** Java를 새로 깔아야 한다. 서명 없는 설치 파일은 스마트 앱 컨트롤에 막힐 수 있어 JAR 쪽이 낫다. 위에서 내려다본 2D 탱크라 「로봇」 느낌이 약하다.
- **채팅만으로 안 되는 까닭:** 싸움을 돌리고 진 까닭을 기록에서 읽어 고치는 되풀이가 필요하다.

#### 후보 9. 휴대폰 떨림 탐정

- **한 문장:** 휴대폰을 선풍기나 세탁기에 대면 AI가 떨림만 보고 「지금 강풍」 「탈수 중」을 맞힌다.
- **처음 10분:** 휴대폰을 흔들면 노트북 화면의 선이 따라 움직인다.
- **1시간 뒤:** 내 물건의 「정상 떨림」 기록과 이상을 알리는 작은 프로그램.
- **설치 · 비용:** 앱 하나, 0원.
- **Windows 근거:** 웹 주소로 읽으므로 운영체제를 타지 않는다.
- **라이선스:** 앱은 GPL-3.0. 쓰기만 하면 걸릴 것이 없다.
- **막히기 쉬운 곳:** 학교 와이파이에서 휴대폰과 노트북이 서로 안 보인다. 아이폰은 분당 3,000바퀴가 넘는 떨림을 못 잰다. 떨리는 물건이 있어야 한다.
- **채팅만으로 안 되는 까닭:** 휴대폰이 지금 재는 값을 계속 받아 와야 한다.

#### 후보 10. 주차를 배우는 자동차

- **한 문장:** 자동차 백 대가 마구 부딪치다가 세대가 지날수록 주차 칸에 가까워진다.
- **처음 10분:** 엉뚱한 곳으로 달려가는 노란 차들을 본다. 「자동 주차」 탭에서는 이미 배운 차를 본다.
- **1시간 뒤:** 직접 고친 점수 규칙(예: 부딪치면 벌). 원래 규칙에는 충돌 벌이 없다. — [만든 사람 글](https://trekhleb.dev/blog/2021/self-parking-car-evolution)
- **설치 · 비용:** 구경은 없음, 고치려면 코드 받기. 0원.
- **Windows 근거:** 이 PC에서 바로 돌았다.
- **라이선스:** MIT.
- **막히기 쉬운 곳:** 처음부터 배우면 몇 시간이 걸린다. 창을 숨기면 멈춘다. 1시간 실습보다 도입 구경거리로 맞다.
- **채팅만으로 안 되는 까닭:** 후보 2와 같다.

#### 후보 11. 가상 회로로 신호등과 로봇 팔꿈치 만들기

- **한 문장:** 실제 부품 없이 화면 속 작은 컴퓨터(ESP32)에 모터와 불빛을 달고 AI에게 움직이게 한다.
- **처음 10분:** 불이 깜박이고 작은 모터가 돈다.
- **1시간 뒤:** 진짜 부품을 사면 그대로 옮길 수 있는 회로와 코드.
- **설치 · 비용:** VS Code 확장과 무료 계정. AI가 쓰는 길은 최근 30일에 50분까지다.
- **Windows 근거:** 확장이 VS Code에서 돈다. 이 PC에서 돌려 보지는 않았다.
- **라이선스:** 명령줄 도구는 MIT. — [wokwi-cli](https://github.com/wokwi/wokwi-cli)
- **막히기 쉬운 곳:** 계정, 토큰, 컴파일까지 초보에게 단계가 많다. MCP는 아직 「실험적」이다.
- **채팅만으로 안 되는 까닭:** 코드를 회로에서 돌리고 결과를 읽어 고쳐야 한다.

**살펴보고 뺀 것**

- Reachy Mini 가상판: Codex용 [안내](https://huggingface.co/docs/reachy_mini/v1.16.0/vibe-code-with-your-agent)까지 있는 좋은 로봇이다. 하지만 파이썬 3.10~3.12와 파이썬 MuJoCo가 필요하다([설치 문서](https://huggingface.co/docs/reachy_mini/SDK/installation)). [직접] Python 3.14에서는 미리 만든 파일만으로 설치되지 않았다.
- BamBot(조종 화면 고장), LLM Trajectory(두뇌 끊김, 라이선스 없음), AWS DeepRacer(끝남), Isaac 계열(NVIDIA 필요), ROS 계열(설치 무거움), PyBullet(Windows용 파일 없음).

### Inferences

**1시간 짜임 예 — 모두 [짐작]**

- 후보 1: 10분 구경과 자판 조종 → 15분 Codex에 도구 붙이기 → 15분 심부름 세 가지 시키기 → 15분 스킬로 요령 적고 부른 횟수 견주기 → 5분 정리.
- 후보 2: 10분 뒤집힌 생물 보기 → 15분 「뒤집히면 벌」 넣어 걷게 하기 → 20분 나만의 걸음(껑충, 뒤로, 살금살금) → 10분 반 달리기 대회 → 5분 정리.
- 두 실습은 한 이야기로 이어진다. 앞에서는 「이미 배운 두뇌에게 말로 시키고」, 뒤에서는 「그 두뇌가 어떻게 배웠는지」를 본다.

**만드는 품 — [짐작]**

- 1과 2는 물리와 두뇌가 이미 되므로 남은 일은 3D 화면, MCP 도구, 학생 묶음이다. 화면은 three.js로 새로 만들거나 mjswan(Apache-2.0)을 뜯어 쓸 수 있다.
- 시험에 쓴 조각 가운데 로봇 개와 상벌로 걷기는 이 폴더의 `robot/`에 다듬어 두었다(`dog.mjs` · `learn_show.mjs`). 드론은 화면 없이 나는 것만 본 시험이라 `robot/drone.mjs`에 그대로 두었고, 오리 조각은 쓰지 않기로 해 남기지 않았다.

### Gaps

- 어느 후보도 초보 학생에게 1시간 안에 시켜 본 적이 없다. 시간은 모두 짐작이다.
- 유료 강의에서 비상업 라이선스 파일을 화면에 띄우거나 녹화해도 되는지는 법률 판단이라 결론 내지 않았다. 후보 1 · 2 · 5 · 6에는 비상업 조건이 붙은 파일이 없다.
