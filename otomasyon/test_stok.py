"""python3 -m unittest discover otomasyon   (sahte Shopier ve Etsy sunucusuyla)"""
import copy
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
S = {}


class Sahte(BaseHTTPRequestHandler):
    """Yalnızca GET bilir: başka bir istek 501 alır ve testi düşürür."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        magaza, no = self.path.split("/")[1], self.path.rsplit("/", 1)[1]
        kod = S["kod"].get(magaza) or (200 if no in S[magaza] else 404)
        self.send_response(kod)
        self.end_headers()
        alan = "stockStatus" if magaza == "shopier" else "state"
        self.wfile.write(json.dumps({alan: S[magaza].get(no)}).encode())


sunucu = HTTPServer(("127.0.0.1", 0), Sahte)
threading.Thread(target=sunucu.serve_forever, daemon=True).start()
KOK = f"http://127.0.0.1:{sunucu.server_port}"
os.environ.update(SHOPIER_API=KOK + "/shopier", ETSY_API=KOK + "/etsy", no_proxy="127.0.0.1")

import stok  # noqa: E402

with open(os.path.join(stok.DEPO, "products.json"), encoding="utf-8") as f:
    URUNLER = json.load(f)
KAR_SHOPIER, KAR_ETSY = "45127894", "1341702402"


class Stok(unittest.TestCase):
    def setUp(self):
        self.u = copy.deepcopy(URUNLER)
        for p in self.u:
            p["sold"] = False
        S.update(kod={}, shopier={stok.Shopier.no(p): "inStock" for p in self.u if stok.Shopier.no(p)},
                 etsy={stok.Etsy.no(p): "active" for p in self.u if stok.Etsy.no(p)})
        self.m = [stok.Shopier("pat"), stok.Etsy("anahtar:gizli")]
        self.kar = next(p for p in self.u if p.get("name") == "Kar Tanesi")

    def test_sorun_yok(self):
        self.assertEqual(stok.kontrol(self.u, self.m), ([], True))

    def test_shopierde_satilan(self):
        S["shopier"][KAR_SHOPIER] = "outOfStock"
        (baslik, metin), = stok.kontrol(self.u, self.m)[0]
        self.assertEqual(baslik, "Kar Tanesi Shopier tarafında tükendi, Etsy ilanını kapatın")
        self.assertIn(self.kar["etsyUrl"], metin)

    def test_etsyde_satilan(self):
        S["etsy"][KAR_ETSY] = "sold_out"
        (baslik, metin), = stok.kontrol(self.u, self.m)[0]
        self.assertEqual(baslik, "Kar Tanesi Etsy tarafında tükendi, Shopier ilanını kapatın")
        self.assertIn(self.kar["shopierUrl"], metin)

    def test_her_yerde_kapaninca_uyari_biter(self):
        S["shopier"][KAR_SHOPIER], S["etsy"][KAR_ETSY] = "outOfStock", "inactive"
        self.assertEqual(len(stok.kontrol(self.u, self.m)[0]), 1)  # sitede hâlâ satılık
        self.kar["sold"] = True
        self.assertEqual(stok.kontrol(self.u, self.m), ([], True))

    def test_kapali_ya_da_suresi_dolmus_etsy_ilani_satis_degil(self):
        for durum in ("inactive", "expired"):
            S["etsy"][KAR_ETSY] = durum
            self.assertEqual(stok.kontrol(self.u, self.m), ([], True))

    def test_okunamayan_magaza(self):
        S["kod"]["shopier"] = 403
        uyari, tamam = stok.kontrol(self.u, self.m)
        self.assertEqual(([b for b, _ in uyari], tamam), (["Shopier bağlantısı çalışmıyor"], False))

    def test_toplu_satis_tek_uyari(self):
        for no in list(S["shopier"])[:4]:
            S["shopier"][no] = "outOfStock"
        self.assertEqual([b for b, _ in stok.kontrol(self.u, self.m)[0]], ["Aynı anda çok ürün satılmış görünüyor"])


if __name__ == "__main__":
    unittest.main()
