"""python3 -m unittest discover otomasyon   (sahte Shopier ve Etsy sunucusuyla)"""
import copy
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
S = {}


class Sahte(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def yanit(self, kod, veri):
        self.send_response(kod)
        self.end_headers()
        self.wfile.write(json.dumps(veri).encode())

    def do_GET(self):
        S["istek"].append(("GET", self.path))
        no = self.path.rsplit("/", 1)[1]
        if self.path.startswith("/s/products/"):
            if S["shopier_kod"]:
                return self.yanit(S["shopier_kod"], {})
            u = S["shopier"].get(no)
            return self.yanit(200, u) if u else self.yanit(404, {})
        u = S["etsy"].get(no)
        return self.yanit(200, {"state": u, "shop_id": 7}) if u else self.yanit(404, {})

    def do_PUT(self):
        S["istek"].append(("PUT", self.path))
        no = self.path.rsplit("/", 1)[1]
        assert json.loads(self.rfile.read(int(self.headers["Content-Length"]))) == {"stockQuantity": 0}
        if S["yazma_kapali"]:
            return self.yanit(403, {})
        S["shopier"][no]["stockStatus"] = "outOfStock"
        self.yanit(200, {})

    def do_PATCH(self):
        S["istek"].append(("PATCH", self.path))
        assert self.headers["Authorization"] == "Bearer erisim"
        no = self.path.rsplit("/", 1)[1]
        S["etsy"][no] = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())["state"][0]
        self.yanit(200, {"state": S["etsy"][no]})

    def do_POST(self):
        q = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode()).items()}
        S["token"].append(q)
        if q.get("refresh_token", S["yenileme"]) != S["yenileme"]:
            return self.yanit(400, {})
        S["yenileme"] += "x"
        self.yanit(200, {"access_token": "erisim", "refresh_token": S["yenileme"]})


sunucu = HTTPServer(("127.0.0.1", 0), Sahte)
threading.Thread(target=sunucu.serve_forever, daemon=True).start()
KOK = f"http://127.0.0.1:{sunucu.server_port}"
os.environ.update(SHOPIER_API=KOK + "/s", ETSY_API=KOK + "/e", ETSY_TOKEN_URL=KOK + "/token",
                  SHOPIER_PAT="pat", ETSY_KEY="anahtar:gizli", no_proxy="127.0.0.1")

import etsy_izin  # noqa: E402
import stok  # noqa: E402

with open(os.path.join(stok.DEPO, "products.json"), encoding="utf-8") as f:
    URUNLER = json.load(f)
KAR = "45127894", "1341702402"


