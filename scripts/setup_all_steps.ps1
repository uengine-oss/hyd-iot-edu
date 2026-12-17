# 한번에.bat이 쓰는 동작 — setup_all.ps1(로그인한 계정)과 install_windows.ps1(관리자)이 불러 쓴다. 불러도 아무것도 바꾸지 않는다.

function Test-InternalDisk($path) {
    # 이 PC 안의 디스크인가(USB 메모리 · 외장 SSD · 네트워크 드라이브면 거짓 — 뽑으면 실습 폴더가 사라진다). 외장 SSD는 Windows가 「고정 디스크」로 보아 연결 방식까지 본다
    $drive = New-Object IO.DriveInfo $path
    if ($drive.DriveType -ne 'Fixed') { return $false }
    return (Get-Partition -DriveLetter $drive.Name[0] | Get-Disk).BusType -ne 'USB'
}

function Initialize-PracticeFolder($source, $target) {
    # 실습 폴더를 $target에 최신 판으로 준비하고 결과 표에 적을 말을 돌려준다. 없으면 최신 판만 받고(--depth 1), 있으면 같은 폴더에서 최신 판으로 맞춘다
    # (실습 기록 · .env는 git 밖이라 그대로다. 고친 파일과 부딪히면 덮지 않고 멈춘다).
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git이 없어 실습 폴더를 받지 못했습니다. 위 Git 줄을 확인하세요.' }
    if (Test-Path -LiteralPath (Join-Path $target '.git')) {
        $ErrorActionPreference = 'Continue'
        & git -c "safe.directory=$($target -replace '\\', '/')" -C $target pull --ff-only | Out-Host
        $code = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        if ($code -ne 0) { throw "$target 을 최신 판으로 맞추지 못했습니다(git 종료 코드 $code). 위 오류에 파일 이름이 나오면 그 폴더에서 고친 파일과 부딪힌 것입니다 — 그 파일을 다른 곳에 옮긴 뒤 다시 실행하세요." }
        $note = "$target — 있던 폴더를 최신 판으로 맞춤"
    }
    else {
        if ((Test-Path -LiteralPath $target) -and (Get-ChildItem -LiteralPath $target -Force | Select-Object -First 1)) {
            throw "$target 에 실습 폴더가 아닌 다른 파일이 있습니다. 그 폴더의 이름을 바꾸거나 옮긴 뒤 다시 실행하세요."
        }
        $ErrorActionPreference = 'Continue'
        & git clone --depth 1 https://github.com/uengine-oss/hyd-iot-edu.git $target | Out-Host
        $code = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        if ($code -ne 0) { throw "실습 폴더를 받지 못했습니다(git 종료 코드 $code). 위 오류가 schannel이면 README 「프로젝트 받기와 새 판 받기」의 안내대로 한 뒤 다시 실행하세요." }
        $note = "$target — 최신 판을 새로 받음"
    }
    if (-not (Test-Path -LiteralPath (Join-Path $target 'scripts\setup_all.ps1'))) { throw "$target 이 실습 폴더가 아닙니다(scripts\setup_all.ps1이 없음). 그 폴더의 이름을 바꾸거나 옮긴 뒤 다시 실행하세요." }
    # 미리 키를 넣어 둔 .env는 실습 폴더로 옮겨 준다(실습 폴더에 이미 있으면 그쪽이 이긴다)
    $envSource = Join-Path $source '.env'
    $envTarget = Join-Path $target '.env'
    if ((Test-Path -LiteralPath $envSource) -and -not (Test-Path -LiteralPath $envTarget)) {
        Copy-Item -LiteralPath $envSource -Destination $envTarget
        $note += ' · .env 복사함'
    }
    return $note
}

function Set-DockerTermsAccepted($settings) {
    # Docker Desktop은 약관 동의를 Windows 계정마다 settings-store.json의 LicenseTermsVersion에 적는다(4.99에서 확인). winget 설치가 이미 넘기는
    # --accept-license와 별개로, 설치 담당자가 동의하고 쓰는 한번에.bat에서만 그 기록을 미리 넣는다.
    # 그래도 창이 뜨면 시작(start_all.sh)이 동의를 기다린다. 이미 동의한 계정 · 켜져 있는 Docker Desktop은 건드리지 않는다.
    if (Get-Process -Name 'Docker Desktop' -ErrorAction SilentlyContinue) { return $false }
    $values = New-Object PSObject
    if (Test-Path -LiteralPath $settings) {
        $values = [IO.File]::ReadAllText($settings) | ConvertFrom-Json
        if ($values.LicenseTermsVersion) { return $false }
    }
    $values | Add-Member -NotePropertyName LicenseTermsVersion -NotePropertyValue 2 -Force
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $settings) | Out-Null
    [IO.File]::WriteAllText($settings, ($values | ConvertTo-Json -Depth 20), (New-Object Text.UTF8Encoding $false))
    return $true
}
