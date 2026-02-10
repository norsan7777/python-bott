import logging
import aiohttp
from bs4 import BeautifulSoup
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)
from config import TELEGRAM_BOT_TOKEN
import storage

# States
GIFT_LINK, CONFIRM_DETAILS, MAX_PRICE = range(3)

# Setup logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows the main menu."""
    keyboard = [
        [InlineKeyboardButton("➕ New Alert", callback_data="new_alert")],
        [InlineKeyboardButton("📜 My Alerts", callback_data="my_alerts")],
        [InlineKeyboardButton("🗑 Delete Alert", callback_data="delete_alert")],
        [InlineKeyboardButton("❓ Help", callback_data="help")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("Main Menu:", reply_markup=reply_markup)
    else:
        await update.message.reply_text("Main Menu:", reply_markup=reply_markup)

async def new_alert_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Starts the New Alert flow."""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Send the gift link (t.me/nft/...)")
    return GIFT_LINK

async def process_gift_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Validates link and fetches details."""
    link = update.message.text.strip()
    
    if not (link.startswith("https://t.me/nft/") or link.startswith("t.me/nft/")):
        await update.message.reply_text("Invalid link. Must be t.me/nft/...")
        return GIFT_LINK
        
    if not link.startswith("https://"):
        link = "https://" + link

    # Fetch details
    await update.message.reply_text("Fetching gift details...")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(link, timeout=10) as resp:
                if resp.status != 200:
                   await update.message.reply_text("Failed to fetch page. Please try again.")
                   return GIFT_LINK
                text_content = await resp.text()

        soup = BeautifulSoup(text_content, 'lxml')
        
        # Scrape details (Heuristic based on Telegram generic preview pages)
        # Title is usually open graph title or specific h1
        og_title = soup.find("meta", property="og:title")
        title = og_title["content"] if og_title else "Unknown"
        
        # Remove number if present (e.g. "Gift Name #1234")
        # User requested: "sowred #124214" -> "sowred"
        if "#" in title:
            title = title.rsplit("#", 1)[0].strip()
        
        # Description often contains Model / Backdrop
        og_desc = soup.find("meta", property="og:description")
        desc = og_desc["content"] if og_desc else ""
        
        # Try to parse Model/Backdrop from desc or body
        # Example desc (multiline):
        # "Model: Barks Lightyear 2.5%
        # Backdrop: Pine Green 1%
        # Symbol: Something"
        model = "N/A"
        backdrop = "N/A"
        
        # Split by newlines to handle multiline descriptions
        lines = desc.split('\n')
        
        for line in lines:
            line = line.strip()
            if line.startswith("Model:"):
                # Extract everything after "Model:" on this line only
                model = line.split("Model:", 1)[1].strip()
                # Remove trailing percentage if present (e.g. "2.5%")
                if '%' in model:
                    model = model.split('%')[0].strip()
                    # Remove the percentage number itself
                    parts = model.rsplit(' ', 1)
                    if len(parts) > 1 and parts[1].replace('.', '').isdigit():
                        model = parts[0].strip()
                    
            elif line.startswith("Backdrop:"):
                # Extract everything after "Backdrop:" on this line only
                backdrop = line.split("Backdrop:", 1)[1].strip()
                # Remove trailing percentage if present
                if '%' in backdrop:
                    backdrop = backdrop.split('%')[0].strip()
                    # Remove the percentage number itself
                    parts = backdrop.rsplit(' ', 1)
                    if len(parts) > 1 and parts[1].replace('.', '').isdigit():
                        backdrop = parts[0].strip()
            
        # Store in context
        context.user_data['gift_data'] = {
            'link': link,
            'name': title,
            'model': model,
            'backdrop': backdrop
        }
        
        text = (
            f"Found Gift:\n"
            f"Name: {title}\n"
            f"Model: {model}\n"
            f"Backdrop: {backdrop}\n\n"
            "Select Matching Mode:"
        )
        
        keyboard = [
            [InlineKeyboardButton("A: Name ONLY", callback_data="A")],
            [InlineKeyboardButton("B: Name + Model", callback_data="B")],
            [InlineKeyboardButton("C: Name + Model + Backdrop", callback_data="C")],
            [InlineKeyboardButton("D: Name + Backdrop", callback_data="D")],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
        ]
        
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        return CONFIRM_DETAILS
        
    except Exception as e:
        logger.error(e)
        await update.message.reply_text("Error fetching link. Try again.")
        return GIFT_LINK

async def match_mode_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle mode selection."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if data == "cancel":
        await query.edit_message_text("Cancelled.")
        return ConversationHandler.END
    
    # Validate mode
    if data not in ['A', 'B', 'C', 'D']:
        await query.edit_message_text("Invalid mode. Please try again.")
        return ConversationHandler.END
        
    context.user_data['match_mode'] = data
    await query.edit_message_text(f"Selected Mode: {data}\nNow enter MAX PRICE in TON (e.g. 7.5):")
    return MAX_PRICE

async def process_max_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save the rule."""
    text = update.message.text.strip()
    try:
        price = float(text)
    except ValueError:
        await update.message.reply_text("Invalid number. Please enter a number like 5 or 10.5")
        return MAX_PRICE
        
    data = context.user_data.get('gift_data')
    mode = context.user_data.get('match_mode')
    chat_id = update.effective_chat.id
    
    # Save to DB
    # Save to DB
    await storage.add_rule(
        user_chat_id=chat_id,
        gift_name=data['name'],
        model=data['model'],
        backdrop=data['backdrop'],
        match_mode=mode,
        max_price_ton=price,
        original_link=data['link']
    )
    
    await update.message.reply_text("✅ Alert Saved successfully!")
    await start(update, context) # Show menu
    return ConversationHandler.END

async def list_alerts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show saved alerts."""
    query = update.callback_query
    await query.answer()
    
    chat_id = update.effective_chat.id
    rules = await storage.get_rules(chat_id)
    
    if not rules:
        await query.edit_message_text("No alerts found.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Back", callback_data="start")]]))
        return
        
    text = "📜 Your Alerts:\n\n"
    for r in rules:
        text += f"ID: {r['rule_id']} | {r['gift_name']} | Max: {r['max_price_ton']} TON | Mode: {r['match_mode']}\n"
    
    keyboard = [[InlineKeyboardButton("Back", callback_data="start")]]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def delete_alert_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ask for ID to delete."""
    query = update.callback_query
    await query.answer()
    
    # Just a simple prompt, reusing context handler might be overkill but let's do a simple message wait?
    # Or just asking them to type /delete <id> is easier for MVP?
    # User requirement: "Delete Alert: Ask for rule_id then delete."
    
    # Ideally should be a Conversation, but let's just ask them to reply with ID if we are in a conversation
    # But wait, this is a separate button. 
    # Let's use a force_reply or just tell them usage.
    
    # Simplest way: Prompt user "Reply with the Rule ID to delete" and capture it.
    # But that requires a state.
    # Let's skip complex state for delete and offer a command: /delete <id>
    
    await query.edit_message_text(
        "To delete a specific alert, send command:\n/delete <rule_id>\nExample: /delete 1\n\nOr click below to delete ALL alerts:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🗑 DELETE ALL ALERTS", callback_data="delete_all_confirm")],
            [InlineKeyboardButton("Back", callback_data="start")]
        ])
    )

async def delete_all_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ask for confirmation before deleting all rules."""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "⚠️ ARE YOU SURE?\n\nThis will permanently delete ALL your saved alerts.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ YES, DELETE ALL", callback_data="delete_all_action")],
            [InlineKeyboardButton("❌ NO, CANCEL", callback_data="delete_alert")]
        ])
    )

