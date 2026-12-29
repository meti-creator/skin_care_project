import asyncio
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

api_id = int(os.getenv("TELEGRAM_API_ID"))
api_hash = os.getenv("TELEGRAM_API_HASH")

(ROOT / "data").mkdir(exist_ok=True)

conn = sqlite3.connect(ROOT / "data" / "telegram.db")
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS telegram_messages (
        channel_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        message_date TEXT,
        message_text TEXT,
        has_media INTEGER,
        edited_at TEXT,
        PRIMARY KEY (channel_id, message_id)
    )
""")


async def main():
    username = input("Enter channel username: ").strip()

    async with TelegramClient(
        str(ROOT / "skincare"), api_id, api_hash
    ) as client:

        channel = await client.get_entity(username)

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

        conn.commit()

        print("Ingestion completed")
        print("Total messages:", total)
        print("New messages:", inserted)
        print("Duplicates:", duplicates)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        conn.close()
        