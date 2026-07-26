import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import config
from database.database import init_db
from handlers.users import (
    start,
    profile,
    deposit,
    store,
    orders,
    support
)
from handlers.admin import (
    admin_panel,
    deposits_admin,
    orders_admin,
    products_admin
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stdout
)
logger = logging.getLogger("GamingStoreBot")

async def main():
    logger.info("Initializing Gaming Store Bot Database...")
    await init_db()
    logger.info("Database initialized successfully!")

    if not config.BOT_TOKEN or config.BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        logger.error(
            "❌ ERROR: BOT_TOKEN is not set or contains default placeholder!\n"
            "Please update the BOT_TOKEN in your .env file with a valid token from Telegram @BotFather."
        )
        print("\n" + "="*70)
        print("⚠️  تحذير: توكن البوت غير محدد أو يحتوي القيمة الافتراضية!")
        print("يرجى فتح ملف .env ووضع توكن البوت الخاص بك من @BotFather ثم تشغيل main.py مرة أخرى.")
        print("="*70 + "\n")
        return

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Register Routers
    # Admin Routers first
    dp.include_router(admin_panel.router)
    dp.include_router(deposits_admin.router)
    dp.include_router(orders_admin.router)
    dp.include_router(products_admin.router)

    # User Routers
    dp.include_router(start.router)
    dp.include_router(profile.router)
    dp.include_router(deposit.router)
    dp.include_router(store.router)
    dp.include_router(orders.router)
    dp.include_router(support.router)

    logger.info("Starting Telegram Bot long polling...")
    try:
        # Drop pending updates to avoid backlog on restart
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped successfully.")
