import pytest
from sports_pipeline.models import IncomingEvent, CanonicalEvent, ValidationError


def valid_event():
    return {
        "event_id": "synthetic-1", "sport": "FOOTBALL",
        "event_type": "score_update", "fixture_id": "fixture-x",
        "occurred_at": "2026-12-30T10:15:00Z", "source": "synthetic",
        "payload": {"home_score": 1, "away_score": 0},
    }


def test_normalizes_sport_and_timestamp():
    event = IncomingEvent.from_dict(valid_event())
    canonical = CanonicalEvent.normalize(event)
    assert canonical.sport == "football"
    assert canonical.schema_version == 1
    assert canonical.occurred_at.endswith("Z")


@pytest.mark.parametrize("field", ["event_id", "sport", "event_type", "fixture_id", "occurred_at", "source"])
def test_missing_required_field_is_rejected(field):
    raw = valid_event()
    raw.pop(field)
    with pytest.raises(ValidationError):
        IncomingEvent.from_dict(raw)


def test_naive_timestamp_is_rejected():
    raw = valid_event()
    raw["occurred_at"] = "2026-12-30T10:15:00"
    with pytest.raises(ValidationError):
        IncomingEvent.from_dict(raw)


def test_payload_must_be_object():
    raw = valid_event()
    raw["payload"] = ["not", "an", "object"]
    with pytest.raises(ValidationError):
        IncomingEvent.from_dict(raw)
