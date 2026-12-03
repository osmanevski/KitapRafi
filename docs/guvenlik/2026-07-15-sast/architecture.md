# Architecture: Kitap Rafı (roman-rafi)

Kişisel, halka açık (salt-okunur) kitap tanıtım sitesi + admin paneli. Tek kişilik
(single-admin) yönetim; ziyaretçiler yalnızca okur. İçerik kısmen bir LLM (OpenRouter)
tarafından n8n otomasyonu üzerinden üretilir.

## Technology Stack

| Category | Details |
|---|---|
| Languages | Node.js (JavaScript, server), vanilla HTML/CSS/JS (frontend) |
| Frameworks | Express 4, Multer (dosya yükleme). Template engine YOK, ORM YOK, build sistemi YOK. |
| Databases | Yok. Veri düz JSON dosyalarında: `data/books.json`, `data/authors.json`. Cache/broker yok. |
| Auth mechanism | Tek `ADMIN_KEY` (ortam değişkeni); yazma uçlarında `x-admin-key` header karşılaştırması. Oturum/JWT/cookie yok. |
| Infrastructure | Windows sunucu, PM2 (`kitaprafi`, port 3000), Caddy reverse proxy (otomatik HTTPS) → kitaprafi.osmanevski.com |
| External services | Google Books API (kapak arama, anahtarsız); rastgele URL'den kapak indirme; OpenRouter (yalnız n8n/script tarafında, sunucuda değil) |

## Architecture Overview

Tek süreçli (monolit) bir Express uygulaması (`server.js`, ~430 satır):
- `express.static` ile `public/` (frontend) ve `/uploads` (kapak görselleri) sunulur.
- `/api/*` JSON uçları veriyi `data/*.json` dosyalarından okur/yazar (senkron `fs`).
- Yazma uçları `auth` middleware'i ile `ADMIN_KEY` korumalı; okuma uçları herkese açık.
- `scripts/` altında CLI yardımcıları (1000kitap kazıyıcı, OpenRouter doldurucu, kapak yükleyici) — sunucudan bağımsız, ayrı çalışır.
- `n8n-workflow.json`: harici n8n formundan gelen kitap adını LLM'e sorup `/api/books/ingest`'e POST eder.

Frontend: `public/index.html` (scroll-animasyonlu tanıtım) ve `public/admin.html` (kitap/yazar CRUD paneli). Her ikisi de `/api/*` uçlarını `fetch` ile tüketir. Admin, anahtarı `sessionStorage`'da tutar ve `x-admin-key` header'ı ile gönderir.

## Data Flow

1. **Ziyaretçi okuma:** Tarayıcı → `GET /api/books` / `GET /api/authors` → JSON → `index.html` içinde `innerHTML`/`textContent` ile render. (İçerik, `esc()`/`em()` sanitizer'ından geçirilir.)
2. **Admin yazma:** admin.html form → `x-admin-key` header + JSON/multipart → `POST/PUT/DELETE /api/books*`, `PUT /api/authors/:id`, `PUT /api/order` → `data/*.json`'a yazılır.
3. **Kapak yükleme:** admin multipart `cover` alanı → Multer → `uploads/` → yol `book.cover` olarak JSON'a kaydedilir, `/uploads/...` ile statik sunulur.
4. **Otomasyon (n8n/LLM):** harici form → LLM (OpenRouter) JSON üretir → `POST /api/books/ingest` (admin key) → sunucu `coverUrl`'yi indirir (`downloadCover`) veya Google Books'tan bulur → `data/books.json`.

## Entry Points

| Entry Point | Type | Auth Required | Description |
|---|---|---|---|
| `GET /api/books` | HTTP | Hayır | Tüm kitaplar + yazar verisi (public) |
| `GET /api/authors` | HTTP | Hayır | Tüm yazarlar (public) |
| `POST /api/auth` | HTTP | Hayır | Admin anahtar doğrulama; `{ok:true/false}` döner |
| `PUT /api/authors/:id` | HTTP | Evet | Yazar oluştur/güncelle |
| `POST /api/books` | HTTP (multipart) | Evet | Kitap ekle + kapak yükle (`req.body.book` = JSON string) |
| `PUT /api/books/:slug` | HTTP (multipart) | Evet | Kitap güncelle + kapak |
| `DELETE /api/books/:slug` | HTTP | Evet | Kitap sil |
| `POST /api/books/ingest` | HTTP (JSON) | Evet | n8n/LLM girişi; `coverUrl` indirir (dış istek) |
| `POST /api/books/:slug/find-cover` | HTTP | Evet | Google Books'tan kapak bulup indirir (dış istek) |
| `PUT /api/order` | HTTP | Evet | Kitap sıralaması |
| `/uploads/*` | Static | Hayır | Yüklenen kapak dosyaları |
| `/` `public/*` | Static | Hayır | Frontend (index.html, admin.html, ikonlar) |

## Trust Boundaries

- **Ziyaretçi (güvenilmez) → sunucu:** Public okuma uçları; yazma uçları `ADMIN_KEY` bariyeriyle korunur.
- **Admin/n8n istemcisi → sunucu:** `x-admin-key` header'ı tek yetki katmanı. n8n gövdesi (LLM çıktısı) güvenilmez veri olarak sunucuya girer.
- **Sunucu → dış servisler:** `downloadCover(url)` rastgele http(s) URL'sine istek atar (redirect takip eder); `findCoverViaGoogleBooks` Google API'sine gider. Buraya giren URL admin/LLM etkisinde. (SSRF sinki)
- **Sunucu → istemci:** JSON içerik tarayıcıda `innerHTML` ile basılıyor. (XSS sinki — yakın zamanda `esc()`/`em()` ile azaltıldı.)
- **Yükleme → dosya sistemi/statik sunum:** Multer `uploads/`'a yazar, dosyalar aynı origin'den statik sunulur. (Dosya yükleme sinki)

## Sensitive Data Inventory

| Data Type | Where Stored | How Accessed | Protection |
|---|---|---|---|
| Admin anahtarı (`ADMIN_KEY`) | Sunucuda ortam değişkeni (setx, PM2) | `x-admin-key` header karşılaştırması | Kodda gömülü değil; env zorunlu, yoksa admin devre dışı |
| Admin anahtarı (istemci tarafı) | Tarayıcı `sessionStorage` (`rr-key`) | admin.html fetch header'ı | Aynı-origin JS'e açık (XSS riski buraya bağlı) |
| OpenRouter API anahtarı | n8n workflow node'u (sunucu tarafı DB) / script env | HTTP Authorization header | Repoda placeholder; canlı değer yalnız n8n'de |
| Kitap/yazar içeriği | `data/*.json` | `/api/*` | Yazma admin-korumalı; okuma public (hassas PII değil) |
| Kapak görselleri | `uploads/` | `/uploads/*` statik | Public; Multer mime/size filtreli |

## Notlar (sonraki fazlar için ipuçları — burada zafiyet raporlanmaz)

- Veritabanı/ORM yok → SQLi, GraphQL kapsam dışı beklenir.
- Template engine yok → SSTI kapsam dışı beklenir. XML parse yok → XXE kapsam dışı.
- JWT yok → JWT kapsam dışı. `eval`/`child_process`/deserialization yok → RCE düşük.
- İlgi çekici sinkler: `downloadCover` (SSRF), Multer yükleme (fileupload), `innerHTML` (XSS, azaltılmış), tek-anahtar yetki (missingauth/authz), slug/dosya yolları (pathtraversal).
