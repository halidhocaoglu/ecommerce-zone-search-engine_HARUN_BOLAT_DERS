# Son Entegrasyon ve Teslim Raporu

Tarih: **3 Aralık 2026**, Europe/Istanbul. Teslim: **4 Aralık 2026**.
Bu ek, [çekirdek raporunu](core_report.md) ve ikinci geliştiricinin korunmuş
[analitik raporunu](analytics_report.md) güncel entegrasyon kanıtlarıyla tamamlar.
Önceki sprint sonuçları bu çalıştırmanın sonucu olarak sunulmaz.

## 1. Repository başlangıç durumu

Açık `harun_bolat_proje` klasörü boştu; Git deposu veya kaydedilmemiş dosya yoktu.
Belirtilen GitHub deposu klonlandı ve `git fetch origin` çalıştırıldı.
Başlangıç main commit'i `e9282fc`, ikinci geliştiricinin katkısı `200d8fe`, ilk
commit `da2b5a2` idi. Uzakta `main` ve `feature/interface-analytics` vardı;
`feature/search-core` yoktu. Yerel geliştirme branch'i main üzerinden oluşturuldu.

## 2. İkinci geliştiricinin mevcut katkıları

`app.py`, `experiments/{evaluation,comparison,visualization}.py`, paket dosyası,
`tests/test_evaluation.py` ve `reports/analytics_report.md` mevcuttu.
Arayüz branch'i PR #1 ile zaten main'e birleştirilmişti; tekrar merge gerekmedi.
SearchEngine, ürün CSV'si, sorgu JSON'u ve requirements bulunmuyordu.
Eski raporda anılan `tests/test_app.py` ile `tests/test_visualization.py` depoda
yoktu; rapor da bu iki dosyanın staging dışında bırakıldığını belirtiyordu.
Eski 155 test sonucu yeniden elde edilmiş gibi gösterilmedi.

## 3. Oluşturulan dosyalar

- `src/__init__.py`, `preprocessing.py`, `zone_index.py`, `scoring.py`, `filters.py`, `search_engine.py`.
- `data/products.csv`, `data/queries.json`, `data/query_criteria.json`.
- `scripts/build_catalog.py`, `requirements.txt`.
- `tests/test_search_engine.py`, `tests/test_integration.py`.
- `reports/core_report.md`, `reports/final_report.md`, `reports/validation_summary.json`.
- `reports/comparison_results.csv` ve `reports/graphs/` altında beş PNG.

Pytest'in XML ve terminal kayıtları yerelde tutulur ve `.gitignore` ile dışlanır;
taşınabilir doğrulama özeti `validation_summary.json` içindedir. `.venv` depoya alınmaz.

## 4. Değiştirilen dosyalar ve sahiplik sınırı

| Dosya | Değişiklik |
| --- | --- |
| README.md | Mevcut ad/açıklama korunarak kurulum, mimari, kullanım, deney ve sınırlamalar eklendi |
| .gitignore | Yerel test kayıtları ve çalışma artıkları dışlandı |
| app.py | Beş satırlık sentetik veri ve etiket kaynağı açıklaması eklendi; arama/grafik mantığı korunuyor |
| tests/test_evaluation.py | Üç satırla önbellekteki `src.search_engine` de eksik modül simülasyonuna dahil edildi; hiçbir beklenti silinmedi |
| experiments/comparison.py | Docstring'deki “insan etiketli” ifadesi “etiketli” yapıldı; hesaplama aynı |
| reports/analytics_report.md | Geçmiş içeriğe dokunmadan en üste tarihli entegrasyon eki eklendi |

Sorgu dosyası ikinci geliştiricinin alanında olmakla birlikte depoda yoktu.
Deney için gereken bu eksik girdi son entegrasyonda tamamlandı; mevcut bir etiket
veya ürün ID'si değiştirilmedi. `evaluation.py` ve `visualization.py` değiştirilmedi.

## 5. Tamamlanan çekirdek modüller

CSV şema/tip doğrulama; Türkçe Unicode tokenizasyonu; dört bölgesel ters indeks;
tek ve çok terimli Weighted Zone Score; kategori/fiyat/puan filtreleri;
deterministik top-K sıralama ve ortak `SearchEngine.search()` API'si hazırdır.
İndeks her sorguda yeniden oluşturulmaz. Boş sorgu filtreli taramadır.
İç ürün verisi arama sonuçlarının değiştirilmesinden etkilenmez.

## 6. Veri seti istatistikleri

150 ürün; 19 marka; Telefon/Bilgisayar/Kulaklık/Televizyon/Tablet/Aksesuar
kategorilerinde 25'er ürün. 30 temel ürünün beş paket çeşidi vardır.
Fiyat aralığı 400–55.860 TL, puan aralığı 3,5–4,9'dur.
**Veri sentetiktir; gerçek fiyat, üretici teknik belgesi veya müşteri yorumu değildir.**

