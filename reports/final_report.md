# Çok Alanlı E-Ticaret Ürün Arama Motoru — Final Teknik Raporu

**Ekip lideri:** Oğuz Kaan Sakkaf — 2309111122

**Ekip üyesi:** Halid Hocaoğlu — 2309111175

**Ders:** Akıllı Bilgi Erişim Sistemleri ve Metin Analitiği

**GitHub:** https://github.com/halidhocaoglu/ecommerce-zone-search-engine_HARUN_BOLAT_DERS

**Son teslim:** 30 Aralık 2026

Rapor güncellemesi: 29 Aralık 2026 (Europe/Istanbul).

## 1. Proje amacı ve teorik altyapı

Amaç, e-ticaret ürününün başlık, marka, açıklama ve yorum alanlarını ayrı
indeksleyerek açıklanabilir bir sıralama ve kategori/fiyat/puan filtreleme
sunmaktır. Bölgesel ters indeks (zone indexing), terimi içeren ürün kimliklerini
alan bazında tutar. Weighted Zone Score bu alanların önemini ağırlıklı toplamla
modeller. Parametrik arama yapısal koşulları zorunlu tutar. Terim sıklığı, TF-IDF,
öğrenilmiş sıralama veya anlamsal model kullanılmaz.

## 2. Algoritma mimarisi ve ters indeks

```text
products.csv → şema/tip doğrulama → ortak Unicode tokenizasyonu
             → title/brand/description/review ters indeksleri
sorgu → aynı tokenizasyon → postings birleşimi (OR) → parametrik filtreler
      → ağırlıklı skor → (-score, id) sıralama → top_k → Streamlit / deneyler
```

`SearchEngine` kataloğu ve indeksi bir kez yükler. `ZoneIndex.postings[zone][term]`
bir `set[int]` ürün kimliği kümesidir. Her ürün/bölgenin benzersiz terimleri
indekslenir; sorguda yalnız ilgili postings listeleri dolaşılır. Sorgu sonuçları
iç katalogdan bağımsız yeni sözlüklerdir. Türkçe I→ı, İ→i dönüşümü, NFKC
normalizasyonu ve Unicode harf/sayı tokenizasyonu iki tarafta ortaktır.

| Bölge | Benzersiz terim | Postings |
| --- | ---: | ---: |
| title | 86 | 910 |
| brand | 19 | 150 |
| description | 111 | 2.144 |
| review | 128 | 1.475 |
| Toplam | 344 bölge-terim çifti | 4.679 |

344, bölgeler arasında ayrı sayılan terimlerin toplamıdır; global benzersiz
terim sayısı değildir.

## 3. Ağırlıklı skorlama formülü ve üç model

Q benzersiz sorgu terimleri; T(d,z), d ürününün z bölgesindeki terimler olsun.

```text
match(d,z,Q) = |Q ∩ T(d,z)| / |Q|
S(d,Q) = Σ_z w_z × match(d,z,Q),    w_z ≥ 0, Σ_z w_z = 1
```

Tek terimde `match` 0/1'dir. Tekrar eden sorgu terimleri skoru artırmaz.
Boş sorguda skor 0, eşleşen bölgeler boş listedir; filtreli katalog taranır.
Ağırlık toplamı `1e-6` mutlak toleransla doğrulanır, sonuç [0,1]'e sıkıştırılıp
12 ondalığa yuvarlanır. Eşit skorda küçük ürün ID'si önce gelir.

| Model | Başlık | Marka | Açıklama | Yorum |
| --- | ---: | ---: | ---: | ---: |
| A — Standart | 0,40 | 0,30 | 0,20 | 0,10 |
| B — Eşit | 0,25 | 0,25 | 0,25 | 0,25 |
| C — Başlık odaklı | 0,60 | 0,20 | 0,15 | 0,05 |

Örnek: ID 1 Apple iPhone 15 ürününde `apple` başlık ve markada bulunur.
A modeli skoru `0,40 + 0,30 = 0,70` olur. Yalnız yorumda geçen Apple ise
0,10 katkı yapar; yorumun olumsuz veya rakip marka bağlamı çözümlenmez.

## 4. Zaman ve alan karmaşıklığı

N ürün sayısı, L toplam metin uzunluğu, V bölge-terim sayısı, P postings sayısı,
q benzersiz sorgu terimi sayısı, H sorguya ait postings uzunlukları toplamı,
C aday sayısı, F filtreyi geçen aday sayısı ve K sonuç limiti olsun.
Dictionary/set erişimlerinin beklenen sabit zamanlı olduğu varsayılır.

| İşlem | Karmaşıklık |
| --- | --- |
| Katalog/indeks kurulumu | Beklenen O(L); dört bölge sabit |
| Kalıcı bellek | Ürünlerle O(L+N+V+P), yalnız indeks O(V+P) |
| Sorgu tokenizasyonu | O(sorgu metin uzunluğu) |
| Postings ve filtreleme | O(4q+H+C) |
| Skor, sıralama ve kesme | O(4F + F log F + min(K,F)) |
| Ek sorgu belleği | O(q+C+F) |
| Boş sorgu | O(N + F log F) |

