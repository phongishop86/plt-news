"""Tạo file MP3 giọng AI (Edge TTS) cho mọi tin trong news.json và dựng thư mục site/ để deploy.
Chạy trên GitHub Actions: python3 scripts/build_audio.py
Cache theo nội dung (audio_cache/) nên chỉ tạo file cho tin mới hoặc tin bị sửa."""
import asyncio, hashlib, json, os, shutil, sys

import edge_tts

VOICES = {
    "vi": {"female": "vi-VN-HoaiMyNeural", "male": "vi-VN-NamMinhNeural"},
    "en": {"female": "en-US-JennyNeural", "male": "en-US-GuyNeural"},
    "zh": {"female": "zh-CN-XiaoxiaoNeural", "male": "zh-CN-YunxiNeural"},
    "ko": {"female": "ko-KR-SunHiNeural", "male": "ko-KR-InJoonNeural"},
}
SITE, CACHE = "site", "audio_cache"
KEEP = ["index.html", "news.json", "CNAME", ".nojekyll", "README.md"]


async def tts(text, voice, out, sem):
    async with sem:
        for attempt in range(3):
            try:
                await edge_tts.Communicate(text, voice).save(out + ".part")
                if os.path.getsize(out + ".part") > 1000:
                    os.replace(out + ".part", out)
                    return True
            except Exception as e:  # mạng chập chờn: thử lại
                print(f"  lỗi {voice} lần {attempt + 1}: {e}", file=sys.stderr)
            await asyncio.sleep(2 * (attempt + 1))
        return False


async def main():
    shutil.rmtree(SITE, ignore_errors=True)
    os.makedirs(f"{SITE}/audio", exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    for f in KEEP:
        if os.path.exists(f):
            shutil.copy(f, SITE)
    if os.path.isdir("assets"):
        shutil.copytree("assets", os.path.join(SITE, "assets"))
    items = json.load(open("news.json", encoding="utf-8"))["items"]
    sem = asyncio.Semaphore(4)
    jobs, plan = [], []
    for n in items:
        for lang, pair in VOICES.items():
            text = n["t"][lang].rstrip(" .。") + ". " + n["s"][lang]
            for gender, voice in pair.items():
                h = hashlib.sha1(f"{voice}|{text}".encode()).hexdigest()[:16]
                cached = f"{CACHE}/{h}.mp3"
                plan.append((n["url"] + "|" + n["t"]["vi"], lang, gender, h, cached))
                if not os.path.exists(cached):
                    jobs.append(tts(text, voice, cached, sem))
    print(f"{len(plan)} file cần có, {len(jobs)} file phải tạo mới")
    await asyncio.gather(*jobs)
    manifest, ok = {}, 0
    used = set()
    for key, lang, gender, h, cached in plan:
        if os.path.exists(cached):
            shutil.copy(cached, f"{SITE}/audio/{h}.mp3")
            manifest.setdefault(key, {}).setdefault(lang, {})[gender] = f"audio/{h}.mp3"
            used.add(os.path.basename(cached))
            ok += 1
    for f in os.listdir(CACHE):  # dọn file của tin đã bị xóa
        if f not in used:
            os.remove(os.path.join(CACHE, f))
    json.dump(manifest, open(f"{SITE}/audio/manifest.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Xong: {ok}/{len(plan)} file âm thanh")


asyncio.run(main())
