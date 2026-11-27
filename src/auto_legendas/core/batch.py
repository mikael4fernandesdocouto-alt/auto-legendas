from __future__ import annotations

from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}


def is_video(path: str | Path) -> bool:
    candidate = Path(path)
    return candidate.is_file() and candidate.suffix.lower() in VIDEO_EXTENSIONS


def discover_videos(folder: str | Path) -> list[Path]:
    """Encontra vídeos diretamente na pasta, sem entrar nas subpastas."""
    root = Path(folder)
    if not root.is_dir():
        return []
    return sorted(
        (item for item in root.iterdir() if is_video(item)),
        key=lambda item: item.name.casefold(),
    )


def output_paths(
    source: str | Path,
    output_dir: str | Path,
    suffix: str,
    reserved: set[str],
) -> tuple[Path, Path, Path]:
    """Cria nomes sem sobrescrever resultados existentes ou itens da mesma fila."""
    source_path = Path(source)
    destination = Path(output_dir)
    base = f"{source_path.stem}-{suffix}"
    candidate = base
    number = 2
    while (
        candidate.casefold() in reserved
        or (destination / f"{candidate}.mp4").exists()
        or (destination / f"{candidate}.srt").exists()
    ):
        candidate = f"{base}-{number}"
        number += 1
    reserved.add(candidate.casefold())
    return (
        destination / f"{candidate}.srt",
        destination / f"{candidate}.ass",
        destination / f"{candidate}.mp4",
    )