async def delete_all_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Execute delete all."""
    query = update.callback_query
    await query.answer()
    
    chat_id = update.effective_chat.id
    count = storage.delete_all_rules(chat_id)
    
    await query.edit_message_text(
        f"✅ Deleted {count} alerts.\nYou have no active alerts now.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Back", callback_data="start")]])
    )

async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        rule_id = int(context.args[0])
        deleted = await storage.delete_rule(rule_id, update.effective_chat.id)
        if deleted:
            await update.message.reply_text(f"✅ Rule {rule_id} deleted.")
        else:
            await update.message.reply_text(f"❌ Rule {rule_id} not found.")
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /delete <rule_id>")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    
    text = (
        "❓ Help\n\n"
        "1. Create Alert: Send a t.me/nft/... link\n"
        "2. Choose match mode (Name only, or with Model/Backdrop)\n"
        "3. Set Max Price\n"
        "4. I will notify you when I find a match!"
    )
    keyboard = [[InlineKeyboardButton("Back", callback_data="start")]]
    
    if query:
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Operation cancelled.")
    return ConversationHandler.END

async def new_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /new command - starts rule creation directly."""
    await update.message.reply_text("Send the gift link (t.me/nft/...)")
    return GIFT_LINK

async def delete_all_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /delete_all command - asks for confirmation."""
    keyboard = [
        [InlineKeyboardButton("✅ YES, DELETE ALL", callback_data="delete_all_action")],
        [InlineKeyboardButton("❌ CANCEL", callback_data="delete_all_cancel")]
    ]
    await update.message.reply_text(
        "⚠️ ARE YOU SURE?\n\nThis will permanently delete ALL your saved alerts.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def delete_all_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle cancel in delete_all flow."""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Cancelled. No alerts were deleted.")

def run_bot_polling():
    """Runs the bot in polling mode (standalone)."""
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(new_alert_start, pattern="^new_alert$"),
            CommandHandler("new", new_command)
        ],
        states={
            GIFT_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_gift_link)],
            CONFIRM_DETAILS: [CallbackQueryHandler(match_mode_selected)],
            MAX_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_max_price)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel), 
            CallbackQueryHandler(match_mode_selected, pattern="^cancel$"),
            CommandHandler("new", new_command)  # /new can restart conversation
        ]
    )
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(start, pattern="^start$"))
    
    application.add_handler(CommandHandler("delete", delete_command))
    application.add_handler(CommandHandler("delete_all", delete_all_command))
    application.add_handler(CallbackQueryHandler(delete_alert_start, pattern="^delete_alert$"))
    application.add_handler(CallbackQueryHandler(delete_all_confirm, pattern="^delete_all_confirm$"))
    application.add_handler(CallbackQueryHandler(delete_all_action, pattern="^delete_all_action$"))
    application.add_handler(CallbackQueryHandler(delete_all_cancel, pattern="^delete_all_cancel$"))
    application.add_handler(CallbackQueryHandler(list_alerts, pattern="^my_alerts$"))
    application.add_handler(CallbackQueryHandler(help_cmd, pattern="^help$"))
    
    application.add_handler(conv_handler)
    
    return application
