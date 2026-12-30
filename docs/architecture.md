# Architecture

## Scope

This is a reference architecture for real-time event processing. It is not a diagram of Orbistats' internal production systems.

## Components

1. **Source adapter** receives authorized source messages and maps only verified fields.
2. **Bounded queue** decouples arrival from processing and applies backpressure.
3. **Validator** rejects malformed records and records a quarantine reason.
4. **Normalizer** builds the repository-owned canonical envelope.
5. **Handler** represents downstream processing logic.
6. **Event store** persists accepted events with a unique event ID.
7. **Quarantine store** retains invalid or repeatedly failing records for investigation.

## Delivery and identity

The demo assumes that incoming records may be delivered more than once. A stable `event_id` is used as a unique key. For a real provider, prefer a documented stable identifier. If none exists, design a deterministic key from verified contract fields and document its limitations.

## Scaling path

The process-local `asyncio.Queue` can be replaced by Kafka or RabbitMQ when durable multi-node buffering is required. PostgreSQL can replace SQLite for shared transactional storage. Partition keys, ordering guarantees, retention, replay, and consumer-group behavior must be selected from actual workload and source requirements—not assumed.
