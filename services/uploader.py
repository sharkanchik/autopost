import os
import pickle
import asyncio
from config import YT_CLIENT_SECRETS, YT_TOKEN_FILE, TG_BOT_TOKEN, TG_CHAT_ID, IG_USERNAME, IG_PASSWORD

def _yt_service():
    from googleapiclient.discovery import build
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    creds = None
    if os.path.exists(YT_TOKEN_FILE):
        with open(YT_TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(YT_CLIENT_SECRETS, SCOPES)
            flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'
            auth_url, _ = flow.authorization_url(
                prompt='consent',
                access_type='offline',
                include_granted_scopes='true'
            )
            print(f"\n\n=== ВІДКРИЙ ЦЕ ПОСИЛАННЯ У БРАУЗЕРІ ===\n{auth_url}\n")
            print("Встав код з браузера сюди: ")
            code = input()
            flow.fetch_token(code=code)
            creds = flow.credentials
        with open(YT_TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)
    return build("youtube", "v3", credentials=creds)

def upload_youtube(file_path, title, description, tags, category_id="22", privacy="private") -> dict:
    from googleapiclient.http import MediaFileUpload
    yt = _yt_service()
    body = {
        "snippet": {"title": title[:100], "description": description[:5000], "tags": tags, "categoryId": category_id},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(file_path, mimetype="video/mp4", resumable=True, chunksize=5*1024*1024)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    return {"video_id": vid, "url": f"https://youtu.be/{vid}"}

def _run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            raise RuntimeError
        return loop.run_until_complete(coro)
    except RuntimeError:
        new_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(new_loop)
        try:
            return new_loop.run_until_complete(coro)
        finally:
            new_loop.close()

async def _tg_send(file_path, caption) -> dict:
    import telegram
    bot = telegram.Bot(token=TG_BOT_TOKEN)
    with open(file_path, "rb") as f:
        msg = await bot.send_video(
            chat_id=TG_CHAT_ID,
            video=f,
            caption=caption[:1024],
            supports_streaming=True
        )
    return {"message_id": msg.message_id}

def upload_telegram(file_path, caption) -> dict:
    return _run_async(_tg_send(file_path, caption))

def upload_instagram(file_path, caption) -> dict:
    from instagrapi import Client
    cl = Client()
    cl.login(IG_USERNAME, IG_PASSWORD)
    try:
        from moviepy.editor import VideoFileClip
        with VideoFileClip(file_path) as c:
            duration = c.duration
    except Exception:
        duration = 0
    if duration and duration <= 90:
        media = cl.clip_upload(file_path, caption=caption)
    else:
        media = cl.igtv_upload(file_path, title=caption[:75], caption=caption)
    return {"media_id": str(media.pk)}

def publish_to(platforms, file_path, title, description, tags, hashtags="", category_id="22", privacy="private") -> dict:
    results = {}
    caption = f"{description}\n\n{hashtags}".strip()
    if "youtube" in platforms:
        try:
            results["youtube"] = upload_youtube(file_path, title, description, tags, category_id, privacy)
        except Exception as e:
            results["youtube"] = {"error": str(e)}
    if "telegram" in platforms:
        try:
            results["telegram"] = upload_telegram(file_path, caption)
        except Exception as e:
            results["telegram"] = {"error": str(e)}
    if "instagram" in platforms:
        try:
            results["instagram"] = upload_instagram(file_path, caption)
        except Exception as e:
            results["instagram"] = {"error": str(e)}
    return results