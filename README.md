# AI 주식 분석 대시보드

미국(S&P500) + 한국(KOSPI·KOSDAQ) 주식 시장을 **매일 오전 8시** 자동 분석하고 Streamlit 대시보드로 시각화하는 프로젝트입니다.

## 주요 기능

| 기능 | 설명 |
|---|---|
| 📊 시장 종합 뷰 | 미국·한국 지수 정규화 차트, 외국인 수급 |
| 🇺🇸 미국 분석 | S&P500 50종목 OHLCV·RSI·MACD, 스크리닝 TOP 20 |
| 🇰🇷 한국 분석 | KOSPI·KOSDAQ 전 종목, 외국인·기관 수급, 상한가/하한가 |
| 🔍 스크리닝 | 파라미터 조정 → 양국 AI 점수 즉시 재계산 |
| 🤖 AI 리포트 | Ollama 로컬 LLM으로 아침 브리핑 생성 (스트리밍) |
| 📬 텔레그램 | 매일 08:00 시장 요약 + AI 리포트 자동 발송 |

## 아키텍처

```
[08:00 KST] scheduler
    ├── yfinance  → 미국 지수·종목 데이터
    ├── pykrx     → KOSPI·KOSDAQ 지수·종목·수급
    ├── Ollama    → AI 아침 브리핑 생성
    └── Telegram  → 요약 메시지 발송
         ↓ (shared volume)
[Streamlit :8502] dashboard
    ├── 홈          — 지수 스냅샷 + AI 선별 미리보기
    ├── 시장 종합   — 글로벌 지수 차트
    ├── 미국 시장   — 종목 테이블·RSI 분포
    ├── 한국 시장   — 수급·상한가/하한가
    ├── 스크리닝    — 파라미터 조정·재실행
    └── AI 리포트   — 전문 열람·스트리밍 생성
```

## 빠른 시작 (Docker)

### 1. 사전 요구사항

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Ollama](https://ollama.ai/) — 호스트 PC에서 실행

```bash
# Ollama 모델 설치 (예시)
ollama pull qwen3:14b
```

### 2. 실행

```bash
git clone https://github.com/YOUR_USERNAME/unified-dashboard.git
cd unified-dashboard

# .env 설정
cp .env.example .env
# .env 편집 → OLLAMA_MODEL, TELEGRAM_BOT_TOKEN 입력

# Docker로 시작
docker compose up -d
```

브라우저에서 **http://localhost:8502** 접속

### 3. 즉시 분석 실행

```bash
# 컨테이너 내부에서 바로 분석 실행
docker compose exec scheduler python scheduler/morning_runner.py
```

## 로컬 실행 (Docker 없이)

```bash
pip install -r requirements.txt

# 분석 실행
python scheduler/morning_runner.py

# 대시보드
streamlit run app.py --server.port 8502
```

### Windows 자동화 (매일 08:00)

```bat
# 관리자 권한으로 실행
tasks\register_task.bat
```

## 설정

`.env` 파일로 모든 설정을 주입합니다. `.env.example` 참고.

| 변수 | 설명 | 기본값 |
|---|---|---|
| `OLLAMA_BASE_URL` | Ollama 서버 URL | `http://host.docker.internal:11434` |
| `OLLAMA_MODEL` | 사용할 LLM 모델 | `qwen3:14b` |
| `TELEGRAM_BOT_TOKEN` | 텔레그램 봇 토큰 (선택) | — |
| `TELEGRAM_CHAT_ID` | 텔레그램 채팅 ID (선택) | — |
| `MORNING_TIME` | 자동 분석 시각 (KST) | `08:00` |

`config/settings.yaml`에서 추가 파라미터 (스크리닝 필터 기본값, 자동 새로고침 주기 등) 조정 가능.

## 프로젝트 구조

```
unified_dashboard/
├── app.py                    # Streamlit 메인 (홈)
├── pages/
│   ├── 01_overview.py        # 글로벌 지수 차트
│   ├── 02_us_market.py       # 미국 시장 상세
│   ├── 03_kor_market.py      # 한국 시장 상세
│   ├── 04_screening.py       # AI 스크리닝
│   └── 05_ai_report.py       # AI 리포트
├── data/
│   ├── cache_manager.py      # parquet/json 캐시 I/O
│   ├── us_fetcher.py         # yfinance 미국 데이터
│   └── kor_fetcher.py        # pykrx 한국 데이터
├── analysis/
│   ├── us_screener.py        # 미국 종목 필터·점수
│   ├── kor_screener.py       # 한국 종목 필터·점수
│   └── ai_reporter.py        # Ollama 리포트 생성
├── scheduler/
│   ├── morning_runner.py     # 6단계 아침 분석 파이프라인
│   └── run_scheduler.py      # schedule 라이브러리 루프
├── config/
│   ├── settings.yaml         # 기본 설정값
│   └── loader.py             # YAML + 환경변수 병합
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── requirements.txt
```

## 데이터 소스

| 소스 | 용도 | 비용 |
|---|---|---|
| [yfinance](https://github.com/ranaroussi/yfinance) | 미국 주가·지수 | 무료 |
| [pykrx](https://github.com/sharebook-kr/pykrx) | 한국 주가·수급 (KRX) | 무료 |
| [Ollama](https://ollama.ai/) | 로컬 LLM 추론 | 무료 (로컬) |
| Telegram Bot API | 알림 발송 | 무료 |

## 유용한 명령

```bash
# 컨테이너 상태
docker compose ps

# 실시간 로그
docker compose logs -f

# 스케줄러 로그만
docker compose logs -f scheduler

# 종료
docker compose down

# 데이터 볼륨 포함 완전 초기화
docker compose down -v
```

## 라이선스

MIT
