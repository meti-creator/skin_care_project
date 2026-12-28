"""Build and search a local product catalog from the Sephora v2 archive."""
import argparse
import csv
import io
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

DATA = Path(__file__).resolve().parents[1] / "data"
ARCHIVE = DATA / "sephora-v2.zip"
DATABASE = DATA / "catalog.db"


def records(archive, name, required):
    with archive.open(name) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{name} missing columns: {sorted(missing)}")
        yield from reader


def build(archive_path, database):
    products = {}
    ratings = Counter()
    stats = Counter()
    with ZipFile(archive_path) as archive:
        fields = ("product_id", "brand_name", "product_name", "primary_category",
                  "secondary_category", "tertiary_category", "size", "ingredients")
        for row in records(archive, "product_info.csv", fields):
            if row["primary_category"].strip().lower() != "skincare":
                continue
            pid = row["product_id"]
            if not pid or pid in products:
                raise ValueError("Empty or repeated product ID")
            products[pid] = tuple(row[field] or None for field in fields)

        files = sorted(n for n in archive.namelist() if n.startswith("reviews_") and n.endswith(".csv"))
        if not products or not files:
            raise ValueError("Expected skincare products and review CSVs")
        for name in files:
            for row in records(archive, name, ("product_id", "skin_type", "skin_tone", "rating")):
                stats["rows"] += 1
                pid = row["product_id"]
                if pid not in products:
                    stats["outside_catalog"] += 1
                    continue
                try:
                    rating = float(row["rating"])
                except (ValueError, TypeError):
                    rating = 0
                if rating not in (1, 2, 3, 4, 5):
                    stats["invalid_rating"] += 1
                    continue
                skin = row["skin_type"].strip().lower() or "unknown"
                tone = row["skin_tone"].strip().lower() or "unknown"
                ratings[pid, skin, tone, int(rating)] += 1
    if not ratings:
        raise ValueError("No usable ratings")
    stats["products"] = len(products)
    stats["ratings"] = sum(ratings.values())
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("BEGIN")
        db.execute("DROP TABLE IF EXISTS rating_counts")
        db.execute("DROP TABLE IF EXISTS products")
        db.execute("""CREATE TABLE products (
            product_id TEXT PRIMARY KEY, brand TEXT, name TEXT, category TEXT,
            subcategory TEXT, product_type TEXT, size TEXT, ingredients TEXT)""")
        db.execute("""CREATE TABLE rating_counts (
            product_id TEXT REFERENCES products, skin_type TEXT, skin_tone TEXT,
            stars INTEGER, reviews INTEGER,
            PRIMARY KEY (product_id, skin_type, skin_tone, stars))""")
        db.executemany("INSERT INTO products VALUES (?,?,?,?,?,?,?,?)", products.values())
        db.executemany("INSERT INTO rating_counts VALUES (?,?,?,?,?)",
                       ((*key, count) for key, count in ratings.items()))
    return dict(stats)


def search(database, query="", skin=None, tone=None, minimum=1):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("""
            SELECT p.product_id, p.brand, p.name,
                   round(sum(stars * reviews) * 1.0 / sum(reviews), 2) AS mean_rating,
                   sum(reviews) AS total
            FROM products p JOIN rating_counts USING (product_id)
            WHERE instr(lower(p.brand || ' ' || p.name || ' ' || coalesce(subcategory,'')
                             || ' ' || coalesce(product_type,'')), lower(:query)) > 0
              AND (:skin IS NULL OR skin_type = lower(:skin))
              AND (:tone IS NULL OR skin_tone = lower(:tone))
            GROUP BY p.product_id
            HAVING sum(reviews) >= :minimum
            ORDER BY total DESC, p.product_id LIMIT 10
        """, dict(query=query, skin=skin, tone=tone, minimum=minimum)).fetchall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Rebuild from the local archive")
    parser.add_argument("--query", default="")
    parser.add_argument("--skin")
    parser.add_argument("--tone")
    parser.add_argument("--minimum", type=int, default=1)
    args = parser.parse_args()
    if args.build:
        if not ARCHIVE.exists():
            parser.error(f"Save the Kaggle archive as {ARCHIVE}")
        print(build(ARCHIVE, DATABASE))
    if not DATABASE.exists():
        parser.error("Build the catalog first with --build")
    results = search(DATABASE, args.query, args.skin, args.tone, args.minimum)
    print("Sephora reviews | March 2023 dataset | up to 10 products by review count")
    for pid, brand, name, score, total in results:
        print(f"{pid} | {brand} - {name} | {score:.2f}/5 from {total} reviews")
    if not results:
        print("No rated products matched these filters.")
