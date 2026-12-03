# Handoff: TASK-20261203-001-enrich-years-guncel

## Bayat olan

- `books.json` yolu `katalog-pipeline/books.json` idi; o dosya yok. build çıktısı
  yerelde `public/books.json`, canlıda `/opt/kitaprafi-katalog/books.json`.
- Yılı `books.json`'a yazıyordu; `build.py` (yayin-yillari.json'dan sonra eklendi)
  her çalışmada `year`'ı yeniden kurduğu için yazılan yıl kayboluyordu.
- Hedef seçimi `year == ""` idi; build haritada olmayan başlıkta yılı bitirme
  tarihine düşürdüğü için yeni kitaplar hedeften kaçıyordu.
- Önbellek `.ol-year-cache.json` gitignore'da değildi.

## Yapılan

- Hedef: katalogda olup `yayin-yillari.json`'da anahtarı olmayan başlıklar.
  Değeri `""` olan anahtarlar bilinçli boş sayılır.
- Varsayılan kuru çalıştırma; `--write` yalnız ekler. `--books/--years/--cache`.
- User-Agent genel bir istemci adı oldu.

## Doğrulama (2026-12-03)

- Kuru çalıştırma gerçek dosyalarla: 111 kitap, 1 hedef (İttihatçılık → 2006 önerisi);
  dosya özetleri önce/sonra aynı. İlk denemede Open Library 30 sn zaman aşımı verdi.
- `--write` kopyada (ağsız, önbellek dolu): 2 ekleme, mevcut değer değişmedi,
  5 Sherlock `""` korundu; kopyalar silindi.
- `npm test`: çıkış 0.
