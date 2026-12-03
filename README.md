# Kitap Rafı

Okuduğum kitapların kataloğu. Ana görünüm terminal tarzı liste kataloğu; yanında klasik
katalog, kaydırma animasyonlarıyla gezilen kitap sergisi ve yapay zekâ destekli kitap
ekleme içeren yönetim paneli var. Katalog verisi Notion aynasından otomatik üretilir.

## Teknoloji

- Node.js + Express
- Multer ile kapak yükleme
- Vanilla HTML, CSS ve JavaScript
- Kitap ve yazar verileri için JSON dosyaları
- Katalog üretimi için Python (`katalog-pipeline/`)
- Canlıda Docker (`Dockerfile`, `docker-compose.yml`) ve Caddy

## Yerel kurulum

```bash
npm install
ADMIN_KEY=guclu-bir-sifre npm start
```

- Site: http://localhost:3000
- Yönetim paneli: http://localhost:3000/admin.html

`ADMIN_KEY` zorunludur. Ayarlanmazsa site açılır ancak yönetim işlemleri güvenlik için
devre dışı kalır. Kod içinde varsayılan veya gömülü admin şifresi yoktur.

İsteğe bağlı `GOOGLE_BOOKS_KEY`, Google Books'un anahtarsız kota sınırına takılmasını
önler. Anahtar yoksa veya Google sonuç vermezse kapak araması Open Library'ye düşer.

Windows CMD:

```cmd
set "ADMIN_KEY=guclu-bir-sifre"
npm start
```

## Doğrulama

```bash
npm test
```

`npm test` deterministik kontrolleri tek komutta çalıştırır: `node --check server.js`,
`node scripts/test-parse.js`, `bash scripts/orchestration-check.sh` ve
`bash scripts/agent-protocol-check.sh`. İlk başarısız kontrolde durur ve sıfırdan farklı
çıkış kodu döner. Sunucu başlatmaz, ağ erişimi istemez.

## Yönetim paneli

