# Çok Alanlı E-Ticaret Ürün Arama Motoru — Arayüz ve Analitik Raporu

**Ekip lideri:** Oğuz Kaan Sakkaf — 2309111122

**Ekip üyesi:** Halid Hocaoğlu — 2309111175

**Ders:** Akıllı Bilgi Erişim Sistemleri ve Metin Analitiği

**GitHub:** https://github.com/halidhocaoglu/ecommerce-zone-search-engine_HARUN_BOLAT_DERS

**Son teslim:** 30 Aralık 2026

Güncelleme: 29 Aralık 2026.

## Web arayüzü mimarisi

Uygulama [app.py](../app.py) üzerinden yerel Streamlit sunucusunda çalışır. İki sekme vardır:

- **Ürün Arama:** sorgu, kategori, minimum/maksimum TL fiyatı, minimum puan, sonuç limiti, A/B/C modeli ve özel ağırlık girişleri.
- **Deneysel Analiz:** kaydedilmiş karşılaştırma CSV'si, üç modelin metrik tablosu ve beş ortak Matplotlib grafiği.

| Modül | Sorumluluk |
| --- | --- |
| `app.py` | Girdi toplama, Türkçe doğrulama mesajları, motor çağrısı, ürün ve analiz gösterimi |
| `experiments/evaluation.py` | Tek kaynaktan kullanılan alan sırası, A/B/C ağırlıkları ve metrikler |
| `experiments/comparison.py` | 20 sorgu doğrulaması, üç modelin değerlendirilmesi ve CSV aktarımı |
| `experiments/visualization.py` | Sonuç CSV'sinin doğrulanması, ekran figürleri ve aynı figürlerin PNG çıktısı |

Dosya yolları kaynak dosyalarının konumundan `pathlib.Path` ile türetilir.
Motor örneği ve kategori listesi dosya yolu/değişme zamanı anahtarıyla önbelleklenir.
Matplotlib figürleri genel `pyplot` figür listesine kaydedilmez; eşzamanlı çizim işlemleri ortak kilitle korunur.
Veritabanı, Docker, harici API, ücretli servis veya AI modeli eklenmemiştir.

Arayüz ters fiyat aralığına, negatif/sonlu olmayan ağırlıklara ve toplamı 1 olmayan ağırlıklara Türkçe hata verir.
Ağırlık toplamında kayan nokta farkları için `1e-6` mutlak tolerans kullanılır.
Özel ağırlık kapatıldığında gösterilen ve motora gönderilen değerler hazır modele döner.
Eksik ürün/motor bağımlılığı arama düğmesini devre dışı bırakır; eksik analiz CSV'si analiz sekmesinde açıklanır.
Uygulama otomatik olarak test ürünlerine veya fixture sonuçlarına geçmez.

## Arama motoru entegrasyonu

Arayüzün kullandığı sözleşme şöyledir:

```python
from src.search_engine import SearchEngine

engine = SearchEngine(str(products_path))
results = engine.search(
    query=query,
    weights=weights,
    category=category,
    min_price=min_price,
    max_price=max_price,
    min_rating=min_rating,
    top_k=top_k,
)
```

`products_path`, proje kökündeki `data/products.csv` dosyasına çözülür.
Beklenen CSV sütunları `id,title,brand,description,review,category,price,rating` biçimindedir.
Sözleşmeye göre ID benzersiz tamsayı, fiyat TL cinsinden sayı ve puan 0–5 aralığındadır.
Kategoriler UTF-8 CSV'den okunur; UTF-8 BOM da desteklenir.
Seçilmemiş kategori, fiyat ve puan filtreleri `None` olarak motora aktarılır.

Motorun `list[dict]` döndürmesi; ürün alanlarına `score` ve `matched_zones` eklemesi beklenir.
Sıralama sözleşmesi azalan skor, eşit skorda artan ID'dir.
Arayüz sonuçları yeniden sıralamadan gösterir. Weighted Zone Score ve eşleşen bölgeler doğrudan motor yanıtından alınır.
Boş sorgu motora aktarılabilir; boş sonuç listesinde sonuç sayısı 0 ve anlaşılır bir mesaj gösterilir.

