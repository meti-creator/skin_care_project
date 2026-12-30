"""Inspect sunscreen ingredient lists alongside ratings from the same catalog ID."""
import argparse
import ast
import csv
import re
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass

if __package__:
    from .catalog import DATABASE, describe, summarize
else:
    from catalog import DATABASE, describe, summarize


DERMNET = "https://dermnetnz.org/topics/emollients-and-moisturisers"
AAD = "https://www.aad.org/public/everyday-care/sun-protection/shade-clothing-sunscreen/choosing-right-sunscreen"
NOTES = {
    "glycerin": ("Humectant. Helps attract and retain water.", DERMNET),
    "dimethicone": ("Occlusive ingredient. Can help reduce water loss.", DERMNET),
    "fragrance": ("The AAD suggests avoiding fragrance in sunscreen for sensitive skin.", AAD),
}
ALIASES = {
    "glycerine": "glycerin", "glycerol": "glycerin",
    "parfum": "fragrance", "fragrance/parfum": "fragrance",
    "parfum/fragrance": "fragrance", "fragrance (parfum)": "fragrance",
    "parfum (fragrance)": "fragrance", "fragrance (natural)": "fragrance",
    "water/aqua/eau": "water", "aqua/water/eau": "water", "aqua": "water",
}
PERCENT = re.compile(r"\s*:?\s*\(?(\d+(?:\.\d+)?)\s*%\)?(?:\s+sunscreen)?$", re.I)
SUNSCREEN = """SELECT product_id, brand, name, size, ingredients FROM products
               WHERE name LIKE '%sunscreen%' OR subcategory LIKE '%sunscreen%'
                  OR product_type LIKE '%sunscreen%' ORDER BY product_id"""


@dataclass
class Ingredient:
    original: str
    name: str
    percent: str = ""


def split_names(text):
    """Skip commas inside parentheses and between digits in chemical names."""
    start = depth = 0
    for i, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise ValueError("unbalanced parentheses")
        elif char == "," and depth == 0:
            if i and text[i - 1].isdigit() and text[i + 1:i + 2].isdigit():
                continue
            yield text[start:i].strip()
            start = i + 1
        elif char == "%" and depth == 0:
            # Several label strings lose the comma after an active percentage.
            tail = text[i + 1:].lstrip()
            prefix_only = re.fullmatch(r"\s*\d+(?:\.\d+)?", text[start:i])
            if not prefix_only and tail[:1].isalpha() and not tail.casefold().startswith("sunscreen"):
                yield text[start:i + 1].strip()
                start = i + 1
    if depth:
        raise ValueError("unbalanced parentheses")
    yield text[start:].strip()


def parse_ingredients(raw):
    """Read the Python list stored as text in the Sephora CSV."""
    if not raw or not raw.strip():
        return "missing", []
    try:
        sections = ast.literal_eval(raw)
        if not isinstance(sections, list) or not all(isinstance(s, str) for s in sections):
            return "invalid", []
        if not sections or not any(s.strip() for s in sections):
            return "missing", []
        if len(sections) != 1:
            return "multiple sections", []
        parts = re.split(r"\bmay contain\b|\+/-", sections[0], maxsplit=1, flags=re.I)
        items = []
        for original in split_names(parts[0]):
            name = original.replace("*", "").rstrip(".").strip()
            if not name:
                continue
            name = re.sub(r"^(\d+(?:\.\d+)?)%\s+(.+)$", r"\2 \1%", name)
            match = PERCENT.search(name)
            percent = match[1] if match else ""
            if match:
                name = name[:match.start()].strip()
                if not name:
                    if not items or items[-1].percent:
                        return "invalid", []
                    items[-1].percent = percent
                    items[-1].original += ", " + original
                    continue
            if "%" in name:
                return "check concentration", []
            name = re.sub(r"\s*/\s*", "/", " ".join(name.casefold().split()))
            items.append(Ingredient(original, ALIASES.get(name, name), percent))
        if not items:
            return "missing", []
        return ("optional section omitted" if len(parts) > 1 else "parsed"), items
    except (SyntaxError, ValueError, RecursionError):
        return "invalid", []


def export(db, path):
    status_counts = Counter()
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["product_id", "parse_status", "position", "original", "normalized",
                         "percent", "research_note", "source"])
        for pid, _, _, _, raw in db.execute(SUNSCREEN):
            status, items = parse_ingredients(raw)
            status_counts[status] += 1
            if not items:
                writer.writerow([pid, status, "", "", "", "", "", ""])
            for position, item in enumerate(items, 1):
                note, url = NOTES.get(item.name, ("", ""))
                writer.writerow([pid, status, position, item.original, item.name, item.percent, note, url])
    return status_counts


def product_report(db, pid, skin=None, tone=None):
    product = db.execute("SELECT brand, name, size, ingredients FROM products WHERE product_id=?",
                         (pid.upper(),)).fetchone()
    if not product:
        raise ValueError("Unknown catalog ID")
    brand, name, size, raw = product
    counts = [0] * 5
    for stars, count in db.execute("""
        SELECT stars, sum(reviews) FROM rating_counts WHERE product_id=?
        AND (? IS NULL OR skin_type=lower(?)) AND (? IS NULL OR skin_tone=lower(?))
        GROUP BY stars""", (pid.upper(), skin, skin, tone, tone)):
        counts[stars - 1] = count
    status, items = parse_ingredients(raw)
    lines = [f"{brand} | {name} | {size or 'size unknown'}",
             f"March 2023 Sephora reviews | skin={skin or 'all'} | tone={tone or 'all'}",
             describe(summarize(counts)) if sum(counts) else "No matching reviews.",
             f"Ingredient list: {status} | {len(items)} entries"]
    for item in items:
        suffix = f" ({item.percent}%)" if item.percent else ""
        lines.append(f"  {item.name}{suffix}")
    lines.append("Ingredient evidence")
    for key in dict.fromkeys(item.name for item in items if item.name in NOTES):
        note, url = NOTES[key]
        lines.append(f"  {key}: {note}\n  {url}")
    if not any(item.name in NOTES for item in items):
        lines.append("  No matching research notes in this small reference set.")
    lines.append("Check the current package. These notes cannot establish individual suitability.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", help="Catalog ID, e.g. P454383")
    parser.add_argument("--skin")
    parser.add_argument("--tone")
    parser.add_argument("--export", action="store_true", help="Export all sunscreen candidates to CSV")
    args = parser.parse_args()
    if not args.product and (not args.export or args.skin or args.tone):
        parser.error("Use --product for a filtered report, or --export for the full sunscreen list")
    if not DATABASE.exists():
        parser.error("Run python script/catalog.py --build first")
    with closing(sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if args.product:
            try:
                print(product_report(db, args.product, args.skin, args.tone))
            except ValueError as exc:
                parser.error(str(exc))
        if args.export:
            path = DATABASE.with_name("sunscreen_ingredients.csv")
            print(path, dict(export(db, path)))


if __name__ == "__main__":
    main()
