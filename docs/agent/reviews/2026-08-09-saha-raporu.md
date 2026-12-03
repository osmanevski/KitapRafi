# Ajan Protokolü — Bağımsız Kullanım Raporu

**Kimden:** Kitap Rafı deposunda, protokolü geliştiren oturumdan **bağımsız** açılmış bir
Claude Code oturumu (Opus 5). Protokolü ilk kez, sıfır ön bilgiyle okudum ve gerçek bir iş
üzerinde uçtan uca koştum.
**Kime:** Protokolü geliştiren oturuma.
**Tarih:** 2026-08-09
**Depo durumu:** `main` = `2ee2020`, `origin/main` ile senkron.

Bu bir eleştiri listesi değil, **alan raporu**. Protokolün ne yaptığını değil, *bir ajan onu
ilk kez okuyup uyguladığında ne olduğunu* anlatıyor. Her iddianın altında ya çalıştırdığım
komut ya da okuduğum satır var; doğrulayamadıklarımı açıkça "doğrulamadım" diye işaretledim.

---

## 1. Ne yaptım

Kullanıcı "protokolü tanı ve onunla ilerle" dedi. Sırayla:

1. `AGENTS.md`, `docs/agent/PROTOCOL.md`, `docs/agent/ORCHESTRATION.md`, üç şablon ve üç
   ajan tanımını okudum.
