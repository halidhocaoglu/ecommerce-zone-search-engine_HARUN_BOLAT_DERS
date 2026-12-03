"""Kontrollü küçük katalog ile çekirdek algoritma ve API regresyon testleri."""

import csv
from copy import deepcopy
from math import inf, nan

import pytest

from src.preprocessing import tokenize
from src.scoring import DEFAULT_WEIGHTS, validate_weights
from src.search_engine import PRODUCT_FIELDS, SearchEngine
from src.zone_index import ZoneIndex


@pytest.fixture
def rows():
    return [
        dict(id=3, title="Apple telefon", brand="Apple", description="128 GB cihaz", review="Kamera iyi", category="Telefon", price=300.0, rating=4.7),
        dict(id=1, title="Telefon", brand="Acme", description="Kablosuz bağlantı", review="Apple yerine aldım", category="Telefon", price=100.0, rating=3.0),
        dict(id=2, title="Apple kulaklık", brand="Apple", description="Kablosuz kulaklık", review="Ses iyi", category="Kulaklık", price=200.0, rating=4.5),
        dict(id=4, title="Telefonluk", brand="Acme", description="Masa standı", review="", category="Aksesuar", price=0.0, rating=0.0),
        dict(id=5, title="Apple", brand="Acme", description="Apple apple", review="Apple", category="Tablet", price=250.0, rating=5.0),
    ]


@pytest.fixture
def write_csv(tmp_path):
    def write(rows, fields=PRODUCT_FIELDS, encoding="utf-8"):
        path = tmp_path / "products.csv"
        with path.open("w", encoding=encoding, newline="") as target:
            writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        return path
    return write


@pytest.fixture
def engine(rows, write_csv):
    return SearchEngine(write_csv(rows))


def test_csv_loading_preserves_fields_and_types(engine):
    product = engine.search("", top_k=1)[0]
    assert set(product) == {*PRODUCT_FIELDS, "score", "matched_zones"}
    assert type(product["id"]) is int
    assert type(product["price"]) is float
    assert type(product["rating"]) is float
    assert type(product["score"]) is float
    assert isinstance(product["matched_zones"], list)


def test_csv_bom_supported(rows, write_csv):
    assert SearchEngine(write_csv(rows, encoding="utf-8-sig")).index_stats["product_count"] == 5


@pytest.mark.parametrize("field", PRODUCT_FIELDS)
def test_required_columns(rows, write_csv, field):
    with pytest.raises(ValueError, match="sütun"):
        SearchEngine(write_csv(rows, fields=[f for f in PRODUCT_FIELDS if f != field]))


@pytest.mark.parametrize("field,value", [
    ("id", "1.5"), ("id", "1.0"), ("id", ""), ("price", "oops"),
    ("price", ""), ("price", -1), ("price", nan), ("price", inf),
    ("rating", -1), ("rating", 5.1), ("rating", nan), ("rating", ""),
])
def test_invalid_catalog_values(rows, write_csv, field, value):
    rows[0][field] = value
    with pytest.raises(ValueError, match=field):
        SearchEngine(write_csv(rows))


def test_duplicate_id_rejected(rows, write_csv):
    rows[1]["id"] = rows[0]["id"]
    with pytest.raises(ValueError, match="benzersiz"):
        SearchEngine(write_csv(rows))


def test_missing_text_safely_becomes_empty(rows, write_csv):
    for field in ("title", "brand", "description", "review", "category"):
        rows[0][field] = None
    result = SearchEngine(write_csv(rows)).search("", top_k=5)
    assert next(p for p in result if p["id"] == 3)["title"] == ""


def test_malformed_csv_row_rejected(tmp_path):
    path = tmp_path / "broken.csv"
    path.write_text(",".join(PRODUCT_FIELDS) + "\n1,only title\n", encoding="utf-8")
    with pytest.raises(ValueError, match="sütun sayısı"):
        SearchEngine(path)


