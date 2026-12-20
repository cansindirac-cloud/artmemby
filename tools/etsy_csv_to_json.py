"""Etsy 'Currently for Sale Listings' CSV -> products.json.
Kullanım: python etsy_csv_to_json.py EtsyListingsDownload.csv ../products.json
Var olan products.json içindeki etsyUrl/shopierUrl/category alanları başlığa göre korunur."""
import csv, json, re, sys, os

src, dst = sys.argv[1], sys.argv[2]
old = {}
if os.path.exists(dst):
    for p in json.load(open(dst, encoding="utf-8")):
        old[p["title"].strip().lower()] = p

def slug(s):
    s = s.lower().translate(str.maketrans("çğıöşü", "cgiosu"))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60]

out = []
seen = {}
with open(src, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        title = (r.get("TITLE") or "").strip()
        if not title:
            continue
        prev = old.get(title.lower(), {})
        imgs = [r[k].strip() for k in sorted((k for k in r if k.startswith("IMAGE")), key=lambda k: int(k[5:] or 0)) if (r[k] or "").strip()]
        try:
            price = float((r.get("PRICE") or "0").replace(",", "."))
        except ValueError:
            price = 0
        pid = slug(title)
        seen[pid] = seen.get(pid, 0) + 1
        if seen[pid] > 1:
            pid += f"-{seen[pid]}"
        out.append({
            "id": pid,
            "title": title,
            "description": (r.get("DESCRIPTION") or "").strip(),
            "price": price,
            "currency": (r.get("CURRENCY_CODE") or "TRY").strip(),
            "category": prev.get("category", ""),
            "images": imgs,
            "etsyUrl": prev.get("etsyUrl", ""),
            "shopierUrl": prev.get("shopierUrl", ""),
        })
json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"{len(out)} ürün yazıldı -> {dst}")
