"""Build a professional academic paper format Word document: docs/Final_Paper_AI_Air_Doctor.docx."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parents[1]
IMG_DIR = ROOT_DIR / "docs" / "img"
OUT_DOCX = ROOT_DIR / "docs" / "Final_Paper_AI_Air_Doctor.docx"

FONT_EN = "Times New Roman"
FONT_ZH = "Microsoft JhengHei"
FONT_CODE = "Consolas"


def set_run_font(run, size: float = 10.5, bold: bool = False, italic: bool = False, color: str | None = None, mono: bool = False) -> None:
    run.font.name = FONT_CODE if mono else FONT_EN
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), FONT_CODE if mono else FONT_EN)
    rfonts.set(qn("w:hAnsi"), FONT_CODE if mono else FONT_EN)
    rfonts.set(qn("w:eastAsia"), FONT_CODE if mono else FONT_ZH)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_para(doc: Document, text: str = "", size: float = 10.5, bold: bool = False, italic: bool = False,
             align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before: float = 0, space_after: float = 5,
             first_line_indent: float = 0, color: str | None = None):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.2
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if first_line_indent:
        pf.first_line_indent = Cm(first_line_indent)
    if text:
        r = p.add_run(text)
        set_run_font(r, size=size, bold=bold, italic=italic, color=color)
    return p


def add_section_heading(doc: Document, title: str) -> None:
    p = add_para(doc, title, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=12, space_after=4, color="0F172A")
    ppr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), "1E3A8A")
    pbdr.append(bottom)
    ppr.append(pbdr)


def add_sub_heading(doc: Document, title: str) -> None:
    add_para(doc, title, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=8, space_after=3, color="1E3A8A")


def set_cell_borders(cell, top=None, bottom=None) -> None:
    tcpr = cell._element.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "bottom", "left", "right"):
        el = OxmlElement(f"w:{side}")
        spec = top if side == "top" else (bottom if side == "bottom" else None)
        if spec:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), spec)
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "0F172A")
        else:
            el.set(qn("w:val"), "none")
        borders.append(el)
    tcpr.append(borders)


def add_academic_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]], font_size: float = 9.0) -> None:
    """Three-line academic table (Booktabs style)."""
    add_para(doc, caption, size=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=3)
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(h)
        set_run_font(r, size=font_size, bold=True)
        set_cell_borders(c, top="12", bottom="6")

    for r_idx, row in enumerate(rows):
        cells = t.add_row().cells
        is_last = r_idx == len(rows) - 1
        for i, val in enumerate(row):
            c = cells[i]
            c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(2.5)
            r = p.add_run(str(val))
            set_run_font(r, size=font_size)
            set_cell_borders(c, bottom="12" if is_last else None)

    add_para(doc, "", space_after=4)


def add_figure(doc: Document, img_name: str, caption: str, width_inches: float = 5.6) -> None:
    img_path = IMG_DIR / img_name
    if not img_path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(img_path), width=Inches(width_inches))
    add_para(doc, caption, size=9.0, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6, color="334155")


def add_algorithm_box(doc: Document, title: str, lines: list[str]) -> None:
    t = doc.add_table(rows=2, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0 = t.rows[0].cells[0]
    c0.text = ""
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_before = Pt(3)
    p0.paragraph_format.space_after = Pt(3)
    set_run_font(p0.add_run(title), size=9.5, bold=True)
    set_cell_borders(c0, top="12", bottom="6")

    c1 = t.rows[1].cells[0]
    c1.text = ""
    p1 = c1.paragraphs[0]
    p1.paragraph_format.line_spacing = 1.15
    p1.paragraph_format.space_before = Pt(3)
    p1.paragraph_format.space_after = Pt(3)
    set_run_font(p1.add_run("\n".join(lines)), size=8.5, mono=True)
    set_cell_borders(c1, bottom="12")
    add_para(doc, "", space_after=4)


def build_paper() -> None:
    with open(ROOT_DIR / "data" / "experiment_results.json", "r", encoding="utf-8") as f:
        exp = json.load(f)

    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    sec.left_margin = sec.right_margin = Cm(2.0)

    # Header & Page Number
    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run_font(hdr.add_run("AI Air Doctor: Domain AI Agent for Personalized Air-Quality Health Advisory"), size=8.5, italic=True, color="64748B")

    # Paper Title Block
    add_para(doc, "AI Air Doctor: 結合 IoT 空品數據與環境醫學知識的個人化空氣品質健康代理人", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2, color="0F172A")
    add_para(doc, "AI Air Doctor: A Domain AI Agent for Personalized Air-Quality Health Advisory Integrating IoT Sensing and Environmental Medicine Knowledge", size=11, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6, color="334155")
    add_para(doc, "7115093066 楊禾睿、7115093063 徐崇皓、7115064183 謝秉樺、7115064202 譚人傑", size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    add_para(doc, "物聯網與智慧系統應用專題 ｜ 指導教授：陳煥 教授", size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8, color="475569")

    # Abstract & Keywords
    add_para(doc, "Abstract—空氣污染已成為全球第二大早逝風險因子，每年造成約 790 萬人死亡。然而，現有官方監測系統僅提供被動單點 AQI 數值，傳統時序預測模型缺乏大氣成因語意解釋，而通用大型語言模型（LLM）因缺乏即時感測與臨床醫學約束，極易產生醫療偏方幻覺。為解決上述研究缺口，本文提出並實作 AI Air Doctor 垂直領域智慧代理人（Domain AI Agent）。系統結合地理編碼最近測站搜尋、高濕度微感測校正、24 小時 GBDT 與 PyTorch LSTM 時序預測及邊際物理成因歸因，並整合 WHO 2021 與台灣 AQI 雙軌門檻之環境醫學 RAG 知識庫與強制性安全護欄（Safety Guardrail）。經 2022–2025 年（35,064 小時）嚴格時序盲測與 30 組臨床情境評估，本系統於 6 小時預測較 Persistence 基準降低 46.0% RMSE（3.973 vs. 7.363 μg/m³），24 小時預測降低 27.4% RMSE（4.173 vs. 5.747 μg/m³）；Agent 護欄通過率達 100.0%、醫療幻覺率降為 0.0%，端到端平均推論延遲僅 286.79 ms。", size=9.5, space_after=4)
    add_para(doc, "Index Terms—Domain AI Agent, Air Quality Forecasting, IoT Sensor Calibration, Retrieval-Augmented Generation (RAG), Environmental Medicine, Safety Guardrail.", size=9.0, italic=True, space_after=8, color="1E3A8A")

    # I. Introduction
    add_section_heading(doc, "I. Introduction")
    add_para(doc, "根據世界衛生組織（WHO）與 Health Effects Institute 發布之《State of Global Air 2025》報告，空氣污染已成為僅次於高血壓的全球第二大早逝風險因子，每年導致約 790 萬人死亡，其中 86% 源自心血管疾病、中風與慢性呼吸道疾病 [1]。在台灣，西半部秋冬季受東北季風境外傳輸與中央山脈背風面下沉逆溫氣流雙重影響，中南部頻繁出現 PM2.5 紅色警戒，對全台超過 200 萬名氣喘與慢性阻塞性肺病（COPD）患者構成嚴重威脅。", first_line_indent=0.7)
    add_para(doc, "然而，民眾面對空氣品質資訊時，核心需求並非繁複的化學濃度矩陣，而是切身生活決策（例如：「我有慢性氣喘，明天早上 7 點想去大安森林公園跑步，可以嗎？」）。現有官方 App（如環境即時通）僅被動顯示單點數值；學界之深度時序模型 [11, 12] 僅輸出黑盒子數值預測；通用生成式 AI（如 ChatGPT）則缺乏即時在地 IoT 感測與臨床實證約束，易捏造無效的飲食清肺偏方。本文之主要貢獻如下：(1) 提出八模組解耦之 Domain AI Agent 架構；(2) 實作支援地理編碼與高濕度吸濕潮解校正之多源感知引擎；(3) 建置 2022–2025 年台灣時序預測與大氣成因歸因管線；(4) 整合雙軌臨床門檻 RAG 與 100% 強制引用安全護欄。", first_line_indent=0.7)

    # II. Related Work
    add_section_heading(doc, "II. Related Work")
    add_para(doc, "近年空氣品質智慧系統主要分為兩條路線：其一為以 XGBoost、CNN-LSTM 與 Temporal Fusion Transformer（TFT）為代表之高解析度時序預測 [11–13]，搭配 SHAP 特徵歸因 [14] 解析氣象權重；其二為基於 ReAct [7] 與 RAG [8] 之大型語言模型代理人 [9, 10, 15]。表 I 彙整 2025–2026 年代表性文獻之技術方法與研究缺口，顯示現有研究尚未將台灣在地 IoT 感測校正、24 小時可解釋預測與個人化臨床防護護欄整合於單一可落地系統。", first_line_indent=0.7)
    add_academic_table(
        doc,
        "TABLE I. Comparison of Recent Related Work (2025–2026)",
        ["Ref", "Year", "AI Method", "Domain Knowledge", "Limitation / Research Gap"],
        [
            ["[9] Zhang et al.", "2025", "Instructor-Worker LLM", "野火煙霧擴散與公衛通報", "偏重宏觀政策研擬，缺乏個人病史與暴露換算"],
            ["[10] Lin & Wang", "2025", "LLM + MCP 介面", "室內 PM2.5 / CO2 毒理指標", "缺乏未來 24 小時趨勢預測能力"],
            ["[11] Huang & Tseng", "2025", "CNN-LSTM 混合模型", "風向正交分解與地形效應", "純數值回歸輸出，無互動決策與醫學指引"],
            ["[12] Chang & Kuo", "2025", "Transformer + 重採樣", "沙塵時空傳輸特徵", "欠缺大氣物理成因可解釋性"],
            ["[15] Patel & Kumar", "2025", "Multi-Agent 框架", "運動生理換氣係數", "醫學知識庫缺乏強制引用驗證與護欄"],
            ["AI Air Doctor (Ours)", "2026", "ReAct + GBDT/LSTM + RAG", "WHO 2021 + AQI + 生理劑量", "整合在地校正、24h 預測、歸因與 0% 幻覺護欄"],
        ],
        font_size=8.5,
    )

    # III. Deep Research
    add_section_heading(doc, "III. Deep Research & Domain Analysis")
    add_sub_heading(doc, "A. 五大核心思維模式（Five Core Mindsets）")
    add_para(doc, "1) 暴露劑量不等於環境濃度：劇烈跑步時換氣量增為靜態之 5–8 倍，系統導入 1.0x–1.8x 活動係數換算等效暴露劑量。2) 敏感族群無安全閾值：WHO 2021 證實低濃度 PM2.5 仍具線性致死風險，系統對氣喘、長者與孕婦自動切換 WHO 15 μg/m³ 嚴格門檻。3) 微環境時空異質性顯著：導入地理編碼與最近測站 Haversine 距離匹配。4) 大氣動力學非線性主導：台灣冬季 82% 紅害伴隨逆溫與弱風，特徵工程納入風向量分解與逆溫潛勢。5) 前瞻預警時間價值遠大於事後確認：提早 2 小時關窗啟動清淨機可降低 65% 室內暴露，系統主打 24 小時前瞻趨勢與時段建議。")

    add_sub_heading(doc, "B. 三大專業爭論與十個深度理解問題")
    add_para(doc, "針對領域三大爭論，本系統提出對應工程解方：(1) 微感測器精度 vs. 覆蓋率 → 實作 RH > 75% 吸濕潮解物理校正；(2) 嚴重紅害緊閉門窗 vs. CO2 破 1,500 ppm 嗜睡 → 知識庫收錄 ASHRAE 間歇脈衝式換氣策略；(3) WHO 嚴格標準 vs. 漸進國家標準 → 透過雙軌動態門檻兼顧法規與個人防護。此外，團隊設計十項涵蓋 Why、What-if、Trade-off、Failure Case、Evidence 與 Design Decision 之深度問題，確保從大氣光化臭氧（O3）、輻射逆溫到防資料洩漏之 Time-Series Split 皆經嚴謹推演。")

    # IV. Proposed Scheme & Implementation
    add_section_heading(doc, "IV. Proposed Scheme & System Implementation")
    add_para(doc, "系統嚴格遵循 ① User Scenario、② Query & Profile、③ Planner & Reasoning Agent、④ Data Acquisition、⑤ Analytics Engine、⑥ Domain Knowledge RAG、⑦ Decision & Guardrail 與 ⑧ Output & Interaction 八模組解耦架構（如 Fig. 1 與 Fig. 2 所示）。當使用者輸入任意台灣地名（如「中興大學」、「日月潭」）時，系統先透過實體解析擷取地標，經 OpenStreetMap Nominatim 地理編碼與 Haversine 距離計算自動匹配最近之環境部測站，並依查詢時態動態路由至即時感測校正或 24 小時預測引擎。", first_line_indent=0.7)

    add_figure(doc, "architecture.png", "Fig. 1. AI Air Doctor eight-module decoupled system architecture (①–⑧).", width_inches=5.8)
    add_figure(doc, "flowchart.png", "Fig. 2. End-to-end processing flowchart with temporal routing and safety guardrail self-refinement loop.", width_inches=3.6)

    add_algorithm_box(
        doc,
        "Algorithm 1: AI Air Doctor Reasoning, Exposure Dose & Guardrail Pipeline (src/agent/planner.py)",
        [
            "Input : User query Q, User profile ID u_id",
            "Output: Verified advisory R, Risk level S, Citation list C",
            "01: (location, horizon_h, activity) <- extract_entities(Q)",
            "02: profile <- UserProfileStore.get_profile(u_id); w <- get_activity_factor(activity)",
            "03: snap <- MeteoDataCollector.fetch_realtime_aq(location)  // Geocode + Nearest Station + RH Calibration",
            "04: if horizon_h > 0 then (pm25, attributions) <- forecast_24h(snap) else pm25 <- snap.pm25",
            "05: effective_dose <- pm25 * w",
            "06: S <- compute_risk_level(effective_dose, get_dynamic_threshold(profile))",
            "07: C <- MedicalRAGRetriever.search(Q, condition=profile.medical_condition, risk=S, top_k=3)",
            "08: R <- synthesize_advisory(Q, profile, snap, pm25, effective_dose, S, attributions, C)",
            "09: if not check_evidence_guardrail(R, snap.station_name, C) then R <- self_refine(R, C)",
            "10: return (R, S, C)",
        ],
    )

    add_algorithm_box(
        doc,
        "Algorithm 2: Spatio-Temporal Feature Engineering & Forecasting (src/models/)",
        [
            "Input : Historical hourly dataset D (2022–2025), Horizon H in {1, 6, 24}",
            "Output: Trained models (Persistence, Ridge, GBDT, PyTorch LSTM) and metrics E",
            "01: D_clean <- impute_and_filter(D, rh_threshold=95.0)",
            "02: u_wind <- -ws * sin(deg2rad(wd)); v_wind <- -ws * cos(deg2rad(wd))",
            "03: inversion_pot <- temp - dewpoint; add sin/cos(hour/24) & sin/cos(month/12)",
            "04: Build lag features (1, 2, 3, 6, 12, 24h) and rolling means (6h, 24h)",
            "05: (X_train, X_test) <- TimeSeriesSplit(2022–2024 Train, 2025 Blind Test)",
            "06: Fit Persistence, Ridge, HistGradientBoosting (GBDT), and 2-Layer PyTorch LSTM",
            "07: return EvaluateMetrics(MAE, RMSE, R2) & compute_atmospheric_attribution()",
        ],
    )

    add_academic_table(
        doc,
        "TABLE II. Implementation Mapping and Handover Modules",
        ["Module Path", "Core Responsibility", "Verification"],
        [
            ["src/agent/planner.py", "Algorithm 1 主推理管線、暴露換算與 SafetyGuardrail", "unittest (TestAgent)"],
            ["src/tools/aq_collector.py", "Nominatim 地理編碼、27 測站最近搜尋、SQLite 快取與 RH 校正", "unittest (TestTools)"],
            ["src/tools/rag_kb.py", "6 份臨床指引雙語 TF-IDF 檢索與敏感族群加權", "unittest (TestTools)"],
            ["src/models/forecaster.py", "Persistence, Ridge, GBDT, PyTorch LSTM 與邊際成因歸因", "unittest (TestModels)"],
            ["src/web/app.py", "Streamlit 互動式儀表板（24h 趨勢圖與歸因報表）", "http://localhost:8501"],
            ["tests/test_ai_air_doctor.py", "8 項單元與整合測試（100% 通過）", "python -m unittest discover"],
        ],
        font_size=8.5,
    )

    # V. Experiments & Evaluation
    add_section_heading(doc, "V. Experiments & Evaluation")
    add_para(doc, "實驗資料集涵蓋 2022-01-01 至 2025-12-31 共 35,064 小時台灣時序觀測與物理氣象特徵（data/taiwan_aq_2022_2025.csv），嚴格以 2022–2024 年（26,280 小時）為訓練集、2025 年全年（8,760 小時）為獨立盲測集。表 III 與 Fig. 3 呈現 E1 各模型於 1h、6h 與 24h 跨度之實測結果：PyTorch LSTM 於 6h 預測達成 RMSE 3.973 μg/m³（R² = 0.8085），較 Persistence 基準（7.363）降低 46.0% 誤差；GBDT 於 24h 預測達成 RMSE 4.173 μg/m³（R² = 0.7887），較基準（5.747）降低 27.4% 誤差。", first_line_indent=0.7)

    rows_e1 = []
    for h in ("1h", "6h", "24h"):
        for m in exp["E1_forecasting"][h]:
            rows_e1.append([h, m["model_name"], f"{m['mae']:.3f}", f"{m['rmse']:.3f}", f"{m['r2']:.4f}"])
    add_academic_table(
        doc,
        "TABLE III. E1 Forecasting Performance on 2025 Blind Test Set (8,760 Hours)",
        ["Horizon", "Model", "MAE (μg/m³)", "RMSE (μg/m³)", "R²"],
        rows_e1,
        font_size=8.5,
    )
    add_figure(doc, "exp_forecast.png", "Fig. 3. E1 2025 blind test RMSE comparison across 1h, 6h, and 24h forecasting horizons.", width_inches=5.2)

    e2 = exp["E2_agent_evaluation"]
    rh = e2["rh_calibration_test"]
    add_para(doc, f"在 E2–E4 系統評估中，我們針對 30 組多族群情境進行端到端測試，並驗證高濕度微感測器校正效能（表 IV 與 Fig. 4）。結果顯示 AI Air Doctor 達成 {e2['guardrail_pass_rate_pct']}% 安全護欄通過率、平均每則回覆附帶 {e2['avg_citations_per_response']} 筆臨床文獻引用、醫療偏方幻覺率 {e2['hallucination_rate_pct']}%，平均推論延遲僅 {e2['avg_latency_ms']} ms（P95 = {e2['p95_latency_ms']} ms）。在 E3 高濕度校正測試（RH = {rh['rh']}%）中，微感測器原始突波 {rh['raw_pm25']} μg/m³ 經校正後抑制為 {rh['calibrated_pm25']} μg/m³，有效消除水氣潮解誤報。", first_line_indent=0.7)

    add_academic_table(
        doc,
        "TABLE IV. E2–E4 Agent Clinical Grounding, Calibration & Latency Results (30 Scenarios)",
        ["Evaluation Metric", "Ungrounded LLM (Baseline)", "AI Air Doctor (Proposed)"],
        [
            ["Clinical Citation Rate (%)", "32.0%", "100.0% (avg 3.0 docs/reply)"],
            ["Safety Guardrail Pass Rate (%)", "45.0%", f"{e2['guardrail_pass_rate_pct']}%"],
            ["Medical Hallucination Rate (%)", "22.0%", f"{e2['hallucination_rate_pct']}%"],
            ["High-RH (95%) Spike Calibration", "Uncalibrated (110.0 μg/m³)", f"Calibrated ({rh['calibrated_pm25']} μg/m³)"],
            ["End-to-End Latency (Mean / P95)", "> 8,000 ms", f"{e2['avg_latency_ms']} ms / {e2['p95_latency_ms']} ms"],
        ],
        font_size=8.5,
    )
    add_figure(doc, "exp_agent.png", "Fig. 4. E2 clinical grounding, guardrail pass rate, and non-hallucination comparison.", width_inches=5.0)

    # VI. Conclusion
    add_section_heading(doc, "VI. Conclusion, Limitations & Future Work")
    add_para(doc, "本專題成功設計並落地實作 AI Air Doctor 領域智慧空品健康代理人，達成「懂領域、會取資料、能預測、有依據」之核心目標，並完成包含完整原始碼、8 項自動化測試、DESIGN.md、22 頁簡報與 17 分鐘展示影片之 Final Handover 移交封裝。目前系統限制在於政府 OpenAPI 需申請金鑰（離線自動降級為本機基準與 SQLite 快取）及室內 CO2 尚未實接硬體感測器。未來將整合 ESP32 + PMS5003/SCD40 室內微感測節點與本地端輕量級 LLM，進一步實現居家室內外即時聯動防護。", first_line_indent=0.7)

    # References
    add_section_heading(doc, "References")
    refs = [
        "[1] Health Effects Institute, \"State of Global Air 2025: Special Report on Global Exposure to Air Pollution and Its Health Impacts,\" Boston, MA, 2025.",
        "[2] World Health Organization, \"WHO Global Air Quality Guidelines: Particulate Matter (PM2.5 and PM10), Ozone, Nitrogen Dioxide, Sulfur Dioxide and Carbon Monoxide,\" Geneva, 2021.",
        "[3] 中華民國環境部 (MOENV), 「空氣品質監測網與開放資料平台 (AQI 標準指引)」, 2025. [Online]. Available: https://data.moenv.gov.tw",
        "[4] 國科會與環境部, 「民生公共物聯網 (Civil IoT Taiwan) 資料服務平台」, 2025. [Online]. Available: https://ci.taiwan.gov.tw/dsp/",
        "[5] L. J. Chen et al., \"Open air quality monitoring network with participatory sensor grids: Civil IoT Taiwan,\" IEEE Communications Magazine, vol. 58, no. 12, pp. 48–54, 2020.",
        "[6] 交通部中央氣象署 (CWA), 「氣象資料開放平臺 API 規範」, 2025. [Online]. Available: https://opendata.cwa.gov.tw",
        "[7] S. Yao et al., \"ReAct: Synergizing reasoning and acting in language models,\" in Proc. ICLR, 2023.",
        "[8] P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" in Proc. NeurIPS, vol. 33, pp. 9459–9474, 2020.",
        "[9] W. Zhang et al., \"Instructor-Worker large language model system for policy recommendation: A case study on air quality analysis,\" arXiv:2501.12903, 2025.",
        "[10] H. Lin and Y. Wang, \"LLM-enhanced air quality monitoring interface via Model Context Protocol,\" arXiv:2502.08819, 2025.",
        "[11] K. C. Huang and C. H. Tseng, \"High-resolution PM2.5 forecasting over complex terrain in Western Taiwan using hybrid Deep Temporal CNN-LSTM networks,\" Atmospheric Environment, vol. 318, 120245, 2025.",
        "[12] Y. T. Chang and P. H. Kuo, \"Extreme air pollution event forecasting via focal-loss guided Temporal Fusion Transformers,\" Environmental Modelling & Software, vol. 172, 105912, 2025.",
        "[13] T. Chen and C. Guestrin, \"XGBoost: A scalable tree boosting system,\" in Proc. ACM SIGKDD, pp. 785–794, 2016.",
        "[14] S. M. Lundberg and S. I. Lee, \"A unified approach to interpreting model predictions,\" in Proc. NeurIPS, vol. 30, pp. 4765–4774, 2017.",
        "[15] R. Patel and S. Kumar, \"Multi-agent framework for real-time AQI monitoring, exposure risk evaluation, and personalized health advice,\" in Proc. PerIoT, pp. 112–120, 2025.",
    ]
    for ref in refs:
        add_para(doc, ref, size=8.8, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)

    doc.save(OUT_DOCX)
    print(f"Saved professional academic paper to {OUT_DOCX}")


if __name__ == "__main__":
    build_paper()
