"""Gom tin từ RSS các báo (scripts/feeds.json) thành site/feed.json cho mục "Điểm báo".
Chỉ lấy tiêu đề + mô tả ngắn + link bài gốc. Nguồn nào lỗi thì bỏ qua, các nguồn khác vẫn chạy.
Chạy: python3 scripts/fetch_feeds.py [thư_mục_ra]   (mặc định: site)"""
import calendar, gzip, html, json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor

import feedparser

OUT = sys.argv[1] if len(sys.argv) > 1 else "site"
MAX_AGE_H, MAX_ITEMS, PER_FEED, DESC_LEN = 72, 1500, 40, 220
UA = "Mozilla/5.0 (compatible; PLTNewsBot/1.0; +https://news.phatloctech.vn)"


def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    if len(text) > DESC_LEN:
        cut = text.rfind(" ", 0, DESC_LEN)
        text = text[: cut if cut > 80 else DESC_LEN].rstrip(" ,;:-") + "…"
    return text


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "vi,en", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
    return data.lstrip(b"\xef\xbb\xbf \t\r\n")  # một số báo có BOM/khoảng trắng trước <?xml


def when(e, tz_hours):
    """Thời điểm đăng (unix). Xử lý cả kiểu ngày lạ: '+07' (GenK), '11/28/2026 12:17:00 PM' (Tuổi Trẻ)."""
    t = e.get("published_parsed") or e.get("updated_parsed")
    if t:
        return calendar.timegm(t)
    raw = (e.get("published") or e.get("updated") or "").strip()
    if not raw:
        return None
    fixed = re.sub(r"\s*GMT([+-]\d{1,2})$", lambda m: " %+03d00" % int(m.group(1)), raw)
    fixed = re.sub(r"([+-]\d{2})$", r"\g<1>00", fixed)
    try:
        dt = parsedate_to_datetime(fixed)
    except (TypeError, ValueError):
        dt = None
        for fmt in ("%m/%d/%Y %I:%M:%S %p", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"):
            try:
                dt = datetime.strptime(raw, fmt)
                break
            except ValueError:
                pass
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone(timedelta(hours=tz_hours)))
    return int(dt.timestamp())


IMG_RE = re.compile(r'<img[^>]+(?:data-src|src)=["\']([^"\']+)["\']', re.I)


def image(e):
    """Ảnh đại diện của bài (media:content, media:thumbnail, enclosure, hoặc <img> đầu tiên trong mô tả)."""
    cands = []
    for m in (e.get("media_content") or []) + (e.get("media_thumbnail") or []):
        if m.get("url") and (m.get("medium") in (None, "image") or "image" in (m.get("type") or "")):
            cands.append(m["url"])
    for l in (e.get("enclosures") or []) + (e.get("links") or []):
        if "image" in (l.get("type") or "") and l.get("href"):
            cands.append(l["href"])
    for field in ("summary", "description"):
        m = IMG_RE.search(e.get(field) or "")
        if m:
            cands.append(m.group(1))
    for c in e.get("content") or []:
        m = IMG_RE.search(c.get("value") or "")
        if m:
            cands.append(m.group(1))
    for u in cands:
        u = html.unescape(u.strip())
        if u.startswith("//"):
            u = "https:" + u
        if u.startswith("http://"):
            u = "https://" + u[7:]
        if u.startswith("https://") and not re.search(r"(1x1|pixel|spacer|blank)\.(gif|png)", u, re.I):
            return u
    return ""


def fetch(feed):
    try:
        d = feedparser.parse(get(feed["url"]))
        out = []
        for e in d.entries[:PER_FEED]:
            t = when(e, 7 if feed["lang"] == "vi" else 0)
            title, link = clean(e.get("title")), (e.get("link") or "").strip()
            if not (t and title and link.startswith("http")):
                continue
            desc = clean(e.get("summary") or e.get("description"))
            if desc.rstrip(".… ").lower() == title.rstrip(". ").lower():
                desc = ""  # một số báo lặp lại nguyên tiêu đề trong mô tả
            out.append({"title": title, "desc": desc, "link": link, "source": feed["source"],
                        "topic": feed["topic"], "lang": feed["lang"], "ts": t, "img": image(e)})
        print(f"  {feed['source']:15} {feed['topic']:6} {len(out):3} tin" + ("" if out else f"  (lỗi/không có tin: {d.get('bozo_exception', '')})"))
        return out
    except Exception as ex:
        print(f"  {feed['source']:15} {feed['topic']:6} LỖI {ex}")
        return []


def main():
    feeds = json.load(open(os.path.join(os.path.dirname(__file__), "feeds.json"), encoding="utf-8"))
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(fetch, feeds))
    now, seen_l, seen_t, items = time.time(), set(), set(), []
    for it in sorted((x for r in results for x in r), key=lambda x: -x["ts"]):
        if it["ts"] > now + 3600 or now - it["ts"] > MAX_AGE_H * 3600:
            continue
        key_t = re.sub(r"\W+", "", it["title"].lower())[:60]
        link = it["link"].split("?")[0].rstrip("/")
        if link in seen_l or key_t in seen_t:
            continue
        seen_l.add(link); seen_t.add(key_t); items.append(it)
    items = items[:MAX_ITEMS]
    os.makedirs(OUT, exist_ok=True)
    json.dump({"generated": int(now), "items": items}, open(os.path.join(OUT, "feed.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    ok = sum(1 for r in results if r)
    print(f"Xong: {len(items)} tin từ {ok}/{len(feeds)} nguồn, {sum(1 for i in items if i.get('img'))} tin có ảnh")


main()
