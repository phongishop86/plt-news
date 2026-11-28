"""Gom tin từ RSS các báo (scripts/feeds.json) thành site/feed.json cho mục "Điểm báo".
Chỉ lấy tiêu đề + mô tả ngắn + link bài gốc. Nguồn nào lỗi thì bỏ qua, các nguồn khác vẫn chạy.
Chạy: python3 scripts/fetch_feeds.py [thư_mục_ra]   (mặc định: site)"""
import calendar, html, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor

import feedparser

OUT = sys.argv[1] if len(sys.argv) > 1 else "site"
MAX_AGE_H, MAX_ITEMS, PER_FEED, DESC_LEN = 48, 400, 40, 220
UA = "Mozilla/5.0 (compatible; PLTNewsBot/1.0; +https://news.phatloctech.vn)"


def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    if len(text) > DESC_LEN:
        cut = text.rfind(" ", 0, DESC_LEN)
        text = text[: cut if cut > 80 else DESC_LEN].rstrip(" ,;:-") + "…"
    return text


def fetch(feed):
    try:
        d = feedparser.parse(feed["url"], agent=UA, request_headers={"Accept-Language": "vi,en"})
        out = []
        for e in d.entries[:PER_FEED]:
            t = e.get("published_parsed") or e.get("updated_parsed")
            title, link = clean(e.get("title")), (e.get("link") or "").strip()
            if not (t and title and link.startswith("http")):
                continue
            desc = clean(e.get("summary") or e.get("description"))
            if desc.rstrip(".… ").lower() == title.rstrip(". ").lower():
                desc = ""  # một số báo lặp lại nguyên tiêu đề trong mô tả
            out.append({"title": title, "desc": desc, "link": link, "source": feed["source"],
                        "topic": feed["topic"], "lang": feed["lang"], "ts": calendar.timegm(t)})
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
    print(f"Xong: {len(items)} tin từ {ok}/{len(feeds)} nguồn")


main()
