# ArtMemby web sitesi

El yapımı bez bebekler, patchwork kitap kılıfları ve dantel örtüler. Ürünler Shopier ve Etsy mağazalarına bağlanır.

- Ürünler `products.json` dosyasında. `shopierUrl` ve `etsyUrl` doldurulursa butonlar doğrudan o ürüne gider; boşsa mağazaya yönlenir.
- Etsy'den yeni CSV indirince: `python tools/etsy_csv_to_json.py EtsyListingsDownload.csv products.json`
- Site GitHub Pages ile yayınlanır.

## Stok kontrolü

`.github/workflows/stok.yml` yarım saatte bir Shopier ve Etsy'yi okur. Bir ürün birinde tükendiği hâlde öbür mağazada ya da sitede satılık duruyorsa issue açar, sorun giderilince issue'yu kapatır. Mağazalarda ve sitede hiçbir şeyi değiştirmez.

- Gerekli secret'lar: `SHOPIER_PAT` ve `ETSY_KEY` (`keystring:shared_secret`). Yoksa hiçbir şey yapmaz.
- Testler: `python3 -m unittest discover otomasyon`
