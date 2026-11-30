"""Ortak alan ağırlıkları ve ürün arama değerlendirme metrikleri.

Python 3.11+ içindir; yalnızca standart kütüphaneyi kullanır. Metriklere arama
sonuçlarından çıkarılmış, sıralı ürün kimlikleri ile alakalı ürün kimlikleri
verilir. Kimlikler hashlenebilir olmalıdır (örneğin ``str`` veya ``int``).
İkili alaka kullanılır; tekrar eden bir ürün yalnızca ilk sırasında katkı verir.
Tekrarlı sonuçlar sıralamadan çıkarılmaz, dolayısıyla diğer sıralar değişmez.

Örnek::

    weights = dict(WEIGHT_MODELS["A"])
    precision = precision_at_k(["p1", "p2", "p3"], {"p1", "p3"}, k=5)
    recall = recall_at_k(["p1", "p2", "p3"], {"p1", "p3"}, k=5)
    f1 = f1_score(precision, recall)
    ctr = estimated_ctr(["p1", "p2", "p3"], {"p1", "p3"}, k=10)
"""

from collections.abc import Hashable, Iterable, Mapping, Sequence
from math import fsum
from types import MappingProxyType
from typing import TypeVar


ProductId = TypeVar("ProductId", bound=Hashable)

FIELD_ORDER: tuple[str, ...] = ("title", "brand", "description", "review")

MODEL_LABELS: Mapping[str, str] = MappingProxyType(
    {"A": "Standart", "B": "Eşit", "C": "Başlık odaklı"}
)

# İki katman da salt okunurdur; arayüzde yapılan bir düzenleme deneylerin ortak
# varsayılanlarını değiştiremez. Düzenlenebilir bir kopya için dict(...) kullanın.
WEIGHT_MODELS: Mapping[str, Mapping[str, float]] = MappingProxyType(
    {
        "A": MappingProxyType(
            {"title": 0.40, "brand": 0.30, "description": 0.20, "review": 0.10}
        ),
        "B": MappingProxyType(
            {"title": 0.25, "brand": 0.25, "description": 0.25, "review": 0.25}
        ),
        "C": MappingProxyType(
            {"title": 0.60, "brand": 0.20, "description": 0.15, "review": 0.05}
        ),
    }
)

CTR_POSITION_PROBABILITIES: tuple[float, ...] = (
    0.30,
    0.18,
    0.12,
    0.08,
    0.06,
    0.04,
    0.03,
    0.02,
    0.015,
    0.01,
)


def _validate_k(k: int) -> None:
    """K pozitif bir int olmalı; bool ve diğer türler kabul edilmez."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k pozitif bir tamsayı olmalıdır; bool kabul edilmez.")
    if k <= 0:
        raise ValueError("k sıfırdan büyük olmalıdır.")


def _relevant_positions(
    ranked_ids: Sequence[ProductId], relevant_ids: set[ProductId], k: int
) -> list[int]:
    """İlk K sonuçtaki farklı alakalı ürünlerin sıfır tabanlı sıraları."""
    positions: list[int] = []
    seen: set[ProductId] = set()
    for position, product_id in enumerate(ranked_ids[:k]):
        if product_id in relevant_ids and product_id not in seen:
            positions.append(position)
            seen.add(product_id)
    return positions


def precision_at_k(
    ranked_ids: Sequence[ProductId], relevant_ids: Iterable[ProductId], k: int
) -> float:
    """İlk K'daki farklı alakalı ürün sayısı / K.

    K'dan az sonuç varsa da payda K'dır; eksik sıralar alakasız kabul edilir.
    Boş sonuç veya boş alaka 0.0 döndürür. Pozitif olmayan K için ValueError,
    int olmayan K (bool dahil) için TypeError yükseltilir.
    """
    _validate_k(k)
    return len(_relevant_positions(ranked_ids, set(relevant_ids), k)) / k


def recall_at_k(
    ranked_ids: Sequence[ProductId], relevant_ids: Iterable[ProductId], k: int
) -> float:
    """İlk K'daki farklı alakalı ürün sayısı / toplam farklı alakalı ürün sayısı.

    Payda, sonuçlarda bulunmayan alakalı ürünleri de içerir. Boş alaka veya
    boş sonuç 0.0 döndürür. K doğrulaması precision_at_k ile aynıdır.
    """
    _validate_k(k)
    relevant = set(relevant_ids)
    if not relevant:
        return 0.0
    return len(_relevant_positions(ranked_ids, relevant, k)) / len(relevant)


def f1_score(precision: float, recall: float) -> float:
    """Precision ve recall'un harmonik ortalaması: 2 * P * R / (P + R).

    F1@5 için iki girdi de K=5 ile hesaplanmalıdır. Girdiler [0, 1] aralığında
    olmalı, aksi halde ValueError yükseltilir. İkisi de sıfırsa 0.0 döndürür.
    """
    if not 0.0 <= precision <= 1.0 or not 0.0 <= recall <= 1.0:
        raise ValueError("precision ve recall 0 ile 1 arasında olmalıdır.")
    if precision + recall == 0.0:
        return 0.0
    return 2.0 * precision * recall / (precision + recall)


def estimated_ctr(
    ranked_ids: Sequence[ProductId],
    relevant_ids: Iterable[ProductId],
    k: int = 10,
) -> float:
    """İlk K içindeki alakalı ürünlerin sıra olasılıklarının toplamı.

    Tek tıklama varsayımına dayalı simülasyon modelinin beklenen değeridir;
    rastgele örnekleme yapmaz. Bir oturumda en fazla bir sıraya tıklanır.
    Sıra olasılıkları birbirini dışlayan, koşulsuz olaylardır; bağımsız
    tıklama olasılıkları olarak çarpılmaz veya yeniden normalize edilmez.
    On sıra için toplam olasılık 0.855, tıklamama olasılığı 0.145'tir.
    Sonuç sayısı azsa eksik sıraların olasılıkları da tıklamamaya eklenir.

    Dönen değer, alakalı bir ürüne tahmini tıklanma olasılığıdır; ölçülmüş
    CTR değildir. Tekrarlı kimliğin yalnızca ilk görünümü katkı verir.
    K > 10 için yalnızca tanımlı ilk 10 sıra kullanılır. K doğrulaması
    precision_at_k ile aynıdır; boş sonuç veya boş alaka 0.0 döndürür.
    """
    _validate_k(k)
    cutoff = min(k, len(CTR_POSITION_PROBABILITIES))
    positions = _relevant_positions(ranked_ids, set(relevant_ids), cutoff)
    return fsum(CTR_POSITION_PROBABILITIES[position] for position in positions)