Tüm uygun sonuçlar sıralanır; heap tabanlı O(F log K) uygulanmamıştır.
Genel bir terim bütün katalogda bulunursa C=N olabilir.

## 5. Parametrik filtreleme

Kategori tam ve büyük/küçük harfe duyarlı metin eşitliğidir. Minimum/maksimum
fiyat ve minimum puan dahil sınırlardır; `None` filtreyi kapatır. Koşullar AND
ile birleştirilir ve sıralama/top_k öncesinde uygulanır. Negatif veya sonlu
olmayan fiyat, 0–5 dışı puan ve ters fiyat aralığı reddedilir. Boş sorgu aynı
filtreleri bütün katalogda uygular.

## 6. Veri seti özellikleri

`data/products.csv`: 150 ürün, 19 marka; Telefon, Bilgisayar, Kulaklık,
Televizyon, Tablet ve Aksesuar kategorilerinde 25'er kayıt. 30 temel ürünün
beş renk/paket çeşidi vardır. Fiyatlar 400–55.860 TL, puanlar 3,5–4,9'dur.
Sütunlar `id,title,brand,description,review,category,price,rating` biçimindedir.
ID tamsayı/benzersiz, fiyat ve puan sonlu sayıdır; CSV UTF-8/BOM destekler.

**Katalog sentetiktir. Fiyatlar, özellikler ve yorumlar gerçek satış veya müşteri
verisi değildir.** Üç veri dosyası repoda hazırdır; harici indirme gerekmez.
`scripts/build_catalog.py` veri ve etiketleri deterministik olarak üretir.
`queries.json` 20 sorgu içerir; 19'unda alakalı ürünler, `buzdolabı` sorgusunda
boş alaka listesi vardır. `query_criteria.json` içerik ölçütlerini açıklar.
Etiketler asistan tarafından yazılan ürün içeriği kurallarından üretilmiştir;
motor sıralamasından türetilmez. Bağımsız insan değerlendirmesi yapılmamıştır.

## 7. Deney metodolojisi ve metrikler

A/B/C aynı motor ve aynı 20 sorguyla değerlendirilir: 60 arama, `top_k=10`,
tüm parametrik filtreler `None`. Sonuçsuz sorgu dahil bütün sorgular makro
ortalamaya katılır. Her sorgunun F1'i önce hesaplanır, sonra ortalanır.
`perf_counter()` yalnız arama çağrısını ölçer; indeks kurma, metrik hesaplama
ve dosya yazma dahil değildir. Her model/sorgu çifti tek kez ölçülür.

G alakalı ürün kümesi, H_K ilk K'daki farklı alakalı ürün sayısı olsun:

```text
Precision@K = H_K / K
Recall@K = H_K / |G|               (G boşsa 0)
F1@5 = 2 × Precision@5 × Recall@5 / (Precision@5 + Recall@5)
F1@5 = 0                          (iki metrik de 0 ise)
Makro ortalama = sorgu metriklerinin toplamı / 20
Tahmini CTR@10 = Σ_(alakalı ürünün ilk sırası i ≤ 10) p_i
```

K'dan az sonuçta Precision paydası yine K'dır. Tekrarlı ürün yalnız ilk
görünümünde katkı verir. CTR sıra olasılıkları
`[0.30, 0.18, 0.12, 0.08, 0.06, 0.04, 0.03, 0.02, 0.015, 0.01]` olup toplam
0,855'tir; tıklamama olasılığı 0,145'tir. Eksik sıraların olasılığı tıklamamaya
eklenir. Tek tıklama varsayımı kullanılır; rastgele örnekleme yapılmaz.
**Tahmini CTR gerçek kullanıcı tıklama verisi değildir.**

## 8. Üç modelin sonuçları

