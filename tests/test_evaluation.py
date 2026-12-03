"""Sprint 1 metrikleri ve Sprint 3 deney karşılaştırması.

Mock motor ve geçici etiketler yalnızca test içindir; teslim verisine yazılmaz.
"""

from collections.abc import Callable
import json
from math import inf, nan
from pathlib import Path
import sys
from types import ModuleType
from unittest.mock import Mock

import pandas as pd
import pytest

from experiments import comparison
from experiments.evaluation import (
    CTR_POSITION_PROBABILITIES,
    FIELD_ORDER,
    MODEL_LABELS,
    WEIGHT_MODELS,
    estimated_ctr,
    f1_score,
    precision_at_k,
    recall_at_k,
)


@pytest.mark.parametrize("k", [5, 10])
def test_full_relevance_at_experiment_cutoffs(k: int) -> None:
    ranked = list(range(1, 11))
    assert precision_at_k(ranked, set(ranked[:k]), k) == 1.0
    assert recall_at_k(ranked, set(ranked[:k]), k) == 1.0


@pytest.mark.parametrize(
    ("k", "expected_precision", "expected_recall"),
    [(5, 2 / 5, 2 / 4), (10, 3 / 10, 3 / 4)],
)
def test_partial_relevance_uses_requested_denominators(
    k: int, expected_precision: float, expected_recall: float
) -> None:
    ranked = list(range(1, 11))
    relevant = {1, 3, 8, 99}  # 99, sonuçlarda bulunmasa da recall paydasındadır.
    assert precision_at_k(ranked, relevant, k) == pytest.approx(expected_precision)
    assert recall_at_k(ranked, relevant, k) == pytest.approx(expected_recall)


@pytest.mark.parametrize("metric", [precision_at_k, recall_at_k, estimated_ctr])
@pytest.mark.parametrize(
    ("ranked", "relevant"),
    [([1, 2], [3, 4]), ([], [1]), ([1, 2], []), ([], [])],
    ids=["zero-relevance", "empty-results", "empty-relevance", "both-empty"],
)
def test_no_relevant_hits_returns_zero(
    metric: Callable[..., float], ranked: list[int], relevant: list[int]
) -> None:
    assert metric(ranked, relevant, k=5) == 0.0


@pytest.mark.parametrize("k", [5, 10])
def test_fewer_results_than_k_keeps_k_as_precision_denominator(k: int) -> None:
    assert precision_at_k(["p1", "p2"], ["p1", "p2"], k) == pytest.approx(2 / k)
    assert recall_at_k(["p1", "p2"], ["p1", "p2"], k) == 1.0
    assert estimated_ctr(["p1", "p2"], ["p1", "p2"], k) == pytest.approx(0.48)


def test_relevant_product_just_after_cutoff_does_not_count() -> None:
    ranked = list(range(1, 7))
    assert precision_at_k(ranked, {6}, k=5) == 0.0
    assert recall_at_k(ranked, {6}, k=5) == 0.0
    assert estimated_ctr(ranked, {6}, k=5) == 0.0


def test_repeated_ids_count_once_without_shifting_ranks() -> None:
    ranked = ["p1", "p1", "p2", "p3", "p3"]
    relevant = ["p1", "p1", "p3", "missing"]
    assert precision_at_k(ranked, relevant, k=5) == pytest.approx(2 / 5)
    assert recall_at_k(ranked, relevant, k=5) == pytest.approx(2 / 3)
    assert estimated_ctr(ranked, relevant, k=5) == pytest.approx(0.30 + 0.08)


def test_tuple_rankings_and_iterable_relevance_are_supported() -> None:
    ranked = ("p1", "p2", "p3")
    assert precision_at_k(ranked, iter(["p1", "p3"]), k=5) == pytest.approx(0.4)
    assert recall_at_k(ranked, iter(["p1", "p3"]), k=5) == 1.0
    assert estimated_ctr(ranked, iter(["p1", "p3"]), k=10) == pytest.approx(0.42)


@pytest.mark.parametrize("metric", [precision_at_k, recall_at_k, estimated_ctr])
@pytest.mark.parametrize("ranked, relevant", [([1], [1]), ([], [])])
@pytest.mark.parametrize("k", [0, -1, -10])
def test_non_positive_k_is_invalid_even_for_empty_inputs(
    metric: Callable[..., float], ranked: list[int], relevant: list[int], k: int
) -> None:
    with pytest.raises(ValueError, match="k"):
        metric(ranked, relevant, k=k)