class Stok(unittest.TestCase):
    def setUp(self):
        self.u = copy.deepcopy(URUNLER)
        for p in self.u:
            p["sold"] = False
        S.update(istek=[], token=[], shopier_kod=None, yazma_kapali=False, yenileme="r",
                 shopier={stok.Shopier.no(p): {"stockStatus": "inStock", "priceData": {"currency": "TRY", "price": f"{p['price']:.2f}"}}
                          for p in self.u if stok.Shopier.no(p)},
                 etsy={stok.Etsy.no(p): "active" for p in self.u if stok.Etsy.no(p)})
        self.m = [stok.Shopier("pat"), stok.Etsy("anahtar:gizli", "erisim")]
        self.kar = next(p for p in self.u if p.get("name") == "Kar Tanesi")

    def yazmalar(self):
        return [i for i in S["istek"] if i[0] != "GET"]

    def test_degisiklik_yok(self):
        self.assertEqual(stok.esitle(self.u, self.m), ([], [], False))
        self.assertEqual(self.yazmalar(), [])

    def test_shopierde_satilan_etsyde_kapanir(self):
        S["shopier"][KAR[0]]["stockStatus"] = "outOfStock"
        _, uyari, degisti = stok.esitle(self.u, self.m)
        self.assertEqual((uyari, degisti, self.kar["sold"], S["etsy"][KAR[1]]), ([], True, True, "inactive"))
        S["istek"].clear()
        self.assertEqual(stok.esitle(self.u, self.m), ([], [], False))
        self.assertEqual(self.yazmalar(), [])

    def test_etsyde_satilan_shopierde_kapanir(self):
        S["etsy"][KAR[1]] = "sold_out"
        stok.esitle(self.u, self.m)
        self.assertEqual((self.kar["sold"], S["shopier"][KAR[0]]["stockStatus"]), (True, "outOfStock"))
        self.assertEqual(len(self.yazmalar()), 1)

    def test_etsyde_kapali_ya_da_suresi_dolmus_ilan_satis_degil(self):
        for durum in ("inactive", "expired"):
            S["etsy"][KAR[1]] = durum
            self.assertEqual(stok.esitle(self.u, self.m), ([], [], False))

    def test_izin_yoksa_uyarir_ve_sonraki_turda_yeniden_dener(self):
        S["shopier"][KAR[0]]["stockStatus"] = "outOfStock"
        self.m[1].token = None
        self.assertIn("Etsy ilanını elle kapatın", stok.esitle(self.u, self.m)[1][0][0])
        self.assertTrue(self.kar["sold"])
        self.m[1].token = "erisim"
        self.assertEqual(stok.esitle(self.u, self.m)[1], [])
        self.assertEqual(S["etsy"][KAR[1]], "inactive")

    def test_shopier_yazmayi_reddederse_uyarir(self):
        S["etsy"][KAR[1]], S["yazma_kapali"] = "sold_out", True
        self.assertIn("Shopier ilanını elle kapatın", stok.esitle(self.u, self.m)[1][0][0])

    def test_shopier_okunamazsa_hicbir_sey_kapanmaz(self):
        S["shopier_kod"] = 403
        _, uyari, degisti = stok.esitle(self.u, self.m)
        self.assertEqual((uyari[0][0], degisti, self.yazmalar()), ("Shopier bağlantısı çalışmıyor", False, []))

    def test_toplu_satista_durur(self):
        for u in list(S["shopier"].values())[:4]:
            u["stockStatus"] = "outOfStock"
        _, uyari, degisti = stok.esitle(self.u, self.m)
        self.assertEqual((len(uyari), degisti, self.yazmalar()), (1, False, []))

    def test_deneme_hicbir_seyi_degistirmez(self):
        S["etsy"][KAR[1]] = "sold_out"
        yapilan, _, degisti = stok.esitle(self.u, self.m, deneme=True)
        self.assertEqual((len(yapilan), degisti, self.kar["sold"], self.yazmalar()), (2, False, False, []))

    def test_kucuk_fiyat_farki_siteye_gecer_buyugu_gecmez(self):
        eski = self.kar["price"]
        S["shopier"][KAR[0]]["priceData"]["price"] = f"{eski * 1.1:.2f}"
        self.assertTrue(stok.esitle(self.u, self.m)[2])
        self.assertAlmostEqual(self.kar["price"], eski * 1.1, places=1)
        S["shopier"][KAR[0]]["priceData"]["price"] = f"{eski * 0.3:.2f}"
        self.assertFalse(stok.esitle(self.u, self.m)[2])


class Izin(unittest.TestCase):
    def setUp(self):
        S.update(token=[], yenileme="r")
        self.d = tempfile.TemporaryDirectory()
        os.environ["ETSY_TOKEN_DOSYASI"] = os.path.join(self.d.name, "etsy.enc")

    def tearDown(self):
        self.d.cleanup()

    def test_izin_alinir_sifreli_saklanir_ve_yenilenir(self):
        self.assertIsNone(etsy_izin.erisim_anahtari())
        q = urllib.parse.parse_qs(urllib.parse.urlparse(etsy_izin.baglanti()).query)
        self.assertNotIn("gizli", etsy_izin.baglanti())
        etsy_izin.tamamla(f"{etsy_izin.DONUS}?code=k&state={q['state'][0]}")
        self.assertGreaterEqual(len(S["token"][0]["code_verifier"]), 43)
        with open(os.environ["ETSY_TOKEN_DOSYASI"]) as f:
            self.assertTrue(f.read().startswith("U2FsdGVk"))
        # İkinci yenileme, ilkinde değişen anahtarı kullanabilmeli.
        self.assertEqual([etsy_izin.erisim_anahtari(), etsy_izin.erisim_anahtari()], ["erisim"] * 2)

    def test_yanlis_adres_reddedilir(self):
        with self.assertRaises(etsy_izin.IzinHatasi):
            etsy_izin.tamamla(etsy_izin.DONUS + "?code=k&state=baska")
        self.assertEqual(S["token"], [])


if __name__ == "__main__":
    unittest.main()
