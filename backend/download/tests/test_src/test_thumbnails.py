"""tests for thumbnail cache clean up"""

import os

from download.src import thumbnails
from download.src.thumbnails import ThumbValidator


def _setup(monkeypatch, tmp_path):
    monkeypatch.setattr(
        thumbnails.EnvironmentSettings, "CACHE_DIR", str(tmp_path)
    )
    monkeypatch.setattr(
        ThumbValidator,
        "_get_vid_thumbs_should",
        staticmethod(lambda folder: {"keep"}),
    )
    monkeypatch.setattr(thumbnails, "is_missing", lambda ids, *_: ids)


def test_vid_clean_up_ignores_non_jpg(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    folder = tmp_path / "videos" / "t"
    folder.mkdir(parents=True)
    for name in ["keep.jpg", "stale.jpg", "Thumbs.db"]:
        (folder / name).write_bytes(b"x")

    ThumbValidator()._clean_up_vids()

    assert sorted(os.listdir(folder)) == ["Thumbs.db", "keep.jpg"]


def test_playlist_clean_up_ignores_non_jpg(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path)
    folder = tmp_path / "playlists"
    folder.mkdir()
    for name in ["stale.jpg", "Thumbs.db"]:
        (folder / name).write_bytes(b"x")

    ThumbValidator()._clean_up_playlists()

    assert os.listdir(folder) == ["Thumbs.db"]
