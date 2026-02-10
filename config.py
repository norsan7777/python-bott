import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Debug Flags
DEBUG_PORTAL = os.getenv("DEBUG_PORTAL") == "1"
DEBUG_LINKS = os.getenv("DEBUG_LINKS") == "1"

# Deep Link Configuration
PORTAL_STARTAPP_CODE = os.getenv("PORTAL_STARTAPP_CODE", "g5wbyy")

# Telegram Credentials
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
TELEGRAM_API_ID = os.getenv("TELEGRAM_API_ID")
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH")

# Monitoring Configuration
POLL_SECONDS = float(os.getenv("POLL_SECONDS", "5"))
MRKT_COUNT = int(os.getenv("MRKT_COUNT", "20"))
PORTAL_LIMIT = int(os.getenv("PORTAL_LIMIT", "200"))

# Portal Throttling Configuration
PORTAL_EXTRA_PAGES_EVERY_N = int(os.getenv("PORTAL_EXTRA_PAGES_EVERY_N", "5"))
PORTAL_PAGE_DELAY_MIN = float(os.getenv("PORTAL_PAGE_DELAY_MIN", "0.6"))
PORTAL_PAGE_DELAY_MAX = float(os.getenv("PORTAL_PAGE_DELAY_MAX", "1.2"))
PORTAL_429_BACKOFF_DEFAULT = int(os.getenv("PORTAL_429_BACKOFF_DEFAULT", "60"))

# Deep Links
PORTAL_DEEPLINK = "https://t.me/portals/market?startapp=g5wbyy"
MRKT_DEEPLINK = "https://t.me/mrkt/app?startapp=886282489"

# API Configuration
MRKT_AUTH_TOKEN = os.getenv("MRKT_AUTH_TOKEN")
PORTAL_AUTH_TOKEN = os.getenv("PORTAL_AUTH_TOKEN")

MRKT_API_URL = "https://api.tgmrkt.io/api/v1/gifts/saling"
PORTAL_API_URL = "https://portal-market.com/api/nfts/search"

# CSS Selector Placeholders (can be updated as selectors are discovered)
# Format: {"gift_name": "css_selector", "price": "css_selector", ...}
PORTAL_SELECTORS = {}
MRKT_SELECTORS = {}

# TONNEL Configuration
TONNEL_ENABLED = os.getenv("TONNEL_ENABLED") == "1"
TONNEL_LIMIT = int(os.getenv("TONNEL_LIMIT", "30"))
TONNEL_PAGE = int(os.getenv("TONNEL_PAGE", "1"))
TONNEL_USER_AUTH = os.getenv("TONNEL_USER_AUTH", "")

# Session File Paths
SESSION_FILE = "user.session"
DB_FILE = "gift_monitor.db"
