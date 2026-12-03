# Çok Alanlı Ürün Arama Motoru — Çekirdek Teknik Raporu

Tarih: 3 Aralık 2026 (Europe/Istanbul). Ders: Akıllı Bilgi Erişim Sistemleri ve
Metin Analitiği, Proje 1.2. Kapsam: birinci geliştiricinin çekirdeği ve son entegrasyon.

## 1. Projenin amacı

E-ticaret ürünlerinde aynı sözcüğün geçtiği alanın önemini dikkate alan bir arama
motoru geliştirilmiştir. Örneğin marka alanındaki Apple ifadesi ile rakip ürünü
anlatan yorumdaki Apple ifadesi farklı katkı yapar. Amaç, bölgesel ters indeks,
ağırlıklı sıralama ve parametrik filtreleri küçük, açıklanabilir bir uygulamada
birleştirmektir. Mevcut Streamlit ve deney modülleri ortak API ile kullanılmıştır.

## 2. Teorik arka plan

Zone indexing, belgenin başlık, marka, açıklama ve yorum gibi alanlarının ayrı
aranabilir bölgeler olarak indekslenmesidir. Her bölgedeki bir terim için, terimi
içeren ürün kimlikleri tutulur. Parametrik arama ise metinsel benzerliğin yanında
kategori, fiyat ve puan gibi yapısal koşulları zorunlu kılar.

Weighted Zone Score her bölgenin eşleşme değerini ağırlığıyla çarpıp toplar.
Ağırlıklar negatif değildir ve toplamları birdir. Bu projede terim sıklığı
skoru artırmaz: bir terimin aynı bölgede on kez geçmesi tek geçişle eşdeğerdir.
IDF, öğrenilmiş sıralama veya makine öğrenmesi modeli kullanılmaz.

## 3. Veri seti ve veri formatı

UTF-8 `data/products.csv` dosyasında **150 ürün**, **19 marka** ve altı kategori
bulunur: Telefon, Bilgisayar, Kulaklık, Televizyon, Tablet, Aksesuar. Her kategoride
25 ürün vardır. 30 temel ürün beş farklı renk/paket halinde temsil edilir.
Fiyatlar 400–55.860 TL; puanlar 3,5–4,9 aralığındadır.

Bu veri sentetiktir. Marka/model adları öğretici örneklerdir; paketler, özellikler,
fiyatlar ve yorumlar gerçek satış kaydı veya doğrulanmış üretici bilgisi değildir.
Hiçbir metin gerçek müşteri yorumu olarak sunulmaz.

| Alan | Tip | Doğrulama |
| --- | --- | --- |
| id | int | Tamsayı yazımı, benzersiz kimlik |
| title, brand, description, review | str | Boş değer güvenli biçimde boş metin |
| category | str | Boş metin mümkün, eşitlik filtresi uygulanır |
| price | float | Sonlu, negatif değil |
| rating | float | Sonlu, 0–5 dahil |

Zorunlu sütun eksikliği, yinelenen başlık, hatalı satır uzunluğu ve geçersiz
sayısal değerler açıklayıcı `ValueError` üretir. Eksik sayısal değerler sıfırla
doldurulmaz. UTF-8 BOM da kabul edilir. Başlıkları bulunan boş katalog güvenli
biçimde boş sonuç verir. Ürün dosyası yoksa `FileNotFoundError` yükselir.

Üretici betik `scripts/build_catalog.py` deterministiktir. Sorgu etiketleri
ürün içeriğine ilişkin önceden yazılan ölçütlerle oluşturulur; SearchEngine
sonuçları etiket üretiminde kullanılmaz. `data/query_criteria.json` bu ölçütleri
açıklar. Bağımsız insan anotasyonu yoktur; etiket geçerliliği bu sınırlamayla
yorumlanmalıdır. Hiçbir modelin kazanması için sonuçlara göre veri değiştirilmemiştir.

## 4. Metin ön işleme

`tokenize()` önce Unicode NFKC normalizasyonu yapar. Türkçe I→ı ve İ→i dönüşümü
`lower()` öncesinde uygulanır. Unicode harf/sayı dizileri token olur; noktalama,
alt çizgi ve boşluklar ayraçtır. Böylece `USB-C` iki token, `128 GB` iki token olur.
Birleşik ve ayrışık İ gösterimleri eşitlenir. Aksanlar korunur, stemming uygulanmaz.

Doküman ve sorgu aynı fonksiyondan geçer. `Apple` ile `apple` eşittir;
`TELEFON` ile `telefon` eşittir. `telefon`, `telefonluk` içinde alt dize olarak
eşleştirilmez. Türkçe kuralı nedeniyle İngilizce I içeren yabancı adların bütün
olası büyük/küçük yazımları birleştirilmez. Bu açık bir dil tercihidir.

`None` metin tokenizasyonunda boş liste olur; API sorgusunda ise yalnızca string
kabul edilir. Boşluk/noktalama dışı token içermeyen sorgular boş sorgu sayılır.

## 5. Bölgesel ters indeks mimarisi

