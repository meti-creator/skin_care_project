"""Build and search a local product catalog from the Sephora v2 archive."""
import argparse
import csv
import io
import math
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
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


@dataclass(frozen=True)
class Rating:
    total: int
    mean: float
    lower: float
    upper: float
    positive: float
    negative: float


def summarize(counts):
    """Summarize counts for stars 1 through 5, with a 95% DKW interval."""
    total = sum(counts)
    if len(counts) != 5 or min(counts) < 0 or total <= 0:
        raise ValueError("Expected five nonnegative star counts with at least one review")
    mean = sum(stars * n for stars, n in enumerate(counts, 1)) / total
    # Mean stars = 1 + P(stars >= 2) + ... + P(stars >= 5).
    # A single confidence band covers all four probabilities together.
    margin = math.sqrt(math.log(2 / 0.05) / (2 * total))
    shares = [sum(counts[i:]) / total for i in range(1, 5)]
    lower = 1 + sum(max(0, p - margin) for p in shares)
    upper = 1 + sum(min(1, p + margin) for p in shares)
    return Rating(total, mean, lower, upper, sum(counts[3:]) / total, sum(counts[:2]) / total)


def ranked_products(database, query="", skin=None, tone=None, minimum=1, rank="confidence"):
    """Score every eligible product before limiting the results."""
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("""
            SELECT p.product_id, p.brand, p.name, stars, sum(reviews)
            FROM products p JOIN rating_counts USING (product_id)
            WHERE instr(lower(p.brand || ' ' || p.name || ' ' || coalesce(subcategory,'')
                             || ' ' || coalesce(product_type,'')), lower(:query)) > 0
              AND (:skin IS NULL OR skin_type = lower(:skin))
              AND (:tone IS NULL OR skin_tone = lower(:tone))
            GROUP BY p.product_id, stars
        """, dict(query=query, skin=skin, tone=tone))
        groups = {}
        for pid, brand, name, stars, n in rows:
            groups.setdefault((pid, brand, name), [0] * 5)[stars - 1] = n

    results = [(*key, summarize(counts)) for key, counts in groups.items()
               if sum(counts) >= minimum]
    metric = {"confidence": "lower", "count": "total", "mean": "mean"}[rank]
    results.sort(key=lambda row: (-getattr(row[3], metric), -row[3].total, row[0]))
    return results[:10]


def search(database, query="", skin=None, tone=None, minimum=1, rank="confidence"):
    """Keep the original five-column search result for existing callers."""
    return [(pid, brand, name, round(r.mean, 2), r.total)
            for pid, brand, name, r in ranked_products(database, query, skin, tone, minimum, rank)]


def skin_breakdown(database, product_id, tone=None, minimum=1):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("""
            SELECT skin_type, stars, sum(reviews)
            FROM rating_counts
            WHERE product_id = ? AND (? IS NULL OR skin_tone = lower(?))
            GROUP BY skin_type, stars
        """, (product_id.upper(), tone, tone))
        groups = {}
        for skin, stars, n in rows:
            groups.setdefault(skin, [0] * 5)[stars - 1] = n
    results = [(skin, summarize(counts)) for skin, counts in groups.items()
               if sum(counts) >= minimum]
    return sorted(results, key=lambda row: (row[0] == "unknown", -row[1].mean, row[0]))


def describe(r):
    return (f"{r.mean:.2f}/5 | {r.total:,} reviews | 95% CI [{r.lower:.2f}, {r.upper:.2f}]"
            f" | 4-5 stars {r.positive:.1%} | 1-2 stars {r.negative:.1%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Rebuild from the local archive")
    parser.add_argument("--query", help="Search brand, product or category")
    parser.add_argument("--skin", help="Filter by skin type")
    parser.add_argument("--tone")
    parser.add_argument("--minimum", type=int, default=1)
    parser.add_argument("--rank", choices=["confidence", "mean", "count"],
                        help="Sort by lower 95%% bound (default), mean stars or review count")
    parser.add_argument("--breakdown", metavar="PRODUCT_ID", help="Compare skin types by mean rating")
    args = parser.parse_args()
    if args.minimum < 1:
        parser.error("--minimum must be at least 1")
    if args.breakdown and (args.query or args.skin or args.rank):
        parser.error("--breakdown supports --tone and --minimum, not --query, --skin or --rank")
    if args.build:
        if not ARCHIVE.exists():
            parser.error(f"Save the Kaggle archive as {ARCHIVE}")
        print(build(ARCHIVE, DATABASE))
    if not DATABASE.exists():
        parser.error("Build the catalog first with --build")
    print("Sephora reviews | March 2023 dataset")
    if args.breakdown:
        results = skin_breakdown(DATABASE, args.breakdown, args.tone, args.minimum)
        print(f"{args.breakdown.upper()} | Skin types by mean rating | unknown shown separately")
        for skin, rating in results:
            print(f"{skin:12} | {describe(rating)}")
    else:
        rank = args.rank or "confidence"
        results = ranked_products(DATABASE, args.query or "", args.skin, args.tone, args.minimum, rank)
        print(f"Up to 10 products | rank: {rank} (confidence uses the lower 95% bound)")
        for pid, brand, name, rating in results:
            print(f"{pid} | {brand} - {name} | {describe(rating)}")
    if not results:
        print("No reviews matched these filters.")
