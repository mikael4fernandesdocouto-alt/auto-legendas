from auto_legendas.core.models import Caption, OutputProfile, TimedWord
from auto_legendas.core.subtitles import write_ass, write_srt


def test_srt_output(tmp_path) -> None:
    output = write_srt([Caption(1.2, 3.45, "Olá, mundo!")], tmp_path / "test.srt")
    text = output.read_text(encoding="utf-8")
    assert "00:00:01,200 --> 00:00:03,450" in text
    assert "Olá, mundo!" in text


def test_reels_ass_contains_karaoke_timing(tmp_path) -> None:
    words = [TimedWord(0, 0.5, "Hello"), TimedWord(0.5, 1, "world")]
    output = write_ass(
        [Caption(0, 1, "Hello world", words)],
        tmp_path / "test.ass",
        OutputProfile.REELS,
    )
    text = output.read_text(encoding="utf-8-sig")
    assert r"{\kf50}Hello" in text
    assert "PlayResX: 1080" in text
