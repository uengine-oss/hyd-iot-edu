# 여러 PC를 준비하는 사람이 쓰는 한 번에 끝내기: 설치 → (필요하면) 재시작 → 로그인하면 이어서 시작 → 포털 열기. setup\한번에.bat이 부른다.
#   로그인한 계정으로 돈다 — Docker 설정 · 재시작 뒤 이어가기가 그 계정 것이라서다. 설치(install_windows.ps1)만 관리자 창을 따로 띄운다.
#   설치 · 시작은 학생이 쓰는 것과 같은 파일이다. 하나라도 실패하면 다음으로 넘어가지 않는다.
# -Resume: 재시작 뒤 로그인할 때 Windows가 부른다(설치는 끝났으니 시작부터).
param([switch]$Resume)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. (Join-Path $PSScriptRoot 'setup_all_steps.ps1')

function Say($text, $color = 'Gray') { Write-Host $text -ForegroundColor $color }
function Stop-Here($text) { Say "`n[멈춤] $text" 'Red'; Read-Host '창을 닫으려면 Enter' | Out-Null; exit 1 }

function Start-Install($folder, $here) {
    # 관리자 창에서 설치하고 종료 코드를 돌려준다(0 끝 · 3010 재시작 필요 · 그 밖은 실패)
    $result = Join-Path $env:TEMP 'hyd_setup_result.txt'
    if (Test-Path -LiteralPath $result) { Remove-Item -LiteralPath $result }
    $arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\install_windows.ps1`" -Unattended -ResultFile `"$result`""
    if ($folder -ne $here) { $arguments += " -PracticeFolder `"$folder`"" }
    try { $process = Start-Process powershell.exe -Verb RunAs -ArgumentList $arguments -PassThru }
    catch { Stop-Here '관리자 승인을 받지 못해 아무것도 설치하지 않았습니다. 한번에.bat을 다시 실행하고 묻는 창에서 「예」를 누르세요.' }
    # -Wait는 설치가 남긴 백그라운드 프로그램까지 기다릴 수 있어 설치 창만 기다린다. Handle을 먼저 읽어 두어야 끝난 뒤에도 종료 코드가 남는다
    $null = $process.Handle
    $process.WaitForExit()
    if (Test-Path -LiteralPath $result) { Write-Host ([IO.File]::ReadAllText($result)) }
    return $process.ExitCode
}

function Restart-AndResume($folder) {
    # RunOnce는 이 계정이 다음에 로그인할 때 한 번만 실행하고 스스로 지워진다
    $command = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$folder\scripts\setup_all.ps1`" -Resume"
    New-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce' -Name 'HydSetup' -Value $command -PropertyType String -Force | Out-Null
    Say "`n설치가 끝났습니다. 60초 뒤 PC를 다시 시작합니다. 같은 계정($env:USERNAME)으로 로그인하면 나머지가 저절로 이어집니다." 'Yellow'
    Say '지금 다시 시작하면 안 되면 명령 창에서 shutdown /a 를 실행하세요. 나중에 직접 다시 시작해도 이어집니다.'
    & shutdown.exe /r /t 60
    if ($LASTEXITCODE -ne 0) { Stop-Here 'PC를 다시 시작하지 못했습니다. 직접 다시 시작하고 같은 계정으로 로그인하면 이어집니다.' }
}

try {
    # 내려받는 동안 PC가 잠들지 않게 한다(이 창이 닫히면 풀린다)
    Add-Type -Namespace Hyd -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);'
    if ([Hyd.Power]::SetThreadExecutionState(2147483649) -eq 0) { Say 'PC가 잠들지 않게 하지 못했습니다. 절전으로 넘어가지 않게 지켜봐 주세요.' 'Yellow' }

    # 실습 폴더: 이 PC 안의 디스크에 git으로 받은 폴더면 여기, ZIP으로 푼 폴더나 USB에서 실행했으면 C:\hyd-iot-edu
    $here = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
    $folder = $here
    if (-not (Test-Path -LiteralPath (Join-Path $here '.git')) -or -not (Test-InternalDisk $here)) {
        $folder = Join-Path "$env:SystemDrive\" 'hyd-iot-edu'
    }

    if (-not $Resume) {
        Say "`n== 1/2 설치 — 관리자 승인 창에서 「예」를 누르면 끝까지 저절로 진행합니다" 'White'
        $code = Start-Install $folder $here
        if ($code -eq 3010) { Restart-AndResume $folder; exit 0 }
        if ($code -ne 0) { Stop-Here "설치가 끝나지 않아 시작하지 않았습니다(종료 코드 $code). 표에서 「실패」 · 「꺼짐」 줄의 비고대로 한 뒤 한번에.bat을 다시 실행하세요." }
    }

    Say "`n== 2/2 시작 — 처음은 내려받기와 빌드로 10분 넘게 걸릴 수 있습니다" 'White'
    if (Set-DockerTermsAccepted (Join-Path $env:APPDATA 'Docker\settings-store.json')) {
        Say 'Docker 약관(https://www.docker.com/legal/docker-subscription-service-agreement)에 동의한 것으로 기록했습니다.'
    }
    & cmd.exe /c "`"$folder\setup\시작.bat`" < nul"      # < nul: 시작.bat 끝의 「아무 키나 누르세요」에서 멈추지 않는다
    if ($LASTEXITCODE -ne 0) { Stop-Here "시작이 끝나지 않았습니다. 위 [멈춤] · 「실패」 줄의 안내대로 한 뒤 $folder\setup\시작.bat을 실행하세요." }
    $ports = [IO.File]::ReadAllText((Join-Path $folder '.hyd-runtime\ports.json')) | ConvertFrom-Json
    Start-Process "http://127.0.0.1:$($ports.'8088')"
    Say "`n모두 끝났습니다. 브라우저에 포털이 열렸으면 이 PC는 준비가 끝난 것입니다. 실습 폴더: $folder" 'Green'
    Read-Host '창을 닫으려면 Enter' | Out-Null
}
catch { Stop-Here "$($_.Exception.Message)`n$($_.ScriptStackTrace)" }
