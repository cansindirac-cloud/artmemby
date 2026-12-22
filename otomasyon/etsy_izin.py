"""Etsy ilanlarını kapatmak için gereken izni alır ve yeniler.

  python3 otomasyon/etsy_izin.py            izin bağlantısını yazar
  python3 otomasyon/etsy_izin.py ADRES      izinden sonra açılan sayfanın adresiyle izni tamamlar

Etsy yenileme anahtarını her kullanımda değiştirebildiği için anahtar sabit bir secret olamaz.
ETSY_TOKEN_DOSYASI içinde, mağaza anahtarlarından türetilen parolayla şifreli durur.
"""
import base64
import hashlib
import hmac
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

TOKEN_URL = os.environ.get("ETSY_TOKEN_URL", "https://api.etsy.com/v3/public/oauth/token")
DONUS = "https://cansindirac-cloud.github.io/artmemby/"
KAPSAM = "listings_r listings_w"


class IzinHatasi(Exception):
    pass


def parola():
    # Shopier anahtarı da katılıyor, çünkü Etsy keystring izin bağlantısında görünür.
    if not (os.environ.get("ETSY_KEY") and os.environ.get("SHOPIER_PAT")):
        raise IzinHatasi("Önce SHOPIER_PAT ve ETSY_KEY eklenmeli.")
    return os.environ["ETSY_KEY"].strip() + "|" + os.environ["SHOPIER_PAT"].strip()


def turet(ad):
    return base64.urlsafe_b64encode(hmac.new(parola().encode(), ad.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()


def openssl(veri, *secenek):
    r = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "600000", "-a", "-pass", "env:STOK_PAROLA", *secenek],
                       input=veri, capture_output=True, env={**os.environ, "STOK_PAROLA": turet("dosya")})
    if r.returncode:
        raise IzinHatasi("Kayıtlı Etsy izni açılamadı. Anahtarlardan biri değiştiyse Etsy iznini yeniden verin.")
    return r.stdout


def token_iste(alanlar):
    govde = urllib.parse.urlencode({"client_id": os.environ["ETSY_KEY"].split(":")[0].strip(), **alanlar}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=govde), timeout=30) as y:
            t = json.load(y)
    except urllib.error.HTTPError as e:
        raise IzinHatasi(f"Etsy izni kabul etmedi (HTTP {e.code}). Etsy iznini yeniden verin.") from None
    except (urllib.error.URLError, TimeoutError):
        raise IzinHatasi("Etsy'ye ulaşılamadı.") from None
    with open(os.environ["ETSY_TOKEN_DOSYASI"], "wb") as f:
        f.write(openssl(t["refresh_token"].encode()))
    return t["access_token"]


def erisim_anahtari():
    """Kayıtlı izin varsa bir saatlik erişim anahtarı, yoksa None."""
    yol = os.environ.get("ETSY_TOKEN_DOSYASI")
    if not yol or not os.path.exists(yol):
        return None
    with open(yol, "rb") as f:
        eski = openssl(f.read(), "-d").decode()
    return token_iste({"grant_type": "refresh_token", "refresh_token": eski})


def baglanti():
    ozet = base64.urlsafe_b64encode(hashlib.sha256(turet("pkce").encode()).digest()).rstrip(b"=").decode()
    return "https://www.etsy.com/oauth/connect?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": os.environ["ETSY_KEY"].split(":")[0].strip(), "redirect_uri": DONUS,
        "scope": KAPSAM, "state": turet("state"), "code_challenge": ozet, "code_challenge_method": "S256",
    }, quote_via=urllib.parse.quote)


def tamamla(adres):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(adres.strip()).query)
    if "code" not in q or not hmac.compare_digest(q.get("state", [""])[0], turet("state")):
        raise IzinHatasi("Adres eksik. İzin verdikten sonra açılan sayfanın adresini baştan sona kopyalayın.")
    token_iste({"grant_type": "authorization_code", "code": q["code"][0], "redirect_uri": DONUS, "code_verifier": turet("pkce")})


def main():
    adres = sys.argv[1] if len(sys.argv) > 1 else ""
    # Adres günlüğe düşmesin diye GitHub'da olay dosyasından okunur.
    if not adres and os.environ.get("GITHUB_EVENT_PATH"):
        with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
            adres = ((json.load(f).get("inputs") or {}).get("adres") or "").strip()
    if adres:
        tamamla(adres)
        metin = "Etsy izni kaydedildi. Artık ilanlar kendiliğinden kapanabilir."
    else:
        metin = (f"1. [Etsy'de izin ver]({baglanti()}) bağlantısını aç ve onayla.\n"
                 "2. ArtMemby sitesi açılacak. O sayfanın adresini baştan sona kopyala.\n"
                 "3. Bu işlemi yeniden çalıştır ve adresi kutuya yapıştır.")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(metin + "\n")
    else:
        print(metin)


if __name__ == "__main__":
    try:
        main()
    except IzinHatasi as e:
        sys.exit(f"::error::{e}")
