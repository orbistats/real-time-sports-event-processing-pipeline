from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping
import json


class ValidationError(ValueError):
    """Raised when an incoming event violates the demo's canonical contract."""


def _parse_timestamp(value: str, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} must be a non-empty ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValidationError(f"{field_name} must include a timezone")
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True, slots=True)
class IncomingEvent:
    event_id: str
    sport: str
    event_type: str
    fixture_id: str
    occurred_at: str
    source: str
    payload: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IncomingEvent":
        if not isinstance(data, Mapping):
            raise ValidationError("event must be an object")
        required = ("event_id", "sport", "event_type", "fixture_id", "occurred_at", "source")
        missing = [key for key in required if not data.get(key)]
        if missing:
            raise ValidationError(f"missing required fields: {', '.join(missing)}")
        for key in required:
            if not isinstance(data[key], str):
                raise ValidationError(f"{key} must be a string")
        _parse_timestamp(data["occurred_at"], "occurred_at")
        payload = data.get("payload", {})
        if not isinstance(payload, Mapping):
            raise ValidationError("payload must be a JSON object")
        try:
            json.dumps(payload)
        except (TypeError, ValueError) as exc:
            raise ValidationError("payload must contain JSON-serializable values") from exc
        return cls(
            event_id=data["event_id"].strip(),
            sport=data["sport"].strip().lower(),
            event_type=data["event_type"].strip(),
            fixture_id=data["fixture_id"].strip(),
            occurred_at=data["occurred_at"],
            source=data["source"].strip(),
            payload=dict(payload),
        )


@dataclass(frozen=True, slots=True)
class CanonicalEvent:
    event_id: str
    sport: str
    event_type: str
    fixture_id: str
    occurred_at: str
    received_at: str
    source: str
    schema_version: int
    payload: Mapping[str, Any]

    @classmethod
    def normalize(cls, event: IncomingEvent, received_at: datetime | None = None) -> "CanonicalEvent":
        received_at = received_at or datetime.now(timezone.utc)
        if received_at.tzinfo is None:
            raise ValidationError("received_at must be timezone-aware")
        occurred = _parse_timestamp(event.occurred_at, "occurred_at")
        return cls(
            event_id=event.event_id,
            sport=event.sport,
            event_type=event.event_type,
            fixture_id=event.fixture_id,
            occurred_at=occurred.isoformat().replace("+00:00", "Z"),
            received_at=received_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            source=event.source,
            schema_version=1,
            payload=dict(event.payload),
        )

    def to_json(self) -> str:
        return json.dumps({
            "event_id": self.event_id,
            "sport": self.sport,
            "event_type": self.event_type,
            "fixture_id": self.fixture_id,
            "occurred_at": self.occurred_at,
            "received_at": self.received_at,
            "source": self.source,
            "schema_version": self.schema_version,
            "payload": dict(self.payload),
        }, separators=(",", ":"), sort_keys=True)
