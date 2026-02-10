import logging
import requests
import datetime
import hashlib
import os
import config
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Setup logging
logger = logging.getLogger("api_clients")

# Shared session with retries
session = requests.Session()
retries = Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
session.mount('https://', HTTPAdapter(max_retries=retries))

def get_session():
    return session

def strip_rarity_parens(text):
    """
    Remove trailing rarity percentages like ' (3%)' or ' (1.2%)' from TONNEL fields.
    Example: "Frida Planter (3%)" -> "Frida Planter"
    """
    if not text:
        return ""
    import re
    return re.sub(r'\s*\(\d+(\.\d+)?%\)\s*$', '', text).strip()

def normalize_listing(listing_uid, source, gift_name, model, backdrop, price_ton, listing_url, raw_data=None):
    """
    Standardizes the listing dictionary format.
    """
    return {
        "listing_uid": str(listing_uid),
        "source": source,
        "gift_name": str(gift_name).strip(),
        "model": str(model).strip() if model else "",
        "backdrop": str(backdrop).strip() if backdrop else "",
        "price_ton": float(price_ton) if price_ton is not None else None,
        "listing_url": str(listing_url) if listing_url else "",
        "timestamp_seen": datetime.datetime.now().isoformat(),
        "raw": raw_data if raw_data else {}
    }

