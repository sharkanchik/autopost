import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import os
import uuid
from fastapi import FastAPI, BackgroundTasks, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
import aiofiles

from config import UPLOAD_DIR, OUTPUT_DIR
from services.downloader import download_video
from services.processor import process_video
from services.metadata_gen import generate_metadata
from services.uploader import publish_to

app = FastAPI(title="ReelFlow", version="2.0.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

jobs: dict[str, dict] = {}

def _run_pipeline(
    job_id, source_url, local_path, title, context,
    channel_name, channel_url, original_author,
    music_track, music_volume, add_watermark, add_outro,
    add_music, color_enhance, mention_author,
    platforms, category_id, privacy,
):
    def step(msg, pct):
        jobs[job_id].update({"step": msg, "pct": pct})
        print(f"[JOB {job_id}] {msg}")

    try:
        jobs[job_id]["status"] = "running"
        print(f"[JOB {job_id}] START url={source_url} platforms={platforms}")

        if source_url:
            step("⬇️ Завантаження відео...", 10)
            info = download_video(source_url)
            video_path = info["path"]
            print(f"[JOB {job_id}] downloaded to {video_path}")
            if not title:
                title = info["title"]
            if not original_author:
                original_author = info.get("uploader", "")
            platform_hint = info.get("platform", "youtube")
        else:
            video_path = local_path
            platform_hint = "youtube"

        step("🎬 Обробка відео...", 30)
        processed_path = process_video(
            input_path=video_path,
            channel_name=channel_name,
            channel_url=channel_url,
            original_author=original_author,
            music_track=music_track,
            music_volume=music_volume,
            add_watermark=add_watermark,
            add_outro=add_outro,
            add_music=add_music,
            color_enhance=color_enhance,
            mention_author=mention_author,
        )
        print(f"[JOB {job_id}] processed to {processed_path}")

        step("🤖 AI метадані...", 70)
        meta = generate_metadata(
            title=title,
            platform=platform_hint,
            context=context,
            channel_name=channel_name,
            original_author=original_author,
        )
        print(f"[JOB {job_id}] metadata: {meta.get('title')}")

        jobs[job_id]["output_path"] = processed_path
        jobs[job_id]["metadata"] = meta

        if platforms:
            step("🚀 Публікація...", 85)
            print(f"[JOB {job_id}] publishing to {platforms}")
            pub_results = publish_to(
                platforms=platforms,
                file_path=processed_path,
                title=meta["title"],
                description=meta["description"],
                tags=meta["tags"],
                hashtags=meta.get("hashtags", ""),
                category_id=category_id,
                privacy=privacy,
            )
            print(f"[JOB {job_id}] publish results: {pub_results}")
            jobs[job_id]["publish"] = pub_results

        jobs[job_id].update({"status": "done", "step": "✅ Готово!", "pct": 100})
        print(f"[JOB {job_id}] DONE")

    except Exception as e:
        import traceback
        print(f"[JOB {job_id}] ERROR: {e}")
        print(traceback.format_exc())
        jobs[job_id].update({"status": "error", "error": str(e), "step": f"❌ {e}", "pct": 0})
    finally:
        if local_path and os.path.exists(local_path):
            os.remove(local_path)

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/run")
async def run_job(
    background_tasks: BackgroundTasks,
    source_url: str         = Form(""),
    file: UploadFile | None = File(None),
    title: str              = Form(""),
    context: str            = Form(""),
    channel_name: str       = Form("My Channel"),
    channel_url: str        = Form("https://youtube.com/@mychannel"),
    original_author: str    = Form(""),
    music_track: str        = Form(""),
    music_file: UploadFile | None = File(None),
    music_volume: float     = Form(0.15),
    add_watermark: bool     = Form(True),
    add_outro: bool         = Form(True),
    add_music: bool         = Form(True),
    color_enhance: bool     = Form(False),
    mention_author: bool    = Form(False),
    platforms: str          = Form(""),
    category_id: str        = Form("22"),
    privacy: str            = Form("private"),
):
    if not source_url and not file:
        raise HTTPException(status_code=400, detail="Потрібне URL або файл")

    local_path = None
    if file and file.filename:
        uid = uuid.uuid4().hex[:8]
        local_path = os.path.join(UPLOAD_DIR, f"{uid}_{file.filename}")
        async with aiofiles.open(local_path, "wb") as f_out:
            await f_out.write(await file.read())

    if music_file and music_file.filename:
        music_dest = os.path.join("assets", "music", music_file.filename)
        async with aiofiles.open(music_dest, "wb") as mf:
            await mf.write(await music_file.read())
        if not music_track:
            music_track = music_file.filename
    job_id = uuid.uuid4().hex[:12]
    platform_list = [p.strip() for p in platforms.split(",") if p.strip()]
    jobs[job_id] = {"status": "queued", "step": "В черзі...", "pct": 0}

    background_tasks.add_task(
        _run_pipeline, job_id, source_url, local_path,
        title, context, channel_name, channel_url,
        original_author, music_track, music_volume,
        add_watermark, add_outro, add_music,
        color_enhance, mention_author,
        platform_list, category_id, privacy,
    )
    return {"job_id": job_id}

@app.get("/api/job/{job_id}")
async def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404)
    return job

@app.post("/api/metadata")
async def preview_meta(
    title: str        = Form(...),
    platform: str     = Form("youtube"),
    context: str      = Form(""),
    channel_name: str = Form(""),
):
    return generate_metadata(title, platform, context, channel_name)

@app.get("/api/download/{filename}")
async def dl(filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404)
    return FileResponse(path, media_type="video/mp4", filename=filename)