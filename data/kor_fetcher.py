"""한국 주식 데이터 수집 (pykrx 1.2.x 실제 API 기준)"""
from __future__ import annotations

import logging
from datetime import date, timedelta

import pandas as pd
from pykrx import stock as krx

log = logging.getLogger(__name__)

INDEX_MAP = {"KOSPI": "1001", "KOSDAQ": "2001"}


def _ds(d: date) -> str:
    return d.strftime("%Y%m%d")


def _prev_trading_day(d: date, lookback: int = 7) -> date:
    """가장 최근 거래일 반환 (주말·공휴일 건너뜀)."""
    for i in range(1, lookback + 1):
        candidate = d - timedelta(days=i)
        if candidate.weekday() < 5:
            return candidate
    return d - timedelta(days=1)


def _safe_date() -> str:
    """오늘이 장 마감 전이면 전일 날짜 사용."""
    today = date.today()
    if today.weekday() >= 5:
        return _ds(_prev_trading_day(today))
    return _ds(today)


def fetch_index_snapshot() -> dict:
    """KOSPI·KOSDAQ 최근 스냅샷."""
    end   = _safe_date()
    start = _ds(date.today() - timedelta(days=7))
    result = {}
    for name, ticker in INDEX_MAP.items():
        try:
            df = krx.get_index_ohlcv_by_date(start, end, ticker)
            if df is None or df.empty:
                continue
            df = df.dropna(subset=["종가"])
            if len(df) < 2:
                continue
            close = float(df["종가"].iloc[-1])
            prev  = float(df["종가"].iloc[-2])
            result[name] = {
                "close":      close,
                "change_pct": round((close - prev) / prev * 100, 2) if prev else 0,
                "volume":     int(df["거래량"].iloc[-1]) if "거래량" in df.columns else 0,
            }
        except Exception as e:
            log.warning("지수 수집 실패 %s: %s", name, e)
    return result


def fetch_index_history(days: int = 30) -> pd.DataFrame:
    """KOSPI·KOSDAQ 지수 히스토리."""
    end   = _safe_date()
    start = _ds(date.today() - timedelta(days=days + 10))
    frames = {}
    for name, ticker in INDEX_MAP.items():
        try:
            df = krx.get_index_ohlcv_by_date(start, end, ticker)
            if df is not None and not df.empty and "종가" in df.columns:
                frames[name] = df["종가"].rename(name)
        except Exception as e:
            log.warning("지수 히스토리 실패 %s: %s", name, e)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames.values(), axis=1)


def fetch_market_ohlcv(target_date: date | None = None) -> pd.DataFrame:
    """당일 전 종목 OHLCV + 시가총액 (pykrx: get_market_ohlcv_by_ticker)."""
    d    = target_date or date.today()
    dstr = _safe_date() if target_date is None else _ds(d)
    frames = []
    for market in ("KOSPI", "KOSDAQ"):
        try:
            df = krx.get_market_ohlcv_by_ticker(dstr, market=market)
            if df is None or df.empty:
                continue
            df = df.reset_index()
            df["market"] = market
            # 시가총액 병합
            try:
                cap_df = krx.get_market_cap_by_ticker(dstr, market=market)
                if cap_df is not None and not cap_df.empty:
                    cap_df = cap_df.reset_index()[["티커", "시가총액"]]
                    cap_df.columns = ["티커", "시가총액"]
                    ticker_col = df.columns[0]  # 보통 '티커'
                    df = df.merge(cap_df, left_on=ticker_col, right_on="티커", how="left")
            except Exception:
                pass
            frames.append(df)
        except Exception as e:
            log.warning("OHLCV 수집 실패 %s: %s", market, e)
    if not frames:
        return pd.DataFrame()
    result = pd.concat(frames, ignore_index=True)
    return result


def fetch_investor_flow(target_date: date | None = None, market: str = "KOSPI") -> pd.DataFrame:
    """외국인 순매수 (get_market_net_purchases_of_equities)."""
    d    = target_date or date.today()
    dstr = _safe_date() if target_date is None else _ds(d)
    try:
        # investor='외국인' 이 default
        df = krx.get_market_net_purchases_of_equities(dstr, dstr, market)
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.reset_index()
        return df
    except Exception as e:
        log.warning("수급 조회 실패 %s: %s", market, e)
        return pd.DataFrame()


def fetch_foreign_top(target_date: date | None = None, market: str = "KOSPI", top_n: int = 20) -> pd.DataFrame:
    """외국인 순매수 상위."""
    df = fetch_investor_flow(target_date, market)
    if df.empty:
        return df
    net_col = next((c for c in df.columns if "순매수" in c or "매수" in c), None)
    if not net_col:
        return df
    return df.nlargest(top_n, net_col)


def fetch_limit_stocks(target_date: date | None = None) -> dict:
    """상한가·하한가 종목 코드 목록."""
    dstr = _safe_date() if target_date is None else _ds(target_date or date.today())
    result: dict = {"upper": [], "lower": []}
    for market in ("KOSPI", "KOSDAQ"):
        try:
            df = krx.get_market_ohlcv_by_ticker(dstr, market=market)
            if df is None or df.empty:
                continue
            if "등락률" in df.columns:
                result["upper"] += df[df["등락률"] >= 29.5].index.tolist()
                result["lower"] += df[df["등락률"] <= -29.5].index.tolist()
        except Exception:
            pass
    return result