20 sorgunun 19'u için alaka kayıtları, biri (`buzdolabı`) için boş liste vardır.
Etiketler `query_criteria.json` içindeki içerik ölçütleriyle, motor sıralamasından
bağımsız üretilmiştir. Bağımsız insan etiketlemesi yapılmamıştır.

## 7. İndeks istatistikleri

| Bölge | Benzersiz terim | Postings |
| --- | ---: | ---: |
| title | 86 | 910 |
| brand | 19 | 150 |
| description | 111 | 2.144 |
| review | 128 | 1.475 |
| Toplam | 344 bölge-terim çifti | 4.679 |

## 8. Gerçek test sonuçları

| Paket | Geçen vaka |
| --- | ---: |
| Çekirdek: 39 test fonksiyonu | 85 |
| Mevcut değerlendirme testleri | 108 |
| Yeni gerçek motor/deney/arayüz entegrasyonu | 10 |
| **Birleşik toplam** | **203** |

Çekirdek çalıştırma: `85 passed in 0.33s`.
Birleşik çalıştırma: `203 passed in 18.21s`; başarısız/hata/atlanan sayıları sıfır.
Paket tutarlılığı: `pip check` başarılı.

Testlerle bulunan ve giderilen sorunlar:

1. Matematiksel eşit skorların kayan nokta artıklarıyla farklı sıralanması;
   motor skorlarına 12 ondalık hassasiyet politikası uygulandı.
2. Eksik motor testinin önceden yüklenmiş alt modülü temizlememesi;
   test izolasyonu düzeltildi, beklentiler korundu.
3. PyArrow 26.0.1'in NumPy 1.26 ile çalışmaması;
   bağımlılıklar NumPy 2.2.6 ile doğrulandı.

## 9. Deneysel analiz sonuçları

Mevcut karşılaştırma komutu gerçek SearchEngine üzerinde 20 sorgu × 3 model =
60 arama çalıştırdı. Bütün sorgularda `top_k=10`, parametrik filtreler `None` idi.
Sonuçlar `comparison_results.csv` dosyasına yazıldı; beş grafik bu dosyadan üretildi.
Model A/B/C ağırlıkları değiştirilmedi.

| Model | P@5 | P@10 | R@5 | R@10 | F1@5 | Tahmini CTR@10 | Ortalama ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A — Standart | 0.850 | 0.825 | 0.344167 | 0.565000 | 0.446905 | 0.72100 | 0.072085 |
| B — Eşit | 0.850 | 0.825 | 0.348333 | 0.569167 | 0.451905 | 0.72100 | 0.063660 |
| C — Başlık odaklı | 0.850 | 0.800 | 0.344167 | 0.552500 | 0.446905 | 0.71525 | 0.062950 |

P@5 üç modelde eşittir. Bu katalogda B'nin R@10 ve F1@5 değeri biraz yüksektir;
bu sonuç genel bir üstünlük kanıtı değildir. A ve B'nin tahmini CTR'si eşittir.
Süreler her sorgunun tek ölçümünden hesaplanmıştır; istatistiksel hız kıyaslaması
yapılamaz. Sonuçsuz sorgu dahil 20 sorgu makro ortalamaya katılmıştır.

`kablosuz kulaklık` sorgusunda A ve C ilk sırada JBL kulaklık getirirken B, aynı
terimlerin yorumda geçmesi ve ID eşitlik kuralı nedeniyle Samsung Galaxy A55
telefonu getirir. C modelinin ilk onuna yalnızca “kablosuz” eşleşmesiyle fareler
de girebilir. `kamera telefon` sorgusunda telefon standının başlığındaki
“telefon” sözcüğü A/C'de yüksek puan alabilir. Bunlar OR aday seçimi, bölge
ağırlıkları ve anlamsal çözümleme olmamasının somut sınırlamalarıdır; sonuçları
iyileştirmek için veri veya etiketler sonradan değiştirilmemiştir.

**Tahmini CTR gerçek kullanıcı tıklama verisi değildir.** Sabit sıra
olasılıkları, ikili alaka ve tek tıklama varsayımı kullanılır. 150 sentetik
ürünün paket tekrarları, küçük sorgu kümesi ve bağımsız insan anotasyonu olmaması
deneyin dış geçerliliğini sınırlar. Bu çalışma bir akademik algoritma demosudur.

## 10. Entegrasyon durumu

Gerçek `src.search_engine.SearchEngine` arayüz ve deneyler tarafından kullanılır;
üretimde mock motor bulunmaz. Ürün/sorgu ID uyumu ve etiket üretiminin
tekrarlanabilirliği test edilmiştir. Yeni AppTest kontrolleri:

