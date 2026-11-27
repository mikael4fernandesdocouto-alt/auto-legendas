from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from .models import OutputProfile


def find_ffmpeg() -> str:
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        bundle = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        candidates.extend([bundle / "bin" / "ffmpeg.exe", bundle / "ffmpeg.exe"])
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    raise FileNotFoundError(
        "FFmpeg não encontrado. Instale o FFmpeg completo ou use o pacote oficial do aplicativo."
    )


def _filter_path(path: str | Path) -> str:
    value = str(Path(path).resolve()).replace("\\", "/")
    value = value.replace(":", r"\:").replace("'", r"\'")
    return value


def build_export_command(
    ffmpeg: str,
    video_path: str | Path,
    subtitle_path: str | Path,
    output_path: str | Path,
    profile: OutputProfile,
) -> list[str]:
    """Monta a exportação preservando a faixa e os timestamps do áudio original."""
    subtitle = _filter_path(subtitle_path)
    command = [
        ffmpeg,
        "-y",
        "-copyts",
        "-start_at_zero",
        "-i",
        os.fspath(video_path),
    ]

    if profile is OutputProfile.REELS:
        video_filter = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,gblur=sigma=28[bg];"
            "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,ass='{subtitle}'[v]"
        )
        command.extend(
            [
                "-filter_complex",
                video_filter,
                "-map",
                "[v]",
            ]
        )
    else:
        command.extend(
            [
                "-vf",
                f"ass='{subtitle}'",
                "-map",
                "0:v:0",
            ]
        )

    command.extend(
        [
            "-map",
            "0:a:0?",
            "-map_metadata",
            "0",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-fps_mode:v",
            "passthrough",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            os.fspath(output_path),
        ]
    )
    return command


def export_video(
    video_path: str | Path,
    subtitle_path: str | Path,
    output_path: str | Path,
    profile: OutputProfile,
    progress: Callable[[int, str], None] | None = None,
) -> Path:
    report = progress or (lambda _value, _message: None)
    ffmpeg = find_ffmpeg()
    command = build_export_command(
        ffmpeg,
        video_path,
        subtitle_path,
        output_path,
        profile,
    )
    report(82, "Criando o vídeo e preservando o áudio original…")
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if completed.returncode != 0:
        detail = completed.stderr[-2000:].strip()
        raise RuntimeError(
            "O FFmpeg não conseguiu exportar o vídeo mantendo o áudio original. "
            "Isso pode acontecer quando o formato do áudio não é compatível com MP4."
            f"\n\n{detail}"
        )
    report(100, "Vídeo criado com sucesso.")
    return Path(output_path)
