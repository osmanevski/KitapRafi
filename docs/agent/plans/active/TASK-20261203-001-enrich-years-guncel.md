---
id: TASK-20261203-001-enrich-years-guncel
status: review
risk: low
owner: human
orchestrator: root
implementer: root
reviewer: unassigned
branch: task/20261203-enrich-years-guncel
base_ref: 1b241c0
blocked_on: none
created: 2026-12-03
updated: 2026-12-03
---

# enrich-years.py'yi bugünkü katalog boru hattına uydur

## Goal

`katalog-pipeline/enrich-years.py` yılları build'de kaybolmayacak yere
(`yayin-yillari.json`) önersin/yazsın; varsayılanı kuru çalıştırma olsun.

## Non-goals

- `yayin-yillari.json`, `public/books.json`, `data/` verisini değiştirmek.
- `build.py`'nin bitirme tarihine düşme davranışını değiştirmek (insan kararı).
- Sunucu birimine (timer/service) zenginleştirme eklemek, dağıtım.

## Context entry points

- `katalog-pipeline/enrich-years.py`, `katalog-pipeline/build.py`,
  `katalog-pipeline/yayin-yillari.json`, `README.md` "Katalog verisi".

## Allowed change scope

- `katalog-pipeline/enrich-years.py`, `.gitignore`, `README.md`, bu kart ve handoff.

## Constraints and approval boundaries

- Gerçek veri dosyalarına yazma yok; `--write` yalnız kopyalarda denendi.
- Open Library'ye yalnız okuma sorgusu; ücretli çağrı yok.

## Dependencies

- İnsan: "İttihatçılık" yılı ve build.py yedek davranışı kararları.

## Acceptance criteria

- [x] Betik hedefleri haritada anahtarı olmayan başlıklardan seçer; "" değerlere dokunmaz.
- [x] Varsayılan çalıştırma hiçbir dosyaya yazmaz.
- [x] `--write` yalnız ekler, mevcut değerleri değiştirmez (kopyada doğrulandı).
- [x] `npm test` geçer.
- [ ] Bağımsız inceleme.

## Verification

```text
python3 katalog-pipeline/enrich-years.py            # kuru çalıştırma
npm test
```

## Progress and decisions

- Uygulandı; handoff: docs/agent/handoffs/TASK-20261203-001-enrich-years-guncel.md
