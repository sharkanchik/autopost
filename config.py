import os
import imageio_ffmpeg
import moviepy.config as mpy_config
from dotenv import load_dotenv

load_dotenv()

mpy_config.FFMPEG_BINARY = imageio_ffmpeg.get_ffmpeg_exe()

GROQ_API_KEY       = os.getenv("GROQ_API_KEY", "")
YT_CLIENT_SECRETS  = os.getenv("YT_CLIENT_SECRETS", "client_secrets.json")
YT_TOKEN_FILE      = "yt_token.pickle"
TG_BOT_TOKEN       = os.getenv("TG_BOT_TOKEN", "")
TG_CHAT_ID         = os.getenv("TG_CHAT_ID", "")
IG_USERNAME        = os.getenv("IG_USERNAME", "")
IG_PASSWORD        = os.getenv("IG_PASSWORD", "")
WATERMARK_PATH     = os.getenv("WATERMARK_PATH", "assets/watermarks/logo.png")
MUSIC_DIR          = os.getenv("MUSIC_DIR", "assets/music")
UPLOAD_DIR         = "uploads"
OUTPUT_DIR         = "output"

for d in (UPLOAD_DIR, OUTPUT_DIR, MUSIC_DIR, "assets/watermarks"):
    os.makedirs(d, exist_ok=True)