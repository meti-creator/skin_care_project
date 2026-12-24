import asyncio
import csv
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.errors import FloodWaitError, RPCError
from telethon.tl.types import Channel

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = """
    CREATE TABLE IF NOT EXISTS telegram_messages (
        channel_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        message_date TEXT,
        message_text TEXT,
        has_media INTEGER,
        edited_at TEXT,
        PRIMARY KEY (channel_id, message_id)
    )
"""


def enabled_channels(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(dict.fromkeys(
            row["username"].strip().lower()
            for row in csv.DictReader(file)
            if row["enabled"].strip().lower() == "yes" and row["username"].strip()
        ))


async def collect(client, conn, usernames):
    seen = set()
    for username in usernames:
        try:
            channel = await client.get_entity(username)
            if not isinstance(channel, Channel) or not channel.broadcast:
                print(username, "skipped: not a broadcast channel")
                continue
            if channel.id in seen:
                continue
            with conn:
                await save_history(client, conn, channel)
            seen.add(channel.id)
        except FloodWaitError as error:
            raise SystemExit(f"Telegram rate limit. Retry after {error.seconds}s.") from None
        except (ValueError, RPCError) as error:
            print(username, "skipped:", type(error).__name__)


async def save_history(client, conn, channel):
    cursor = conn.cursor()
    print("Connected to:", channel.title)

    total = 0
    inserted = 0
    duplicates = 0

    async for message in client.iter_messages(channel, limit=100):

        total += 1

        cursor.execute("""
            INSERT INTO telegram_messages (
                channel_id,
                message_id,
                message_date,
                message_text,
                has_media,
                edited_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(channel_id, message_id)
            DO NOTHING
        """, (
            channel.id,
            message.id,
            message.date.isoformat(),
            message.text,
            int(message.media is not None),
            message.edit_date.isoformat()
            if message.edit_date else None
        ))

        if cursor.rowcount == 1:
            inserted += 1
        else:
            duplicates += 1

    print("Ingestion completed")
    print("Total messages:", total)
    print("New messages:", inserted)
    print("Duplicates:", duplicates)


async def main():
    path = ROOT / "private" / "channels.csv"
    if not path.exists() or not (usernames := enabled_channels(path)):
        print("No channels enabled. Set enabled to yes in private/channels.csv.")
        return
    load_dotenv(ROOT / ".env")
    (ROOT / "data").mkdir(exist_ok=True)
    async with TelegramClient(str(ROOT / "skincare"), int(os.environ["TELEGRAM_API_ID"]),
                              os.environ["TELEGRAM_API_HASH"]) as client:
        with closing(sqlite3.connect(ROOT / "data" / "telegram.db")) as conn:
            conn.execute(SCHEMA)
            await collect(client, conn, usernames)


if __name__ == "__main__":
    asyncio.run(main())
