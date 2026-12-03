# Çok Alanlı E-Ticaret Ürün Arama Motoru — Arayüz ve Analitik Raporu

> **3 Aralık 2026 entegrasyon eki:** Aşağıdaki metin ikinci geliştiricinin önceki
> sprint raporudur ve korunmuştur. Güncel durumda gerçek SearchEngine, 150 ürünlük
> sentetik katalog, 20 sorgu, karşılaştırma CSV'si ve beş PNG hazırdır. Birleşik
> test paketi **203 geçti, 0 hata/başarısız/atlanan** sonucunu vermiştir.
> Güncel ölçümler ve önceki açık maddelerin durumu [final_report.md](final_report.md)
> ile [validation_summary.json](validation_summary.json) içindedir.
> Etiketler asistanın yazdığı içerik ölçütleriyle üretilmiştir; bağımsız insan
> etiketlemesi yapılmamıştır. Aşağıdaki geçmiş 155 testin 47'sinin dosyaları
> depoya dahil edilmemiştir; yeni doğrulamada bunlar varmış gibi sayılmamıştır.

Rapor tarihi: **30 Kasım 2026**, Europe/Istanbul. Çalışma dalı: `feature/interface-analytics`.
Kapsam: ikinci geliştiricinin web arayüzü, metrikler, deney karşılaştırması, grafikler ve testleri.
Planlanan tamamlanma: 3 Aralık 2026; teslim: 4 Aralık 2026.

**Teslim durumu: yazılım ve erişilebilir testler tamamlandı; gerçek entegrasyon ve gerçek deney çıktıları açık.**
Bu çalışma sırasında `src/search_engine.py`, `data/products.csv` ve `data/queries.json` bulunamadı.
Bu nedenle gerçek ürünlerle arama denenemedi, 20 gerçek sorgu etiketlenemedi ve gerçek deney CSV/PNG çıktıları üretilemedi.
Fixture kontrolleri aşağıda ayrı olarak belirtilmiştir; gerçek entegrasyon kanıtı olarak kullanılmamıştır.

Yerel kanıt dosyaları: `reports/validation_summary.json` ve `reports/test_results.xml`.
Bu geçici doğrulama çıktıları GitHub teslim commit'ine dahil edilmez.

**1 Aralık 2026 push öncesi kontrolü:** değerlendirme, arayüz ve görselleştirme testleri yeniden çalıştırıldı:
**155 geçti; 0 başarısız, 0 hata, 0 atlanan (17,57 saniye)**.
Dağılım: değerlendirme 108, arayüz 22, görselleştirme 25 test vakası.
Bu çalıştırmanın JUnit kaydı çalışma ağacı dışındaki geçici klasöre yazıldı.
Commit kapsamındaki test dosyası `tests/test_evaluation.py`'dir; diğer iki test dosyası yerel olarak korundu ve staging dışında bırakıldı.
Gerçek motor, ürün CSV'si, sorgu etiketleri ve gerçek CSV/PNG çıktıları hâlâ eksiktir;
karşılaştırma ve grafik komutları bu eksikleri bildirerek çıkış kodu 2 ile sonlanmıştır.
Gerçek entegrasyon doğrulaması, motor ve verinin merge edilmesinden sonra yapılacaktır.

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

**Gerçek entegrasyon durumu:** motor modülü ve ürün CSV'si eksik olduğu için sözleşmenin gerçek motor tarafından sağlandığı doğrulanamadı.

| Kontrol | Fixture ile gözlenen | Gerçek motor durumu |
| --- | --- | --- |
| Sorgunun aktarılması | Geçti | Açık |
| Kategori/fiyat/puan ve `None` filtrelerinin aktarılması | Geçti | Açık; gerçek filtreleme doğrulanmadı |
| Sonuç limitinin `top_k` olarak aktarılması | Geçti | Açık |
| A/B/C ve özel ağırlıkların aktarılması | Geçti | Açık |
| Geçersiz fiyat/ağırlıkta arama çağrısını engelleme | Geçti | Arayüz doğrulaması tamamlandı |
| Motor yanıtının sırası, ürün alanları ve boş liste gösterimi | Geçti | Açık |

Fixture motorlar parametreleri kaydeder ve önceden tanımlanmış yanıt döndürür.
Bu kontroller gerçek ürünlerde filtreleme doğruluğu veya arama kalitesi ölçümü değildir.

