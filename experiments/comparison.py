"""A/B/C modellerini aynı 20 insan etiketli sorguyla karşılaştır.

Repo kökünden: python -m experiments.comparison
Varsayılan girdiler data/products.csv ve data/queries.json, çıktı ise
reports/comparison_results.csv dosyasıdır. Eksik veriye karşı test verisi veya
motor sıralamasından türetilmiş alaka etiketi kullanılmaz.

Her model/sorgu çifti bir kez, filtresiz ve top_k=10 ile çalıştırılır. Boş
alakalılık listeleri dahil 20 sorgu eşit ağırlıkla ortalamaya katılır. F1@5,
sorgu başına hesaplanır. Süre yalnızca search() çağrısının etrafında ölçülür;
motor kurulumu, metrik hesaplama ve dosya yazma süreleri dahil değildir.
Süre birimi milisaniyedir; ortam ve motor önbelleği nedeniyle değişebilir.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
import csv
import json
from pathlib import Path
import sys
from time import perf_counter
from typing import Any, Protocol, TypedDict

import pandas as pd

from experiments.evaluation import (
    MODEL_LABELS,
    WEIGHT_MODELS,
    estimated_ctr,
    f1_score,
    precision_at_k,
    recall_at_k,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
QUERY_COUNT = 20
RESULT_COLUMNS = (
    "model", "model_name", "query_count", "precision_at_5", "precision_at_10",
    "recall_at_5", "recall_at_10", "f1_at_5", "estimated_ctr_at_10",
    "mean_query_time_ms",
)


class LabeledQuery(TypedDict):
    """JSON'da tutulan, arama sıralamasından bağımsız alaka etiketi."""

    query_id: int
    query: str
    relevant_ids: list[int]


class SearchBackend(Protocol):
    """Ortak SearchEngine'in karşılaştırmada kullanılan sözleşmesi."""

    def search(
        self, *, query: str, weights: dict[str, float], category: str | None,
        min_price: float | None, max_price: float | None,
        min_rating: float | None, top_k: int,
    ) -> list[dict[str, Any]]: ...


def validate_queries(records: object) -> list[LabeledQuery]:
    """Tam 20 kayıt, benzersiz tamsayı sorgu ID'si ve tamsayı ürün ID'leri iste."""
    if not isinstance(records, (list, tuple)) or len(records) != QUERY_COUNT:
        raise ValueError("Sorgu seti tam 20 etiketli kayıt içermelidir.")
    validated: list[LabeledQuery] = []
    query_ids: set[int] = set()
    for record in records:
        if not isinstance(record, dict) or not {
            "query_id", "query", "relevant_ids",
        }.issubset(record):
            raise ValueError("Her kayıt query_id, query ve relevant_ids içermelidir.")
        query_id, query, relevant = record["query_id"], record["query"], record["relevant_ids"]
        if type(query_id) is not int or query_id in query_ids:
            raise ValueError("query_id değerleri benzersiz tamsayılar olmalıdır.")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query boş olmayan bir metin olmalıdır.")
        if not isinstance(relevant, list) or any(type(item) is not int for item in relevant):
            raise ValueError("relevant_ids bir tamsayı listesi olmalıdır; boş liste geçerlidir.")
        if len(relevant) != len(set(relevant)):
            raise ValueError("relevant_ids içinde tekrar eden ürün ID'si bulunamaz.")
        query_ids.add(query_id)
        validated.append({"query_id": query_id, "query": query, "relevant_ids": list(relevant)})
    return validated


def load_queries(path: str | Path) -> list[LabeledQuery]:
    """UTF-8 JSON sorgularını oku ve biçimini doğrula; alaka etiketleri üretme."""
    with Path(path).open(encoding="utf-8-sig") as query_file:
        return validate_queries(json.load(query_file))


def validate_product_ids(queries: Sequence[LabeledQuery], products_path: str | Path) -> None:
    """Etiketlerdeki tüm ID'lerin gerçek ürün CSV'sinde bulunduğunu doğrula."""
    product_ids: set[int] = set()
    with Path(products_path).open(encoding="utf-8-sig", newline="") as product_file:
        reader = csv.DictReader(product_file)
        if not reader.fieldnames or "id" not in reader.fieldnames:
            raise ValueError("Ürün CSV'sinde id sütunu bulunamadı.")
        for row in reader:
            try:
                product_id = int(row["id"])
            except (TypeError, ValueError) as error:
                raise ValueError("Ürün CSV'sindeki ID'ler tamsayı olmalıdır.") from error
            if product_id in product_ids:
                raise ValueError("Ürün CSV'sindeki ID'ler benzersiz olmalıdır.")
            product_ids.add(product_id)
    if not product_ids:
        raise ValueError("Ürün CSV'sinde ürün bulunamadı.")
    unknown_ids = {item for record in queries for item in record["relevant_ids"]} - product_ids
    if unknown_ids:
        raise ValueError(f"Etiketlerde CSV'de bulunmayan ürün ID'leri var: {sorted(unknown_ids)}")