Aşağıdaki değerler repodaki [gerçek deney CSV'sinden](comparison_results.csv)
alınmıştır. Temiz ortam yeniden üretimi kalite sütunlarını bu dosyayla karşılaştırır.

| Model | P@5 | P@10 | R@5 | R@10 | F1@5 | Tahmini CTR@10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0,850 | 0,825 | 0,344167 | 0,565000 | 0,446905 | 0,72100 |
| B | 0,850 | 0,825 | 0,348333 | 0,569167 | 0,451905 | 0,72100 |
| C | 0,850 | 0,800 | 0,344167 | 0,552500 | 0,446905 | 0,71525 |

Kaydedilmiş önceki deneyin ortalama süreleri A=0,072085 ms, B=0,063660 ms,
C=0,062950 ms'dir. Bunlar güncel temiz kurulum süreleri değildir; güncel
yeniden üretim süreleri doğrulama özetinde ayrı tutulur. Sürelerin eşit çıkması
beklenmez ve bu tek ölçümlerden model hız üstünlüğü çıkarılamaz.

## 9. Grafikler ve sonuçların yorumlanması

![Precision@5 karşılaştırması](graphs/precision_at_5.png)

Precision@5 üç modelde eşittir. İlk beşteki ortalama başarı bu sorgu setinde
ağırlık değişimlerinden etkilenmemiştir; tüm sıralamaların aynı olduğu anlamına gelmez.

![Recall@10 karşılaştırması](graphs/recall_at_10.png)

B'nin Recall@10 ve F1@5 değeri biraz yüksektir. Yalnız bu küçük sentetik katalog
için gözlemdir; istatistiksel anlamlılık veya genel üstünlük iddiası yoktur.

![Tahmini CTR@10 karşılaştırması](graphs/estimated_ctr_at_10.png)

A ve B'nin tahmini CTR'si eşittir; C biraz düşüktür. Sonuç sabit konum
olasılıklarına bağlıdır; ticari tıklama başarısı olarak yorumlanamaz.

![Kaydedilmiş deneyin ortalama sorgu süresi](graphs/mean_query_time_ms.png)

Grafik kaydedilmiş deneyin sürelerini gösterir. İşletim sistemi, önbellek ve
anlık yük süreleri değiştirir; tekrarlı ölçüm/güven aralığı olmadan hız sıralaması kurulmaz.

![Ağırlık dağılımları](graphs/weight_distribution.png)

C başlığa, B tüm alanlara eşit önem verir. `kablosuz kulaklık` sorgusunda A/C
ilk sırada JBL kulaklık, B yorum eşleşmeleri ve ID eşitlik kuralıyla Samsung
Galaxy A55 telefonu getirir. OR aday seçimi ve bağlam çözümlemesinin olmaması
bu sonucu açıklayabilir. Veriler bir modeli kazandırmak için değiştirilmemiştir.

## 10. Kurulum, kabul testleri ve yeniden üretim

Windows PowerShell ve Linux/macOS kurulumları, test ve deney komutları
[README](../README.md) içindedir. Desteklenen sürüm Python 3.11; bu teslimde
çalıştırılan ortam Windows/Python 3.11.5'tir. API anahtarı, harici servis veya
ortam değişkeni gerekmez. Doğrudan bağımlılıklar `requirements.txt` ile kurulur.

85 çekirdek, 108 değerlendirme ve 10 entegrasyon vakası olmak üzere 203 test
vardır. AppTest gerçek motorla ürün arama, kategori/fiyat/puan filtreleri,
A/B/C seçimi, boş/sonuçsuz sorgular, deney tablosu ve beş grafiği denetler.
Canlı Streamlit HTTP ve health kontrolleri ayrıca yapılır. Güncel sonuçlar,
temiz ortam sürümleri, güvenlik ve taşınabilirlik kanıtları
[validation_summary.json](validation_summary.json) dosyasındadır.

## 11. Projenin sınırlamaları

- Küçük sentetik katalog, paket tekrarları ve 20 sorgu genellenebilirliği sınırlar.
- Bağımsız insan alaka etiketlemesi ve gerçek tıklama ölçümü yoktur.
- Stemming, eş anlamlı, yazım düzeltmesi, TF-IDF ve anlamsal arama yoktur.
- Olumsuzlama/rakip marka bağlamı çözümlenmez; OR seçimi kısmi eşleşme getirir.
- Türkçe I/İ kuralı tüm yabancı marka yazımlarını birleştirmez.
- Kategori tam ve harfe duyarlı eşitlikle filtrelenir.
- Süreler tek ölçümlüdür; hız üstünlüğü veya istatistiksel anlamlılık göstermez.
- Linux/macOS, diğer Python sürümleri ve gerçek tarayıcı görsel görünümü bu
  kabul çalıştırmasında doğrulanmış olarak sunulmaz.
- Geçişli paketler tamamen kilitlenmemiştir; kurulan sürümler kanıtta kayıtlıdır.

## 12. Ekip ve korunan görev dağılımı

Ekip lideri Oğuz Kaan Sakkaf (2309111122), ekip üyesi Halid Hocaoğlu (2309111175).
Ders ve GitHub adresi raporun başındadır.

Birinci geliştirici: katalog, ön işleme, ters indeks, skorlama, filtreler,
SearchEngine, çekirdek testleri ve raporu; ortak kurulum ve son entegrasyon.
İkinci geliştirici: Streamlit arayüzü, metrikler, model karşılaştırması,
görselleştirme, mevcut değerlendirme testleri ve analitik rapor.
Mevcut görev dağılımı korunur; isimlerin teknik rollerle eşleşmesi
doğrulanmadığından ek kişi–katkı iddiası yapılmaz.
