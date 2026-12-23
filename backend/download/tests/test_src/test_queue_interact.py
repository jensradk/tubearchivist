"""tests for PendingInteract status updates"""

from download.src import queue_interact
from download.src.queue_interact import PendingInteract


class FakeWrap:
    """capture ElasticWrap posts"""

    posted: list = []

    def __init__(self, path):
        self.path = path

    def post(self, data=None):
        """record payload"""
        FakeWrap.posted.append((self.path, data))
        return {}, 200


def _patch(monkeypatch):
    FakeWrap.posted = []
    monkeypatch.setattr(queue_interact, "ElasticWrap", FakeWrap)


def test_ignore_stamps_timestamp(monkeypatch):
    _patch(monkeypatch)
    PendingInteract("abcdefghijk", "ignore").update_status()
    _, data = FakeWrap.posted[0]
    assert data["doc"]["status"] == "ignore"
    assert isinstance(data["doc"]["timestamp"], int)


def test_pending_keeps_timestamp(monkeypatch):
    _patch(monkeypatch)
    PendingInteract("abcdefghijk", "pending").update_status()
    _, data = FakeWrap.posted[0]
    assert data["doc"] == {"status": "pending"}


def test_bulk_ignore_stamps_timestamp(monkeypatch):
    _patch(monkeypatch)
    PendingInteract(status="pending").update_bulk(
        channel_id=None, vid_type=None, new_status="ignore"
    )
    _, data = FakeWrap.posted[0]
    source = data["script"]["source"]
    assert "ctx._source.status = 'ignore'" in source
    assert "ctx._source.timestamp = " in source
