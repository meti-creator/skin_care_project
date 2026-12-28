import sqlite3
from contextlib import closing
from zipfile import ZipFile

import pytest

from script.catalog import build, search, skin_breakdown, summarize


def test_catalog_replay_and_review_groups(tmp_path):
    archive = tmp_path / "sample.zip"
    database = tmp_path / "sample.db"
    with ZipFile(archive, "w") as z:
        z.writestr("product_info.csv", (
            "product_id,brand_name,product_name,primary_category,secondary_category,tertiary_category,size,ingredients\n"
            "P1,Example,Day SPF,Skincare,Sun Care,Sunscreen,50 ml,\n"
            "P2,Example,Cream,Skincare,Moisturizers,,30 ml,\n"
            "P3,Example,Shampoo,Hair,,,100 ml,\n"
        ))
        z.writestr("reviews_1.csv", (
            "product_id,rating,skin_type,skin_tone\n"
            "P1,5,Oily,deep\nP1,5,oily,deep\nP1,2,oily,medium\n"
            "P1,6,oily,deep\nP3,3,dry,light\n"
        ))
        z.writestr("reviews_2.csv", (
            "product_id,rating,skin_type,skin_tone\n"
            "P1,1.0,dry,deep\nP1,2,,\n"
        ))
    for _ in range(2):
        stats = build(archive, database)
        assert stats == dict(products=2, rows=7, outside_catalog=1, invalid_rating=1, ratings=5)
    assert search(database, "sunscreen", "oily", "Deep")[0][-2:] == (5, 2)
    assert search(database, skin="oily")[0][-2:] == (4, 3)
    assert search(database, tone="deep")[0][-2:] == (3.67, 3)
    assert search(database)[0][-2:] == (3, 5)
    assert search(database, "Day", "oily", "deep", minimum=3) == []
    breakdown = dict(skin_breakdown(database, "p1"))
    assert list(breakdown) == ["oily", "dry", "unknown"]
    assert breakdown["oily"].mean == 4
    assert breakdown["oily"].negative == pytest.approx(1 / 3)
    assert breakdown["oily"].positive == pytest.approx(2 / 3)
    filtered = dict(skin_breakdown(database, "P1", tone="DEEP", minimum=2))
    assert filtered == {"oily": summarize([0, 0, 0, 0, 2])}
    assert skin_breakdown(database, "P2") == []
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT count(*) FROM products").fetchone() == (2,)
    with ZipFile(archive, "w") as z:
        z.writestr("product_info.csv", "wrong_header\n")
    with pytest.raises(ValueError, match="missing columns"):
        build(archive, database)
    assert search(database)[0][-2:] == (3, 5)


def test_confidence_limits():
    single = summarize([0, 0, 0, 0, 1])
    assert (single.lower, single.upper) == (1, 5)
    group = summarize([1, 0, 3, 2, 30])
    assert group.mean == pytest.approx(168 / 36)
    assert group.lower == pytest.approx(3.7613, abs=0.0001)
    assert group.upper == 5
    assert summarize([10, 0, 30, 20, 300]).lower > group.lower
    with pytest.raises(ValueError):
        summarize([0] * 5)


def test_ranking_scores_all_eligible_products_before_limit(tmp_path):
    database = tmp_path / "ranking.db"
    with closing(sqlite3.connect(database)) as db:
        db.execute("CREATE TABLE products(product_id, brand, name, subcategory, product_type)")
        db.execute("CREATE TABLE rating_counts(product_id, skin_type, skin_tone, stars, reviews)")
        for pid, stars, reviews in [
            ("small", 5, 2), ("supported", 4, 100),
            *((str(i), 2, 200) for i in range(11)),
        ]:
            db.execute("INSERT INTO products VALUES (?, 'Test', 'Demo', NULL, NULL)", (pid,))
            db.execute("INSERT INTO rating_counts VALUES (?, 'oily', 'deep', ?, ?)",
                       (pid, stars, reviews))
        db.commit()
    assert search(database, rank="mean")[0][0] == "small"
    assert search(database, rank="count")[0][0] == "0"
    assert search(database)[0][0] == "supported"
    assert len(search(database)) == 10
    assert search(database, minimum=201) == []
