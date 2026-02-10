import asyncio
import logging
import random
import traceback
from time import time

import config
import tele_webview
import fetchers
import parser_portal
import parser_mrkt
import storage
import notifier

import api_clients
import re
import os

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("monitor")

def normalize(text):
    if not text:
        return ""
    return str(text).lower().strip().replace("  ", " ")

def normalize_strong(text):
    """
    Strong normalization for fuzzy matching rules.
    1. Lowercase & strip
    2. Remove 'by @username'
    3. Remove rarity tokens (e.g. '2.5%')
    4. Remove punctuation
    5. Collapse whitespace
    """
    if not text:
        return ""
    
    encoded = str(text).encode('utf-8', 'ignore').decode('utf-8')
    text = encoded.lower().strip()
    
    # Remove "by @username"
    text = re.sub(r'\s+by\s+@\w+', '', text)
    
    # Remove trailing percentages like " 2.5%" or "2.5%" if at end or word boundary
    text = re.sub(r'\s+\d+(\.\d+)?%$', '', text)
    
    # Remove all punctuation/non-alphanumeric except space
    text = re.sub(r'[^\w\s]', '', text) 
    
    # Collapse spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def normalize_model(text):
    """
    Specialized normalization for model strings (Portal and rules).
    Removes rarity patterns that may differ between Portal API and t.me/nft links.
    
    Steps:
    1. Lowercase & strip
    2. Remove percentage patterns: "2.5%", "1%", etc. (anywhere in string)
    3. Remove parentheses and brackets content
    4. Remove extra punctuation
    5. Collapse whitespace
    """
    if not text:
        return ""
    
    # Encode to handle any unicode issues
    text = str(text).encode('utf-8', 'ignore').decode('utf-8')
    text = text.lower().strip()
    
    # Remove percentage patterns (e.g., "2.5%", "1%") anywhere in the string
    # Matches: optional space + digits + optional decimal + percent
    text = re.sub(r'\s*\d+(\.\d+)?\s*%', '', text)
    
    # Remove content in parentheses or brackets (e.g., "(Rare)", "[2.5]")
    text = re.sub(r'\([^)]*\)', '', text)
    text = re.sub(r'\[[^\]]*\]', '', text)
    
    # Remove extra punctuation (keep only alphanumeric and spaces)
    text = re.sub(r'[^\w\s]', '', text)
    
    # Collapse multiple spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def matches_rule(listing, rule):
    # Rule Fields: gift_name, model, backdrop, match_mode, max_price_ton
    
    # Check Price first (fastest fail)
    listing_price = listing.get('price_ton')
    
    # If price is None, we assume it's NOT a match (safety) or we could alert if we are unsure.
    # Assuming valid price is required for match.
    if listing_price is None:
        return False
        
    if listing_price > rule['max_price_ton']:
        # logger.info(f"DEBUG: Price mismatch. Listing: {listing_price}, Rule Max: {rule['max_price_ton']}")
        return False
        
    mode = rule['match_mode']
    
    # Name matching
    l_name = normalize(listing.get('gift_name'))
    r_name = normalize(rule['gift_name'])
    
    # Substring match or exact? User said: "match by normalized gift_name"
    if r_name not in l_name: # Flexible containment
        # logger.info(f"DEBUG: Name mismatch. Rules '{r_name}' not in Listing '{l_name}'")
        return False
        
    if mode == 'A': # Name Only
        return True
    
    # Mode D: Gift + Backdrop (no model)
    if mode == 'D':
        l_backdrop = normalize(listing.get('backdrop'))
        r_backdrop = normalize(rule['backdrop'])
        
        # Backdrop should match
        if r_backdrop and r_backdrop != l_backdrop:
            # DEBUG LOGGING
            if os.getenv("DEBUG_MATCH") == "1":
                logger.info(f"[DEBUG_MATCH] Mode D Fail ({listing.get('source')}): Rule backdrop='{r_backdrop}' vs List backdrop='{l_backdrop}'")
            return False
        
        # Mode D match successful
        return True
        
    # Model matching
    if mode in ['B', 'C']:
        l_model_raw = listing.get('model')
        r_model_raw = rule['model']
        
        is_mrkt = listing.get('source') == 'MRKT'
        is_portal = listing.get('source') == 'PORTAL'
        
        match = False
        
        # MRKT Specific Logic for Mode B (unchanged)
        if is_mrkt:
            l_model_strong = normalize_strong(l_model_raw)
            r_model_strong = normalize_strong(r_model_raw)
            
            # Substring or Exact
            if r_model_strong == l_model_strong:
                match = True
            elif r_model_strong and (r_model_strong in l_model_strong or l_model_strong in r_model_strong):
                match = True
                
            # Update local vars for debug logging
            l_model_debug = l_model_strong
            r_model_debug = r_model_strong
        
        # Portal Specific Logic for Mode B (NEW)
        elif is_portal:
            # Use model-specific normalization that removes rarity patterns
            l_model_normalized = normalize_model(l_model_raw)
            r_model_normalized = normalize_model(r_model_raw)
            
            # Match if exact OR substring (after normalization)
            if r_model_normalized == l_model_normalized:
                match = True
            elif r_model_normalized and l_model_normalized and \
                 (r_model_normalized in l_model_normalized or l_model_normalized in r_model_normalized):
                match = True
            
            # Update local vars for debug logging
            l_model_debug = l_model_normalized
            r_model_debug = r_model_normalized
        
        # Other sources (fallback to basic normalize)
        else:
            l_model = normalize(l_model_raw)
            r_model = normalize(r_model_raw)
            
            if r_model == l_model:
                match = True
            l_model_debug = l_model
            r_model_debug = r_model

        if not match:
            # Enhanced DEBUG LOGGING for Portal Mode B failures
            if os.getenv("DEBUG_MATCH") == "1":
                if is_portal:
                    # Show both raw and normalized for Portal
                    logger.info(f"[DEBUG_MATCH] Portal Mode B Fail:")
                    logger.info(f"  Rule Gift: '{rule['gift_name']}' (normalized: '{normalize(rule['gift_name'])}')")
                    logger.info(f"  List Gift: '{listing.get('gift_name')}' (normalized: '{normalize(listing.get('gift_name'))}')")
                    logger.info(f"  Rule Model: '{r_model_raw}' (normalized: '{r_model_debug}')")
                    logger.info(f"  List Model: '{l_model_raw}' (normalized: '{l_model_debug}')")
                else:
                    # Original format for non-Portal
                    logger.info(f"[DEBUG_MATCH] Mode B Fail ({listing.get('source')}): Rule='{r_model_debug}' vs List='{l_model_debug}' (Raw Rule='{r_model_raw}', Raw List='{l_model_raw}')")
            return False

            
    # Backdrop matching
    if mode == 'C':
        l_backdrop = normalize(listing.get('backdrop'))
        r_backdrop = normalize(rule['backdrop'])
        
        # Backdrop should probably be strict or at least one-way contained
        if r_backdrop and r_backdrop != l_backdrop:
             # DEBUG LOGGING
            if os.getenv("DEBUG_MATCH") == "1":
                logger.info(f"[DEBUG_MATCH] Mode C Fail: Rule='{r_backdrop}' vs List='{l_backdrop}'")
            return False
            
    logger.info(f"MATCH FOUND! {listing['gift_name']} matches rule {rule['rule_id']}")
    return True

