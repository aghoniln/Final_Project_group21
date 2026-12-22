# 🌫️ AI Air Doctor: 領域智慧空品健康代理人 (Final Handover)

**結合多源 IoT 感測數據、大氣物理機器學習預測與環境醫學知識的個人化 Domain AI Agent**

> **專案定位核心公式**：  
> `AI Agent (ReAct) + Domain Knowledge (WHO & AQI) + Data Analytics (GBDT/LSTM + Attribution) + Real-World Application`
>
> 🌐 **線上永久 Demo 網址**：[`https://aghoniln-final-project-group21-srcwebapp-qpognw.streamlit.app/`](https://aghoniln-final-project-group21-srcwebapp-qpognw.streamlit.app/)

---

## 專題簡介
**AI Air Doctor** 是一個專為空氣品質與呼吸健康打造的垂直領域智慧代理人（Domain AI Agent）。  
系統整合台灣環境部 OpenAPI、民生公共物聯網（Civil IoT）感測數據、24 小時時序預測模型（GBDT / PyTorch LSTM）與環境醫學 RAG 知識庫，並透過動態暴露劑量換算與安全護欄（Safety Guardrail），為氣喘、COPD、孕婦、長者與戶外運動族群提供 **100% 附帶測站與醫學文獻依據** 的個人化防護建議。

---

## Installation（環境安裝）

```bash
# 1. 取得專案程式碼
git clone https://github.com/aghoniln/IOT_group_proposal.git
cd IOT_group_proposal

# 2. 建立並啟動 Python 虛擬環境 (Python 3.11+)
python -m venv venv
.\venv\Scripts\activate   # Windows
# source venv/bin/activate # macOS / Linux

# 3. 安裝相依套件
pip install -r requirements.txt
```

---

## How to Run（執行、測試與實驗重現）

### 1. 執行單元與整合測試
```bash
python -m unittest discover -s tests -v
```

### 2. 執行期末評估實驗（E1–E4）與圖表生成
```bash
python scripts/run_experiments.py
```
執行後會產生 2022–2025 測站時序資料集 `data/taiwan_aq_2022_2025.csv`、實驗結果 `data/experiment_results.json`，以及評估圖表 `docs/img/exp_forecast.png`、`docs/img/exp_agent.png`。

### 3. 啟動互動式 Web Demo（Streamlit）
```bash
streamlit run src/web/app.py
```

---

## Demo（系統展示與實例輸出）

### A. 線上永久 Web Demo（Streamlit Community Cloud）
- 🌐 **公開展示網址**：[`https://aghoniln-final-project-group21-srcwebapp-qpognw.streamlit.app/`](https://aghoniln-final-project-group21-srcwebapp-qpognw.streamlit.app/)

或於本機啟動 `streamlit run src/web/app.py` 後，於瀏覽器開啟 `http://localhost:8501`：
1. **左側邊欄**：切換個人健康檔案（如 `林先生（氣喘跑者）`、`陳奶奶（長者）`、`張小姐（孕婦）`、`王同學（一般成人）`），系統自動套用 WHO 2021 嚴格標準或台灣 AQI 標準。
2. **主畫面提問區**：輸入自然語言問題（例如：「我有慢性氣喘，明天早上 7 點想去大安森林公園跑步，可以嗎？」），即時顯示：
   - 目標地點、PM2.5 濃度、活動加權暴露劑量與風險等級
   - 未來 24 小時 PM2.5 趨勢折線圖
   - 大氣氣象成因歸因表（風速、相對濕度貢獻度）
   - 100% 附帶測站來源、醫學文獻編號與免責聲明之個人化處方

### B. 命令列快速 Demo（無需瀏覽器）
```bash
python -c "from src.agent.planner import AirDoctorAgent; print(AirDoctorAgent().run('我有慢性氣喘，明天早上 7 點想去大安森林公園跑步，可以嗎？', 'demo_asthma').advisory_text)"
```

### C. 簡報與影片（Final Video）
- **簡報旁白影片（17 分 37 秒）**：[docs/Final_Presentation_AI_Air_Doctor.mp4](docs/Final_Presentation_AI_Air_Doctor.mp4)
- **YouTube 實機錄製腳本（含 Demo 操作步驟）**：[docs/video_script.md](docs/video_script.md)

### 4. 重新編譯提案與期末簡報 / 文件
```bash
python scripts/diagrams.py
python scripts/build_final_pptx.py
```

---

## 實驗結果摘要（Experiments Summary）

| 實驗項目 | 核心指標 | 實測結果 |
|---|---|---|
| **E1: 6 小時 PM2.5 預測 (2025 盲測)** | RMSE / R² | **PyTorch LSTM: 3.973 μg/m³ (R² = 0.8085)**，較 Persistence (7.363) 降低 **46.0%** 誤差 |
| **E1: 24 小時 PM2.5 預測 (2025 盲測)** | RMSE / R² | **GBDT: 4.173 μg/m³ (R² = 0.7887)**，較 Persistence (5.747) 降低 **27.4%** 誤差 |
| **E2: Agent 臨床護欄與引用率 (30 情境)** | 護欄通過率 / 幻覺率 | **100.0% 通過率**、平均每則回覆 **3.0 筆** 醫學文獻引用、**0.0%** 偏方幻覺 |
| **E3: 高濕度微感測器校正 (RH=95%)** | 潮解誤報抑制 | 原始突波 `110.0 μg/m³` → 物理校正為 **`30.31 μg/m³`** |
| **E4: 端到端推論延遲** | 平均 / P95 延遲 | 平均 **286.79 ms**（P95: **305.45 ms**） |

---

## 期末交付清單（Final Handover Package）
- **Source Code**：[src/](src/)（`agent/`, `models/`, `tools/`, `web/`）與 [tests/](tests/)
- **設計移交文件**：[DESIGN.md](DESIGN.md)（完整 11 步移交鏈條與 Implementation Mapping）
- **期末完整報告**：[docs/final_report.md](docs/final_report.md)
- **期末簡報（22 頁 > 20 頁）**：[docs/Final_Presentation_AI_Air_Doctor.pptx](docs/Final_Presentation_AI_Air_Doctor.pptx)
- **YouTube 簡報與 Demo 腳本（> 10 分鐘）**：[docs/video_script.md](docs/video_script.md)

---

## 小組成員與分工
> **指導教授**：陳煥 教授

| 姓名與學號 | 負責角色與模組 | 核心工作項目 |
|---|---|---|
| **7115093066_楊禾睿** (組長) | Agent 核心調度與推理架構 | ReAct 狀態機、Tool 管線、安全護欄與反思機制 |
| **7115093063_徐崇皓** | 資料工程與時序分析引擎 | 環境部/氣象署 API 串接、特徵工程、GBDT/LSTM 與歸因分析 |
| **7115064183_謝秉樺** | 領域知識與 RAG 系統 | WHO 2021/AQI 規範整理、TF-IDF/向量檢索庫與臨床對齊 |
| **7115064202_譚人傑** | 架構設計與文件交付 | 系統架構/流程圖、DESIGN.md、實驗自動化與 Final PPT/Handover |

---

## 免責聲明
本系統僅供個人化環境暴露評估與生活防護參考，不具備臨床醫師醫療診斷或處方效力。如有胸悶、氣喘加劇等急性症狀，請立即就醫。
