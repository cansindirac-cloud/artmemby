# ArtMemby web sitesi

El yapımı bez bebekler, patchwork kitap kılıfları ve dantel örtüler. Ürünler Shopier ve Etsy mağazalarına bağlanır.

- Ürünler `products.json` dosyasında. `shopierUrl` ve `etsyUrl` doldurulursa butonlar doğrudan o ürüne gider; boşsa mağazaya yönlenir.
- Etsy'den yeni CSV indirince: `python tools/etsy_csv_to_json.py EtsyListingsDownload.csv products.json`
- Site GitHub Pages ile yayınlanır.

## Stok eşitleme

`.github/workflows/stok.yml` yarım saatte bir Shopier ve Etsy'ye bakar. Bir ürün birinde tükenince öbür mağazadaki ilanı kapatır ve sitede "yuvasını buldu" yazar. Shopier'deki fiyat değişikliği %50'den küçükse siteye geçer. Yapamadığı işi issue olarak açar.

- Gerekli secret'lar: `SHOPIER_PAT` ve `ETSY_KEY` (`keystring:shared_secret`). Yoksa hiçbir şey yapmaz.
- Etsy ilanını kapatabilmesi için "Etsy iznini ver" işlemi bir kez çalıştırılır.
- Yeniden satışa açarken önce tükenen mağazanın stoğunu artırın, sonra `products.json` içinde `sold` alanını `false` yapın.
- Testler: `python3 -m unittest discover otomasyon`
