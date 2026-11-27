from __future__ import annotations

import re
import textwrap

from .models import Caption, TranscriptSegment, TimedWord

ENDING_PUNCTUATION = re.compile(r"[.!?,;:]$")


def _wrap(text: str, width: int) -> str:
    return "\n".join(
        textwrap.wrap(
            " ".join(text.split()),
            width=width,
            break_long_words=False,
            break_on_hyphens=False,
            max_lines=2,
            placeholder="…",
        )
    )


def format_youtube(segments: list[TranscriptSegment]) -> list[Caption]:
    captions: list[Caption] = []
    for segment in segments:
        text = _wrap(segment.text, 42)
        if text:
            captions.append(
                Caption(segment.start, max(segment.end, segment.start + 0.5), text, segment.words)
            )
    return captions


def format_reels(segments: list[TranscriptSegment]) -> list[Caption]:
    words = [word for segment in segments for word in segment.words]
    if not words:
        return [
            Caption(segment.start, segment.end, _wrap(segment.text, 24), segment.words)
            for segment in segments
            if segment.text.strip()
        ]

    captions: list[Caption] = []
    group: list[TimedWord] = []

    def flush() -> None:
        if not group:
            return
        captions.append(
            Caption(
                group[0].start,
                max(group[-1].end, group[0].start + 0.35),
                _wrap(" ".join(word.text.strip() for word in group), 24),
                list(group),
            )
        )
        group.clear()

    for word in words:
        group.append(word)
        duration = group[-1].end - group[0].start
        if len(group) >= 5 or duration >= 2.5 or ENDING_PUNCTUATION.search(word.text.strip()):
            flush()
    flush()
    return captions
