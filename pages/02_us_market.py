"""미국 시장 상세 분석"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from data.cache_manager import load_df, load_json
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="미국 시장", page_icon="🇺🇸", layout="wide")
st_autorefresh(interval=300_000, key="us_refresh")

st.title("🇺🇸 미국 시장 분석")

# ── 지수 스냅샷 ───────────────────────────────────────────────
us_snap = load_json("us_index_snapshot") or {}
if us_snap:
    cols = st.columns(len(us_snap))
    for i, (name, d) in enumerate(us_snap.items()):
        change = d.get("change_pct", 0)
        cols[i].metric(name, f"{d['price']:,.2f}", f"{change:+.2f}%",
                       delta_color="normal" if name != "VIX" else "inverse")

st.divider()

# ── 종목 데이터 테이블 ────────────────────────────────────────
us_stocks = load_df("us_stocks")
us_info   = load_df("us_ticker_info")

if us_stocks is not None and not us_stocks.empty:
    # 펀더멘털 병합
    if us_info is not None and not us_info.empty:
        merged = us_stocks.merge(us_info[["ticker","name","sector","per"]], on="ticker", how="left")
    else:
        merged = us_stocks.copy()
        merged["sector"] = ""

    tab1, tab2, tab3 = st.tabs(["📊 전체 종목", "🏆 스크리닝 결과", "📈 RSI 분포"])

    with tab1:
        show = merged.copy()
        for c in ("ret_1d", "ret_5d", "ret_20d"):
            if c in show.columns:
                show[c] = (show[c] * 100).round(2).astype(str) + "%"
        st.dataframe(show, use_container_width=True, hide_index=True, height=500)

    with tab2:
        result = load_df("us_screening_result")
        if result is not None and not result.empty:
            # 색상 강조 바 차트
            top20 = result.head(20)
            fig   = px.bar(
                top20, x="ticker", y="score_total",
                color="score_total",
                color_continuous_scale="Blues",
                text="ticker",
                height=400,
                labels={"score_total": "AI 점수"},
                title="미국 AI 선별 TOP 20",
            )
            fig.update_traces(textposition="outside")
            fig.update_layout(showlegend=False, xaxis_tickangle=-30)
            st.plotly_chart(fig, use_container_width=True)

            # 상세 테이블
            cols_show = [c for c in ["ticker","close","ret_1d","ret_5d","ret_20d","rsi_14","score_total"] if c in result.columns]
            display   = result.head(20)[cols_show].copy()
            for c in ("ret_1d", "ret_5d", "ret_20d"):
                if c in display.columns:
                    display[c] = (display[c] * 100).round(2).astype(str) + "%"
            st.dataframe(display, use_container_width=True, hide_index=True)
        else:
            st.info("스크리닝 결과 없음 — 홈에서 분석을 실행해주세요")

    with tab3:
        if "rsi_14" in merged.columns:
            fig = px.histogram(
                merged.dropna(subset=["rsi_14"]),
                x="rsi_14", nbins=30,
                title="RSI-14 분포",
                color_discrete_sequence=["#636EFA"],
            )
            fig.add_vline(x=30, line_dash="dash", line_color="green", annotation_text="과매도(30)")
            fig.add_vline(x=70, line_dash="dash", line_color="red",   annotation_text="과매수(70)")
            st.plotly_chart(fig, use_container_width=True)

        # RSI 산포도 (RSI vs 5일 수익률)
        if "rsi_14" in merged.columns and "ret_5d" in merged.columns:
            scatter_df = merged.dropna(subset=["rsi_14","ret_5d"]).copy()
            scatter_df["ret_5d_pct"] = scatter_df["ret_5d"] * 100
            fig2 = px.scatter(
                scatter_df, x="rsi_14", y="ret_5d_pct",
                text="ticker" if "ticker" in scatter_df.columns else None,
                title="RSI vs 5일 수익률",
                labels={"rsi_14": "RSI-14", "ret_5d_pct": "5일 수익률(%)"},
                color="ret_5d_pct",
                color_continuous_scale="RdYlGn",
            )
            fig2.update_traces(textposition="top center")
            st.plotly_chart(fig2, use_container_width=True)
else:
    st.info("미국 종목 데이터 없음 — 홈에서 '지금 분석 실행'을 눌러주세요")
