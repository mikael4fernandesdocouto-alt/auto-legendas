from __future__ import annotations

from pathlib import Path

from .models import Caption, OutputProfile


def _srt_time(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def write_srt(captions: list[Caption], path: str | Path) -> Path:
    target = Path(path)
    blocks = [
        f"{index}\n{_srt_time(item.start)} --> {_srt_time(item.end)}\n{item.text}\n"
        for index, item in enumerate(captions, start=1)
    ]
    target.write_text("\n".join(blocks), encoding="utf-8")
    return target


def _ass_time(seconds: float) -> str:
    centiseconds = max(0, round(seconds * 100))
    hours, remainder = divmod(centiseconds, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    secs, cents = divmod(remainder, 100)
    return f"{hours}:{minutes:02}:{secs:02}.{cents:02}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")


def _karaoke_text(caption: Caption) -> str:
    if not caption.words:
        return _escape_ass(caption.text)
    parts: list[str] = []
    for word in caption.words:
        duration = max(1, round((word.end - word.start) * 100))
        parts.append(r"{\kf" + str(duration) + "}" + _escape_ass(word.text.strip()))
    return " ".join(parts)


def write_ass(
    captions: list[Caption],
    path: str | Path,
    profile: OutputProfile,
) -> Path:
    target = Path(path)
    if profile is OutputProfile.REELS:
        resolution = (1080, 1920)
        font_size = 72
        margin_v = 480
        alignment = 2
    else:
        resolution = (1920, 1080)
        font_size = 48
        margin_v = 70
        alignment = 2

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {resolution[0]}
PlayResY: {resolution[1]}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H00FFFFFF,&H0000D7FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,1,{alignment},80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    dialogues = []
    for caption in captions:
        text = (
            _karaoke_text(caption)
            if profile is OutputProfile.REELS
            else _escape_ass(caption.text)
        )
        dialogues.append(
            f"Dialogue: 0,{_ass_time(caption.start)},{_ass_time(caption.end)},"
            f"Default,,0,0,0,,{text}"
        )
    target.write_text(header + "\n".join(dialogues) + "\n", encoding="utf-8-sig")
    return target
