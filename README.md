# ecommerce-zone-search-engine_HARUN_BOLAT_DERS
Weighted Zone Search Engine with Parametric Filtering and Experimental Performance Analysis.

**Çok Alanlı (Zone / Parametric) E-Ticaret Ürün Arama Motoru**

**Ekip lideri:** Oğuz Kaan Sakkaf — 2309111122

**Ekip üyesi:** Halid Hocaoğlu — 2309111175

**Ders:** Akıllı Bilgi Erişim Sistemleri ve Metin Analitiği

**GitHub:** https://github.com/halidhocaoglu/ecommerce-zone-search-engine_HARUN_BOLAT_DERS

**Son teslim:** 30 Aralık 2026


Başlık, marka, açıklama ve yorum alanlarını ayrı ters indekslerde tutar;
ağırlıklı bölge eşleşmesiyle sıralar. Kategori, fiyat ve puan filtrelerini
birleştirir. Türkçe Streamlit demosu ve üç modelin deneysel karşılaştırması vardır.

## Sıfırdan kurulum

Git ve **Python 3.11** gerekir. Kabul testi **Windows / Python 3.11.5** ile
gerçekleştirilmiştir. Diğer Python sürümleri ve Linux/macOS üzerinde çalışma
doğrulanmış olarak sunulmaz. Aşağıdaki Linux/macOS komutları standart `venv`
kurulumunu tarif eder; Python 3.11 ve `venv` desteği önceden kurulu olmalıdır.

Beş doğrudan bağımlılık `requirements.txt` içinde sabitlenmiştir:
Pandas 2.2.3, NumPy 2.2.6, Streamlit 1.52.2, Matplotlib 3.10.8, Pytest 8.4.2.
Geçişli bağımlılıklar pip tarafından çözülür; tam ortam sürümleri
[doğrulama özetinde](reports/validation_summary.json) kayıtlıdır.

### Windows PowerShell

`python --version` çıktısının 3.11.x olduğunu kontrol edin. Komutları sırasıyla
çalıştırın; `python` burada sistemdeki Python 3.11 yorumlayıcısıdır.

```powershell
git clone https://github.com/halidhocaoglu/ecommerce-zone-search-engine_HARUN_BOLAT_DERS.git
cd ecommerce-zone-search-engine_HARUN_BOLAT_DERS
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.headless=true
```

### Linux / macOS

```bash
git clone https://github.com/halidhocaoglu/ecommerce-zone-search-engine_HARUN_BOLAT_DERS.git
cd ecommerce-zone-search-engine_HARUN_BOLAT_DERS
python3.11 --version
python3.11 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m pip check
./.venv/bin/python -m streamlit run app.py --server.address=127.0.0.1 --server.headless=true
```

Sanal ortamı aktive etmek gerekmez; açık yorumlayıcı yolları kullanılır.
Uygulama: http://127.0.0.1:8501 — durdurmak için terminalde Ctrl+C.
Sağlık kontrolü: http://127.0.0.1:8501/_stcore/health (`200`, `ok`).

**Hazır veriler repodadır:** `data/products.csv`, `data/queries.json` ve
`data/query_criteria.json` Git tarafından takip edilir ve klonla birlikte gelir.
Katalog üretimini çalıştırmadan uygulama açılabilir. Kaydedilmiş deney tablosu
`reports/comparison_results.csv` ve beş `reports/graphs/*.png` dosyası da hazırdır.
**Harici servis, veritabanı, API anahtarı, `.env` veya ortam değişkeni gerekmez.**
İlk klonlama ve pip kurulumu için internet gerekir; arama ve deneyler yerel
veriyle çalışır.

## Kullanım, test ve deneyler

Ürün Arama sekmesinde `apple`, `kablosuz kulaklık` veya `android tablet`
arayın; kategori/fiyat/puan sınırları ve A/B/C modeli seçilebilir.
Boş sorgu filtreli katalog taramasıdır. Deneysel Analiz sekmesi kaydedilmiş
gerçek deney çıktısını ve beş grafiği gösterir; otomatik yeniden deney yapmaz.

