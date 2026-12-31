import sqlite3
from contextlib import closing
from io import StringIO

import pytest

from script.price_comparison import SCHEMA, compare, report


@pytest.fixture
def db():
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(SCHEMA.read_text(encoding="utf-8"))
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


HEADER = "variant_id,seller,size,unit,price_etb\n"


def test_csv_report_orders_by_unit_price_and_keeps_incomplete_rows():
    offers = StringIO(HEADER + 'A,"Shop, one",50,mL,1500\nA,B,75,ml,1950\n'
                      'A,C,25,ml,\nA,D,,,1000\n')
    lines = list(report(compare(offers)))
    assert lines[1:] == [
        "A | B | 75 ml | 1,950.00 | 2,600.00 / 100 ml | 1",
        "A | Shop, one | 50 ml | 1,500.00 | 3,000.00 / 100 ml | 2",
        "A | C | 25 ml | unknown | unknown | -",
        "A | D | unknown | 1,000.00 | unknown | -",
    ]


@pytest.mark.parametrize("bad_row", [
    "A,shop,20,g,nan", "A,shop,inf,g,3000", "A,shop,50,ml,0", "A,shop,,ml,1500",
    "A,shop,25,oz,1000", "A,shop,25,ml,1,500", ",shop,50,ml,500",
])
def test_bad_csv_row_reports_line_number(bad_row):
    with pytest.raises(ValueError, match="CSV line 3"):
        compare(StringIO(HEADER + "A,shop,20,g,900\n" + bad_row))


def test_missing_header():
    with pytest.raises(ValueError, match="header"):
        compare(StringIO("A,shop,20,g,900\n"))
