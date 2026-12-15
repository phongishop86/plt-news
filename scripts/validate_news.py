"""Kiểm tra news.json trước khi commit. Chạy: python3 scripts/validate_news.py"""
import json, re, sys
d = json.load(open("news.json", encoding="utf-8"))
assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", d.get("updated", "")), "updated phải dạng dd/mm/yyyy"
items = d["items"]
assert 8 <= len(items) <= 60, f"số tin {len(items)} ngoài khoảng 8-60"
urls = set()
for i, n in enumerate(items):
    assert n["cat"] in ("tech", "news", "trend", "social"), f"tin {i}: cat sai"
    assert n["url"].startswith("https://"), f"tin {i}: url sai"
    assert n["url"] + n["t"]["vi"] not in urls, f"tin {i}: trùng"
    urls.add(n["url"] + n["t"]["vi"])
    assert n.get("source"), f"tin {i}: thiếu source"
    if n.get("d"): assert re.fullmatch(r"(\d{2}/)?\d{2}/\d{4}", n["d"]), f"tin {i}: d sai"
    if n.get("h"): assert re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", n["h"]), f"tin {i}: h phải dạng HH:MM"
    for k in ("t", "s"):
        for lang in ("vi", "en", "zh", "ko"):
            assert n[k].get(lang, "").strip(), f"tin {i}: thiếu {k}.{lang}"
print(f"OK: {len(items)} tin, cập nhật {d['updated']}")
