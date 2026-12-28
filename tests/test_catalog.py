import sqlite3
from contextlib import closing
from zipfile import ZipFile

import pytest

from script.catalog import build, search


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
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT count(*) FROM products").fetchone() == (2,)
    with ZipFile(archive, "w") as z:
        z.writestr("product_info.csv", "wrong_header\n")
    with pytest.raises(ValueError, match="missing columns"):
        build(archive, database)
    assert search(database)[0][-2:] == (3, 5)
