import re
from bs4 import BeautifulSoup
import datetime
from config import MRKT_SELECTORS

def parse_price(text):
    if not text:
        return None
    match = re.search(r"(\d+(\.\d+)?)", text)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None
    return None

def extract_listings_mrkt(html_content):
    """
    Heuristic parser for MRKT Mini App.
    Returns list of dicts.
    """
    soup = BeautifulSoup(html_content, 'lxml')
    listings = []
    
    # MRKT shows numeric price near buy/offer area.
    # Similar strategy: Scan for price-like patterns (number + TON icon/text)
    
    price_elements = soup.find_all(string=re.compile(r"TON|\$", re.IGNORECASE)) # Maybe $ too? assuming TON based on prompt
    # Also just numbers that look like prices if TON is an image alt
    
    # If no text "TON", we might need to rely on structure.
    # Let's try finding generic card containers.
    
    potential_cards = soup.find_all('div') # Wide net
    processed_parents = set()
    
    for card in potential_cards:
        if card in processed_parents:
            continue
            
        # Check if this div has hallmarks of a card
        # Heuristic 1: Has a link?
        link = card.find('a', href=True)
        if not link:
            continue
            
        # Heuristic 2: Has a number (Price)
        text = card.get_text(" ", strip=True)
        price_val = parse_price(text)
        
        if not price_val:
            continue
            
        # It has potential. 
        # Don't capture valid cards' parents repeatedly.
        # We need to pick the "tightest" container that has both Link and Price.
        
        # Let's assume the link href contains something ID-like
        # e.g. /asset/ or /gift/
        
        listing_url = link['href']
        listing_uid = listing_url
        
        # Name Parsing
        # Usually distinct text block.
        # User said: "Identify buy/price button text and parse numbers"
        
        lines = [l.strip() for l in card.strings if l.strip()]
        if not lines:
            continue
            
        gift_name = lines[0] # Guess
        # Remove serial number (e.g., #12345) from the name
        gift_name = re.sub(r'\s+#\d+$', '', gift_name).strip()
        model = None
        backdrop = None
        
        for line in lines:
            if "Model" in line:
                model = line.replace("Model", "").replace(":", "").strip()
            if "Backdrop" in line:
                backdrop = line.replace("Backdrop", "").replace(":", "").strip()
                
        # Dedupe overlap
        # Check if we already processed a child of this card (which would be a tighter match)?
        # Actually logic above (price_elements) was inside-out. This loop is outside-in.
        # Outside-in is risky because we might match the whole page as a "card".
        
        # Refined Heuristic:
        # Filter cards that are likely too big (too many chars)
        if len(text) > 1000:
            continue
            
        # Filter cards that are too small (just a price)
        if len(text) < 5:
            continue
            
        processed_parents.add(card)
        
        item = {
            "listing_uid": listing_uid,
            "gift_name": gift_name,
            "model": model,
            "backdrop": backdrop,
            "price_ton": price_val,
            "listing_url": listing_url,
            "source": "MRKT",
            "timestamp_seen": datetime.datetime.now().isoformat()
        }
        listings.append(item)
        
    # If too many overlapping, we might need to filter.
    # For now, return all candidates. monitor.py can filter duplicates if needed.
    
    print(f"[MRKT] Extracted {len(listings)} items (heuristic). First: {listings[0] if listings else 'None'}")
    return listings