async def check_portal(fetch_extra_pages=False):
    logger.info(f"Checking Portal (API) - Extra Pages: {fetch_extra_pages}...")
    
    limit = config.PORTAL_LIMIT
    
    # Always fetch offset=0
    offsets = [0]
    
    # Conditionally fetch additional pages with throttling
    if fetch_extra_pages:
        offsets.extend([limit, limit*2])
    
    all_items = []
    backoff_info = None
    
    for i, off in enumerate(offsets):
        # Add random delay between additional page requests (not for first request)
        if i > 0:
            delay = random.uniform(config.PORTAL_PAGE_DELAY_MIN, config.PORTAL_PAGE_DELAY_MAX)
            logger.info(f"Throttling: sleeping {delay:.2f}s before fetching offset={off}")
            await asyncio.sleep(delay)
        
        result = await asyncio.to_thread(api_clients.fetch_portal_listings, limit=limit, offset=off, debug_dump=False)
        
        # Check if result is a 429 error dict
        if isinstance(result, dict) and result.get("error") == "429":
            logger.warning(f"Portal 429 detected at offset={off}. Stopping page fetches.")
            backoff_info = result
            break  # Stop fetching more pages
        
        if isinstance(result, list):
            all_items.extend(result)
        else:
            logger.error(f"Error fetching portal page offset={off}: {result}")

    # If we got a 429, return the backoff info
    if backoff_info:
        return backoff_info
    
    logger.info(f"Portal Listings Found: {len(all_items)}")
    return all_items

