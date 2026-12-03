# Security Assessment Final Report

**Project**: Kitap Rafı (roman-rafi)
**Generated**: 2026-07-15
**Scans completed**: idor, sqli, ssrf, xss, rce, xxe, fileupload, pathtraversal, ssti, jwt, missingauth, businesslogic, graphql, hardcodedsecrets

---

## Executive Summary

| Severity | Count |
|----------|-------|
| Critical | 0 |
| High     | 0 |
| Medium   | 2 |
| Low      | 1 |
| **Total confirmed findings** | **3** |

Scans with no confirmed vulnerabilities: SQLi, GraphQL, XSS, RCE, XXE, Path Traversal, SSTI, JWT, IDOR, Hardcoded Secrets
Findings requiring manual review: 4 (SSRF Google-link, Missing-auth public read, 2× Business logic — bkz. ilgili result dosyaları)

> **Bağlam:** Kişisel, salt-okunur bir kitap tanıtım sitesi. Tüm yazma uçları tek bir
> `ADMIN_KEY` ile korumalı; onaylanan 3 bulgunun **hepsi admin-kimliği gerektiriyor**
> (uzaktan, kimliksiz istismar edilemez). Bu yüzden hiçbiri Critical/High'a çıkmadı.
> Kritik pozitif: SQLi/GraphQL/XXE/SSTI/JWT/RCE **uygulanamaz** (DB/template/XML/JWT/eval yok),
> ve daha önce eklenen `esc()`/`em()` sanitizer sayesinde **DOM-XSS temiz**.

---

## Vulnerability Index

| # | Title | Type | Severity | Endpoint / File |
|---|-------|------|----------|----------------|
| 1 | Rastgele URL'den kapak indirme (host allowlist yok, redirect takibi) | SSRF | Medium | `POST /api/books/ingest`, `POST /api/books/:slug/find-cover` — `server.js:108` |
| 2 | Dosya uzantısı doğrulanmıyor + istemci mime'ına güven → depolanan XSS | File Upload | Medium | `POST /api/books`, `PUT /api/books/:slug` — `server.js:27` |
| 3 | Kimlik doğrulamada rate-limit yok (brute-force oracle) + zaman-sabiti olmayan karşılaştırma | Missing Auth / Weak Auth | Low | `POST /api/auth`, `server.js:102` |

---

## Findings

### Medium

#### Rastgele URL'den kapak indirme — SSRF ⚠ Likely Vulnerable

- **Source scan**: `sast/ssrf-results.md`
- **Classification**: Likely Vulnerable
- **Endpoint / File**: `POST /api/books/ingest`, `POST /api/books/:slug/find-cover` — `server.js:108-126` (`downloadCover`), sinkler 363 & 408
- **Severity rationale**: SSRF varsayılan olarak High'tir (iç servisler/metadata), ancak burada her iki uç da admin-kimliği gerektiriyor ve yanıt yalnız görsel content-type/boyut geçerse kaydediliyor (veri sızdırma sınırlı). Blind SSRF + iç istek tetikleme geçerli kaldığından **Medium**.
- **Issue**: `downloadCover(url)` istemci/LLM kaynaklı URL'ye `redirect:'follow'` ile istek atıyor; host allowlist yok, tek kontrol `^https?://`. `ingest`'te URL doğrudan gövdeden (`raw.coverUrl||raw.cover`), `find-cover`'da `req.body.coverUrl`.
- **Impact**: Sunucu, saldırgan/LLM'in verdiği `http://169.254.169.254/...`, `http://localhost:port/...` veya iç ağ adreslerine istek atmaya zorlanabilir (metadata, iç port tarama, iç servis tetikleme). `ingest` gövdesi n8n üzerinden LLM çıktısıyla besleniyor (yarı-güvenilmez).
- **Proof**:
  ```
  POST /api/books/ingest  (x-admin-key: <admin>)
  { "plain":"x","authorName":"y","coverUrl":"http://169.254.169.254/latest/meta-data/" }
  -> server.js:362  downloadCover(coverUrl)
  -> server.js:113  fetch(url, { redirect:'follow' })   // iç isteğe zorlanır
  ```
- **Remediation**: Host allowlist (güvenilen kapak kaynakları) VEYA çıkışta URL'yi çözümleyip özel/loopback/link-local/metadata IP aralıklarını reddet (ilk + redirect sonrası hedefte; DNS-rebinding/TOCTOU'ya dikkat). `redirect:'manual'` yapıp her hedefi yeniden doğrula. Blocklist değil allowlist.
- **Dynamic Test**:
  ```
  # nc -lp 9000  (dinleyici), sonra:
  curl -s -X POST http://localhost:3000/api/books/ingest \
    -H "x-admin-key: <ADMIN_KEY>" -H "Content-Type: application/json" \
    -d '{"plain":"ssrf","authorName":"t","coverUrl":"http://127.0.0.1:9000/hit"}'
  # dinleyiciye istek düşerse SSRF doğrulanır
  ```

#### Dosya yükleme: uzantı/mime doğrulanmıyor → depolanan XSS — File Upload ⚠ Likely Vulnerable

