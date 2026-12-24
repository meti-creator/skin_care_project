"""Import synthetic price observations from a personal Telegram test channel."""
import argparse
import asyncio
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import Channel

ROOT = Path(__file__).resolve().parents[1]
POST = re.compile(r"DEMO (P[0-9]{3}) ([1-9][0-9]{0,4}) (?:birr|ETB|ብር)", re.I)


async def ingest(db, channel_id, messages):
    db.execute("""
        CREATE TABLE IF NOT EXISTS observations (
            channel_id INTEGER NOT NULL, message_id INTEGER NOT NULL,
            version_at TEXT NOT NULL, product_code TEXT NOT NULL,
            price_etb INTEGER NOT NULL,
            PRIMARY KEY (channel_id, message_id, version_at, product_code, price_etb)
        )
    """)
    scanned = skipped = inserted = 0
    async for msg in messages:
        scanned += 1
        match = POST.fullmatch((msg.raw_text or "").strip())
        if not match or msg.fwd_from or msg.media:
            skipped += 1
            continue
        code, price = match.groups()
        version = (msg.edit_date or msg.date).isoformat()
        with db:
            inserted += db.execute("""
                INSERT INTO observations VALUES (?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
            """, (channel_id, msg.id, version, code.upper(), int(price))).rowcount
    return dict(scanned=scanned, inserted=inserted,
                duplicates=scanned - skipped - inserted, skipped=skipped)


async def main(handle):
    load_dotenv(ROOT / ".env")
    async with TelegramClient(str(ROOT / "skincare"), int(os.environ["TELEGRAM_API_ID"]),
                              os.environ["TELEGRAM_API_HASH"]) as client:
        channel = await client.get_entity(handle)
        if not isinstance(channel, Channel) or not channel.broadcast or not channel.creator:
            raise SystemExit("Use a test broadcast channel you created.")
        folder = ROOT / "data"
        folder.mkdir(exist_ok=True)
        with closing(sqlite3.connect(folder / "demo.db")) as db:
            print(await ingest(db, channel.id, client.iter_messages(channel, limit=20)))


def read_channel(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("channel", nargs="?", help="@username of your own demo channel")
    handle = parser.parse_args(argv).channel
    if handle is None:
        try:
            handle = input("Enter your test channel username: ")
        except EOFError:
            parser.error("Pass the channel username on the command line.")
    if not handle.strip():
        parser.error("Enter a channel username.")
    return handle.strip()


if __name__ == "__main__":
    asyncio.run(main(read_channel()))
