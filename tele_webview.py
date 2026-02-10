import os
import logging
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession
from config import TELEGRAM_API_ID, TELEGRAM_API_HASH, SESSION_FILE

# Global client instance
client = None

async def params_to_dict(params):
    return {p.split("=")[0]: p.split("=")[1] for p in params.split("&") if "=" in p}

async def get_client():
    global client
    if client is None:
        # Use a local session file
        client = TelegramClient(SESSION_FILE, TELEGRAM_API_ID, TELEGRAM_API_HASH)
    
    if not client.is_connected():
        await client.connect()
    
    # If not authorized, this will raise inside the usage or require interactive login
    # For a CLI tool, we usually do ensure_authorized() at the start
    if not await client.is_user_authorized():
        print("Telegram Client not authorized. Please run main.py interactively first.")
        # We don't want to crash directly here in a background task, but it will likely fail
    
    return client

async def resolve_deep_link(deep_link):
    """
    Resolves a Telegram deep link (Mini App) to a WebView HTTPS URL.
    Input example: https://t.me/portals/market?startapp=g5wbyy
    """
    cli = await get_client()

    if not await cli.is_user_authorized():
        print("Cannot resolve deep link: Client not authorized.")
        return None

    try:
        # Parse the deep link
        # expected: https://t.me/USERNAME/APPNAME?startapp=STARTPARAM
        # or: https://t.me/USERNAME?startapp=STARTPARAM
        
        # This is a heuristic parser. 
        # For 'https://t.me/portals/market?startapp=g5wbyy'
        # username='portals', app='market', startapp='g5wbyy'
        
        parts = deep_link.split('?')
        base_path = parts[0].replace('https://t.me/', '').replace('http://t.me/', '')
        params_str = parts[1] if len(parts) > 1 else ""
        
        path_segments = base_path.split('/')
        peer_username = path_segments[0]
        app_name = path_segments[1] if len(path_segments) > 1 else None
         
        # Parse params
        params = await params_to_dict(params_str)
        start_param = params.get('startapp') or params.get('start')
        
        # Request WebView
        # We need to resolve the peer first
        peer = await cli.get_input_entity(peer_username)
        
        # https://docs.telethon.dev/en/stable/modules/client.html#telethon.client.bots.BotMethods.request_webview
        # Note: request_webview is for bots? No, user accounts can open webviews too but via messages.requestWebView
        # Telethon helper: client.request_webview
        
        # Use raw API request
        from telethon import functions
        
        result = await cli(functions.messages.RequestWebViewRequest(
            peer=peer,
            bot=peer,
            platform='android',
            from_bot_menu=False,
            url=f"https://t.me/{peer_username}/{app_name or ''}",
            start_param=start_param
        ))
        
        final_url = result.url
        
        # Inject theme params if missing (required by some apps like Portal)
        if "tgWebAppThemeParams" not in final_url:
            import json
            import urllib.parse
            theme_params = {
                "bg_color": "#ffffff",
                "text_color": "#000000",
                "hint_color": "#707579",
                "link_color": "#3390ec",
                "button_color": "#3390ec",
                "button_text_color": "#ffffff"
            }
            encoded_params = urllib.parse.quote(json.dumps(theme_params))
            if "#" in final_url:
                final_url += f"&tgWebAppThemeParams={encoded_params}"
            else:
                final_url += f"#tgWebAppThemeParams={encoded_params}"
        
        return final_url
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error resolving deep link {deep_link}: {e}")
        return None

async def ensure_logged_in(interactive=False):
    """
    Run this at startup to ensure the user is logged in.
    """
    cli = await get_client()
    if not await cli.is_user_authorized():
        if not interactive:
            logger = logging.getLogger(__name__)
            logger.error("Telegram Client not authorized. Run 'python tele_webview.py' interactively to login.")
            raise RuntimeError("Telegram Client not authorized")
            
        print("Initial Telegram Login Required.")
        phone = input("Enter your phone number: ")
        await cli.send_code_request(phone)
        code = input("Enter the code you received: ")
        await cli.sign_in(phone, code)
        print("Successfully logged in and session saved.")
    else:
        # print("Telegram client is authorized.")
        pass

if __name__ == "__main__":
    # Test run
    async def main():
        # Interactive login when run directly
        await ensure_logged_in(interactive=True)
        # Test resolution
        # url = await resolve_deep_link("https://t.me/portals/market?startapp=g5wbyy")
        # print("Resolved:", url)
    
    loop = asyncio.new_event_loop()
    loop.run_until_complete(main())
