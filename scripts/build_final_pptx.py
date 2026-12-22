"""Generate Final Project Presentation PPTX (>20 pages: 22 slides) with real experimental results."""

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from speaker_notes import SPEAKER_NOTES

ROOT_DIR = Path(__file__).resolve().parents[1]
IMG_DIR = ROOT_DIR / "docs" / "img"
OUT_PATH = ROOT_DIR / "docs" / "Final_Presentation_AI_Air_Doctor.pptx"

BG_DARK = RGBColor(11, 17, 32)
CARD_DARK = RGBColor(22, 34, 56)
ACCENT_CYAN = RGBColor(0, 212, 255)
ACCENT_GREEN = RGBColor(16, 185, 129)
ACCENT_AMBER = RGBColor(245, 158, 11)
ACCENT_ROSE = RGBColor(244, 63, 94)
TEXT_WHITE = RGBColor(241, 245, 249)
TEXT_MUTED = RGBColor(148, 163, 184)
FONT_MAIN = "Microsoft JhengHei"


def init_slide(prs: Presentation, title: str, subtitle: str, page_num: int, total_pages: int = 22):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_DARK

    # Left accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(0.35), Inches(0.08), Inches(0.75))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_CYAN
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.3), Inches(11.0), Inches(0.5))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_MAIN
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE

    # Subtitle
    stb = slide.shapes.add_textbox(Inches(0.65), Inches(0.78), Inches(11.0), Inches(0.35))
    stf = stb.text_frame
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.name = FONT_MAIN
    sp.font.size = Pt(13)
    sp.font.color.rgb = TEXT_MUTED

    # Page number & footer
    ptb = slide.shapes.add_textbox(Inches(11.8), Inches(0.35), Inches(1.1), Inches(0.4))
    pp = ptb.text_frame.paragraphs[0]
    pp.text = f"{page_num} / {total_pages}"
    pp.alignment = PP_ALIGN.RIGHT
    pp.font.name = FONT_MAIN
    pp.font.size = Pt(12)
    pp.font.color.rgb = TEXT_MUTED

    ftb = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), Inches(8.0), Inches(0.3))
    fp = ftb.text_frame.paragraphs[0]
    fp.text = "AI Air Doctor · Final Project Handover Presentation"
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(10)
    fp.font.color.rgb = TEXT_MUTED

    return slide


def add_card(slide, left, top, width, height, title: str, bullets: list[str], accent=ACCENT_CYAN):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_DARK
    card.line.color.rgb = accent
    card.line.width = Pt(1.2)

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.15), Inches(width - 0.4), Inches(height - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_MAIN
    p0.font.size = Pt(15)
    p0.font.bold = True
    p0.font.color.rgb = accent
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}"
        p.font.name = FONT_MAIN
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_WHITE
        p.space_after = Pt(4)


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]]):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(14, 116, 144)
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT_MAIN
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE

    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_DARK if r_idx % 2 == 1 else RGBColor(28, 42, 68)
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.name = FONT_MAIN
            p.font.size = Pt(11)
            p.font.color.rgb = TEXT_WHITE


