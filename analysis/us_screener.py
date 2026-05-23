"""미국 주식 스크리닝 — 필터 + 점수"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class USFilterConfig:
    min_avg_volume: int   = 1_000_000
    max_per:        float = 60.0
    min_rsi:        float = 30.0
    max_rsi:        float = 75.0
    min_market_cap: int   = 5_000_000_000   # $5B


@dataclass
class USScoringWeights:
    momentum:    float = 0.35
    technical:   float = 0.30
    fundamental: float = 0.20
    volume:      float = 0.15

    def __post_init__(self):
        total = self.momentum + self.technical + self.fundamental + self.volume
        assert abs(total - 1.0) < 1e-6


def _rank_norm(series: pd.Series) -> pd.Series:
    return series.rank(pct=True, na_option="bottom").fillna(0)


def filter_stocks(df: pd.DataFrame, cfg: USFilterConfig | None = None) -> pd.DataFrame:
    cfg = cfg or USFilterConfig()
    mask = (
        (df.get("avg_volume", pd.Series(0, index=df.index)) >= cfg.min_avg_volume)
        & (df.get("rsi_14", pd.Series(50, index=df.index)) >= cfg.min_rsi)
        & (df.get("rsi_14", pd.Series(50, index=df.index)) <= cfg.max_rsi)
    )
    if "per" in df.columns:
        mask &= (df["per"] <= cfg.max_per) | (df["per"] == 0)
    return df[mask].copy()


def score_stocks(df: pd.DataFrame, w: USScoringWeights | None = None) -> pd.DataFrame:
    w   = w or USScoringWeights()
    df  = df.copy()

    # 모멘텀
    mom = (
        _rank_norm(df.get("ret_5d",  pd.Series(0, index=df.index))) * 0.5
        + _rank_norm(df.get("ret_20d", pd.Series(0, index=df.index))) * 0.3
        + _rank_norm(df.get("ret_1d",  pd.Series(0, index=df.index))) * 0.2
    )
    df["score_momentum"] = mom

    # 기술적
    rsi       = df.get("rsi_14", pd.Series(50, index=df.index))
    rsi_score = (1 - abs(rsi - 55) / 45).clip(0, 1)
    df["score_technical"] = rsi_score * 0.7 + _rank_norm(df.get("vol_ratio", pd.Series(1, index=df.index))) * 0.3

    # 펀더멘털
    df["score_fundamental"] = _rank_norm(-df.get("per", pd.Series(30, index=df.index)).replace(0, np.nan).fillna(30))

    # 거래량
    df["score_volume"] = _rank_norm(df.get("avg_volume", pd.Series(0, index=df.index)))

    df["score_total"] = (
        df["score_momentum"]    * w.momentum
        + df["score_technical"] * w.technical
        + df["score_fundamental"] * w.fundamental
        + df["score_volume"]    * w.volume
    )

    return df.sort_values("score_total", ascending=False).reset_index(drop=True)
