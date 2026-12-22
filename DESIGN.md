# DESIGN.md — AI Air Doctor 系統設計與開發移交文件

> **專案狀態**：Final Handover 階段（已完成實作、測試、實驗驗證與移交封裝）  
> **指導教授**：陳煥 教授  
> **開發團隊**：7115093066_楊禾睿、7115093063_徐崇皓、7115064183_謝秉樺、7115064202_譚人傑  
> **維護規範**：本文件依據「標準移交鏈條（Standard Handover Pipeline）」編撰，確保即使原開發者不在，下一位開發者仍能透過 `GitHub + README.md + DESIGN.md` 理解、執行、驗證並繼續開發此專題。

---

## 移交導引鏈條（Handover Pipeline Overview）
```
Problem ──> Requirements ──> Architecture ──> Components ──> Data
  └──> AI/Analytics ──> Domain Knowledge ──> Algorithm ──> Implementation Mapping
         └──> How to Run ──> Results, Evaluation & Limitations
```

---

## 1. Problem（核心問題定義）
空氣污染（PM2.5、O₃、NO₂）為全球第二大早逝風險因子。現有解決方案存在三大斷層：
1. **數值與行動脫節**：官方監測 App 僅呈現 AQI 數值，未結合個人病史（氣喘、COPD、孕婦、長者）與活動換氣強度（靜態 vs 跑步）。
2. **純模型無語意**：傳統時序模型（LSTM/GBDT）僅輸出數值預測，缺乏大氣物理成因解釋。
3. **通用 LLM 醫療幻覺**：未接軌即時 IoT 數據與臨床實證規範的通用聊天機器人，易捏造無科學根據的飲食或防護偏方。

---

## 2. Requirements（系統需求規範）
### 2.1 功能性需求（Functional Requirements）
* **FR-1（即時多源感知與高濕度校正）**：支援依地標/測站名稱擷取環境部標準站與 Civil IoT 微感測數據，並在相對濕度 `RH > 75%` 時自動執行吸濕潮解校正。
* **FR-2（前瞻趨勢預報）**：提供未來 1、6、24 小時 PM2.5 濃度預測（支援 Persistence、Ridge、GBDT 與 PyTorch LSTM）。
* **FR-3（大氣成因歸因）**：透過邊際特徵擾動計算（SHAP-style Attribution），量化風速、濕度與逆溫潛勢對預測值的貢獻（μg/m³）。
* **FR-4（個人化暴露換算）**：依據 SQLite 個人健康檔案與活動換氣係數（1.0x–1.8x）計算等效暴露劑量，對敏感族群自動切換 WHO 2021 嚴格門檻。
* **FR-5（臨床 RAG 與安全護欄）**：檢索結構化環境醫學知識庫，強制每則建議包含測站來源、文獻引用編號與醫療免責聲明；未通過護欄者觸發自我修正。

### 2.2 非功能性需求（Non-Functional Requirements）
* **NFR-1（低延遲推論）**：端到端 Agent 推論平均延遲 $\le 1$ 秒（實測 286.79 ms）。
* **NFR-2（離線容錯與快取降級）**：當 OpenAPI 連線逾時（> 3s）或離線時，自動降級讀取 SQLite `aq_cache` 或本地基準站資料。
* **NFR-3（隱私保護）**：個人病史僅儲存於本機 SQLite（`data/user_profiles.db`）。

---

## 3. Architecture（系統總體架構）
系統遵循八步式模組解耦架構（①–⑧）：

```mermaid
flowchart TB
    subgraph L1["①② Client & Profiling Layer"]
        UI["Streamlit Dashboard (src/web/app.py)"]
        U_DB[("SQLite: user_profiles.db")]
    end

    subgraph L2["③ Reasoning Core"]
        AGENT["AirDoctorAgent (src/agent/planner.py)"]
        GUARD["SafetyGuardrail & Self-Refine"]
    end

    subgraph L3["④⑤⑥ Tools, ML & Domain Knowledge"]
        COLL["MeteoDataCollector + RH Calibration"]
        ML["GBDT / PyTorch LSTM + Attribution"]
        RAG["MedicalRAGRetriever (TF-IDF + Boost)"]
    end

    subgraph L4["⑦⑧ Storage & External Data"]
        API["MOENV OpenAPI / Civil IoT / CWA"]
        KB[("data/kb/clinical_guidelines.json")]
        CACHE[("SQLite: aq_cache.db")]
    end

    UI <--> AGENT
    AGENT <--> U_DB
    AGENT <--> COLL & ML & RAG
    AGENT --> GUARD --> UI
    COLL <--> API & CACHE
    RAG <--> KB
```

