"""İkili bölge eşleşmesinin benzersiz sorgu terimlerine genişletilmesi."""

from collections.abc import Mapping
from math import fsum, isclose, isfinite
from numbers import Real
from types import MappingProxyType

ZONES = ("title", "brand", "description", "review")
DEFAULT_WEIGHTS = MappingProxyType(
    {"title": 0.40, "brand": 0.30, "description": 0.20, "review": 0.10}
)


def validate_weights(weights: Mapping[str, float] | None) -> dict[str, float]:
    """Dört sonlu, negatif olmayan ağırlığı doğrula; toplam toleransı 1e-6."""
    source = DEFAULT_WEIGHTS if weights is None else weights
    if not isinstance(source, Mapping) or set(source) != set(ZONES):
        raise ValueError("Ağırlıklar tam olarak title, brand, description, review içermelidir.")
    values = {}
    for zone in ZONES:
        value = source[zone]
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError(f"{zone} ağırlığı sayısal olmalıdır.")
        value = float(value)
        if not isfinite(value) or value < 0 or value > 1:
            raise ValueError(f"{zone} ağırlığı sonlu ve 0–1 arasında olmalıdır.")
        values[zone] = value
    if not isclose(fsum(values.values()), 1.0, rel_tol=0.0, abs_tol=1e-6):
        raise ValueError("Ağırlıkların toplamı 1.0 olmalıdır (tolerans: 1e-6).")
    return values


def weighted_zone_score(
    matches: Mapping[str, int], term_count: int, weights: Mapping[str, float],
) -> tuple[float, list[str]]:
    """Doğrulanmış ağırlıklarla kapsama oranlarının ağırlıklı toplamı.

    matches her bölgede eşleşen benzersiz terim sayısıdır. Küçük toplam
    toleransının 1'i aşırmaması için nihai skor [0, 1] aralığına sıkıştırılır.
    Matematiksel eşitlikleri kayan nokta artıkları bozmaması için 12 ondalık
    basamak kullanılır (ör. 0.4+0.3 ile 0.4+0.2+0.1 aynı skor olmalıdır).
    """
    if term_count == 0:
        return 0.0, []
    zones = [zone for zone in ZONES if matches.get(zone, 0) > 0]
    score = fsum(weights[zone] * matches[zone] / term_count for zone in zones)
    return round(min(1.0, max(0.0, score)), 12), zones

