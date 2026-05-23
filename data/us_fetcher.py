"""미국 주식 데이터 수집 (yfinance)"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import List

import pandas as pd
import yfinance as yf

log = logging.getLogger(__name__)

SP500_TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "GOOG", "BRK-B", "LLY", "JPM",
    "V", "UNH", "XOM", "TSLA", "MA", "PG", "AVGO", "HD", "COST", "CVX",
    "MRK", "ABBV", "KO", "PEP", "ADBE", "BAC", "WMT", "MCD", "AMD", "CRM",
    "NFLX", "TMO", "ACN", "LIN", "CSCO", "DHR", "ABT", "TXN", "NKE", "INTC",
    "MS", "NEE", "PM", "RTX", "AMGN", "QCOM", "BMY", "UPS", "HON", "CAT",
]

INDEX_TICKERS = {
    "S&P500": "^GSPC",
    "NASDAQ": "^IXIC",
    "다우존스": "^DJI",
    "VIX": "^VIX",
}


def fetch_indices(days: int = 30) -> pd.DataFrame:
    """주요 지수 히스토리."""
    end   = date.today()
    start = end - timedelta(days=days)
    frames = {}
    for name, ticker in INDEX_TICKERS.items():
        try:
            df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)
            if not df.empty:
                frames[name] = df["Close"].rename(name)
        except Exception as e:
            log.warning("지수 수집 실패", ticker=ticker, error=str(e))
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames.values(), axis=1)


def fetch_index_snapshot() -> dict:
    """지수 당일 스냅샷 (현재가 + 등락률)."""
    result = {}
    for name, ticker in INDEX_TICKERS.items():
        try:
            info = yf.Ticker(ticker).fast_info
            price  = getattr(info, "last_price", None) or getattr(info, "regular_market_price", 0)
            prev   = getattr(info, "previous_close", price)
            change = (price - prev) / prev * 100 if prev else 0
            result[name] = {"price": round(price, 2), "change_pct": round(change, 2)}
        except Exception:
            result[name] = {"price": 0, "change_pct": 0}
    return result


def fetch_stock_data(tickers: List[str] | None = None, days: int = 30) -> pd.DataFrame:
    """S&P500 상위 종목 OHLCV + 기술적 지표."""
    tickers = tickers or SP500_TICKERS
    end   = date.today()
    start = end - timedelta(days=days + 10)

    try:
        raw = yf.download(tickers, start=start, end=end, progress=False, auto_adjust=True, group_by="ticker")
    except Exception as e:
        log.error("종목 수집 실패", error=str(e))
        return pd.DataFrame()

    rows = []
    for ticker in tickers:
        try:
            if len(tickers) == 1:
                df = raw
            else:
                df = raw[ticker] if ticker in raw.columns.get_level_values(0) else pd.DataFrame()
            if df.empty or len(df) < 5:
                continue

            close  = df["Close"]
            volume = df["Volume"]

            # 수익률
            ret_1d  = float(close.pct_change(1).iloc[-1])
            ret_5d  = float(close.pct_change(5).iloc[-1])
            ret_20d = float(close.pct_change(20).iloc[-1]) if len(close) >= 20 else 0.0

            # RSI-14
            delta = close.diff()
            gain  = delta.clip(lower=0).rolling(14).mean()
            loss  = (-delta.clip(upper=0)).rolling(14).mean()
            rs    = gain / loss.replace(0, float("nan"))
            rsi   = float((100 - 100 / (1 + rs)).iloc[-1])

            # 거래량 비율
            vol_ratio = float(volume.iloc[-1] / volume.rolling(20).mean().iloc[-1]) if len(volume) >= 20 else 1.0

            rows.append({
                "ticker":    ticker,
                "close":     round(float(close.iloc[-1]), 2),
                "ret_1d":    round(ret_1d, 4),
                "ret_5d":    round(ret_5d, 4),
                "ret_20d":   round(ret_20d, 4),
                "rsi_14":    round(rsi, 1),
                "vol_ratio": round(vol_ratio, 2),
                "avg_volume": int(volume.rolling(20).mean().iloc[-1]),
            })
        except Exception as e:
            log.warning("종목 처리 실패", ticker=ticker, error=str(e))

    return pd.DataFrame(rows)


def fetch_ticker_info(tickers: List[str] | None = None) -> pd.DataFrame:
    """섹터·PER·시가총액 등 펀더멘털."""
    tickers = tickers or SP500_TICKERS[:30]
    rows = []
    for ticker in tickers:
        try:
            info = yf.Ticker(ticker).info
            rows.append({
                "ticker":      ticker,
                "name":        info.get("shortName", ticker),
                "sector":      info.get("sector", ""),
                "per":         info.get("forwardPE") or info.get("trailingPE") or 0,
                "market_cap":  info.get("marketCap", 0),
                "roe":         (info.get("returnOnEquity") or 0) * 100,
            })
        except Exception:
            pass
    return pd.DataFrame(rows)
