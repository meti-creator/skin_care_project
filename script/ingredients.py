"""Inspect sunscreen ingredient lists alongside ratings from the same catalog ID."""
import argparse
import ast
import csv
import re
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path

if __package__:
    from .catalog import DATABASE, describe, summarize
else:
    from catalog import DATABASE, describe, summarize


KNOWLEDGE_SQL = Path(__file__).resolve().parents[1] / "research" / "ingredient_knowledge.sql"
ALIASES = {
    "glycerine": "glycerin", "glycerol": "glycerin",
    "parfum": "fragrance", "fragrance/parfum": "fragrance",
    "parfum/fragrance": "fragrance", "fragrance (parfum)": "fragrance",
    "parfum (fragrance)": "fragrance", "fragrance (natural)": "fragrance",
    "water/aqua/eau": "water", "aqua/water/eau": "water", "aqua": "water",
    "ethylhexyl salicylate": "octisalate", "octyl salicylate": "octisalate",
    "butyl methoxydibenzoylmethane": "avobenzone",
    "octyl methoxycinnamate": "octinoxate", "benzophenone-3": "oxybenzone",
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


def normalize_name(name):
    name = re.sub(r"\s*/\s*", "/", " ".join(name.casefold().split()))
    return ALIASES.get(name, name)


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
            items.append(Ingredient(original, normalize_name(name), percent))
        if not items:
            return "missing", []
        return ("optional section omitted" if len(parts) > 1 else "parsed"), items
    except (SyntaxError, ValueError, RecursionError):
        return "invalid", []


@contextmanager
def knowledge_base(formulas):
    """Join parsed labels to curated evidence without changing the review catalog."""
    with closing(sqlite3.connect(":memory:")) as kb:
        kb.executescript(KNOWLEDGE_SQL.read_text(encoding="utf-8"))
        with kb:
            for pid, status, items in formulas:
                kb.execute("INSERT INTO formulas VALUES (?,?)", (pid, status))
                kb.executemany("INSERT INTO product_ingredients VALUES (?,?,?,?,?)", (
                    (pid, pos, item.original, item.name, item.percent or None)
                    for pos, item in enumerate(items, 1)
                ))
        yield kb


def export(db, path):
    formulas = ((pid, *parse_ingredients(raw)) for pid, _, _, _, raw in db.execute(SUNSCREEN))
    with knowledge_base(formulas) as kb:
        with closing(sqlite3.connect(path.with_suffix(".db"))) as destination:
            kb.backup(destination)
        rows = kb.execute("SELECT * FROM ingredient_report ORDER BY product_id, position")
        with path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(column[0] for column in rows.description)
            writer.writerows(rows)
        return Counter(status for status, in kb.execute("SELECT parse_status FROM formulas"))


def preference_check(items, prefer, avoid):
    wanted = {normalize_name(name) for name in prefer}
    unwanted = {normalize_name(name) for name in avoid}
    if "" in wanted | unwanted:
        raise ValueError("Enter a non-empty ingredient name")
    if wanted & unwanted:
        raise ValueError("Conflicting preferences for " + ", ".join(sorted(wanted & unwanted)))
    if not (wanted or unwanted):
        return []
    lines = ["Ingredient preferences (March 2023 catalog)"]
    if not items:
        return lines + ["  Unknown - no usable ingredient list."]
    names = {item.name for item in items}
    for group, requested in (("Avoid", unwanted), ("Prefer", wanted)):
        for name in sorted(requested):
            result = "listed" if name in names else "no exact match - verify the package"
            lines.append(f"  {group} {name}: {result}")
    return lines


def product_report(db, pid, skin=None, tone=None, prefer=(), avoid=()):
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
    lines.extend(preference_check(items, prefer, avoid))
    with knowledge_base([(pid, status, items)]) as kb:
        notes = kb.execute("""
            SELECT normalized, role, research_note, source FROM ingredient_report
            WHERE research_note IS NOT NULL ORDER BY position
        """).fetchall()
    if items:
        lines.append(f"Research notes for {len(notes)} of {len(items)} ingredient entries")
        seen = set()
        for key, role, note, url in notes:
            if key not in seen:
                lines.append(f"  {key} ({role}): {note}\n  {url}")
                seen.add(key)
        lines.append("Parsed ingredient list")
    for item in items:
        suffix = f" ({item.percent}%)" if item.percent else ""
        lines.append(f"  {item.name}{suffix}")
    lines.append("Check the current package. These notes cannot establish individual suitability.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", help="Catalog ID, e.g. P454383")
    parser.add_argument("--skin")
    parser.add_argument("--tone")
    parser.add_argument("--prefer", action="append", default=[], help="Ingredient to look for (repeatable)")
    parser.add_argument("--avoid", action="append", default=[], help="Ingredient to flag (repeatable)")
    parser.add_argument("--export", action="store_true", help="Export sunscreen candidates to CSV and SQLite")
    args = parser.parse_args()
    if not args.product and (not args.export or args.skin or args.tone or args.prefer or args.avoid):
        parser.error("Use --product for a filtered report, or --export for the full sunscreen list")
    if not DATABASE.exists():
        parser.error("Run python script/catalog.py --build first")
    with closing(sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if args.product:
            try:
                print(product_report(db, args.product, args.skin, args.tone, args.prefer, args.avoid))
            except ValueError as exc:
                parser.error(str(exc))
        if args.export:
            path = DATABASE.with_name("sunscreen_ingredients.csv")
            print(dict(export(db, path)))
            print(path)
            print(path.with_suffix(".db"))


if __name__ == "__main__":
    main()
