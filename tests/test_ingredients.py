import csv
import sqlite3
from contextlib import closing

import pytest

from script.ingredients import export, parse_ingredients, product_report


def test_ingredient_boundaries():
    raw = ["Avobenzone, 3%, Zinc Oxide 6.90%Water, 1,2-Hexanediol, Color (red, blue),"
           " Glycerine, Parfum* (Fragrance), 20% Zinc Oxide, Titanium Dioxide (4%)."]
    status, items = parse_ingredients(str(raw))
    assert status == "parsed"
    assert [(i.name, i.percent) for i in items] == [
        ("avobenzone", "3"), ("zinc oxide", "6.90"), ("water", ""),
        ("1,2-hexanediol", ""), ("color (red, blue)", ""),
        ("glycerin", ""), ("fragrance", ""), ("zinc oxide", "20"),
        ("titanium dioxide", "4"),
    ]
    assert items[-2].original == "20% Zinc Oxide"


@pytest.mark.parametrize("raw, status", [
    (None, "missing"), ("[]", "missing"), ("['A','B']", "multiple sections"),
    ("['Water, Extract (A']", "invalid"), ("not a list", "invalid"),
])
def test_unusable_lists(raw, status):
    assert parse_ingredients(raw) == (status, [])


def test_ingredient_report(tmp_path):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE products(product_id,brand,name,size,ingredients,subcategory,product_type)")
        db.execute("CREATE TABLE rating_counts(product_id,skin_type,skin_tone,stars,reviews)")
        db.executemany("INSERT INTO products VALUES (?,'Sample',?,NULL,?,NULL,NULL)", [
            ("P1", "Sunscreen", "['Dimethicone Crosspolymer, Glycerin. May contain: Parfum']"),
            ("P2", "Sunscreen", None), ("P3", "Soap", "['Water']"),
        ])
        db.executemany("INSERT INTO rating_counts VALUES ('P1','oily',?,?,?)",
                       [("deep", 4, 7), ("light", 1, 20)])
        report = product_report(db, "p1", "Oily", "deep")
        assert "4.00/5 | 7 reviews" in report
        assert "Humectant" in report and "Occlusive" not in report
        assert "fragrance" not in report
        assert "No matching reviews" in product_report(db, "P1", "dry")
        path = tmp_path / "test.csv"
        assert export(db, path) == {"optional section omitted": 1, "missing": 1}
        with path.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 3
        assert {r["product_id"] for r in rows} == {"P1", "P2"}
