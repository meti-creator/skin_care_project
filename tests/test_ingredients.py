import csv
import sqlite3
from contextlib import closing

import pytest

from script.ingredients import export, parse_ingredients, preference_check, product_report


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


def test_preferences_match_exact_names_even_without_notes():
    _, items = parse_ingredients("['Glycerol, Parfum, Ethylhexylglycerin, Dimethicone Crosspolymer']")
    result = preference_check(items, [" Glycerine ", "ethylhexylglycerin"], ["fragrance", "dimethicone"])
    assert "  Prefer glycerin: listed" in result
    assert "  Prefer ethylhexylglycerin: listed" in result
    assert "  Avoid fragrance: listed" in result
    assert "  Avoid dimethicone: no exact match - verify the package" in result
    with pytest.raises(ValueError, match="Conflicting preferences"):
        preference_check(items, ["parfum"], ["FRAGRANCE"])
    with pytest.raises(ValueError, match="non-empty"):
        preference_check(items, [""], [])


def test_evidence_export_preserves_unknown_entries_and_sources(tmp_path):
    path = tmp_path / "sample.csv"
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE products(product_id,brand,name,size,ingredients,subcategory,product_type)")
        db.execute("INSERT INTO products VALUES ('P1','Demo','Sunscreen',NULL,?,NULL,NULL)",
                   ("['Ethylhexyl Salicylate 5%, Unfamiliar, Benzophenone-3']",))
        for _ in range(2):
            assert export(db, path) == {"parsed": 1}
    with closing(sqlite3.connect(path.with_suffix(".db"))) as kb:
        assert kb.execute("PRAGMA foreign_key_check").fetchall() == []
        rows = kb.execute("""SELECT original, normalized, percent, role, source
                             FROM ingredient_report ORDER BY position""").fetchall()
        assert len(rows) == 3
        assert rows[0][:4] == ("Ethylhexyl Salicylate 5%", "octisalate", "5", "UV filter")
        assert "dermnetnz.org" in rows[0][4]
        assert rows[1] == ("Unfamiliar", "unfamiliar", None, None, None)
        assert rows[2][1] == "oxybenzone" and "aad.org" in rows[2][4]
        with pytest.raises(sqlite3.IntegrityError):
            kb.execute("INSERT INTO ingredient_notes VALUES ('glycerin','a','b','aad')")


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
        flags = product_report(db, "p1", "oily", "deep", ["glycerin"], ["parfum"])
        assert "Avoid fragrance: no exact match" in flags
        assert "Research notes for 1 of 2" in flags
        assert "4.00/5 | 7 reviews" in flags
        assert "Unknown - no usable ingredient list" in product_report(db, "P2", avoid=["parfum"])
        assert "No matching reviews" in product_report(db, "P1", "dry")
        path = tmp_path / "test.csv"
        assert export(db, path) == {"optional section omitted": 1, "missing": 1}
        with path.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 3
        assert {r["product_id"] for r in rows} == {"P1", "P2"}
