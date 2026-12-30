from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from .processor import EventPipeline
from .store import EventStore


def synthetic_events() -> list[dict]:
    """Return fictional records created only for this repository's demo."""
    stamp = "2026-12-30T10:15:00Z"
    base = [
        {
            "event_id": "synthetic-football-001-score-001",
            "sport": "football", "event_type": "score_update",
            "fixture_id": "synthetic-fixture-football-001",
            "occurred_at": stamp, "source": "synthetic-demo",
            "payload": {"home_score": 1, "away_score": 0},
        },
        {
            "event_id": "synthetic-cricket-001-status-001",
            "sport": "cricket", "event_type": "match_status",
            "fixture_id": "synthetic-fixture-cricket-001",
            "occurred_at": stamp, "source": "synthetic-demo",
            "payload": {"status": "IN_PROGRESS", "note": "fictional sample"},
        },
        {
            "event_id": "synthetic-basketball-001-score-001",
            "sport": "basketball", "event_type": "score_update",
            "fixture_id": "synthetic-fixture-basketball-001",
            "occurred_at": stamp, "source": "synthetic-demo",
            "payload": {"home_score": 42, "away_score": 39},
        },
    ]
    return base + [base[0], {"event_id": "bad-sample", "sport": "football"}]


async def run_demo() -> None:
    store = EventStore()
    pipeline = EventPipeline(store, worker_count=3, queue_size=8)
    await pipeline.start()
    await pipeline.submit_many(synthetic_events())
    await pipeline.flush()
    print("Pipeline started")
    print(
        f"accepted={pipeline.stats.accepted} "
        f"duplicates={pipeline.stats.duplicates} "
        f"quarantined={pipeline.stats.quarantined}"
    )
    await pipeline.stop()
    store.close()
    print("Pipeline stopped")


if __name__ == "__main__":
    asyncio.run(run_demo())
