import asyncio
import logging
import os
import sys

try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

config_errors = config.get_config_errors()
if config_errors:
    for err in config_errors:
        logging.error("Config error: %s", err)
    logging.error(
        "Set required variables in Heroku Settings -> Reveal Config Vars "
        "(or in your local .env file — note .env is excluded from Docker builds)."
    )
    sys.exit(1)

if not config.ADMIN_IDS:
    logging.warning("ADMIN_IDS is empty; admin commands and panel access will be unavailable.")

from pyrogram import Client, idle
from pyrogram import utils as pyrogram_utils
import database
from services.zip_extractor import executor as zip_executor
from utils.auto_delete import cancel_active_tasks, recover_pending_deletes

# Support newer Telegram channel/supergroup IDs beyond Pyrogram 2.0.106's hardcoded bounds
pyrogram_utils.MIN_CHAT_ID = -999999999999
pyrogram_utils.MIN_CHANNEL_ID = -100999999999999

# Ensure temp directories exist
os.makedirs("downloads", exist_ok=True)
os.makedirs("temp", exist_ok=True)


async def main():
    app = Client(
        "ZIPExtractorBot",
        api_id=config.API_ID,
        api_hash=config.API_HASH,
        bot_token=config.BOT_TOKEN,
        plugins=dict(root="handlers"),
    )
    logging.info("Bot is starting...")
    await app.start()
    await recover_pending_deletes(app)
    logging.info("Bot is running.")
    try:
        await idle()
    finally:
        await cancel_active_tasks()
        await app.stop()
        database.client.close()
        zip_executor.shutdown(wait=False)


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