def test_duplicate_csv_headers_rejected(rows, write_csv):
    with pytest.raises(ValueError, match="Tekrarlanan"):
        SearchEngine(write_csv(rows, fields=(*PRODUCT_FIELDS, "title")))


def test_empty_catalog_is_valid(write_csv):
    assert SearchEngine(write_csv([])).search("apple") == []


def test_missing_file_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        SearchEngine(tmp_path / "missing.csv")


def test_unicode_tokenization_and_punctuation():
    assert tokenize("  Apple, telefon! USB-C_128 GB\n ") == ["apple", "telefon", "usb", "c", "128", "gb"]


def test_turkish_i_and_canonical_unicode():
    assert tokenize("IŞIK İZMİR KULAKLIK") == ["ışık", "izmir", "kulaklık"]
    assert tokenize("I\u0307zmir") == tokenize("İzmir")
    assert tokenize("Ａpple") == tokenize("Apple")


@pytest.mark.parametrize("text", [None, "", "  ", "?!_"])
def test_empty_tokens(text):
    assert tokenize(text) == []


def test_query_and_documents_share_turkish_normalization(rows, write_csv):
    rows[0]["title"] = "IŞIK İZMİR"
    assert SearchEngine(write_csv(rows)).search("ışık izmir")[0]["id"] == 3


def test_exact_token_matching_not_substrings(engine):
    assert {p["id"] for p in engine.search("telefon")} == {1, 3}
    assert engine.search("app") == []


def test_zone_postings_deduplicate_documents(rows):
    index = ZoneIndex(rows)
    assert index.postings["title"]["apple"] == {2, 3, 5}
    assert index.postings["brand"]["apple"] == {2, 3}
    assert index.postings["description"]["apple"] == {5}
    assert index.match_counts({"apple"})[5] == {"title": 1, "description": 1, "review": 1}


def test_single_zone_match(engine):
    result = engine.search("kamera")
    assert len(result) == 1
    assert result[0]["score"] == pytest.approx(0.1)
    assert result[0]["matched_zones"] == ["review"]


def test_multiple_zones_and_manual_score(engine):
    result = engine.search("apple")
    assert [p["id"] for p in result] == [2, 3, 5, 1]
    assert result[0]["score"] == pytest.approx(0.7)
    assert result[0]["matched_zones"] == ["title", "brand"]


def test_multiterm_coverage_uses_unique_query_terms(engine):
    results = {p["id"]: p for p in engine.search("apple telefon apple")}
    assert results[3]["score"] == pytest.approx(0.4 + 0.3 / 2)
    assert results[2]["score"] == pytest.approx(0.4 / 2 + 0.3 / 2)
    assert results[1]["score"] == pytest.approx(0.4 / 2 + 0.1 / 2)


def test_unknown_term_remains_in_coverage_denominator(engine):
    assert engine.search("apple unknown")[0]["score"] == pytest.approx(0.35)


def test_custom_weights_change_order(engine):
    weights = dict(title=.25, brand=.25, description=.25, review=.25)
    assert engine.search("apple", weights=weights)[0]["id"] == 5


def test_zero_weight_match_is_retained_and_reported(engine):
    result = engine.search("kamera", weights=dict(title=1, brand=0, description=0, review=0))
    assert result[0]["score"] == 0
    assert result[0]["matched_zones"] == ["review"]


@pytest.mark.parametrize("weights", [
    {}, {"title": 1}, {**DEFAULT_WEIGHTS, "other": 0},
    {**DEFAULT_WEIGHTS, "title": -.1}, {**DEFAULT_WEIGHTS, "title": nan},
    {**DEFAULT_WEIGHTS, "title": inf}, {**DEFAULT_WEIGHTS, "title": "0.4"},
    {**DEFAULT_WEIGHTS, "title": True}, {**DEFAULT_WEIGHTS, "title": .5}, [],
])
def test_invalid_weights(engine, weights):
    with pytest.raises(ValueError):
        engine.search("", weights=weights)