`ZoneIndex.postings[zone][term]` bir ürün ID kümesidir. Kurulumda her ürün/bölgenin
benzersiz tokenları eklenir. `SearchEngine` bir kez katalog yükler ve bir kez indeks
kurar. Sorguda yalnızca sorgu terimlerinin postings listeleri dolaşılır; her adayın
bölge başına kaç benzersiz sorgu terimi içerdiği sayılır.

| Bölge | Benzersiz terim | Postings |
| --- | ---: | ---: |
| title | 86 | 910 |
| brand | 19 | 150 |
| description | 111 | 2.144 |
| review | 128 | 1.475 |
| **Toplam** | **344 bölge-terim çifti** | **4.679** |

344 sayısı bölgeler arasında ortak terimleri de ayrı sayar; global sözlük
büyüklüğü değildir. Postings sayısı farklı `(bölge, terim, ürün)` üçlülerinin
sayısıdır. Sayımlar `engine.index_stats` ve `reports/validation_summary.json`
üzerinden alınmıştır.

## 6. Weighted Zone Score formülü

Tek terimli q sorgusu ve d ürünü için:

```text
S(d,q) = 0.40 × title_match + 0.30 × brand_match
       + 0.20 × description_match + 0.10 × review_match
```

Her `match` 0 veya 1'dir. Ağırlık anahtarları tam olarak dört bölgeyi içermelidir;
fazla/eksik alan, negatif değer, NaN, sonsuz, string ve boolean reddedilir.
Toplam için mutlak `1e-6` tolerans kullanılır. Kabul edilen çok küçük toplam
artıklarının 1'i aşırmaması için skor [0,1]'e sıkıştırılır.

Matematiksel eşitlikleri ikili kayan nokta hataları bozmaması için sonuç 12
ondalık basamağa yuvarlanır. Örneğin 0.4+0.3 ile 0.4+0.2+0.1 aynı 0.7'ye
dönüşür. Bu sayısal hassasiyet politikası skor ve sıralamada birlikte uygulanır.
`matched_zones` pozitif eşleşmesi olan bölgeleri sabit alan sırasıyla döndürür;
ağırlığı sıfır olsa da eşleşen bölge listede kalır.

## 7. Örnek sorgu ve manuel skor hesabı

Katalogdaki ID 1 ürününün başlığı `Apple iPhone 15 — Siyah Paket 1`, markası
`Apple`'dır. Açıklama ve yorumda Apple yoktur. `apple` sorgusu için:

```text
S(1, apple) = 0.40 × 1 + 0.30 × 1 + 0.20 × 0 + 0.10 × 0 = 0.70
matched_zones = ["title", "brand"]
```

ID 6 Samsung Galaxy S24 ürününün yorumunda `Apple yerine tercih ettim` yazdığı
için aynı sorguda yalnızca yorum katkısı 0.10 olur. Bu karşılaştırma bölge
ağırlıklandırmasını gösterir; motor olumsuzlama veya rakip marka bağlamını anlamaz.

## 8. Çok terimli sorgu skorlama yöntemi

Q benzersiz sorgu terimleri kümesi; T(d,z) ürünün z bölgesindeki token kümesidir:

```text
match(d,z,Q) = |Q ∩ T(d,z)| / |Q|
S(d,Q) = Σ_z weight[z] × match(d,z,Q)
```

Bu, tek terimli ikili eşleşmenin kapsama oranıyla genişletilmesidir ve proje
tasarım kararıdır. `apple telefon apple` sorgusunda payda 2'dir. Başlıkta iki
terim, markada yalnızca Apple bulunan kontrollü test ürününün skoru
`0.40 × 2/2 + 0.30 × 1/2 = 0.55` olur.

Adaylar terimlerin bütün bölgelerdeki postings birleşimidir (OR). Tüm terimleri
bulundurma şartı yoktur. Katalogda olmayan sorgu terimi de paydaya katılır;
`apple bilinmeyen` sorgusunda tek başına Apple eşleşmesinin katkısı yarıya düşer.
Boş sorgu için bölme yapılmaz; filtreye uyan ürünler 0.0 skorla ve boş bölge
listesiyle artan ID sırasında döner.

## 9. Parametrik filtreleme

Kategori tam metin eşitliğiyle; minimum ve maksimum fiyat ile minimum puan
dahil sınırlarla kontrol edilir. `None` olan filtre devre dışıdır. Tüm filtreler
AND ile birleşir. Fiyat negatif veya sonsuz olamaz; minimum maksimumu aşamaz;
puan 0–5 aralığındadır. Hatalı parametreler sonuç bulunmasa bile doğrulanır.

Filtreler aday ürünlere skor sıralaması ve `top_k` kesmesinden önce uygulanır.
Böylece üst sıradaki pahalı ürünler elendiğinde daha düşük skorlu uygun ürünler
sonuçta yer alabilir. Boş sorgu bütün katalog için filtreli gezinmedir.

## 10. Algoritma ve veri yapılarının karmaşıklığı

