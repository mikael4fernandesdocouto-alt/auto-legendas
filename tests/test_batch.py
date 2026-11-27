from auto_legendas.core.batch import discover_videos, output_paths


def test_discover_videos_filters_and_sorts(tmp_path) -> None:
    (tmp_path / "B.MP4").touch()
    (tmp_path / "a.mov").touch()
    (tmp_path / "notes.txt").touch()
    (tmp_path / "subfolder").mkdir()

    assert [item.name for item in discover_videos(tmp_path)] == ["a.mov", "B.MP4"]


def test_output_paths_avoid_existing_results(tmp_path) -> None:
    source = tmp_path / "video.mp4"
    source.touch()
    (tmp_path / "video-reels.mp4").touch()

    srt, ass, video = output_paths(source, tmp_path, "reels", set())

    assert srt.name == "video-reels-2.srt"
    assert ass.name == "video-reels-2.ass"
    assert video.name == "video-reels-2.mp4"


def test_output_paths_reserve_duplicate_stems(tmp_path) -> None:
    first = tmp_path / "one" / "video.mp4"
    second = tmp_path / "two" / "video.mp4"
    reserved: set[str] = set()

    first_paths = output_paths(first, tmp_path, "youtube", reserved)
    second_paths = output_paths(second, tmp_path, "youtube", reserved)

    assert first_paths[2].name == "video-youtube.mp4"
    assert second_paths[2].name == "video-youtube-2.mp4"