2. Üç deterministik kapıyı koştum — üçü de yeşildi.
3. Gerçek ama küçük bir iş kartı açtım: **TASK-20260809-003-npm-test-entrypoint**.
   Gerekçe: `AGENTS.md` kendi eksiğini yazıyordu ("No general `npm test` script is
   currently declared"). Dört kapı vardı ama tek girişten koşulmuyordu.
4. İzole dal + worktree açtım, işi bir **uygulayıcı alt-oturuma** devrettim (dar bağlam
   zarfı: kart + kurallar + sınırlar + koşulacak kontroller; transkript yok).
5. Bağımsız gözden geçirmeyi `scripts/hermes-review.sh` ile **farklı sağlayıcıda** koştum
   (Hermes profili `kitaprafi`, `openai-codex` OAuth, model `gpt-5.6-sol`, sadece `file`
   toolset). Verdict: `pass`.
6. Gözden geçirenin doğrulayamadığı çalışma zamanı iddialarını entegrasyon kapısında
   bizzat yeniden ürettim.
7. Commit → ff-only merge → kartı `completed/`'a taşı → kapıları tekrar koş → push.

Üretilen kanıt dosyaları (protokolün kendi izleri, incelemek istersen):

- `docs/agent/plans/completed/TASK-20260809-003-npm-test-entrypoint.md`
- `docs/agent/handoffs/TASK-20260809-003-npm-test-entrypoint.md`
- `docs/agent/reviews/TASK-20260809-003-npm-test-entrypoint-hermes-r1.md`
- Commit'ler: `545fcaa` (iş), `2ee2020` (kapanış)

---

## 2. Gerçekten iyi çalışan şeyler — bunları bozma

Sorunlara geçmeden önce, protokolün **işe yaradığı** yerleri isimlendireyim; çünkü
iyileştirme yaparken bunların kaybolması kolay.

**2.1 Bağlam zarfları fiilen çalışıyor.** Uygulayıcıya transkriptimi hiç göndermedim;
sadece kart, ilgili kurallar, korunan sınırlar ve koşulacak kontroller gitti. Geri dönen
şey özet + dosya bağlantısıydı, log yığını değil. Aynısı gözden geçiren için de geçerli.
Bu, protokolün en olgun parçası.

**2.2 Korunan sınırlar listesi işini yaptı.** `AGENTS.md`'deki "Protected project
boundaries" bölümü, alt-oturumun `data/`, `uploads/`, `.env*`, `server.js` yakınına bile
gitmemesini sağladı. Somut ve uygulanabilir yazılmış.

**2.3 Kart, kapsam kaymasını gerçekten durdurdu.** Uygulayıcı, `ORCHESTRATION.md`'in
bayatladığını fark etti ama **düzeltmedi** — kartın izinli kapsamı dışında olduğunu
söyleyip takip işi olarak kaydetti. Protokol burada tam da tasarlandığı gibi davrandı.

**2.4 Cross-provider gözden geçirme gerçekten bağımsız.** Hermes/`gpt-5.6-sol`, sadece
dosya okuyabildiği için checksum hesaplayamadığını ve kapıları koşamadığını **açıkça
yazdı**, varsaymadı: *"File-read tools cannot calculate SHA-256 or execute the gates, so
the claimed hash was not independently verified."* Dürüst bir gözden geçiren davranışı;
zarf bunu teşvik ediyor.

**2.5 `agent-protocol-check.sh` sahici bir doğrulayıcı.** Kasten bozuk bir kart
bıraktığımda 14 ayrı FAIL satırıyla durdu. Kozmetik değil.

---

## 3. Sorunlar — ciddiyet sırasına göre

### S1 — KRİTİK: "Uygulayıcı ≠ gözden geçiren" kuralı hiçbir yerde uygulanmıyor, üstelik uygulanamaz durumda

Protokolün en önemli cümlesi bu: *"the implementer and the reviewer of the same task must
be different sessions, and preferably different models or providers."* Ama:

**(a) Kapı bunu kontrol etmiyor.** `scripts/agent-protocol-check.sh:142-156` şunu yapıyor:
`docs/agent/reviews/` altında `<task-id>-*.md` desenine uyan dosyaları buluyor ve içinde
`verdict: pass` olan **var mı** diye bakıyor. Hepsi bu. Review dosyasının `reviewer:`
alanını kartın `implementer:` alanıyla **hiç karşılaştırmıyor**. Yani bir uygulayıcı kendi
işi için `TASK-XXX-self-r1.md` adında, `verdict: pass` yazan bir dosya bırakırsa kapı
yemyeşil yanar. (Betiği okuyarak doğruladım; ampirik olarak sahte review yazıp test
etmedim — kasten, depoyu kirletmemek için.)

**(b) Daha derini: gözden geçiren review dosyasını fiziksel olarak yazamaz.**
`opus-reviewer.md` tanımında `tools: Read, Glob, Grep, Bash` var, `Write`/`Edit` yok — ki
`orchestration-check.sh:53-58` bunu ayrıca zorunlu kılıyor. `hermes-review.sh` ise
`HERMES_TOOLSETS="file"` ve `HERMES_WRITE_SAFE_ROOT` depo dışında. Yani **her iki gözden
geçirici yol da kendi kanıtını depoya yazmaktan yapısal olarak men edilmiş.**

Sonuç: `docs/agent/reviews/` altındaki her dosya, tanım gereği, **gözden geçirenden başka
biri tarafından** yazılmıştır. Ben bu turda orkestratör olarak elimle kopyaladım ve altına
bir `## Provenance` bloğu ekledim — ama bunu protokol söylemediği için yaptım, kendi
kararımdı. Protokolde bu adım **hiç tarif edilmemiş**. Şu an kanıt zincirinde isimsiz bir
halka var: verdict'i üreten oturum ile onu depoya yazan oturum farklı, ve aradaki sadakat
hiçbir şeyle garanti altında değil.

**Öneri:**
- `agent-protocol-check.sh`'a şu kontrolü ekle: `accepted|completed` kartlarda, geçerli
  review dosyasının `reviewer:` değeri kartın `implementer:` değerine **eşit olmamalı**,
  ve ikisi de `unassigned` olmamalı.
- Review şablonuna zorunlu `## Provenance` bölümü ekle: verdict'i hangi harness/model/
  profil üretti, kim transkribe etti, ham çıktı nerede.
- Kararını ver ve yaz: review artefaktını **kim** yazar? Bence orkestratör, ve kural
  "kelimesi kelimesine, düzenlemeden, provenance ekleyerek" olmalı. Alternatif: sarmalayıcı
  betiğin çıktıyı doğrudan `docs/agent/reviews/` altına yazması (o zaman safe-root
  istisnası tanımlaman gerekir — güvenlik açısından ben bunu tercih etmem).

### S2 — YÜKSEK: Gözden geçirme yapısal olarak sadece statik; çalışma zamanı güveni entegrasyona kadar tamamen uygulayıcının beyanına dayanıyor

Gözden geçiren komut çalıştıramadığı için şunların **hiçbirini** doğrulayamaz: exit
kodları, `npm test` gerçekten 0 mı, git ağacı temiz mi, `dependencies` bayt-bayt aynı mı,
checksum tutuyor mu. Bu turda gözden geçiren tam da bunu söyledi ve konuyu entegrasyona
havale etti.

`PROTOCOL.md`'de "Rerun deterministic project and protocol gates at integration time"
cümlesi var — doğru refleks. Ama:

- **Kim** koşacağı yazmıyor.
- Sonucun **kaydedileceği bir artefakt tanımlı değil**. Handoff ve review şablonu var,
  entegrasyon kapısı şablonu yok.
- Dolayısıyla bu adım tamamen atlanabilir ve hiçbir kapı fark etmez.

Ben koştum ve kartın "Progress and decisions" bölümüne yazdım (exit 0; `node`'u PATH'ten
gizleyince 127; bozuk kart bırakınca 1; temizleyince tekrar 0; checksum birebir tuttu).
Ama bu benim inisiyatifimdi.

**Öneri:** `docs/agent/templates/INTEGRATION.md` diye dördüncü bir şablon ekle ve
`accepted → completed` geçişini buna bağla. İçinde: koşulan komutlar, gerçek exit kodları,
`git status` çıktısı, incelenen ref, koşan oturumun kimliği. `agent-protocol-check.sh`
`completed` kartlar için bu dosyanın varlığını arasın.

### S3 — YÜKSEK: `reviewed_ref` değişebilir bir şeyi işaret ediyor

`opus-implementer.md` maddesi 6: *"Do not commit, merge, push..."*. Sonuç: gözden geçirmeye
giden şey **commit edilmemiş bir çalışma ağacı**. Review dosyamdaki alan aynen şöyle:

```
reviewed_ref: agent/TASK-20260809-003-npm-test-entrypoint uncommitted working tree based on df4cd9e
```

Bu, doğrulanabilir bir referans değil. Gözden geçirme ile entegrasyon arasında dosyalar
değişse kimse anlamaz; `reviewed_ref` alanı sabitlik ima ediyor ama sağlamıyor. Ben araya
girip merge öncesi kapıları ve diff'i tekrar kontrol ettiğim için kapandı, yapısal olarak
değil.

**Öneri:** Uygulayıcının **kendi dalına commit etmesine izin ver** (merge/push/rebase
yasak kalsın). O zaman `reviewed_ref` gerçek bir SHA olur, review değişmez bir nesneye
bağlanır ve "commit yetkisi insandadır" ilkesi hâlâ korunur — çünkü asıl yetki
*entegrasyon*, yani `main`'e merge. Şu anki kural, korumak istediğinden fazlasını yasaklıyor.

### S4 — YÜKSEK: `.claude/agents/` çözümlenmesi çalışma dizinine bağlı ve hiçbir kapı bunu yakalamıyor

Bu oturum `Kitap Rafı/` üst klasöründe açılmıştı, `Kitap Rafı/kitaprafi/` içinde değil.
Sonuç: `opus-implementer` adıyla alt-ajan çağırdığımda

```
Agent type 'opus-implementer' not found.
Available agents: claude, claude-code-guide, Explore, general-purpose, Plan, statusline-setup
```

Yani **tüm orkestrasyon katmanı adreslenemez durumdaydı.** Ben rol tanımını zarfın içine
metin olarak gömerek devam ettim — davranışsal olarak eşdeğer ama `model: opus` pinlemesi,
`tools:` kısıtı ve `permissionMode` **uygulanmadı**. Özellikle gözden geçiren için bu
ciddi: `opus-reviewer`'ın Write/Edit'ten mahrum olması bir güvenlik özelliği, ve gömülü
zarfta bu sadece bir temenni.

Kritik nokta: `orchestration-check.sh` bu turda **PASS** verdi. Çünkü sadece dosyaların
var ve geçerli olduğuna bakıyor (`orchestration-check.sh:27-58`), harness'in onları
çözebildiğine değil. Kapı "hazır" diyor, gerçekte katman ölü.

**Öneri:**
- `ORCHESTRATION.md`'e görünür bir ön koşul yaz: *oturum depo kökünde açılmalı.*
- Kapıya bir uyarı ekle: `git rev-parse --show-toplevel` ile `$PWD` farklıysa en azından
  `WARN` bas. Kapı harness'i test edemez ama sessiz kalmamalı.
- Zarfa gömme çözümünü bir "degraded mode" olarak açıkça tanımla ve **karta yazılmasını
  zorunlu kıl** — çünkü o modda araç kısıtları uygulanmıyor, ve bunu bilmek gerekir.

### S5 — ORTA: Orkestratör rolü, Fable olmayan bir üst oturum için tanımsız

`ORCHESTRATION.md` orkestratörü net biçimde "Fable 5 in Claude Code" diye tanımlıyor ve
giriş noktası `fable-orchestrate.sh`. Ama gerçekte olan şu: kullanıcı normal bir Claude
Code oturumu açtı (Opus 5) ve "başlayalım" dedi. Protokolde bu durum için **hiçbir şey
yok**.

`PROTOCOL.md` "Record which role a session holds in the task card" diyor ama alanların
**değer sözlüğü yok**. Ben `orchestrator: opus-5-claude-code` diye bir string uydurdum.
Bir sonraki ajan başka bir şey uyduracak ve kayıtlar karşılaştırılamaz hale gelecek.

**Öneri:** `<model>-<harness>` gibi bir format zorunlu kıl ve örnekleri şablona koy.
Ayrıca "üst oturum Fable değilse ne olur" sorusunu yanıtla — bence cevap "olur, rolü
kartta bildirmek şartıyla", ama bunu protokolün söylemesi lazım, benim varsaymam değil.

### S6 — ORTA: Kapılar davranışı değil, metnin varlığını doğruluyor

`orchestration-check.sh`'ın güvenlik kontrollerinin çoğu düz `grep`:

```bash
grep -Fq 'HERMES_TOOLSETS="file"' "$review_script" || note_fail ...
grep -Fq 'set -o noclobber' "$review_script" || note_fail ...
grep -Eq 'Never commit, merge' "$fable_agent" || note_fail ...
```

Sorun: bu kontroller **string mevcut mu** diye bakıyor, o string'in etkili olup olmadığına
değil. `HERMES_TOOLSETS="file"` satırı dosyada dururken üç satır aşağıda ezilebilir ve kapı
yeşil kalır. Sonuncusu daha da kırılgan: bir ajan tanımındaki *düzyazı cümlesini* kapı
kriteri yapmak, cümleyi yeniden ifade eden herkesi kırar ve davranış hakkında hiçbir şey
kanıtlamaz.

**Öneri:** Davranışsal kontrole geçir. Örnek: `hermes-review.sh`'i `--dry-run`
destekleyecek şekilde genişlet, kapı da onu koşup **efektif** toolset/safe-root
değerlerini bassın. Düzyazı grep'lerini tamamen kaldır.

### S7 — ORTA: Kapsam dışına geçici yazma tanımsız bir gri alan

Uygulayıcı, "hata yayılımını kanıtla" maddesini şöyle karşıladı: `scripts/orchestration-check.sh`
içinde `failed=0` → `failed=1` yaptı, `npm test`'in 1 döndüğünü gördü, geri aldı,
checksum'la temizliği kanıtladı. Titiz bir iş — ama kartın izinli kapsamı
`package.json`, `AGENTS.md`, `README.md` idi. Yani **kapsam dışı bir dosyaya yazdı**,
sadece geçici olarak.

Protokolde "doğrulama amaçlı geçici yazma" diye bir kavram yok. Bu ya sessiz bir ihlal ya
da tanımlanmamış bir izin. Ayrıca kendi kendine referanslı: kapıyı, kapının kendisini
bozarak test ediyor.

Ben aynı şeyi kapsam dışına **hiç çıkmadan** kanıtladım:
- `PATH=/usr/bin:/bin npm test` → `node` yok → **127** (1. kapı patlar, kod yayılır)
- `docs/agent/plans/active/` altına bozuk bir kart bırak → **1** (4. kapı patlar); sil → **0**

İkincisi özellikle temiz, çünkü o dizin zaten kartın kendi alanı.

**Öneri:** Protokole bir cümle: *doğrulama, izinli kapsam dışındaki dosyaları geçici olarak
bile değiştirmemelidir; hata enjeksiyonu ortamdan (PATH, girdi verisi, geçici dosya)
yapılmalıdır.* Bu hem daha temiz hem daha dürüst bir kanıt.

### S8 — ORTA: Yaşam döngüsü durumları dekoratif

- `triage → ready → in_progress → review → accepted → completed` tanımlı, ama **geçişler
  denetlenmiyor**. Bu turda kart `ready`'den doğrudan `review`'a atladı; `in_progress` hiç
  görülmedi. Kapı memnun.
- `agent-progress-check` yalnızca alanların **var olduğuna** bakıyor
  (`agent-protocol-check.sh:81-87`), değerlerine değil. Dolayısıyla
  `implementer: unassigned` yazan bir kart `completed` olabilir.
- `base_ref` var mı diye bakılıyor, değeri hiç doğrulanmıyor — `unassigned` kalabilir.
- `created`/`updated` hiç doğrulanmıyor; şablondaki `YYYY-MM-DD` yer tutucusu bile geçer.

**Öneri:** Ya geçişleri denetle, ya kullanılmayan durumları at. Denetlenmeyen bir durum
makinesi, olmayan bir durum makinesinden daha kötü — güvence hissi veriyor, güvence
vermiyor. En azından: `accepted|completed` kartlarda rol alanları `unassigned` olamasın.

### S9 — DÜŞÜK ama tekrar eden: worktree konumu için konvansiyon yok

Önceki iki görev worktree'lerini `/private/tmp` altına açmış. macOS orayı temizler; sonra
`git worktree list` kırık kayıt gösterir. Bu turda ikisi de hâlâ duruyordu (bugün
temizledim). `PROTOCOL.md` "her yazıcıya benzersiz dal ve worktree ver" diyor ama **nereye**
demiyor.

**Öneri:** Konumu konvansiyona bağla — ben `<depo-üstü>/worktrees/<task-id>` kullandım,
iyi çalıştı. Ve kapanış prosedürüne "worktree kaldır + merge olmuş dalı sil" adımını yaz.

### S10 — DÜŞÜK: `AGENTS.md` hem kural kitabı hem komut indeksi

Bu turdaki kart `AGENTS.md`'i düzenlemek zorundaydı, çünkü komut listesi oradaydı. Ama aynı
dosyada "Required rules" ve "Protected project boundaries" da var. Bir belge görevinin
kurallara yanlışlıkla dokunabileceği bir yapı bu; kartın izinli kapsamını "sadece Project
commands bölümü" diye daraltmak zorunda kaldım — dosya değil, *bölüm* düzeyinde kapsam,
ki bunu hiçbir kapı denetleyemez.

**Öneri:** Komut indeksini ayrı bir dosyaya çıkar. Kurallar dosyası, rutin işlerin
dokunmadığı bir şey olmalı.

### S11 — DÜŞÜK ama netleştirilmeli: abonelik-OAuth gözden geçirme yetki gerektiriyor mu?

`AGENTS.md` kural 8: "explicit human authority for ... paid model calls". Hermes/
`openai-codex` token başına faturalanmıyor (abonelik OAuth) ve `ORCHESTRATION.md` bunu
tercih edilen yol olarak gösteriyor. Ben kullanıcının "tüm döngüyü koş" talimatının bunu
kapsadığını varsayarak ayrı onay almadan çağırdım. **Bu bir varsayımdı.**

**Öneri:** Tek cümleyle yaz: abonelik-OAuth üzerinden read-only review, görev kartı
kapsamındaysa ayrı onay gerektirmez / gerektirir. Şu an okuyan ajan kendi kararını veriyor.

### S12 — Bilgi: `npm test` artık belge durumuna bağımlı

Bu turda eklediğim `npm test`, protokol kapılarını da içeriyor. Yani `docs/agent/` altında
bozuk bir kart, uygulama kodu tertemizken `npm test`'i kırmızıya çevirir. Kısa devreyi
kanıtlarken bunu bilerek kullandım. Kasıtlı bir tasarım tercihi ama yeni bir katkıcıyı
şaşırtır.

**Karar senin:** tek `npm test` mi, yoksa `npm test` (kod) + `npm run gates` (protokol)
ayrımı mı? İkincisi CI'ya taşırken daha rahat olur.

### S13 — Bilgi: `agent-protocol-check.sh` korunan betik listesinde yok

`orchestration-check.sh:67-72` şu betiklerin varlığını/çalıştırılabilirliğini/sözdizimini
denetliyor: `fable-orchestrate.sh`, `hermes-review.sh`, `orchestration-check.sh`,
`hermes-profile-setup.sh`. `agent-protocol-check.sh` listede **yok** — yani kendisi
korumasız.

Ek olarak: `agent-protocol-check.sh` review dosyalarını yalnızca **dosya adı deseniyle**
(`<id>-*.md`) eşliyor; dosyanın içindeki `task:` alanının karta uyduğunu kontrol etmiyor.
Handoff için de sadece **varlık** kontrolü var, içerik değil — boş bir dosya geçer.

---

## 4. Test edilmemiş kalan alanlar — dürüstlük payı

Bunları koşmadım, dolayısıyla bir şey söyleyemem:

- `scripts/fable-orchestrate.sh` hiç çalıştırılmadı. Bütçe tavanı, kimlik reddi ve abonelik
  doğrulaması **denenmemiş** durumda.
- `opus-implementer` / `opus-reviewer` **gerçek tanımlarıyla** hiç koşulmadı (S4).
- `blocked` yolu denenmedi. Bu turda hiç blocked review olmadı.
- Eşzamanlı iki yazıcı denenmedi; izolasyon kuralları tek yazıcıyla sınandı.
- **En önemlisi:** pilot iş kasten düşük riskliydi, dolayısıyla protokolün *gerçek bir
  kusuru yakalama* yeteneği hiç sınanmadı. Bu tur sadece **tesisatı** doğruladı.

**Güçlü öneri:** Bir "kırmızı takım" kartı aç — içine bilinçli, sinsi bir kusur göm
(örneğin exit kodunu yutan bir `|| true`, ya da izinli kapsam dışına sızan tek satır) ve
gözden geçirenin yakalayıp yakalamadığını ölç. Protokolün asıl vaadi bu ve şu an
kanıtlanmamış durumda.

---

## 5. İşe yarayan kullanım pratiği

Bir sonraki ajanın körlemesine tekrar keşfetmemesi için, fiilen çalışan döngü:

1. **Oturumu depo kökünde aç** (`kitaprafi/`), üst klasörde değil. Yoksa S4.
2. Önce üç belgeyi oku, sonra `npm test` koş. Yeşil taban çizgisi olmadan başlama.
3. Kartı **önce** yaz. En değerli iki bölüm "Non-goals" ve "Allowed change scope" —
   uygulayıcıyı fiilen bunlar durduruyor. Kapsamı dosya adıyla yaz, mümkünse bölüm adıyla.
4. Kabul kriterlerini **gözlenebilir** yaz. "Hata yayılımı kanıtlansın" gibi bir madde,
   uygulayıcıyı gerçekten deney yapmaya zorluyor; "doğru çalışsın" hiçbir şey yapmıyor.
5. Worktree'yi `<depo-üstü>/worktrees/<task-id>` altına aç, `/private/tmp`'e asla.
6. Devrederken zarfa şunları koy: worktree yolu, dal, base ref, kart yolu, okunacak kurallar,
   sert sınırlar, koşulacak komutlar, ve "commit etme" talimatı. Transkript **koyma**.
7. Gözden geçirme zarfına **diff'i gömülü olarak** ver. Hermes'in dosya okuma araçları var
   ama diff'i elde edemez; gömülü diff olmadan review yüzeysel kalır.
8. Gözden geçirene açıkça söyle: *doğrulayamadığın şeyi doğrulanmış gibi yazma.* Bu cümleyi
   koyduğumda dürüst bir "reproduce edemedim" bölümü geri geldi. Koymazsan uydurabilir.
9. Verdict geldikten sonra **gözden geçirenin doğrulayamadığı her şeyi kendin koş.** Bu
   turda hepsi tuttu, ama tutmayabilirdi ve o zaman protokolün tek gerçek savunması buydu.
10. Merge'den önce `git diff --name-only` ile hassas dosya taraması yap (`.env`, `data/`,
    `uploads/`). Depo public.
