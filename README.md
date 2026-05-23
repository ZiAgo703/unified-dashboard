# AI 주식 분석 대시보드

> 미국(S&P 500) · 한국(KOSPI · KOSDAQ) 통합 주식 시장을 **매일 오전 8시** 자동 분석하고 Streamlit 대시보드로 시각화하는 로컬 AI 투자 보조 시스템

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.57-red?logo=streamlit)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docs.docker.com/compose/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 목차

- [주요 기능](#주요-기능)
- [아키텍처](#아키텍처)
- [스크린샷](#스크린샷)
- [빠른 시작 (Docker)](#빠른-시작-docker)
- [로컬 실행](#로컬-실행)
- [설정](#설정)
- [자동화 스케줄](#자동화-스케줄)
- [프로젝트 구조](#프로젝트-구조)
- [데이터 소스](#데이터-소스)
- [FAQ](#faq)

---

## 주요 기능

| 기능 | 설명 |
|---|---|
| **시장 종합 뷰** | S&P 500 · KOSPI · KOSDAQ 정규화 추세 차트, 외국인 순매수 |
| **미국 시장 분석** | S&P 500 50종목 OHLCV · RSI · MACD, AI 스크리닝 TOP 20 |
| **한국 시장 분석** | KOSPI · KOSDAQ 전 종목 수급, 외국인 · 기관 순매수, 상한가/하한가 |
| **파라미터 스크리닝** | 슬라이더로 필터 조건 즉시 조정 → 양국 AI 점수 실시간 재계산 |
| **AI 아침 브리핑** | Ollama 로컬 LLM으로 시장 분석 리포트 생성 (스트리밍) |
| **텔레그램 알림** | 매일 08:00 시장 요약 + AI 리포트 자동 발송 (선택) |
| **5분 자동 새로고침** | 대시보드 자동 갱신, 캐시 기반 빠른 로딩 |

---

## 아키텍처

```
┌─────────────────────────────────────────────────────┐
│  [매일 08:00 KST]  scheduler/morning_runner.py      │
│                                                     │
│  1. yfinance  ──→ US 지수·종목 OHLCV + 기술지표    │
│  2. pykrx     ──→ KOSPI·KOSDAQ 종목·수급·지수       │
│  3. AI 스크리닝 ─→ 양국 TOP 20 종목 선별            │
│  4. Ollama    ──→ 아침 브리핑 리포트 생성           │
│  5. Telegram  ──→ 요약 메시지 발송 (선택)           │
└────────────────────┬────────────────────────────────┘
                     │ data/cache/ (parquet + json)
                     ▼
┌─────────────────────────────────────────────────────┐
│  [Streamlit :8502]  app.py + pages/                 │
│                                                     │
│  홈          ─ 지수 스냅샷 + AI 선별 미리보기       │
│  시장 종합   ─ 글로벌 지수 정규화 차트              │
│  미국 시장   ─ 종목 테이블 · RSI 분포 · 레이더 차트 │
│  한국 시장   ─ 수급 분석 · 상한가/하한가            │
│  스크리닝    ─ 파라미터 조정 · 즉시 재실행          │
│  AI 리포트   ─ 전문 열람 · 스트리밍 재생성          │
└─────────────────────────────────────────────────────┘
```

### 스크리닝 점수 알고리즘

**미국 (USScorer)**

| 항목 | 가중치 | 지표 |
|---|---|---|
| 모멘텀 | 35% | 1d · 5d · 20d 수익률 |
| 기술적 | 30% | RSI · MACD · 거래량 비율 |
| 펀더멘털 | 20% | PER · ROE · 시가총액 |
| 거래량 | 15% | 평균 거래량 대비 |

**한국 (KorScorer)**

| 항목 | 가중치 | 지표 |
|---|---|---|
| 모멘텀 | 40% | 등락률 |
| 거래량 | 35% | 거래량 순위 |
| 수급 | 25% | 외국인 · 기관 순매수 |

---

## 스크린샷

> 대시보드 실행 후 `http://localhost:8502` 접속

| 홈 | 미국 시장 | 한국 시장 |
|---|---|---|
| 지수 스냅샷 + TOP5 | 종목 테이블 + RSI 분포 | 수급 차트 + 상한가 |

---

## 빠른 시작 (Docker)

### 사전 요구사항

| 도구 | 버전 | 비고 |
|---|---|---|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | 24+ | Windows / Mac / Linux |
| [Ollama](https://ollama.ai/) | 최신 | 호스트 PC에서 실행 |

```bash
# Ollama 모델 설치
ollama pull qwen3:14b
```

### 실행

```bash
git clone https://github.com/ZiAgo703/unified-dashboard.git
cd unified-dashboard

# .env 설정
cp .env.example .env
# .env 편집 → TELEGRAM_BOT_TOKEN 등 필요 시 입력

# 시작 (이미지 빌드 포함)
docker compose up --build -d
```

브라우저에서 **http://localhost:8502** 접속

### 즉시 분석 실행

```bash
# 스케줄을 기다리지 않고 지금 바로 분석
docker compose exec scheduler python scheduler/morning_runner.py
```

### 컨테이너 관리

```bash
docker compose ps              # 상태 확인
docker compose logs -f         # 전체 로그
docker compose logs -f scheduler  # 스케줄러 로그만
docker compose down            # 종료
docker compose down -v         # 완전 초기화 (볼륨 포함)
```

---

## 로컬 실행

Docker 없이 직접 실행하는 방법입니다.

```bash
# 의존성 설치
pip install -r requirements.txt

# 즉시 분석 실행
python scheduler/morning_runner.py

# 대시보드
streamlit run app.py --server.port 8502
```

### Windows — 한 번에 시작

```bat
start.bat
```

### Windows — 매일 08:00 자동 실행

```bat
# 관리자 권한 PowerShell에서
tasks\register_task.bat
```

---

## 설정

`.env` 파일로 민감한 설정을 주입합니다. `.env.example` 참고.

| 환경 변수 | 설명 | 기본값 |
|---|---|---|
| `OLLAMA_BASE_URL` | Ollama 서버 URL | `http://host.docker.internal:11434` |
| `OLLAMA_MODEL` | 사용할 LLM 모델명 | `qwen3:14b` |
| `TELEGRAM_BOT_TOKEN` | 텔레그램 봇 토큰 | _(비워두면 비활성화)_ |
| `TELEGRAM_CHAT_ID` | 텔레그램 채팅 ID | _(비워두면 비활성화)_ |
| `MORNING_TIME` | 자동 분석 시각 (KST, 24h) | `08:00` |

`config/settings.yaml`에서 추가 파라미터를 조정할 수 있습니다.

| 설정 키 | 설명 | 기본값 |
|---|---|---|
| `us_stocks.universe_size` | 분석할 S&P 500 종목 수 | `50` |
| `us_stocks.top_n` | 스크리닝 결과 표시 수 | `20` |
| `kor_stocks.top_n` | 한국 스크리닝 결과 수 | `20` |
| `dashboard.auto_refresh_seconds` | 대시보드 자동 새로고침 주기 | `300` |

---

## 자동화 스케줄

### Docker (컨테이너 내부 스케줄러)

`scheduler/run_scheduler.py`가 `schedule` 라이브러리로 매일 `MORNING_TIME`에 실행합니다. 컨테이너가 살아있는 한 자동으로 반복됩니다.

### Windows 작업 스케줄러

`tasks/register_task.bat`을 관리자 권한으로 실행하면 `AI_Stock_Morning_Analysis` 태스크가 등록됩니다.

```
작업 이름 : AI_Stock_Morning_Analysis
실행 시각 : 매일 08:00 KST
실행 명령 : python scheduler/morning_runner.py
```

---

## 프로젝트 구조

```
unified_dashboard/
├── app.py                      # Streamlit 메인 (홈)
├── pages/
│   ├── 01_overview.py          # 글로벌 지수 차트
│   ├── 02_us_market.py         # 미국 시장 상세
│   ├── 03_kor_market.py        # 한국 시장 상세
│   ├── 04_screening.py         # AI 스크리닝 파라미터
│   └── 05_ai_report.py         # AI 리포트 + 스트리밍
├── data/
│   ├── cache_manager.py        # parquet / json 캐시 I/O
│   ├── us_fetcher.py           # yfinance 미국 데이터
│   └── kor_fetcher.py          # pykrx 한국 데이터
├── analysis/
│   ├── us_screener.py          # 미국 종목 필터 · 점수
│   ├── kor_screener.py         # 한국 종목 필터 · 점수
│   └── ai_reporter.py          # Ollama 리포트 생성
├── scheduler/
│   ├── morning_runner.py       # 6단계 아침 분석 파이프라인
│   └── run_scheduler.py        # schedule 루프 (Docker용)
├── config/
│   ├── settings.yaml           # 기본 설정값
│   └── loader.py               # YAML + 환경변수 병합 싱글턴
├── tasks/
│   ├── register_task.bat       # Windows 작업 스케줄러 등록
│   └── register_dashboard_startup.bat
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── start.bat / start_docker.bat
```

### 캐시 파일 (`data/cache/` — gitignore)

| 파일 | 내용 |
|---|---|
| `us_index_snapshot.json` | 미국 지수 현재가 · 등락률 |
| `kor_index_snapshot.json` | KOSPI · KOSDAQ 현재가 |
| `us_stocks.parquet` | S&P 500 종목 OHLCV + 기술지표 |
| `kor_market_ohlcv.parquet` | KOSPI · KOSDAQ 전 종목 |
| `kor_investor_*.parquet` | 외국인 · 기관 순매수 |
| `us_screening_result.parquet` | 미국 스크리닝 결과 |
| `kor_screening_result.parquet` | 한국 스크리닝 결과 |
| `morning_report.json` | AI 아침 브리핑 |

---

## 데이터 소스

| 소스 | 용도 | 비용 |
|---|---|---|
| [yfinance](https://github.com/ranaroussi/yfinance) | 미국 주가 · 지수 · 펀더멘털 | 무료 |
| [pykrx](https://github.com/sharebook-kr/pykrx) | 한국 주가 · 수급 (KRX 공식) | 무료 |
| [Ollama](https://ollama.ai/) | 로컬 LLM 추론 (qwen3:14b 등) | 무료 (로컬) |
| Telegram Bot API | 시장 요약 알림 발송 | 무료 |

---

## FAQ

**Q. 한국 데이터가 비어있어요.**  
A. pykrx는 KRX 서버에서 데이터를 가져옵니다. 주말 · 공휴일 · 장 마감 전(09:00 이전)에는 데이터가 없을 수 있습니다. 평일 오전 08:00 자동 실행 시 전일 데이터가 정상 로드됩니다.

**Q. Ollama 연결 실패 메시지가 떠요.**  
A. 호스트 PC에서 Ollama가 실행 중인지 확인하세요 (`ollama serve`). Docker 환경에서는 `.env`의 `OLLAMA_BASE_URL=http://host.docker.internal:11434`가 올바른지 확인하세요.

**Q. 텔레그램 알림을 끄고 싶어요.**  
A. `.env`에서 `TELEGRAM_BOT_TOKEN`을 비워두면 자동으로 비활성화됩니다.

**Q. S&P 500 종목을 늘리거나 줄이고 싶어요.**  
A. `config/settings.yaml`의 `us_stocks.universe_size` 값을 수정하세요. `data/us_fetcher.py`의 `SP500_TICKERS` 리스트도 함께 수정이 필요합니다.

**Q. 다른 LLM 모델을 쓰고 싶어요.**  
A. `.env`의 `OLLAMA_MODEL`을 원하는 모델명으로 변경하세요 (예: `deepseek-r1:14b`, `llama3:latest`).

---

## 라이선스

MIT © 2025 ZiAgo

---

> **면책 고지**: 이 프로젝트는 교육 및 개인 연구 목적으로 제작되었습니다. 투자 결정에 대한 책임은 사용자 본인에게 있으며, AI 분석 결과는 투자 권유가 아닙니다.
