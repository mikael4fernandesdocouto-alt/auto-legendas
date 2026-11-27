from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Language(str, Enum):
    PORTUGUESE = "pt"
    ENGLISH = "en"
    AUTO = "auto"


class OutputProfile(str, Enum):
    REELS = "reels"
    YOUTUBE = "youtube"


class Quality(str, Enum):
    FAST = "fast"
    BALANCED = "balanced"
    BEST = "best"


@dataclass(slots=True)
class TimedWord:
    start: float
    end: float
    text: str


@dataclass(slots=True)
class TranscriptSegment:
    start: float
    end: float
    text: str
    words: list[TimedWord] = field(default_factory=list)


@dataclass(slots=True)
class Caption:
    start: float
    end: float
    text: str
    words: list[TimedWord] = field(default_factory=list)


@dataclass(slots=True)
class TranscriptionResult:
    language: str
    language_probability: float
    captions: list[Caption]
