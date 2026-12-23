"""tests for SubscriptionScanner"""

import pytest
from download.src import subscriptions


class FakeTask:
    """minimal task stub"""

    def __init__(self, stopped=False):
        self.stopped = stopped

    def send_progress(self, *args, **kwargs):
        """ignore progress"""

    def is_stopped(self):
        """stop state"""
        return self.stopped


class FakeConfig:
    """stub AppConfig, avoid ES"""

    config = {"subscriptions": {"auto_start": False}}


def _patch(monkeypatch, channel_result, calls, slept):
    monkeypatch.setattr(subscriptions, "AppConfig", FakeConfig)
    monkeypatch.setattr(subscriptions, "sleep", slept.append)

    def channel_find_missing(self):
        calls.append("channel")
        if isinstance(channel_result, Exception):
            raise channel_result
        return channel_result

    def playlist_find_missing(self):
        calls.append("playlist")
        return 2

    monkeypatch.setattr(
        subscriptions.ChannelSubscription, "__init__", lambda s, task: None
    )
    monkeypatch.setattr(
        subscriptions.PlaylistSubscription, "__init__", lambda s, task: None
    )
    monkeypatch.setattr(
        subscriptions.ChannelSubscription, "find_missing", channel_find_missing
    )
    monkeypatch.setattr(
        subscriptions.PlaylistSubscription,
        "find_missing",
        playlist_find_missing,
    )


def test_scan_adds_channel_and_playlist(monkeypatch):
    calls, slept = [], []
    _patch(monkeypatch, 3, calls, slept)
    added = subscriptions.SubscriptionScanner(task=FakeTask()).scan()
    assert added == 5
    assert calls == ["channel", "playlist"]
    assert not slept


def test_playlists_scanned_after_wait_when_channel_scan_aborts(monkeypatch):
    calls, slept = [], []
    _patch(monkeypatch, ConnectionError("YouTube bot detection"), calls, slept)
    scanner = subscriptions.SubscriptionScanner(task=FakeTask())
    with pytest.raises(ConnectionError, match="bot detection"):
        scanner.scan()

    assert calls == ["channel", "playlist"]
    assert sum(slept) == scanner.BACKOFF_SECONDS


def test_stopped_task_skips_wait(monkeypatch):
    calls, slept = [], []
    _patch(monkeypatch, ConnectionError("YouTube bot detection"), calls, slept)
    scanner = subscriptions.SubscriptionScanner(task=FakeTask(stopped=True))
    with pytest.raises(ConnectionError):
        scanner.scan()

    assert calls == ["channel"]
    assert not slept