## Deney metodolojisi

Deney girdisi `data/queries.json` içinde tam 20 kayıt olmalıdır. Her kayıt `query_id`, `query` ve `relevant_ids` içerir.
Sorgu ID'leri benzersiz tamsayı; sorgu boş olmayan metin; alakalı ürünler tekrarsız tamsayı ID listesidir.
Sonuçsuz sorgular için boş `relevant_ids` kullanılır.

**Gerçek etiketleme açık:** ürün CSV'si bulunmadığı için içerik incelenemedi ve gerçek sorgu/ID etiketi oluşturulmadı.
CSV geldiğinde marka, ürün başlığı, ürün özelliği, çok kelimeli, açıklama ve yorum odaklı sorgular ile sonuçsuz sorgular kapsanmalıdır.
Alaka kararları ürün içeriği okunarak verilmelidir; arama motorunun sıralaması etiket kaynağı değildir.
Test kayıtları `data/queries.json` olarak kaydedilmemiştir.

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

## Deney sonuçları ve grafikler

**Gerçek deney sonucu yoktur.** Motor, ürün CSV'si ve gerçek etiketler eksik olduğu için A/B/C kalite veya yanıt süresi değerleri ölçülmedi.
Eksik ölçümler sıfırla doldurulmadı; fixture metrikleri bu bölüme gerçek sonuç olarak aktarılmadı.

Bu sprintte çalıştırılan üretim komutlarının gerçek durumu:

| Komut | Çıkış kodu | Gözlenen durum |
| --- | ---: | --- |
| `.venv/bin/python -m experiments.comparison` | 2 | Ürün CSV'si, 20 etiketli sorgu dosyası ve ortak motor eksik; deney çalıştırılmadı |
| `.venv/bin/python -m experiments.visualization` | 2 | Karşılaştırma CSV'si eksik; teslim PNG'leri üretilmedi |

Gerçek deneyden sonra CSV sütunları `model`, `model_name`, `query_count`, `precision_at_5`, `precision_at_10`,
`recall_at_5`, `recall_at_10`, `f1_at_5`, `estimated_ctr_at_10`, `mean_query_time_ms` olacaktır.

| Beklenen teslim dosyası | Durum |
| --- | --- |
| `reports/comparison_results.csv` | Açık — gerçek deney bekleniyor |
| `reports/graphs/precision_at_5.png` | Açık |
| `reports/graphs/recall_at_10.png` | Açık |
| `reports/graphs/estimated_ctr_at_10.png` | Açık |
| `reports/graphs/mean_query_time_ms.png` | Açık |
| `reports/graphs/weight_distribution.png` | Açık |

Grafik kodu Türkçe başlık/eksenler, CTR varsayımı, süre için ms birimi ve alan ağırlıkları açıklamasını içerir.
Arayüz ve PNG aktarımı aynı grafik fonksiyonlarını kullanır.
Beş PNG'nin üretimi ve okunabilirliği fixture ile test edildi; bu dosyalar Pytest'in geçici klasörlerinde kaldı.
`reports/graphs/` altında fixture kaynaklı teslim dosyası oluşturulmadı.

## Sonuçların yorumu

Gerçek veri olmadığından A, B veya C modelinin daha başarılı ya da hızlı olduğu sonucuna varılamaz.
C'nin başlığa, B'nin alanlara eşit ağırlık vermesi yapılandırma özelliğidir; ölçülmüş üstünlük değildir.
Testlerin geçmesi arayüz ve değerlendirme sözleşmelerinin belirtilen fixture koşullarında çalıştığını gösterir.
Gerçek motorun sıralama/filtreleme doğruluğunu veya gerçek veri setindeki arama kalitesini kanıtlamaz.

Gerçek ölçümler geldiğinde Precision@5, Recall@10 ve F1@5 birlikte yorumlanmalı; yalnızca tek metriğe göre karar verilmemelidir.
Sonuçsuz sorguların ortalamaya sıfır katkısı ve küçük sorgu setinin kapsamı belirtilmelidir.
Yanıt süresi karşılaştırması önbellek ve ortam etkisiyle birlikte değerlendirilmelidir.
CTR karşılaştırması da aynı simülasyon varsayımlarıyla sınırlıdır.

## Test sonuçları

