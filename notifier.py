import telegram
import asyncio
import logging
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logger = logging.getLogger(__name__)

async def send_alert(listing, rule_id, chat_id):
    """
    Sends a formatted alert message to the configured user.
    """
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Telegram Bot Token invalid")
        return

    bot = telegram.Bot(token=TELEGRAM_BOT_TOKEN)
    
    text = (
        f"✅ [{listing.get('source', 'UNKNOWN')}] New Listing Match\n"
        f"Gift: {listing.get('gift_name', 'Unknown')}\n"
        f"Model: {listing.get('model') or '-'}\n"
        f"Backdrop: {listing.get('backdrop') or '-'}\n"
        f"Price: {listing.get('price_ton', 'N/A')} TON\n"
        f"Link: {listing.get('listing_url') or 'N/A'}\n"
        f"Rule: {rule_id}"
    )
    
    try:
        await bot.send_message(chat_id=chat_id, text=text)
        logger.info(f"Alert sent for {listing.get('listing_uid')}")
    except Exception as e:
        logger.error(f"Failed to send alert: {e}")