def fetch_mrkt_listings(debug_dump=False):
    """
    Fetches listings from MRKT API using the verified payload.
    Method: POST
    URL: https://api.tgmrkt.io/api/v1/gifts/saling
    """
    if not config.MRKT_AUTH_TOKEN:
        logger.error("MRKT_AUTH_TOKEN is missing in config/env. skipping MRKT check.")
        return []

    url = "https://api.tgmrkt.io/api/v1/gifts/saling"
    
    # Auth Token Handling: Try to be smart but respectful of user input
    token = config.MRKT_AUTH_TOKEN.strip()
    
    headers = {
        "Authorization": token, 
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://cdn.tgmrkt.io",
        "Referer": "https://cdn.tgmrkt.io/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    # Exact payload as requested by user
    payload = {
      "count": config.MRKT_COUNT,
      "cursor": "",
      "collectionNames": [],
      "modelNames": [],
      "backdropNames": [],
      "symbolNames": [],
      "craftable": None,
      "giftType": None,
      "isNew": None,
      "isPremarket": None,
      "isTransferable": None,
      "lowToHigh": False,
      "luckyBuy": None,
      "maxPrice": None,
      "minPrice": None,
      "number": None,
      "ordering": "None",
      "query": None,
      "removeSelfSales": None
    }
    
    try:
        response = session.post(url, json=payload, headers=headers, timeout=10)
        
        # Retry with Bearer if 401 and not already present
        if response.status_code == 401:
             if not token.lower().startswith("bearer") and not token.lower().startswith("tma"):
                logger.warning("MRKT 401 Unauthorized. Retrying with 'Bearer ' prefix...")
                headers["Authorization"] = f"Bearer {token}"
                response = session.post(url, json=payload, headers=headers, timeout=10)
        
        if response.status_code in [401, 403]:
            logger.error(f"MRKT API {response.status_code} Unauthorized. Token invalid/expired.")
            return []
            
        if response.status_code == 400:
             logger.error(f"MRKT API 400 Bad Request. Body: {response.text[:500]}")
             return []

        response.raise_for_status()
        data = response.json()
        
        if debug_dump:
            logger.info(f"MRKT RAW RESP (First 200 chars): {str(data)[:200]}")

        listings = []
        
        # Expected response: { "gifts": [...], "cursor": "...", "total": N }
        items = data.get("gifts", [])
        if not items and debug_dump:
             logger.warning(f"MRKT: No gifts found in response. Keys: {list(data.keys())}")

        for item in items:
            try:
                # ID (UUID)
                uid = item.get("id")
                if not uid: continue
                
                # Name (title > collectionName > name)
                # Extract all fields for debugging
                raw_title = item.get("title")
                raw_collection = item.get("collectionName")
                raw_name = item.get("name")
                
                # Choose gift_name with priority: title > collectionName > name
                name = raw_title or raw_collection or raw_name or "Unknown"
                
                # Model / Backdrop
                model = item.get("modelName") or ""
                backdrop = item.get("backdropName") or ""
                
                # Price Extraction
                # Search for price fields
                price_ton = 0.0
                
                # Potential keys: price, priceTon, salePrice, salePriceTon, floorPrice, etc.
                # Inspect the item keys
                found_price = False
                for key in ["price", "priceTon", "salePrice", "salePriceTon", "amount", "cost"]:
                     if key in item and item[key] is not None:
                         try:
                             val_f = float(item[key])
                             # Heuristic: If price is > 1,000,000, it's likely nanoTON (1 TON = 1e9 nano)
                             # Gifts are rarely 1M TON.
                             if val_f > 1000000:
                                 val_f = val_f / 1_000_000_000
                             
                             price_ton = val_f
                             found_price = True
                             break
                         except:
                             pass
                
                if not found_price:
                    # Look one level deep?
                    # e.g. "sale": { "price": ... }
                    pass

                # If price is huge (nanoTON?), convert. 
                # User didn't specify units, but typically 1 TON = 1e9 nanoTON.
                # If price > 1000000, assume nanoTON. 
                # Wait, generic price is usually float in JSON or nanoString.
                # Without explicit instruction on units, I will assume the API returns float TON 
                # OR huge integer. 
                # Safest check: If > 1,000,000, divide by 1e9? 
                # Let's stick to raw float for now, or check typical values from earlier logs.
                # Earlier logs showed "floorPriceNanoTons": 524350000 -> 0.52 TON.
                # So if the key is *Nano*, divide by 1e9.
                # If the key is just "price", it might be float.
                # I'll add a check for "Nano" in the key name during my search loop.
                
                # Actually, let's refine the search loop to handle Nano.
                if not found_price:
                    for key, val in item.items():
                        if "price" in key.lower() or "sale" in key.lower():
                             if val is not None:
                                 try:
                                     val_f = float(val)
                                     if "nano" in key.lower():
                                         val_f = val_f / 1_000_000_000
                                     price_ton = val_f
                                     found_price = True
                                     break
                                 except:
                                     continue

                # URL - Telegram miniapp deep link
                # MRKT format: https://t.me/mrkt/app?startapp={UUID_WITHOUT_DASHES}
                # Example: https://t.me/mrkt/app?startapp=9e8debfe2ab74d098951e139c766c590
                if uid:
                    # Remove dashes from UUID for startapp parameter
                    startapp = uid.replace("-", "")
                    listing_url = f"https://t.me/mrkt/app?startapp={startapp}"
                else:
                    listing_url = ""
                    logger.warning(f"MRKT item missing 'id' field, cannot generate deep link. Keys: {list(item.keys())}")

                normalized = normalize_listing(
                    listing_uid=uid,
                    source="MRKT",
                    gift_name=name,
                    model=model,
                    backdrop=backdrop,
                    price_ton=price_ton,
                    listing_url=listing_url,
                    raw_data=item if (debug_dump or os.getenv("DEBUG_MATCH") == "1") else None
                )
                listings.append(normalized)

            except Exception as e:
                if debug_dump:
                    logger.error(f"Error parsing MRKT item: {e}")
                continue

        # DEBUG_MATCH logging for MRKT gift_name extraction
        if os.getenv("DEBUG_MATCH") == "1" and listings:
            logger.info(f"[DEBUG_MATCH] MRKT: First {min(5, len(listings))} items gift_name extraction:")
            for i, listing in enumerate(listings[:5]):
                raw_data = listing.get('raw', {})
                logger.info(f"  [{i+1}] raw_title='{raw_data.get('title')}', raw_collectionName='{raw_data.get('collectionName')}', raw_name='{raw_data.get('name')}'")
                logger.info(f"       chosen_gift_name='{listing.get('gift_name')}', normalized='{listing.get('gift_name', '').lower().strip()}'")

        # DEBUG_LINKS logging
        if config.DEBUG_LINKS and listings:
            logger.info(f"[DEBUG_LINKS] MRKT: First {min(3, len(listings))} items:")
            for i, listing in enumerate(listings[:3]):
                logger.info(f"  [{i+1}] source={listing['source']}, uid={listing['listing_uid']}, url={listing['listing_url']}")
        
        # DEBUG_MRKT logging
        if os.getenv("DEBUG_MRKT") == "1" and listings:
            logger.info(f"[DEBUG_MRKT] MRKT: Sample standardized listing:")
            sample = listings[0]
            logger.info(f"  listing_uid: {sample['listing_uid']} (with dashes)")
            logger.info(f"  gift_name: '{sample['gift_name']}'")
            logger.info(f"  model: '{sample['model']}'")
            logger.info(f"  backdrop: '{sample['backdrop']}'")
            logger.info(f"  price_ton: {sample['price_ton']}")
            logger.info(f"  listing_url: {sample['listing_url']}")
            logger.info(f"  source: {sample['source']}")

        return listings

    except Exception as e:
        logger.error(f"Error fetching MRKT listings: {e}")
        return []

def fetch_portal_listings(limit=50, offset=0, debug_dump=False):
    """
    Fetches listings from PORTAL Market API.
    Method: GET
    """
    if not config.PORTAL_AUTH_TOKEN:
        logger.error("PORTAL_AUTH_TOKEN is missing in config/env. skipping Portal check.")
        return []

    url = config.PORTAL_API_URL
    headers = {
        "Authorization": config.PORTAL_AUTH_TOKEN, 
        "Accept": "application/json",
        "Referer": "https://portal-market.com/",
        "Origin": "https://portal-market.com",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    params = {
        "offset": offset,
        "limit": limit,
        "status": "listed",
        "exclude_bundled": "true",
        "premarket_status": "all"
    }
    
    try:
        response = session.get(url, params=params, headers=headers, timeout=10)
        
        # Handle 429 - Rate Limiting
        if response.status_code == 429:
            # Extract Retry-After header (could be seconds or HTTP date)
            retry_after_raw = response.headers.get("Retry-After")
            retry_after_seconds = config.PORTAL_429_BACKOFF_DEFAULT
            
            if retry_after_raw:
                try:
                    # Try parsing as integer seconds
                    retry_after_seconds = int(retry_after_raw)
                except ValueError:
                    # Could be HTTP date format - use default for simplicity
                    logger.warning(f"Portal 429: Retry-After header '{retry_after_raw}' not an integer, using default")
            
            logger.warning(f"Portal 429 Rate Limit! URL: {url}, Retry-After: {retry_after_raw or 'N/A'}, Backoff: {retry_after_seconds}s")
            
            # Return special error dict to signal backoff to monitor
            return {"error": "429", "backoff_seconds": retry_after_seconds}
        
        response.raise_for_status()
        data = response.json()
        
        if debug_dump:
            logger.info(f"PORTAL RAW RESP (First 200 chars): {str(data)[:200]}")
            
        listings = []
        
        # Valid structure: { "results": [ ... ] }
        items = data.get("results", [])
             
        for item in items:
            try:
                # ID
                uid = item.get("id")
                
                # Name
                name = item.get("name") or "Unknown"
                
                # Price (String in response, needs float)
                price_ton = 0.0
                price_raw = item.get("price")
                if price_raw:
                     # "5.5" string
                     price_ton = float(price_raw)
                     
                # Attributes - List of { type: "model", value: "..." }
                model = ""
                backdrop = ""
                
                attrs = item.get("attributes", [])
                for attr in attrs:
                    a_type = attr.get("type", "").lower()
                    a_val = attr.get("value", "")
                    
                    if a_type == "model":
                        model = a_val
                    elif a_type == "backdrop":
                        backdrop = a_val
                
                # URL - Telegram miniapp deep link
                # Portal format: https://t.me/portals_market_bot/market?startapp=gift_{LISTING_ID}_{STARTAPP_CODE}
                # Example: https://t.me/portals_market_bot/market?startapp=gift_019c3be9-7f2d-78ea-a8e7-a26e7bbceb47_g5wbyy
                if uid:
                    listing_url = f"https://t.me/portals_market_bot/market?startapp=gift_{uid}_{config.PORTAL_STARTAPP_CODE}"
                else:
                    listing_url = ""
                    logger.warning(f"Portal item missing 'id' field, cannot generate deep link. Keys: {list(item.keys())}")
                
                normalized = normalize_listing(
                    listing_uid=uid,
                    source="PORTAL",
                    gift_name=name,
                    model=model,
                    backdrop=backdrop,
                    price_ton=price_ton,
                    listing_url=listing_url,
                    raw_data=item if debug_dump else None
                )
                listings.append(normalized)
            except Exception as e:
                # logger.error(f"Parse error portal item: {e}")
                continue
        
        # DEBUG_LINKS logging
        if config.DEBUG_LINKS and listings:
            logger.info(f"[DEBUG_LINKS] Portal: First {min(3, len(listings))} items:")
            for i, listing in enumerate(listings[:3]):
                logger.info(f"  [{i+1}] source={listing['source']}, uid={listing['listing_uid']}, url={listing['listing_url']}")
                
        return listings
        
    except Exception as e:
        logger.error(f"Error fetching Portal listings: {e}")
        return []

async def fetch_tonnel_listings(page=1, limit=30, debug_dump=False):
    """
    Fetches listings from TONNEL API (async version using httpx).
    POST https://gifts2.tonnel.network/api/pageGifts
    """
    import httpx
    
    # Get user_auth from env
    user_auth = os.getenv("TONNEL_USER_AUTH", "")
    if not user_auth:
        logger.error("TONNEL_USER_AUTH is missing in environment. Skipping TONNEL fetch.")
        return []
    
    url = "https://gifts2.tonnel.network/api/pageGifts"
    
    headers = {
        "Accept": "*/*",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "en-US,en;q=0.9",
        "Content-Type": "application/json",
        "Origin": "https://marketplace.tonnel.network",
        "Referer": "https://marketplace.tonnel.network/",
        "Sec-Ch-Ua": '"Google Chrome";v="132", "Chromium";v="132", "Not(A:Brand";v="99"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
        "X-MEMEFI-AUTH": user_auth
    }
    
    payload = {
        "page": page,
        "limit": limit,
        "sort": {"message_post_time": -1, "gift_id": -1},
        "filter": {"price": {"$exists": True}, "buyer": {"$exists": False}, "asset": "TON"},
        "price_range": None,
        "ref": 0
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            if response.status_code == 401 or response.status_code == 403:
                logger.error(f"TONNEL auth failed: {response.status_code}. Check TONNEL_USER_AUTH.")
                return []
            
            if response.status_code == 429:
                logger.warning("TONNEL rate limited (429). Skipping this cycle.")
                return []
            
            response.raise_for_status()
            data = response.json()
            
            if debug_dump:
                logger.info(f"TONNEL API Response Keys: {list(data.keys())}")
            
            # Extract items (try common response patterns)
            items = data.get("data", data.get("gifts", data if isinstance(data, list) else []))
            
            if debug_dump:
                logger.info(f"TONNEL returned {len(items)} items")
                if items:
                    logger.info(f"Sample item keys: {list(items[0].keys())}")
            
            listings = []
            
            for item in items:
                try:
                    gift_id = item.get("gift_id")
                    gift_num = item.get("gift_num")
                    
                    if not gift_id or gift_num is None:
                        continue
                    
                    # Generate stable UID
                    uid = f"{gift_id}:{gift_num}"
                    
                    # Extract fields
                    name = item.get("name", "Unknown")
                    raw_model = item.get("model", "")
                    raw_backdrop = item.get("backdrop", "")
                    raw_symbol = item.get("symbol", "")
                    price = item.get("price", 0.0)
                    created_at = item.get("export_at", "")
                    
                    # Strip rarity percentages from model/backdrop/symbol
                    model = strip_rarity_parens(raw_model)
                    backdrop = strip_rarity_parens(raw_backdrop)
                    symbol = strip_rarity_parens(raw_symbol)
                    
                    # Price
                    price_ton = float(price) if price else 0.0
                    
                    # Deep link
                    listing_url = f"https://t.me/tonnel_network_bot/gift?startapp={gift_id}"
                    
                    # Standardize
                    normalized = normalize_listing(
                        listing_uid=uid,
                        source="TONNEL",
                        gift_name=name,
                        model=model,
                        backdrop=backdrop,
                        price_ton=price_ton,
                        listing_url=listing_url,
                        raw_data=item if (debug_dump or os.getenv("DEBUG_MATCH") == "1") else None
                    )
                    
                    # Add symbol and created_at
                    normalized["symbol"] = symbol
                    normalized["created_at"] = created_at
                    
                    listings.append(normalized)
                
                except Exception as e:
                    if debug_dump:
                        logger.error(f"Error parsing TONNEL item: {e}")
                    continue
            
            # DEBUG logging
            if os.getenv("DEBUG_TONNEL") == "1" and listings:
                logger.info(f"[DEBUG_TONNEL] TONNEL: Sample standardized listing:")
                sample = listings[0]
                logger.info(f"  listing_uid: {sample['listing_uid']}")
                logger.info(f"  gift_name: '{sample['gift_name']}'")
                logger.info(f"  model: '{sample['model']}' (stripped rarity)")
                logger.info(f"  backdrop: '{sample['backdrop']}' (stripped rarity)")
                logger.info(f"  symbol: '{sample.get('symbol', '')}' (stripped rarity)")
                logger.info(f"  price_ton: {sample['price_ton']}")
                logger.info(f"  listing_url: {sample['listing_url']}")
                logger.info(f"  source: {sample['source']}")
            
            return listings
    
    except httpx.HTTPStatusError as e:
        logger.error(f"TONNEL API HTTP error: {e.response.status_code}")
        return []
    except Exception as e:
        logger.error(f"Error fetching TONNEL listings: {e}")
        return []
