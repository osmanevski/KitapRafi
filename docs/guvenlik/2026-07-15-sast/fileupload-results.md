# File Upload Analysis Results: Kitap Rafı

## Executive Summary
- Upload sites analyzed: 2 (aynı Multer örneği)
- Vulnerable: 0
- Likely Vulnerable: 1
- Not Vulnerable: 0
- Needs Manual Review: 0

## Findings

### [LIKELY VULNERABLE] Uzantı doğrulanmıyor + istemci mime'ına güven → depolanan XSS (SVG/HTML)
- **File**: `server.js:27-39` (Multer `storage`+`upload`), kullanım `server.js:292` (`POST /api/books`) ve `server.js:314` (`PUT /api/books/:slug`)
- **Endpoint / function**: `POST /api/books`, `PUT /api/books/:slug` (`upload.single('cover')`)
- **Issue**: İki zayıflık birleşiyor:
  1. **Dosya adı orijinal uzantıyı koruyor**: `filename = Date.now()+'-'+file.originalname.replace(/[^\w.\-]/g,'_')` (server.js:30-31). Nokta ve tire korunduğu için `evil.svg` / `evil.html` uzantısı olduğu gibi kalır.
  2. **fileFilter yalnız istemci-beyanlı mime'ı kontrol ediyor**: `/^image\/(png|jpe?g|webp|gif)$/.test(file.mimetype)` (server.js:37-38). `file.mimetype` istemciden geliyor; saldırgan `.svg`/`.html` dosyayı `Content-Type: image/png` beyanıyla yükleyebilir → filtre geçer. İçerik/magic-byte doğrulaması yok.
- **Impact**: Yüklenen dosya `uploads/`'a yazılıp `express.static` ile **aynı origin'den** `/uploads/<ts>-evil.svg` (veya `.html`) olarak sunulur. Express, Content-Type'ı **uzantıdan** belirler → `.svg` `image/svg+xml`, `.html` `text/html`. SVG/HTML içine gömülü `<script>` ziyaretçinin tarayıcısında **aynı origin'de** çalışır → depolanan XSS. Admin bu sayfayı açarsa `sessionStorage`'daki admin anahtarı çalınabilir.
- **Azaltıcı faktör**: Yükleme uçları `auth` (admin) ile korumalı; istismar admin anahtarını gerektirir. Bu yüzden "Vulnerable" değil, **Likely Vulnerable** (savunma-derinliği eksiği + admin-kapılı depolanan XSS vektörü). CSRF vektörü düşük: anahtar cookie değil `sessionStorage`'da, özel header gerekiyor.
- **Proof**:
  ```
  POST /api/books  (x-admin-key: <admin>, multipart)
    field "book" = {"plain":"x","authorName":"y"}
    file  "cover" = evil.svg  (Content-Type: image/png beyan)
              içerik: <svg xmlns="http://www.w3.org/2000/svg"><script>alert(document.domain)</script></svg>
  -> fileFilter mime=image/png -> geçer
  -> kaydedilen ad: 1699999999-evil.svg
  -> GET /uploads/1699999999-evil.svg  => Content-Type image/svg+xml => script çalışır
  ```
- **Remediation**:
  - Uzantıyı **allowlist**'e göre sunucuda yeniden üret (mime yerine): yalnız `.png/.jpg/.webp/.gif`; orijinal uzantıyı kullanma.
  - İstemci mime'ına güvenme; **magic-byte** (dosya imzası) doğrula.
  - `.svg`'yi tümden reddet ya da sanitize et.
  - `/uploads` için `Content-Disposition: attachment` ve `Content-Type-Options: nosniff`, hatta ayrı bir cookie'siz alt alan adından sun.
- **Dynamic Test**:
  ```
  printf '%s' '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(document.domain)</script></svg>' > evil.svg
  curl -s -X POST http://localhost:3000/api/books \
    -H "x-admin-key: <ADMIN_KEY>" \
    -F 'book={"plain":"upltest","authorName":"t"}' \
    -F 'cover=@evil.svg;type=image/png'
  # dönen book.cover yolunu tarayıcıda aç; alert çıkarsa depolanan XSS doğrulanmıştır
  ```
