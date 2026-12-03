"""Doküman ve sorgular için ortak, Türkçe uyumlu tokenizasyon."""

import re
import unicodedata


def tokenize(text: str | None) -> list[str]:
    """NFKC normalizasyonu uygula; harf/sayı dizilerini token olarak döndür.

    Türkçe I→ı ve İ→i dönüşümü lower() öncesindedir. Aksanlar korunur;
    kök bulma, alt dize eşleşmesi ve durak kelime silme uygulanmaz.
    """
    if text is None:
        return []
    if not isinstance(text, str):
        raise ValueError("Metin string veya None olmalıdır.")
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.translate(str.maketrans({"I": "ı", "İ": "i"})).lower()
    return re.findall(r"[^\W_]+", normalized, flags=re.UNICODE)

