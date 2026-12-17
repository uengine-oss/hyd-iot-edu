@echo off
rem 여러 PC를 준비할 때: 설치 → 다시 시작 → 시작 → 포털 열기를 한 번에. 관리자 「예」 한 번, 다시 시작되면 같은 계정으로 로그인만 한다(scripts\setup_all.ps1).
rem 학생은 설치.bat → 시작.bat을 차례로 쓴다.
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\setup_all.ps1"
exit /b %errorlevel%
