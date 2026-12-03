#!/usr/bin/env python3
"""Katalogdaki, yayin-yillari.json'da hiç anahtarı olmayan kitapların yayın yılını
Open Library'de arar ve öneri olarak listeler.

Neden yayin-yillari.json: build.py her çalışmada books.json'u Notion aynasından
baştan üretir ve 'year' alanını bu dosyadan alır. books.json'a yazılan yıl bir
sonraki build'de kaybolur; kalıcı yer burasıdır.

- Anahtarı olup değeri "" olan başlık bilinçli boş bırakılmıştır (ör. derleme cilt);
  ona dokunulmaz.
- build.py, haritada olmayan başlıkta yılı bitirme tarihine düşürür; bu yüzden
  books.json'daki 'year' dolu görünse de güvenilmez. Hedef seçimi haritaya göre yapılır.
- Varsayılan kuru çalıştırmadır: hiçbir dosyaya yazmaz. Yazmak için --write.
  --write yalnızca bulunan yılları haritaya ekler (mevcut değerleri değiştirmez)
  ve önbelleği kaydeder. Sonra build.py'yi yeniden çalıştırmak gerekir.

Kullanım:
  python3 katalog-pipeline/enrich-years.py                 # öneri listesi
  python3 katalog-pipeline/enrich-years.py --write         # haritaya ekle
  --books <books.json> --years <yayin-yillari.json> --cache <önbellek> ile yollar değişir.
"""
import argparse, json, pathlib, re, time, urllib.parse, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
UA = {"User-Agent": "kitaprafi-katalog/1.0"}


def norm(s: str) -> str:
    return re.sub(r"[^\w]", "", s.lower())


def search(q: str, fields: str):
    url = f"https://openlibrary.org/search.json?q={urllib.parse.quote(q)}&limit=20&fields={fields}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
        return json.load(r).get("docs", [])


def lookup(title: str, author: str, cache: dict):
    key = f"{title}|{author}"
    if key in cache:
        return cache[key]
    try:
        docs = search(f"{title} {author}".strip(), "title,author_name,first_publish_year")
        t = norm(title)
        # soyadla eşleştir ("J. R. R. Tolkien" → "tolkien")
        parts = (author or "").split()
        a_last = norm(parts[-1]) if parts else ""
        years = []
        for d in docs:
            fy = d.get("first_publish_year")
            if not fy or not d.get("title"):
                continue
            dt = norm(d["title"])
            if t and not (t in dt or dt in t):
                continue
            if a_last:
                names = " ".join(d.get("author_name", [])).lower()
                # transliterasyon toleransı: Dostoyevski/Dostoevsky → ilk 5 harf
                if names and a_last[:5] not in re.sub(r"[^a-zçğıöşü ]", "", names):
                    continue
            years.append(fy)
        year = min(years) if years else None
        if not year:
            # yedek: alt başlığı at ("X - Alt Başlık" / "X: Alt" → X), yazar filtresi yok
            base = title.split(" - ")[0].split(":")[0].strip()
            time.sleep(0.4)
            tb = norm(base)
            ys = [d["first_publish_year"] for d in search(base, "title,first_publish_year")
                  if d.get("first_publish_year") and d.get("title")
                  and (tb in norm(d["title"]) or norm(d["title"]) in tb)]
            year = min(ys) if ys else None
        cache[key] = year
        return year
    except Exception as e:
        print(f"  ! {title}: {e}")
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--books", type=pathlib.Path, default=HERE.parent / "public" / "books.json",
                    help="build.py çıktısı (başlık/yazar listesi için)")
    ap.add_argument("--years", type=pathlib.Path, default=HERE / "yayin-yillari.json")
    ap.add_argument("--cache", type=pathlib.Path, default=HERE / ".ol-year-cache.json")
    ap.add_argument("--write", action="store_true", help="bulunan yılları haritaya yaz")
    args = ap.parse_args()

    books = json.loads(args.books.read_text(encoding="utf-8"))["books"]
    years = json.loads(args.years.read_text(encoding="utf-8")) if args.years.exists() else {}
    cache = json.loads(args.cache.read_text(encoding="utf-8")) if args.cache.exists() else {}

    targets = [b for b in books if b["title"] not in years]
    print(f"{len(books)} kitap, {len(targets)} tanesinin yayin-yillari.json'da kaydı yok.")
    found = {}
    for b in targets:
        y = lookup(b["title"], b.get("author", ""), cache)
        time.sleep(0.4)  # rate-limit nazikliği
        if y:
            found[b["title"]] = str(y)
            print(f"  ✓ {b['title']} → {y}")
        else:
            print(f"  ? bulunamadı: {b['title']} (elle ekle; bilinçli boşsa \"\" yaz)")

    if not args.write:
        print(f"KURU ÇALIŞTIRMA: {len(found)} öneri; hiçbir dosyaya yazılmadı (--write ile yaz).")
        return
    if found:
        years.update(found)
        # Dosyanın mevcut biçimi: girinti 0, ASCII dışı karakterler olduğu gibi.
        args.years.write_text(json.dumps(years, ensure_ascii=False, indent=0), encoding="utf-8")
    args.cache.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    print(f"{len(found)} yayın yılı {args.years} dosyasına eklendi; şimdi build.py'yi çalıştır.")


if __name__ == "__main__":
    main()
