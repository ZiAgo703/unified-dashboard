# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# 의존성 설치
pip install -r requirements.txt

# 대시보드 + 스케줄러 한번에 시작 (권장)
start.bat

# 대시보드만
streamlit run app.py --server.port 8501

# 스케줄러만 (매일 08:00 자동 분석)
python scheduler/run_scheduler.py

# 지금 즉시 분석 실행
python scheduler/morning_runner.py

# Windows 작업 스케줄러 등록 (관리자 권한 필요)
tasks\register_task.bat
```

## Architecture

### 데이터 흐름
```
[08:00 KST] morning_runner.py
    ├── us_fetcher.py  (yfinance)  → data/cache/us_*.parquet
    ├── kor_fetcher.py (pykrx)    → data/cache/kor_*.parquet
    ├── us_screener.py + kor_screener.py → data/cache/*_screening_result.parquet
    ├── ai_reporter.py (Ollama)   → data/cache/morning_report.json
    └── Telegram 알림 발송
         ↓
[Streamlit] app.py + pages/*.py
    └── cache_manager.py에서 parquet/json 읽기 (5분 캐시)
```

### 페이지 구성
| 파일 | 내용 |
|------|------|
| `app.py` | 홈 — 지수 스냅샷 + AI 선별 미리보기 |
| `pages/01_overview.py` | 글로벌 지수 차트 + 외국인 수급 |
| `pages/02_us_market.py` | 미국 시장 상세 (RSI 분포, 스크리닝) |
| `pages/03_kor_market.py` | 한국 시장 (KOSPI/KOSDAQ, 수급) |
| `pages/04_screening.py` | 양국 스크리닝 파라미터 조정 |
| `pages/05_ai_report.py` | AI 브리핑 전문 + 스트리밍 생성 |

### 캐시 파일
`data/cache/` 폴더 (gitignore 처리):
- `us_index_snapshot.json` — 미국 지수 현재가
- `kor_index_snapshot.json` — KOSPI/KOSDAQ 현재가
- `us_stocks.parquet` — S&P500 종목 OHLCV + 기술적 지표
- `kor_market_ohlcv.parquet` — KOSPI+KOSDAQ 전 종목
- `us_screening_result.parquet` — 미국 스크리닝 결과
- `kor_screening_result.parquet` — 한국 스크리닝 결과
- `morning_report.json` — AI 아침 브리핑

### 자동 실행 (매일 08:00)
`tasks/register_task.bat`을 관리자 권한으로 실행하면 Windows 작업 스케줄러에 등록됨.
`morning_runner.py` 6단계 파이프라인: 미국 데이터 → 한국 데이터 → 미국 스크리닝 → 한국 스크리닝 → AI 리포트 → 텔레그램.

### 설정
`config/settings.yaml`에서 Ollama 모델, 텔레그램, 스케줄 시간 변경.
텔레그램 비활성화 시 `bot_token`을 빈 문자열로 두면 자동 건너뜀.