@pytest.mark.parametrize("metric", [precision_at_k, recall_at_k, estimated_ctr])
@pytest.mark.parametrize("k", [1.0, "5", None, True, False])
def test_non_integer_k_is_invalid(metric: Callable[..., float], k: object) -> None:
    with pytest.raises(TypeError, match="k"):
        metric([1], {1}, k=k)


@pytest.mark.parametrize(
    ("precision", "recall", "expected"),
    [
        (1.0, 1.0, 1.0),
        (0.5, 0.25, 1 / 3),
        (0.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (1.0, 0.0, 0.0),
    ],
)
def test_f1_harmonic_mean_and_zero_denominators(
    precision: float, recall: float, expected: float
) -> None:
    assert f1_score(precision, recall) == pytest.approx(expected)


def test_f1_at_5_uses_precision_and_recall_at_5() -> None:
    ranked = list(range(1, 11))
    relevant = {1, 3, 8, 99}
    precision = precision_at_k(ranked, relevant, k=5)  # 2/5
    recall = recall_at_k(ranked, relevant, k=5)  # 2/4
    assert f1_score(precision, recall) == pytest.approx(4 / 9)


@pytest.mark.parametrize("invalid", [-0.1, 1.1, inf, -inf, nan])
def test_f1_rejects_scores_outside_unit_interval(invalid: float) -> None:
    with pytest.raises(ValueError):
        f1_score(invalid, 0.5)
    with pytest.raises(ValueError):
        f1_score(0.5, invalid)


@pytest.mark.parametrize(
    ("rank", "expected"),
    [
        (1, 0.30),
        (2, 0.18),
        (3, 0.12),
        (4, 0.08),
        (5, 0.06),
        (6, 0.04),
        (7, 0.03),
        (8, 0.02),
        (9, 0.015),
        (10, 0.01),
    ],
)
def test_ctr_probability_at_each_position(rank: int, expected: float) -> None:
    assert estimated_ctr(list(range(1, 11)), {rank}, k=10) == pytest.approx(expected)


def test_ctr_rewards_an_earlier_relevant_result() -> None:
    assert estimated_ctr(["hit", "miss"], {"hit"}) == pytest.approx(0.30)
    assert estimated_ctr(["miss", "hit"], {"hit"}) == pytest.approx(0.18)


def test_ctr_sums_only_relevant_probabilities() -> None:
    assert estimated_ctr(list(range(1, 11)), {1, 3, 10, 99}) == pytest.approx(0.43)


def test_ctr_respects_cutoff_and_defaults_to_ten() -> None:
    ranked = list(range(1, 11))
    assert estimated_ctr(ranked, {1, 10}, k=5) == pytest.approx(0.30)
    assert estimated_ctr(ranked, {1, 10}) == pytest.approx(0.31)
    assert estimated_ctr(ranked, {1, 10}) == estimated_ctr(ranked, {1, 10}, k=10)


def test_ctr_never_extrapolates_probabilities_beyond_tenth_position() -> None:
    ranked = list(range(1, 13))
    assert estimated_ctr(ranked, {11, 12}, k=12) == 0.0
    assert estimated_ctr(ranked, set(ranked), k=12) == pytest.approx(0.855)


def test_ctr_single_click_probability_leaves_a_no_click_outcome() -> None:
    ranked = list(range(1, 11))
    assert len(CTR_POSITION_PROBABILITIES) == 10
    assert estimated_ctr(ranked, set(ranked)) == pytest.approx(0.855)
    assert 1.0 - estimated_ctr(ranked, set(ranked)) == pytest.approx(0.145)


@pytest.mark.parametrize(
    ("model", "label", "expected"),
    [
        ("A", "Standart", (0.40, 0.30, 0.20, 0.10)),
        ("B", "Eşit", (0.25, 0.25, 0.25, 0.25)),
        ("C", "Başlık odaklı", (0.60, 0.20, 0.15, 0.05)),
    ],
)
def test_shared_models_have_expected_labels_order_and_weights(
    model: str, label: str, expected: tuple[float, ...]
) -> None:
    assert FIELD_ORDER == ("title", "brand", "description", "review")
    assert tuple(WEIGHT_MODELS[model]) == FIELD_ORDER
    assert tuple(WEIGHT_MODELS[model].values()) == pytest.approx(expected)
    assert sum(WEIGHT_MODELS[model].values()) == pytest.approx(1.0)
    assert MODEL_LABELS[model] == label


def test_shared_models_contain_exactly_a_b_c() -> None:
    assert tuple(WEIGHT_MODELS) == ("A", "B", "C")
    assert tuple(MODEL_LABELS) == ("A", "B", "C")


def test_interface_can_edit_a_copy_without_changing_shared_weights() -> None:
    editable_weights = dict(WEIGHT_MODELS["A"])
    editable_weights["title"] = 0.9
    assert WEIGHT_MODELS["A"]["title"] == 0.4
    with pytest.raises(TypeError):
        WEIGHT_MODELS["A"]["title"] = 0.9
    with pytest.raises(TypeError):
        WEIGHT_MODELS["A"] = editable_weights


@pytest.fixture
def labeled_queries() -> list[comparison.LabeledQuery]:
    """Gerçek sorgu setinden bağımsız, yalnızca testte kullanılan 20 kayıt."""
    return [
        {"query_id": number, "query": f"test sorgusu {number} özellik", "relevant_ids": [1, 3]}
        for number in range(1, 21)
    ]


@pytest.fixture
def mock_search_engine() -> Mock:
    engine = Mock(name="SearchEngine", spec=["search"])
    rankings = {"A": [1, 2, 3], "B": [2, 4, 1], "C": [3, 1]}

    def search(*, weights: dict[str, float], **filters: object) -> list[dict[str, int]]:
        model = next(code for code in WEIGHT_MODELS if dict(WEIGHT_MODELS[code]) == weights)
        # Karşılaştırmanın kullandığı tek sonuç alanı ürün kimliğidir.
        return [{"id": product_id} for product_id in rankings[model]]

    engine.search.side_effect = search
    return engine


@pytest.fixture
def mock_engine_module(monkeypatch: pytest.MonkeyPatch, mock_search_engine: Mock) -> Mock:
    package = ModuleType("src")
    package.__path__ = []
    module = ModuleType("src.search_engine")
    constructor = Mock(name="SearchEngine", return_value=mock_search_engine)
    module.SearchEngine = constructor
    monkeypatch.setitem(sys.modules, "src", package)
    monkeypatch.setitem(sys.modules, "src.search_engine", module)
    return constructor


@pytest.fixture
def experiment_inputs(
    tmp_path: Path, labeled_queries: list[comparison.LabeledQuery],
) -> tuple[Path, Path]:
    products = tmp_path / "fixture-products.csv"
    products.write_text(
        "id,title,brand,description,review,category,price,rating\n"
        + "".join(f"{number},Test ürünü,Test marka,Açıklama,Yorum,Test,100.0,4.0\n"
                  for number in range(1, 5)),
        encoding="utf-8",
    )
    queries = tmp_path / "fixture-queries.json"
    queries.write_text(json.dumps(labeled_queries, ensure_ascii=False), encoding="utf-8")
    return products, queries


def test_comparison_runs_all_models_with_identical_queries_and_known_metrics(
    labeled_queries: list[comparison.LabeledQuery], mock_search_engine: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Gerçek beklemeye gerek olmadan, her search çağrısı tam 2 ms sürmüş olsun.
    clock = Mock(side_effect=[value for _ in range(60) for value in (0.0, 0.002)])
    monkeypatch.setattr(comparison, "perf_counter", clock)
    results = comparison.compare_models(mock_search_engine, labeled_queries)
    assert isinstance(results, pd.DataFrame)
    assert tuple(results.columns) == comparison.RESULT_COLUMNS
    assert results["model"].tolist() == ["A", "B", "C"]
    assert results["model_name"].tolist() == ["Standart", "Eşit", "Başlık odaklı"]
    assert results["query_count"].tolist() == [20, 20, 20]
    expected = {
        "A": (0.4, 0.2, 1.0, 1.0, 4 / 7, 0.42),
        "B": (0.2, 0.1, 0.5, 0.5, 2 / 7, 0.12),
        "C": (0.4, 0.2, 1.0, 1.0, 4 / 7, 0.48),
    }
    metric_columns = [
        "precision_at_5", "precision_at_10", "recall_at_5", "recall_at_10",
        "f1_at_5", "estimated_ctr_at_10",
    ]
    for model, values in expected.items():
        row = results.set_index("model").loc[model]
        assert row[metric_columns].tolist() == pytest.approx(values)
        assert row["mean_query_time_ms"] == pytest.approx(2.0)
    assert clock.call_count == 120
    assert mock_search_engine.search.call_count == 60
    for index, model in enumerate(("A", "B", "C")):
        calls = mock_search_engine.search.call_args_list[index * 20:(index + 1) * 20]
        assert [call.kwargs["query"] for call in calls] == [q["query"] for q in labeled_queries]
        for call in calls:
            assert call.kwargs == {
                "query": call.kwargs["query"], "weights": dict(WEIGHT_MODELS[model]),
                "category": None, "min_price": None, "max_price": None,
                "min_rating": None, "top_k": 10,
            }


def test_comparison_averages_query_f1_instead_of_f1_of_average_scores(
    labeled_queries: list[comparison.LabeledQuery], mock_search_engine: Mock,
) -> None:
    for record in labeled_queries:
        record["relevant_ids"] = [1] if record["query_id"] <= 10 else list(range(1, 11))

    def search(*, query: str, **kwargs: object) -> list[dict[str, int]]:
        query_id = int(query.split()[2])
        return [{"id": item} for item in ([1] if query_id <= 10 else range(1, 6))]

    mock_search_engine.search.side_effect = search
    results = comparison.compare_models(mock_search_engine, labeled_queries)
    # İlk 10 sorguda F1=1/3, son 10 sorguda F1=2/3; makro ortalama 1/2'dir.
    for row in results.to_dict("records"):
        assert row["precision_at_5"] == pytest.approx(0.6)
        assert row["recall_at_5"] == pytest.approx(0.75)
        assert row["f1_at_5"] == pytest.approx(0.5)
        assert row["f1_at_5"] != pytest.approx(2 / 3)


def test_comparison_includes_queries_without_relevance_in_average(
    labeled_queries: list[comparison.LabeledQuery], mock_search_engine: Mock,
) -> None:
    labeled_queries[0]["relevant_ids"] = []
    results = comparison.compare_models(mock_search_engine, labeled_queries).set_index("model")
    assert results.loc["A", "query_count"] == 20
    assert results.loc["A", "precision_at_5"] == pytest.approx(0.4 * 19 / 20)
    assert results.loc["A", "recall_at_5"] == pytest.approx(19 / 20)
    assert results.loc["A", "f1_at_5"] == pytest.approx((4 / 7) * 19 / 20)
    assert results.loc["A", "estimated_ctr_at_10"] == pytest.approx(0.42 * 19 / 20)


def test_comparison_handles_empty_results_for_every_model(
    labeled_queries: list[comparison.LabeledQuery], mock_search_engine: Mock,
) -> None:
    mock_search_engine.search.side_effect = None
    mock_search_engine.search.return_value = []
    results = comparison.compare_models(mock_search_engine, labeled_queries)
    assert (results.iloc[:, 3:-1] == 0.0).all().all()
    assert (results["mean_query_time_ms"] >= 0.0).all()


@pytest.mark.parametrize("count", [0, 19, 21])
def test_comparison_requires_twenty_queries_before_any_search(
    count: int, labeled_queries: list[comparison.LabeledQuery], mock_search_engine: Mock,
) -> None:
    records = [{**labeled_queries[0], "query_id": number} for number in range(count)]
    with pytest.raises(ValueError, match="20"):
        comparison.compare_models(mock_search_engine, records)
    mock_search_engine.search.assert_not_called()


@pytest.mark.parametrize(
    ("field", "value"),
    [("query_id", True), ("query_id", "1"), ("query", " "), ("query", None),
     ("relevant_ids", "1,3"), ("relevant_ids", [True]),
     ("relevant_ids", [1, "3"]), ("relevant_ids", [1, 1])],
)
def test_query_validation_rejects_invalid_record_fields(
    labeled_queries: list[comparison.LabeledQuery], field: str, value: object,
) -> None:
    labeled_queries[0][field] = value
    with pytest.raises(ValueError):
        comparison.validate_queries(labeled_queries)


def test_query_validation_rejects_duplicate_query_ids_and_missing_fields(
    labeled_queries: list[comparison.LabeledQuery],
) -> None:
    labeled_queries[1]["query_id"] = labeled_queries[0]["query_id"]
    with pytest.raises(ValueError, match="query_id"):
        comparison.validate_queries(labeled_queries)
    del labeled_queries[0]["relevant_ids"]
    with pytest.raises(ValueError, match="relevant_ids"):
        comparison.validate_queries(labeled_queries)


def test_queries_load_as_utf8_json_with_bom_and_allow_empty_relevance(
    tmp_path: Path, labeled_queries: list[comparison.LabeledQuery],
) -> None:
    labeled_queries[-1]["relevant_ids"] = []
    path = tmp_path / "fixture-queries.json"
    path.write_text(json.dumps(labeled_queries, ensure_ascii=False), encoding="utf-8-sig")
    assert comparison.load_queries(path) == labeled_queries


def test_comparison_csv_export_round_trips_all_columns_without_row_index(
    tmp_path: Path, labeled_queries: list[comparison.LabeledQuery], mock_search_engine: Mock,
) -> None:
    results = comparison.compare_models(mock_search_engine, labeled_queries)
    destination = comparison.save_results(results, tmp_path / "fixture" / "comparison.csv")
    pd.testing.assert_frame_equal(pd.read_csv(destination), results)
    assert tuple(pd.read_csv(destination).columns) == comparison.RESULT_COLUMNS


def test_cli_runs_with_fixture_engine_and_writes_only_temporary_output(
    tmp_path: Path, experiment_inputs: tuple[Path, Path], mock_engine_module: Mock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    products, queries = experiment_inputs
    output = tmp_path / "fixture-comparison.csv"
    assert comparison.main([
        "--products", str(products), "--queries", str(queries), "--output", str(output),
    ]) == 0
    results = pd.read_csv(output)
    assert results["model"].tolist() == ["A", "B", "C"]
    assert results["query_count"].tolist() == [20, 20, 20]
    mock_engine_module.assert_called_once_with(str(products.resolve()))
    assert "milisaniye (ms)" in capsys.readouterr().out


def test_cli_reports_missing_dependencies_without_creating_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setitem(sys.modules, "src", None)
    # Çekirdek testleri modülü önceden yüklemiş olabilir; gerçek eksiklik
    # senaryosunu test sırasından bağımsız olarak simüle et.
    monkeypatch.setitem(sys.modules, "src.search_engine", None)
    output = tmp_path / "missing" / "comparison.csv"
    assert comparison.main([
        "--products", str(tmp_path / "missing.csv"),
        "--queries", str(tmp_path / "missing.json"), "--output", str(output),
    ]) == 2
    assert not output.parent.exists()
    message = capsys.readouterr().err
    assert "Gerçek deney çalıştırılmadı" in message
    assert "Ürün CSV'si bulunamadı" in message
    assert "20 etiketli sorgu" in message
    assert "SearchEngine" in message


def test_cli_rejects_relevance_ids_absent_from_csv_before_loading_engine(
    tmp_path: Path, experiment_inputs: tuple[Path, Path], mock_engine_module: Mock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    products, queries = experiment_inputs
    records = json.loads(queries.read_text(encoding="utf-8"))
    records[0]["relevant_ids"] = [999]
    queries.write_text(json.dumps(records), encoding="utf-8")
    output = tmp_path / "fixture-comparison.csv"
    assert comparison.main([
        "--products", str(products), "--queries", str(queries), "--output", str(output),
    ]) == 1
    assert not output.exists()
    mock_engine_module.assert_not_called()
    assert "CSV'de bulunmayan ürün ID'leri" in capsys.readouterr().err


def test_cli_does_not_write_results_when_search_fails(
    tmp_path: Path, experiment_inputs: tuple[Path, Path], mock_engine_module: Mock,
    mock_search_engine: Mock, capsys: pytest.CaptureFixture[str],
) -> None:
    products, queries = experiment_inputs
    mock_search_engine.search.side_effect = RuntimeError("Test motoru hatası")
    output = tmp_path / "fixture-comparison.csv"
    assert comparison.main([
        "--products", str(products), "--queries", str(queries), "--output", str(output),
    ]) == 1
    assert not output.exists()
    assert "Deney tamamlanamadı" in capsys.readouterr().err


def test_cli_prevents_overwriting_product_or_query_inputs(
    experiment_inputs: tuple[Path, Path], mock_engine_module: Mock,
) -> None:
    products, queries = experiment_inputs
    for output in (products, queries):
        original = output.read_bytes()
        assert comparison.main([
            "--products", str(products), "--queries", str(queries), "--output", str(output),
        ]) == 2
        assert output.read_bytes() == original
    mock_engine_module.assert_not_called()
