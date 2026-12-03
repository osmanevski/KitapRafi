# Business Logic Analysis Results: Kitap Rafı

## Executive Summary
- Scenarios analyzed: 4
- Vulnerable: 0
- Likely Vulnerable: 0
- Not Vulnerable: 2
- Needs Manual Review: 2

## Findings

### [NEEDS MANUAL REVIEW] Atomik olmayan JSON read-modify-write (eşzamanlı yazımda veri kaybı)
- **File**: `server.js:46-47` (`load`/`save`), tüm yazma uçları
- **Scenario**: Her yazma ucu `books = load()` → değiştir → `save(books)` yapıyor; dosya kilidi/kuyruk yok. Admin ile n8n `ingest` aynı anda yazarsa son yazan diğerini ezer; yazım sırasında süreç çökerse `books.json` bozulabilir.
- **Impact**: Veri bütünlüğü / kayıp. Sömürü için kötü niyet gerekmez; eşzamanlılık yeter.
- **Note**: **Kullanıcı bunu bilinçli olarak düşük öncelik olarak işaretledi** (tek-admin, düşük trafik, kişisel site). Güvenlik açığından çok dayanıklılık borcu. Atomik yazım (temp+rename) ucuz bir iyileştirme olur.

### [NEEDS MANUAL REVIEW] `overwrite` ile sessiz üzerine yazma
- **File**: `server.js:383-387` (`ingest`)
- **Scenario**: `overwrite:true` ile mevcut kitap tümüyle değiştiriliyor. Auth-korumalı olduğu için yetkisiz kötüye kullanım yok; ancak n8n/LLM yanlış `plain`→slug üretirse yanlış kitabı ezebilir (iş mantığı riski, güvenlik değil).
- **Suggestion**: Güncellemede slug eşleşmesini kullanıcıya doğrulat.

### [NOT VULNERABLE] Fiyat/kota/ödül mantığı yok
- **Reason**: Uygulama ticari akış (ödeme, fiyat, kupon, kota, puan) içermiyor; manipüle edilecek ekonomik durum yok.

### [NOT VULNERABLE] Sıralama (`PUT /api/order`)
- **File**: `server.js:417-426`
- **Reason**: Yalnız görüntüleme sırasını değiştirir, auth-korumalı, güvenlik etkisi yok.
