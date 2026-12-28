import asyncio
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from types import SimpleNamespace

from script.ingest import ingest, read_channel


def test_channel_input(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: " @example ")
    assert read_channel([]) == "@example"
    assert read_channel(["@other"]) == "@other"


async def sample(*texts):
    for i, text in enumerate(texts, 1):
        yield SimpleNamespace(id=i, raw_text=text, date=datetime(2026, 1, 1, tzinfo=timezone.utc),
                              edit_date=None, fwd_from=None, media=None)


def test_restart_and_change(tmp_path):
    path = tmp_path / "test.db"
    def run(channel, *texts):
        with closing(sqlite3.connect(path)) as db:
            return asyncio.run(ingest(db, channel, sample(*texts)))

    post = "DEMO P001 1500 birr"
    assert run(1, post, None, post + " extra") == dict(
        scanned=3, inserted=1, duplicates=0, skipped=2)
    assert run(1, post)["duplicates"] == 1
    assert run(2, post)["inserted"] == 1
    assert run(1, "DEMO P001 1800 ብር")["inserted"] == 1
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT count(*) FROM observations").fetchone() == (3,)
