"""미국 + 한국 종목 스크리닝 비교"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from data.cache_manager import load_df
from config.loader import load_config
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="종목 스크리닝", page_icon="🔍", layout="wide")
st_autorefresh(interval=300_000, key="screen_refresh")

CFG = load_config()

st.title("🔍 AI 종목 스크리닝")

# ── 사이드바 — 파라미터 ────────────────────────────────────────
with st.sidebar:
    st.subheader("🇺🇸 미국 필터")
    us_min_vol  = st.number_input("최소 평균 거래량", value=500_000, step=100_000)
    us_min_rsi  = st.slider("RSI 최솟값", 10, 50, 30)
    us_max_rsi  = st.slider("RSI 최댓값", 50, 90, 75)
    us_top_n    = st.slider("표시 종목 수 (미국)", 5, 50, 20)

    st.divider()
    st.subheader("🇰🇷 한국 필터")
    kor_min_cap  = st.number_input("최소 시가총액 (억원)", value=300, step=100)
    kor_min_vol  = st.number_input("최소 거래량", value=50_000, step=10_000)
    kor_min_price = st.number_input("최소 주가 (원)", value=1_000, step=500)
    kor_top_n    = st.slider("표시 종목 수 (한국)", 5, 50, 20)

    run_btn = st.button("🔄 필터 재적용", use_container_width=True)

# ── 스크리닝 실행 ─────────────────────────────────────────────
if run_btn:
    from analysis.us_screener import (
        USFilterConfig, filter_stocks as us_filter, score_stocks as us_score
    )
    from analysis.kor_screener import (
        KorFilterConfig, filter_stocks as kor_filter, score_stocks as kor_score
    )
    from data.cache_manager import save_df

    us_raw = load_df("us_stocks")
    if us_raw is not None and not us_raw.empty:
        cfg = USFilterConfig(min_avg_volume=us_min_vol, min_rsi=us_min_rsi, max_rsi=us_max_rsi)
        us_result = us_score(us_filter(us_raw, cfg))
        save_df("us_screening_result", us_result)
        st.toast(f"미국 스크리닝 완료 ({len(us_result)}개)", icon="🇺🇸")

    kor_raw = load_df("kor_market_ohlcv")
    if kor_raw is not None and not kor_raw.empty:
        cfg = KorFilterConfig(
            min_market_cap_bil=kor_min_cap,
            min_volume=kor_min_vol,
            min_price=kor_min_price,
        )
        kor_result = kor_score(kor_filter(kor_raw, cfg))
        save_df("kor_screening_result", kor_result)
        st.toast(f"한국 스크리닝 완료 ({len(kor_result)}개)", icon="🇰🇷")

    st.rerun()

# ── 결과 표시 ─────────────────────────────────────────────────
us_result  = load_df("us_screening_result")
kor_result = load_df("kor_screening_result")

col_us, col_kr = st.columns(2)

with col_us:
    st.subheader(f"🇺🇸 미국 TOP {us_top_n}")
    if us_result is not None and not us_result.empty:
        top = us_result.head(us_top_n)

        # 레이더 차트 — 상위 5개
        if len(top) >= 3:
            score_cols = [c for c in ["score_momentum","score_technical","score_fundamental","score_volume"] if c in top.columns]
            if score_cols:
                fig = go.Figure()
                for _, row in top.head(5).iterrows():
                    fig.add_trace(go.Scatterpolar(
                        r=[row[c] for c in score_cols],
                        theta=[c.replace("score_","").title() for c in score_cols],
                        name=row.get("ticker",""),
                        fill="toself",
                    ))
                fig.update_layout(
                    polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
                    title="상위 5종목 점수 비교",
                    height=350,
                )
                st.plotly_chart(fig, use_container_width=True)

        # 테이블
        show = [c for c in ["ticker","close","ret_5d","rsi_14","score_total"] if c in top.columns]
        df_show = top[show].copy()
        if "ret_5d" in df_show.columns:
            df_show["ret_5d"] = (df_show["ret_5d"]*100).round(2).astype(str)+"%"
        if "score_total" in df_show.columns:
            df_show["score_total"] = df_show["score_total"].round(3)
        st.dataframe(df_show, use_container_width=True, hide_index=True, height=400)
    else:
        st.info("미국 스크리닝 결과 없음")

with col_kr:
    st.subheader(f"🇰🇷 한국 TOP {kor_top_n}")
    if kor_result is not None and not kor_result.empty:
        top = kor_result.head(kor_top_n)

        # 점수 막대
        name_col = next((c for c in ("종목명","name") if c in top.columns), "code")
        if name_col in top.columns and "score_total" in top.columns:
            fig = px.bar(
                top.head(15), x=name_col, y="score_total",
                color="score_total",
                color_continuous_scale="Oranges",
                height=350,
                title="점수 막대 (상위 15)",
            )
            fig.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

        show = [c for c in ["code","종목명","market","종가","등락률","score_total"] if c in top.columns]
        df_show = top[show].copy()
        if "score_total" in df_show.columns:
            df_show["score_total"] = df_show["score_total"].round(3)
        st.dataframe(df_show, use_container_width=True, hide_index=True, height=400)
    else:
        st.info("한국 스크리닝 결과 없음")
