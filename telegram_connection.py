import os 
import asyncio
from dotenv import load_dotenv
from telethon import TelegramClient

load_dotenv()

api_id = int(os.getenv("TELEGRAM_API_ID"))
api_hash = int(os.getenv("TELEGRAM_API_HASH"))

client = TelegramClient("skincare", api_id, api_hash)
async def main():
    await client.start()
    print("Client Created")

    await client.run_until_disconnected()
if __name__ == "__main__":
    asyncio.run(main())