---

## 4. Components（各子組件規格與實作對應）

| 組件編號 | 類別 / 函式名稱 | 核心職責 | 實作檔案路徑 |
| :---: | :--- | :--- | :--- |
| **C-1** | `AirDoctorAgent` | 意圖解析、時態路由、暴露劑量計算與護欄驗證 | `src/agent/planner.py` |
| **C-2** | `MeteoDataCollector` | 多源空品/氣象擷取、SQLite 快取與高濕度微感測校正 | `src/tools/aq_collector.py` |
| **C-3** | `UserProfileStore` | 本機 SQLite 個人病史與敏感族群（WHO 門檻）管理 | `src/tools/user_profile.py` |
| **C-4** | `MedicalRAGRetriever` | 雙語分詞 TF-IDF + 病史加權之臨床指引檢索器 | `src/tools/rag_kb.py` |
| **C-5** | `build_features` | 風向量正交分解、日夜週期編碼、逆溫潛勢與滯後特徵 | `src/models/feature_engineering.py` |
| **C-6** | `GBDTForecaster` / `LSTMForecaster` | 24 小時 PM2.5 回歸預測與大氣成因歸因分析 | `src/models/forecaster.py` |
| **C-7** | `Streamlit App` | 互動式查詢介面、24h 趨勢圖與歸因報表展示 | `src/web/app.py` |

---

## 5. Data（資料來源、前處理與儲存規格）
* **即時/基準資料**：台灣環境部 OpenAPI（`aqx_p_432`）、Civil IoT 微型感測器與中央氣象署觀測數據。
* **實驗資料集**：`data/taiwan_aq_2022_2025.csv`（2022-01-01 至 2025-12-31，共 35,064 小時筆數），嚴格採用 **Time-based Split**（2022–2024 訓練，2025 全年 8,760 小時盲測）。
* **前處理**：線性插值補值、高濕度異常過濾（`RH > 95%` 衰減校正）、風向正交分解（$u, v$）、日夜週期（$\sin/\cos$）與逆溫潛勢（$\Delta T = T - T_d$）。

---

## 6. AI & Analytics（預測模型與歸因引擎）
* **Persistence Baseline**：以 `pm25_lag_1` 作為恆常基準。
* **Ridge Linear**：L2 正則化線性基準模型。
* **GBDT (`HistGradientBoostingRegressor`)**：`max_iter=200, max_depth=6, learning_rate=0.05`。
* **PyTorch LSTM (`_LSTMNet`)**：2 層 LSTM（`hidden_dim=64, dropout=0.2`），搭配 `StandardScaler` 對特徵與目標值雙向標準化訓練。
* **大氣成因歸因 (`compute_atmospheric_attribution`)**：以乾淨大氣基準線（風速 3.0 m/s、逆溫潛勢 7.0）進行特徵邊際擾動，輸出前四大影響因子之 μg/m³ 貢獻度。

---

## 7. Domain Knowledge（領域知識庫）
收錄於 `data/kb/clinical_guidelines.json`（6 大核心結構化文獻）：
1. `KB-WHO-2021`：WHO 2021 全球空氣品質指引（PM2.5 24h <= 15 μg/m³）。
2. `KB-TW-AQI`：台灣環境部六級 AQI 活動建議指引。
3. `KB-ASTHMA-CLINICAL`：台灣胸腔暨重症加護醫學會氣喘與 COPD 環境防護共識。
4. `KB-PREGNANT-SKIN`：孕婦與異位性皮膚炎空污暴露防護指引。
5. `KB-INDOOR-VENT`：ASHRAE 室內 CO₂ 平衡與間歇脈衝式換氣 / CADR 指引。
6. `KB-OZONE-PHOTO`：夏季光化臭氧（O₃）與秋冬輻射逆溫物理防護手冊。

