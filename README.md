# hyd-iot-edu

HYD 제조 AI 교육과정(경남대학교 피지컬AI 사관학교)의 실습 시스템이다. 유압 설비의 값이 올라와 저장되고, 이상이 감지되면 에이전트가 근거를 모아 조치를 추천하고, 사람이 승인하면 시스템이 실행한다. 이 시스템으로 온톨로지, 에이전트, 업무 흐름을 가르친다.

이 저장소는 학생이 받아서 자기 PC에서 실행하는 판이다. 아래 「실행 환경」 → 설치 → 「시스템 시작과 종료」 순서로 따라 한다.

## 프로젝트 구성

설비 데이터 수집·저장, 이상 감지, AI 판단 지원, 업무 처리를 하나의 로컬 환경에서 실행한다. Docker Compose로 서비스를 구성하고 포털에서 각 화면에 접근한다.

| 구성 | 역할 |
|---|---|
| `ot-broker` / Redpanda | 설비 데이터와 사건 전달(`ot-broker`는 설비망 안의 MQTT 브로커 — DMZ · 사무망의 서비스도 이 PC도 닿지 못한다) |
| `ot-bridge` · `dmz-broker` | 설비망과 사무망 사이의 연결을 설비망 쪽에서 먼저 여는 자리. 공장 브로커 · 공장 쪽 브리지 · DMZ 브로커(`ot-broker` · `ot-bridge` · `dmz-broker`)는 모두 mosquitto로 돈다. 공장 쪽 브리지(`ot-bridge`)가 DMZ 브로커(`dmz-broker`)에 접속해 값을 내보내고, 검증을 통과한 명령을 가져간다. 세 브로커는 이 PC에 입구를 열지 않는다 |
| `connect-ingest` · `cmd-gateway` · `connect-sink` | DMZ 브로커에 올라온 값을 사무망으로 복제, 승인된 설비 명령만 검증해 DMZ 브로커에 놓는 통로, 시계열 적재 |
| TimescaleDB / Supabase | 시계열 측정값과 업무 데이터 저장(Supabase는 업무 DB — 시작 파일이 따로 켠다) |
| Neo4j | 설비·부품·업무 대상의 관계 저장 |
| FUXA / Grafana | 설비 화면과 데이터 시각화 |
| Nginx (`portal`) | 포털 제공과 서비스 요청 연결 |
| `plant-sim`, `detector`, `agent`, `process` | 설비 모사, 이상 감지, 판단 지원, 업무 처리 |
| `enterprise-sim` · `effects-mcp` | 업무 시스템(ERP · MES · CMMS 등) 모사, 승인 뒤 메일 · 일정 같은 쓰기 |
| `agent-worker` | AI 단계(판단 · 제안, 에이전트에게 질문)를 실행하는 AI 워커 |
| `enterprise-mcp`(+ `-maint` · `-purchase`), `dmn-mcp` | 에이전트가 쓰는 업무 데이터 조회와 의사결정 규칙 도구(4개) |

실행 대상은 `compose.yaml` 하나가 정한다(선택 도구 Prometheus · Redpanda Console만 따로 켠다). Docker 이미지는 실행에 필요한 파일 묶음이고, 컨테이너는 이미지를 기반으로 생성한 실행 환경이다. 데이터가 저장되는 볼륨은 프로그램 재설치와 별도로 보존해야 한다.

## 실행 환경

Windows에서는 Git Bash와 Docker Desktop의 WSL 2 기반 Linux 컨테이너를 사용한다. macOS에는 WSL과 Git Bash가 필요하지 않다. Docker의 운영체제·가상화 요구 조건은 공식 설치 문서를 따른다.

