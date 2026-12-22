"""Streamlit Interactive Dashboard for AI Air Doctor."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.agent.planner import AirDoctorAgent
from src.models.feature_engineering import build_features, generate_taiwan_aq_dataset
from src.models.forecaster import GBDTForecaster
from src.tools.user_profile import UserProfileStore


@st.cache_resource
def load_agent() -> AirDoctorAgent:
    df = generate_taiwan_aq_dataset(start="2025-01-01", end="2025-03-31 23:00:00")
    X, y = build_features(df, target_horizon=24)
    model = GBDTForecaster(max_iter=80).fit(X, y)
    return AirDoctorAgent(forecaster=model)


def main() -> None:
    st.set_page_config(page_title="AI Air Doctor — 領域智慧空品健康代理人", page_icon="🌫️", layout="wide")
    st.title("🌫️ AI Air Doctor: 領域智慧空品健康代理人")
    st.caption("結合多源 IoT 感測、24h 時序預測 (GBDT/LSTM + SHAP)、WHO/AQI RAG 與安全護欄")

    agent = load_agent()
    store = UserProfileStore()
    profiles = store.list_profiles()

    with st.sidebar:
        st.header("👤 個人健康檔案 (SQLite)")
        profile_map = {f"{p.name} ({p.medical_condition})": p.user_id for p in profiles}
        selected_label = st.selectbox("選擇使用者檔案", list(profile_map.keys()))
        selected_uid = profile_map[selected_label]
        use_live = st.checkbox("嘗試連線環境部即時 OpenAPI", value=False)
        st.info("未連線時自動啟用本機測站基準與 SQLite 快取降級模式。")

    default_q = "我有慢性氣喘，明天早上 7 點想去大安森林公園跑步，可以嗎？"
    query = st.text_input("💬 請輸入您的空氣品質與健康諮詢問題：", value=default_q)

    if st.button("執行 AI Air Doctor 分析", type="primary") or query:
        res = agent.run(query=query, user_id=selected_uid, use_live_api=use_live)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("目標地點", res.location)
        c2.metric("PM2.5 濃度", f"{res.pm25_value:.1f} μg/m³", res.mode)
        c3.metric("活動暴露劑量", f"{res.effective_dose:.1f}")
        c4.metric("健康風險等級", res.risk_level, "Guardrail OK" if res.guardrail_passed else "Refined")

        st.markdown(res.advisory_text)

        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("📈 未來 24 小時 PM2.5 趨勢預測")
            fc_df = pd.DataFrame(res.forecast_series).set_index("hour")
            st.line_chart(fc_df)

        with col_right:
            st.subheader("🔍 大氣氣象成因歸因 (SHAP-style)")
            attr_df = pd.DataFrame(res.attributions)[["label", "value", "contribution_ugm3"]]
            attr_df.columns = ["氣象/前驅因子", "當前數值", "PM2.5 貢獻 (μg/m³)"]
            st.dataframe(attr_df, use_container_width=True)


if __name__ == "__main__":
    main()
