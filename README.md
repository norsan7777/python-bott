# Telegram Gift Monitor

A Python tool to monitor Telegram Mini Apps (Portal & MRKT) for new Gift listings and alert via Telegram Bot.

## Features
- **Interactive Bot**: Create alerts by sending gift links.
- **Dual Source Monitoring**: Checks both Portal and MRKT Mini Apps.
- **Deep Link Resolution**: Uses Telethon to resolve Mini App deep links to webviews.
- **Price Alerting**: Only alerts if price is below your limit.
- **Heuristic Parsing**: Attempts to parse listings even if sites update selectors.

## Prerequisites
- Python 3.9+
- A Telegram Account (for the User Session)
- A Telegram Bot (from @BotFather)

## Installation

1. **Install Python Dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

2. **Install Playwright Browsers**
   ```powershell
   playwright install
   ```

3. **Configure Environment**
   Create a file named `.env` in this folder with the following content:
   ```env
   # Your Bot Token from BotFather
   TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11

   # Your numeric Chat ID (Start bot and use a lookup tool or logs to find it)
   TELEGRAM_CHAT_ID=123456789

   # Telegram API Credentials (from my.telegram.org)
   TELEGRAM_API_ID=123456
   TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
   
   # API Auth Tokens (Required for Monitor)
   # Get these from browser Developer Tools > Network Tab (look for requests to api.tgmrkt.io or portal-market.com)
   MRKT_AUTH_TOKEN=bearer_...
   PORTAL_AUTH_TOKEN=bearer_...

   # Config
   POLL_SECONDS=20
   ```

## First Run (Important)

The first time you run the script, you **MUST** run it interactively to log in to your Telegram User account (for Telethon).

```powershell
python main.py
```

- Watch the console.
- It will ask for your **Phone Number**.
- Enter the **Code** sent to your Telegram app.
- Once logged in, it will save `user.session` and start the bot/monitor.

## Usage

1. **Start the Bot in Telegram**: Open your bot and send `/start`.
2. **Create Alert**:
   - Click "➕ New Alert".
   - Send a link to a gift (e.g., `https://t.me/nft/SnoopDogg-374175`).
   - Select matching mode (Name, Model, Backdrop).
   - Enter your Max Price (in TON).
3. **Wait**: The monitor checks every ~20 seconds.
4. **Receive Alerts**: If a new listing appears below your price, you get a message!

## Files
- `main.py`: Entry point.
- `monitor.py`: Core loop.
- `bot.py`: Telegram Bot logic.
- `parser_*.py`: Scraping logic.
- `storage.py`: SQLite database (`gift_monitor.db`).

## Troubleshooting
- **Login fails**: Delete `user.session` and run `python main.py` again.
- **No alerts**: Check console logs. Ensure `TELEGRAM_CHAT_ID` is correct.
