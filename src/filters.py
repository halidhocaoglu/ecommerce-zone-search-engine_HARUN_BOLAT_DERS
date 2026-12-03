"""Parametrik filtre doğrulaması ve dahil sınırlarla ürün seçimi."""

from math import isfinite
from numbers import Real


def validate_filters(category, min_price, max_price, min_rating) -> None:
    if category is not None and not isinstance(category, str):
        raise ValueError("category string veya None olmalıdır.")
    for name, value in (("min_price", min_price), ("max_price", max_price), ("min_rating", min_rating)):
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
            raise ValueError(f"{name} sonlu bir sayı olmalıdır.")
        if value < 0 or (name == "min_rating" and value > 5):
            raise ValueError(f"{name} geçersiz: fiyat negatif olamaz, puan 0–5 olmalıdır.")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise ValueError("min_price, max_price değerinden büyük olamaz.")


def matches_filters(product, category, min_price, max_price, min_rating) -> bool:
    return (
        (category is None or product["category"] == category)
        and (min_price is None or product["price"] >= min_price)
        and (max_price is None or product["price"] <= max_price)
        and (min_rating is None or product["rating"] >= min_rating)
    )

