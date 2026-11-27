from auto_legendas.core.formatters import format_reels, format_youtube
from auto_legendas.core.models import TimedWord, TranscriptSegment


def test_reels_splits_long_word_sequence() -> None:
    words = [
        TimedWord(index * 0.3, (index + 1) * 0.3, word)
        for index, word in enumerate("one two three four five six".split())
    ]
    captions = format_reels([TranscriptSegment(0, 1.8, "one two three four five six", words)])
    assert len(captions) == 2
    assert captions[0].text == "one two three four five"
    assert captions[1].text == "six"


def test_youtube_wraps_to_two_lines() -> None:
    segment = TranscriptSegment(
        1,
        5,
        "Esta é uma frase longa criada para testar a quebra automática das legendas do YouTube.",
    )
    caption = format_youtube([segment])[0]
    assert caption.text.count("\n") <= 1
    assert caption.start == 1
    assert caption.end == 5
