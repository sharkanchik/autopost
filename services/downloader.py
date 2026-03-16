import os
import uuid
import yt_dlp
from config import UPLOAD_DIR

PLATFORM_MAP = {
    "youtube.com": "youtube",
    "youtu.be":    "youtube",
    "tiktok.com":  "tiktok",
    "instagram.com": "instagram",
    "facebook.com":  "facebook",
    "fb.watch":      "facebook",
    "twitter.com":   "twitter",
    "x.com":         "twitter",
}

def detect_platform(url: str) -> str:
    for domain, name in PLATFORM_MAP.items():
        if domain in url:
            return name
    return "unknown"

def download_video(url: str) -> dict:
    uid = uuid.uuid4().hex[:10]
    out_template = os.path.join(UPLOAD_DIR, f"{uid}_%(title).60s.%(ext)s")

    ydl_opts = {
        "outtmpl": out_template,
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "postprocessors": [{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info).replace(".webm", ".mp4").replace(".mkv", ".mp4")
        if not os.path.exists(filename):
            candidates = [f for f in os.listdir(UPLOAD_DIR) if f.startswith(uid) and f.endswith(".mp4")]
            filename = os.path.join(UPLOAD_DIR, candidates[0]) if candidates else filename

    return {
        "path": filename,
        "title": info.get("title", "Untitled"),
        "description": info.get("description", ""),
        "uploader": info.get("uploader", ""),
        "platform": detect_platform(url),
        "duration": info.get("duration", 0),
        "original_url": url,
    }