async def check_mrkt():
    logger.info("Checking MRKT (API)...")
    listings = await asyncio.to_thread(api_clients.fetch_mrkt_listings, debug_dump=True)
    logger.info(f"MRKT Listings Found: {len(listings)}")
    return listings

async def check_tonnel():
    """Check TONNEL marketplace if enabled."""
    if not config.TONNEL_ENABLED:
        return []
    
    logger.info("Checking TONNEL (API)...")
    listings = await api_clients.fetch_tonnel_listings(
        page=config.TONNEL_PAGE,
        limit=config.TONNEL_LIMIT,
        debug_dump=True
    )
    logger.info(f"TONNEL Listings Found: {len(listings)}")
    return listings

async def check_cycle(fetch_extra_pages=False):
    # Fetch all listings from all sources
    portals_task = check_portal(fetch_extra_pages=fetch_extra_pages)
    mrkt_task = check_mrkt()
    tonnel_task = check_tonnel()
    
    results = await asyncio.gather(portals_task, mrkt_task, tonnel_task, return_exceptions=True)
    
    # Separate Portal, MRKT, and TONNEL results
    portal_listings = []
    mrkt_listings = []
    tonnel_listings = []
    portal_backoff = None
    
    # Process Portal result
    if isinstance(results[0], dict) and results[0].get("error") == "429":
        portal_backoff = results[0]
    elif isinstance(results[0], list):
        portal_listings = results[0]
    else:
        logger.error(f"Error in Portal check: {results[0]}")
    
    # Process MRKT result
    if isinstance(results[1], list):
        mrkt_listings = results[1]
    else:
        logger.error(f"Error in MRKT check: {results[1]}")
    
    # Process TONNEL result
    if isinstance(results[2], list):
        tonnel_listings = results[2]
    else:
        logger.error(f"Error in TONNEL check: {results[2]}")
    
    # Load rules FIRST (before using them!)
    rules = []
    try:
        rules = await storage.get_rules()
        if rules is None:
            rules = []
            logger.warning("get_rules() returned None, using empty list")
    except Exception as e:
        logger.error(f"Failed to load rules from storage: {e}")
        logger.info("Continuing with empty rules list - no matches will be found this cycle")
    
    # Initialize per-source stats
    stats = {
        "PORTAL": {
            "fetched_count": len(portal_listings),
            "unique_uids": set(),
            "new_after_dedupe_count": 0,
            "matched_rules_count": 0,
            "matched_modeA": 0,
            "matched_modeB": 0,
            "matched_modeC": 0,
            "matched_modeD": 0,
            "rejected_price_count": 0,
            "rejected_match_count": 0  # Name/model/backdrop mismatch
        },
        "MRKT": {
            "fetched_count": len(mrkt_listings),
            "unique_uids": set(),
            "new_after_dedupe_count": 0,
            "matched_rules_count": 0,
            "matched_modeA": 0,
            "matched_modeB": 0,
            "matched_modeC": 0,
            "matched_modeD": 0,
            "rejected_price_count": 0,
            "rejected_match_count": 0
        },
        "TONNEL": {
            "fetched_count": len(tonnel_listings),
            "unique_uids": set(),
            "new_after_dedupe_count": 0,
            "matched_rules_count": 0,
            "matched_modeA": 0,
            "matched_modeB": 0,
            "matched_modeC": 0,
            "matched_modeD": 0,
            "rejected_price_count": 0,
            "rejected_match_count": 0
        }
    }
    
    # Count rules by mode for DEBUG
    rule_mode_count = {'A': 0, 'B': 0, 'C': 0, 'D': 0}
    for rule in rules:
        mode = rule.get('match_mode', 'A')
        rule_mode_count[mode] = rule_mode_count.get(mode, 0) + 1
    
    # DEBUG: Log rule distribution
    if config.DEBUG_PORTAL or os.getenv("DEBUG_MATCH") == "1":
        logger.info(f"[DEBUG] Rules: Total={len(rules)}, ModeA={rule_mode_count.get('A', 0)}, ModeB={rule_mode_count.get('B', 0)}, ModeC={rule_mode_count.get('C', 0)}, ModeD={rule_mode_count.get('D', 0)}")
    
    # DEBUG: Log first 5 Portal items if DEBUG_PORTAL is enabled
    if config.DEBUG_PORTAL and portal_listings:
        logger.info(f"[DEBUG_PORTAL] First {min(5, len(portal_listings))} Portal items:")
        for i, listing in enumerate(portal_listings[:5]):
            logger.info(f"  [{i+1}] UID: {listing.get('listing_uid')}, Name: '{listing.get('gift_name')}', Model: '{listing.get('model')}', Backdrop: '{listing.get('backdrop')}', Price: {listing.get('price_ton')} TON")
    
    # Collect unique UIDs for validation
    for listing in portal_listings:
        stats["PORTAL"]["unique_uids"].add(listing['listing_uid'])
    for listing in mrkt_listings:
        stats["MRKT"]["unique_uids"].add(listing['listing_uid'])
    
    # Validate Portal listing_uid uniqueness
    if stats["PORTAL"]["fetched_count"] > 0:
        unique_count = len(stats["PORTAL"]["unique_uids"])
        if unique_count < stats["PORTAL"]["fetched_count"]:
            logger.error(f"[DEDUPE_ERROR] Portal listing_uid is NOT unique! Fetched {stats['PORTAL']['fetched_count']} but only {unique_count} unique UIDs.")
            if portal_listings:
                sample = portal_listings[0]
                logger.error(f"  Sample UID: {sample.get('listing_uid')}")
                logger.error(f"  Sample raw keys: {list(sample.get('raw', {}).keys()) if sample.get('raw') else 'N/A'}")
    
    # Combine all listings
    all_listings = portal_listings + mrkt_listings + tonnel_listings
    
    if not all_listings:
        # Log stats even if empty
        logger.info(f"[STATS] Portal: fetched={stats['PORTAL']['fetched_count']}, unique_uids={len(stats['PORTAL']['unique_uids'])}")
        logger.info(f"[STATS] MRKT: fetched={stats['MRKT']['fetched_count']}, unique_uids={len(stats['MRKT']['unique_uids'])}")
        logger.info(f"[STATS] TONNEL: fetched={stats['TONNEL']['fetched_count']}, unique_uids={len(stats['TONNEL']['unique_uids'])}")
        return (0, portal_backoff)
    
    logger.info(f"Found {len(all_listings)} total listings (Portal: {len(portal_listings)}, MRKT: {len(mrkt_listings)}, TONNEL: {len(tonnel_listings)}).")
    
    new_matches = []
    
    for listing in all_listings:
        uid = listing['listing_uid']
        source = listing['source']
        
        # Check if seen (dedupe)
        if await storage.is_listing_seen(uid):
            # DEBUG: Log Portal dedupe skips
            if config.DEBUG_PORTAL and source == "PORTAL":
                logger.info(f"[DEBUG_PORTAL] SKIPPED (dedupe): UID={uid}, Name='{listing.get('gift_name')}'")
            continue
        
        # Passed dedupe
        stats[source]["new_after_dedupe_count"] += 1
        
        # Check against rules
        matched_rules = []
        rejected_by_price = False
        rejected_by_match = False
        
        for rule in rules:
            # Check price first
            if listing.get('price_ton') is None or listing['price_ton'] > rule['max_price_ton']:
                rejected_by_price = True
                continue
            
            # Check matching logic
            if matches_rule(listing, rule):
                matched_rules.append(rule)
            else:
                rejected_by_match = True
        
        # Update stats
        if rejected_by_price and not matched_rules:
            stats[source]["rejected_price_count"] += 1
            if config.DEBUG_PORTAL and source == "PORTAL":
                logger.info(f"[DEBUG_PORTAL] SKIPPED (price): UID={uid}, Price={listing.get('price_ton')}, Name='{listing.get('gift_name')}'")
        
        if rejected_by_match and not matched_rules:
            stats[source]["rejected_match_count"] += 1
            if config.DEBUG_PORTAL and source == "PORTAL":
                logger.info(f"[DEBUG_PORTAL] SKIPPED (match): UID={uid}, Name='{listing.get('gift_name')}', Model='{listing.get('model')}', Backdrop='{listing.get('backdrop')}'")
        
        if matched_rules:
            # It's a match!
            stats[source]["matched_rules_count"] += 1
            
            # Track by mode
            for rule in matched_rules:
                mode = rule.get('match_mode', 'A')
                if mode == 'A':
                    stats[source]["matched_modeA"] += 1
                elif mode == 'B':
                    stats[source]["matched_modeB"] += 1
                elif mode == 'C':
                    stats[source]["matched_modeC"] += 1
                elif mode == 'D':
                    stats[source]["matched_modeD"] += 1
            
            await storage.mark_listing_seen(uid, source)
            
            for rule in matched_rules:
                # Send alert
                await notifier.send_alert(listing, rule['rule_id'], rule['user_chat_id'])
                new_matches.append(listing)
    
    # Log per-source statistics
    logger.info(f"[STATS] Portal: fetched={stats['PORTAL']['fetched_count']}, unique={len(stats['PORTAL']['unique_uids'])}, new_after_dedupe={stats['PORTAL']['new_after_dedupe_count']}, matched={stats['PORTAL']['matched_rules_count']} (A={stats['PORTAL']['matched_modeA']}, B={stats['PORTAL']['matched_modeB']}, C={stats['PORTAL']['matched_modeC']}, D={stats['PORTAL']['matched_modeD']}), rejected_price={stats['PORTAL']['rejected_price_count']}, rejected_match={stats['PORTAL']['rejected_match_count']}")
    logger.info(f"[STATS] MRKT: fetched={stats['MRKT']['fetched_count']}, unique={len(stats['MRKT']['unique_uids'])}, new_after_dedupe={stats['MRKT']['new_after_dedupe_count']}, matched={stats['MRKT']['matched_rules_count']} (A={stats['MRKT']['matched_modeA']}, B={stats['MRKT']['matched_modeB']}, C={stats['MRKT']['matched_modeC']}, D={stats['MRKT']['matched_modeD']}), rejected_price={stats['MRKT']['rejected_price_count']}, rejected_match={stats['MRKT']['rejected_match_count']}")
    logger.info(f"[STATS] TONNEL: fetched={stats['TONNEL']['fetched_count']}, unique={len(stats['TONNEL']['unique_uids'])}, new_after_dedupe={stats['TONNEL']['new_after_dedupe_count']}, matched={stats['TONNEL']['matched_rules_count']} (A={stats['TONNEL']['matched_modeA']}, B={stats['TONNEL']['matched_modeB']}, C={stats['TONNEL']['matched_modeC']}, D={stats['TONNEL']['matched_modeD']}), rejected_price={stats['TONNEL']['rejected_price_count']}, rejected_match={stats['TONNEL']['rejected_match_count']}")
    
    if len(new_matches) > 10:
        logger.info(f"Summary: {len(new_matches)} new matches sent!")
    
    return (len(new_matches), portal_backoff)


