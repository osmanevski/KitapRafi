# SAST taraması — 15 Temmuz 2026

`utkusen/sast-skills` ile o günkü kaynağa (`7537fb6` civarı) yapılan statik güvenlik taramasının çıktıları.
Özet ve bulgu listesi `final-report.md`, tarama türü başına ayrıntı `*-results.md`, mimari çıkarımı `architecture.md`.

## Bugünkü durum (3 Aralık 2026'da kodla karşılaştırıldı)

- Onaylanan 3 bulgu `37bba97` ile düzeltildi ve bugünkü `server.js`'te duruyor:
  - SSRF → `safeFetch` her hop'ta özel/loopback/link-local/metadata adreslerini reddediyor, redirect'ler elle takip ediliyor.
  - Dosya yükleme → yalnız görsel mime'ları kabul ediliyor, uzantı sunucuda türetiliyor, `/uploads` `nosniff` ile sunuluyor.
  - Kimlik doğrulama → `crypto.timingSafeEqual` ve başarısız deneme sınırı (429).
- "Manual review" maddelerinden JSON dosyalarının atomik olmayan yazımı (`writeFileSync`) hâlâ böyle; yalnız yönetici yazımında, eşzamanlı yazımda veri kaybı riski. Herkese açık okuma bilinçli tasarım.
- Mimari dosyası o günkü Windows/PM2 sunucusunu anlatır; site sonradan Docker'a taşındı.

Rapordaki adresler (`169.254.169.254`, `127.0.0.1`) yalnız örnek saldırı hedefleridir.
