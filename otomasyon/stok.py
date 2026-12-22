"""Bir mağazada tükenen ürünü öbür mağazada ve sitede kapatır.

  python3 otomasyon/stok.py [--deneme]

Shopier'de stoğu biten ya da Etsy'de "sold_out" olan ürün satılmış sayılır. Karşılığında:
  - Shopier'de stok 0 yapılır (ürün silinmez),
  - Etsy ilanı "inactive" yapılır (ilan silinmez),
  - products.json içinde "sold": true yazılır.
Sipariş ya da müşteri bilgisi okunmaz. Bu depo herkese açık, günlüklere yalnızca ürün adı yazılır.

Ortam değişkenleri: SHOPIER_PAT, ETSY_KEY ("keystring:shared_secret"), isteğe bağlı ETSY_TOKEN_DOSYASI.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

import etsy_izin
import jsonld

DEPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOPIER = os.environ.get("SHOPIER_API", "https://api.shopier.com/v1")
ETSY = os.environ.get("ETSY_API", "https://api.etsy.com/v3/application")
# Bir turda bundan fazla ürün satılmış görünüyorsa büyük olasılıkla API hatasıdır.
EN_FAZLA = 3
# Fiyat bundan fazla değiştiyse yazım hatası olabilir, siteye kendiliğinden geçmez.
FIYAT_FARKI = 0.5


class ApiHatasi(Exception):
    def __init__(self, magaza, kod):
        super().__init__(f"{magaza} HTTP {kod}")
        self.kod = kod


def istek(magaza, yontem, url, basliklar, govde=None):
    r = urllib.request.Request(url, method=yontem, data=govde,
                               headers={"Accept": "application/json", "User-Agent": "stok-esitleme/1", **basliklar})
    try:
        with urllib.request.urlopen(r, timeout=30) as y:
            metin = y.read()
    except urllib.error.HTTPError as e:
        raise ApiHatasi(magaza, e.code) from None
    except (urllib.error.URLError, TimeoutError):
        raise ApiHatasi(magaza, "bağlantı yok") from None
    return json.loads(metin) if metin else {}


class Shopier:
    ad = "Shopier"

    def __init__(self, anahtar):
        self.b = {"Authorization": f"Bearer {anahtar}"}

    @staticmethod
    def no(p):
        m = re.search(r"/(\d+)$", p.get("shopierUrl") or "")
        return m and m[1]

    def oku(self, no):
        """(durum, fiyat) döndürür. durum: acik, satildi, bilinmiyor."""
        u = istek(self.ad, "GET", f"{SHOPIER}/products/{no}", self.b)
        durum = {"inStock": "acik", "outOfStock": "satildi"}.get(u.get("stockStatus"), "bilinmiyor")
        fiyat = u.get("priceData") or {}
        try:
            tl = float(fiyat["price"]) if fiyat.get("currency") == "TRY" else None
        except (KeyError, TypeError, ValueError):
            tl = None
        return durum, tl

    def kapat(self, no):
        istek(self.ad, "PUT", f"{SHOPIER}/products/{no}", {**self.b, "Content-Type": "application/json"},
              json.dumps({"stockQuantity": 0}).encode())
        return self.oku(no)[0] == "satildi"


class Etsy:
    ad = "Etsy"

    def __init__(self, anahtar, token=None):
        self.b = {"x-api-key": anahtar}
        self.token = token

    @staticmethod
    def no(p):
        m = re.search(r"/listing/(\d+)", p.get("etsyUrl") or "")
        return m and m[1]

    def ilan(self, no):
        return istek(self.ad, "GET", f"{ETSY}/listings/{no}", self.b)

    def oku(self, no):
        # Süresi dolan ya da elle kapatılan ilan satılmış sayılmaz.
        durum = {"active": "acik", "sold_out": "satildi"}
        return durum.get(self.ilan(no).get("state"), "bilinmiyor"), None

    def kapat(self, no):
        if not self.token:
            return False
        url = f"{ETSY}/shops/{self.ilan(no)['shop_id']}/listings/{no}"
        sonuc = istek(self.ad, "PATCH", url,
                      {**self.b, "Authorization": f"Bearer {self.token}",
                       "Content-Type": "application/x-www-form-urlencoded"},
                      urllib.parse.urlencode({"state": "inactive"}).encode())
        return sonuc.get("state") == "inactive"


def esitle(urunler, magazalar, deneme=False):
    """urunler listesini yerinde günceller. (yapılanlar, uyarılar, site değişti mi) döndürür."""
    yapilan, uyari, okunan = [], [], []
    bozuk = {}
    for p in urunler:
        durumlar = {}
        for m in magazalar:
            no = m.no(p)
            if not no or m.ad in bozuk:
                continue
            try:
                durumlar[m] = m.oku(no)
            except ApiHatasi as e:
                if e.kod != 404:
                    bozuk[m.ad] = e.kod
        okunan.append((p, durumlar))
    for ad, kod in bozuk.items():
        uyari.append((f"{ad} bağlantısı çalışmıyor", f"{ad} şu yanıtı verdi: {kod}. Anahtarın süresi ya da yetkisi bitmiş olabilir."))

    isler = []
    for p, durumlar in okunan:
        satilan = [m for m, (d, _) in durumlar.items() if d == "satildi"]
        acik = [m for m, (d, _) in durumlar.items() if d == "acik"]
        if satilan and (acik or not p.get("sold")):
            isler.append((p, satilan, acik))
    if len(isler) > EN_FAZLA:
        adlar = ", ".join(p.get("name") or p["title"] for p, _, _ in isler)
        uyari.append(("Aynı anda çok ürün satılmış görünüyor",
                      f"Hiçbir şeyi değiştirmedim. Satılmış görünenler: {adlar}. Doğruysa ilanları elle kapatın."))
        return yapilan, uyari, False

    degisti = False
    for p, satilan, acik in isler:
        ad = p.get("name") or p["title"]
        nerede = " ve ".join(m.ad for m in satilan)
        for m in acik:
            link = p["shopierUrl"] if m.ad == "Shopier" else p["etsyUrl"]
            if deneme:
                yapilan.append(f"[deneme] {ad}: {nerede} tarafında tükendi, {m.ad} ilanı kapatılacaktı")
                continue
            try:
                kapandi = m.kapat(m.no(p))
            except (ApiHatasi, KeyError):
                kapandi = False
            if kapandi:
                yapilan.append(f"{ad}: {nerede} tarafında tükendi, {m.ad} ilanı kapatıldı")
            else:
                uyari.append((f"{ad}: {m.ad} ilanını elle kapatın",
                              f"{nerede} tarafında tükendi ama {m.ad} ilanını kapatamadım. İkinci kez satılmaması için: {link}"))
        if not p.get("sold"):
            yapilan.append(f"{'[deneme] ' if deneme else ''}{ad}: sitede \"yuvasını buldu\" olarak işaretlendi")
            if not deneme:
                p["sold"] = True
                degisti = True

    for p, durumlar in okunan:
        for durum, tl in durumlar.values():
            if durum != "acik" or not tl or p.get("sold") or tl == p["price"]:
                continue
            ad = p.get("name") or p["title"]
            if p["price"] and abs(tl - p["price"]) / p["price"] > FIYAT_FARKI:
                print(f"{ad}: site {p['price']:g} TL, Shopier {tl:g} TL. Fark büyük, dokunmadım.")
                continue
            yapilan.append(f"{'[deneme] ' if deneme else ''}{ad}: site fiyatı {p['price']:g} TL yerine {tl:g} TL oldu")
            if not deneme:
                p["price"] = int(tl) if tl == int(tl) else tl
                degisti = True
    return yapilan, uyari, degisti


def main():
    deneme = "--deneme" in sys.argv
    magazalar, uyari = [], []
    if os.environ.get("SHOPIER_PAT"):
        magazalar.append(Shopier(os.environ["SHOPIER_PAT"].strip()))
    if os.environ.get("ETSY_KEY"):
        token = None
        try:
            token = etsy_izin.erisim_anahtari()
        except etsy_izin.IzinHatasi as e:
            uyari.append(("Etsy iznini yenileyin", str(e)))
        magazalar.append(Etsy(os.environ["ETSY_KEY"].strip(), token))
    if not magazalar:
        print("Mağaza anahtarları henüz eklenmemiş, yapacak bir şey yok.")
        return

    yol = os.path.join(DEPO, "products.json")
    with open(yol, encoding="utf-8") as f:
        urunler = json.load(f)
    yapilan, yeni_uyari, degisti = esitle(urunler, magazalar, deneme)
    uyari += yeni_uyari
    if degisti:
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(urunler, f, ensure_ascii=False, indent=2)
        jsonld.main(DEPO)

    print("Bakılan mağazalar:", ", ".join(m.ad for m in magazalar))
    for s in yapilan or ["Her şey eşit, değişiklik yok."]:
        print("-", s)
    for baslik, _ in uyari:
        print("! ", baslik)
    if os.environ.get("UYARI_DOSYASI"):
        with open(os.environ["UYARI_DOSYASI"], "w", encoding="utf-8") as f:
            json.dump([] if deneme else [{"baslik": b, "metin": m} for b, m in uyari], f, ensure_ascii=False)
    if deneme and uyari:
        sys.exit(1)


if __name__ == "__main__":
    main()
