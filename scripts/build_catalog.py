"""150 temsili ürün ve sıralamadan bağımsız içerik etiketleri üretir.

Ürün adları örnektir; özellik, fiyat ve yorumlar doğrulanmış piyasa verisi
değildir. Üretim tamamen deterministiktir. SearchEngine burada kullanılmaz.
Çalıştırma: python scripts/build_catalog.py (mevcut CSV/JSON'u yeniden yazar).
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("id", "title", "brand", "description", "review", "category", "price", "rating")

# Kategori, başlık, marka, açıklama, temsili yorum, taban fiyat.
SEEDS = [
    ("Telefon", "Apple iPhone 15", "Apple", "Akıllı telefon; OLED ekran, USB-C, 128 GB depolama", "Kamera gündüz net; gece çekimi yeterli.", 45000),
    ("Telefon", "Samsung Galaxy S24", "Samsung", "Android akıllı telefon; AMOLED ekran, 256 GB, hızlı şarj", "Apple yerine tercih ettim; ekran canlı.", 38000),
    ("Telefon", "Xiaomi Redmi Note 13", "Xiaomi", "Android telefon; 128 GB, geniş ekran, hızlı şarj", "Pil uzun gidiyor; kamera ortalama.", 14000),
    ("Telefon", "Google Pixel 8", "Google", "Android telefon; OLED ekran, 128 GB, gece kamera modu", "Fotoğraf iyi; oyun sırasında ısınıyor.", 32000),
    ("Telefon", "Samsung Galaxy A55", "Samsung", "Android telefon; 256 GB, AMOLED ekran, suya dayanıklı kasa", "Kablosuz kulaklık ile bağlantı kolay; pil yeterli.", 20000),
    ("Bilgisayar", "Apple MacBook Air", "Apple", "Hafif dizüstü bilgisayar; 16 GB RAM, 512 GB SSD, sessiz tasarım", "Ofis için hızlı; oyun için almadım.", 49000),
    ("Bilgisayar", "Lenovo IdeaPad Slim", "Lenovo", "Dizüstü bilgisayar; 16 GB RAM, 512 GB SSD, ofis kullanımı", "Klavye rahat; toplantıda mikrofon yeterli.", 22000),
    ("Bilgisayar", "Asus TUF Oyun Bilgisayarı", "Asus", "Dizüstü bilgisayar; 32 GB RAM, 1 TB SSD, harici ekran kartı", "Oyun akıcı; fan sesi duyuluyor.", 46000),
    ("Bilgisayar", "HP Pavilion", "HP", "Dizüstü bilgisayar; 16 GB RAM, 512 GB SSD, IPS ekran", "Ofis ve ders için uygun; kasa hafif.", 26000),
    ("Bilgisayar", "Dell Inspiron", "Dell", "Dizüstü bilgisayar; 8 GB RAM, 256 GB SSD, HDMI bağlantısı", "Film izlemek iyi; yoğun işlerde bellek sınırlı.", 21000),
    ("Kulaklık", "Apple AirPods Pro", "Apple", "Kablosuz kulaklık; Bluetooth, aktif gürültü engelleme, şarj kutusu", "Metroda dış ses azalıyor; mikrofon açık.", 9500),
    ("Kulaklık", "Sony WH-1000XM5", "Sony", "Kablosuz kulaklık; Bluetooth, aktif gürültü engelleme, kulak üstü", "Uzun yol için rahat; bas dengeli.", 11000),
    ("Kulaklık", "JBL Tune Kablosuz Kulaklık", "JBL", "Bluetooth kulak üstü tasarım, katlanabilir gövde", "Müzik için bas güçlü; çantada az yer kaplıyor.", 2500),
    ("Kulaklık", "Samsung Galaxy Buds", "Samsung", "Kablosuz kulaklık; Bluetooth, aktif gürültü engelleme, dokunmatik kontrol", "Apple telefon ile de denedim; ses temiz.", 4200),
    ("Kulaklık", "HyperX Cloud Oyuncu Kulaklığı", "HyperX", "Kablolu kulaklık; USB, çıkarılabilir mikrofon, oyun için tasarım", "Oyun sırasında yön hissi iyi; kablo uzun.", 3200),
    ("Televizyon", "Samsung Crystal UHD", "Samsung", "4K akıllı televizyon; LED panel, HDMI, 55 inç ekran", "Film renkleri doğal; kumanda kolay.", 26000),
    ("Televizyon", "LG OLED C3", "LG", "4K akıllı televizyon; OLED panel, HDMI, 55 inç ekran", "Siyahlar derin; oyun gecikmesi düşük.", 48000),
    ("Televizyon", "Sony Bravia", "Sony", "4K akıllı televizyon; LED panel, HDMI, 50 inç ekran", "Film için aldım; dahili ses yeterli.", 34000),
    ("Televizyon", "TCL QLED C645", "TCL", "4K akıllı televizyon; QLED panel, HDMI, 55 inç ekran", "Geniş ekran iyi; menüler bazen yavaş.", 24000),
    ("Televizyon", "Philips Ambilight", "Philips", "4K akıllı televizyon; LED panel, HDMI, 50 inç ekran", "Duvar aydınlatması hoş; kurulum kolay.", 29000),
    ("Tablet", "Apple iPad Air", "Apple", "Tablet; 128 GB, IPS ekran, Wi-Fi, kalem desteği", "Ders notu için rahat; klavye ayrıca gerekiyor.", 26000),
    ("Tablet", "Samsung Galaxy Tab S9", "Samsung", "Android tablet; 256 GB, AMOLED ekran, kalem desteği", "Çizim yapmak keyifli; pil uzun gidiyor.", 24000),
    ("Tablet", "Lenovo Tab M11", "Lenovo", "Android tablet; 128 GB, IPS ekran, kalem desteği", "Ders ve film için yeterli; oyun sınırlı.", 8000),
    ("Tablet", "Xiaomi Pad 6", "Xiaomi", "Android tablet; 256 GB, IPS ekran, kalem desteği", "Ekran akıcı; kablosuz kulaklık kolay bağlanıyor.", 12000),
    ("Tablet", "Huawei MatePad", "Huawei", "Tablet; 128 GB, IPS ekran, Wi-Fi, kalem desteği", "Ofis belgeleri okunaklı; uygulama seçimi sınırlı.", 11000),
    ("Aksesuar", "Anker Nano Şarj Adaptörü", "Anker", "USB-C hızlı şarj adaptörü; 30 W, kompakt gövde", "Apple telefon için kullandım; hafif ve küçük.", 900),
    ("Aksesuar", "Logitech Kablosuz Fare", "Logitech", "Bluetooth fare; sessiz tuş, ofis kullanımı, USB alıcı", "Bilgisayar ile eşleşme hızlı; elimi yormuyor.", 1200),
    ("Aksesuar", "Belkin USB-C Kablo", "Belkin", "USB-C hızlı şarj ve veri kablosu; 1 metre, örgülü yüzey", "Tablet ve telefon için uygun; bağlantı sağlam.", 500),
    ("Aksesuar", "Samsung Taşınabilir SSD", "Samsung", "1 TB harici SSD; USB-C, bilgisayar için taşınabilir depolama", "Dosya kopyalama hızlı; kasa küçük.", 3500),
    ("Aksesuar", "Baseus Telefon Standı", "Baseus", "Masaüstü telefon standı; ayarlanabilir açı, katlanabilir gövde", "Kablosuz şarj özelliği yok; görüntülü görüşme rahat.", 400),
]
COLORS = ["Siyah", "Gümüş", "Mavi", "Beyaz", "Yeşil"]
EXTRAS = [
    "Standart paket, ev kullanımı için seçenek.",
    "Taşıma kılıfı dahil seyahat paketi.",
    "Masa düzeni için destek aparatı içeren paket.",
    "Yedek bağlantı parçası içeren paket.",
    "Koruyucu kaplama ile sunulan paket.",
]
COMMENTS = [
    "Paket sağlam geldi.", "Seyahatte taşımak kolay.", "Masa üzerinde düzenli duruyor.",
    "Kurulum açıklaması kısa; alışmak zaman aldı.", "Yüzey kolay temizleniyor.",
]


def build_products() -> list[dict]:
    products = []
    for seed_index, (category, title, brand, description, review, price) in enumerate(SEEDS):
        for variant in range(5):
            products.append({
                "id": len(products) + 1,
                "title": f"{title} — {COLORS[variant]} Paket {variant + 1}",
                "brand": brand,
                "description": f"{description}. {EXTRAS[variant]}",
                "review": f"{review} {COMMENTS[(variant + seed_index) % 5]}",
                "category": category,
                "price": round(price * (1 + variant * 0.035), 2),
                "rating": round(3.5 + ((seed_index * 3 + variant * 2) % 15) / 10, 1),
            })
    return products


def label_queries(products: list[dict]) -> tuple[list[dict], list[dict]]:
    # Ölçütler ürün kimliği, motor skoru veya ağırlık modeline dayanmaz.
    # Açıklama özellikleri ve kategori/marka bilgisi, amaçlanan ürün niyetidir.
    specifications = [
        ("apple", "Apple markalı bütün ürünler; yorumdaki rakip marka ifadeleri hariç.", lambda p: p["brand"] == "Apple"),
        ("samsung", "Samsung markalı bütün ürünler.", lambda p: p["brand"] == "Samsung"),
        ("sony", "Sony markalı bütün ürünler.", lambda p: p["brand"] == "Sony"),
        ("telefon", "Telefon kategorisindeki ürünler; telefon aksesuarları hariç.", lambda p: p["category"] == "Telefon"),
        ("bilgisayar", "Bilgisayar kategorisindeki ürünler; çevre birimleri hariç.", lambda p: p["category"] == "Bilgisayar"),
        ("kablosuz kulaklık", "Kulaklık kategorisindeki Bluetooth ürünler; kablolu olanlar hariç.", lambda p: p["category"] == "Kulaklık" and "Bluetooth" in p["description"]),
        ("oyun bilgisayarı", "Harici ekran kartı belirtilen bilgisayarlar.", lambda p: p["category"] == "Bilgisayar" and "harici ekran kartı" in p["description"]),
        ("gürültü engelleme", "Açıklamasında aktif gürültü engelleme bulunan kulaklıklar.", lambda p: "aktif gürültü engelleme" in p["description"]),
        ("4k televizyon", "4K özellikli televizyonlar.", lambda p: p["category"] == "Televizyon" and "4K" in p["description"]),
        ("oled televizyon", "OLED paneli olan televizyonlar; AMOLED telefonlar hariç.", lambda p: p["category"] == "Televizyon" and "OLED panel" in p["description"]),
        ("android tablet", "Açıklamasında Android bulunan tabletler.", lambda p: p["category"] == "Tablet" and "Android" in p["description"]),
        ("kalem tablet", "Kalem desteği belirtilen tabletler.", lambda p: p["category"] == "Tablet" and "kalem desteği" in p["description"]),
        ("hızlı şarj", "Hızlı şarj özelliği açıklamada belirtilen ürünler.", lambda p: "hızlı şarj" in p["description"]),
        ("ssd", "Dahili veya harici SSD depolaması belirtilen ürünler.", lambda p: "SSD" in p["description"]),
        ("ofis", "Ofis amacı açıklamasında veya olumlu yorumda belirtilen ürünler.", lambda p: "ofis" in (p["description"] + " " + p["review"]).lower()),
        ("hafif", "Hafiflik açıklamada veya olumlu yorumda açıkça belirtilen ürünler.", lambda p: "hafif" in (p["description"] + " " + p["review"]).lower()),
        ("pil uzun", "Yorumda pil uzun gidiyor ifadesi bulunan ürünler.", lambda p: "pil uzun" in p["review"].lower()),
        ("kablosuz fare", "Bluetooth fare ürünleri.", lambda p: p["category"] == "Aksesuar" and "Bluetooth fare" in p["description"]),
        ("kamera telefon", "Açıklama veya yorumda kamera niteliği belirtilen telefonlar.", lambda p: p["category"] == "Telefon" and "kamera" in (p["description"] + " " + p["review"]).lower()),
        ("buzdolabı", "Katalogda buzdolabı yok; alaka listesi boş.", lambda p: False),
    ]
    queries, notes = [], []
    for query_id, (query, criterion, predicate) in enumerate(specifications, start=1):
        relevant = [p["id"] for p in products if predicate(p)]
        queries.append({"query_id": query_id, "query": query, "relevant_ids": relevant})
        notes.append({"query_id": query_id, "query": query, "criterion": criterion, "relevant_count": len(relevant)})
    return queries, notes


def main() -> None:
    products = build_products()
    queries, notes = label_queries(products)
    (ROOT / "data").mkdir(exist_ok=True)
    with (ROOT / "data/products.csv").open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(products)
    for name, content in (("queries.json", queries), ("query_criteria.json", notes)):
        (ROOT / "data" / name).write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(products)} temsili ürün, {len(queries)} içerik kuralıyla etiketli sorgu oluşturuldu.")


if __name__ == "__main__":
    main()