N ürün sayısı, L toplam metin uzunluğu, P indeks postings sayısı, V bölge-terim
sayısı, q benzersiz sorgu terimi sayısı, H sorgu postings listelerinin toplam
uzunluğu, C aday sayısı ve F filtreyi geçen aday sayısı olsun. Dört bölge sabittir.

- Kurulum: metin işleme ve indeksleme beklenen O(L); indeks belleği O(V+P),
  ürün verisiyle birlikte O(L+N+V+P). Dictionary/set için beklenen sabit zaman
  erişimi varsayılmıştır.
- Sorgu: sorgu metnini tokenlaştırma O(sorgu uzunluğu), postings erişimleri
  O(4q+H), aday filtreleme O(C), skorlama O(4F).
- Sıralama: bütün F sonuç Python sort ile sıralanır, O(F log F); sonrasında
  ilk K dilimlenir, O(min(K,F)). Heap tabanlı O(F log K) algoritması uygulanmamıştır.
- Ek sorgu belleği: aday eşleşme sayıları O(C), geçici sonuçlar O(F).
- Boş sorgu: N ürün taranır, O(N+F log F). Genel bir terimin tüm ürünlerde
  bulunması halinde boş olmayan sorguda da C=N olabilir.

İndeks sorgular arasında değişmez; çıktı sözlükleri ve bölge listeleri yeni
oluşturulur. Çağıranın sonuçları değiştirmesi iç kataloğu bozmaz.

## 11. SearchEngine entegrasyon sözleşmesi

```python
SearchEngine(csv_path)
engine.search(query, weights=None, category=None, min_price=None,
              max_price=None, min_rating=None, top_k=10) -> list[dict]
```

CSV'nin sekiz alanına `score` ve `matched_zones` eklenir. Fiyat/puan/skor float,
ID int, metin alanları str'dir. `top_k` pozitif integer olmalı; bool kabul edilmez.
Sıralama azalan skor, eşit skorda artan ID'dir. Mevcut Streamlit constructor ve
arama çağrıları değiştirilmeden gerçek motorla çalışmıştır. Üretim demosunda
mock motor yoktur. `engine.index_stats` ek, salt istatistik döndüren özelliktir.

## 12. Gerçek test sonuçları

Çalıştırılan çekirdek komutu:

```text
.venv\Scripts\python.exe -m pytest tests/test_search_engine.py -v
85 passed in 0.33s
```

39 çekirdek test fonksiyonu parametrizasyonla 85 vaka üretir. Kontrollü fixture
ürünleri kullanılır. Katalog doğrulama, Unicode, postings, manuel skor, çok
terimli kapsama, ağırlıklar, filtreler, eşitlik, hatalı girdiler ve durumun
korunması test edilir. Katalogu yeniden tokenlaştıran veya ürünleri tam tarayan
bir arama ayrıca başarısız olacak şekilde kontrol edilmiştir.

Birleşik paket:

```text
.venv\Scripts\python.exe -m pytest -v --junitxml=reports/test_results.xml
203 passed in 18.21s
```

Dağılım: 85 çekirdek, 108 mevcut değerlendirme, 10 yeni entegrasyon vakası;
0 başarısız, 0 hata, 0 atlanan. `pip check`: `No broken requirements found`.
Streamlit AppTest gerçek katalog ve motorla çalışmıştır: Apple, kablosuz
kulaklık, çok kelimeli arama, fiyat/kategori/puan, A/B/C, boş/sonuçsuz sorgular,
analiz tablosu ve beş grafik doğrulanmıştır. Canlı HTTP uçları 200 dönmüştür.
Tarayıcı görsel denetimi yapılmamıştır; CTR PNG'si ayrıca görsel olarak okunmuştur.

İlk testler kayan nokta eşitlik hatasını ortaya çıkarmış, skor hassasiyet
politikasıyla düzeltilmiştir. Birleşik testte Python modül önbelleğinden kaynaklı
eksik motor simülasyonu düzeltilmiş; test beklentileri korunmuştur. İlk arayüz
denemesindeki PyArrow/NumPy uyumsuzluğu NumPy 2.2.6 ile giderilmiştir.

## 13. Birinci geliştiricinin katkıları

Altı çekirdek Python dosyası, 150 ürünlük katalog, veri üretim betiği, çekirdek
testleri, kurulum bağımlılıkları ve bu rapor hazırlanmıştır. Eksik sorgu etiketleri
içerik ölçütleriyle tamamlanmış; gerçek deneyler, grafikler ve arayüz entegrasyonu
çalıştırılmıştır. README ve son teslim raporu eklenmiştir.

İkinci geliştiricinin arayüzü, değerlendirme formülleri, modelleri ve grafik
uygulaması korunmuştur. Sadece veri niteliği açıklaması, test izolasyonu,
etiket kaynağını yanlış adlandırmayan docstring ve eski rapora güncel ek
uygulanmıştır. Ayrıntılı deney sonuçları [final_report.md](final_report.md),
ikinci geliştiricinin yöntemi [analytics_report.md](analytics_report.md) içindedir.
