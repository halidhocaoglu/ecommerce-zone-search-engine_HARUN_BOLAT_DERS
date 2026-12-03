"""CSV kataloğu üzerinde ortak SearchEngine API'si; yalnızca standart kütüphane."""

from collections.abc import Mapping
import csv
from math import isfinite
from pathlib import Path
import re

from src.filters import matches_filters, validate_filters
from src.preprocessing import tokenize
from src.scoring import ZONES, validate_weights, weighted_zone_score
from src.zone_index import ZoneIndex

PRODUCT_FIELDS = ("id", *ZONES, "category", "price", "rating")


def load_products(csv_path: str | Path) -> dict[int, dict]:
    """UTF-8/BOM CSV'yi doğrula. Boş metinler '', eksik sayısal değerler hatadır."""
    products = {}
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        missing = set(PRODUCT_FIELDS) - set(fields)
        if missing:
            raise ValueError(f"Zorunlu sütunlar eksik: {', '.join(sorted(missing))}")
        if len(fields) != len(set(fields)):
            raise ValueError("Tekrarlanan sütun adı bulunamaz.")
        for line, row in enumerate(reader, start=2):
            if None in row or any(row[field] is None for field in PRODUCT_FIELDS):
                raise ValueError(f"Satır {line}: CSV sütun sayısı geçersiz.")
            raw_id = row["id"].strip()
            if not re.fullmatch(r"[+-]?[0-9]+", raw_id):
                raise ValueError(f"Satır {line}: id tamsayı olmalıdır.")
            product_id = int(raw_id)
            if product_id in products:
                raise ValueError(f"Satır {line}: id benzersiz olmalıdır ({product_id}).")
            product = {"id": product_id}
            product.update({field: row[field].strip() for field in (*ZONES, "category")})
            for field in ("price", "rating"):
                try:
                    value = float(row[field])
                except (ValueError, TypeError) as error:
                    raise ValueError(f"Satır {line}: {field} sayısal olmalıdır.") from error
                if not isfinite(value) or value < 0 or (field == "rating" and value > 5):
                    raise ValueError(f"Satır {line}: {field} sonlu olmalı; fiyat ≥ 0, puan 0–5.")
                product[field] = value
            products[product_id] = product
    return products


class SearchEngine:
    """Bir kez yüklenen katalog ve indeks üzerinden deterministik OR araması."""

    def __init__(self, csv_path: str | Path):
        self._products = load_products(csv_path)
        self._index = ZoneIndex(self._products.values())

    @property
    def index_stats(self) -> dict:
        """İç veri yapılarını açığa çıkarmayan yeni bir istatistik sözlüğü."""
        return self._index.statistics()

    def search(
        self,
        query: str,
        weights: Mapping[str, float] | None = None,
        category: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        min_rating: float | None = None,
        top_k: int = 10,
    ) -> list[dict]:
        if not isinstance(query, str):
            raise ValueError("query string olmalıdır; boş sorgu için '' kullanın.")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
            raise ValueError("top_k pozitif bir integer olmalıdır.")
        checked_weights = validate_weights(weights)
        validate_filters(category, min_price, max_price, min_rating)
        terms = set(tokenize(query))
        candidates = self._index.match_counts(terms) if terms else {
            product_id: {} for product_id in self._products
        }
        results = []
        for product_id, counts in candidates.items():
            product = self._products[product_id]
            if not matches_filters(product, category, min_price, max_price, min_rating):
                continue
            score, zones = weighted_zone_score(counts, len(terms), checked_weights)
            results.append({**product, "score": score, "matched_zones": zones})
        results.sort(key=lambda product: (-product["score"], product["id"]))
        return results[:top_k]

