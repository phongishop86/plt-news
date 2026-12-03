"""Bổ sung ảnh đại diện (og:image) cho tin tuyển chọn khi đăng trang: đọc news.json, ghi site/news.json.
Không sửa news.json trong repo. Cache kết quả ở audio_cache/og.json (đã được actions/cache giữ lại)."""
import html, json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

SITE = sys.argv[1] if len(sys.argv) > 1 else "site"
CACHE = "audio_cache/og.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
META = [re.compile(p, re.I) for p in (
    r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',
    r'<meta[^>]+name=["\']twitter:image(?::src)?["\'][^>]+content=["\']([^"\']+)',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image')]


def og(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "vi,en"})
        with urllib.request.urlopen(req, timeout=12) as r:
            page = r.read(400_000).decode("utf-8", "ignore")
        for rx in META:
            m = rx.search(page)
            if m:
                u = html.unescape(m.group(1).strip())
                if u.startswith("//"):
                    u = "https:" + u
                if u.startswith("http://"):
                    u = "https://" + u[7:]
                if u.startswith("https://"):
                    return u
    except Exception as e:
        print(f"  không lấy được ảnh: {url[:70]} ({e})")
    return ""


def main():
    data = json.load(open("news.json", encoding="utf-8"))
    cache = {}
    if os.path.exists(CACHE):
        try:
            cache = json.load(open(CACHE, encoding="utf-8"))
        except Exception:
            cache = {}
    todo = [n["url"] for n in data["items"] if not n.get("img") and n["url"] not in cache]
    with ThreadPoolExecutor(6) as ex:
        for url, img in zip(todo, ex.map(og, todo)):
            cache[url] = img
    ok = 0
    for n in data["items"]:
        if not n.get("img") and cache.get(n["url"]):
            n["img"] = cache[n["url"]]
        ok += bool(n.get("img"))
    keep = {n["url"] for n in data["items"]}
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump({k: v for k, v in cache.items() if k in keep}, open(CACHE, "w", encoding="utf-8"))
    os.makedirs(SITE, exist_ok=True)
    json.dump(data, open(os.path.join(SITE, "news.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Ảnh tin tuyển chọn: {ok}/{len(data['items'])} (mới tra {len(todo)})")


main()