---

## 8. Algorithm（核心演算法實作對應）
* **Algorithm 1** 實作於 `src/agent/planner.py` 之 `AirDoctorAgent.run()`：
  `extract_entities` → `fetch_realtime_aq` → `_forecast_24h` → `effective_dose = pm25 * activity_weight` → `get_dynamic_threshold` → `rag.search` → `_synthesize_advisory` → `check_evidence_guardrail`。
* **Algorithm 2** 實作於 `src/models/feature_engineering.py` 與 `src/models/forecaster.py`。

---

## 9. Implementation Mapping（完整目錄結構）
```text
IOT_group_proposal/
├── data/
│   ├── kb/clinical_guidelines.json    # 結構化環境醫學知識庫
│   ├── taiwan_aq_2022_2025.csv       # 2022-2025 時序實驗資料集
│   └── experiment_results.json       # E1-E4 實測數據輸出
├── docs/
│   ├── proposal.md                   # 期中提案文件
│   ├── final_report.md               # 期末完整結案報告
│   ├── Final_Presentation_AI_Air_Doctor.pptx  # 期末簡報 (22 頁)
│   ├── video_script.md               # 期末 >10 分鐘影片簡報與 Demo 腳本
│   └── img/                          # 架構圖、流程圖與實驗結果圖
├── scripts/
│   ├── diagrams.py                   # 架構圖與流程圖生成器
│   ├── run_experiments.py            # E1-E4 實驗自動化與繪圖腳本
│   └── build_final_pptx.py           # 期末簡報 (>20頁) 自動生成器
├── src/
│   ├── agent/planner.py              # Algorithm 1 主推理與安全護欄
│   ├── models/                       # Algorithm 2 特徵工程與預測模型
│   ├── tools/                        # OpenAPI 擷取、SQLite 檔案與 RAG
│   └── web/app.py                    # Streamlit 互動式儀表板
├── tests/
│   └── test_ai_air_doctor.py         # 7 項單元與整合測試
├── DESIGN.md                         # 本系統設計移交文件
├── README.md                         # 專案說明與執行手冊
└── requirements.txt                  # Python 套件清單
```

---

## 10. How to Run（驗證與執行）
1. 安裝套件：`pip install -r requirements.txt`
2. 執行測試：`python -m unittest discover -s tests -v`（7 tests OK）
3. 執行實驗：`python scripts/run_experiments.py`
4. 啟動介面：`streamlit run src/web/app.py`

---

## 11. Results, Evaluation & Limitations（實測結果與系統限制）
### 11.1 實測結果（詳見 `data/experiment_results.json`）
* **24h 預測效能**：GBDT RMSE = **4.173 μg/m³**（R² = 0.7887），較 Persistence (5.747) 降低 **27.4%**；6h 預測 PyTorch LSTM RMSE = **3.973 μg/m³**（R² = 0.8085），較 Persistence (7.363) 降低 **46.0%**。
* **Agent 品質與延遲**：30 組情境測試中，護欄通過率 **100.0%**、幻覺率 **0.0%**、平均延遲 **286.79 ms**。

### 11.2 系統限制與未來工作（Limitations & Future Work）
1. **即時 API 金鑰依賴**：環境部 OpenAPI 需申請 `api_key`，未提供時系統自動切換為基準站模擬與 SQLite 快取模式。
2. **室內感測整合**：目前室內防護以室外數據結合間歇換氣策略推論，未來可串接 ESP32 + PMS5003/SCD40 實體感測節點取得真實室內 CO₂。
3. **LLM 自然語言彈性**：目前核心推理管線採確定性實體擷取與模板合成以確保 0% 幻覺與低延遲，未來可整合本地端小型 LLM（如 Gemma/Qwen）提升多輪對話豐富度，並維持同一套 `SafetyGuardrail` 進行強制驗證。
