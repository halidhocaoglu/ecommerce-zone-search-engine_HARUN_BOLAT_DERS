"""Karşılaştırma sonuçlarından ekranda ve PNG'de kullanılan beş ortak grafik.

Repo kökünden: python -m experiments.visualization
Girdi: reports/comparison_results.csv; çıktı: reports/graphs/*.png.
Gerçek sonuç dosyası eksikken örnek veri veya teslim grafiği üretilmez.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from math import isfinite
from pathlib import Path
import sys
from threading import RLock

from matplotlib.axes import Axes
from matplotlib.figure import Figure
import pandas as pd

from experiments.comparison import PROJECT_ROOT, QUERY_COUNT, RESULT_COLUMNS
from experiments.evaluation import (
    CTR_POSITION_PROBABILITIES, FIELD_ORDER, MODEL_LABELS, WEIGHT_MODELS,
)


COMPARISON_PATH = PROJECT_ROOT / "reports" / "comparison_results.csv"
GRAPHS_PATH = PROJECT_ROOT / "reports" / "graphs"
PLOT_LOCK = RLock()  # Streamlit oturumları Matplotlib'e aynı anda girmesin.
MODEL_COLORS = ("#2563eb", "#d97706", "#0f766e")
FIELD_LABELS = {"title": "Başlık", "brand": "Marka", "description": "Açıklama", "review": "Yorum"}
PROBABILITY_COLUMNS = (
    "precision_at_5", "precision_at_10", "recall_at_5", "recall_at_10",
    "f1_at_5", "estimated_ctr_at_10",
)


def validate_results(results: pd.DataFrame) -> pd.DataFrame:
    """Sprint 3 şemasını doğrula; girdiyi değiştirmeden A/B/C sırasına getir."""
    if not set(RESULT_COLUMNS).issubset(results.columns):
        raise ValueError("Karşılaştırma CSV'sinde gerekli metrik sütunları eksik.")
    if len(results) != 3 or set(results["model"]) != set(WEIGHT_MODELS):
        raise ValueError("Karşılaştırma A, B ve C modellerini birer kez içermelidir.")
    data = results.loc[:, list(RESULT_COLUMNS)].copy()
    data = data.set_index("model").loc[list(WEIGHT_MODELS)].reset_index()
    if data["model_name"].tolist() != list(MODEL_LABELS.values()):
        raise ValueError("Model adları ortak A/B/C tanımlarıyla uyuşmuyor.")
    numeric_columns = ("query_count", *PROBABILITY_COLUMNS, "mean_query_time_ms")
    for column in numeric_columns:
        try:
            data[column] = pd.to_numeric(data[column], errors="raise")
        except (ValueError, TypeError) as error:
            raise ValueError(f"{column} sütunu sayısal olmalıdır.") from error
        if not all(isfinite(value) for value in data[column]):
            raise ValueError(f"{column} sütunu yalnızca sonlu değerler içermelidir.")
    if not data["query_count"].eq(QUERY_COUNT).all():
        raise ValueError("Her model için 20 sorgunun sonucu gereklidir.")
    for column in PROBABILITY_COLUMNS:
        if not data[column].between(0.0, 1.0).all():
            raise ValueError(f"{column} değerleri 0 ile 1 arasında olmalıdır.")
    if (data["estimated_ctr_at_10"] > sum(CTR_POSITION_PROBABILITIES) + 1e-9).any():
        raise ValueError("Tahmini CTR@10, tek tıklama modelinin üst sınırını aşıyor.")
    if (data["mean_query_time_ms"] < 0.0).any():
        raise ValueError("Ortalama sorgu süresi negatif olamaz.")
    return data


def load_comparison(path: str | Path = COMPARISON_PATH) -> pd.DataFrame:
    """UTF-8 karşılaştırma CSV'sini oku; eksik dosya için veri üretme."""
    return validate_results(pd.read_csv(path, encoding="utf-8-sig"))


def _new_figure(title: str, ylabel: str, note: str) -> tuple[Figure, Axes]:
    # pyplot'un genel figür listesine kayıt yapılmaz; ekran gerektirmeden PNG üretilir.
    figure = Figure(figsize=(8.2, 5.3), layout="constrained", facecolor="white")
    axes = figure.subplots()
    axes.set_title(title, fontsize=14, fontweight="bold", pad=16)
    axes.set_xlabel("Ağırlık modeli", labelpad=10)
    axes.set_ylabel(ylabel, labelpad=10)
    axes.spines[["top", "right"]].set_visible(False)
    axes.set_axisbelow(True)
    axes.grid(axis="y", alpha=0.2)
    figure.supxlabel(note, fontsize=9, color="#374151")
    return figure, axes


def _metric_chart(
    results: pd.DataFrame, column: str, title: str, ylabel: str, note: str,
) -> Figure:
    data = validate_results(results)
    figure, axes = _new_figure(title, ylabel, note)
    labels = [f"{code}\n{MODEL_LABELS[code]}" for code in data["model"]]
    values = data[column].tolist()
    bars = axes.bar(labels, values, color=MODEL_COLORS, width=0.58)
    if column in PROBABILITY_COLUMNS:
        axes.set_ylim(0.0, 1.08)
        value_labels = [f"{value:.3f}".replace(".", ",") for value in values]
    else:
        axes.set_ylim(0.0, max(max(values) * 1.25, 0.001))
        value_labels = [f"{value:.4g}".replace(".", ",") for value in values]
    axes.bar_label(bars, labels=value_labels, padding=5, fontsize=11)
    return figure


