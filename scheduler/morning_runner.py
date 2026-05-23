"""매일 오전 8시 실행 — 미국+한국 시장 분석 파이프라인"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def _setup_logging():
    import logging
    logs_dir = ROOT / "logs"
    logs_dir.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(logs_dir / "morning.log", encoding="utf-8"),
        ],
    )
    return logging.getLogger("morning_runner")


def run():
    import logging
    from datetime import date, datetime

    log = logging.getLogger("morning_runner")
    if not log.handlers:
        log = _setup_logging()

    from config.loader import load_config
    cfg = load_config()

    start_time = datetime.now()
    log.info("=" * 60)
    log.info("아침 분석 시작 — %s", date.today())
    log.info("=" * 60)

    from data.cache_manager import save_df, save_json, save_timestamp

    # ── 1. 미국 시장 데이터 ──────────────────────────────────────
    log.info("[1/6] 미국 시장 데이터 수집...")
    from data.us_fetcher import fetch_index_snapshot, fetch_stock_data, fetch_ticker_info

    us_snapshot = fetch_index_snapshot()
    save_json("us_index_snapshot", us_snapshot)
    log.info("  지수: %s", list(us_snapshot.keys()))

    us_stocks = fetch_stock_data(days=30)
    if not us_stocks.empty:
        save_df("us_stocks", us_stocks)
        log.info("  종목: %d개", len(us_stocks))

    us_info = fetch_ticker_info()
    if not us_info.empty:
        save_df("us_ticker_info", us_info)

    save_timestamp("us_data")

    # ── 2. 한국 시장 데이터 ──────────────────────────────────────
    log.info("[2/6] 한국 시장 데이터 수집...")
    from data.kor_fetcher import (
        fetch_index_snapshot as kor_idx_snap,
        fetch_index_history,
        fetch_market_ohlcv,
        fetch_investor_flow,
        fetch_limit_stocks,
    )

    kor_snap = kor_idx_snap()
    save_json("kor_index_snapshot", kor_snap)
    log.info("  지수: %s", list(kor_snap.keys()))

    kor_ohlcv = fetch_market_ohlcv()
    if not kor_ohlcv.empty:
        save_df("kor_market_ohlcv", kor_ohlcv)
        log.info("  종목: %d개", len(kor_ohlcv))

    for market in ("KOSPI", "KOSDAQ"):
        flow = fetch_investor_flow(market=market)
        if not flow.empty:
            save_df(f"kor_investor_{market.lower()}", flow)

    save_json("kor_limits", fetch_limit_stocks())

    kor_hist = fetch_index_history(days=30)
    if not kor_hist.empty:
        save_df("kor_index_history", kor_hist)

    save_timestamp("kor_data")

    # ── 3. 미국 스크리닝 ────────────────────────────────────────
    log.info("[3/6] 미국 종목 스크리닝...")
    from analysis.us_screener import filter_stocks as us_filter, score_stocks as us_score

    us_scored = pd.DataFrame()
    if not us_stocks.empty:
        us_scored = us_score(us_filter(us_stocks))
        save_df("us_screening_result", us_scored)
        log.info("  상위 %d개", min(20, len(us_scored)))

    # ── 4. 한국 스크리닝 ────────────────────────────────────────
    log.info("[4/6] 한국 종목 스크리닝...")
    from analysis.kor_screener import filter_stocks as kor_filter, score_stocks as kor_score

    kor_scored = pd.DataFrame()
    if not kor_ohlcv.empty:
        kor_scored = kor_score(kor_filter(kor_ohlcv))
        save_df("kor_screening_result", kor_scored)
        log.info("  상위 %d개", min(20, len(kor_scored)))

    # ── 5. AI 아침 브리핑 ───────────────────────────────────────
    log.info("[5/6] AI 아침 브리핑 생성...")
    from analysis.ai_reporter import AIReporter

    reporter  = AIReporter(cfg["ollama"]["base_url"], cfg["ollama"]["model"])
    report_md = ""
    if reporter.is_available():
        us_picks  = us_scored.head(10).to_dict("records") if not us_scored.empty else []
        kor_picks = kor_scored.head(10).to_dict("records") if not kor_scored.empty else []
        prompt    = reporter.build_morning_prompt(us_snapshot, kor_snap, us_picks, kor_picks)
        report_md = reporter.generate(prompt)
        save_json("morning_report", {
            "date":         str(date.today()),
            "generated_at": datetime.now().isoformat(),
            "content":      report_md,
        })
        log.info("  리포트 %d자", len(report_md))
    else:
        log.warning("  Ollama 미접속 — 리포트 생략")

    # ── 6. 텔레그램 ─────────────────────────────────────────────
    log.info("[6/6] 텔레그램 알림...")
    _send_telegram(cfg, us_snapshot, kor_snap, report_md)

    elapsed = (datetime.now() - start_time).total_seconds()
    log.info("완료 — %.1f초 소요", elapsed)
    return {"elapsed": elapsed, "us_stocks": len(us_stocks), "kor_stocks": len(kor_ohlcv)}


import pandas as pd  # noqa: E402 — run() 내부에서도 사용


def _send_telegram(cfg: dict, us_snap: dict, kor_snap: dict, report_md: str):
    import logging, httpx
    log = logging.getLogger("morning_runner")
    from datetime import date

    token   = cfg["telegram"].get("bot_token", "")
    chat_id = cfg["telegram"].get("chat_id", "")
    if not token or not chat_id:
        log.info("  텔레그램 미설정 — 건너뜀")
        return

    base     = f"https://api.telegram.org/bot{token}"
    us_lines = "\n".join(
        f"  {k}: {v['price']:,.0f} ({v['change_pct']:+.2f}%)" for k, v in us_snap.items()
    )
    kor_lines = "\n".join(
        f"  {k}: {v['close']:,.0f} ({v['change_pct']:+.2f}%)" for k, v in kor_snap.items()
    )
    header = (
        f"📊 *AI 아침 브리핑* — {date.today().strftime('%Y년 %m월 %d일')}\n\n"
        f"🇺🇸 *미국 시장*\n{us_lines}\n\n🇰🇷 *한국 시장*\n{kor_lines}"
    )
    try:
        httpx.post(f"{base}/sendMessage",
                   json={"chat_id": chat_id, "text": header, "parse_mode": "Markdown"},
                   timeout=15)
        if report_md:
            preview = report_md[:1000] + ("..." if len(report_md) > 1000 else "")
            httpx.post(f"{base}/sendMessage",
                       json={"chat_id": chat_id, "text": preview, "parse_mode": "Markdown"},
                       timeout=15)
        log.info("  텔레그램 발송 완료")
    except Exception as e:
        log.warning("  텔레그램 실패: %s", e)


if __name__ == "__main__":
    _setup_logging()
    run()
