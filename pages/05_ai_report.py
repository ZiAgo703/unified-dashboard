"""AI 아침 브리핑 — 전체 리포트 + 실시간 스트리밍 생성"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

from data.cache_manager import load_json, load_df, save_json
from analysis.ai_reporter import AIReporter
from config.loader import load_config

st.set_page_config(page_title="AI 리포트", page_icon="🤖", layout="wide")

CFG = load_config()

reporter = AIReporter(CFG["ollama"]["base_url"], CFG["ollama"]["model"])

st.title("🤖 AI 아침 브리핑")

# ── 상단 상태 표시 ────────────────────────────────────────────
if reporter.is_available():
    st.success(f"Ollama 연결됨 — 모델: `{CFG['ollama']['model']}`")
else:
    st.error("Ollama 미접속. `ollama serve` 실행 후 새로고침하세요.")

# ── 저장된 리포트 표시 ────────────────────────────────────────
report = load_json("morning_report")
if report:
    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader(f"📄 {report.get('date', '')} 아침 브리핑")
    with col2:
        st.caption(f"생성: {report.get('generated_at', '')[:19].replace('T',' ')}")

    st.markdown(report.get("content", "리포트 내용 없음"))
    st.divider()

# ── 새 리포트 생성 ────────────────────────────────────────────
st.subheader("🔄 새 리포트 생성")

with st.expander("생성 옵션", expanded=not bool(report)):
    extra_prompt = st.text_area(
        "추가 지시사항 (선택)",
        placeholder="예: 반도체 섹터를 특히 자세히 분석해주세요",
        height=80,
    )
    col_a, col_b = st.columns(2)
    stream_mode = col_a.checkbox("스트리밍 출력", value=True)
    gen_btn     = col_b.button("🤖 리포트 생성", type="primary", use_container_width=True)

if gen_btn:
    if not reporter.is_available():
        st.error("Ollama가 실행중이지 않습니다.")
    else:
        us_snap   = load_json("us_index_snapshot") or {}
        kor_snap  = load_json("kor_index_snapshot") or {}
        us_res    = load_df("us_screening_result")
        kor_res   = load_df("kor_screening_result")

        us_picks  = us_res.head(10).to_dict("records") if us_res is not None and not us_res.empty else []
        kor_picks = kor_res.head(10).to_dict("records") if kor_res is not None and not kor_res.empty else []

        prompt = reporter.build_morning_prompt(us_snap, kor_snap, us_picks, kor_picks)
        if extra_prompt:
            prompt += f"\n\n## 추가 요청\n{extra_prompt}"

        if stream_mode:
            st.subheader("생성 중...")
            output_area = st.empty()
            full_text   = ""
            with st.spinner("AI 분석 중..."):
                for chunk in reporter.stream(prompt):
                    full_text += chunk
                    output_area.markdown(full_text + "▌")
            output_area.markdown(full_text)
        else:
            with st.spinner("AI 분석 중... (1~2분 소요)"):
                full_text = reporter.generate(prompt)
            st.markdown(full_text)

        # 저장
        from datetime import date, datetime
        save_json("morning_report", {
            "date":         str(date.today()),
            "generated_at": datetime.now().isoformat(),
            "content":      full_text,
        })
        st.success("리포트 저장 완료!")
        st.rerun()
