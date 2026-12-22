"""Build an authentic IEEE Two-Column Conference Style Word Draft: docs/Final_Conference_Paper_IEEE.docx."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parents[1]
IMG_DIR = ROOT_DIR / "docs" / "img"
OUT_DOCX = ROOT_DIR / "docs" / "Final_Conference_Paper_IEEE.docx"

FONT_EN = "Times New Roman"
FONT_ZH = "Microsoft JhengHei"


def set_run(run, size: float = 9.5, bold: bool = False, italic: bool = False, color: str | None = None) -> None:
    run.font.name = FONT_EN
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), FONT_EN)
    rfonts.set(qn("w:hAnsi"), FONT_EN)
    rfonts.set(qn("w:eastAsia"), FONT_ZH)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_p(doc: Document, text: str = "", size: float = 9.5, bold: bool = False, italic: bool = False,
          align=WD_ALIGN_PARAGRAPH.JUSTIFY, before: float = 0, after: float = 4, indent: float = 0):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.08
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Inches(indent)
    if text:
        set_run(p.add_run(text), size=size, bold=bold, italic=italic)
    return p


def add_ieee_heading(doc: Document, text: str) -> None:
    add_p(doc, text, size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=8, after=3)


def add_ieee_sub(doc: Document, text: str) -> None:
    add_p(doc, text, size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, before=5, after=2)


def set_two_columns(section, num_cols: int = 2, space_inches: float = 0.25) -> None:
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num_cols))
    cols.set(qn("w:space"), str(int(space_inches * 1440)))


def set_cell_rule(cell, top=None, bottom=None) -> None:
    tcpr = cell._element.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "bottom", "left", "right"):
        el = OxmlElement(f"w:{side}")
        spec = top if side == "top" else (bottom if side == "bottom" else None)
        if spec:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), spec)
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        else:
            el.set(qn("w:val"), "none")
        borders.append(el)
    tcpr.append(borders)


def add_ieee_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]]) -> None:
    add_p(doc, caption, size=8.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=5, after=2)
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.space_after = Pt(1.5)
        set_run(p.add_run(h), size=8.0, bold=True)
        set_cell_rule(c, top="10", bottom="4")
    for r_i, row in enumerate(rows):
        cells = t.add_row().cells
        last = r_i == len(rows) - 1
        for i, val in enumerate(row):
            c = cells[i]
            c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            set_run(p.add_run(str(val)), size=8.0)
            set_cell_rule(c, bottom="10" if last else None)
    add_p(doc, "", after=3)


def add_ieee_fig(doc: Document, img_name: str, caption: str, width_in: float = 3.15) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.add_run().add_picture(str(IMG_DIR / img_name), width=Inches(width_in))
    add_p(doc, caption, size=8.5, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER, after=5)


def build_ieee_docx() -> None:
    with open(ROOT_DIR / "data" / "experiment_results.json", "r", encoding="utf-8") as f:
        exp = json.load(f)

    doc = Document()
    # Section 0: Single-column IEEE Title & Author Header
    sec0 = doc.sections[0]
    sec0.page_width = Inches(8.5)
    sec0.page_height = Inches(11.0)
    sec0.top_margin = Inches(0.75)
    sec0.bottom_margin = Inches(0.75)
    sec0.left_margin = Inches(0.65)
    sec0.right_margin = Inches(0.65)

    add_p(
        doc,
        "AI Air Doctor: A Domain AI Agent Integrating IoT Sensing, Explainable Time-Series Forecasting, and Environmental Medicine RAG for Personalized Health Advisory",
        size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=6,
    )
    add_p(
        doc,
        "Ho-Jui Yang, Chung-Hao Hsu, Ping-Hua Hsieh, Jen-Chieh Tan, and Huan Chen*",
        size=10.5, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, after=2,
    )
    add_p(
        doc,
        "Department of Computer Science and Engineering, National Chung Hsing University, Taichung, Taiwan\n"
        "Target Venues: ICEIB 2027 / IEEE ICCE-TW 2027 / ICIEQCIM 2027",
        size=9.0, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=8,
    )

    # Section 1: Two-Column IEEE Body
    sec1 = doc.add_section(WD_SECTION.CONTINUOUS)
    set_two_columns(sec1, num_cols=2, space_inches=0.22)

    # Abstract & Index Terms
    p_abs = add_p(doc, "", size=9.0, after=4)
    set_run(p_abs.add_run("Abstract—"), size=9.0, bold=True, italic=True)
    set_run(
        p_abs.add_run(
            "Ambient air pollution is the second leading global risk factor for premature mortality, causing 7.9 million deaths annually. "
            "Existing monitoring apps broadcast passive AQI values without physiological dose personalization, while pure ML forecasters lack interpretability "
            "and general-purpose LLMs suffer from medical hallucinations. We present AI Air Doctor, an end-to-end Domain AI Agent integrating "
            "(i) geocoding-enabled nearest-station retrieval with hygroscopic humidity calibration (RH > 75%), (ii) a dual-track 24-hour PM2.5 forecasting engine "
            "(GBDT and PyTorch LSTM) with marginal atmospheric attribution, and (iii) a clinical RAG module grounded in WHO 2021 and Taiwan AQI guidelines, "
            "enforced by a deterministic Safety Guardrail. On a 35,064-hour Taiwan dataset (2022–2025 blind split) and 30 clinical scenarios, our system reduces "
            "6-hour and 24-hour RMSE by 46.0% and 27.4% over Persistence while achieving 100.0% guardrail pass rate, 0.0% hallucination, and 286.79 ms mean latency."
        ),
        size=9.0, bold=True,
    )

    p_kw = add_p(doc, "", size=9.0, after=6)
    set_run(p_kw.add_run("Index Terms—"), size=9.0, bold=True, italic=True)
    set_run(p_kw.add_run("Domain AI Agent, air quality forecasting, IoT sensor calibration, RAG, environmental medicine, safety guardrail."), size=9.0, italic=True)

    # I. INTRODUCTION
    add_ieee_heading(doc, "I. INTRODUCTION")
    add_p(doc, "According to the State of Global Air 2025 report [1], air pollution accounts for 7.9 million premature deaths annually, 86% of which stem from cardiovascular and chronic respiratory diseases [2]. In western Taiwan, winter northeast monsoons and lee-side subsidence inversions behind the Central Mountain Range trap PM2.5 at hazardous levels, threatening over two million residents with asthma or COPD.", indent=0.18)
    add_p(doc, "Despite dense monitoring networks operated by Taiwan MOENV [3] and Civil IoT [4, 5], citizens seek actionable personal guidance (e.g., whether an asthma patient can jog outdoors at 07:00 tomorrow) rather than raw concentration tables. Existing apps lack physiological dose modeling, deep forecasters [11, 12] lack semantic explanations, and general LLMs hallucinate unverified remedies. Our contributions are: (1) an eight-module Domain AI Agent architecture; (2) Nominatim geocoding + Haversine nearest-station matching with RH > 75% calibration; (3) a 2022–2025 time-split forecasting and attribution pipeline; and (4) a 100%-cited clinical RAG Safety Guardrail.", indent=0.18)

    # II. RELATED WORK
    add_ieee_heading(doc, "II. RELATED WORK")
    add_p(doc, "Prior work spans numerical time-series forecasting (XGBoost [13], CNN-LSTM [11], TFT [12] with SHAP [14]) and LLM-based agents using ReAct [7] and RAG [8]. As shown in Table I, existing systems either target macro policy [9], omit multi-hour forecasting [10], or lack strict clinical citation guardrails [15].", indent=0.18)
    add_ieee_table(
        doc,
        "TABLE I. COMPARISON OF RECENT AIR-QUALITY AI SYSTEMS",
        ["Study", "Method", "24h Forecast", "Guardrail"],
        [
            ["Zhang et al. [9]", "Instructor-Worker", "No", "No"],
            ["Lin & Wang [10]", "LLM + MCP", "No", "No"],
            ["Huang [11]", "CNN-LSTM", "Yes", "No"],
            ["Patel [15]", "Multi-Agent", "Partial", "Partial"],
            ["Ours", "ReAct+ML+RAG", "Yes (1–24h)", "100% Cited"],
        ],
    )

    # III. PROPOSED SYSTEM & DOMAIN DESIGN
    add_ieee_heading(doc, "III. PROPOSED SYSTEM AND DOMAIN DESIGN")
    add_ieee_sub(doc, "A. Environmental Medicine Principles")
    add_p(doc, "Five domain principles govern our design: (1) Effective exposure dose scales with exercise ventilation (Dose_eff = PM2.5 * w_act, w_act in [1.0, 1.8]); (2) Sensitive groups (Asthma, COPD, Pregnant, Elderly) have no safe threshold and switch automatically to WHO 2021 limits (15/30/50 ug/m3) [2]; (3) Micro-environmental variance is resolved via Nominatim geocoding and Haversine nearest-station search; (4) Wind vectors (u, v) and inversion potential (T - Td) capture atmospheric stagnation; and (5) Proactive 24h alerts maximize exposure reduction.", indent=0.18)

    add_ieee_sub(doc, "B. Architecture, Calibration, and Guardrails")
    add_p(doc, "Fig. 1 and Fig. 2 present the eight-module architecture and runtime flowchart. When RH > 75%, low-cost optical sensors suffer hygroscopic swelling; we apply physical correction calibrated against the nearest MOENV reference. Every generated advisory must pass check_evidence_guardrail (verifying station source, clinical citation, and medical disclaimer) or undergo self-refinement.", indent=0.18)
    add_ieee_fig(doc, "architecture.png", "Fig. 1. Eight-module decoupled AI Air Doctor architecture.")
    add_ieee_fig(doc, "flowchart.png", "Fig. 2. End-to-end processing flowchart with guardrail loop.", width_in=2.5)

    # IV. EXPERIMENTAL RESULTS
    add_ieee_heading(doc, "IV. EXPERIMENTAL RESULTS")
    add_ieee_sub(doc, "A. E1: 2025 Blind-Test PM2.5 Forecasting")
    add_p(doc, "We evaluate on a 35,064-hour Taiwan dataset (2022–2024 train: 26,280 h; 2025 blind test: 8,760 h). As shown in Table II and Fig. 3, PyTorch LSTM reduces 6h RMSE by 46.0% (3.973 vs. 7.363 ug/m3), and GBDT reduces 24h RMSE by 27.4% (4.173 vs. 5.747 ug/m3).", indent=0.18)

    rows_e1 = []
    for h in ("1h", "6h", "24h"):
        for m in exp["E1_forecasting"][h]:
            rows_e1.append([h, m["model_name"], f"{m['mae']:.2f}", f"{m['rmse']:.2f}", f"{m['r2']:.3f}"])
    add_ieee_table(doc, "TABLE II. E1 2025 BLIND-TEST FORECASTING RESULTS", ["Hor.", "Model", "MAE", "RMSE", "R2"], rows_e1)
    add_ieee_fig(doc, "exp_forecast.png", "Fig. 3. E1 2025 blind-test RMSE comparison.")

    add_ieee_sub(doc, "B. E2–E4: Guardrail, Calibration, and Latency")
    e2 = exp["E2_agent_evaluation"]
    rh = e2["rh_calibration_test"]
    add_p(doc, f"Across 30 clinical scenarios (Fig. 4), AI Air Doctor achieved {e2['guardrail_pass_rate_pct']}% guardrail pass rate, {e2['avg_citations_per_response']} citations/reply, {e2['hallucination_rate_pct']}% hallucination, and {e2['avg_latency_ms']} ms mean latency (P95: {e2['p95_latency_ms']} ms). Under RH=95%, a {rh['raw_pm25']} ug/m3 spike was calibrated to {rh['calibrated_pm25']} ug/m3.", indent=0.18)
    add_ieee_fig(doc, "exp_agent.png", "Fig. 4. E2 clinical grounding and guardrail evaluation.")

    # V. CONCLUSION
    add_ieee_heading(doc, "V. CONCLUSION AND FUTURE WORK")
    add_p(doc, "We presented AI Air Doctor, an end-to-end Domain AI Agent verified by 8 unit/integration tests and a live Streamlit web application. Future work will integrate ESP32 indoor CO2/PM2.5 hardware nodes and local LLMs under the same deterministic Safety Guardrail.", indent=0.18)

    # REFERENCES
    add_ieee_heading(doc, "REFERENCES")
    refs = [
        "[1] Health Effects Institute, \"State of Global Air 2025,\" Boston, MA, 2025.",
        "[2] World Health Organization, \"WHO Global Air Quality Guidelines,\" Geneva, 2021.",
        "[3] MOENV Taiwan, \"Air Quality Open Data Platform,\" 2025.",
        "[4] NSTC & MOENV, \"Civil IoT Taiwan Data Service Platform,\" 2025.",
        "[5] L. J. Chen et al., \"Civil IoT Taiwan,\" IEEE Commun. Mag., vol. 58, no. 12, pp. 48–54, 2020.",
        "[7] S. Yao et al., \"ReAct,\" in Proc. ICLR, 2023.",
        "[8] P. Lewis et al., \"RAG,\" in Proc. NeurIPS, vol. 33, pp. 9459–9474, 2020.",
        "[9] W. Zhang et al., \"Instructor-Worker LLM for Air Quality,\" arXiv:2501.12903, 2025.",
        "[10] H. Lin and Y. Wang, \"LLM Air Quality Interface via MCP,\" arXiv:2502.08819, 2025.",
        "[11] K. C. Huang and C. H. Tseng, \"Hybrid CNN-LSTM PM2.5 Forecasting,\" Atmos. Environ., 2025.",
        "[12] Y. T. Chang and P. H. Kuo, \"Extreme Air Pollution via TFT,\" Environ. Model. Softw., 2025.",
        "[13] T. Chen and C. Guestrin, \"XGBoost,\" in Proc. ACM SIGKDD, pp. 785–794, 2016.",
        "[14] S. M. Lundberg and S. I. Lee, \"SHAP,\" in Proc. NeurIPS, 2017.",
        "[15] R. Patel and S. Kumar, \"Multi-Agent AQI Framework,\" in Proc. PerIoT, 2025.",
    ]
    for r in refs:
        add_p(doc, r, size=8.0, align=WD_ALIGN_PARAGRAPH.LEFT, after=1.5)

    doc.save(OUT_DOCX)
    print(f"Saved IEEE two-column conference paper to {OUT_DOCX}")


if __name__ == "__main__":
    build_ieee_docx()
