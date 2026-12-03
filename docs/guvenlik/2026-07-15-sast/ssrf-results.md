# SSRF Analysis Results: Kitap Rafı

## Executive Summary
- Outbound call sites analyzed: 3
- Vulnerable: 0
- Likely Vulnerable: 1
- Not Vulnerable: 1
- Needs Manual Review: 1

## Findings

### [LIKELY VULNERABLE] Rastgele URL'den kapak indirme — downloadCover
- **File**: `server.js:108-126` (`downloadCover`), çağrılar `server.js:363` (ingest) ve `server.js:408` (find-cover)
- **Endpoint / function**: `POST /api/books/ingest`, `POST /api/books/:slug/find-cover`
- **Issue**: `downloadCover(url)` istemci/LLM kaynaklı bir URL'ye `fetch(url, { redirect: 'follow' })` ile istek atıyor. Hedef host için **allowlist yok**. `ingest` ucunda URL doğrudan istek gövdesinden geliyor: `let coverUrl = raw.coverUrl || raw.cover` (server.js:357) ve `find-cover` ucunda `req.body.coverUrl` (server.js:405). Tek kontrol `^https?://` regex'i — bu, `http://169.254.169.254/...`, `http://localhost:port/...` veya iç ağ adreslerini engellemez.
- **Impact**: Sunucu, saldırganın belirttiği iç servislere/loopback/metadata uçlarına istek atmaya zorlanabilir (blind SSRF, iç port tarama, iç servis tetikleme). `redirect:'follow'` açık olduğundan dış bir URL iç bir hedefe yönlendirebilir (allowlist bypass). Yanıt yalnız görsel content-type + boyut geçerse diske yazılır; bu **veri sızdırmayı** sınırlar ama isteğin atılmasını engellemez, dolayısıyla blind SSRF ve yan etkiler geçerli kalır.
- **Azaltıcı faktör**: Her iki uç da `auth` (admin `x-admin-key`) ile korumalı. Ancak `ingest` gövdesi n8n üzerinden **LLM çıktısıyla** besleniyor (yarı-güvenilmez); prompt manipülasyonuyla model bir iç URL üretirse sunucu onu çeker. Bu yüzden "Not Vulnerable" değil, **Likely Vulnerable**.
- **Proof**:
  ```
  POST /api/books/ingest  (x-admin-key: <admin>)
  { "plain":"x", "authorName":"y", "coverUrl":"http://169.254.169.254/latest/meta-data/" }
  -> server.js:362 if(coverUrl && /^https?:\/\//)  -> downloadCover(coverUrl)
  -> server.js:113 fetch(url, { signal, redirect:'follow' })  // iç isteğe zorlanır
  ```
- **Remediation**:
  - Host allowlist uygula (yalnız güvenilen kapak kaynakları / Google Books alan adları) VEYA çıkışta URL'yi çözümleyip özel/loopback/link-local/metadata IP aralıklarını (127.0.0.0/8, 10/8, 172.16/12, 192.168/16, 169.254/16, ::1, fc00::/7) reddet — hem ilk hem redirect sonrası hedefte (TOCTOU/DNS-rebinding'e dikkat).
  - `redirect:'manual'` yapıp her yönlendirme hedefini yeniden doğrula.
  - Blocklist'e güvenme; allowlist tercih et.
- **Dynamic Test**:
  ```
  # yerelde bir dinleyici aç (nc -lp 9000), sonra:
  curl -s -X POST http://localhost:3000/api/books/ingest \
    -H "x-admin-key: <ADMIN_KEY>" -H "Content-Type: application/json" \
    -d '{"plain":"ssrf-test","authorName":"t","skipCover":false,"coverUrl":"http://127.0.0.1:9000/hit"}'
  # dinleyiciye istek düşerse SSRF doğrulanmıştır (görsel olmadığı için kaydedilmez ama istek atılır)
  ```

### [NEEDS MANUAL REVIEW] Google Books kapak araması — findCoverViaGoogleBooks
- **File**: `server.js:130-150`
- **Endpoint / function**: `findCoverViaGoogleBooks(title, author)` (ingest + find-cover'dan çağrılır)
- **Uncertainty**: Hedef host sabit (`www.googleapis.com`), yalnız query string kullanıcı etkisinde — bu haliyle klasik SSRF değil. Ancak dönen `imageLinks` URL'si daha sonra `downloadCover`'a gidebilir; asıl risk yukarıdaki downloadCover bulgusunda toplanıyor.
- **Suggestion**: Google'dan dönen `link`'in de allowlist'ten geçmesini sağla (books.google.com/googleusercontent gibi).

### [NOT VULNERABLE] Statik/istemci fetch'leri
- **File**: `public/*.html` (`fetch('/api/...')`)
- **Reason**: İstemci fetch'leri aynı-origin sabit yollar; sunucu tarafı SSRF ile ilgisiz.
