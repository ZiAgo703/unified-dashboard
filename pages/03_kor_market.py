"""한국 시장 상세 분석"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from data.cache_manager import load_df, load_json
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="한국 시장", page_icon="🇰🇷", layout="wide")
st_autorefresh(interval=300_000, key="kor_refresh")

st.title("🇰🇷 한국 시장 분석")

# ── 지수 스냅샷 ───────────────────────────────────────────────
kor_snap = load_json("kor_index_snapshot") or {}
limits   = load_json("kor_limits") or {}

if kor_snap:
    cols = st.columns(len(kor_snap) + 2)
    for i, (name, d) in enumerate(kor_snap.items()):
        cols[i].metric(name, f"{d['close']:,.2f}", f"{d['change_pct']:+.2f}%")
    cols[len(kor_snap)].metric("🚀 상한가", len(limits.get("upper", [])))
    cols[len(kor_snap)+1].metric("📉 하한가", len(limits.get("lower", [])))

st.divider()

# ── KOSPI·KOSDAQ 지수 차트 ────────────────────────────────────
kor_hist = load_df("kor_index_history")
if kor_hist is not None and not kor_hist.empty:
    fig = go.Figure()
    colors = {"KOSPI": "#1f77b4", "KOSDAQ": "#ff7f0e"}
    for col in kor_hist.columns:
        fig.add_trace(go.Scatter(
            x=kor_hist.index, y=kor_hist[col],
            name=col, mode="lines",
            line=dict(color=colors.get(col, "#2ca02c"), width=2),
        ))
    fig.update_layout(
        title="KOSPI · KOSDAQ 지수 (30일)",
        height=350, yaxis_title="지수",
        legend=dict(orientation="h", y=1.1),
    )
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── 탭 ──────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["🏆 스크리닝 결과", "🌏 외국인 수급", "🏢 기관 수급", "📊 시장 OHLCV"])

with tab1:
    kor_res = load_df("kor_screening_result")
    if kor_res is not None and not kor_res.empty:
        top20     = kor_res.head(20)
        name_col  = next((c for c in ("종목명", "name") if c in top20.columns), None)
        label_col = name_col or "code"
        fig = px.bar(
            top20, x=label_col, y="score_total",
            color="score_total",
            color_continuous_scale="Oranges",
            title="한국 AI 선별 TOP 20",
            height=400,
        )
        fig.update_layout(xaxis_tickangle=-45, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        show_cols = [c for c in ["code", "종목명", "market", "종가", "등락률", "거래량", "score_total"] if c in top20.columns]
        st.dataframe(top20[show_cols], use_container_width=True, hide_index=True)
    else:
        st.info("스크리닝 결과 없음")

with tab2:
    flow_k = load_df("kor_investor_kospi")
    flow_q = load_df("kor_investor_kosdaq")
    for label, flow in [("KOSPI", flow_k), ("KOSDAQ", flow_q)]:
        if flow is not None and not flow.empty:
            foreign_col = next((c for c in flow.columns if "외국인" in c), None)
            if foreign_col:
                st.subheader(f"{label} 외국인 순매수 상위 15")
                top15 = flow.nlargest(15, foreign_col)[["code", foreign_col]]
                fig = px.bar(
                    top15, x="code", y=foreign_col,
                    color=foreign_col, color_continuous_scale="RdYlGn",
                    height=300,
                )
                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

with tab3:
    for label, flow in [("KOSPI", load_df("kor_investor_kospi")), ("KOSDAQ", load_df("kor_investor_kosdaq"))]:
        if flow is not None and not flow.empty:
            inst_col = next((c for c in flow.columns if "기관" in c), None)
            if inst_col:
                st.subheader(f"{label} 기관 순매수 상위 15")
                top15 = flow.nlargest(15, inst_col)[["code", inst_col]]
                fig = px.bar(
                    top15, x="code", y=inst_col,
                    color=inst_col, color_continuous_scale="Blues",
                    height=300,
                )
                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

with tab4:
    ohlcv = load_df("kor_market_ohlcv")
    if ohlcv is not None and not ohlcv.empty:
        # 시장별 분포
        if "market" in ohlcv.columns and "등락률" in ohlcv.columns:
            fig = px.box(
                ohlcv, x="market", y="등락률",
                color="market",
                title="시장별 등락률 분포",
                height=350,
            )
            st.plotly_chart(fig, use_container_width=True)

        # 전체 테이블
        show_cols = [c for c in ["code","종목명","market","시가","고가","저가","종가","등락률","거래량"] if c in ohlcv.columns]
        st.dataframe(
            ohlcv[show_cols].sort_values("거래량", ascending=False).head(100),
            use_container_width=True, hide_index=True, height=400,
        )
    else:
        st.info("OHLCV 데이터 없음")
