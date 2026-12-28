"""Explain English review phrases or aggregate them for one catalog product."""
import argparse
import re
import unicodedata
from collections import Counter, defaultdict
from zipfile import ZipFile

if __package__:
    from .catalog import ARCHIVE, records
else:
    from catalog import ARCHIVE, records


# Each rule has a topic, clear favorable wording and clear unfavorable wording.
# Bare topic mentions are kept as unclear. Order matters: check negation first.
CAST = r"white\s*(?:cast|residue|film)"
GREASE = r"(?:greasy|greasiness|oily (?:finish|residue|film))"
NO = r"(?:no|without|never|not|doesn't|does not|didn't|did not|isn't|wasn't|won't)"
RULES = {
    "white cast": (
        CAST,
        rf"(?:{NO} (?:leav(?:e|ing) |give |have )?(?:a |any )?|zero ){CAST}",
        rf"(?:leaves?|left|gives?|has|hate|hated) (?:me with )?(?:a |an |the )?(?:slight |bad |visible )?{CAST}",
    ),
    "greasiness": (
        GREASE,
        rf"(?:non[ -]?greasy|{NO} (?:feel |look |leave )?(?:an |a |at all )?{GREASE})",
        rf"(?:(?:feels?|felt|looks?|looked|is|was|too|very|so) (?:a bit |very |too )?greasy|leaves? an oily (?:film|residue))",
    ),
    "hydration": (
        r"hydrat\w*|moisturi[sz]\w*|dried me out|drying",
        r"very hydrating|keeps my skin hydrated|feels hydrating|moisturi[sz]es well",
        r"not (?:very )?hydrating|dried me out|too drying|doesn't hydrate",
    ),
    "irritation": (
        r"irritat\w*|stings?|stung|burned my (?:skin|eyes)",
        rf"{NO} (?:cause )?(?:any )?(?:irritation|irritate|sting)",
        r"irritated my skin|stings my eyes|stung|burned my (?:skin|eyes)|caused irritation",
    ),
    "breakouts": (
        r"break[ -]?outs?|(?:breaks?|broke) me out",
        rf"{NO} (?:cause )?(?:any )?(?:breakouts?|break me out)",
        r"broke me out|breaks me out|caused (?:a )?breakouts?",
    ),
    "absorption": (
        r"absorb\w*|absorption|sinks? in",
        r"(?:absorbs?|sinks in) (?:quickly|fast|well)|fast[ -]absorbing",
        r"doesn't absorb|takes forever to absorb|absorbs slowly",
    ),
    "texture": (
        r"texture|sticky|lightweight|heavy|smooth",
        r"love (?:the|this) texture|non[ -]?sticky|not sticky|feels lightweight|silky smooth",
        r"hate (?:the|this) texture|too heavy|feels sticky|very sticky",
    ),
}

# Compile once per process. A complete positive or negative phrase also
# indicates the topic, even if the standalone keyword has a different spelling.
PATTERNS = {
    aspect: (
        re.compile(rf"\b(?:{topic})\b"),
        re.compile(rf"\b(?:(?P<positive>{positive})|(?P<negative>{negative}))\b"),
    )
    for aspect, (topic, positive, negative) in RULES.items()
}


def analyze(text):
    """Return one label per detected aspect and its evidence for inspection."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    text = " ".join(text.split())
    evidence = defaultdict(list)
    for clause in re.split(r"(?<=[.!?;])|,\s*|\b(?:but|however|although|yet)\b", text):
        for aspect, (topic, sentiment) in PATTERNS.items():
            matches = list(sentiment.finditer(clause))
            if not matches and not topic.search(clause):
                continue
            if "?" in clause:
                evidence[aspect].append(("unclear", clause.strip()))
                continue
            # Consume a whole phrase so "no white cast" cannot also be a complaint.
            if not matches:
                evidence[aspect].append(("unclear", clause.strip()))
            for match in matches:
                label = match.lastgroup
                if re.search(rf"\b{NO} $", clause[:match.start()]):
                    label = "unclear"
                evidence[aspect].append((label, match.group()))

    labels = {}
    for aspect, hits in evidence.items():
        signs = {label for label, _ in hits} - {"unclear"}
        labels[aspect] = "mixed" if len(signs) == 2 else next(iter(signs), "unclear")
    return labels, evidence


def report(path, product, skin=None, tone=None):
    """Stream review bodies. Keep only aggregate counts across matching rows."""
    totals = Counter()
    counts = {aspect: Counter() for aspect in RULES}
    fields = ("product_id", "skin_type", "skin_tone", "review_text")
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if not (name.startswith("reviews_") and name.endswith(".csv")):
                continue
            for row in records(archive, name, fields):
                if row["product_id"] != product:
                    continue
                if skin and (row["skin_type"].strip().lower() or "unknown") != skin:
                    continue
                if tone and (row["skin_tone"].strip().lower() or "unknown") != tone:
                    continue
                totals["matched"] += 1
                text = (row["review_text"] or "").strip()
                if not text:
                    continue
                totals["with_text"] += 1
                labels, _ = analyze(text)
                if labels:
                    totals["any_aspect"] += 1
                for aspect, label in labels.items():
                    counts[aspect][label] += 1
    return totals, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--text", help="Explain the rules on a sentence you write")
    mode.add_argument("--product", type=str.upper, help="Sephora product ID")
    parser.add_argument("--skin", type=str.lower)
    parser.add_argument("--tone", type=str.lower)
    args = parser.parse_args()
    if args.text is not None:
        if args.skin or args.tone:
            parser.error("Use reviewer filters with --product only")
        labels, evidence = analyze(args.text)
        for aspect, label in labels.items():
            print(f"{aspect}: {label}")
            for sign, phrase in evidence[aspect]:
                print(f"  {sign}: {phrase}")
        if not labels:
            print("No recognized aspects.")
        return

    if not ARCHIVE.exists():
        parser.error(f"Missing review archive: {ARCHIVE}")
    totals, counts = report(ARCHIVE, args.product, args.skin, args.tone)
    print(f"Sephora v2 | {args.product} | skin={args.skin or 'all'} | tone={args.tone or 'all'}")
    print(f"Matched: {totals['matched']} | With text: {totals['with_text']} | "
          f"Any recognized aspect: {totals['any_aspect']}")
    if not totals["with_text"]:
        return
    print("Rule-based review counts (each review can discuss multiple aspects)")
    print("Aspect          Mentions  Positive  Negative  Mixed  Unclear")
    for aspect, row in counts.items():
        print(f"{aspect:15} {row.total():8} {row['positive']:9} {row['negative']:9} "
              f"{row['mixed']:6} {row['unclear']:8}")


if __name__ == "__main__":
    main()
