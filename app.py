"""Türkçe ürün arama ve deneysel analiz ekranı.

Başlatma: python -m streamlit run app.py
Üretim girişi yalnızca proje içindeki data/products.csv dosyasıdır.
Arama, filtreleme ve sıralama tamamen ortak SearchEngine'e aittir.
"""

from __future__ import annotations

import csv
from math import isclose, isfinite
from pathlib import Path
from typing import Any, Protocol

import streamlit as st

from experiments.evaluation import FIELD_ORDER, MODEL_LABELS, WEIGHT_MODELS


PRODUCTS_PATH = Path(__file__).resolve().parent / "data" / "products.csv"
COMPARISON_PATH = Path(__file__).resolve().parent / "reports" / "comparison_results.csv"
ZONE_LABELS = {
    "title": "Başlık",
    "brand": "Marka",
    "description": "Açıklama",
    "review": "Yorum",
}


class SearchBackend(Protocol):
    """Arayüzün ortak motordan beklediği arama sözleşmesi."""

    def search(
        self,
        *,
        query: str,
        weights: dict[str, float],
        category: str | None,
        min_price: float | None,
        max_price: float | None,
        min_rating: float | None,
        top_k: int,
    ) -> list[dict[str, Any]]: ...


def _search_engine_class() -> type[SearchBackend]:
    """Motor eksikken bile ekranın açılabilmesi için içe aktarımı ertele."""
    from src.search_engine import SearchEngine

    return SearchEngine


@st.cache_resource(show_spinner=False)
def load_engine(csv_path: str, modified_ns: int) -> SearchBackend:
    """Motoru önbellekle; dosyanın değişme zamanı önbellek anahtarına dahildir."""
    return _search_engine_class()(csv_path)


@st.cache_data(show_spinner=False)
def load_categories(csv_path: str, modified_ns: int) -> list[str]:
    """UTF-8 CSV'deki benzersiz kategorileri oku; UTF-8 BOM da desteklenir."""
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames or "category" not in reader.fieldnames:
            raise ValueError("Ürün CSV'sinde category sütunu bulunamadı.")
        # Değeri değiştirmeden motora ilet; yalnızca boş kategorileri dışla.
        categories = {
            row["category"]
            for row in reader
            if row.get("category") and row["category"].strip()
        }
    return sorted(categories)


def _load_dependencies(products_path: Path) -> tuple[SearchBackend | None, list[str]]:
    """Eksik motor/veriyi Türkçe açıkla; test verisine otomatik geçiş yapma."""
    engine_available = True
    try:
        _search_engine_class()
    except ImportError as error:
        engine_available = False
        st.error(
            "Arama motoru yüklenemedi. src/search_engine.py dosyasını ve "
            "motorun bağımlılıklarını kontrol edin."
        )
        st.caption(f"Ayrıntı: {error}")

    try:
        modified_ns = products_path.stat().st_mtime_ns
        categories = load_categories(str(products_path), modified_ns)
    except FileNotFoundError:
        st.error("Ürün verisi bulunamadı. data/products.csv dosyası gereklidir.")
        return None, []
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        st.error(f"Ürün CSV'si okunamadı: {error}")
        return None, []

    if not engine_available:
        return None, categories
    try:
        return load_engine(str(products_path), modified_ns), categories
    except Exception as error:
        st.error(f"Arama motoru başlatılamadı: {error}")
        return None, categories


def validate_search(
    weights: dict[str, float],
    min_price: float | None,
    max_price: float | None,
) -> list[str]:
    """Arama öncesi fiyat aralığını ve alan ağırlıklarını doğrula."""
    errors: list[str] = []
    if min_price is not None and max_price is not None and min_price > max_price:
        errors.append("Minimum fiyat, maksimum fiyattan büyük olamaz.")
    if any(not isfinite(weight) for weight in weights.values()):
        errors.append("Ağırlıklar sonlu sayılar olmalıdır.")
    elif any(weight < 0 for weight in weights.values()):
        errors.append("Ağırlıklar negatif olamaz.")
    elif not isclose(sum(weights.values()), 1.0, rel_tol=0.0, abs_tol=1e-6):
        errors.append("Ağırlıkların toplamı 1 olmalıdır.")
    return errors