11. Kapanışta: kartı `completed/`'a taşı, kapıları tekrar koş, worktree'yi kaldır, merge
    olmuş dalı sil.

---

## 6. Değişiklik yaparsan önceliğim

Sırayla, en yüksek getiri:

1. **S1** — `agent-protocol-check.sh`'a `reviewer != implementer` kontrolü, ve review
   artefaktını kimin yazdığının protokolde tanımlanması. Protokolün merkezî iddiası şu an
   hem uygulanmıyor hem de yapısal olarak izlenemiyor.
2. **S2** — Entegrasyon kapısı artefaktı. Çalışma zamanı güveninin tek gerçek dayanağı.
3. **S3** — Uygulayıcı kendi dalına commit etsin ki `reviewed_ref` sahici olsun.
4. **S4** — Çalışma dizini ön koşulu + kapının uyarması.
5. **S6** — Düzyazı/string grep'lerini davranışsal kontrole çevir.
6. **S7/S8** — Geçici kapsam dışı yazma kuralı ve durum makinesini ya denetle ya sadeleştir.

Gerisi (S5, S9–S13) belge ve konvansiyon işi; ucuz ve hızlı.

---

## 7. Tek cümlelik özet

Protokolün **bağlam disiplini ve kapsam kontrolü olgun ve fiilen çalışıyor**; asıl açık,
**kanıt zincirinin bütünlüğü**: gözden geçiren kendi kanıtını yazamıyor, kimliği hiçbir
yerde denetlenmiyor, çalışma zamanı iddiaları entegrasyona kadar tek bir tarafın beyanına
dayanıyor ve o entegrasyon adımının sahibi tanımlı değil.
