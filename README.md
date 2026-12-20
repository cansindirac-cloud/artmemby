# ArtMemby web sitesi

El yapımı bez bebekler, patchwork kitap kılıfları ve dantel örtüler. Ürünler Shopier ve Etsy mağazalarına bağlanır.

- Ürünler `products.json` dosyasında. `shopierUrl` ve `etsyUrl` doldurulursa butonlar doğrudan o ürüne gider; boşsa mağazaya yönlenir.
- Etsy'den yeni CSV indirince: `python tools/etsy_csv_to_json.py EtsyListingsDownload.csv products.json`
- Site GitHub Pages ile yayınlanır.
