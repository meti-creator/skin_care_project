import sqlite3
from contextlib import closing
from decimal import Decimal

import pytest

from script.product_matching import check_variant, cosine, extract, find_matches


def test_specs_and_prices_are_separate_from_words():
    row = extract("Example SPF50+ PA++++ 73.9 mL ዋጋ 2,500 ብር")
    assert row.words == {"example": 1}
    assert row.sizes == {(Decimal("73.9"), "ml")}
    assert row.spfs == {"50+"}
    assert row.pa == {"++++"}
    assert row.amounts == {2500}
    assert extract("Example ETB 3000 or 3500br").amounts == {3000, 3500}
    cream = extract("CeraVe Moisturizing Cream")
    assert not (cream.sizes or cream.spfs or cream.amounts)
    assert cosine({}, cream.words) == 0


@pytest.mark.parametrize("text, expected", [
    ("Example SPF50+ 20ml", "compatible"),
    ("Example SPF50 20ml", "conflict"),
    ("Example SPF50+ PA+++ 20 ml", "conflict"),
    ("Example SPF50+ 20g", "conflict"),
    ("Example SPF50+", "review"),
    ("Example 20ml", "review"),
    ("Example SPF50+ 20ml / 50ml", "review"),
    ("Example Tinted SPF50+ 20ml", "review"),
])
def test_variant_checks(text, expected):
    candidate = extract("Example SPF 50+ PA++++", "0.68 oz/ 20 mL")
    assert check_variant(extract(text), candidate)[0] == expected


def test_compatible_mini_beats_exact_name_with_wrong_size(tmp_path):
    db_path = tmp_path / "catalog.db"
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("CREATE TABLE products(product_id, brand, name, size)")
        db.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", [
            ("A", "Example!", "Daily Sunscreen SPF 40", "73.9 mL"),
            ("B", "Example!", "Mini Daily Sunscreen SPF 40", "20 mL"),
        ])
        db.commit()
    query = extract("Example Daily Sunscreen SPF40 20ml Price 2500 birr")
    mini, full = find_matches(query, db_path)
    assert mini.product_id == "B" and mini.status == "compatible"
    assert full.status == "conflict" and full.score > mini.score
    assert find_matches(extract("unrelated"), db_path) == []
