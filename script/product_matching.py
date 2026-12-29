"""Compare one listing with the local skincare catalog. No network access."""
import argparse
import math
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

DATABASE = Path(__file__).resolve().parents[1] / "data" / "catalog.db"
SIZE = re.compile(r"(?<![\d.])(\d+(?:[.,]\d+)?)\s*(ml|g)\b")
SPF = re.compile(r"\bspf\s*[:\-]?\s*(\d{1,3})\b(\s*\+)?")
PA = re.compile(r"\bpa\s*(\++)")
AMOUNT = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
CURRENCY = r"(?:birr|etb|br|ብር)"
PRICE = re.compile(
    rf"(?<![\w.,])(?:(?:price|ዋጋ)\s*[:=-]?\s*)?"
    rf"(?:({AMOUNT})\s*{CURRENCY}\b|{CURRENCY}\s*[:=-]?\s*({AMOUNT})(?!\d|[.,]\d))"
)


@dataclass
class Listing:
    words: Counter
    sizes: set
    spfs: set
    pa: set
    amounts: set


def extract(text, catalog_size=""):
    """Keep variant details separate from the name used for cosine similarity."""
    text = unicodedata.normalize("NFKC", text).casefold()
    sizes = {(Decimal(number.replace(",", ".")), unit)
             for number, unit in SIZE.findall(text + " " + (catalog_size or "").casefold())}
    spfs = {number + plus.strip() for number, plus in SPF.findall(text)}
    pa = set(PA.findall(text))
    amounts = {Decimal((before or after).replace(",", "")) for before, after in PRICE.findall(text)}
    for pattern in (PRICE, SIZE, SPF, PA):
        text = pattern.sub(" ", text)
    return Listing(Counter(re.findall(r"[^\W_]+", text)), sizes, spfs, pa, amounts)


def cosine(a, b):
    dot = sum(count * b.get(word, 0) for word, count in a.items())
    lengths = math.hypot(*a.values()) * math.hypot(*b.values())
    return min(1.0, dot / lengths) if lengths else 0.0


def check_variant(query, candidate):
    issues = []
    conflicts = []
    for label, wanted, actual in [
        ("size", query.sizes, candidate.sizes),
        ("SPF", query.spfs, candidate.spfs),
        ("PA", query.pa, candidate.pa),
    ]:
        if not wanted and (label == "PA" or (label == "SPF" and not actual)):
            continue
        if len(wanted) > 1 or len(actual) > 1:
            issues.append(f"ambiguous {label}")
        elif not wanted or not actual:
            issues.append(f"missing {label}")
        elif wanted != actual:
            conflicts.append(f"{label} mismatch")
    if conflicts:
        return "conflict", ", ".join(conflicts)

    # A seller may omit "mini". Only allow that difference with matching sizes.
    names = candidate.words.copy()
    if "mini" not in query.words and query.sizes and query.sizes == candidate.sizes:
        names.pop("mini", None)
    if query.words != names:
        issues.append("check name or variant")
    if issues:
        return "review", ", ".join(issues)
    return "compatible", "name and supplied details agree"


@dataclass
class Match:
    product_id: str
    name: str
    size: str
    score: float
    status: str
    reason: str


def find_matches(query, database=DATABASE, limit=5):
    """Show name candidates with conflicts visible. Never auto-link a product."""
    matches = []
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for pid, brand, name, size in db.execute("SELECT product_id, brand, name, size FROM products"):
            title = f"{brand or ''} {name or ''}".strip()
            candidate = extract(title, size)
            score = cosine(query.words, candidate.words)
            if not score:
                continue
            status, reason = check_variant(query, candidate)
            matches.append(Match(pid, title, size or "unknown size", score, status, reason))
    matches.sort(key=lambda m: (m.status != "compatible", -m.score, m.product_id))
    return matches[:limit]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("listing", nargs="?", help="One quoted product description")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    query = extract(args.listing if args.listing is not None else input("Product listing: "))
    sizes = [f"{value} {unit}" for value, unit in sorted(query.sizes)]
    print("Size:", ", ".join(sizes) or "unknown")
    print("SPF:", ", ".join(sorted(query.spfs)) or "unknown")
    print("PA:", ", ".join(sorted(query.pa)) or "unknown")
    print("ETB amounts:", ", ".join(map(str, sorted(query.amounts))) or "unknown")
    if not query.words:
        parser.error("Include the brand and product name.")
    if not DATABASE.exists():
        parser.error("Build the catalog first with python script/catalog.py --build")
    results = find_matches(query, limit=args.limit)
    if not any(item.status == "compatible" for item in results):
        print("No confirmed variant. Check the listing before linking reviews.")
    for item in results:
        print(f"{item.status:10} | {item.score:.3f} | {item.product_id} | "
              f"{item.name} | {item.size} | {item.reason}")


if __name__ == "__main__":
    main()
