@echo off
chcp 65001 >nul
echo ============================================================
echo  AI 주식 분석 대시보드 — Docker 실행
echo ============================================================
echo.

:: Docker 실행 확인
docker info >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [오류] Docker Desktop이 실행 중이지 않습니다.
    echo  Docker Desktop을 시작하고 다시 실행하세요.
    pause & exit /b 1
)

:: .env 파일 없으면 example 복사
if not exist .env (
    copy .env.example .env >nul
    echo [주의] .env 파일이 생성되었습니다.
    echo        Ollama 모델명과 텔레그램 설정을 확인하세요: .env
    echo.
)

:: 이미지 빌드 + 컨테이너 시작
echo [1/2] 이미지 빌드 및 컨테이너 시작...
docker compose up --build -d

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [실패] 컨테이너 시작 오류. 로그 확인:
    echo   docker compose logs
    pause & exit /b 1
)

:: 헬스체크 대기 (최대 40초)
echo [2/2] 대시보드 준비 대기...
set /a cnt=0
:wait_loop
timeout /t 2 /nobreak >nul
curl -sf http://localhost:8502 >nul 2>&1
if %ERRORLEVEL% EQU 0 goto ready
set /a cnt+=1
if %cnt% LSS 20 goto wait_loop
echo [경고] 응답 시간 초과. 수동으로 확인: http://localhost:8502
goto done

:ready
echo.
echo ============================================================
echo  대시보드 준비 완료!
echo   URL     : http://localhost:8502
echo   로그    : docker compose logs -f
echo   종료    : docker compose down
echo ============================================================
echo.
start http://localhost:8502

:done
pause