async def monitor_loop():
    logger.info(f"Monitor started (POLL: ~{config.POLL_SECONDS}s, MRKT_COUNT={config.MRKT_COUNT}, PORTAL_LIMIT={config.PORTAL_LIMIT}).")
    logger.info(f"Portal Throttling: Fetch extra pages every {config.PORTAL_EXTRA_PAGES_EVERY_N} cycles, delay {config.PORTAL_PAGE_DELAY_MIN}-{config.PORTAL_PAGE_DELAY_MAX}s")
    
    # Run migration on startup to fix any corrupted rules
    logger.info("Checking for corrupted rules...")
    try:
        await storage.migrate_corrupted_rules()
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        logger.info("Continuing with monitor - manual migration may be needed")
    
    fast_recheck = False
    cycle_count = 0
    portal_backoff_until = 0  # Timestamp when backoff expires
    
    while True:
        start_time = time()
        cycle_count += 1
        
        if fast_recheck:
             logger.info("!! FAST RECHECK TRIGGERED - Skipping Sleep !!")

        # Check if Portal backoff has expired
        current_time = time()
        if portal_backoff_until > 0 and current_time >= portal_backoff_until:
            logger.info(f"Portal backoff expired. Resuming normal operation.")
            portal_backoff_until = 0
        
        # Determine if we should fetch extra pages
        # Fetch extra pages every N cycles, but NOT during backoff
        fetch_extra_pages = False
        if portal_backoff_until == 0:  # Not in backoff
            fetch_extra_pages = (cycle_count % config.PORTAL_EXTRA_PAGES_EVERY_N == 0)
        
        try:
            result = await check_cycle(fetch_extra_pages=fetch_extra_pages)
            
            # Unpack result
            if isinstance(result, tuple):
                match_count, portal_backoff_info = result
            else:
                # Backward compatibility if check_cycle returns just int
                match_count = result if result is not None else 0
                portal_backoff_info = None
            
            # Handle Portal backoff
            if portal_backoff_info:
                backoff_seconds = portal_backoff_info.get("backoff_seconds", config.PORTAL_429_BACKOFF_DEFAULT)
                portal_backoff_until = time() + backoff_seconds
                logger.warning(f"Portal entering backoff mode for {backoff_seconds}s until {portal_backoff_until:.0f}")
            
            # If function returns None, treat as 0
            if match_count is None: 
                match_count = 0
        except Exception as e:
            logger.error(f"Error in monitor cycle: {traceback.format_exc()}")
            match_count = 0
            
        # Fast Recheck Strategy
        # If new matches found AND we haven't just done a fast recheck
        if match_count > 0 and not fast_recheck:
            fast_recheck = True
            continue 
            
        fast_recheck = False
            
        # Wait logic
        elapsed = time() - start_time
        base_wait = max(0.1, config.POLL_SECONDS - elapsed)  # Reduced minimum to 0.1s
        
        # Jitter +/- 5% (reduced from 10% for more consistent timing)
        sleep_time = base_wait * random.uniform(0.95, 1.05)
        
        logger.info(f"Sleeping for {sleep_time:.2f}s (Cycle #{cycle_count}, Backoff: {'YES' if portal_backoff_until > 0 else 'NO'})")
        await asyncio.sleep(sleep_time)

if __name__ == "__main__":
    asyncio.run(monitor_loop())