def plot_precision_at_5(results: pd.DataFrame) -> Figure:
    """Modellerin ortalama Precision@5 değerleri."""
    return _metric_chart(
        results, "precision_at_5", "Modellere Göre Precision@5",
        "Ortalama kesinlik (0–1)", "İlk 5 sonuçtaki alakalı ürün sayısı / 5.",
    )


def plot_recall_at_10(results: pd.DataFrame) -> Figure:
    """Modellerin ortalama Recall@10 değerleri."""
    return _metric_chart(
        results, "recall_at_10", "Modellere Göre Recall@10",
        "Ortalama duyarlılık (0–1)", "İlk 10 sonuçtaki alakalı ürünler / tüm alakalı ürünler.",
    )


def plot_estimated_ctr_at_10(results: pd.DataFrame) -> Figure:
    """Tek tıklama varsayımıyla alakalı ürüne tahmini tıklanma olasılığı."""
    return _metric_chart(
        results, "estimated_ctr_at_10", "Modellere Göre Tahmini CTR@10",
        "Tahmini tıklanma olasılığı (0–1)",
        "Tek tıklama varsayımı; gerçek kullanıcı tıklama verisi içermez.",
    )


def plot_query_time(results: pd.DataFrame) -> Figure:
    """Yalnızca search() çağrısı için ortalama milisaniye değerleri."""
    return _metric_chart(
        results, "mean_query_time_ms", "Ortalama Sorgu Yanıt Süresi",
        "Ortalama süre (ms)", "Yalnızca arama işlemi ölçülür; birim milisaniyedir (ms).",
    )


def plot_weight_distribution() -> Figure:
    """Ortak modellerin title, brand, description, review ağırlıklarını göster."""
    figure, axes = _new_figure(
        "Modellere Göre Alan Ağırlıkları", "Alan ağırlığı (toplam = 1)",
        "Sıra: başlık, marka, açıklama, yorum. Her modelin toplam ağırlığı 1'dir.",
    )
    labels = [f"{code}\n{MODEL_LABELS[code]}" for code in WEIGHT_MODELS]
    bottom = [0.0] * len(WEIGHT_MODELS)
    colors = ("#2563eb", "#0f766e", "#b45309", "#7c3aed")
    for field, color in zip(FIELD_ORDER, colors, strict=True):
        values = [weights[field] for weights in WEIGHT_MODELS.values()]
        bars = axes.bar(labels, values, bottom=bottom, label=FIELD_LABELS[field], color=color)
        axes.bar_label(
            bars, labels=[f"{value:.0%}" for value in values],
            label_type="center", color="white", fontsize=10,
        )
        bottom = [total + value for total, value in zip(bottom, values, strict=True)]
    axes.set_ylim(0.0, 1.22)
    axes.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    axes.legend(loc="upper center", ncols=4, frameon=False)
    return figure


def create_figures(results: pd.DataFrame) -> dict[str, Figure]:
    """Ekran ve dosya çıktısı için aynı beş Figure nesnesini oluştur."""
    with PLOT_LOCK:
        return {
            "precision_at_5": plot_precision_at_5(results),
            "recall_at_10": plot_recall_at_10(results),
            "estimated_ctr_at_10": plot_estimated_ctr_at_10(results),
            "mean_query_time_ms": plot_query_time(results),
            "weight_distribution": plot_weight_distribution(),
        }


def save_graphs(
    results: pd.DataFrame, output_dir: str | Path = GRAPHS_PATH,
) -> dict[str, Path]:
    """Aynı figürleri 200 DPI PNG olarak kaydet; geçersiz veride klasör oluşturma."""
    with PLOT_LOCK:
        figures = create_figures(results)
        directory = Path(output_dir).resolve()
        directory.mkdir(parents=True, exist_ok=True)
        paths: dict[str, Path] = {}
        for name, figure in figures.items():
            paths[name] = directory / f"{name}.png"
            figure.savefig(paths[name], dpi=200, bbox_inches="tight", facecolor="white")
        return paths


def main(argv: Sequence[str] | None = None) -> int:
    """Gerçek deney CSV'si hazırsa beş teslim PNG'sini üret."""
    parser = argparse.ArgumentParser(description="A/B/C karşılaştırmasından beş PNG grafik üret")
    parser.add_argument("--input", type=Path, default=COMPARISON_PATH)
    parser.add_argument("--output-dir", type=Path, default=GRAPHS_PATH)
    args = parser.parse_args(argv)
    try:
        results = load_comparison(args.input)
        paths = save_graphs(results, args.output_dir)
    except FileNotFoundError:
        print(
            f"Grafikler üretilmedi. Karşılaştırma CSV'si bulunamadı: {args.input}\n"
            "Önce python -m experiments.comparison komutunu çalıştırın.", file=sys.stderr,
        )
        return 2
    except Exception as error:
        print(f"Grafikler üretilemedi: {error}", file=sys.stderr)
        return 1
    for path in paths.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
