import asyncio
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from types import SimpleNamespace

from script.data_profiling import profile
from script.historical_ingestion import prepare_schema, save_history


def test_profile(tmp_path):
    path = tmp_path / "example.db"
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE telegram_messages(channel_id, message_id, message_date, message_text, has_media)")
        assert profile(path).iloc[0].messages == 0
        db.executemany("INSERT INTO telegram_messages VALUES (?, ?, '2026-12-01', ?, 1)", [
            (1, 1, "SPF50 1,500br"), (1, 2, "SPF50 1,500br"),
            (1, 3, "ዋጋ 1500 ብር"), (1, 4, "ETB: 2000"),
            (1, 5, "1500 birr"), (1, 6, "50 ml"), (2, 1, None), (2, 2, "  "),
        ])
        db.commit()
    result = profile(path)
    total = result.iloc[0]
    assert total.messages == 8 and total.missing_text == 2
    assert total.media_without_text == 2 and total.album_context_available == 0
    assert total.duplicate_keys == 0 and total.repeated_text == 1
    assert total.price_hits == 5 and total.skin_and_price == 2
    assert total.price_pct_all == 62.5 and total.price_pct_text == 83.3
    assert result.price_pct_text.isna().iloc[-1]
    assert "message_text" not in result.columns


def test_album_replay_and_local_date(tmp_path):
    path = tmp_path / "history.db"
    stamp = datetime(2026, 12, 1, 22, tzinfo=timezone.utc)
    album = 9007199254740993

    async def messages(channel, limit):
        assert limit == 100
        for mid, group, text in [(1, album, ""), (2, album, "100 birr"),
                                 (3, album - 1, " "), (4, None, None)]:
            yield SimpleNamespace(id=mid, date=stamp, text=text, grouped_id=group,
                                  media=True if group else None, edit_date=None)

    with closing(sqlite3.connect(path)) as db:
        db.execute("""CREATE TABLE telegram_messages(
            channel_id INTEGER, message_id INTEGER, message_date TEXT,
            message_text TEXT, has_media INTEGER, edited_at TEXT,
            PRIMARY KEY(channel_id, message_id))""")
        db.execute("INSERT INTO telegram_messages VALUES (1,1,?,NULL,1,NULL)", (stamp.isoformat(),))
        prepare_schema(db)
        prepare_schema(db)
        client = SimpleNamespace(iter_messages=messages)
        channel = SimpleNamespace(id=1, title="Synthetic")
        for _ in range(2):
            asyncio.run(save_history(client, db, channel))
        db.execute("INSERT INTO telegram_messages VALUES (2,1,'invalid',NULL,1,NULL,?)", (str(album),))
        db.commit()
        assert db.execute("SELECT message_text, grouped_id FROM telegram_messages WHERE channel_id=1 AND message_id=1").fetchone() == (None, str(album))

    total = profile(path).iloc[0]
    assert total.messages == 5 and total.with_text == 1
    assert total.media_without_text == 3 and total.no_text_or_media == 1
    assert total.album_context_available == 1 and total.price_hits == 1
    assert total.invalid_dates == 1 and str(total.first_date_eat) == "2026-12-02"
