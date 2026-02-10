import asyncio
import logging
import platform

# Windows Asyncio Policy Fix
# Windows Asyncio Policy Fix
# if platform.system() == 'Windows':
#     asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import config
import bot
import monitor
import storage
from tele_webview import ensure_logged_in

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

async def run_bot_instance(application):
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    
    # Keep running until stop signal
    # The monitor loop will run alongside.
    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        await application.updater.stop()
        await application.stop()
        await application.shutdown()

async def main():
    logger.info("Starting Telegram Gift Monitor...")

    # 0. Initialize DB (Async)
    await storage.init_db()

    # 1. Ensure Telethon Login
    # This must be done before the monitor loop starts to ensure we have a session.
    try:
        await ensure_logged_in()
    except Exception as e:
        logger.error(f"Failed to log in to Telegram: {e}")
        return

    # 2. Build Bot
    application = bot.run_bot_polling()
    
    # 3. Create Tasks
    # Run monitor in background task
    monitor_task = asyncio.create_task(monitor.monitor_loop())
    
    # Run bot in foreground (blocking)
    logger.info("Bot polling starting...")
    await application.initialize()
    await application.start()
    await application.updater.start_polling() 
    
    try:
        # Wait on monitor task
        await monitor_task
    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("Stopping...")
    finally:
        await application.updater.stop()
        await application.stop()
        await application.shutdown()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
