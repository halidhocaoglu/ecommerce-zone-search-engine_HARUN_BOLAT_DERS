"""Teslim kataloğu, gerçek motor ve Streamlit ile uçtan uca kontroller."""

import csv
import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from experiments.comparison import compare_models, load_queries, validate_product_ids
from experiments.evaluation import WEIGHT_MODELS
from experiments.visualization import create_figures, load_comparison
from scripts.build_catalog import build_products, label_queries
from src.search_engine import SearchEngine

ROOT = Path(__file__).resolve().parents[1]


def test_catalog_and_labels_reproducible_and_consistent():
    products = build_products()
    with (ROOT / "data/products.csv").open(encoding="utf-8", newline="") as source:
        actual = list(csv.DictReader(source))
    assert actual == [{k: str(v) for k, v in p.items()} for p in products]
    assert len(products) == 150
    assert len({p["id"] for p in products}) == 150
    assert len({p["category"] for p in products}) == 6
    queries, criteria = label_queries(products)
    assert load_queries(ROOT / "data/queries.json") == queries
    assert json.loads((ROOT / "data/query_criteria.json").read_text(encoding="utf-8")) == criteria
    validate_product_ids(queries, ROOT / "data/products.csv")
    assert queries[0]["relevant_ids"] == list(range(1, 6)) + list(range(26, 31)) + list(range(51, 56)) + list(range(101, 106))
    assert queries[-1]["relevant_ids"] == []


def test_saved_experiment_metrics_match_real_engine():
    results = compare_models(SearchEngine(ROOT / "data/products.csv"), load_queries(ROOT / "data/queries.json"))
    saved = load_comparison(ROOT / "reports/comparison_results.csv")
    # Süre her çalıştırmada değişir; yalnızca kalite metrikleri yeniden üretilebilir.
    pd.testing.assert_frame_equal(results.drop(columns="mean_query_time_ms"), saved.drop(columns="mean_query_time_ms"))


def test_graphs_contain_actual_measurements():
    results = load_comparison(ROOT / "reports/comparison_results.csv")
    figures = create_figures(results)
    assert len(figures) == 5
    for name in ("precision_at_5", "recall_at_10", "estimated_ctr_at_10", "mean_query_time_ms"):
        heights = [bar.get_height() for bar in figures[name].axes[0].patches]
        assert heights == pytest.approx(results[name].tolist())
    for name in figures:
        assert (ROOT / "reports/graphs" / f"{name}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


@pytest.fixture
def ui():
    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    assert not app.exception
    assert not app.error
    return app


def submit(ui, query, **filters):
    ui.text_input(key="query").set_value(query)
    for key, value in filters.items():
        if key == "category":
            ui.selectbox(key=key).select(value)
        else:
            ui.number_input(key=key).set_value(value)
    ui.button[0].click().run(timeout=30)
    assert not ui.exception
    assert not ui.error
    return [item.value for item in ui.subheader if item.value[:1].isdigit()]


def test_real_app_has_analysis_table_five_charts_and_disclosures(ui):
    assert [tab.label for tab in ui.tabs] == ["Ürün Arama", "Deneysel Analiz"]
    assert len(ui.dataframe) == 1
    assert ui.dataframe[0].value["Model"].tolist() == ["A", "B", "C"]
    assert len(ui.get("imgs")) == 5
    assert any("Gerçek kullanıcı tıklama verisi içermez" in item.value for item in ui.info)
    assert any("sentetiktir" in item.value for item in ui.caption)
    assert not ui.button[0].disabled


@pytest.mark.parametrize("query,expected_first", [
    ("apple", "Apple iPhone 15"),
    ("kablosuz kulaklık", "JBL Tune"),
    ("android tablet", "Samsung Galaxy Tab S9"),
])
def test_real_search_flows(ui, query, expected_first):
    titles = submit(ui, query)
    assert len(titles) == 10
    assert expected_first in titles[0]
    assert len(ui.metric) == 30


def test_real_category_price_rating_filters(ui):
    titles = submit(ui, "apple", category="Telefon", min_price=45000.0, max_price=49000.0, min_rating=3.9)
    assert titles == ["1. Apple iPhone 15 — Mavi Paket 3"]
    assert ui.metric[0].value == "48.150,00 TL"
    assert ui.metric[1].value == "3,9 / 5"


def test_real_weight_models_change_ranking(ui):
    first_titles = []
    for model in WEIGHT_MODELS:
        ui.selectbox(key="model").select(model).run(timeout=30)
        first_titles.append(submit(ui, "kablosuz kulaklık")[0])
    assert "JBL Tune" in first_titles[0]
    assert "Samsung Galaxy A55" in first_titles[1]
    assert "JBL Tune" in first_titles[2]


def test_empty_and_unmatched_query(ui):
    assert submit(ui, "buzdolabı") == []
    assert any("uygun ürün bulunamadı" in item.value for item in ui.info)
    titles = submit(ui, "", category="Aksesuar", top_k=2)
    assert len(titles) == 2
    assert "Anker Nano" in titles[0]
    assert [m.value for m in ui.metric if m.label == "Weighted Zone Score"] == ["0,0000", "0,0000"]
