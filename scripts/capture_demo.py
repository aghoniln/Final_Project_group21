"""Capture live Streamlit Demo screenshots from http://localhost:8501, generate TTS narration, and splice into MP4."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT_DIR / "docs" / "video_assets"
DEMO_DIR = ASSETS_DIR / "demo"
SEGMENTS_DIR = ASSETS_DIR / "segments"
OUT_MP4 = ROOT_DIR / "docs" / "Final_Presentation_AI_Air_Doctor.mp4"

VOICE = "zh-TW-HsiaoChenNeural"
RATE = "-10%"

DEMO_SCENES = [
    (
        "demo_01",
        "現在大家看到的是我們實際運行在瀏覽器網址 localhost 8501 的 AI Air Doctor 互動式系統畫面。"
        "首先我們以左側預設的「林先生（氣喘跑者）」進行測試，輸入「我有慢性氣喘，明天早上 7 點想去大安森林公園跑步，可以嗎？」。"
        "畫面最上方即時顯示出目標地點大安、預測 PM2.5 濃度、活動加權暴露劑量，以及依據 WHO 2021 嚴格標準判定的高風險等級，並附上完整行動處方。",
    ),
    (
        "demo_02",
        "接著往下捲動畫面，左側自動繪製出未來 24 小時 PM2.5 濃度變化趨勢折線圖，讓使用者掌握何時適合外出；"
        "右側則是大氣氣象成因歸因表，清楚量化風速擴散條件與相對濕度的貢獻度，同時下方也強制附上可追溯的測站與臨床文獻引用。",
    ),
    (
        "demo_03",
        "接下來我們測試任意地名搜尋功能，在輸入框輸入「我現在想去中興大學散步，空氣品質好嗎？」。"
        "系統會自動偵測地名「中興大學」並進行地理編碼，透過 Haversine 距離計算自動匹配到距離最近的「大里站」，同時標註距離目標約 2.67 公里，確保全台各縣市與地標都能精準對應。",
    ),
    (
        "demo_04",
        "最後一個展示情境，我們輸入常見的網路迷思：「聽說多吃木耳、喝綠茶可以清除肺部吸入的 PM2.5，這是真的嗎？」。"
        "可以看到我們的安全護欄立刻啟動實證醫學闢謠，明確指出消化道與呼吸道並無物理相交路徑，無臨床實證可清肺，並引導使用者採取 N95 口罩與 HEPA 清淨機等有效物理防護。",
    ),
]


def capture_screenshots() -> None:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto("http://localhost:8501", wait_until="networkidle", timeout=30000)
        page.wait_for_selector("input[type='text']", timeout=30000)
        page.wait_for_timeout(3000)

        # Scene 1: Default Asthma Runner query (top)
        page.screenshot(path=str(DEMO_DIR / "demo_01.png"))
        print("Captured demo_01.png")

        # Scene 2: Scrolled down to show 24h chart & attribution table
        page.evaluate("window.scrollTo(0, 480)")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(DEMO_DIR / "demo_02.png"))
        print("Captured demo_02.png")

        # Scene 3: NCHU query
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        inp = page.locator("input[type='text']").first
        inp.click()
        inp.fill("我現在想去中興大學散步，空氣品質好嗎？")
        inp.press("Enter")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(DEMO_DIR / "demo_03.png"))
        print("Captured demo_03.png")

        # Scene 4: Folk remedy guardrail query
        inp.click()
        inp.fill("聽說多吃木耳、喝綠茶可以清除肺部吸入的 PM2.5，這是真的嗎？")
        inp.press("Enter")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(DEMO_DIR / "demo_04.png"))
        print("Captured demo_04.png")

        browser.close()


async def generate_demo_tts() -> None:
    for name, text in DEMO_SCENES:
        out_mp3 = DEMO_DIR / f"{name}.mp3"
        comm = edge_tts.Communicate(text=text, voice=VOICE, rate=RATE)
        await comm.save(str(out_mp3))
        print(f"Generated TTS: {out_mp3.name}")


def render_and_splice_mp4() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    demo_segs = []
    for name, _ in DEMO_SCENES:
        img_path = DEMO_DIR / f"{name}.png"
        mp3_path = DEMO_DIR / f"{name}.mp3"
        seg_path = DEMO_DIR / f"{name}_seg.mp4"
        cmd = [
            ffmpeg, "-y",
            "-loop", "1", "-i", str(img_path),
            "-i", str(mp3_path),
            "-c:v", "libx264", "-tune", "stillimage", "-r", "24",
            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
            "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p", "-shortest",
            str(seg_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        demo_segs.append(seg_path)
        print(f"Rendered {seg_path.name}")

    # Splice demo segments right after Slide 19 (Live Demo)
    all_segments = []
    for idx in range(1, 23):
        all_segments.append(SEGMENTS_DIR / f"seg_{idx:02d}.mp4")
        if idx == 19:
            all_segments.extend(demo_segs)

    concat_list = ASSETS_DIR / "concat_with_demo.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for seg in all_segments:
            f.write(f"file '{seg.resolve().as_posix()}'\n")

    concat_cmd = [
        ffmpeg, "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list), "-c", "copy", str(OUT_MP4),
    ]
    subprocess.run(concat_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Updated MP4 with live Demo segments: {OUT_MP4}")


def main() -> None:
    capture_screenshots()
    asyncio.run(generate_demo_tts())
    render_and_splice_mp4()


if __name__ == "__main__":
    main()
