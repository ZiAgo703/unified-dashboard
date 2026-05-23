"""한국 주식 스크리닝 — pykrx get_market_ohlcv_by_ticker 반환 컬럼 기준"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# pykrx get_market_ohlcv_by_ticker 컬럼: 시가 고가 저가 종가 거래량 거래대금 등락률
# get_market_cap_by_ticker 추가 컬럼: 시가총액 (원)


@dataclass
class KorFilterConfig:
    min_cap_bil:  float = 300.0   # 시가총액 300억 원 이상
    min_volume:   int   = 50_000
    min_price:    int   = 1_000
    min_chg_rate: float = -29.0   # 하한가(-30%) 제외
    max_chg_rate: float = 29.0    # 상한가(+30%) 제외


def _rank_norm(s: pd.Series) -> pd.Series:
    return s.rank(pct=True, na_option="bottom").fillna(0)


def filter_stocks(df: pd.DataFrame, cfg: KorFilterConfig | None = None) -> pd.DataFrame:
    cfg  = cfg or KorFilterConfig()
    mask = pd.Series(True, index=df.index)

    # 종가 필터
    price_col = next((c for c in ("종가", "close") if c in df.columns), None)
    if price_col:
        mask &= df[price_col].fillna(0) >= cfg.min_price

    # 거래량 필터
    vol_col = next((c for c in ("거래량", "volume") if c in df.columns), None)
    if vol_col:
        mask &= df[vol_col].fillna(0) >= cfg.min_volume

    # 시가총액 필터 (원 단위 → 억 단위 변환)
    cap_col = next((c for c in ("시가총액",) if c in df.columns), None)
    if cap_col:
        cap_bil = df[cap_col].fillna(0) / 1e8
        mask &= cap_bil >= cfg.min_cap_bil

    # 상한가·하한가 제외
    chg_col = next((c for c in ("등락률",) if c in df.columns), None)
    if chg_col:
        mask &= df[chg_col].fillna(0).between(cfg.min_chg_rate, cfg.max_chg_rate)

    return df[mask].copy()


def score_stocks(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    price_col = next((c for c in ("종가", "close") if c in df.columns), None)
    vol_col   = next((c for c in ("거래량", "volume") if c in df.columns), None)
    chg_col   = next((c for c in ("등락률",) if c in df.columns), None)

    # 모멘텀 — 등락률 기반 (단기)
    if chg_col:
        df["score_momentum"] = _rank_norm(df[chg_col].fillna(0))
    else:
        df["score_momentum"] = 0.5

    # 거래량 활성도
    if vol_col:
        df["score_volume"] = _rank_norm(df[vol_col].fillna(0))
    else:
        df["score_volume"] = 0.5

    # 외국인 수급 (merge 후 있으면 사용)
    net_col = next((c for c in df.columns if "순매수" in c or ("외국인" in c and "수" in c)), None)
    if net_col:
        df["score_investor"] = _rank_norm(df[net_col].fillna(0))
    else:
        df["score_investor"] = 0.5

    df["score_total"] = (
        df["score_momentum"]  * 0.40
        + df["score_volume"]  * 0.35
        + df["score_investor"] * 0.25
    )

    return df.sort_values("score_total", ascending=False).reset_index(drop=True)