def _format_number(value: float, decimals: int) -> str:
    """Sistem yerel ayarından bağımsız Türkçe sayı gösterimi."""
    return f"{value:,.{decimals}f}".translate(str.maketrans({",": ".", ".": ","}))


def render_results(results: list[dict[str, Any]]) -> None:
    """Motorun sonuçlarını, verilen sırayı değiştirmeden göster."""
    st.subheader("Arama sonuçları")
    st.caption(f"Dönen sonuç sayısı: {len(results)}")
    if not results:
        st.info("Aramanıza ve seçtiğiniz filtrelere uygun ürün bulunamadı.")
        return

    for rank, product in enumerate(results, start=1):
        with st.container(border=True):
            st.subheader(f"{rank}. {product['title']}")
            st.text(f"Marka: {product['brand']}")
            st.text(f"Açıklama: {product['description']}")
            price_column, rating_column, score_column = st.columns(3)
            price_column.metric("Fiyat", f"{_format_number(product['price'], 2)} TL")
            rating_column.metric("Puan", f"{_format_number(product['rating'], 1)} / 5")
            score_column.metric("Weighted Zone Score", _format_number(product["score"], 4))
            zones = product["matched_zones"]
            if isinstance(zones, str):
                zones = [zones]
            labels = ", ".join(ZONE_LABELS.get(zone, zone) for zone in zones)
            st.text(f"Eşleşen bölgeler: {labels or 'Eşleşme yok'}")


def _render_search_tab(products_path: Path) -> None:
    engine, categories = _load_dependencies(products_path)

    model = st.selectbox(
        "Ağırlık modeli",
        options=list(WEIGHT_MODELS),
        format_func=lambda code: f"{code} — {MODEL_LABELS[code]}",
        key="model",
    )
    custom = st.checkbox("Özel ağırlık kullan", key="custom_weights")

    with st.form("product_search"):
        query = st.text_input(
            "Arama sorgusu",
            placeholder="Örneğin: kablosuz kulaklık",
            help="Boş sorguyla yalnızca filtrelere göre ürün arayabilirsiniz.",
            key="query",
        )
        category_column, limit_column = st.columns([2, 1])
        category = category_column.selectbox(
            "Kategori",
            options=[None, *categories],
            format_func=lambda value: "Tüm kategoriler" if value is None else value,
            key="category",
        )
        top_k = limit_column.number_input(
            "Sonuç limiti", min_value=1, max_value=100, value=10, step=1, key="top_k"
        )
        minimum_column, maximum_column, rating_column = st.columns(3)
        min_price = minimum_column.number_input(
            "Minimum fiyat (TL)", min_value=0.0, value=None,
            step=10.0, format="%.2f", placeholder="Alt sınır yok", key="min_price",
        )
        max_price = maximum_column.number_input(
            "Maksimum fiyat (TL)", min_value=0.0, value=None,
            step=10.0, format="%.2f", placeholder="Üst sınır yok", key="max_price",
        )
        min_rating = rating_column.number_input(
            "Minimum puan", min_value=0.0, max_value=5.0, value=None,
            step=0.1, format="%.1f", placeholder="Puan sınırı yok", key="min_rating",
        )

        st.subheader("Alan ağırlıkları")
        st.caption("Özel ağırlıkların toplamı 1 olmalıdır.")
        weights: dict[str, float] = {}
        for column, field in zip(st.columns(4), FIELD_ORDER, strict=True):
            weights[field] = column.number_input(
                f"{ZONE_LABELS[field]} ağırlığı",
                value=WEIGHT_MODELS[model][field], step=0.05, format="%.2f",
                disabled=not custom,
                # Özel girişler, hazır modelin gösterilen değerlerini değiştirmesin.
                key=f"{'weight' if custom else 'preset'}_{model}_{field}",
            )
        if not custom:
            weights = dict(WEIGHT_MODELS[model])
        submitted = st.form_submit_button(
            "Ara", type="primary", disabled=engine is None,
        )

    if not submitted:
        if engine is not None:
            st.info("Sorgu ve filtreleri belirleyip Ara düğmesine basın.")
        return

    errors = validate_search(weights, min_price, max_price)
    if errors:
        for error in errors:
            st.error(error)
        return
    if engine is None:
        return

    try:
        with st.spinner("Ürünler aranıyor…"):
            results = engine.search(
                query=query,
                weights=weights,
                category=category,
                min_price=min_price,
                max_price=max_price,
                min_rating=min_rating,
                top_k=top_k,
            )
    except Exception as error:
        st.error(f"Arama tamamlanamadı: {error}")
        return
    render_results(results)