Gerçek motor `src/search_engine.py`, ürün kataloğu ve entegrasyon testleri
repoda bulunur. `tests/test_integration.py` gerçek SearchEngine ile arama,
kategori/fiyat/puan filtreleme, sonuç limiti, A/B/C sıralama değişimi, boş ve
sonuçsuz sorgular ile analiz ekranını denetler. Güncel sonuçlar
[validation_summary.json](validation_summary.json) içindedir.

## Deney metodolojisi

Deney girdisi `data/queries.json` içinde tam 20 kayıt olmalıdır. Her kayıt `query_id`, `query` ve `relevant_ids` içerir.
Sorgu ID'leri benzersiz tamsayı; sorgu boş olmayan metin; alakalı ürünler tekrarsız tamsayı ID listesidir.
Sonuçsuz sorgular için boş `relevant_ids` kullanılır.

150 ürünlük sentetik katalog ve 20 sorgunun etiketleri repoda hazırdır.
Alaka etiketleri `data/query_criteria.json` içindeki ürün içeriği kurallarından
üretilmiştir; sıralama sonuçlarından türetilmez. Bağımsız insan değerlendirmesi
yapılmamıştır. 19 sorguda alaka kaydı, `buzdolabı` sorgusunda boş liste vardır.

Hazır deney kodu şu adımları uygular:

1. Sorgu biçimini ve 20 kayıt koşulunu doğrular; komut satırı akışında etiket ID'lerinin CSV'de bulunduğunu denetler.
2. Aynı motor örneğiyle A, B ve C modellerinin her birinde aynı 20 sorguyu çalıştırır: toplam 60 `search()` çağrısı.
3. `category`, `min_price`, `max_price`, `min_rating` için `None`; `top_k` için 10 kullanır.
4. Her sorguda Precision@5/10, Recall@5/10, F1@5 ve tahmini CTR@10 hesaplar.
5. Boş alakalılık listeli sorgular dahil bütün sorguları eşit ağırlıkla ortalamaya katar.
6. Üç satırlı Pandas DataFrame döndürür ve UTF-8 CSV'ye satır indeksi eklemeden kaydeder.

F1 önce her sorguda hesaplanır, ardından ortalanır; ortalama Precision ve Recall üzerinden tek F1 hesaplanmaz.
`perf_counter()` ölçümü yalnızca `search()` çağrısının etrafındadır ve milisaniyeye çevrilir.
Motor kurulumu, metrik hesaplama ve dosya yazma süreleri ölçüme dahil değildir.
Her model/sorgu çifti bir kez çalıştırılır. Ortam ve motor önbelleği süreyi etkileyebilir; zaman ölçümleri sabit sonuç değildir.

## Ağırlık modelleri

Ortak tanımlar [experiments/evaluation.py](../experiments/evaluation.py) içindedir.
Alan sırası `title`, `brand`, `description`, `review` olarak sabittir.

| Model | Ad | Başlık | Marka | Açıklama | Yorum |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Standart | 0,40 | 0,30 | 0,20 | 0,10 |
| B | Eşit | 0,25 | 0,25 | 0,25 | 0,25 |
| C | Başlık odaklı | 0,60 | 0,20 | 0,15 | 0,05 |

Her modelin ağırlık toplamı 1'dir. Ortak sözlükler salt okunurdur.
Arayüz ve deney kodu motora düzenlenebilir bir kopya gönderir; özel girişler ortak tanımları değiştirmez.
Özel ağırlıklar Ürün Arama sekmesine aittir; standart deney sabit A/B/C modellerini karşılaştırır.

## Precision/Recall/F1 formülleri

`G` bütün farklı alakalı ürünlerin kümesi, `R_K` ilk K sonuç ve `H_K`, ilk K içindeki farklı alakalı ürün sayısı olsun.

```text
H_K = |küme(R_K) ∩ G|
Precision@K = H_K / K
Recall@K = H_K / |G|            (|G| > 0)
Recall@K = 0                   (|G| = 0)

P = Precision@5, R = Recall@5
F1@5 = 2 × P × R / (P + R)     (P + R > 0)
F1@5 = 0                      (P + R = 0)

Ortalama metrik = 20 sorgudaki metrik değerlerinin toplamı / 20
```