- Apple, kablosuz kulaklık ve Android tablet aramaları.
- Birleşik kategori, dahil fiyat sınırları ve minimum puan.
- A/B/C model değiştirme ve gerçek sıralama değişikliği.
- Sonuçsuz ve boş sorgu; top-K.
- İki sekme, gerçek metrik tablosu ve beş grafik.
- Sentetik veri ve simüle CTR açıklamaları.

Kaydedilmiş kalite metrikleri gerçek motorla yeniden hesaplanıp CSV ile
karşılaştırılmıştır. Grafik çubuklarının yüksekliği gerçek CSV değerleriyle
doğrulanmıştır. PNG'ler oluşturulmuş, CTR grafiği ayrıca görsel olarak incelenmiştir.
Canlı Streamlit sunucusunun `/` ve `/_stcore/health` uçları HTTP **200** dönmüştür.

## 11. Uygulama çalıştırma komutları

Windows PowerShell, proje kökünde:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
.\.venv\Scripts\python.exe -m experiments.comparison
.\.venv\Scripts\python.exe -m experiments.visualization
.\.venv\Scripts\python.exe -m pytest -v
```

Yeni bilgisayarda önce `python -m venv .venv` çalıştırılır. Uygulama adresi
`http://127.0.0.1:8501`'dir. `.venv` ve geçici test kayıtları teslim deposuna girmez.

## 12. Git branch ve commit durumu

Yerel branch: `feature/search-core`; taban commit: `e9282fc`.
`origin/feature/interface-analytics` commit'i `200d8fe` zaten bu tabanın atasıdır.
Dolayısıyla ayrı bir integration branch'i veya yeni merge gerekmemiştir.
Önceki geliştiricinin commit geçmişi korunmuştur.

Kullanıcının belirttiği Git yazar bilgileri yalnızca bu depoda `--local` olarak
ayarlandı; global ayarlar değiştirilmedi. Geliştirme, test, entegrasyon ve
dokümantasyon ayrı yerel commitlerle kaydedildi. Geliştirme commitleri:

- `22d8263`: sentetik katalog ve Weighted Zone Search çekirdeği.
- `451276e`: 85 çekirdek test vakası ve doğrulanmış bağımlılıklar.
- `5493f18`: gerçek motor entegrasyonu, 10 entegrasyon vakası ve deney çıktıları.

Bu rapor ve ortak dokümantasyon ayrıca `docs: add core and final delivery reports`
mesajlı commit ile kaydedilmiştir. Yeni push yapılmadı.
Pushlanacak branch `feature/search-core`, PR hedefi `main` olmalıdır.
Main'e push, uzak merge, force push veya branch silme yapılmadı.

## 13. Kalan işler

Çekirdek yazılım, deney ve otomatik entegrasyon işleri tamamlandı.
Teslim işlemi için geliştirme branch'inin pushlanması ve main'e alınacak PR'nin
incelenmesi kaldı; bu çalışmada uzak depoya yazılmadı.
İki geliştiricinin içerik etiketlerini bağımsız biçimde gözden geçirmesi ve
demoyu tarayıcıda son kez görsel kontrol etmesi önerilir.

## 14. Bilinen hatalar veya doğrulanamayan noktalar

Geçen test kapsamı içinde açık çalıştırma hatası yoktur. Tarayıcıda gerçek
görsel/etkileşim denetimi yapılmadı; AppTest ve canlı HTTP kontrolleri kullanıldı.
Bağımsız insan alaka etiketleri ve gerçek kullanıcı davranışı bulunmuyor.
Eski raporda belirtilip depoya eklenmeyen 47 test tekrar çalıştırılmış sayılmadı.
Python 3.11.5/Windows ortamı doğrulandı; diğer işletim sistemi ve Python
sürümleri ayrıca çalıştırılmadı.

Teslim dosyalarında özel anahtar, yaygın GitHub/OpenAI anahtar ve AWS erişim
anahtarı desenleri tarandı; eşleşme bulunmadı. Öğrenci numarası veya kişisel
öğrenci belgesi eklenmedi. Bu sınırlı desen kontrolü kapsamlı güvenlik denetimi değildir.

## 15. Teslim hazırlık durumu

Kütüphane, çalışır yerel Streamlit demo, 150 ürünlük katalog, gerçek çalıştırılmış
deney CSV'si, beş grafik, teknik raporlar ve kurulum talimatları hazırdır.
Akademik sonuçlar sentetik veri/kurallı etiket sınırlamalarıyla sunulmalıdır.
Uzak GitHub teslimi yapılmış değildir; yerel dosyalar teslim için hazırlanmıştır.