def _render_analysis_tab(comparison_path: Path) -> None:
    """Kaydedilmiş gerçek deneyi göster; eksik veriyi örnek sonuçla doldurma."""
    st.subheader("Model karşılaştırması")
    st.info(
        "Tahmini CTR@10, tek tıklama varsayımına dayalı bir simülasyon tahminidir. "
        "Gerçek kullanıcı tıklama verisi içermez."
    )
    if not comparison_path.is_file():
        st.warning(
            "Gerçek karşılaştırma sonucu henüz bulunmuyor. "
            "Önce etiketli 20 sorgu ile karşılaştırma deneyini çalıştırın."
        )
        st.caption("Beklenen dosya: reports/comparison_results.csv")
        st.code("python -m experiments.comparison", language="bash")
        return

    try:
        from experiments.visualization import PLOT_LOCK, create_figures, load_comparison

        results = load_comparison(comparison_path)
    except (ImportError, OSError, UnicodeError, ValueError) as error:
        st.error(f"Deneysel analiz verisi yüklenemedi: {error}")
        return

    column_labels = {
        "model": "Model", "model_name": "Model adı", "query_count": "Sorgu sayısı",
        "precision_at_5": "Precision@5", "precision_at_10": "Precision@10",
        "recall_at_5": "Recall@5", "recall_at_10": "Recall@10", "f1_at_5": "F1@5",
        "estimated_ctr_at_10": "Tahmini CTR@10",
        "mean_query_time_ms": "Ortalama sorgu süresi (ms)",
    }
    st.dataframe(results.rename(columns=column_labels), hide_index=True, width="stretch")
    st.caption("Her model aynı 20 sorguyla değerlendirilmiştir. Süre birimi milisaniyedir (ms).")
    with PLOT_LOCK:
        figures = create_figures(results)
        for names in (
            ("precision_at_5", "recall_at_10"),
            ("estimated_ctr_at_10", "mean_query_time_ms"),
        ):
            for column, name in zip(st.columns(2), names, strict=True):
                column.pyplot(figures[name], width="stretch")
        st.pyplot(figures["weight_distribution"], width="stretch")


def main(
    products_path: Path = PRODUCTS_PATH, comparison_path: Path = COMPARISON_PATH,
) -> None:
    """Ekranı kur; farklı dosya yolu yalnızca açık test enjeksiyonu içindir."""
    st.set_page_config(page_title="Çok Alanlı Ürün Arama", page_icon="🔎", layout="wide")
    st.title("Çok Alanlı E-Ticaret Ürün Arama Motoru")
    st.caption(
        "Demo kataloğu sentetiktir: fiyatlar, teknik özellikler ve yorumlar "
        "güncel piyasa verisi değildir. Deney etiketleri ürün içeriğine dayalı "
        "kurallarla hazırlanmıştır; bağımsız insan değerlendirmesi yapılmamıştır."
    )
    search_tab, analysis_tab = st.tabs(["Ürün Arama", "Deneysel Analiz"])
    with search_tab:
        _render_search_tab(products_path)
    with analysis_tab:
        _render_analysis_tab(comparison_path)


if __name__ == "__main__":
    main()
