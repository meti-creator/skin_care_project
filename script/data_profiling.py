"""Read a local Telegram snapshot and report aggregate message quality."""
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
AMOUNT = r"(?<![\d.,])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d|[.,]\d)"
UNIT = r"(?:birr|br|etb|ብር)"
PRICE = rf"(?:{AMOUNT}\s*{UNIT}(?!\w)|(?<!\w){UNIT}\s*[:=-]?\s*{AMOUNT})"
SKIN = (r"\b(?:skin\s*care|sunscreens?|sunblock|spf\d*|cleansers?|moisturi[sz]ers?|"
        r"serums?|toners?|face wash|retinol|niacinamide)\b|የፊት|የቆዳ|ፀሐይ|ሰንስክሪን")


def summarize(label, rows):
    text = rows.message_text.fillna("").astype(str).str.strip()
    blank = text.eq("")
    media = rows.has_media.eq(1)
    nonempty = text[~blank]
    price = nonempty.str.contains(PRICE, flags=re.I)
    skin = nonempty.str.contains(SKIN, flags=re.I)
    # Count context, never duplicate a caption or infer which item it prices.
    album_has_text = (~blank).groupby([rows.channel_id, rows.grouped_id]).transform("any")
    linked = blank & media & rows.grouped_id.notna() & album_has_text.eq(True)
    dates = pd.to_datetime(rows.message_date, utc=True, errors="coerce", format="mixed")
    local = dates.dropna().dt.tz_convert("Africa/Addis_Ababa")
    return {
        "source": label,
        "messages": len(rows),
        "with_text": len(nonempty),
        "missing_text": int(blank.sum()),
        "with_media": int(media.sum()),
        "media_without_text": int((blank & media).sum()),
        "no_text_or_media": int((blank & rows.has_media.eq(0)).sum()),
        "album_context_available": int(linked.sum()),
        "duplicate_keys": int(rows.duplicated(["channel_id", "message_id"]).sum()),
        "repeated_text": int(nonempty.duplicated().sum()),
        "price_hits": int(price.sum()),
        "price_pct_all": round(100 * price.sum() / len(rows), 1) if len(rows) else None,
        "price_pct_text": round(100 * price.sum() / len(nonempty), 1) if len(nonempty) else None,
        "skincare_hits": int(skin.sum()),
        "skin_and_price": int((skin & price).sum()),
        "invalid_dates": int(dates.isna().sum()),
        "first_utc": dates.min(),
        "last_utc": dates.max(),
        "first_date_eat": local.min().date() if len(local) else None,
        "last_date_eat": local.max().date() if len(local) else None,
    }


def profile(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(telegram_messages)")}
        album = "CAST(grouped_id AS TEXT)" if "grouped_id" in columns else "NULL"
        rows = pd.read_sql_query(f"""
            SELECT channel_id, message_id, message_date, message_text, has_media,
                   {album} AS grouped_id
            FROM telegram_messages
        """, db)
    report = [summarize("All", rows)]
    for i, (_, group) in enumerate(rows.groupby("channel_id"), start=1):
        report.append(summarize(f"Source {i}", group))
    return pd.DataFrame(report)


if __name__ == "__main__":
    report = profile(DATA / "telegram.db")
    report.to_csv(DATA / "profile.csv", index=False)
    print(report.to_string(index=False, na_rep="-"))
