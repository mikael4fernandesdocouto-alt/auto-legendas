from auto_legendas.core.exporter import build_export_command
from auto_legendas.core.models import OutputProfile


def test_export_preserves_original_audio_and_timestamps(tmp_path) -> None:
    source = tmp_path / "source.mp4"
    subtitles = tmp_path / "captions.ass"
    output = tmp_path / "output.mp4"

    command = build_export_command(
        "ffmpeg",
        source,
        subtitles,
        output,
        OutputProfile.YOUTUBE,
    )

    assert command[command.index("-c:a") + 1] == "copy"
    assert "-copyts" in command
    assert "-start_at_zero" in command
    assert command[command.index("-map") + 1] == "0:v:0"
    assert "0:a:0?" in command
    assert "aac" not in command
    assert "-b:a" not in command


def test_reels_uses_same_original_audio_policy(tmp_path) -> None:
    command = build_export_command(
        "ffmpeg",
        tmp_path / "source.mov",
        tmp_path / "captions.ass",
        tmp_path / "output.mp4",
        OutputProfile.REELS,
    )

    assert command[command.index("-c:a") + 1] == "copy"
    assert "0:a:0?" in command
    assert "-filter_complex" in command
