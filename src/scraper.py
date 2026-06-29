import os
import json
import asyncio
import logging
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from telethon import TelegramClient

load_dotenv()

API_ID = int(os.getenv("TELEGRAM_API_ID"))
API_HASH = os.getenv("TELEGRAM_API_HASH")
PHONE = os.getenv("TELEGRAM_PHONE")

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_MSG_DIR = BASE_DIR / "data" / "raw" / "telegram_messages"
RAW_IMG_DIR = BASE_DIR / "data" / "raw" / "images"
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "scraper.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

CHANNELS = [
    "CheMed123",
    "lobelia4cosmetics",
    "tikvahpharma",
]


def safe_channel_name(channel: str) -> str:
    return channel.replace("@", "").replace("/", "_")


async def scrape_channel(client: TelegramClient, channel: str, limit: int = 100):
    channel_safe = safe_channel_name(channel)

    logging.info(f"Started scraping channel: {channel}")

    async for message in client.iter_messages(channel, limit=limit):
        if not message.date:
            continue

        message_date = message.date.strftime("%Y-%m-%d")
        output_dir = RAW_MSG_DIR / message_date
        output_dir.mkdir(parents=True, exist_ok=True)

        image_path = None
        has_media = bool(message.media)

        if message.photo:
            img_dir = RAW_IMG_DIR / channel_safe
            img_dir.mkdir(parents=True, exist_ok=True)

            image_path = img_dir / f"{message.id}.jpg"
            await client.download_media(message, file=image_path)

        record = {
            "message_id": message.id,
            "channel_name": channel_safe,
            "message_date": message.date.isoformat(),
            "message_text": message.message,
            "has_media": has_media,
            "image_path": str(image_path) if image_path else None,
            "views": message.views,
            "forwards": message.forwards,
            "raw": message.to_dict(),
        }

        output_file = output_dir / f"{channel_safe}.json"

        with open(output_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

    logging.info(f"Finished scraping channel: {channel}")


async def main():
    client = TelegramClient("telegram_scraper_session", API_ID, API_HASH)

    await client.start(phone=PHONE)

    for channel in CHANNELS:
        try:
            await scrape_channel(client, channel, limit=100)
        except Exception as e:
            logging.exception(f"Error scraping {channel}: {e}")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())