- **Source scan**: `sast/fileupload-results.md`
- **Classification**: Likely Vulnerable
- **Endpoint / File**: `POST /api/books`, `PUT /api/books/:slug` — `server.js:27-39` (Multer)
- **Severity rationale**: Depolanan içeriğin başkalarınca erişilebilmesi (aynı origin'den sunulan SVG/HTML) varsayılan High'tır; istismar admin anahtarı gerektirdiği için **Medium**. Başarılı olursa aynı-origin XSS ile admin `sessionStorage` anahtarı çalınabilir.
- **Issue**: (1) `filename` orijinal uzantıyı koruyor (`.svg`/`.html` kalır). (2) `fileFilter` yalnız istemci-beyanlı `file.mimetype`'ı kontrol ediyor; magic-byte doğrulaması yok. Saldırgan `.svg`'yi `image/png` beyanıyla yükleyip filtreyi geçer.
- **Impact**: `/uploads/<ts>-evil.svg` aynı origin'den `image/svg+xml` sunulur; gömülü `<script>` çalışır → depolanan XSS.
- **Proof**:
  ```
  POST /api/books (x-admin-key, multipart)
    cover=evil.svg (Content-Type: image/png beyan)
    içerik: <svg xmlns="http://www.w3.org/2000/svg"><script>alert(document.domain)</script></svg>
  -> fileFilter geçer -> 1699999999-evil.svg -> GET /uploads/...svg => script çalışır
  ```
- **Remediation**: Uzantıyı sunucuda allowlist'e göre yeniden üret (mime'a güvenme); magic-byte doğrula; `.svg`'yi reddet/sanitize et; `/uploads`'ı `X-Content-Type-Options: nosniff` + `Content-Disposition: attachment` ile, tercihen cookie'siz ayrı alt alan adından sun.
- **Dynamic Test**:
  ```
  printf '%s' '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(document.domain)</script></svg>' > evil.svg
  curl -s -X POST http://localhost:3000/api/books -H "x-admin-key: <ADMIN_KEY>" \
    -F 'book={"plain":"upltest","authorName":"t"}' -F 'cover=@evil.svg;type=image/png'
  # dönen book.cover yolunu tarayıcıda aç; alert çıkarsa doğrulanır
  ```

---

### Low

#### Kimlik doğrulamada rate-limit yok (brute-force oracle) — Missing/Weak Auth ⚠ Likely Vulnerable

- **Source scan**: `sast/missingauth-results.md`
- **Classification**: Likely Vulnerable
- **Endpoint / File**: `POST /api/auth` (`server.js:289-290`), `auth` karşılaştırması (`server.js:102`)
- **Severity rationale**: `POST /api/auth` sınırsız bir doğrulama oracle'ı ve rate-limit yok; ancak mevcut anahtar 20 karakter rastgele olduğundan kaba kuvvet pratikte infeasible → **Low**. Zayıf anahtar seçilseydi Medium/High olurdu.
- **Issue**: Rate limiting / kilit yok; `===` ile sabit-zamanlı olmayan karşılaştırma (teorik zamanlama sızıntısı).
- **Impact**: Sınırsız deneme ile anahtar brute-force edilebilir; başarı = tüm yönetim uçlarının ele geçmesi.
- **Proof**:
  ```
  for i in $(seq 1 50); do curl -s -o /dev/null -w "%{http_code}\n" \
    -X POST http://localhost:3000/api/auth -H "x-admin-key: deneme$i"; done
  # hepsi 200; 429/kilit yok => oracle sınırsız
  ```
- **Remediation**: `express-rate-limit` ile IP-başına limit + kısa kilit; anahtar karşılaştırmasını `crypto.timingSafeEqual` ile yap; yüksek entropili anahtarı zorunlu tut.
- **Dynamic Test**: (yukarıdaki döngü) 50 hızlı denemede 429/throttle görülmüyorsa doğrulanmıştır.

---

## Appendix: Scan Coverage

| Scan | Result File | Status |
|------|-------------|--------|
| IDOR | `sast/idor-results.md` | Completed (Not Vulnerable — tek-admin, ownership yok) |
| SQLi | `sast/sqli-results.md` | Completed (Uygulanamaz — DB yok) |
| SSRF | `sast/ssrf-results.md` | Completed (1 Likely Vulnerable) |
| XSS | `sast/xss-results.md` | Completed (Not Vulnerable — sanitizer'la azaltıldı) |
| RCE | `sast/rce-results.md` | Completed (Not Vulnerable — eval/exec yok) |
| XXE | `sast/xxe-results.md` | Completed (Uygulanamaz — XML yok) |
| File Upload | `sast/fileupload-results.md` | Completed (1 Likely Vulnerable) |
| Path Traversal | `sast/pathtraversal-results.md` | Completed (Not Vulnerable) |
| SSTI | `sast/ssti-results.md` | Completed (Uygulanamaz — template engine yok) |
| JWT | `sast/jwt-results.md` | Completed (Uygulanamaz — JWT yok) |
| Missing Auth | `sast/missingauth-results.md` | Completed (1 Likely Vulnerable) |
| Business Logic | `sast/businesslogic-results.md` | Completed (2 Needs Manual Review) |
| GraphQL injection | `sast/graphql-results.md` | Completed (Uygulanamaz) |
| Hardcoded Secrets | `sast/hardcodedsecrets-results.md` | Completed (Not Vulnerable — temiz) |
