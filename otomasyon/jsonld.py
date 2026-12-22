"""products.json içeriğinden index.html'deki JSON-LD ürün listesini yeniden yazar.

  python3 jsonld.py DEPO_KLASORU
"""
import json
import os
import re
import sys

SITE = "https://cansindirac-cloud.github.io/artmemby/"
SHOPIER, ETSY = "https://www.shopier.com/ArtMemby", "https://artmemby.etsy.com"


def urun(p):
    gorsel = p["images"][0].replace("il_fullxfull", "il_794xN")
    if not gorsel.startswith("https://"):
        gorsel = SITE + gorsel
    return {
        "@type": "Product",
        "name": f"{p['name']} bez bebek" if p.get("kind") == "doll" else p["title"],
        "image": gorsel,
        "description": p.get("story") or p["description"],
        "brand": {"@type": "Brand", "name": "ArtMemby"},
        "url": f"{SITE}#{p['id']}",
        "offers": {
            "@type": "Offer",
            "price": f"{p['price']:g}",
            "priceCurrency": p["currency"],
            "availability": "https://schema.org/" + ("SoldOut" if p.get("sold") else "InStock"),
            "url": (p.get("etsyUrl") or ETSY) if p.get("etsyOnly") else (p.get("shopierUrl") or SHOPIER),
        },
    }


def main(depo):
    with open(os.path.join(depo, "products.json"), encoding="utf-8") as f:
        urunler = json.load(f)
    veri = {
        "@context": "https://schema.org", "@type": "ItemList", "name": "ArtMemby el yapımı ürünler",
        "itemListElement": [{"@type": "ListItem", "position": i, "item": urun(p)} for i, p in enumerate(urunler, 1)],
    }
    metin = json.dumps(veri, ensure_ascii=False).replace("</", "<\\/")
    yol = os.path.join(depo, "index.html")
    with open(yol, encoding="utf-8", newline="") as f:
        html = f.read()
    yeni, n = re.subn(r'(<script type="application/ld\+json">).*?(</script>)',
                      lambda m: m[1] + metin + m[2], html, flags=re.S)
    if n != 1:
        sys.exit(f"index.html içinde 1 JSON-LD bloğu bekleniyordu, {n} bulundu")
    with open(yol, "w", encoding="utf-8", newline="") as f:
        f.write(yeni)
    print(f"{len(urunler)} ürün yazıldı")


if __name__ == "__main__":
    main(sys.argv[1])
