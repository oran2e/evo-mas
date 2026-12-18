from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from mas.memory.store import MAX_RECORDS, MemoryStore


@pytest.fixture
def tmp_path():
    with TemporaryDirectory(prefix="mvp-memory-stats-") as directory:
        yield Path(directory).resolve()


def test_stats_empty_and_mixed_records(tmp_path):
    store = MemoryStore(tmp_path, "coder")
    assert store.stats() == {
        "total": 0,
        "verified": 0,
        "unverified": 0,
        "success": 0,
        "failure": 0,
        "capacity": MAX_RECORDS,
    }
    store.record("t1", "goal one", "success", "lesson one", verified=True)
    store.record("t2", "goal two", "failure", "lesson two", verified=True)
    store.record("t3", "goal three", "success", "lesson three", verified=False)
    assert store.stats() == {
        "total": 3,
        "verified": 2,
        "unverified": 1,
        "success": 2,
        "failure": 1,
        "capacity": MAX_RECORDS,
    }


def test_retrieve_early_exits_and_still_validates_corrupt_storage(tmp_path):
    store = MemoryStore(tmp_path, "reviewer")
    store.record("t1", "修复缓存 cache", "success", "增加回归测试", verified=True)
    assert store.retrieve("cache", limit=0) == []
    assert store.retrieve("!!! --- ???", limit=3) == []
    assert len(store.retrieve("缓存", limit=3)) == 1

    # Corrupting the backing file must still fail closed on limit=0, punctuation queries, and stats().
    (tmp_path / "reviewer.json").write_text("{corrupt", encoding="utf-8")
    with pytest.raises(ValueError):
        store.retrieve("cache", limit=0)
    with pytest.raises(ValueError):
        store.retrieve("!!!", limit=3)
    with pytest.raises(ValueError):
        store.stats()
