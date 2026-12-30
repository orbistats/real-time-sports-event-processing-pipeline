# Source adapter guide

A source adapter is the only component that should know a provider's wire protocol.

## Adapter responsibilities

- Authenticate using the exact documented mechanism.
- Respect documented request, connection, and subscription limits.
- Parse the documented response format.
- Preserve provider identifiers and provenance.
- Map verified source fields into `IncomingEvent`.
- Surface transport errors and reconnect state.
- Avoid inventing event types, sequence numbers, cursors, or snapshot behavior.

## Orbistats integration note

Consult the current [Orbistats developer documentation](https://doc.orbistats.com/) and the relevant [API overview](https://orbistats.com/api/) before implementing an adapter. This repository intentionally contains no guessed Orbistats route, method, payload, response schema, or authentication example.

## Example mapping pseudocode

```python
# Pseudocode only: replace keys with fields verified in your provider contract.
incoming = IncomingEvent(
    event_id=verified_source_event_id,
    sport=verified_sport_value,
    event_type=verified_event_type,
    fixture_id=verified_fixture_identifier,
    occurred_at=verified_timestamp,
    source="your-adapter-name",
    payload=approved_payload_subset,
)
```
