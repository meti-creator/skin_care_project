import sqlite3
from contextlib import closing
from pathlib import Path

import pytest


@pytest.fixture
def db():
    schema = Path(__file__).resolve().parents[1] / "script" / "price_comparison.sql"
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(schema.read_text(encoding="utf-8"))
        yield connection


def test_compare_only_like_units_and_variants(db):
    db.executemany("INSERT INTO offers VALUES (?, ?, ?, ?, ?)", [
        ("A", "small", 50, "ml", 1500),
        ("A", "large", 75, "ml", 1950),
        ("A", "tie", 100, "ml", 2600),
        ("A", "mass", 50, "g", 1900),
        ("B", "tinted", 50, "ml", 2200),
        ("A", "unknown price", 50, "ml", None),
        ("A", "unknown size", None, None, 1000),
    ])
    rows = db.execute("SELECT seller, price_etb, etb_per_100, unit_price_rank FROM price_comparison")
    assert {seller: values for seller, *values in rows} == {
        "small": [1500, 3000, 2], "large": [1950, 2600, 1], "tie": [2600, 2600, 1],
        "mass": [1900, 3800, 1], "tinted": [2200, 4400, 1],
        "unknown price": [None, None, None], "unknown size": [1000, None, None],
    }


@pytest.mark.parametrize("size, unit, price", [
    (0, "ml", 100), (20, None, 100), (None, "g", 100),
    (50, "oz", 100), (50, "g", -100), (50, "ml", "unknown"),
])
def test_invalid_offers_are_rejected(db, size, unit, price):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO offers VALUES ('A', 'shop', ?, ?, ?)", (size, unit, price))
