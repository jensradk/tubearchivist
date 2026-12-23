"""tests for optional yt-dlp proxy"""

from types import SimpleNamespace

from download.src import yt_dlp_base
from download.src.yt_dlp_base import YtWrap


def test_proxy_from_env(monkeypatch):
    monkeypatch.setattr(yt_dlp_base, "settings", SimpleNamespace(DEBUG=False))
    monkeypatch.setenv("TA_YTDLP_PROXY", "http://gluetun:8888")
    assert YtWrap({}).obs["proxy"] == "http://gluetun:8888"


def test_no_proxy_by_default(monkeypatch):
    monkeypatch.setattr(yt_dlp_base, "settings", SimpleNamespace(DEBUG=False))
    monkeypatch.delenv("TA_YTDLP_PROXY", raising=False)
    assert "proxy" not in YtWrap({}).obs
