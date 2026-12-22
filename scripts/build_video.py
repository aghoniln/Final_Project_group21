"""Build narrated MP4 presentation video from PPTX slides + speaker notes via edge-tts & ffmpeg."""

from __future__ import annotations

import argparse
import asyncio
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import win32com.client

from speaker_notes import SPEAKER_NOTES

ROOT_DIR = Path(__file__).resolve().parents[1]
PPTX_PATH = ROOT_DIR / "docs" / "Final_Presentation_AI_Air_Doctor_with_notes.pptx"
ASSETS_DIR = ROOT_DIR / "docs" / "video_assets"
SLIDES_DIR = ASSETS_DIR / "slides"
AUDIO_DIR = ASSETS_DIR / "audio"
SEGMENTS_DIR = ASSETS_DIR / "segments"
OUT_MP4 = ROOT_DIR / "docs" / "Final_Presentation_AI_Air_Doctor.mp4"

VOICE = "zh-TW-HsiaoChenNeural"
RATE = "-10%"


def export_slides_png() -> None:
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    ppt = win32com.client.Dispatch("PowerPoint.Application")
    ppt.Visible = 1
    pres = ppt.Presentations.Open(str(PPTX_PATH.resolve()), ReadOnly=True, Untitled=False, WithWindow=False)
    try:
        # 18 = ppSaveAsPNG
        pres.SaveAs(str(SLIDES_DIR.resolve()), 18)
    finally:
        pres.Close()
        ppt.Quit()
    print(f"Exported slides to {SLIDES_DIR}")


async def generate_tts_all() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for idx, text in enumerate(SPEAKER_NOTES, start=1):
        out_mp3 = AUDIO_DIR / f"slide_{idx:02d}.mp3"
        if out_mp3.exists() and out_mp3.stat().st_size > 1000:
            continue
        comm = edge_tts.Communicate(text=text, voice=VOICE, rate=RATE)
        await comm.save(str(out_mp3))
        print(f"Generated TTS: {out_mp3.name}")


def render_mp4() -> None:
    SEGMENTS_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    # PowerPoint exports Slide1.PNG, Slide2.PNG, ... (case-insensitive on Windows)
    segment_files = []
    for idx in range(1, len(SPEAKER_NOTES) + 1):
        img_path = SLIDES_DIR / f"Slide{idx}.PNG"
        if not img_path.exists():
            img_path = SLIDES_DIR / f"投影片{idx}.PNG"
        if not img_path.exists():
            raise FileNotFoundError(f"Missing exported slide image for slide {idx} in {SLIDES_DIR}")

        mp3_path = AUDIO_DIR / f"slide_{idx:02d}.mp3"
        seg_path = SEGMENTS_DIR / f"seg_{idx:02d}.mp4"
        cmd = [
            ffmpeg,
            "-y",
            "-loop", "1",
            "-i", str(img_path),
            "-i", str(mp3_path),
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-r", "24",
            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-shortest",
            str(seg_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        segment_files.append(seg_path)
        print(f"Rendered segment {idx}/{len(SPEAKER_NOTES)}")

    concat_list = ASSETS_DIR / "concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for seg in segment_files:
            f.write(f"file '{seg.resolve().as_posix()}'\n")

    concat_cmd = [
        ffmpeg,
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy",
        str(OUT_MP4),
    ]
    subprocess.run(concat_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Successfully created MP4: {OUT_MP4}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", choices=["export", "tts", "render", "all"], default="all")
    args = parser.parse_args()

    if args.step in ("export", "all"):
        export_slides_png()
    if args.step in ("tts", "all"):
        asyncio.run(generate_tts_all())
    if args.step in ("render", "all"):
        render_mp4()


if __name__ == "__main__":
    main()
