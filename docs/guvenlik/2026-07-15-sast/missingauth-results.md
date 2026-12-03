# Missing Auth / Broken Access Control Results: Kitap Rafı

## Executive Summary
- Endpoints analyzed: 11
- Vulnerable: 0
- Likely Vulnerable: 1
- Not Vulnerable: 9
- Needs Manual Review: 1

## Findings

### [NOT VULNERABLE] Tüm durum-değiştiren uçlar auth korumalı
- **File**: `server.js:101-104` (`auth` middleware) + rotalar
- **Reason**: `auth`, `ADMIN_KEY && req.headers['x-admin-key'] === ADMIN_KEY` doğrular; `ADMIN_KEY` yoksa admin tamamen devre dışı. Şu yazma uçlarının hepsinde `auth` var: `PUT /api/authors/:id` (260), `POST /api/books` (292), `PUT /api/books/:slug` (314), `DELETE /api/books/:slug` (336), `POST /api/books/ingest` (349), `POST /api/books/:slug/find-cover` (399), `PUT /api/order` (417). Korumasız yazma ucu bulunamadı. Yatay/dikey privesc yok (tek rol).
- **Public uçlar bilinçli**: `GET /api/books`, `GET /api/authors`, `POST /api/auth` — kişisel/salt-okunur site için tasarımca açık.

### [LIKELY VULNERABLE] Kimlik doğrulamada rate-limit yok + zaman-sabiti olmayan karşılaştırma (brute-force oracle)
- **File**: `server.js:289-290` (`POST /api/auth`) ve `server.js:102` (`auth` karşılaştırması)
- **Endpoint / function**: `POST /api/auth`, ayrıca tüm `auth`'lu uçlar
- **Issue**: `POST /api/auth` gönderilen anahtar için `{ok:true/false}` döndüren bir **doğrulama oracle**'ı; üstelik **rate limiting / hesap kilidi yok** (Express'te herhangi bir limiter middleware yok). Karşılaştırma `===` ile yapılıyor (sabit-zamanlı değil) — teorik zamanlama sızıntısı.
- **Impact**: Saldırgan `POST /api/auth`'a sınırsız deneme yaparak admin anahtarını **brute-force** edebilir; başarılı olursa tüm yönetim uçları ele geçer. Pratikte mevcut anahtar 20 karakter rastgele olduğu için kaba kuvvet **infeasible**, bu yüzden Critical değil; ama zayıf/kısa bir anahtar seçilseydi doğrudan istismar edilebilirdi. Sınırlama yokluğu gerçek bir kontrol eksikliği.
- **Remediation**:
  - `POST /api/auth` ve yazma uçlarına IP-başına rate limit (örn. `express-rate-limit`) ve kısa süreli kilit ekle.
  - Anahtar karşılaştırmasını sabit-zamanlı yap (`crypto.timingSafeEqual`).
  - Anahtarın yüksek entropili kalmasını zorunlu kıl (mevcut durumda öyle).
- **Dynamic Test**:
  ```
  # rate-limit yokluğu: hızlı ardışık denemeler hep 200 döner, throttle/lock görülmez
  for i in $(seq 1 50); do
    curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:3000/api/auth -H "x-admin-key: deneme$i"
  done   # hepsi 200; 429/kilit yok => oracle sınırsız
  ```

### [NEEDS MANUAL REVIEW] Public okuma tüm veriyi açığa çıkarıyor
- **File**: `server.js:256-258`
- **Uncertainty**: `GET /api/books`/`/api/authors` tüm veriyi kimliksiz döndürüyor. Bu tasarım gereği (halka açık vitrin) ve hassas PII içermiyor; ama içeriğe ileride özel alan eklenirse gözden geçirilmeli.
- **Suggestion**: Veri modeline özel/taslak alan eklenirse okuma uçlarını filtrele.
