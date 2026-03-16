import os
import random
import uuid
from moviepy.editor import (
    VideoFileClip, AudioFileClip, ImageClip, TextClip,
    CompositeVideoClip, concatenate_videoclips, CompositeAudioClip,
)
from moviepy.video.fx.all import colorx, lum_contrast
from config import WATERMARK_PATH, MUSIC_DIR, OUTPUT_DIR
from services.outro_gen import generate_outro

def _pick_music(name: str | None = None) -> str | None:
    if not os.path.isdir(MUSIC_DIR):
        return None
    tracks = [f for f in os.listdir(MUSIC_DIR) if f.endswith((".mp3",".wav",".aac",".ogg"))]
    if not tracks:
        return None
    if name:
        hit = next((t for t in tracks if name.lower() in t.lower()), None)
        if hit:
            return os.path.join(MUSIC_DIR, hit)
    return os.path.join(MUSIC_DIR, random.choice(tracks))

def _watermark(duration: float, size: tuple) -> ImageClip | None:
    if not os.path.exists(WATERMARK_PATH):
        return None
    return (
        ImageClip(WATERMARK_PATH)
        .set_duration(duration)
        .resize(height=max(36, int(size[1]*0.07)))
        .set_opacity(0.65)
        .set_position(("right","top"))
        .margin(right=10, top=10, opacity=0)
    )

def process_video(
    input_path: str,
    channel_name: str     = "My Channel",
    channel_url: str      = "https://youtube.com",
    original_author: str  = "",
    music_track: str      = "",
    music_volume: float   = 0.15,
    add_watermark: bool   = True,
    add_outro: bool       = True,
    add_music: bool       = True,
    color_enhance: bool   = False,
    mention_author: bool  = False,
    outro_duration: float = 5.0,
) -> str:
    uid = uuid.uuid4().hex[:8]
    output_path = os.path.join(OUTPUT_DIR, f"rf_{uid}.mp4")

    clip = VideoFileClip(input_path)

    if color_enhance:
        clip = colorx(clip, 1.12)
        clip = lum_contrast(clip, 8, 0.12)


    layers = [clip]

    if add_watermark:
        wm = _watermark(clip.duration, clip.size)
        if wm:
            layers.append(wm)

    main = CompositeVideoClip(layers)

    if add_outro:
        outro_png = os.path.join(OUTPUT_DIR, f"outro_{uid}.png")
        generate_outro(channel_name, channel_url, main.size[0], main.size[1], outro_png)
        outro_clip = ImageClip(outro_png).set_duration(outro_duration)
        main = concatenate_videoclips([main, outro_clip], method="compose")

    if add_music:
        music_path = _pick_music(music_track or None)
        if music_path:
            raw = AudioFileClip(music_path)
            music = raw.subclip(0, min(main.duration, raw.duration)).volumex(music_volume).audio_fadeout(2.0)
            orig = main.audio
            main = main.set_audio(CompositeAudioClip([orig, music]) if orig else music)

    main.write_videofile(output_path, codec="libx264", audio_codec="aac",
                         fps=clip.fps or 30, threads=4, preset="fast", logger=None)
    main.close()
    clip.close()
    return output_path