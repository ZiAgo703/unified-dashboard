@echo off
:: 관리자 권한으로 실행해야 합니다
echo ============================================================
echo  AI 주식 대시보드 — Windows 작업 스케줄러 등록
echo ============================================================
echo.

:: Python 경로 확인
where python >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [오류] Python이 PATH에 없습니다.
    pause & exit /b 1
)

set TASK_NAME=AI_Stock_Morning_Analysis
set SCRIPT_PATH=C:\AI_PROJECTS\unified_dashboard\scheduler\morning_runner.py
set LOG_PATH=C:\AI_PROJECTS\unified_dashboard\logs\task_scheduler.log

:: 기존 태스크 삭제 (있으면)
schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1

:: 새 태스크 등록 — 매일 오전 08:00
schtasks /create ^
    /tn "%TASK_NAME%" ^
    /tr "python \"%SCRIPT_PATH%\" >> \"%LOG_PATH%\" 2>&1" ^
    /sc daily ^
    /st 08:00 ^
    /ru "%USERNAME%" ^
    /rl HIGHEST ^
    /f

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [성공] 작업이 등록되었습니다!
    echo   - 태스크명: %TASK_NAME%
    echo   - 실행시간: 매일 오전 08:00
    echo   - 스크립트: %SCRIPT_PATH%
    echo.
    echo 작업 스케줄러에서 확인: taskschd.msc
) else (
    echo.
    echo [실패] 태스크 등록에 실패했습니다. 관리자 권한으로 실행하세요.
    echo 마우스 우클릭 → "관리자 권한으로 실행"
)

echo.
pause
