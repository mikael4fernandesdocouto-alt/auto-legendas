from __future__ import annotations

from .models import Language, Quality


MODEL_BY_QUALITY: dict[Quality, str] = {
    Quality.FAST: "base",
    Quality.BALANCED: "small",
    Quality.BEST: "medium",
}


def model_name(language: Language, quality: Quality) -> str:
    """Seleciona um modelo multilíngue ou especializado em inglês."""
    base = MODEL_BY_QUALITY[quality]
    if language is Language.ENGLISH:
        return f"{base}.en"
    return base