Sprint 5'te erişilebilir test paketi gerçekten çalıştırılmıştır:

```bash
MPLCONFIGDIR=/private/tmp/harun-sprint5-matplotlib \
  .venv/bin/python -m pytest -q --junitxml=reports/test_results.xml
```

```text
155 passed in 16.47s
```

`MPLCONFIGDIR` bu çalıştırmada yazılabilir geçici font önbelleği konumudur; uygulama kaynaklarında bu konuma bağımlılık yoktur.
Pytest süresi motorun sorgu yanıt süresi değildir.

| Test dosyası | Geçen vaka | Başarısız | Hata | Atlanan |
| --- | ---: | ---: | ---: | ---: |
| `tests/test_app.py` | 22 | 0 | 0 | 0 |
| `tests/test_evaluation.py` | 108 | 0 | 0 | 0 |
| `tests/test_visualization.py` | 25 | 0 | 0 | 0 |
| **Toplam** | **155** | **0** | **0** | **0** |

`tests/test_evaluation.py` içinde **35 test fonksiyonu** vardır; parametrizasyonla 108 vaka çalışır.
En az 12 anlamlı test koşulu sağlanmıştır. Kapsam: metrik paydaları, boş/kısmi/tam alaka, geçersiz K,
F1, sıfıra bölme, CTR konum etkisi, A/B/C ağırlıkları, 60 motor çağrısı, sorgu başına F1 ortalaması,
etiket doğrulaması, CSV aktarımı ve başarısızlıkta çıktı üretmeme.
Arayüz testleri filtre/limit aktarımını, özel ağırlık hatalarını, sonuç gösterimini ve eksik veriyi kapsar.
Grafik testleri beş figürü, 200 DPI PNG'leri ve analiz tablosu/görsellerini doğrular.

**Gerçek uygulama giriş kontrolü:** test verisi enjekte edilmeden `AppTest.from_file(app.py)` çalıştırıldı.
İki sekme açıldı, uygulama istisnası oluşmadı; arama düğmesi eksik bağımlılık nedeniyle devre dışıydı.
Eksik motor/CSV uyarıları, eksik karşılaştırma mesajı ve gerçek tıklama verisi kullanılmadığı açıklaması gözlendi.
Bu durumdaki analiz sekmesi boş tablo veya uydurma grafik göstermedi.
Mevcut yerel sunucuda `/` ve `/_stcore/health` uç noktaları HTTP 200 döndürdü.

Tarayıcıyla görsel ekran denetimi yapılamadı: `The browser access host is unavailable`.
Ekran akışları AppTest ile doğrulandı. Gerçek CSV ile iki sekmenin kullanım testi açık kaldı.
`tests/test_search_engine.py` mevcut olmadığından birinci geliştiricinin motor testleri bu toplama dahil değildir;
bu eksik test dosyası Pytest tarafından atlanan bir test olarak sayılmamıştır.

Doğrulama ortamı: Python 3.11.18; Streamlit 1.67.0; Pandas 3.1.1; NumPy 2.4.6; Matplotlib 3.11.2; Pytest 9.2.0.

## İkinci geliştiricinin katkıları

| Dosya | Katkı |
| --- | --- |
| `app.py` | Türkçe ürün arama ve deneysel analiz sekmeleri |
| `experiments/evaluation.py` | Ortak modeller, Precision/Recall/F1 ve simüle CTR |
| `experiments/comparison.py` | Sorgu/etiket doğrulaması, model karşılaştırması, süre ölçümü ve CSV |
| `experiments/visualization.py` | Beş ortak Matplotlib grafiği ve PNG üretim komutu |
| `tests/test_app.py` | Arayüz sözleşmesi testleri |
| `tests/test_evaluation.py` | Metrik ve mock motorla karşılaştırma testleri |
| `tests/test_visualization.py` | Grafik, PNG ve analiz sekmesi testleri |
| `experiments/__init__.py`, `pytest.ini`, `.gitignore` | Paket/test düzeni ve yerel ortam dosyalarının dışlanması |
| `reports/analytics_report.md` | Türkçe teknik rapor ve teslim durumu |
| `reports/test_results.xml`, `reports/validation_summary.json` | Gerçek çalıştırılmış test ve eksik bağımlılık kanıtları |

