import json
from groq import Groq
from config import GROQ_API_KEY

_SYS = """You are a YouTube/TikTok/Instagram SEO expert.
Given a video title, platform, and optional context, return ONLY a valid JSON:
{
  "title": "optimized title max 100 chars",
  "description": "200-350 chars, emojis, CTA to subscribe",
  "tags": ["tag1","tag2",...],
  "hashtags": "#tag1 #tag2 ..."
}
Tags: 12-15 items, no # symbol. No markdown, pure JSON only."""

def generate_metadata(
    title: str,
    platform: str = "youtube",
    context: str = "",
    channel_name: str = "",
    original_author: str = "",
) -> dict:
    if not GROQ_API_KEY:
        return _fallback(title, original_author)

    client = Groq(api_key=GROQ_API_KEY)
    msg = f"Title: {title}\nPlatform: {platform}"
    if context:
        msg += f"\nContext: {context}"
    if channel_name:
        msg += f"\nChannel: {channel_name}"
    if original_author:
        msg += f"\nOriginal author: {original_author}"

    try:
        r = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role":"system","content":_SYS},{"role":"user","content":msg}],
            temperature=0.75,
            max_tokens=700,
        )
        raw = r.choices[0].message.content.strip().replace("```json","").replace("```","")
        return json.loads(raw)
    except Exception:
        return _fallback(title, original_author)

def _fallback(title: str, author: str = "") -> dict:
    words = [w.lower() for w in title.replace(",","").split() if len(w) > 3][:6]
    tags = list(dict.fromkeys(words + ["youtube","shorts","viral","trending","fyp","reels"]))[:15]
    credit = f" | Credit: @{author}" if author else ""
    return {
        "title": title[:100],
        "description": f"🎬 {title}{credit}\n\n✅ Subscribe!\n👍 Like if you enjoyed! #Shorts",
        "tags": tags,
        "hashtags": " ".join(f"#{t}" for t in tags[:10]),
    }