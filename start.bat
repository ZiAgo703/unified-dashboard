@echo off
echo ============================================================
echo  AI 주식 분석 대시보드 시작
echo ============================================================
cd /d C:\AI_PROJECTS\unified_dashboard

:: logs 폴더 생성
if not exist logs mkdir logs

:: Streamlit 대시보드 백그라운드 실행
echo [1/2] Streamlit 대시보드 시작 중...
start "AI Dashboard" cmd /c "python -m streamlit run app.py --server.port 8501 --server.headless true >> logs\dashboard.log 2>&1"

:: 2초 대기 후 브라우저 열기
timeout /t 3 /nobreak >nul
start http://localhost:8501

echo [2/2] 스케줄러 시작 중...
start "AI Scheduler" cmd /c "python scheduler\run_scheduler.py >> logs\scheduler.log 2>&1"

echo.
echo ============================================================
echo  대시보드: http://localhost:8501
echo  매일 오전 08:00 자동 분석 실행
echo ============================================================
echo.
echo 이 창을 닫아도 대시보드와 스케줄러는 계속 실행됩니다.
pause
