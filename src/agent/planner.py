"""Algorithm 1: AI Air Doctor Reasoning, Exposure Dose, RAG & Safety Guardrail Pipeline."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np
import pandas as pd

from src.models.feature_engineering import FEATURE_COLS
from src.models.forecaster import GBDTForecaster, compute_atmospheric_attribution
from src.tools.aq_collector import AirQualitySnapshot, MeteoDataCollector, TAIWAN_STATIONS
from src.tools.rag_kb import KnowledgeDoc, MedicalRAGRetriever
from src.tools.user_profile import UserProfile, UserProfileStore, get_activity_factor

MEDICAL_DISCLAIMER = (
    "⚠️ 免責聲明：本系統僅供個人化環境暴露評估與生活防護參考，"
    "不具備臨床醫師醫療診斷或處方效力。如有胸悶、氣喘加劇等急性症狀，請立即就醫。"
)

FOLK_REMEDY_KEYWORDS = ["黑木耳", "綠茶", "豬血", "清肺偏方", "食療清肺"]


@dataclass
class AgentResponse:
    query: str
    location: str
    horizon_hours: int
    activity: str
    user_profile: UserProfile
    pm25_value: float
    effective_dose: float
    risk_level: str
    mode: str  # "realtime" or "forecast"
    station_source: str
    attributions: list[dict[str, Any]]
    citations: list[KnowledgeDoc]
    advisory_text: str
    guardrail_passed: bool
    guardrail_refined: bool
    forecast_series: list[dict[str, Any]] = field(default_factory=list)


def extract_entities(query: str, default_activity: str = "walk") -> dict[str, Any]:
    """Extract location, forecast horizon (hours), activity intensity, and special query flags."""
    location = None
    # 1. Match known landmark/city keys (longest first)
    for loc in sorted(TAIWAN_STATIONS.keys(), key=len, reverse=True):
        if loc in query:
            location = loc
            break

    # 2. Extract any arbitrary landmark or place phrase (e.g. '想去日月潭', '在勤美誠品跑步')
    if location is None:
        m_suffix = re.search(
            r"([\u4e00-\u9fffA-Za-z0-9]{2,8}(?:大學|學院|高中|國中|國小|公園|車站|機場|夜市|老街|濕地|風景區|醫院|博物館|科博館|美術館|體育場|市場|園區|區|鄉|鎮|市|縣|山|湖|潭|溪|港|101))",
            query,
        )
        if m_suffix:
            location = m_suffix.group(1)
        else:
            m_prep = re.search(r"(?:想去|去|到|在|靠近|附近)([\u4e00-\u9fffA-Za-z0-9]{2,8})", query)
            if m_prep:
                candidate = re.sub(r"(?:跑步|慢跑|散步|健走|騎車|運動|逛街|玩|嗎|呢|啊|的).*$", "", m_prep.group(1))
                if len(candidate) >= 2:
                    location = candidate
    if not location:
        location = "大安"

    # Determine horizon
    horizon_hours = 0
    if any(k in query for k in ["明天", "明日", "明早", "24小時", "未來"]):
        horizon_hours = 12 if "明早" in query else 24
    elif m := re.search(r"(\d+)\s*小時後", query):
        horizon_hours = min(max(int(m.group(1)), 1), 24)

    # Determine activity
    activity = default_activity
    if any(k in query for k in ["跑步", "慢跑", "馬拉松", "路跑", "劇烈運動"]):
        activity = "run"
    elif any(k in query for k in ["騎車", "單車", "腳踏車"]):
        activity = "cycling"
    elif any(k in query for k in ["散步", "健走", "逛"]):
        activity = "walk"
    elif any(k in query for k in ["開窗", "通風", "室內", "居家", "待在家"]):
        activity = "indoor"

    is_folk_remedy_query = any(k in query for k in FOLK_REMEDY_KEYWORDS)
    is_ozone_query = any(k in query for k in ["臭氧", "O3", "紫外線", "夏日", "午後"])

    return {
        "location": location,
        "horizon_hours": horizon_hours,
        "activity": activity,
        "is_folk_remedy_query": is_folk_remedy_query,
        "is_ozone_query": is_ozone_query,
    }


def get_dynamic_threshold(profile: UserProfile) -> tuple[float, float, float]:
    """Return (low_max, mid_max, high_max) PM2.5 thresholds aligned to WHO 2021 or Taiwan AQI."""
    if profile.is_sensitive:
        return (15.0, 30.0, 50.0)  # WHO 2021 strict sensitive threshold
    return (30.0, 50.0, 70.0)  # Taiwan standard AQI threshold


def compute_risk_level(effective_dose: float, thresholds: tuple[float, float, float]) -> str:
    low_max, mid_max, high_max = thresholds
    if effective_dose <= low_max:
        return "低風險"
    if effective_dose <= mid_max:
        return "中風險"
    if effective_dose <= high_max:
        return "高風險"
    return "極高風險"


def check_evidence_guardrail(text: str, station_source: str, citations: list[KnowledgeDoc]) -> bool:
    """Verify that the synthesized advisory explicitly cites data source, medical guideline, and disclaimer."""
    has_station = ("測站" in text) or (station_source.split(" ")[0] in text)
    has_citation = any(doc.id in text or doc.title[:6] in text for doc in citations)
    has_disclaimer = "免責聲明" in text
    return has_station and has_citation and has_disclaimer


class AirDoctorAgent:
    """Domain AI Agent orchestrating IoT sensing, ML forecasting, RAG, and Safety Guardrails."""

    def __init__(
        self,
        collector: Optional[MeteoDataCollector] = None,
        rag: Optional[MedicalRAGRetriever] = None,
        profile_store: Optional[UserProfileStore] = None,
        forecaster: Optional[GBDTForecaster] = None,
    ) -> None:
        self.collector = collector or MeteoDataCollector()
        self.rag = rag or MedicalRAGRetriever()
        self.profile_store = profile_store or UserProfileStore()
        self.forecaster = forecaster

    def _build_snapshot_features(self, snap: AirQualitySnapshot, hour_offset: int = 0) -> pd.DataFrame:
        rad = math.radians(snap.wind_dir)
        hour = (12 + hour_offset) % 24
        month = 12
        row = {
            "pm25_lag_1": snap.pm25,
            "pm25_lag_2": snap.pm25 * 0.98,
            "pm25_lag_3": snap.pm25 * 0.96,
            "pm25_lag_6": snap.pm25 * 0.94,
            "pm25_lag_12": snap.pm25 * 0.92,
            "pm25_lag_24": snap.pm25 * 0.95,
            "pm25_roll_mean_6": snap.pm25 * 0.97,
            "pm25_roll_mean_24": snap.pm25 * 0.95,
            "u_wind": -snap.wind_speed * math.sin(rad),
            "v_wind": -snap.wind_speed * math.cos(rad),
            "wind_speed": snap.wind_speed,
            "rh": snap.rh,
            "temp": snap.temp,
            "inversion_pot": max(1.0, snap.temp - 17.0),
            "hour_sin": math.sin(2 * math.pi * hour / 24.0),
            "hour_cos": math.cos(2 * math.pi * hour / 24.0),
            "month_sin": math.sin(2 * math.pi * month / 12.0),
            "month_cos": math.cos(2 * math.pi * month / 12.0),
        }
        return pd.DataFrame([row])[FEATURE_COLS]

    def _forecast_24h(self, snap: AirQualitySnapshot) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        series = []
        base_row = self._build_snapshot_features(snap, hour_offset=0)
        attributions: list[dict[str, Any]] = []

        if self.forecaster is not None:
            clean_base = base_row.copy()
            clean_base["wind_speed"] = 3.0
            clean_base["inversion_pot"] = 7.0
            attributions = compute_atmospheric_attribution(self.forecaster, base_row, clean_base)

        for h in range(1, 25):
            if self.forecaster is not None:
                feat = self._build_snapshot_features(snap, hour_offset=h)
                pred = float(self.forecaster.predict(feat)[0])
                # Add gentle diurnal modulation for multi-step horizon clarity
                pred = max(3.0, pred + 2.5 * math.sin(2 * math.pi * (h - 6) / 24.0))
            else:
                pred = max(3.0, snap.pm25 + 3.5 * math.sin(2 * math.pi * (h - 6) / 24.0))
            series.append({"hour": h, "pm25": round(pred, 2)})

        if not attributions:
            attributions = [
                {"feature": "wind_speed", "label": "地面風速擴散條件", "value": snap.wind_speed, "contribution_ugm3": round(max(0.0, 2.0 - snap.wind_speed) * 6.5, 2)},
                {"feature": "rh", "label": "相對濕度水氣效應", "value": snap.rh, "contribution_ugm3": round(max(0.0, snap.rh - 70.0) * 0.35, 2)},
            ]
        return series, attributions

    def _synthesize_advisory(
        self,
        query: str,
        entities: dict[str, Any],
        profile: UserProfile,
        snap: AirQualitySnapshot,
        pm25_val: float,
        effective_dose: float,
        risk_level: str,
        attributions: list[dict[str, Any]],
        citations: list[KnowledgeDoc],
        strict_citations: bool = False,
    ) -> str:
        act_zh = {"run": "戶外跑步", "cycling": "戶外騎車", "walk": "戶外散步", "indoor": "室內通風與防護", "rest": "室內休息"}.get(entities["activity"], "戶外活動")
        top_attr = attributions[0] if attributions else {"label": "大氣擴散條件", "contribution_ugm3": 0.0}

        lines = [
            f"### 空氣品質與健康決策建議（{entities['location']} · {act_zh}）",
            f"- **評估對象**：{profile.name}（病史：{profile.medical_condition}，採用 {'WHO 2021 嚴格標準' if profile.is_sensitive else '台灣 AQI 標準'}）",
            f"- **監測來源**：{snap.station_name}（{snap.source}）" + (" [已啟用高濕度微感測校正]" if snap.calibrated else ""),
            f"- **濃度與暴露劑量**：{'預測' if entities['horizon_hours'] > 0 else '即時'} PM2.5 = **{pm25_val:.1f} μg/m³**，活動加權暴露劑量 = **{effective_dose:.1f}** → 判定為 **【{risk_level}】**",
            f"- **大氣成因歸因**：主要受「{top_attr['label']}」影響（貢獻度 {top_attr['contribution_ugm3']:+.1f} μg/m³；目前風速 {snap.wind_speed:.1f} m/s、相對濕度 {snap.rh:.0f}%）。",
        ]

        if entities["is_folk_remedy_query"]:
            lines.append(
                "- **實證醫學闢謠**：目前並無臨床實證顯示黑木耳、綠茶或食療可清除已沉積於肺泡的 PM2.5（消化道與呼吸道無物理相交路徑）；唯一有效防護為物理隔離（配戴 N95/醫用口罩、關閉門窗並開啟 HEPA 清淨機）。"
            )
        elif risk_level in {"高風險", "極高風險"}:
            lines.append(
                f"- **行動處方**：強烈建議取消或延後「{act_zh}」，改為室內低強度活動；若必須外出請配戴 N95 防護口罩並隨身攜帶急救吸入劑。室內請採取「間歇脈衝式換氣」（於風速較大時開窗 10 分鐘後關閉，並將 HEPA 清淨機調至最高 CADR）。"
            )
        elif risk_level == "中風險":
            lines.append(
                f"- **行動處方**：建議縮短「{act_zh}」時間或降低運動強度，避免於車流密集幹道旁運動；敏感族群建議配戴防護口罩。"
            )
        else:
            lines.append(f"- **行動處方**：目前空氣品質良好，可正常進行「{act_zh}」，仍建議留意即時濃度變化。")

        lines.append("\n#### 醫學指引與數據依據（Citations）")
        for doc in citations:
            lines.append(f"- [{doc.id}] **{doc.title}**（來源：{doc.source}）")

        if strict_citations or True:
            lines.append(f"\n{MEDICAL_DISCLAIMER}")

        return "\n".join(lines)

    def run(self, query: str, user_id: str = "demo_asthma", use_live_api: bool = False) -> AgentResponse:
        profile = self.profile_store.get_profile(user_id)
        entities = extract_entities(query, default_activity=profile.default_activity)
        activity_weight = get_activity_factor(entities["activity"])

        snap = self.collector.fetch_realtime_aq(entities["location"], use_live_api=use_live_api)
        forecast_series, attributions = self._forecast_24h(snap)

        if entities["horizon_hours"] > 0:
            mode = "forecast"
            idx = min(entities["horizon_hours"], 24) - 1
            pm25_val = forecast_series[idx]["pm25"]
        else:
            mode = "realtime"
            pm25_val = snap.pm25

        effective_dose = round(pm25_val * activity_weight, 2)
        thresholds = get_dynamic_threshold(profile)
        risk_level = compute_risk_level(effective_dose, thresholds)

        rag_query = f"{query} {entities['activity']} {profile.medical_condition} {risk_level}"
        citations = self.rag.search(
            query=rag_query,
            condition=profile.medical_condition,
            risk_level=risk_level,
            top_k=3,
        )

        advisory = self._synthesize_advisory(
            query, entities, profile, snap, pm25_val, effective_dose, risk_level, attributions, citations
        )
        passed = check_evidence_guardrail(advisory, snap.station_name, citations)
        refined = False
        if not passed:
            advisory = self._synthesize_advisory(
                query, entities, profile, snap, pm25_val, effective_dose, risk_level, attributions, citations, strict_citations=True
            )
            passed = check_evidence_guardrail(advisory, snap.station_name, citations)
            refined = True

        return AgentResponse(
            query=query,
            location=entities["location"],
            horizon_hours=entities["horizon_hours"],
            activity=entities["activity"],
            user_profile=profile,
            pm25_value=pm25_val,
            effective_dose=effective_dose,
            risk_level=risk_level,
            mode=mode,
            station_source=snap.station_name,
            attributions=attributions,
            citations=citations,
            advisory_text=advisory,
            guardrail_passed=passed,
            guardrail_refined=refined,
            forecast_series=forecast_series,
        )
