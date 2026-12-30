import asyncio
import pytest
from sports_pipeline.demo import synthetic_events
from sports_pipeline.processor import EventPipeline
from sports_pipeline.store import EventStore


@pytest.mark.asyncio
async def test_pipeline_accepts_deduplicates_and_quarantines():
    store = EventStore()
    pipeline = EventPipeline(store, worker_count=3, queue_size=2)
    await pipeline.start()
    await pipeline.submit_many(synthetic_events())
    await pipeline.flush()
    assert pipeline.stats.accepted == 3
    assert pipeline.stats.duplicates == 1
    assert pipeline.stats.quarantined == 1
    assert store.event_count() == 3
    assert store.quarantine_count() == 1
    await pipeline.stop()
    store.close()


@pytest.mark.asyncio
async def test_handler_retry_then_success():
    attempts = {"count": 0}

    async def flaky_handler(event):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise RuntimeError("temporary test failure")

    store = EventStore()
    pipeline = EventPipeline(store, handler=flaky_handler, max_retries=2, base_retry_seconds=0)
    await pipeline.start()
    await pipeline.submit(synthetic_events()[0])
    await pipeline.flush()
    assert pipeline.stats.accepted == 1
    assert pipeline.stats.retried == 1
    await pipeline.stop()
    store.close()


def test_invalid_configuration_rejected():
    with pytest.raises(ValueError):
        EventPipeline(EventStore(), worker_count=0)
