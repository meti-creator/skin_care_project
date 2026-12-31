"""Compare a CSV of reviewed skincare offers using a temporary SQLite database."""
import argparse
import csv
import math
import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = Path(__file__).with_suffix(".sql")
COLUMNS = ["variant_id", "seller", "size", "unit", "price_etb"]


def number(text):
    if not text:
        return None
    value = float(text)
    if not math.isfinite(value) or value <= 0:
        raise ValueError("Expected a positive number or a blank field")
    return value


def compare(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != COLUMNS:
        raise ValueError("Expected CSV header " + ",".join(COLUMNS))
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
        for fields in reader:
            if not fields:
                continue
            try:
                variant, seller, size, unit, price = (field.strip() for field in fields)
                size, price = number(size), number(price)
                unit = unit.lower() or None
                if not variant or not seller:
                    raise ValueError("Provide both a variant ID and a seller")
                if (size is None) != (unit is None) or unit not in (None, "ml", "g"):
                    raise ValueError("Provide a size with ml or g, or leave both blank")
                if price and size and not math.isfinite(price * 100 / size):
                    raise ValueError("Unit price is out of range")
                db.execute("INSERT INTO offers VALUES (?, ?, ?, ?, ?)",
                           (variant, seller, size, unit, price))
            except ValueError as error:
                raise ValueError(f"CSV line {reader.line_num}: {error}") from error
        return db.execute("""
            SELECT variant_id, seller, size, unit, price_etb, etb_per_100, unit_price_rank
            FROM price_comparison
            ORDER BY variant_id, unit NULLS LAST, unit_price_rank NULLS LAST,
                     price_etb NULLS LAST, seller
        """).fetchall()


def report(rows):
    yield "Variant | Seller | Pack | ETB | ETB per 100 | Rank"
    for variant, seller, size, unit, price, rate, rank in rows:
        pack = f"{size:g} {unit}" if size is not None else "unknown"
        cost = f"{price:,.2f}" if price is not None else "unknown"
        per_100 = f"{rate:,.2f} / 100 {unit}" if rate is not None else "unknown"
        yield f"{variant} | {seller} | {pack} | {cost} | {per_100} | {rank or '-'}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("offers", type=Path, help="UTF-8 CSV of reviewed offers")
    args = parser.parse_args()
    try:
        with args.offers.open(encoding="utf-8-sig", newline="") as stream:
            rows = compare(stream)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    if not rows:
        parser.error("The CSV has no offers")
    for line in report(rows):
        print(line)


if __name__ == "__main__":
    main()
