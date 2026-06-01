
import os
import json
from datetime import datetime, timezone
from tinydb import TinyDB, Query
from tinydb.storages import JSONStorage
from tinydb.operations import set as tdb_set
from config import config
from utils.logger import get_logger

log = get_logger("database")
os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)


class UTF8JSONStorage(JSONStorage):
    """TinyDB storage that always reads/writes UTF-8 — fixes Windows cp1252 crash."""
    def __init__(self, path, **kwargs):
        # Force UTF-8 encoding regardless of platform locale
        kwargs['encoding'] = 'utf-8'
        super().__init__(path, **kwargs)

    def write(self, data):
        self._handle.seek(0)
        serialized = json.dumps(data, indent=2, ensure_ascii=False)
        self._handle.write(serialized)
        self._handle.flush()
        self._handle.truncate()


_db = TinyDB(config.DB_PATH, storage=UTF8JSONStorage)
_history_table = _db.table("search_history")
_content_table = _db.table("generated_content")
_cache_table   = _db.table("trend_cache")

Q = Query()


# ── Search history ────────────────────────────────────────────────────────────

def add_search(topic: str, result_count: int = 0):
    _history_table.insert({
        "topic":        topic,
        "result_count": result_count,
        "timestamp":    datetime.now(timezone.utc).isoformat()
    })
    log.debug("History: recorded search '%s'", topic)


def get_recent_searches(limit: int = 20) -> list:
    rows = _history_table.all()
    rows.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
    return rows[:limit]


# ── Generated content history ─────────────────────────────────────────────────

def save_generated(topic: str, idea: str, content: dict):
    _content_table.insert({
        "topic":     topic,
        "idea":      idea,
        "content":   content,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })


def get_generated_history(limit: int = 50) -> list:
    rows = _content_table.all()
    rows.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
    return rows[:limit]


def get_generated_for_topic(topic: str) -> list:
    rows = _content_table.search(Q.topic.test(
        lambda t: topic.lower() in t.lower()
    ))
    rows.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
    return rows


# ── Trend offline cache ───────────────────────────────────────────────────────

def save_trends_snapshot(source: str, data: list):
    existing = _cache_table.get(Q.source == source)
    payload = {
        "source":    source,
        "data":      data,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    if existing:
        _cache_table.update(payload, Q.source == source)
    else:
        _cache_table.insert(payload)
    log.debug("Trends snapshot saved for source='%s' (%d items)", source, len(data))


def get_trends_snapshot(source: str) -> list:
    row = _cache_table.get(Q.source == source)
    return row["data"] if row else []


def get_all_offline_trends() -> list:
    results = []
    for row in _cache_table.all():
        results.extend(row.get("data", []))
    return results


# ── Stats ────────────────────────────────────────────────────────────────────

def get_db_stats() -> dict:
    return {
        "searches":          len(_history_table),
        "generated_content": len(_content_table),
        "trend_snapshots":   len(_cache_table),
    }