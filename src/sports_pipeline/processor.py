from __future__ import annotations

import asyncio
import json
import random
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Iterable

from .models import IncomingEvent, CanonicalEvent, ValidationError
from .store import EventStore


@dataclass
class PipelineStats:
    accepted: int = 0
    duplicates: int = 0
    quarantined: int = 0
    retried: int = 0
    processing_errors: int = 0


Handler = Callable[[CanonicalEvent], Awaitable[None]]


class EventPipeline:
    """Bounded async pipeline with validation, idempotency, retries and quarantine."""

    _STOP = object()

    def __init__(
        self,
        store: EventStore,
        worker_count: int = 2,
        queue_size: int = 100,
        max_retries: int = 2,
        base_retry_seconds: float = 0.01,
        handler: Handler | None = None,
    ) -> None:
        if worker_count < 1 or queue_size < 1 or max_retries < 0:
            raise ValueError("worker_count and queue_size must be positive; max_retries cannot be negative")
        self.store = store
        self.worker_count = worker_count
        self.queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=queue_size)
        self.max_retries = max_retries
        self.base_retry_seconds = base_retry_seconds
        self.handler = handler or self._noop_handler
        self.stats = PipelineStats()
        self._workers: list[asyncio.Task] = []
        self._started = False

    async def _noop_handler(self, event: CanonicalEvent) -> None:
        return None

    async def start(self) -> None:
        if self._started:
            return
        self._started = True
        self._workers = [
            asyncio.create_task(self._worker(), name=f"sports-event-worker-{i}")
            for i in range(self.worker_count)
        ]

    async def submit(self, raw: dict[str, Any]) -> None:
        if not self._started:
            raise RuntimeError("pipeline must be started before submit")
        await self.queue.put(raw)

    async def submit_many(self, events: Iterable[dict[str, Any]]) -> None:
        for event in events:
            await self.submit(event)

    async def _handle_with_retry(self, event: CanonicalEvent) -> None:
        for attempt in range(self.max_retries + 1):
            try:
                await self.handler(event)
                return
            except Exception:
                self.stats.processing_errors += 1
                if attempt >= self.max_retries:
                    raise
                self.stats.retried += 1
                delay = self.base_retry_seconds * (2 ** attempt)
                await asyncio.sleep(delay + random.uniform(0, delay * 0.1))

    async def _worker(self) -> None:
        while True:
            raw = await self.queue.get()
            try:
                if raw is self._STOP:
                    return
                try:
                    incoming = IncomingEvent.from_dict(raw)
                    canonical = CanonicalEvent.normalize(incoming, datetime.now(timezone.utc))
                except (ValidationError, TypeError, AttributeError) as exc:
                    try:
                        raw_text = json.dumps(raw, default=str)
                    except Exception:
                        raw_text = repr(raw)
                    self.store.quarantine(raw_text, str(exc))
                    self.stats.quarantined += 1
                    continue

                try:
                    await self._handle_with_retry(canonical)
                except Exception as exc:
                    self.store.quarantine(canonical.to_json(), f"handler_failed: {exc}")
                    self.stats.quarantined += 1
                    continue

                if self.store.insert_if_new(canonical):
                    self.stats.accepted += 1
                else:
                    self.stats.duplicates += 1
            finally:
                self.queue.task_done()

    async def flush(self) -> None:
        await self.queue.join()

    async def stop(self) -> None:
        if not self._started:
            return
        await self.flush()
        for _ in self._workers:
            await self.queue.put(self._STOP)
        await asyncio.gather(*self._workers)
        self._workers.clear()
        self._started = False