K'dan az sonuçta Precision paydası yine K'dır; eksik sıralar katkı yapmaz.
Recall paydası, sonuçlarda bulunmayan alakalı ürünleri de içerir.
Boş sonuç veya boş alakalılık güvenli biçimde sıfır sonuç verir.
Tekrarlı ürün kimliği yalnızca ilk görünümünde katkı yapar; diğer ürünlerin sıraları kaydırılmaz.
Pozitif olmayan K için `ValueError`; tamsayı olmayan K ve `bool` için `TypeError` verilir.
F1 girdileri sonlu, 0–1 aralığındaki Precision/Recall değerleri olmalıdır.

## Tahmini CTR ve sınırlamaları

**Bu değer tek tıklama varsayımına dayalı bir simülasyon tahminidir; gerçek kullanıcı tıklama verisi içermez.**
Bir oturumda en fazla bir sıraya tıklama veya hiç tıklamama kabul edilir.
Sıra olasılıkları birbirini dışlayan, koşulsuz olaylardır.

| Sıra | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Olasılık | 0,30 | 0,18 | 0,12 | 0,08 | 0,06 | 0,04 | 0,03 | 0,02 | 0,015 | 0,01 |

`Tahmini CTR@K = ilk min(K, 10) içindeki farklı alakalı ürünlerin sıra olasılıkları toplamı`.
Bir ürün tekrar görünürse yalnızca ilk sırası katkı verir.
On sıra için toplam olasılık 0,855; tıklamama olasılığı 0,145'tir.
Eksik sonuç sıralarının olasılığı da tıklamamaya eklenir. K>10 için olasılık tahmin edilmez; ilk 10 sıra kullanılır.

Fonksiyon rastgele kullanıcı oturumu üretmez; bu simülasyon modelinin beklenen alakalı ürüne tıklanma olasılığını hesaplar.
Olasılıklar yeniden normalize edilmez ve bağımsız tıklama olasılıkları gibi çarpılmaz.
Konum etkisi, ikili alaka ve sabit olasılıklar dışında kullanıcı tercihi, çoklu tıklama, görsel sunum veya gerçek davranış modellenmez.
Bu sayı gözlenmiş tıklama/gösterim oranı veya ticari başarı ölçümü olarak sunulamaz.

## Deney sonuçları, grafikler ve yorum

Gerçek motorun üç modelle 20 sorgudaki ölçümleri
[comparison_results.csv](comparison_results.csv) dosyasındadır. Kalite metrikleri,
beş grafiğin gömülü gösterimi ve sınırlamalar [final raporunda](final_report.md)
birlikte sunulur. Precision@5 üç modelde 0,850'dir; B'nin Recall@10 ve F1@5
değerleri bu küçük katalogda biraz yüksektir. A/B tahmini CTR@10 değeri 0,721;
C değeri 0,71525'tir. Bu farklar genel model üstünlüğü veya gerçek kullanıcı
tıklama davranışı olarak yorumlanamaz. Tek ölçümlük sorgu süreleri istatistiksel
hız karşılaştırması sağlamaz.

## Testler ve yeniden üretim

Mevcut depoda 108 değerlendirme ve 10 gerçek entegrasyon vakası bulunur;
85 çekirdek vaka ile birleşik paket 203 testtir. Önceki raporda geçen ancak
repoda bulunmayan `tests/test_app.py` ve `tests/test_visualization.py` dosyaları
teslim kapsamına veya güncel test sayısına dahil edilmez. Geçmiş 155 test iddiası
güncel kabul testi olarak sunulmaz.

Temiz kurulum, pytest, deney ve grafik komutları [README](../README.md) içindedir.
Güncel ortam ve çalıştırma kanıtları [validation_summary.json](validation_summary.json)
içindedir. Harici servis, API anahtarı veya ortam değişkeni gerekmez.

## Korunan görev dağılımı

İkinci geliştirici: Streamlit arayüzü, değerlendirme metrikleri, A/B/C model
karşılaştırması, görselleştirme, mevcut değerlendirme testleri ve analitik rapor.
Birinci geliştirici: katalog, ön işleme, ters indeks, skorlama, filtreler,
SearchEngine, çekirdek testleri/raporu, ortak kurulum ve son entegrasyon.
Ekip bilgileri verilmiştir; doğrulanmamış kişi–katkı eşleştirmesi yapılmamıştır.
