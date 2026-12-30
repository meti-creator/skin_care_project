import asyncio
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = """
    CREATE TABLE IF NOT EXISTS telegram_messages (
        channel_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        message_date TEXT,
        message_text TEXT,
        has_media INTEGER,
        edited_at TEXT,
        grouped_id TEXT,
        PRIMARY KEY (channel_id, message_id)
    )
"""


def prepare_schema(conn):
    conn.execute(SCHEMA)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(telegram_messages)")}
    if "grouped_id" not in columns:
        conn.execute("ALTER TABLE telegram_messages ADD COLUMN grouped_id TEXT")


async def save_history(client, conn, channel):
    cursor = conn.cursor()
    print("Connected to:", channel.title)

    total = 0
    inserted = 0
    duplicates = 0
    linked = 0

    async for message in client.iter_messages(channel, limit=100):

        total += 1
        # Keep large album IDs exact even when a column contains missing values.
        album = str(message.grouped_id) if message.grouped_id is not None else None

        cursor.execute("""
            INSERT INTO telegram_messages (
                channel_id,
                message_id,
                message_date,
                message_text,
                has_media,
                edited_at,
                grouped_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(channel_id, message_id)
            DO NOTHING
        """, (
            channel.id,
            message.id,
            message.date.isoformat(),
            message.text,
            int(message.media is not None),
            message.edit_date.isoformat()
            if message.edit_date else None,
            album,
        ))

        if cursor.rowcount == 1:
            inserted += 1
        else:
            duplicates += 1
            if album is not None:
                cursor.execute("""
                    UPDATE telegram_messages SET grouped_id = ?
                    WHERE channel_id = ? AND message_id = ? AND grouped_id IS NULL
                """, (album, channel.id, message.id))
                linked += cursor.rowcount

    print("Ingestion completed")
    print("Total messages:", total)
    print("New messages:", inserted)
    print("Duplicates:", duplicates)
    print("Existing messages given an album ID:", linked)


async def main():
    load_dotenv(ROOT / ".env")
    api_id = int(os.environ["TELEGRAM_API_ID"])
    api_hash = os.environ["TELEGRAM_API_HASH"]
    username = input("Enter channel username: ").strip()

    async with TelegramClient(str(ROOT / "skincare"), api_id, api_hash) as client:
        channel = await client.get_entity(username)
        (ROOT / "data").mkdir(exist_ok=True)
        with closing(sqlite3.connect(ROOT / "data" / "telegram.db")) as conn, conn:
            prepare_schema(conn)
            await save_history(client, conn, channel)


if __name__ == "__main__":
    asyncio.run(main())
