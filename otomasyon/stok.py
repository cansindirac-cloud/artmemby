"""Bir mağazada tükenen ama başka yerde hâlâ satılık görünen ürünü haber verir.

  python3 otomasyon/stok.py

Shopier'de stoğu biten ya da Etsy'de "sold_out" olan ürün satılmış sayılır.
Mağazaları ve siteyi yalnızca okur, hiçbirini değiştirmez. Sipariş ya da müşteri bilgisi okumaz.

Ortam değişkenleri: SHOPIER_PAT, ETSY_KEY ("keystring:shared_secret"), isteğe bağlı UYARI_DOSYASI.
"""
import json
import os
import re
import urllib.error
import urllib.request

DEPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOPIER = os.environ.get("SHOPIER_API", "https://api.shopier.com/v1")
ETSY = os.environ.get("ETSY_API", "https://api.etsy.com/v3/application")
# Bir turda bundan fazla ürün satılmış görünüyorsa büyük olasılıkla API hatasıdır, tek uyarı yazılır.
EN_FAZLA = 3


class ApiHatasi(Exception):
    def __init__(self, kod):
        super().__init__(kod)
        self.kod = kod


def oku(url, basliklar):
    r = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "stok-kontrol/1", **basliklar})
    try:
        with urllib.request.urlopen(r, timeout=30) as y:
            return json.load(y)
    except urllib.error.HTTPError as e:
        raise ApiHatasi(e.code) from None
    except (urllib.error.URLError, TimeoutError):
        raise ApiHatasi("bağlantı kurulamadı") from None


class Shopier:
    ad, alan = "Shopier", "shopierUrl"

    def __init__(self, anahtar):
        self.b = {"Authorization": f"Bearer {anahtar}"}

    @staticmethod
    def no(p):
        m = re.search(r"/(\d+)$", p.get("shopierUrl") or "")
        return m and m[1]

    def durum(self, no):
        u = oku(f"{SHOPIER}/products/{no}", self.b)
        return {"inStock": "acik", "outOfStock": "satildi"}.get(u.get("stockStatus"), "bilinmiyor")


class Etsy:
    ad, alan = "Etsy", "etsyUrl"

    def __init__(self, anahtar):
        self.b = {"x-api-key": anahtar}

    @staticmethod
    def no(p):
        m = re.search(r"/listing/(\d+)", p.get("etsyUrl") or "")
        return m and m[1]

    def durum(self, no):
        # Süresi dolan ya da elle kapatılan ilan satılmış sayılmaz.
        u = oku(f"{ETSY}/listings/{no}", self.b)
        return {"active": "acik", "sold_out": "satildi"}.get(u.get("state"), "bilinmiyor")


def kontrol(urunler, magazalar):
    """(uyarılar, bütün mağazalar okundu mu) döndürür. Uyarı: (başlık, metin)."""
    uyari, satislar, bozuk = [], [], {}
    for p in urunler:
        durumlar = {}
        for m in magazalar:
            no = m.no(p)
            if not no or m.ad in bozuk:
                continue
            try:
                durumlar[m] = m.durum(no)
            except ApiHatasi as e:
                if e.kod != 404:
                    bozuk[m.ad] = e.kod
        satilan = [m.ad for m, d in durumlar.items() if d == "satildi"]
        acik = [m for m, d in durumlar.items() if d == "acik"]
        if satilan and (acik or not p.get("sold")):
            satislar.append((p, satilan, acik))

    for ad, kod in bozuk.items():
        uyari.append((f"{ad} bağlantısı çalışmıyor",
                      f"{ad} şu yanıtı verdi: {kod}. Anahtarın süresi ya da yetkisi bitmiş olabilir."))
    if len(satislar) > EN_FAZLA:
        adlar = ", ".join(p.get("name") or p["title"] for p, _, _ in satislar)
        uyari.append(("Aynı anda çok ürün satılmış görünüyor",
                      f"Satılmış görünenler: {adlar}. Bu bir bağlantı hatası olabilir, mağazalara bakın."))
        satislar = []
    for p, satilan, acik in satislar:
        ad, nerede = p.get("name") or p["title"], " ve ".join(satilan)
        yapilacak = [f"- {m.ad} ilanını kapatın, yoksa ikinci kez satılabilir: {p[m.alan]}" for m in acik]
        if not p.get("sold"):
            yapilacak.append("- Sitede hâlâ satılık görünüyor.")
        baslik = f"{ad} {nerede} tarafında tükendi" + (f", {acik[0].ad} ilanını kapatın" if acik else "")
        uyari.append((baslik, "\n".join(yapilacak)))
    return uyari, not bozuk


def main():
    magazalar = []
    if os.environ.get("SHOPIER_PAT"):
        magazalar.append(Shopier(os.environ["SHOPIER_PAT"].strip()))
    if os.environ.get("ETSY_KEY"):
        magazalar.append(Etsy(os.environ["ETSY_KEY"].strip()))
    if not magazalar:
        print("Mağaza anahtarları henüz eklenmemiş, yapacak bir şey yok.")
        return
    with open(os.path.join(DEPO, "products.json"), encoding="utf-8") as f:
        uyari, tamam = kontrol(json.load(f), magazalar)
    print("Bakılan mağazalar:", ", ".join(m.ad for m in magazalar))
    for baslik, _ in uyari or [("Sorun yok.", "")]:
        print("-", baslik)
    if os.environ.get("UYARI_DOSYASI"):
        with open(os.environ["UYARI_DOSYASI"], "w", encoding="utf-8") as f:
            json.dump({"tamam": tamam, "uyarilar": [{"baslik": b, "metin": m} for b, m in uyari]}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
