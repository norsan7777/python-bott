import asyncio
import logging
import os
import sys

# Add current directory to path so imports work
sys.path.append(os.getcwd())

import config
import tele_webview
import fetchers
import parser_mrkt

# Monkeypatch session file to use the copy (avoiding lock)
tele_webview.SESSION_FILE = "verify.session"

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("verify_mrkt")

async def main():
    logger.info("Starting Market Verification...")

    # 1. Ensure Authorized
    logger.info("1. Checking Telegram Authorization...")
    try:
        await tele_webview.ensure_logged_in(interactive=False)
        logger.info("   Authorization OK.")
    except Exception as e:
        logger.error(f"   Authorization Failed: {e}")
        logger.error("   Please run 'python tele_webview.py' interactively first to login.")
        return

    # 2. Resolve Link
    link = config.MRKT_DEEPLINK
    logger.info(f"2. Resolving Deep Link: {link}")
    url = await tele_webview.resolve_deep_link(link)
    
    if not url:
        logger.error("   Failed to resolve deep link!")
        return
        
    logger.info(f"   Resolved URL: {url[:50]}...")

    # 3. Fetch Content
    logger.info("3. Fetching Content with Playwright...")
    html = await fetchers.fetch_url(url, use_playwright=True)
    
    if not html:
        logger.error("   Failed to fetch HTML content!")
        return

    logger.info(f"   Fetched {len(html)} bytes.")
    
    with open("debug_mrkt.html", "w", encoding="utf-8") as f:
        f.write(html)


    # 4. Parse Content
    logger.info("4. Parsing Listings...")
    listings = parser_mrkt.extract_listings_mrkt(html)
    
    logger.info(f"   Found {len(listings)} listings.")
    
    if listings:
        logger.info(f"   Sample Listing: {listings[0]}")
    else:
        logger.warning("   No listings found! Check the debug_screenshot.png to see what the page looked like.")
        
    logger.info("Verification Complete.")

if __name__ == "__main__":
    asyncio.run(main())
