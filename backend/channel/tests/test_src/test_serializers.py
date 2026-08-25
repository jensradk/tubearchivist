"""tests for channel serializers"""

import pytest
from channel.serializers import (
    ChannelOverwriteSerializer,
    validate_regex,
)
from rest_framework import serializers


def test_validate_regex_accepts_valid_pattern():
    assert validate_regex("^Let's Play") == "^Let's Play"


def test_validate_regex_rejects_invalid_pattern():
    with pytest.raises(serializers.ValidationError):
        validate_regex("[")


def test_overwrite_serializer_has_title_filter_fields():
    fields = ChannelOverwriteSerializer().fields
    assert "subscriptions_title_include" in fields
    assert "subscriptions_title_exclude" in fields


def test_overwrite_serializer_rejects_invalid_pattern():
    serializer = ChannelOverwriteSerializer(
        data={"subscriptions_title_include": "["}
    )
    assert serializer.is_valid() is False
    assert "subscriptions_title_include" in serializer.errors