Sprint 5'te kaynak kodda yeni düzeltme gerektiren hata gözlenmedi; önceki sprintlerin 10 kaynak/ayar dosyası değiştirilmedi.
Birinci geliştiricinin veri seti, motor modülleri, testleri ve `reports/core_report.md` oluşturulmadı veya değiştirilmedi.
`README.md` ve `requirements.txt` dosyalarına yazılmadı.

## Teslim durumu ve açık entegrasyon maddeleri

| Tamamlanma ölçütü | Durum | Kanıt veya engel |
| --- | --- | --- |
| Doğru dal ve önceki dört sprintin kontrolü | **Tamamlandı** | Dal doğrulandı; mevcut kaynak özetleri korundu |
| Her iki Streamlit sekmesinin açılması ve eksikleri bildirmesi | **Tamamlandı** | Gerçek uygulama girişinde AppTest ve HTTP 200 |
| Gerçek motorla arama, fiyat/kategori/puan filtreleri, limit, A/B/C, özel ağırlık ve boş sonuç | **Açık** | Motor ve ürün CSV'si yok |
| 20 sorgunun gerçek CSV'ye göre etiketlenmesi ve ID uyumu | **Açık** | CSV ve gerçek etiket dosyası yok |
| Üç model için gerçek deney CSV'si | **Açık** | Gerçek deney girdileri eksik |
| Beş gerçek teslim PNG'si | **Açık** | Gerçek karşılaştırma CSV'si yok |
| Analiz sekmesinde gerçek sonuçların gösterilmesi | **Açık** | Gerçek sonuç CSV'si yok; fixture gösterimi test edildi |
| Erişilebilir test paketinin çalıştırılması | **Tamamlandı** | 155 geçen vaka; başarısız/hata/atlanan yok |
| En az 12 değerlendirme testi | **Tamamlandı** | 35 fonksiyon, 108 vaka |
| Türkçe teknik rapor | **Tamamlandı** | İstenen on başlık ve açık maddeler bu dosyada |
| Birinci geliştiricinin testleriyle birleşik paket | **Açık** | Motor test dosyası henüz mevcut değil |

Açık işlerin kapanış sırası: gerçek motor ve CSV'nin sağlanması; ürünleri okuyarak 20 sorgunun etiketlenmesi;
gerçek arama/filtre kontrolleri; karşılaştırma ve grafik üretimi; iki sekmenin gerçek sonuçlarla doğrulanması;
birleşik test paketinin yeniden çalıştırılması ve bu raporun gerçek deney sonuçlarıyla güncellenmesi.

## Çalıştırma komutları ve ortak dosya eklemeleri

Komutlar repo kökünden çalıştırılır:

```bash
.venv/bin/python -m streamlit run app.py --server.address=127.0.0.1
.venv/bin/python -m experiments.comparison
.venv/bin/python -m experiments.visualization
.venv/bin/python -m pytest -q --junitxml=reports/test_results.xml
```

Karşılaştırma ve grafik komutlarının girişleri sırasıyla gerçek motor/ürün/sorgu dosyaları ve gerçek karşılaştırma CSV'sidir.
Yerel sunucu adresi `http://127.0.0.1:8501` olarak doğrulanmıştır.

Ortak `README.md` için eklenmesi gerekenler: Python 3.11+ koşulu; temiz sanal ortam kurma adımları;
motor/CSV/sorgu sözleşmesi; yukarıdaki uygulama/deney/grafik/test komutları; çıktı yolları;
eksik veri davranışı ve gerçek deney bekleyen maddeler; CTR'nin simülasyon olduğu açıklaması.
Mevcut doğrulama ortamındaki `.venv`, geçici klasördeki Python kurulumunu kullanır; yeni makinede veya geçici kurulum kaldırıldığında
kalıcı Python 3.11+ üzerinden sanal ortam yeniden oluşturulmalıdır. Kaynak dosyaları bu geçici Python yolunu içermez.

Ortak `requirements.txt` için bu ortamda doğrulanan doğrudan bağımlılıklar aşağıdadır;
bu liste ortak dosyaya uygulanmamıştır:

```text
streamlit==1.67.0
pandas==3.1.1
numpy==2.4.6
matplotlib==3.11.2
pytest==9.2.0
```

CSV, JSON ve dosya yolu işlemleri Python standart kütüphanesindedir; ayrı paket gerektirmez.