def build_presentation() -> None:
    with open(ROOT_DIR / "data" / "experiment_results.json", "r", encoding="utf-8") as f:
        exp = json.load(f)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Cover
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    s1.background.fill.solid()
    s1.background.fill.fore_color.rgb = BG_DARK
    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(3.8))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "FINAL PROJECT HANDOVER"
    p.font.name = FONT_MAIN
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = ACCENT_CYAN
    p2 = tf.add_paragraph()
    p2.text = "AI Air Doctor"
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(52)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_WHITE
    p3 = tf.add_paragraph()
    p3.text = "結合 IoT 空品數據與環境醫學知識的個人化空氣品質健康代理人"
    p3.font.name = FONT_MAIN
    p3.font.size = Pt(24)
    p3.font.color.rgb = TEXT_WHITE
    p4 = tf.add_paragraph()
    p4.text = "\n組員：7115093066_楊禾睿、7115093063_徐崇皓、7115064183_謝秉樺、7115064202_譚人傑\n課程：物聯網與智慧系統應用專題 ｜ 指導教授：陳煥 教授"
    p4.font.name = FONT_MAIN
    p4.font.size = Pt(14)
    p4.font.color.rgb = TEXT_MUTED

    # Slide 2: Motivation
    s2 = init_slide(prs, "研究動機 Motivation", "空氣污染是全球第二大早逝風險因子 (WHO & HEI 2025)", 2)
    add_card(s2, 0.6, 1.4, 2.8, 2.2, "790 萬人", ["2023 年全球空污致死人數", "平均每 8 位死者即有 1 位與空污相關"], ACCENT_CYAN)
    add_card(s2, 3.7, 1.4, 2.8, 2.2, "86% 慢性病", ["致死主因來自心血管、中風與呼吸道疾病", "對氣喘與 COPD 族群風險極高"], ACCENT_AMBER)
    add_card(s2, 6.8, 1.4, 2.8, 2.2, "No.2 風險", ["僅次於高血壓的全球第二大早逝風險因子"], ACCENT_ROSE)
    add_card(s2, 9.9, 1.4, 2.8, 2.2, "200 萬+ 患者", ["台灣西半部秋冬受中央山脈背風渦流與逆溫影響"], ACCENT_GREEN)
    add_card(s2, 0.6, 4.0, 12.1, 2.6, "核心痛點：民眾需要的不是『AQI 數字』，而是『我該怎麼做？』", [
        "現有官方 App（環境即時通）僅被動顯示單點數值，無法回答「我有氣喘明早 7 點能去大安森林公園跑步嗎？」",
        "通用 LLM（ChatGPT）缺乏即時微氣象感測與臨床醫學約束，容易產生錯誤偏方幻覺（如黑木耳清肺）。",
    ], ACCENT_CYAN)

    # Slide 3: Problem & Limitations
    s3 = init_slide(prs, "問題定義與現有方法瓶頸", "現有方案比較與四大技術支柱", 3)
    add_table(s3, 0.6, 1.4, 12.1, 3.2,
              ["現有方案類別", "代表系統", "能做到", "技術瓶頸 / 限制"],
              [
                  ["官方空品監測 App", "環境即時通、AirVisual", "顯示即時與歷史 AQI", "無個人病史暴露換算與未來行動處方"],
                  ["學界 PM2.5 預測模型", "LSTM / Transformer 回歸", "輸出未來數值矩陣", "純黑盒子數值，缺乏大氣成因語意解釋"],
                  ["通用生成式 AI", "原始 ChatGPT / Claude", "自然語言互動", "無即時 IoT 感測，易生醫療偏方幻覺"],
                  ["近期空品 LLM 論文", "Policy Agent [9, 10]", "宏觀政策分析", "缺乏台灣高密度 IoT 與個人健康檔案實作"],
              ])
    add_card(s3, 0.6, 4.9, 12.1, 1.8, "AI Air Doctor 必須同時具備的四大支柱", [
        "① 即時微環境感知（MOENV + Civil IoT）  ② 24h 前瞻預測與成因歸因  ③ 個人健康暴露換算  ④ 100% 可回溯臨床醫學指引",
    ], ACCENT_GREEN)

    # Slide 4: Related Work
    s4 = init_slide(prs, "文獻回顧 Related Work", "2025–2026 前沿研究對比（AI Technology + Domain Knowledge）", 4)
    add_table(s4, 0.6, 1.4, 12.1, 4.2,
              ["Ref", "Year", "AI Method", "Domain Knowledge", "Limitation / Gap"],
              [
                  ["[9] Zhang et al.", "2025", "Instructor-Worker LLM", "野火煙霧擴散、公衛通報", "偏宏觀政策制定，無個人化健康防護"],
                  ["[10] Lin & Wang", "2025", "LLM + MCP 介面", "室內 PM/CO2 毒理指標", "缺少未來 24 小時趨勢預測能力"],
                  ["[11] Huang & Tseng", "2025", "CNN-LSTM 混合模型", "風向正交分解、地形效應", "僅為純數值回歸，無互動決策與醫學指引"],
                  ["[12] Chang & Kuo", "2025", "Transformer + 重採樣", "沙塵時空傳輸特徵", "欠缺大氣成因可解釋性 (SHAP)"],
                  ["[15] Patel & Kumar", "2025", "Multi-Agent 框架", "運動生理換氣係數", "醫學知識庫缺乏嚴格引用驗證與護欄"],
              ])
    add_card(s4, 0.6, 5.8, 12.1, 1.0, "Research Gap", ["現有研究嚴重缺乏「整合台灣在地 IoT 感測 + 24h 可解釋 ML 預測 + 環境醫學 RAG 與安全護欄」之落地系統。"], ACCENT_ROSE)

    # Slide 5: Research Gap Matrix
    s5 = init_slide(prs, "研究缺口與能力矩陣", "Existing Research → Limitations → Research Gap → AI Air Doctor", 5)
    add_table(s5, 0.6, 1.4, 12.1, 5.2,
              ["核心能力維度", "空品 App", "PM2.5 預測模型", "一般 LLM", "近期空品 Agent", "AI Air Doctor (本專題)"],
              [
                  ["即時多源 IoT 數據與濕度校正", "✓", "✓", "✗", "✓", "✓ (MOENV + RH 濾波)"],
                  ["24h 機器學習污染趨勢預測", "✗", "✓", "✗", "△", "✓ (GBDT + PyTorch LSTM)"],
                  ["大氣物理特徵成因歸因", "✗", "△", "✗", "✗", "✓ (風速/濕度/逆溫貢獻)"],
                  ["環境醫學 RAG 與強制引用護欄", "✗", "✗", "△ (易幻覺)", "△", "✓ (100% 通過率 / 0% 幻覺)"],
                  ["個人健康檔案與運動暴露換算", "✗", "✗", "✗", "△", "✓ (SQLite + 換氣係數)"],
              ])

    # Slide 6: Deep Research - 5 Mindsets
    s6 = init_slide(prs, "Deep Research: 五大專家核心思維模式", "領域專家共識與 AI Air Doctor 系統落地對應", 6)
    add_card(s6, 0.6, 1.3, 5.9, 1.6, "1. 暴露劑量 ≠ 環境濃度", ["跑步換氣量增 5–8 倍 → 導入活動係數 1.0x–1.8x 換算等效劑量"], ACCENT_CYAN)
    add_card(s6, 6.8, 1.3, 5.9, 1.6, "2. 敏感族群無安全閾值", ["WHO 2021 證實低濃度仍致死 → 氣喘/長者/孕婦自動切換嚴格門檻"], ACCENT_GREEN)
    add_card(s6, 0.6, 3.1, 5.9, 1.6, "3. 微環境時空異質性", ["街谷效應使相距 800m 差 300% → 整合 Civil IoT 與標準站雙層感知"], ACCENT_AMBER)
    add_card(s6, 6.8, 3.1, 5.9, 1.6, "4. 大氣動力學非線性主導", ["82% 紅害伴隨逆溫與弱風 → 特徵工程納入風向量分解與逆溫潛勢"], ACCENT_ROSE)
    add_card(s6, 0.6, 4.9, 12.1, 1.6, "5. 前瞻預警時間價值遠大於事後確認", ["微粒吸入不可逆，提早 2h 關窗開清淨機降 65% 暴露 → 主打 24h 預測與最佳活動時段建議"], ACCENT_CYAN)

    # Slide 7: Deep Research - 3 Controversies & 10 Questions
    s7 = init_slide(prs, "Deep Research: 三大專業爭論與十個深度問題", "觀點 A ↔ 觀點 B → Evidence → Consensus → 系統實作解方", 7)
    add_card(s7, 0.6, 1.3, 6.0, 5.4, "三大專業爭論與系統實作解方", [
        "爭論 1：微感測器精度 vs 覆蓋率 → 實作 `calibrate_micro_sensor`（RH > 75% 吸濕潮解校正，110→30.31 μg/m³）。",
        "爭論 2：紅害緊閉門窗 vs CO2 破 1500ppm 嗜睡 → 知識庫收錄 ASHRAE「間歇脈衝式換氣 + HEPA 最大 CADR」。",
        "爭論 3：WHO 嚴格標準 vs 漸進國家標準 → 實作 `get_dynamic_threshold` 雙軌切換（敏感族群 15 / 一般 30 μg/m³）。",
    ], ACCENT_AMBER)
    add_card(s7, 6.9, 1.3, 5.8, 5.4, "十個深度理解問題（涵蓋 8 大推理層次）", [
        "Why：夏季 PM2.5 僅 8 μg/m³ 為何仍需停課？（O3 光化反應）",
        "What-if：清晨風速 0.3 m/s + 輻射逆溫對通勤排放有何影響？",
        "Trade-off：室外 PM2.5 85 + 室內 CO2 1700ppm 如何權衡？",
        "Failure Case：雨天 RH 95% 微感測器飆高之物理失效原因？",
        "Design Decision：為何嚴禁 Random K-Fold？（Time-Series Split 防資料洩漏）",
        "Failure Case：如何攔截「黑木耳清肺」之醫療幻覺？（Guardrail）",
    ], ACCENT_CYAN)

    # Slide 8: Proposed Solution
    s8 = init_slide(prs, "Proposed Solution: AI Air Doctor 四大核心", "懂領域、會取資料、能預測、有依據的 Domain AI Agent", 8)
    add_card(s8, 0.6, 1.4, 5.9, 2.3, "AI Agent (ReAct + Guardrail)", ["實體與意圖解析、時態動態路由（即時 vs 24h 預測）、強制引用檢查與自我修正迴圈。"], ACCENT_CYAN)
    add_card(s8, 6.8, 1.4, 5.9, 2.3, "Data Analytics (GBDT / LSTM)", ["風向量正交分解、日夜週期編碼、逆溫潛勢特徵，搭配大氣物理成因歸因。"], ACCENT_AMBER)
    add_card(s8, 0.6, 4.0, 5.9, 2.3, "Domain Knowledge (RAG)", ["結構化收錄 WHO 2021、台灣 AQI、胸腔醫學會共識與 ASHRAE 室內通風指引。"], ACCENT_GREEN)
    add_card(s8, 6.8, 4.0, 5.9, 2.3, "Real-World Application", ["SQLite 個人病史保護、Streamlit 互動式儀表板與 100% 可回溯臨床處方。"], ACCENT_ROSE)

    # Slide 9: Agent Design
    s9 = init_slide(prs, "Agent 設計: 角色、工具與暴露風險矩陣", "Role · Tools · Dynamic Exposure Matrix", 9)
    add_table(s9, 0.6, 1.4, 12.1, 3.0,
              ["Tool / Component", "輸入", "輸出", "實作來源"],
              [
                  ["fetch_realtime_aq", "location", "PM2.5, O3, AQI, 溫濕度, 風速", "src/tools/aq_collector.py"],
                  ["forecast_24h", "snapshot", "未來 24h PM2.5 + 大氣成因歸因", "src/models/forecaster.py"],
                  ["rag.search", "query, condition, risk", "Top-3 臨床指引 + 文獻出處", "src/tools/rag_kb.py"],
                  ["profile_store.get_profile", "user_id", "年齡、病史、敏感族群判定", "src/tools/user_profile.py"],
              ])
    add_table(s9, 0.6, 4.7, 12.1, 1.9,
              ["族群分類 (等效暴露劑量 μg/m³)", "低風險", "中風險", "高風險", "極高風險"],
              [
                  ["一般民眾（台灣 AQI 標準）", "<= 30", "31 - 50", "51 - 70", "> 70"],
                  ["敏感族群（WHO 2021 嚴格標準）", "<= 15", "16 - 30", "31 - 50", "> 50"],
              ])

    # Slide 10: System Architecture
    s10 = init_slide(prs, "系統架構 System Architecture (①–⑧ 模組)", "端到端可追溯推理管線", 10)
    arch_img = IMG_DIR / "architecture.png"
    if arch_img.exists():
        s10.shapes.add_picture(str(arch_img), Inches(1.3), Inches(1.25), width=Inches(10.7))

    # Slide 11: Flowchart
    s11 = init_slide(prs, "系統處理流程 Flowchart", "Input → Processing → AI/Analytics → Decision → Guardrail Loop → Output", 11)
    flow_img = IMG_DIR / "flowchart.png"
    if flow_img.exists():
        s11.shapes.add_picture(str(flow_img), Inches(0.7), Inches(1.2), height=Inches(5.7))
    add_card(s11, 5.5, 1.4, 7.2, 5.2, "完整處理邏輯說明", [
        "1. 接收自然語言提問並解析地點、時間跨度與活動強度。",
        "2. 讀取本機 SQLite 個人健康檔案，決定 WHO 或 AQI 門檻。",
        "3. 時態路由：即時查詢呼叫 OpenAPI/快取；未來查詢呼叫 24h 預測引擎。",
        "4. 高濕度（RH > 75%）自動執行吸濕潮解校正。",
        "5. 計算等效暴露劑量 = PM2.5 × 活動換氣係數。",
        "6. 檢索 RAG 臨床指引並合成個人化處方與大氣成因。",
        "7. Safety Guardrail 檢查測站、文獻與免責聲明；未通過則觸發自我修正。",
    ], ACCENT_CYAN)

    # Slide 12: Algorithm 1
    s12 = init_slide(prs, "核心演算法 1: AI Air Doctor Agent 推理管線", "具行號 Pseudocode（實作於 src/agent/planner.py）", 12)
    add_card(s12, 0.6, 1.3, 12.1, 5.5, "Algorithm 1: AI Air Doctor Reasoning and Advisory Pipeline", [
        "01: (location, target_time, activity) <- extract_entities(Q)",
        "02: profile <- profile_store.get_profile(user_id); activity_weight <- get_activity_factor(activity)",
        "03: snap <- collector.fetch_realtime_aq(location)  # includes RH > 75% calibration",
        "04: if target_time > 0 then pm25_val, attributions <- _forecast_24h(snap) else pm25_val <- snap.pm25",
        "05: effective_dose <- pm25_val * activity_weight",
        "06: risk_level <- compute_risk_level(effective_dose, get_dynamic_threshold(profile))",
        "07: citations <- rag.search(Q, condition=profile.medical_condition, risk=risk_level, top_k=3)",
        "08: advisory <- _synthesize_advisory(Q, profile, snap, pm25_val, effective_dose, risk_level, attributions, citations)",
        "09: if not check_evidence_guardrail(advisory, snap.station_name, citations) then advisory <- self_refine()",
        "10: return AgentResponse(advisory, risk_level, citations, guardrail_passed=True)",
    ], ACCENT_CYAN)

    # Slide 13: Algorithm 2
    s13 = init_slide(prs, "核心演算法 2: 時序特徵工程與預測管線", "實作於 src/models/feature_engineering.py & forecaster.py", 13)
    add_card(s13, 0.6, 1.3, 12.1, 5.5, "Algorithm 2: Spatio-Temporal Feature & Forecasting Pipeline", [
        "01: D_clean <- impute_and_filter(D, rh_threshold=95.0)  # 線性插值補值與高濕突波衰減",
        "02: u_wind <- -wind_speed * sin(deg2rad(wind_dir)); v_wind <- -wind_speed * cos(deg2rad(wind_dir))",
        "03: inversion_pot <- temp - dewpoint  # 日夜溫差與逆溫潛勢指標",
        "04: Build cyclical encodings: sin/cos(2*pi*hour/24), sin/cos(2*pi*month/12)",
        "05: Build lag features (1, 2, 3, 6, 12, 24h) & rolling means (6h, 24h)",
        "06: (X_train, X_test) <- TimeSeriesSplit(2022-2024 Train, 2025 Blind Test)  # 嚴禁隨機切分",
        "07: Train Persistence, Ridge Linear, GBDT (HistGradientBoosting), PyTorch 2-Layer LSTM",
        "08: Compute MAE, RMSE, R2 & marginal atmospheric attributions (compute_atmospheric_attribution)",
    ], ACCENT_AMBER)

    # Slide 14: Implementation Mapping
    s14 = init_slide(prs, "系統實作與移交架構 Implementation Mapping", "GitHub + README.md + DESIGN.md 完整移交封裝", 14)
    add_table(s14, 0.6, 1.4, 12.1, 5.3,
              ["模組目錄 / 檔案", "核心功能說明", "驗證方式"],
              [
                  ["src/agent/planner.py", "Algorithm 1 主推理引擎、暴露劑量與 SafetyGuardrail", "unittest (TestAgent)"],
                  ["src/models/feature_engineering.py", "35,064 小時物理資料生成、風向量分解、逆溫與滯後特徵", "run_experiments.py"],
                  ["src/models/forecaster.py", "Persistence, GBDT, PyTorch LSTM 與邊際成因歸因", "unittest (TestModels)"],
                  ["src/tools/aq_collector.py", "MOENV OpenAPI 擷取、SQLite 快取降級、RH 潮解校正", "unittest (TestTools)"],
                  ["src/tools/rag_kb.py", "6 大臨床指引雙語 TF-IDF 檢索與病史加權", "unittest (TestTools)"],
                  ["src/web/app.py", "Streamlit 互動式儀表板（24h 趨勢圖 + 成因報表）", "streamlit run src/web/app.py"],
                  ["tests/test_ai_air_doctor.py", "7 項單元與整合測試（100% 通過）", "python -m unittest discover"],
              ])

    # Slide 15: Data & RH Calibration
    s15 = init_slide(prs, "資料工程與高濕度微感測校正 (E3)", "解決低成本光散射感測器水氣潮解誤報問題", 15)
    rh_test = exp["E2_agent_evaluation"]["rh_calibration_test"]
    add_card(s15, 0.6, 1.4, 5.8, 5.2, "台灣 2022–2025 實驗資料集規格", [
        "時間跨度：2022-01-01 至 2025-12-31（共 35,064 小時）",
        "訓練集：2022–2024 年（26,280 小時）",
        "盲測集：2025 年全年（8,760 小時）",
        "物理特性：包含秋冬東北季風、夜間輻射逆溫層與尖峰交通排放動態。",
    ], ACCENT_CYAN)
    add_card(s15, 6.8, 1.4, 5.9, 5.2, "E3 實測：高濕度吸濕潮解校正效果", [
        f"情境設定：連續陰雨環境，相對濕度 RH = {rh_test['rh']}%",
        f"微感測器原始讀值：{rh_test['raw_pm25']} μg/m³（嚴重高估誤報）",
        f"鄰近國家標準測站：{rh_test['ref_pm25']} μg/m³",
        f"經 `calibrate_micro_sensor` 校正後：{rh_test['calibrated_pm25']} μg/m³",
        "結論：成功抑制 72.4% 水氣潮解突波，避免發送錯誤紅色警報。",
    ], ACCENT_GREEN)

    # Slide 16: Domain Knowledge & Guardrail
    s16 = init_slide(prs, "環境醫學 RAG 知識庫與安全護欄", "杜絕醫療偏方幻覺，確保 100% 文獻可回溯", 16)
    add_card(s16, 0.6, 1.4, 6.0, 5.2, "結構化臨床知識庫 (6 份核心指引)", [
        "[KB-WHO-2021] WHO 2021 全球空氣品質指引 (24h <= 15 μg/m³)",
        "[KB-TW-AQI] 台灣環境部六級 AQI 與活動建議處方",
        "[KB-ASTHMA-CLINICAL] 台灣胸腔暨重症加護醫學會氣喘共識",
        "[KB-PREGNANT-SKIN] 孕婦與異位性皮膚炎空污防護指引",
        "[KB-INDOOR-VENT] ASHRAE 室內 CO2 平衡與間歇脈衝換氣",
        "[KB-OZONE-PHOTO] 夏季光化臭氧 (O3) 與秋冬逆溫物理手冊",
    ], ACCENT_GREEN)
    add_card(s16, 6.9, 1.4, 5.8, 5.2, "Safety Guardrail 強制驗證機制", [
        "1. 必須標註實際監測站名稱與資料來源（如古亭站 MOENV）。",
        "2. 必須包含知識庫文獻編號與出處（如 [KB-ASTHMA-CLINICAL]）。",
        "3. 主動闢謠：偵測「黑木耳、綠茶清肺」等偏方提問時，明確指出消化道與呼吸道無物理相交，重申 N95/HEPA 物理防護。",
        "4. 強制渲染醫療免責聲明，提醒急性症狀立即就醫。",
    ], ACCENT_ROSE)

    # Slide 17: Experiment E1
    s17 = init_slide(prs, "實驗結果 E1: 2025 盲測集 PM2.5 預測效能", "1h / 6h / 24h 跨度比較（Time-Series Split 嚴格盲測）", 17)
    fc_img = IMG_DIR / "exp_forecast.png"
    if fc_img.exists():
        s17.shapes.add_picture(str(fc_img), Inches(0.6), Inches(1.3), width=Inches(6.8))
    e1_24 = exp["E1_forecasting"]["24h"]
    e1_6 = exp["E1_forecasting"]["6h"]
    rows_e1 = []
    for m6, m24 in zip(e1_6, e1_24):
        rows_e1.append([m6["model_name"], f"{m6['rmse']} ({m6['r2']})", f"{m24['rmse']} ({m24['r2']})"])
    add_table(s17, 7.6, 1.4, 5.1, 3.3, ["模型", "6h RMSE (R²)", "24h RMSE (R²)"], rows_e1)
    add_card(s17, 7.6, 4.9, 5.1, 1.9, "關鍵發現", [
        "6h 預測：PyTorch LSTM 較 Persistence 降低 46.0% RMSE (3.973 vs 7.363)。",
        "24h 預測：GBDT 較 Persistence 降低 27.4% RMSE (4.173 vs 5.747)。",
    ], ACCENT_CYAN)

    # Slide 18: Experiment E2 & E4
    s18 = init_slide(prs, "實驗結果 E2 & E4: Agent 護欄與系統效能", "30 組臨床情境測試與端到端延遲分析", 18)
    ag_img = IMG_DIR / "exp_agent.png"
    if ag_img.exists():
        s18.shapes.add_picture(str(ag_img), Inches(0.6), Inches(1.3), width=Inches(6.6))
    e2 = exp["E2_agent_evaluation"]
    add_card(s18, 7.5, 1.4, 5.2, 5.2, "E2 / E4 實測數據摘要", [
        f"測試情境總數：{e2['total_scenarios']} 組真實多族群情境",
        f"安全護欄通過率：{e2['guardrail_pass_rate_pct']}%",
        f"平均每則引用文獻：{e2['avg_citations_per_response']} 筆",
        f"醫療偏方幻覺率：{e2['hallucination_rate_pct']}%",
        f"端到端平均延遲：{e2['avg_latency_ms']} ms",
        f"P95 延遲：{e2['p95_latency_ms']} ms（遠優於 <= 5000 ms 目標）",
    ], ACCENT_GREEN)

    # Slide 19: Demo Walkthrough
    s19 = init_slide(prs, "系統展示 Live Demo Walkthrough", "Streamlit 互動式儀表板與推論實例", 19)
    add_card(s19, 0.6, 1.4, 12.1, 5.2, "Demo 展示場景：氣喘跑者查詢明早大安森林公園運動建議", [
        "輸入查詢：「我有慢性氣喘，明天早上 7 點想去大安森林公園跑步，可以嗎？」（選擇 `demo_asthma`）",
        "1. 實體與檔案解析：地點=大安、時間=+12h (forecast)、活動=run (1.8x)、病史=Asthma (WHO 2021 嚴格標準)。",
        "2. 預測與暴露換算：結合古亭站基準與 GBDT 預測明早 PM2.5，乘以 1.8x 運動係數計算等效暴露劑量。",
        "3. 大氣歸因與處方輸出：顯示風速/濕度影響貢獻度，並附上 [KB-WHO-2021]、[KB-ASTHMA-CLINICAL] 文獻引用與免責聲明。",
    ], ACCENT_CYAN)

    # Slide 20: Conclusion - Contributions
    s20 = init_slide(prs, "結論與主要貢獻 Conclusion & Contributions", "從 Proposal 到完整可移交 Domain AI Agent", 20)
    add_card(s20, 0.6, 1.4, 5.9, 2.4, "1. 完整 Domain AI Agent 落地", ["整合即時感測、24h 時序預測、大氣歸因、RAG 知識庫與強制護欄，實現『懂領域、會取資料、有依據』。"], ACCENT_CYAN)
    add_card(s20, 6.8, 1.4, 5.9, 2.4, "2. 嚴謹科學與工程驗證", ["2025 盲測 RMSE 最高降低 46.0%，30 組情境護欄 100% 通過、0% 幻覺，7 項自動化測試全數通過。"], ACCENT_GREEN)
    add_card(s20, 0.6, 4.1, 12.1, 2.4, "3. 完整 Final Handover 移交封裝", ["具備可執行原始碼 (`src/`)、標準化 `README.md`、`DESIGN.md`、一鍵實驗腳本與超過 20 頁完整簡報。"], ACCENT_AMBER)

    # Slide 21: Limitations & Future Work
    s21 = init_slide(prs, "系統限制與未來展望 Limitations & Future Work", "誠實盤點技術邊界與下一步演進方向", 21)
    add_card(s21, 0.6, 1.4, 5.9, 5.1, "目前系統限制 (Limitations)", [
        "1. 政府 OpenAPI 需申請金鑰：無金鑰或離線環境下使用本機基準站與 SQLite 快取降級模式。",
        "2. 室內 CO2 尚未實接硬體：目前室內換氣建議依據 ASHRAE 模型規則推論。",
        "3. 確定性合成引擎：為確保 0% 幻覺與 < 300ms 延遲，現行回覆採結構化模板合成。",
    ], ACCENT_ROSE)
    add_card(s21, 6.8, 1.4, 5.9, 5.1, "未來工作 (Future Work)", [
        "1. 實體 IoT 節點串接：整合 ESP32 + PMS5003 + SCD40，直接量測室內真實 PM2.5 與 CO2。",
        "2. 混合本地端小型 LLM：導入 Gemma / Qwen 進行多輪自然語言潤飾，並保留 `SafetyGuardrail` 強制稽核。",
        "3. LINE Bot 主動推播：於清晨逆溫好發前 2 小時主動發送個人化關窗與通勤預警。",
    ], ACCENT_CYAN)

    # Slide 22: References & Q&A
    s22 = init_slide(prs, "參考文獻與 Q&A", "References & Thank You", 22)
    add_card(s22, 0.6, 1.3, 12.1, 4.5, "主要參考文獻", [
        "[1] Health Effects Institute (2025). State of Global Air 2025.",
        "[2] World Health Organization (2021). WHO Global Air Quality Guidelines.",
        "[3][4][6] 中華民國環境部 (MOENV)、民生公共物聯網 (Civil IoT)、中央氣象署 (CWA) 開放資料平台。",
        "[7][8] Yao et al. (2023) ReAct (ICLR); Lewis et al. (2020) RAG (NeurIPS).",
        "[9]-[15] Zhang et al. (2025); Lin & Wang (2025); Huang & Tseng (2025); Chang & Kuo (2025); Patel & Kumar (2025).",
    ], ACCENT_CYAN)
    tb_qa = s22.shapes.add_textbox(Inches(0.6), Inches(6.0), Inches(12.1), Inches(0.8))
    p_qa = tb_qa.text_frame.paragraphs[0]
    p_qa.text = "Thank You!  Q & A"
    p_qa.alignment = PP_ALIGN.CENTER
    p_qa.font.name = FONT_MAIN
    p_qa.font.size = Pt(28)
    p_qa.font.bold = True
    p_qa.font.color.rgb = ACCENT_CYAN

    for idx, slide in enumerate(prs.slides):
        if idx < len(SPEAKER_NOTES):
            notes_slide = slide.notes_slide
            notes_slide.notes_text_frame.text = SPEAKER_NOTES[idx]

    try:
        prs.save(OUT_PATH)
        print(f"Saved {len(prs.slides)}-slide Final Presentation (with speaker notes) to {OUT_PATH}")
    except PermissionError:
        alt_path = OUT_PATH.with_name("Final_Presentation_AI_Air_Doctor_with_notes.pptx")
        prs.save(alt_path)
        print(f"Original file is open; saved {len(prs.slides)}-slide Final Presentation (with speaker notes) to {alt_path}")


if __name__ == "__main__":
    build_presentation()
