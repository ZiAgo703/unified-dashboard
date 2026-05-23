"""통합 AI 주식 분석 대시보드 — 메인 홈"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

st.set_page_config(
    page_title="AI 주식 분석 대시보드",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 설정 로드 ──────────────────────────────────────────────────
@st.cache_resource
def load_cfg():
    from config.loader import load_config
    return load_config()

CFG = load_cfg()

# ── 자동 새로고침 ───────────────────────────────────────────────
from streamlit_autorefresh import st_autorefresh
st_autorefresh(interval=CFG["dashboard"]["auto_refresh_seconds"] * 1000, key="home_refresh")

# ── 사이드바 ───────────────────────────────────────────────────
with st.sidebar:
    st.title("📈 AI 주식 분석")
    st.caption("미국 + 한국 통합 대시보드")
    st.divider()

    # Ollama 상태
    from analysis.ai_reporter import AIReporter
    reporter = AIReporter(CFG["ollama"]["base_url"], CFG["ollama"]["model"])
    ollama_ok = reporter.is_available()
    if ollama_ok:
        st.success(f"🟢 Ollama 연결됨\n`{CFG['ollama']['model']}`")
    else:
        st.error("🔴 Ollama 미접속")

    st.divider()

    from data.cache_manager import load_timestamp
    st.markdown("**마지막 데이터 업데이트**")
    st.caption(f"🇺🇸 미국: {load_timestamp('us_data')[:19].replace('T',' ')}")
    st.caption(f"🇰🇷 한국: {load_timestamp('kor_data')[:19].replace('T',' ')}")

    st.divider()
    if st.button("🔄 지금 분석 실행", use_container_width=True):
        with st.spinner("분석 중... (1~3분 소요)"):
            from scheduler.morning_runner import run
            run()
        st.success("분석 완료!")
        st.rerun()

    st.divider()
    st.caption(f"자동 새로고침: {CFG['dashboard']['auto_refresh_seconds']}초")

# ── 메인 콘텐츠 ────────────────────────────────────────────────
st.title("📈 AI 주식 분석 대시보드")
st.caption("미국 · 한국 시장 종합 뷰 | 매일 오전 8시 자동 업데이트")

from data.cache_manager import load_json
import pandas as pd
from datetime import date

us_snap  = load_json("us_index_snapshot") or {}
kor_snap = load_json("kor_index_snapshot") or {}

# ── 시장 지수 카드 ────────────────────────────────────────────
col_us, col_kr = st.columns(2)

with col_us:
    st.subheader("🇺🇸 미국 시장")
    if us_snap:
        cols = st.columns(len(us_snap))
        for i, (name, data) in enumerate(us_snap.items()):
            price  = data.get("price", 0)
            change = data.get("change_pct", 0)
            cols[i].metric(
                label=name,
                value=f"{price:,.2f}" if name != "VIX" else f"{price:.2f}",
                delta=f"{change:+.2f}%",
            )
    else:
        st.info("데이터 없음 — '지금 분석 실행' 버튼을 눌러주세요")

with col_kr:
    st.subheader("🇰🇷 한국 시장")
    if kor_snap:
        cols = st.columns(len(kor_snap))
        for i, (name, data) in enumerate(kor_snap.items()):
            close  = data.get("close", 0)
            change = data.get("change_pct", 0)
            cols[i].metric(
                label=name,
                value=f"{close:,.2f}",
                delta=f"{change:+.2f}%",
            )
    else:
        st.info("데이터 없음 — '지금 분석 실행' 버튼을 눌러주세요")

st.divider()

# ── 상한가/하한가 ─────────────────────────────────────────────
limits = load_json("kor_limits") or {}
if limits:
    c1, c2 = st.columns(2)
    c1.metric("🚀 한국 상한가 종목 수", len(limits.get("upper", [])))
    c2.metric("📉 한국 하한가 종목 수", len(limits.get("lower", [])))

st.divider()

# ── 오늘의 AI 선별 (미리보기) ─────────────────────────────────
c_us, c_kr = st.columns(2)

with c_us:
    st.subheader("🇺🇸 오늘의 미국 AI 선별 TOP 5")
    from data.cache_manager import load_df
    us_res = load_df("us_screening_result")
    if us_res is not None and not us_res.empty:
        cols_show = ["ticker", "close", "ret_5d", "rsi_14", "score_total"]
        cols_show = [c for c in cols_show if c in us_res.columns]
        top5 = us_res.head(5)[cols_show].copy()
        if "ret_5d" in top5.columns:
            top5["ret_5d"] = (top5["ret_5d"] * 100).round(1).astype(str) + "%"
        if "score_total" in top5.columns:
            top5["score_total"] = top5["score_total"].round(3)
        st.dataframe(top5, use_container_width=True, hide_index=True)
    else:
        st.info("스크리닝 결과 없음")

with c_kr:
    st.subheader("🇰🇷 오늘의 한국 AI 선별 TOP 5")
    kor_res = load_df("kor_screening_result")
    if kor_res is not None and not kor_res.empty:
        name_col = next((c for c in ("종목명", "name") if c in kor_res.columns), None)
        code_col = next((c for c in ("code",) if c in kor_res.columns), None)
        show_cols = [c for c in [code_col, name_col, "종가", "score_total"] if c and c in kor_res.columns]
        top5 = kor_res.head(5)[show_cols].copy()
        if "score_total" in top5.columns:
            top5["score_total"] = top5["score_total"].round(3)
        st.dataframe(top5, use_container_width=True, hide_index=True)
    else:
        st.info("스크리닝 결과 없음")

# ── AI 리포트 미리보기 ────────────────────────────────────────
st.divider()
report = load_json("morning_report")
if report:
    st.subheader("🤖 AI 아침 브리핑 미리보기")
    st.caption(f"생성: {report.get('generated_at', '')[:19].replace('T',' ')}")
    preview = report.get("content", "")[:600]
    st.markdown(preview + ("..." if len(report.get("content","")) > 600 else ""))
    st.page_link("pages/05_ai_report.py", label="전체 리포트 보기 →")
