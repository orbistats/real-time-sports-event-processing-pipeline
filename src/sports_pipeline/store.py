from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import RLock
from .models import CanonicalEvent


class EventStore:
    """Small durable local store; use a broker/database for multi-node production."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self._lock = RLock()
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                event_json TEXT NOT NULL,
                stored_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS quarantine (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                raw_json TEXT NOT NULL,
                reason TEXT NOT NULL,
                stored_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self._db.commit()

    def insert_if_new(self, event: CanonicalEvent) -> bool:
        with self._lock, self._db:
            cursor = self._db.execute(
                "INSERT OR IGNORE INTO events(event_id, event_json) VALUES (?, ?)",
                (event.event_id, event.to_json()),
            )
            return cursor.rowcount == 1

    def quarantine(self, raw_json: str, reason: str) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO quarantine(raw_json, reason) VALUES (?, ?)",
                (raw_json, reason),
            )

    def event_count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM events").fetchone()[0])

    def quarantine_count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0])

    def all_events(self) -> list[dict]:
        import json
        with self._lock:
            rows = self._db.execute("SELECT event_json FROM events ORDER BY rowid").fetchall()
        return [json.loads(row[0]) for row in rows]

    def close(self) -> None:
        with self._lock:
            self._db.close()