| 프로그램 | 프로젝트 준비 기준 | 공식 다운로드·문서 | 설치 확인 |
|---|---|---|---|
| Python | 3.14.7 이상(Windows 설치 파일은 없거나 낮으면 3.14.7을 설치한다. Mac은 3.13 이상이면 그대로 쓴다) | [Windows x64 EXE](https://www.python.org/ftp/python/3.14.7/python-3.14.7-amd64.exe) · [macOS Universal2 PKG](https://www.python.org/ftp/python/3.14.7/python-3.14.7-macos11.pkg) · [릴리스 정보](https://www.python.org/downloads/release/python-3147/) | `python --version` / macOS `python3 --version` |
| Node.js | 24.22.1 이상(Windows 설치 파일은 없거나 낮으면 24.22.1을 설치한다) | [Windows x64 MSI](https://nodejs.org/dist/v24.22.1/node-v24.22.1-x64.msi) · [macOS PKG](https://nodejs.org/dist/v24.22.1/node-v24.22.1.pkg) · [다른 CPU·버전](https://nodejs.org/en/download) | `node --version`, `npm --version` |
| Git | 2.54.0 이상 | [Windows](https://git-scm.com/install/windows) · [macOS](https://git-scm.com/install/mac) | `git --version` |
| VS Code | 1.132.0(2026년 8월 판) 이상. 프로젝트 편집용 | [Windows](https://code.visualstudio.com/download) · [macOS Universal ZIP](https://update.code.visualstudio.com/latest/darwin-universal/stable) · [Mac 설치](https://code.visualstudio.com/docs/setup/mac) | 정보(About) 또는 `code --version` |
| WSL | 2.7.12.0 이상, WSL 2 실행 환경(Windows) | [설치](https://learn.microsoft.com/ko-kr/windows/wsl/install) · [명령](https://learn.microsoft.com/ko-kr/windows/wsl/basic-commands) | `wsl --version`, `wsl --status` |
| Docker Desktop | 4.87.0 이상 | [Windows](https://docs.docker.com/desktop/setup/install/windows-install/) · [macOS](https://docs.docker.com/desktop/setup/install/mac-install/) | 앱 About, `docker info`, `docker compose version` |

메모리: 시스템 전체가 켜진 채 Docker가 쓰는 메모리는 약 3.4 GB다(2026-11-23 이 저장소의 서비스와 업무 DB를 모두 켜고 잰 값). Docker Desktop에 4 GB 이상이 잡혀 있어야 하고, Windows의 WSL 2는 기본으로 PC 메모리의 절반까지 쓰므로 PC 메모리는 8 GB 이상이 필요하다. Docker에 잡힌 메모리는 `docker info`의 `Total Memory`로 본다.

여섯 프로그램 모두 기준 이상이면 그대로 쓰고, 없거나 낮으면 설치·업데이트 후 재확인한다. Windows 설치 파일은 Python·Node.js를 그때의 최신 판이 아니라 표의 판(3.14.7·24.22.1)으로 설치한다. 표시한 버전은 프로젝트 준비 기준이며 제품 자체의 최소 시스템 요구 사항과는 다르다. 기준 이상 모든 판의 호환성을 보장하는 목록은 아니다. 설치 파일(`설치.bat` · `설치.command`)과 시작 파일이 쓰는 기준 판은 `scripts/versions.txt` 한 곳에 있다.

**XG5000 4.73**은 winget에 없어 `설치.bat`이 건드리지 않으므로 직접 설치한다: [한국어판 약 394 MB](https://sftpssqblobcdn.blob.core.windows.net/prod/largefile/document/16849776042931/XG5000_V4.73_20230522_Kr.exe) · [영어판](https://sftpssqblobcdn.blob.core.windows.net/prod/largefile/document/16849776042930/XG5000_V4.73_20230522_En.exe). LS ELECTRIC 자료 페이지(<https://ssq.ls-electric.com/kr/ko/product/document/2201>)의 판 목록에서 4.73을 고른 파일이다.

### 공식 설치 파일로 준비

표의 Python 설치 파일은 **3.14.7**, Node.js 설치 파일은 **24.22.1**이다. Windows 링크는 x64용이며 ARM64 PC는 공식 배포 페이지에서 CPU에 맞는 파일을 선택한다. macOS는 Node.js PKG와 Python Universal2 PKG를 사용하며, VS Code Universal ZIP은 압축을 풀어 앱을 응용 프로그램 폴더로 옮긴다. VS Code 링크는 최신 안정판으로 연결되므로 기준 버전을 확인한다. 각 제품의 macOS 지원 조건은 공식 문서를 따른다.

위 공식 링크에서 운영체제와 CPU에 맞는 안정판 설치 파일을 받는다. Windows에서 확인할 항목은 다음과 같다.

- **Python:** 3.14.x 전통 설치기를 사용한다면 `Add python.exe to PATH`를 확인한다. [공식 설치 설명](https://docs.python.org/3.14/using/windows.html#the-full-installer-deprecated). Python Install Manager는 설치 방식과 화면이 다르다.
- **Node.js:** npm과 PATH가 포함된 기본 구성으로 설치한다.
- **Git:** 명령 프롬프트와 다른 프로그램에서 사용할 수 있는 권장 PATH 옵션을 유지한다. Git Bash도 함께 설치한다.
- **VS Code:** 개인 계정은 User Installer 사용 가능. PATH 추가를 유지한다.
- **WSL:** 아래 WSL 준비 절차에 따라 `wsl --version`으로 먼저 확인한다. 별도 Ubuntu는 설치하지 않는다.
- **Docker Desktop:** WSL 2 옵션이 이미 선택돼 있으면 유지한다. 옵션 화면이 없으면 설치 후 설정에서 확인한다. Linux 컨테이너 엔진이 준비돼야 한다.

설치 후 새 터미널에서 위 확인 명령을 실행한다. 명령을 찾지 못하면 설치 위치와 PATH를 확인한다. `docker --version`의 CLI 버전과 Docker Desktop 앱의 버전은 다르며, 앱 설치 완료와 엔진 실행 상태도 별도로 확인한다.

### WSL 준비 — Ubuntu 없이 Docker 실행 기반 설치

이 프로젝트는 Windows의 Git Bash에서 실행 명령을 사용한다. WSL 2는 Docker Desktop의 Linux 컨테이너 실행 기반으로 필요하지만, 사용자가 작업할 별도의 Ubuntu 배포판은 필요하지 않다. Docker Desktop은 자체 `docker-desktop` 환경을 관리한다. [Docker 공식 설명](https://docs.docker.com/desktop/features/wsl/#enable-docker-in-a-wsl-2-distribution)

PowerShell에서 먼저 확인한다.

```powershell
wsl --version
```

버전이 출력되면 WSL이 설치된 상태다. 일부 Windows 환경에서는 WSL 미설치 시 이 명령을 호출했을 때 설치 안내가 나타나고, 안내에 따라 Ubuntu 없이 WSL을 설치할 수 있다. `--version` 자체의 명령 기능은 버전 조회이므로 모든 Windows에서 자동 설치된다고 가정하지 않는다. 설치 안내 없이 미설치 오류가 나오면 관리자 PowerShell에서 다음 명령으로 WSL만 설치한다.

```powershell
wsl --install --no-distribution --web-download
```

기존 WSL의 업데이트가 필요한 경우에는 다음을 실행한다.

```powershell
wsl --update --web-download
```

`--web-download`는 WSL을 Microsoft Store가 아니라 GitHub(Microsoft의 WSL 배포 저장소)에서 받게 한다. Store가 막혀 있거나 로그인이 안 된 PC에서 이 옵션 없이 실행하면 받기가 멈춘다(`설치.bat`도 같은 옵션으로 받는다).

요청된 재부팅을 마친 뒤 버전을 다시 확인한다. **`wsl --install`만 실행하면 기본 Ubuntu까지 설치되므로 이 프로젝트의 준비 명령으로 사용하지 않는다.** Ubuntu 계정·암호 설정도 필요하지 않다. [Microsoft 명령 안내](https://learn.microsoft.com/ko-kr/windows/wsl/basic-commands)

## 프로젝트 받기와 새 판 받기

실습 폴더는 **Git으로 한 번 받고, 새 판도 같은 폴더에서 받는다.** 실습 기록(처리 건 · 적재한 지식 · 업무 데이터)은 폴더 하나에 묶여 있어서, 새 판을 다른 폴더에 받으면 빈 시스템이 하나 더 생긴다(시작 파일이 「다른 폴더의 시스템이 있습니다」라고 알려 준다).

- **처음 받기**: 위 「실행 환경」의 Git을 설치한 뒤, 터미널에서 실습 폴더를 둘 곳(공용 PC · 개인 PC 모두 `C:\`처럼 OneDrive가 동기화하지 않는 곳 — 「문서」 · 「바탕 화면」은 OneDrive 백업 대상인 PC가 많아, 키가 든 `.env`가 클라우드로 올라가고 Docker가 읽는 파일이 자리표시 파일로 바뀔 수 있다)으로 이동해 아래 명령을 실행한다(`--depth 1`은 지난 기록 없이 수업에 쓰는 지금 판만 받는 옵션이다. 강사용 영상 자료까지 받지 않아 몇 초면 끝난다). 만들어진 `hyd-iot-edu` 폴더(공용 PC면 `C:\hyd-iot-edu` — `README.md`, `compose.yaml`, `scripts`, `setup`이 함께 있는 폴더)가 프로젝트 루트다.

  ```bash
  git clone --depth 1 https://github.com/uengine-oss/hyd-iot-edu.git
  ```

- **새 판 받기**: 강사가 새 판이 나왔다고 알리거나 점검 파일이 「새 판을 받으세요」라고 하면(시작 파일과 점검 파일은 이 PC의 판이 최신인지는 재지 않는다), HYD 포털을 끈 뒤(`끄기.bat` · Mac `끄기.command`) 프로젝트 루트에서 `git pull` 을 실행하고 시작 파일을 다시 실행한다. `git pull`이 `it/supabase/config.toml` 때문에 멈추면(2026년 10월 20~29일 판 시작이 그 파일에 이 PC 값을 써 넣었다) `git checkout -- it/supabase/config.toml` 뒤 다시 `git pull` 한다 — 그 파일의 이 PC 값은 시작 파일이 `.hyd-runtime`의 기록에서 다시 만든다.
- **clone · pull이 `schannel: server closed abruptly`로 끊길 때**: 학교망 보안 장비가 Windows 기본 암호화 연결을 끊는 경우다. `git config --global http.sslBackend openssl` 을 한 번 실행한 뒤 다시 받는다. 그래도 안 되면 휴대폰 핫스팟에서 받는다. 같은 망에서는 시작 파일의 받기 단계(업무 DB 준비 · 이미지 받기와 빌드)도 인증서 · SSL 오류로 멈출 수 있다 — 시작 창이 그 오류를 보이면 핫스팟으로 바꿔 시작 파일을 다시 실행한다.
- Git이 아직 없어 자동 설치 파일로 프로그램부터 준비하려면, [ZIP 다운로드](https://github.com/uengine-oss/hyd-iot-edu/archive/refs/heads/main.zip)로 받은 폴더에서 아래 「자동 설치 파일」만 실행하고, 설치가 끝나면 위처럼 `git clone`으로 실습 폴더를 받는다(ZIP 폴더는 설치용이라 지워도 된다).

VS Code의 **File → Open Folder**에서 이 프로젝트 폴더를 연다. 한국어 표시가 필요하면 [Microsoft 한국어 언어 팩](https://marketplace.visualstudio.com/items?itemName=MS-CEINTL.vscode-language-pack-ko)을 설치하고 [표시 언어](https://code.visualstudio.com/docs/configure/locales)를 변경할 수 있다. 실습의 AI 코딩 도구는 [OpenAI Codex 확장](https://learn.chatgpt.com/docs/codex/ide) 하나다 — VS Code에 설치하고 본인 ChatGPT 계정을 연결한다(구글 계정으로 무료 가입해도 된다). 사용 가능한 모델·사용량은 계정에 따라 다르다. 이 AI 코딩 도구는 실습 시스템의 강의 중계 키와 별개다.

### 자동 설치 파일

공식 설치 파일로 준비했으면 설치 파일을 다시 실행할 필요가 없다. 자동 설치 파일은 위 표와 같은 기준(`scripts/versions.txt`)으로 판단한다.

<details>
<summary>Windows: 설치.bat</summary>

1. 실습 폴더(또는 Git이 없을 때 위 ZIP을 **모두 압축 풀기**로 푼 폴더)에 `setup` 폴더(설치 · 시작 · 끄기 · 점검)와 `scripts` 폴더가 함께 있는지 확인한다. ZIP 안에서 바로 실행하거나 배치 파일만 따로 옮기지 않는다.
2. **`setup` 폴더의 `설치.bat`을 더블클릭**하고 관리자 승인 창의 내용을 확인한 뒤 승인한다(「아니요」를 누르면 아무것도 설치하지 않고 다시 실행하라고 알린다). 앞에서 소개한 Docker Desktop·VS Code·Node.js·Git·Python과 WSL 실행 기능을 준비한다. 개별 설치 옵션을 하나씩 설정하는 대신 배치가 설치를 진행한다.
3. 결과 표에서 설치·업데이트·유지 여부를 확인한다. 실패 항목은 비고를 확인한다. 끝에 「PC를 다시 시작하세요」가 나오면(WSL · Windows 기능을 켰거나 설치 프로그램이 요구할 때) 재부팅하고, 「로그아웃한 뒤 다시 로그인하세요」가 나오면(Docker 사용 권한 그룹에 계정을 넣었을 때) 재부팅 없이 다시 로그인한다.

Windows에서는 설치·업데이트가 필요한 항목에 `winget`을 사용한다. 실행 경로에서 찾지 못하면 Windows에 등록된 앱 설치 관리자(App Installer)의 위치를 자동 확인한다. 사용자 이름·드라이브·패키지 버전 경로를 직접 입력할 필요는 없다. 이미 기준을 만족하는 항목은 `winget` 없이도 유지 여부를 확인한다.

이 선택 경로에서는 기준을 만족하는 도구는 빠르게 건너뛰고, 처음 설치하는 PC는 다운로드 때문에 더 오래 걸린다. 배치는 학교 공용 PC용 Docker 사용 권한을 준비하고, 실습 폴더가 사용자 폴더(`C:\Users\…`) 밖(예: `C:\hyd-iot-edu`)에 있으면 로그인한 모든 계정이 그 폴더를 쓰게 한다. 사용자 폴더 안이면 개인 PC로 보고 그대로 둔다(결과 표에 「개인 폴더」 — 실패가 아니다).

**Windows 준비도 설치 파일에 포함:** Python·WSL과 필요한 Windows 기능까지 설치·확인한다. WSL 설치에는 별도 Ubuntu 배포판이 필요하지 않다. 재부팅 요청이 나오면 재부팅 후 바로 `시작.bat`을 실행한다(`설치.bat`은 결과 표에 「실패」가 있을 때만 다시 실행한다). BIOS 가상화, 관리자 승인, Docker 약관 동의는 화면 안내에 따라 처리한다. `winget`이 없으면 Microsoft Store의 앱 설치 관리자(App Installer)를 먼저 준비한다.

</details>

<details>
<summary>macOS: 설치.command</summary>

1. 실습 폴더(또는 Git이 없을 때 위 ZIP을 Finder에서 푼 폴더)에 `setup` 폴더(`설치.command` · `시작.command` · `점검.command` · `끄기.command`)와 `scripts` 폴더가 함께 있는지 확인한다.
2. **`setup` 폴더의 `설치.command`를 더블클릭**한다. [Homebrew](https://brew.sh/)가 없으면 공식 설치 스크립트로 먼저 준비한다. 터미널의 설치 내용·Enter·관리자 암호 요청을 확인한다. 암호 입력 중 글자가 보이지 않는 것은 정상이다. 전체 파일을 `sudo`로 실행하지 않는다.
3. Docker Desktop·VS Code·Node.js·Git·Python의 `[유지]`·`[완료]`·`[실패]` 결과를 확인한다. 기준 미달인 항목만 [Homebrew 설치·업데이트](https://docs.brew.sh/Manpage)를 수행한다. 의존 패키지도 함께 설치될 수 있다. Docker·VS Code는 업데이트 전에 작업을 저장하고 종료한다. `/Applications`와 `~/Applications`의 앱을 확인하며 두 곳에 중복된 앱은 자동 교체하지 않는다.
4. **Python도 설치 파일이 준비한다.** 3.13 이상이 있으면 유지하며(Windows 설치 파일은 3.14.7 미만이면 3.14.7을 옆에 설치한다) 기존 Python·Anaconda는 삭제하지 않는다. Mac에는 WSL·Git Bash가 필요 없다.
5. Docker Desktop을 열어 초기 설정과 약관 동의를 완료하고 **Engine running**을 확인한다. 현재 macOS가 [Docker Desktop 지원 조건](https://docs.docker.com/desktop/setup/install/mac-install/)과 Homebrew 지원 조건을 만족해야 한다.

ZIP 다운로드 후 실행 권한 오류가 나면 터미널에서 `cd ` 뒤에 압축을 푼 폴더를 끌어다 놓고 Enter를 누른 다음 아래를 한 번 실행한다. 이후 더블클릭할 수 있다.

```bash
chmod +x setup/설치.command setup/시작.command setup/점검.command setup/끄기.command
./setup/설치.command
```

보안 경고가 나오면 출처와 파일을 확인한 뒤 **시스템 설정 → 개인정보 보호 및 보안**에서 해당 파일의 실행 허용을 확인한다. 보안 기능 전체를 끄지 않는다. 더블클릭 대신 프로젝트 폴더에서 `bash setup/설치.command`, `bash setup/시작.command`, `bash setup/점검.command`, `bash setup/끄기.command`로 실행할 수도 있다.

**Mac 검증 범위:** 설치 정책과 쉘 구문은 자동 검사 대상이다. 실제 Intel·Apple Silicon Mac에서 설치, Docker 이미지 실행, 포털 접속까지의 검증은 아직 완료하지 않았다.

</details>

## 시스템 시작과 종료

Docker Desktop에서 **Engine running**을 확인하고 `setup` 폴더의 **Windows `시작.bat` / macOS `시작.command`**를 실행한다. 실행 창은 유지한다. 두 시작 파일은 `scripts/start_all.sh`를 실행한다. 보안 차단이 발생하면 실행을 중단하고 원인을 확인한다. 보안 기능 해제나 차단된 파일의 우회 실행을 전제로 하지 않는다.

| 단계 | 처리 내용 |
|---|---|
| 1. Docker 확인 | 엔진 응답과 Compose 확인(꺼져 있으면 켜고 기다린다. 약관에 아직 동의하지 않았으면 창을 띄우고 동의할 때까지 기다린다) |
| 2. `.env` · 이 PC 값 준비 | 키가 있으면 AI 단계를 실제 AI, 없으면 강사가 저장한 응답 재생으로 정하고, 이 폴더의 프로젝트 이름 · 포트를 정한다(다른 프로그램과 겹치면 옮긴다). 이 PC 값은 git이 추적하지 않는 파일(`.env` · `.hyd-runtime/` · `it/supabase/.env`)에만 쓴다 |
| 3. 업무 DB | 업무 DB(Supabase)를 켜고 새 판의 표 구조를 적용한 뒤, 시스템 서비스가 업무 DB를 부르는 Docker 망에 잇는다. 도중에 끊긴 시작이 남긴 것은 스스로 바로잡고 창에 알린다(표 아래). 실습 기록은 지우지 않는다 |
| 4. 시스템 기동 | `docker compose up -d --build --remove-orphans`(AI 워커 · 에이전트용 도구 서버 포함. 새 판에 없는 서비스의 옛 컨테이너는 지운다) 뒤 MQTT 브로커 셋을 다시 켜 지금 판의 설정을 읽게 한다 |
| 5. 서비스 확인 | 모든 서비스가 떴는지(멈춘 것 · 계속 다시 시작하는 것은 실패), 포털 응답(30초까지 다시 두드리고, 늦으면 1분까지 한 번 더 기다린다). 이 PC에서 포털 주소의 연결이 끊기면 포털 컨테이너 안에서도 두드려, 포털 · process 탓이면 볼 로그를, 컨테이너 안은 되는데 PC 쪽만 끊기면 그 포트를 쥔 다른 프로그램이나 Docker Desktop 다시 켜기를 말한다 |
| 6. 기본 제공 흐름 | 냉각 긴급 대응 · 정기 정비 · 예비품 구매 흐름 배포(있으면 건너뜀) |
| 7. 기본 지식 | 수업 문서 셋(HM-8 · PM-02 · PR-07)의 검토한 지식 넣기(있거나 포털에서 비운 문서는 건너뜀, AI 없음) |
| 8. AI 단계 확인 | 키 없음: 저장된 응답이 있는지 · 키 있음: 강의 중계에 닿고 수업 모델을 쓸 수 있는지 |

3단계에서 이런 안내가 나올 수 있다. 어느 경우든 이름 붙은 볼륨에 쌓인 실습 기록은 그대로 남는다.

| 창에 나오는 말 | 까닭과 처리 |
|---|---|
| 업무 DB 가 처음 준비(구조 · 기본 데이터)를 마치지 못한 채 남아 있습니다 | 처음 시작이 도중에 끊겨 기본 데이터(회사 · 사람)가 없는 업무 DB다. 실습 기록이 있을 수 없으므로 비우고 처음부터 다시 준비한다. 회사가 없는데 기록이 있으면 지우지 않고 멈춘다 |
| 업무 DB 의 컨테이너 일부가 없거나 꺼져 있어 업무 DB 를 다시 켭니다 | 업무 DB나 메일함 컨테이너가 빠졌다. 데이터를 둔 채 다시 켠다 |
| 업무 DB 가 새로 만들어졌거나 그 망이 바뀌어, 업무 DB 를 쓰는 이 서비스는 다시 만듭니다 | 앞 판이 만들었거나 옛 업무 DB에 붙어 있던 서비스 컨테이너(최대 9개)를 지우고 4단계에서 다시 만든다 |

초기 실행에는 이미지 다운로드와 빌드 시간이 필요하다. `Pulling`·`Downloading`은 다운로드, `Extracting`은 압축 해제, `CACHED`는 이전 빌드 결과 재사용을 뜻한다. 이미 준비된 이미지가 있으면 다음 실행은 빨라질 수 있다. 오류로 중단된 단계는 정상 대기로 간주하지 않는다.

완료 메시지에 출력된 **포털 주소**로 접속한다. 다른 프로그램과 포트가 겹치면 주소가 달라질 수 있으므로 이번 출력값을 사용한다. 8단계(AI 단계 확인)만 실패하면 포털 주소와 까닭을 함께 보여 준다 — 포털은 쓸 수 있고, AI 단계만 그 까닭을 고친 뒤 시작 파일을 다시 실행하면 된다.

프로젝트 루트에서 `docker compose ps`로 서비스 상태를, `docker compose logs portal`로 포털 로그를 확인할 수 있다. 종료는 Windows `끄기.bat`, macOS `끄기.command`를 사용한다. 이미지·볼륨 삭제는 일반 종료 절차가 아니다. 폴더를 옮겨도 시작 파일이 알아보고 실습 기록을 이어 쓴다.

## 실행 파일(setup 폴더)

`setup` 폴더의 실행 파일은 더블클릭으로 쓴다. Windows는 `.bat`, macOS는 `.command`다.

| 언제 | Windows | macOS | 하는 일 |
|---|---|---|---|
| 처음 한 번, 프로그램 기준이 바뀌었을 때 | `설치.bat`(관리자 승인) | `설치.command` | 위 「실행 환경」 표의 프로그램이 없거나 기준보다 낮으면 설치 · 업데이트하고 결과 표를 보여 준다. 재부팅 · 다시 로그인 안내가 나오면 그대로 한 뒤 시작 파일을 실행한다. 「실패」가 있을 때만 다시 실행한다 |
| PC 여러 대를 혼자 준비할 때 | `한번에.bat`(관리자 승인) | — | 설치 → 재시작 → 시작 → 포털 열기를 이어서 한다(아래 「PC 여러 대 준비하기」) |
| 수업을 시작할 때 | `시작.bat` | `시작.command` | 스택을 켜고 이 PC의 포털 주소를 보여 준다(위 「시스템 시작과 종료」) |
| 시작이 「완료」된 뒤 | `점검.bat` | `점검.command` | 서비스 응답 · 쿨러 사건 한 바퀴(경보 → AI 판단 → 승인 → 냉각 명령 → 효과 확인 → 정비 요청) · 강의 중계 연결을 확인한다. 「실패」가 없으면 된다. 키 없는 PC의 강의 중계 줄은 **「해당 없음」**이 정상이다. 점검은 쿨러 사건의 처리 건 1건을 실제로 열어 끝까지 처리하므로, 그 처리 건과 정비 요청 기록이 포털의 처리 건 목록 · 업무 시스템 기록에 남는다(지우지 않는다). 점검은 시작할 때와 끝날 때 가상 설비 3기를 처음 운전 상태로 되돌리므로, 결함 시뮬레이션으로 넣어 둔 결함과 바꿔 둔 운전 값은 지워진다 — 실습 도중이 아니라 시작 직후에 돌린다. 진행 중인 처리 건이 있으면 한 바퀴를 돌리지 않고 「해당 없음」으로 알린다 |
| 수업을 마칠 때 | `끄기.bat` | `끄기.command` | 스택을 끈다. 데이터는 지우지 않는다 |

**PC 여러 대 준비하기(Windows):** `한번에.bat`을 더블클릭하고 관리자 승인 창에서 「예」를 누르면 위 `설치.bat`과 `시작.bat`을 차례로 실행하고, 끝나면 브라우저에 포털을 연다. 재시작이 필요하면 60초 뒤 스스로 다시 시작하고, **같은 계정으로 로그인하면** 이어서 한다. 하나라도 설치하지 못하면 시작하지 않고 결과 표를 띄운 채 멈춘다.

- ZIP으로 푼 폴더나 USB에서 실행하면 실습 폴더를 `C:\hyd-iot-edu`에 최신 판으로 받아(이미 있으면 최신 판으로 맞춰) 거기서 켠다. 수업에서 쓰는 폴더는 이 `C:\hyd-iot-edu`이고, ZIP · USB의 폴더는 지워도 된다. 그 ZIP · USB의 프로젝트 루트에 키를 넣은 `.env`를 두면 함께 옮긴다.
- Docker Desktop [약관](https://www.docker.com/legal/docker-subscription-service-agreement)에 동의한 것으로 기록하므로, 약관을 확인한 사람이 쓴다. 그래도 약관 창이 뜨면 「Accept」를 누를 때까지 기다렸다가 이어 간다.

**터미널에서 직접 실행하기:** 더블클릭 파일은 아래 sh 스크립트를 부르는 껍데기다. 터미널(Windows는 Git Bash, macOS는 기본 터미널, VS Code 터미널도 됨)을 **프로젝트 루트**에서 열고 같은 명령을 직접 실행해도 결과가 같다.

| 하는 일 | 명령(프로젝트 루트에서) | 같은 더블클릭 파일 |
|---|---|---|
| 켜기 | `bash scripts/start_all.sh` | `시작.bat` · `시작.command` |
| 점검 | `bash scripts/check_all.sh` | `점검.bat` · `점검.command` |
| 끄기(데이터는 그대로) | `bash scripts/stop_all.sh` | `끄기.bat` · `끄기.command` |
| 설치(macOS) | `bash scripts/install_macos.sh` | `설치.command` |
| 새 판 받기 | 끄기 → `git pull` → 켜기 | — |
| 서비스 상태 · 로그 | `docker compose ps` · `docker compose logs <서비스>` | — |

Windows 설치는 관리자 승인이 필요한 PowerShell 스크립트(`scripts/install_windows.ps1`)라 `설치.bat` 더블클릭으로 한다.

**강의 중계 키(오프라인 수업):** 수업에서 키를 받았으면 **프로젝트 루트 `.env`의 `LLM_API_KEY=` 뒤에 키 한 줄만** 넣고 시작 파일을 실행한다(`.env`가 없으면 시작 파일이 `.env.example`을 복사해 만든다. 나머지 값은 시작 파일이 채운다). 키를 받지 않은 온라인 수업은 비워 둔다 — AI 단계는 강사가 저장한 응답을 재생한다. 키를 넣은 `.env`는 커밋 · 푸시하지 않는다(git이 무시한다).

## 폴더

| 폴더 | 내용 |
|---|---|
| `ot/` `dmz/` `it/` | 시스템의 코드. 망의 영역대로 나뉜다(현장, 완충 구역, 사무) |
| `common/` | 여러 서비스가 함께 쓰는 코드(공용 토픽 · 스키마 등). 서비스 이미지를 만들 때 함께 들어간다 |
| `setup/` | 더블클릭하는 설치 · 시작 · 끄기 · 점검 파일(Windows `.bat` · macOS `.command`) |
| `scripts/` | `setup/` 파일이 부르는 실행 스크립트 — 터미널에서 직접 실행해도 된다(위 「터미널에서 직접 실행하기」) |
| `it/portal/www/samples/` | 수업 문서 원문 — 포털 실습에서 올리는 파일. 매뉴얼 · 점검표 · 구매 기준(`HM-8` · `PM-02` · `PR-07`)은 시작할 때 강사가 이 원문으로 검토 · 서명해 둔 지식(`it/process/procsvc/course_extractions.json`, 4회차 다시 넣기와 같은 묶음)이 들어간다. 교대 점검 보충 매뉴얼(`HI-01`)과 옛 설비 관리 DB 덤프(`legacy-plant-db.sql` — 지식 › 문서 등록의 「업무 DB 표 정의」에 올리는 표 정의)는 시작할 때 넣지 않고 실습에서 직접 올린다 |

## 개인정보 안내

실습 에이전트(코딩 랩의 `python run.py`)는 `python run.py login google` · `python run.py login notion`으로 학생이 자기 계정에 로그인해 허용한 범위 안에서만 그 계정의 자료를 읽고 쓴다. 구글 동의 화면에 뜨는 앱 이름 「HYD 수업 실습」이 이 에이전트다.

- 로그인으로 받은 토큰은 학생 PC의 사용자 폴더(`~/.hyd-course/login/`)에만 둔다. Windows에서는 그 PC의 그 계정만 풀 수 있게 암호화하고, 그 밖의 OS에서는 본인만 읽을 수 있게 둔다. 토큰을 강사나 다른 서버로 보내지 않는다.
- 에이전트가 읽은 글은 답을 만들려고 `.env`에 적힌 AI 모델 주소로 보낸다. 수업 키를 쓰면 강의 중계(강사가 운영하는 중계 서버)를 거쳐 Anthropic의 모델로 가고, 중계는 키마다 쓴 비용만 센다 — 글 내용을 저장하는 설정은 켜지 않았다. 개인 키를 쓰면 그 키를 낸 서비스로 바로 간다.
- 허용을 끊으려면 `python run.py logout google`(노션은 `logout notion`)을 하거나, 구글 계정의 「타사 연결」에서 「HYD 수업 실습」을 지운다.

## 지키는 것

- 공개 저장소다. `.env`에 넣은 키는 출력 · 로그 · 커밋하지 않는다.
- 학생은 clone · pull만 한다. 받은 파일을 고쳐 올리지 않는다.
