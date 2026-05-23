"""미국 + 한국 시장 종합 차트"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

from data.cache_manager import load_df, load_json
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="시장 종합 뷰", page_icon="🌐", layout="wide")
st_autorefresh(interval=300_000, key="overview_refresh")

st.title("🌐 글로벌 시장 종합 뷰")

# ── 지수 히스토리 차트 ────────────────────────────────────────
tab_us, tab_kr = st.tabs(["🇺🇸 미국 지수", "🇰🇷 한국 지수"])

with tab_us:
    # yfinance 데이터에서 직접 그리기
    from data.us_fetcher import fetch_indices
    @st.cache_data(ttl=300)
    def _us_idx():
        return fetch_indices(days=60)

    us_idx = _us_idx()
    if not us_idx.empty:
        fig = go.Figure()
        for col in us_idx.columns:
            normalized = us_idx[col] / us_idx[col].iloc[0] * 100
            fig.add_trace(go.Scatter(x=normalized.index, y=normalized, name=col, mode="lines"))
        fig.update_layout(
            title="미국 지수 정규화 (기준=100)",
            yaxis_title="정규화 지수",
            height=450,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("미국 지수 데이터 없음")

with tab_kr:
    kor_hist = load_df("kor_index_history")
    if kor_hist is not None and not kor_hist.empty:
        fig = go.Figure()
        for col in kor_hist.columns:
            normalized = kor_hist[col] / kor_hist[col].dropna().iloc[0] * 100
            fig.add_trace(go.Scatter(x=normalized.index, y=normalized, name=col, mode="lines"))
        fig.update_layout(
            title="한국 지수 정규화 (기준=100)",
            yaxis_title="정규화 지수",
            height=450,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("한국 지수 데이터 없음")

st.divider()

# ── 섹터 히트맵 (미국) ────────────────────────────────────────
st.subheader("🇺🇸 미국 종목 수익률 (5일)")
us_stocks = load_df("us_stocks")
if us_stocks is not None and not us_stocks.empty and "ret_5d" in us_stocks.columns:
    top = us_stocks.head(40).copy()
    top["ret_5d_pct"] = (top["ret_5d"] * 100).round(2)
    color_max = max(abs(top["ret_5d_pct"].min()), abs(top["ret_5d_pct"].max()), 5)
    fig = px.bar(
        top,
        x="ticker",
        y="ret_5d_pct",
        color="ret_5d_pct",
        color_continuous_scale="RdYlGn",
        range_color=[-color_max, color_max],
        labels={"ret_5d_pct": "5일 수익률(%)"},
        height=350,
    )
    fig.update_layout(showlegend=False, xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── 한국 외국인 수급 ───────────────────────────────────────────
st.subheader("🇰🇷 한국 외국인 순매수 상위 20")
flow = load_df("kor_investor_kospi")
if flow is not None and not flow.empty:
    foreign_col = next((c for c in flow.columns if "외국인" in c), None)
    if foreign_col:
        top20 = flow.nlargest(20, foreign_col)[["code", foreign_col]].copy()
        top20[foreign_col] = top20[foreign_col].astype(float)
        fig = px.bar(
            top20, x="code", y=foreign_col,
            color=foreign_col,
            color_continuous_scale="RdYlGn",
            labels={foreign_col: "외국인 순매수"},
            height=350,
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("한국 수급 데이터 없음")
