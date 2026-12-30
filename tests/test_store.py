from sports_pipeline.models import IncomingEvent, CanonicalEvent
from sports_pipeline.store import EventStore


def make_event(event_id="synthetic-1"):
    raw = {
        "event_id": event_id, "sport": "football", "event_type": "score_update",
        "fixture_id": "fixture-1", "occurred_at": "2026-12-30T10:15:00Z",
        "source": "synthetic", "payload": {"home_score": 1},
    }
    return CanonicalEvent.normalize(IncomingEvent.from_dict(raw))


def test_insert_is_idempotent():
    store = EventStore()
    assert store.insert_if_new(make_event()) is True
    assert store.insert_if_new(make_event()) is False
    assert store.event_count() == 1
    store.close()


def test_quarantine_persists_reason():
    store = EventStore()
    store.quarantine('{"bad":true}', "missing event_id")
    assert store.quarantine_count() == 1
    store.close()
