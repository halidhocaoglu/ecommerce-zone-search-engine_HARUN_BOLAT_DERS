"""Bölge → terim → ürün kimlikleri biçimindeki ters indeks."""

from collections.abc import Iterable, Mapping

from src.preprocessing import tokenize
from src.scoring import ZONES


class ZoneIndex:
    def __init__(self, products: Iterable[Mapping]):
        self.postings: dict[str, dict[str, set[int]]] = {zone: {} for zone in ZONES}
        self.product_count = 0
        for product in products:
            self.product_count += 1
            for zone in ZONES:
                for term in set(tokenize(product[zone])):
                    self.postings[zone].setdefault(term, set()).add(product["id"])

    def match_counts(self, terms: set[str]) -> dict[int, dict[str, int]]:
        """Yalnızca sorgunun postings listelerini dolaş; adayların bölge sayılarını topla."""
        candidates: dict[int, dict[str, int]] = {}
        for zone in ZONES:
            for term in terms:
                for product_id in self.postings[zone].get(term, ()):
                    counts = candidates.setdefault(product_id, {})
                    counts[zone] = counts.get(zone, 0) + 1
        return candidates

    def statistics(self) -> dict:
        zones = {
            zone: {
                "unique_terms": len(index),
                "postings": sum(len(ids) for ids in index.values()),
            }
            for zone, index in self.postings.items()
        }
        return {
            "product_count": self.product_count,
            "zones": zones,
            "total_postings": sum(item["postings"] for item in zones.values()),
        }

