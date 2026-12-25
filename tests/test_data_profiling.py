import sqlite3
from contextlib import closing

from script.data_profiling import profile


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
    assert total.duplicate_keys == 0 and total.repeated_text == 1
    assert total.price_hits == 5 and total.skin_and_price == 2
    assert total.price_pct_all == 62.5 and total.price_pct_text == 83.3
    assert result.price_pct_text.isna().iloc[-1]
    assert "message_text" not in result.columns
