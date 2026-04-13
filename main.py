import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, OPENROUTER_API_KEY
import database as db
from handlers import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    stream=sys.stdout,
)


def main() -> None:
    if not BOT_TOKEN or "ВСТАВИТЬ" in BOT_TOKEN:
        logging.error("Укажи BOT_TOKEN в файле .env (см. .env.example)")
        sys.exit(1)
    if not OPENROUTER_API_KEY or "ВСТАВИТЬ" in OPENROUTER_API_KEY:
        logging.error("Укажи OPENROUTER_API_KEY в файле .env")
        sys.exit(1)

    db.init_db()
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    bot = Bot(token=BOT_TOKEN)
    logging.info("Бот запущен (long polling). Bot API: https://api.telegram.org/bot<TOKEN>/")
    asyncio.run(dp.start_polling(bot))


if __name__ == "__main__":
    main()