- **+ Yeni Kitap** ile kitap eklenir; mevcut kitaplar düzenlenebilir, silinebilir ve sıralanabilir.
- **Yapay Zekâ ile Ekle** kutusuna kitap adı (ve isteğe bağlı yazar) girilir; model kitabı
  araştırıp sergiye ekler (bkz. [Yapay zekâ ile kitap ekleme](#yapay-zekâ-ile-kitap-ekleme)).
- Yazar bilgileri **Yazarlar** sekmesinden ortak bir dosya olarak yönetilir.
- Kapak görseli yüklenebilir veya Google Books/Open Library üzerinden aranabilir.
- Kapak yoksa renk paleti ve yazı dizilimiyle tipografik CSS kapak gösterilir.
- Metinde `*vurgu*` kullanımı güvenli biçimde `<em>` vurgusuna dönüştürülür.
- Özet ve biyografi paragrafları boş satırlarla ayrılır.
- Künye ve eser satırları `Değer|Etiket` biçimindedir.

## Veri ve dosyalar

- Kitaplar: `data/books.json`
- Yazarlar: `data/authors.json`
- Yüklenen kapaklar: `uploads/`
- Kullanıcı arayüzü: `public/index.html`
- Yönetim paneli: `public/admin.html`
- Sunucu/API: `server.js`

Canlı sunucudaki `data/` ve `uploads/` üretim verisidir. Yerel kopyalar yalnız geliştirme
verisi sayılır ve canlıyla eşit olmak zorunda değildir. Kod dağıtırken bu iki klasörü
sunucuya kopyalama; canlı kitap, yazar ve kapak verilerini ezme.

## Canlı ortam

- Site: https://osmanevski.com/kitaprafi/ (kanonik adres; eski
  `kitaprafi.osmanevski.com` yalnız 308 ile buraya yönlenir)
- Görünümler: ana adres terminal katalog, klasik katalog `/kitaprafi/klasik/`, kitap
  sergisi `/kitaprafi/sergi`, yönetim paneli `/kitaprafi/admin.html`
- Uygulama: `docker-compose.yml` ile Docker konteyneri `kitaprafi`, yalnız
  `127.0.0.1:3000`'e bağlı. `data/` ve `uploads/` konteynere volume olarak bağlanır.
  Gizli değerler sunucudaki `.env` dosyasındadır (depoya girmez).
- Katalog verisi: `kitap-katalogu.timer` (bkz. [Katalog verisi](#katalog-verisi))
- Reverse proxy ve HTTPS: Caddy

Kod güncellemesinde yalnız değişen kod/statik dosyaları gönder; `server.js` veya
bağımlılıklar değiştiyse konteyneri sunucudaki uygulama dizininde
`docker compose up -d --build` ile yeniden kur. `data/`, `uploads/` ve `.env`
dosyasını ezme.

## Katalog verisi

Terminal ve klasik katalogların okuduğu `books.json`, Notion aynasındaki `Kitaplar.md`
tablosundan `katalog-pipeline/build.py` ile üretilir. Yayın yılları aynada olmadığı için
`katalog-pipeline/yayin-yillari.json` içinde ayrı tutulur; yeniden üretim bu yılları
silmez.
Haritada kaydı olmayan kitapların yılı için `python3 katalog-pipeline/enrich-years.py`
Open Library'den öneri listeler (dosyaya yazmaz); `--write` önerileri haritaya ekler,
ardından `build.py` yeniden çalıştırılır.

Canlıda sunucudaki `kitap-katalogu.timer` 30 dakikada bir `kitap-katalogu.service`
birimini çalıştırır; dosya konteynerin dışında ayrı bir katalog dizinine yazılır ve Caddy
`/kitaprafi/books.json` ile `/kitaprafi/klasik/books.json` yollarını oradan sunar. Birim
dosyaları ve kurulum notu `deploy/` altındadır.

Yerelde `python3 katalog-pipeline/build.py` varsayılan olarak `public/books.json`
dosyasını yazar; kaynak ve hedef `--src` ve `--out` ile değiştirilebilir.

## Yapay zekâ ile kitap ekleme

Yönetim panelindeki **Yapay Zekâ ile Ekle** kutusu korumalı `/api/books/ai-add`
endpoint'ini çağırır. Sunucu `GEMINI_API_KEY` varsa Gemini API'yi, yoksa `OPENROUTER_KEY`
ile OpenRouter'ı kullanır; model `AI_MODEL` ile seçilir (varsayılan `gemini-3.7-flash`,
OpenRouter'da `google/gemini-3.7-flash`). Anahtar yoksa endpoint 503 döner. Üretilen
kitap, dış araçlar için de açık olan korumalı `/api/books/ingest` endpoint'iyle aynı
yoldan eklenir.

Eski n8n otomasyonu emekliye ayrıldı; n8n sunucusu artık çalışmıyor.
`n8n-workflow.json` ve [OTOMASYON.md](OTOMASYON.md) yalnız tarihî kayıt olarak duruyor.

## Terminal liste kataloğu (26 Eylül 2026)

Kaynak `public/vt/`; canlı ana adres `https://osmanevski.com/kitaprafi/`.
`/kitaprafi/vt/` aynı görünümü açar. Klasik liste `/kitaprafi/klasik/`, eski sergi
`/kitaprafi/sergi` altında korunur. Liste `/kitaprafi/books.json` verisini kullanır
(yerelde `public/books.json`, canlıda timer'ın ürettiği katalog dosyası); serginin
`data/books.json` veya `/api/books` verisi değildir.

Canlı Caddy terminal dosyalarını `/opt/kitaprafi/public/vt/` içinden doğrudan sunar.
Yalnız değişen `public/vt/` dosyalarını aynı sunucu dizinine kopyala; konteyneri
ve canlı veri dosyalarını değiştirme. Ana site deposundaki katalog dosyaları artık
kaynak değildir. Ortak fontlar, favicon ve duvar kâğıdı ana siteden yüklenir.
Yerel önizlemede `/kitaprafi/vt/*` yollarını bu dizine, `/kitaprafi/books.json`
yolunu `public/books.json` dosyasına yönlendir. Normal sergi geliştirme akışı aynıdır.
Kontrol: `node scripts/test-terminal-catalog.mjs`, `node --check public/vt/app.js`, `npm test`.
