from auto_legendas.core.config import model_name
from auto_legendas.core.models import Language, Quality


def test_english_uses_specialized_model() -> None:
    assert model_name(Language.ENGLISH, Quality.BALANCED) == "small.en"


def test_portuguese_uses_multilingual_model() -> None:
    assert model_name(Language.PORTUGUESE, Quality.BEST) == "medium"


def test_auto_uses_multilingual_model() -> None:
    assert model_name(Language.AUTO, Quality.FAST) == "base"
