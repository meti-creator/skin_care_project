import asyncio
import os

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.errors import UsernameInvalidError, UsernameNotOccupiedError
from telethon.tl.types import Channel

load_dotenv()

api_id = int(os.getenv("TELEGRAM_API_ID"))
api_hash = os.getenv("TELEGRAM_API_HASH")


async def main():
    username = input("Enter channel username (e.g. @channel): ").strip()
    if not username:
        print("Please enter a username.")
        return

    async with TelegramClient("skincare", api_id, api_hash) as client:
        try:
            channel = await client.get_entity(username)
        except (ValueError, UsernameInvalidError, UsernameNotOccupiedError):
            print("Could not find that username. Check the spelling and try again.")
            return

        if not isinstance(channel, Channel) or not channel.broadcast:
            print("This username does not belong to a broadcast channel.")
            return

        print("Channel ID:", channel.id)
        print("Channel name:", channel.title)
        print("Username:", channel.username)
        print("Broadcast:", channel.broadcast)
        print("Verified:", bool(channel.verified))


if __name__ == "__main__":
    asyncio.run(main())