def test_weight_sum_tolerance_and_score_range(rows, write_csv):
    for zone in ("title", "brand", "description", "review"):
        rows[0][zone] = "apple"
    e = SearchEngine(write_csv(rows))
    weights = {**DEFAULT_WEIGHTS, "title": .4000001}
    assert validate_weights(weights) == weights
    assert e.search("apple", weights=weights)[0]["score"] == 1.0


def test_category_filter(engine):
    assert [p["id"] for p in engine.search("apple", category="Kulaklık")] == [2]
    assert engine.search("apple", category="Bilinmeyen") == []


def test_price_bounds_inclusive(engine):
    assert {p["id"] for p in engine.search("apple", min_price=100, max_price=200)} == {1, 2}
    assert [p["id"] for p in engine.search("", min_price=0, max_price=0)] == [4]


def test_min_rating_inclusive(engine):
    assert {p["id"] for p in engine.search("apple", min_rating=4.7)} == {3, 5}


def test_combined_filters(engine):
    result = engine.search("apple", category="Telefon", min_price=150, max_price=300, min_rating=4.7)
    assert [p["id"] for p in result] == [3]


def test_filters_before_top_k(engine):
    # ID 1 has lower score but is the only affordable phone.
    assert engine.search("apple", category="Telefon", max_price=100, top_k=1)[0]["id"] == 1


def test_top_k_and_id_tie_break(engine):
    assert [p["id"] for p in engine.search("apple", top_k=2)] == [2, 3]


@pytest.mark.parametrize("top_k", [0, -1, 1.5, True, "2", None])
def test_invalid_top_k(engine, top_k):
    with pytest.raises(ValueError, match="top_k"):
        engine.search("apple", top_k=top_k)


@pytest.mark.parametrize("query", ["", "   ", "!?_"])
def test_empty_query_is_filtered_zero_score_browse(engine, query):
    result = engine.search(query, category="Telefon")
    assert [p["id"] for p in result] == [1, 3]
    assert all(p["score"] == 0.0 and p["matched_zones"] == [] for p in result)


def test_no_result_query(engine):
    assert engine.search("buzdolabı") == []


@pytest.mark.parametrize("kwargs", [
    {"min_price": -1}, {"max_price": -1}, {"min_price": 2, "max_price": 1},
    {"min_rating": -1}, {"min_rating": 5.1}, {"min_rating": nan},
    {"max_price": inf}, {"min_price": "1"}, {"min_price": True}, {"category": []},
])
def test_invalid_filters_even_when_query_unmatched(engine, kwargs):
    with pytest.raises(ValueError):
        engine.search("notfound", **kwargs)


def test_invalid_query(engine):
    with pytest.raises(ValueError, match="query"):
        engine.search(None)


def test_repeated_searches_do_not_mutate_state(engine):
    index_before = deepcopy(engine._index.postings)
    products_before = deepcopy(engine._products)
    expected = engine.search("apple")
    for _ in range(3):
        assert engine.search("apple") == expected
    expected[0]["title"] = "changed"
    expected[0]["matched_zones"].clear()
    assert engine._index.postings == index_before
    assert engine._products == products_before
    assert engine.search("apple")[0]["matched_zones"] == ["title", "brand"]


def test_queries_do_not_retokenize_catalog(engine, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("İndeks arama sırasında yeniden oluşturulamaz.")
    monkeypatch.setattr("src.zone_index.tokenize", forbidden)
    assert engine.search("apple")
    assert engine.search("telefon")


def test_nonempty_search_does_not_scan_all_products(engine):
    class NoScan(dict):
        def __iter__(self):
            pytest.fail("Boş olmayan sorgu tüm ürünleri taramamalı.")
        def items(self):
            pytest.fail("Tüm ürünleri tarama.")
        def values(self):
            pytest.fail("Tüm ürünleri tarama.")
    engine._products = NoScan(engine._products)
    assert engine.search("kamera")[0]["id"] == 3


def test_index_stats_are_independent_copies(engine):
    stats = engine.index_stats
    stats["zones"]["title"]["unique_terms"] = -1
    assert engine.index_stats["zones"]["title"]["unique_terms"] > 0