def compare_models(engine: SearchBackend, queries: Sequence[LabeledQuery]) -> pd.DataFrame:
    """Üç modelin sorgu başına metriklerini hesaplayıp üç satırlı ortalama döndür."""
    labeled_queries = validate_queries(queries)
    summaries: list[dict[str, Any]] = []
    for model, shared_weights in WEIGHT_MODELS.items():
        measurements: list[dict[str, float]] = []
        for record in labeled_queries:
            # Her çağrıya ayrı kopya ver; motor ortak model sabitlerini değiştiremesin.
            weights = dict(shared_weights)
            started = perf_counter()
            results = engine.search(
                query=record["query"], weights=weights, category=None,
                min_price=None, max_price=None, min_rating=None, top_k=10,
            )
            elapsed_ms = (perf_counter() - started) * 1000.0
            ranked_ids = [product["id"] for product in results]
            relevant = record["relevant_ids"]
            precision_5 = precision_at_k(ranked_ids, relevant, k=5)
            recall_5 = recall_at_k(ranked_ids, relevant, k=5)
            measurements.append({
                "precision_at_5": precision_5,
                "precision_at_10": precision_at_k(ranked_ids, relevant, k=10),
                "recall_at_5": recall_5,
                "recall_at_10": recall_at_k(ranked_ids, relevant, k=10),
                "f1_at_5": f1_score(precision_5, recall_5),
                "estimated_ctr_at_10": estimated_ctr(ranked_ids, relevant, k=10),
                "mean_query_time_ms": elapsed_ms,
            })
        averages = pd.DataFrame(measurements).mean().to_dict()
        summaries.append({
            "model": model, "model_name": MODEL_LABELS[model],
            "query_count": len(labeled_queries), **averages,
        })
    return pd.DataFrame(summaries, columns=RESULT_COLUMNS)


def save_results(results: pd.DataFrame, output_path: str | Path) -> Path:
    """Özet tabloyu satır indeksi olmadan UTF-8 CSV olarak kaydet."""
    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(destination, index=False, encoding="utf-8-sig")
    return destination


def main(argv: Sequence[str] | None = None) -> int:
    """Gerçek deney komutu; eksik/geçersiz girdi halinde sonuç dosyası üretme."""
    parser = argparse.ArgumentParser(description="20 etiketli sorguyla A/B/C karşılaştırması")
    parser.add_argument("--products", type=Path, default=PROJECT_ROOT / "data" / "products.csv")
    parser.add_argument("--queries", type=Path, default=PROJECT_ROOT / "data" / "queries.json")
    parser.add_argument(
        "--output", type=Path, default=PROJECT_ROOT / "reports" / "comparison_results.csv",
    )
    args = parser.parse_args(argv)
    missing: list[str] = []
    if not args.products.is_file():
        missing.append(f"Ürün CSV'si bulunamadı: {args.products}")
    if not args.queries.is_file():
        missing.append(f"20 etiketli sorgu dosyası bulunamadı: {args.queries}")
    try:
        from src.search_engine import SearchEngine
    except ImportError as error:
        missing.append(f"Ortak SearchEngine yüklenemedi: {error}")
    if missing:
        print("Gerçek deney çalıştırılmadı:\n- " + "\n- ".join(missing), file=sys.stderr)
        return 2
    if args.output.resolve() in (args.products.resolve(), args.queries.resolve()):
        print("Çıktı yolu ürün veya sorgu dosyasıyla aynı olamaz.", file=sys.stderr)
        return 2
    try:
        queries = load_queries(args.queries)
        validate_product_ids(queries, args.products)
        engine = SearchEngine(str(args.products.resolve()))
        results = compare_models(engine, queries)
        destination = save_results(results, args.output)
    except Exception as error:
        print(f"Deney tamamlanamadı: {error}", file=sys.stderr)
        return 1
    print(results.to_string(index=False))
    print(f"Süre birimi: milisaniye (ms). CSV: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
