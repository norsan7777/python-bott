import logging
import requests
from playwright.async_api import async_playwright
import asyncio

logger = logging.getLogger(__name__)

async def fetch_url(url, use_playwright=False):
    """
    Fetches the content of a URL.
    """
    if not use_playwright:
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                if len(resp.text) > 500: 
                    return resp.text
            logger.info(f"Requests returned status {resp.status_code} or short content. Falling back to Playwright.")
        except Exception as e:
            logger.error(f"Requests fetch failed: {e}. Falling back to Playwright.")
    
    # Playwright Fallback
    logger.info("Fetching with Playwright...")
    async with async_playwright() as p:
        # Try to use system chrome if bundled chromium fails/is missing
        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-infobars"
        ]
        
        try:
            browser = await p.chromium.launch(headless=False, args=launch_args)
        except Exception:
            logger.info("Bundled Chromium not found. Trying System Chrome...")
            try:
                browser = await p.chromium.launch(headless=False, channel="chrome", args=launch_args)
            except Exception:
                logger.error("System Chrome also not found. Please install Chrome or Playwright browsers.")
                raise
        
        # Handle new page
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
            viewport={"width": 390, "height": 844}, # iPhone 12/13/14
            device_scale_factor=3,
            is_mobile=True,
            has_touch=True,
            locale="en-US",
            timezone_id="UTC"
        )
        
        # Stealth: Hide webdriver property
        await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        # Inject Telegram WebApp Mock if present in URL
        if "tgWebAppData=" in url:
            try:
                # Extract clean initData
                import urllib.parse
                fragment = urllib.parse.urlparse(url).fragment
                params = urllib.parse.parse_qs(fragment)
                auth_data = params.get('tgWebAppData', [''])[0]
                
                # We need to decode it once to get the raw query string format required for initData
                # The URL usually has it double encoded or just encoded.
                # Actually, Telegram.WebApp.initData expects the raw string "query_id=...&user=..."
                
                auth_data_decoded = urllib.parse.unquote(auth_data)
                
                # Also inject into sessionStorage which some frameworks use
                # The format usually expects the value of tgWebAppData
                
                injection_script = f"""
                console.log("Injecting Advanced Bridge Mock...");
                
                // --- 1. Bridge Mock (The Core) ---
                // This mimics the native interface injected by Android/iOS webviews
                window.TelegramWebviewProxy = {{
                    postEvent: function(eventType, eventData) {{
                        console.log("[Bridge] postEvent:", eventType, eventData);
                        
                        // Handle key handshake events immediately
                        if (eventType === 'web_app_request_theme') {{
                            window.Telegram.WebApp.receiveEvent('theme_changed', {{
                                theme_params: {{
                                    bg_color: "#ffffff",
                                    text_color: "#000000",
                                    hint_color: "#707579",
                                    link_color: "#3390ec",
                                    button_color: "#3390ec",
                                    button_text_color: "#ffffff",
                                    secondary_bg_color: "#f0f0f0"
                                }}
                            }});
                        }}
                        if (eventType === 'web_app_request_viewport') {{
                            window.Telegram.WebApp.receiveEvent('viewport_changed', {{
                                height: 800,
                                is_state_stable: true,
                                is_expanded: true
                            }});
                        }}
                         if (eventType === 'web_app_setup_closing_behavior') {{
                             // Ack
                        }}
                    }}
                }};
                
                // Helper to trigger events back to the app
                window.TelegramGameProxy_receiveEvent = function(eventType, eventData) {{
                    console.log("[Bridge] Receive:", eventType, eventData);
                    window.Telegram.WebApp.receiveEvent(eventType, eventData);
                }};

                // --- 2. Window.Telegram Mock (The Standard API) ---
                window.Telegram = {{
                    WebApp: {{
                        initData: "{auth_data_decoded}",
                        initDataUnsafe: Object.fromEntries(new URLSearchParams("{auth_data_decoded}")),
                        version: "7.0",
                        platform: "android", // Must match user-agent platform
                        colorScheme: "light",
                        themeParams: {{
                            bg_color: "#ffffff",
                            text_color: "#000000",
                            hint_color: "#707579",
                            link_color: "#3390ec",
                            button_color: "#3390ec",
                            button_text_color: "#ffffff"
                        }},
                        isExpanded: true,
                        viewportHeight: 800,
                        viewportStableHeight: 800,
                        isClosingConfirmationEnabled: false,
                        headerColor: "#ffffff",
                        backgroundColor: "#ffffff",
                        
                        // Events
                        onEvent: function(eventType, callback) {{ 
                            console.log("[WebApp] onEvent:", eventType);
                        }},
                        offEvent: function(eventType, callback) {{}},
                        sendData: function(data) {{ console.log("[WebApp] sendData:", data); }},
                        ready: function() {{ console.log("[WebApp] ready called"); }},
                        expand: function() {{ console.log("[WebApp] expand called"); }},
                        close: function() {{ console.log("[WebApp] close called"); }},
                        
                        // Accessors
                        HapticFeedback: {{ impactOccurred: function() {{}} }},
                        BackButton: {{ isVisible: false, show: function(){{}}, hide: function(){{}} }},
                        MainButton: {{ 
                            text: "CONTINUE", 
                            color: "#3390ec", 
                            textColor: "#ffffff", 
                            isVisible: false, 
                            isActive: true, 
                            isProgressVisible: false,
                            setText: function(){{}}, 
                            show: function(){{}}, 
                            hide: function(){{}},
                            enable: function(){{}},
                            disable: function(){{}}
                        }},
                        openInvoice: function(url) {{ console.log("[WebApp] openInvoice:", url); }},
                        openLink: function(url) {{ console.log("[WebApp] openLink:", url); }},
                        receiveEvent: function(eventType, eventData) {{
                            // Dispatch to internal listeners (simplified)
                            console.log("[WebApp] receiveEvent handled:", eventType);
                        }}
                    }}
                }};
                
                // --- 3. SessionStorage Injection ---
                try {{
                    window.sessionStorage.setItem('__telegram__initParams', JSON.stringify({{
                        tgWebAppData: "{auth_data_decoded}",
                        tgWebAppVersion: "7.0",
                        tgWebAppPlatform: "android",
                        tgWebAppThemeParams: {{
                             bg_color: "#ffffff",
                             text_color: "#000000",
                             hint_color: "#707579",
                             link_color: "#3390ec",
                             button_color: "#3390ec",
                             button_text_color: "#ffffff"
                        }}
                    }}));
                }} catch (e) {{
                    console.error("SessionStorage injection failed", e);
                }}

                // --- 4. Final Trigger ---
                // Dispatch event to notify that WebApp is ready
                window.dispatchEvent(new Event('Telegram.WebApp.ready'));
                console.log("Advanced Bridge Mocks injected successfully.");
                """
                logger.info(f"Injecting Advanced Bridge Mock with data length: {len(auth_data_decoded)}")
                await context.add_init_script(injection_script)


            except Exception as e:
                logger.error(f"Failed to inject Telegram Mock: {e}")

        page = await context.new_page()

        
        # Capture console logs
        page.on("console", lambda msg: logger.info(f"BROWSER CONSOLE: {msg.text}"))
        
        try:
            logger.info(f"Playwright Navigating to: {url}")
            
            # Log all network requests to find API endpoints
            page.on("request", lambda request: logger.info(f"NETWORK REQUEST: {request.method} {request.url}"))
            
            await page.goto(url, wait_until="networkidle", timeout=60000)
            
            # Wait for SPA to render content
            logger.info("Waiting 30s for content to load...")
            await page.wait_for_timeout(30000) 

            
            # Screenshot
            await page.screenshot(path="debug_screenshot.png", full_page=True)
            logger.info("Saved debug_screenshot.png")
            
            content = await page.content()
            return content
        except Exception as e:
            logger.error(f"Playwright fetch failed: {e}")
            return None
        finally:
            if 'browser' in locals():
                await browser.close()