Proje kökünde, Streamlit'i durdurduktan sonra veya ikinci terminalde çalıştırın.

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_search_engine.py -v
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m experiments.comparison
.\.venv\Scripts\python.exe -m experiments.visualization
```

Linux / macOS:

```bash
./.venv/bin/python -m pytest tests/test_search_engine.py -v
./.venv/bin/python -m pytest -v
./.venv/bin/python -m experiments.comparison
./.venv/bin/python -m experiments.visualization
```

Deney komutları sonuç CSV'sini ve grafik dosyalarını yeniden yazar. Ürün veya
sorgu dosyaları değişirse önce karşılaştırmayı, sonra grafikleri üretin.
Entegrasyon testleri kaydedilmiş kalite metriklerinin mevcut veriyle uyumunu
kontrol eder. Kalite metrikleri deterministiktir; süreler her çalıştırmada değişir.

Kabul testi kapsamı: **85 çekirdek + 108 değerlendirme + 10 entegrasyon = 203 test**.
Streamlit AppTest gerçek motorla arama, filtreleme, üç ağırlık modeli, analiz
tablosu ve beş grafiği denetler. Canlı sunucunun `/` ve `/_stcore/health` uçları
ayrıca kontrol edilir. Tarayıcıda görsel denetim yapılmış olarak sunulmaz.
Güncel çalıştırma kanıtları [doğrulama özetindedir](reports/validation_summary.json).

## Mimari ve API

```text
products.csv → doğrulama → ortak tokenizasyon → dört bölgesel ters indeks
sorgu → aynı tokenizasyon → postings birleşimi → parametrik filtreler
      → ağırlıklı skor → (-score, id) sıralama → top_k → Streamlit / deneyler
```

```python
from src.search_engine import SearchEngine

engine = SearchEngine("data/products.csv")
results = engine.search(
    query="apple", weights=None, category=None,
    min_price=None, max_price=None, min_rating=None, top_k=10,
)
print(results[0])
print(engine.index_stats)
```

Sonuç `list[dict]` biçimindedir: CSV'nin sekiz alanı, `score: float` ve
`matched_zones: list[str]`. Kimlik integer, fiyat/puan float, metinler string'dir.
Varsayılan ağırlıklar başlık **0.40**, marka **0.30**, açıklama **0.20**, yorum **0.10**.
B modeli dört alana 0.25; C modeli sırasıyla 0.60/0.20/0.15/0.05 verir.
Çok terimli sorguda bölge değeri, eşleşen benzersiz sorgu terimlerinin oranıdır.
Eşit skorda küçük ID önce gelir. Ayrıntılar [çekirdek raporunda](reports/core_report.md).

## Veri ve deney niteliği

`data/products.csv`: 150 ürün, 19 marka, altı kategoride 25'er kayıt.
30 temel ürünün beş renk/paket çeşidi bulunur. **Katalog sentetiktir. Fiyatlar,
özellikler ve yorumlar gerçek müşteri verisi veya güncel piyasa bilgisi değildir.**

CSV sütunları tam olarak:

```csv
id,title,brand,description,review,category,price,rating
```

`data/queries.json` 20 sorgu ve alaka ID'leri içerir.
`data/query_criteria.json` her sorgunun ürün niyetini ve etiket ölçütünü açıklar.
Etiketler motorun sıralamasından değil, asistan tarafından yazılan ürün içeriği
kurallarından türetilmiştir. Bağımsız insan değerlendirmesi yapılmamıştır.

Katalog ve etiketleri aynı biçimde yeniden üretmek için:

```powershell
.\.venv\Scripts\python.exe scripts/build_catalog.py
```

Linux/macOS: `./.venv/bin/python scripts/build_catalog.py`.

Bu komut mevcut üç veri dosyasını yeniden yazar; elle yapılan veri düzenlemelerini
korumaz. Sonrasında deney ve grafik komutlarını tekrar çalıştırın.

Tahmini CTR@10, sabit sıra olasılıklarına dayalı tek tıklama modelinin beklenen
değeridir. **Gerçek kullanıcı tıklama verisi değildir.** Üç model aynı 20 sorguda
ölçülür; sonuçsuz sorgu dahil tüm sorgular makro ortalamaya katılır.

| Model | Precision@5 | Recall@10 | F1@5 | Tahmini CTR@10 |
| --- | ---: | ---: | ---: | ---: |
| A | 0.850 | 0.565000 | 0.446905 | 0.72100 |
| B | 0.850 | 0.569167 | 0.451905 | 0.72100 |
| C | 0.850 | 0.552500 | 0.446905 | 0.71525 |

## Dosyalar ve görev dağılımı

```text
app.py                         Türkçe Streamlit arayüzü
data/
  products.csv                 150 ürünlük katalog
  queries.json                 20 sorgu ve alaka ID'leri
  query_criteria.json          Etiketleme ölçütleri
