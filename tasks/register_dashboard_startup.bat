@echo off
:: 부팅 시 대시보드 자동 시작 등록 (선택사항)
echo ============================================================
echo  AI 대시보드 — 부팅 시 자동 시작 등록
echo ============================================================

set TASK_NAME=AI_Stock_Dashboard_Startup
set START_SCRIPT=C:\AI_PROJECTS\unified_dashboard\start.bat

:: 기존 태스크 삭제
schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1

:: 로그온 시 백그라운드 실행
schtasks /create ^
    /tn "%TASK_NAME%" ^
    /tr "\"%START_SCRIPT%\"" ^
    /sc onlogon ^
    /ru "%USERNAME%" ^
    /rl HIGHEST ^
    /f

if %ERRORLEVEL% EQU 0 (
    echo [성공] 로그인 시 대시보드가 자동 시작됩니다.
) else (
    echo [실패] 관리자 권한으로 실행하세요.
)
pause
