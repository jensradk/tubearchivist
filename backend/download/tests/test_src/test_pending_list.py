"""tests for PendingList functions"""

import json
from datetime import datetime, timezone

from download.src.queue import PendingList, is_filtered_out


def test_returns_scientific_timestamp_if_present():
    video_data = {"timestamp": 1.5135732e9}
    result = PendingList._extract_published(video_data)
    assert result == 1513573200


def test_returns_scientific_timestamp_string_if_present():
    video_data = {"timestamp": "1.5135732e9"}
    result = PendingList._extract_published(video_data)
    assert result == 1513573200


def test_returns_timestamp_if_present():
    video_data = {"timestamp": 1508457600}
    result = PendingList._extract_published(video_data)
    assert result == 1508457600


def test_returns_iso_date_if_upload_date_present():
    video_data = {"upload_date": "20171020"}
    result = PendingList._extract_published(video_data)

    dt = datetime.fromtimestamp(result, tz=timezone.utc)
    assert dt.year == 2017
    assert dt.month == 10
    assert dt.day == 20
    assert dt.hour == 0
    assert dt.minute == 0
    assert dt.second == 0


def test_returns_None_if_no_date_info():
    video_data = {}

    result = PendingList._extract_published(video_data)

    assert result is None


def test_is_filtered_out_no_filters():
    assert is_filtered_out("Any Title", {}) is False


def test_is_filtered_out_include_match():
    overwrites = {"subscriptions_title_include": "^Let's Play"}
    assert is_filtered_out("Let's Play Ep 1", overwrites) is False


def test_is_filtered_out_include_no_match():
    overwrites = {"subscriptions_title_include": "^Let's Play"}
    assert is_filtered_out("Unrelated Vlog", overwrites) is True


def test_is_filtered_out_include_case_insensitive():
    overwrites = {"subscriptions_title_include": "let's play"}
    assert is_filtered_out("LET'S PLAY Ep 2", overwrites) is False


def test_is_filtered_out_exclude_match():
    overwrites = {"subscriptions_title_exclude": "#shorts"}
    assert is_filtered_out("Funny clip #Shorts", overwrites) is True


def test_is_filtered_out_exclude_no_match():
    overwrites = {"subscriptions_title_exclude": "#shorts"}
    assert is_filtered_out("Full Episode", overwrites) is False


def test_is_filtered_out_exclude_wins_over_include():
    overwrites = {
        "subscriptions_title_include": "Episode",
        "subscriptions_title_exclude": "trailer",
    }
    assert is_filtered_out("Episode 5 Trailer", overwrites) is True


def test_is_filtered_out_invalid_include_fails_open():
    overwrites = {"subscriptions_title_include": "["}
    assert is_filtered_out("Any Title", overwrites) is False


def test_is_filtered_out_invalid_exclude_fails_open():
    overwrites = {"subscriptions_title_exclude": "["}
    assert is_filtered_out("Any Title", overwrites) is False


def test_is_filtered_out_empty_strings_are_unset():
    overwrites = {
        "subscriptions_title_include": "",
        "subscriptions_title_exclude": "",
    }
    assert is_filtered_out("Any Title", overwrites) is False


CHANNEL_VIDEO_DATA = {
    "id": "test12345ab",
    "title": "Let's Play Ep 1",
    "channel": "Test Channel",
    "channel_id": "UCtest123",
    "duration": 500,
    "timestamp": 1508457600,
}


def _make_pending_list(apply_filters, channel_overwrites):
    """build instance without __init__ to avoid ES connection"""
    pending = PendingList.__new__(PendingList)
    pending.apply_filters = apply_filters
    pending.channel_overwrites = channel_overwrites
    pending.all_channels = []
    pending.filtered = 0
    return pending


def test_parse_entry_tags_non_matching_as_ignore():
    overwrites = {"UCtest123": {"subscriptions_title_include": "^Other"}}
    pending = _make_pending_list(True, overwrites)
    result = pending._parse_entry("test12345ab", dict(CHANNEL_VIDEO_DATA))
    assert result["status"] == "ignore"
    assert pending.filtered == 1


def test_parse_entry_keeps_matching_untagged():
    overwrites = {"UCtest123": {"subscriptions_title_include": "^Let's"}}
    pending = _make_pending_list(True, overwrites)
    result = pending._parse_entry("test12345ab", dict(CHANNEL_VIDEO_DATA))
    assert "status" not in result
    assert pending.filtered == 0


def test_parse_entry_skips_filter_when_disabled():
    overwrites = {"UCtest123": {"subscriptions_title_include": "^Other"}}
    pending = _make_pending_list(False, overwrites)
    result = pending._parse_entry("test12345ab", dict(CHANNEL_VIDEO_DATA))
    assert "status" not in result


class FakeElasticWrap:
    """capture bulk payloads instead of hitting ES"""

    captured: list[str] = []

    def __init__(self, path):
        self.path = path

    def post(self, payload, ndjson=False):
        FakeElasticWrap.captured.append(payload)
        return {"errors": False}, 200


def test_add_to_pending_respects_item_status(monkeypatch):
    monkeypatch.setattr("download.src.queue.ElasticWrap", FakeElasticWrap)
    pending = PendingList.__new__(PendingList)
    pending.task = None
    pending.auto_start = True
    pending.filtered = 0
    pending.missing_videos = [
        {"youtube_id": "vid_pending1"},
        {"youtube_id": "vid_ignored1", "status": "ignore"},
    ]
    added = pending.add_to_pending()

    payload = FakeElasticWrap.captured[-1]
    lines = [json.loads(i) for i in payload.strip().split("\n")]
    docs = lines[1::2]
    assert docs[0]["status"] == "pending"
    assert docs[0]["auto_start"] is True
    assert docs[1]["status"] == "ignore"
    assert docs[1]["auto_start"] is False
    assert added == 2