src/
  preprocessing.py             Ortak Unicode tokenizasyonu
  zone_index.py                Bölgesel ters indeks
  scoring.py                   Ağırlık doğrulama ve skor
  filters.py                   Parametrik filtreler
  search_engine.py             CSV yükleme ve ortak API
experiments/
  evaluation.py                A/B/C modelleri, P/R/F1/CTR
  comparison.py                20 sorguluk deney komutu
  visualization.py             Beş grafik
scripts/build_catalog.py       Tekrarlanabilir sentetik veri üretimi
tests/
  test_search_engine.py        Çekirdek algoritma testleri
  test_evaluation.py           İkinci geliştiricinin değerlendirme testleri
  test_integration.py          Gerçek motor, katalog, deney ve arayüz testleri
reports/
  core_report.md               Çekirdek teknik raporu
  analytics_report.md          Arayüz ve analitik teknik raporu
  final_report.md              Kapsamlı final teknik raporu
  comparison_results.csv       Gerçek çalıştırılmış deney sonuçları
  validation_summary.json      Test, ortam, HTTP ve indeks kanıtları
  graphs/*.png                 Beş deney grafiği
requirements.txt               Doğrulanan doğrudan bağımlılıklar
```

**Birinci geliştirici:** katalog, ön işleme, indeks, skorlama, filtreler, SearchEngine,
çekirdek testler ve çekirdek raporu; ortak kurulum ve son entegrasyon.

**İkinci geliştirici:** Streamlit arayüzü, metrikler, model karşılaştırması,
görselleştirme, mevcut 108 değerlendirme vakası ve analitik rapor.
Mevcut birinci/ikinci geliştirici görev dağılımı korunmuştur. Ekipteki isimlerin
bu teknik rollerle eşleşmesi doğrulanmadığı için kişi bazında ek katkı iddiası yoktur.

## Bilinen sınırlamalar

- Kök bulma, eş anlamlı, yazım düzeltmesi, anlamsal arama ve TF-IDF yoktur.
- Türkçe I/İ ayrımı korunur; tüm aksanlar ASCII'ye dönüştürülmez.
- Birleşim (OR) aday seçimi bazı sorgu terimleri eksik ürünleri de döndürür.
- Kategori filtresi tam ve büyük/küçük harfe duyarlı eşitlik kullanır.
- Tekrarlı paket çeşitleri ve 20 sorgu, deneyin genellenebilirliğini sınırlar.
- Yorumdaki olumsuzlama/rakip marka ifadesi anlamsal olarak çözümlenmez.
- Tek ölçümlük sürelerden model hız üstünlüğü çıkarılamaz.
- Bağımsız insan alaka etiketlemesi ve gerçek tarayıcı görsel incelemesi yapılmadı.
