import re
from bs4 import BeautifulSoup
import datetime
from config import PORTAL_SELECTORS

def parse_price(text):
    """
    Extracts numeric price from strings like '6 TON', 'Floor Price 3.7 TON'.
    Returns float or None.
    """
    if not text:
        return None
    # Look for number followed by optional TON, or just number
    # Regex for float
    match = re.search(r"(\d+(\.\d+)?)", text)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None
    return None

def extract_listings_portal(html_content):
    """
    Heuristic parser for Portal Mini App.
    Returns list of dicts.
    """
    soup = BeautifulSoup(html_content, 'lxml')
    listings = []
    
    # Heuristic: Find card-like elements. 
    # Usually divs with some class structure.
    # We will try to find containers that look like product cards.
    # Strategy: Find elements containing "TON" (price) and iterate up to find a common container.
    
    # Fallback/broad approach: iterate all divs, score them based on content (name, price presence)
    
    # Or find by common repeated class if we had a sample. Since we don't, we guess.
    # Often cards are list items or divs.
    
    potential_cards = soup.find_all('div') # This is inefficient, but necessary without selectors
    
    # Filter for those that might be cards:
    # Must have some text content
    
    # Let's try to find "price" elements first
    price_elements = soup.find_all(string=re.compile(r"TON", re.IGNORECASE))
    
    processed_parents = set()
    
    for price_text in price_elements:
        # Go up 2-3 levels to find the card container
        card = price_text.parent
        for _ in range(4): # Traverse up max 4 levels
            if not card: break
            if card in processed_parents: break # Already processed this card
            card = card.parent
        
        if not card or card in processed_parents:
            continue
            
        # Safety check: Ensure card is a Tag, not NavigableString
        if not hasattr(card, 'get_text'):
            continue
            
        # Analyze 'card'
        text_content = card.get_text(" ", strip=True)
        # Check if it looks like a card (has Name, Price)
        
        # Extract fields
        # Name: usually the most prominent text or at the top. 
        # Heuristic: First significant text block that isn't a tag like "New" or "Sale"
        
        # We need to find specific child nodes if possible.
        # But `text_content` based extraction might be safer for now.
        
        # Example text: "Snoop Dogg Model: Barks Lightyear 2.5% Backdrop: Pine Green 1% 6 TON"
        
        # normalize
        clean_text = text_content
        
        # Listing UID: Try to find an <a> tag inside
        link_tag = card.find('a', href=True)
        listing_url = link_tag['href'] if link_tag else None
        
        # Generate ID from URL or hash of content if URL missing (fallback)
        if listing_url:
            listing_uid = listing_url
        else:
            listing_uid = f"portal_{hash(clean_text)}"
            
        price_ton = parse_price(price_text) # Use the specific node we found first
        
        # If price is valid, we proceed
        if price_ton:
            # Try to extract Name, Model, Backdrop
            # This is hard without structure. 
            # We assume Name is at start.
            # We assume Model/Backdrop are labeled or follow specific patterns.
            
            # Simple heuristic: Split by "Model:" and "Backdrop:"
            # This relies on the page actually saying "Model:" etc.
            
            # If rules are simple (Name Only), we just need a name.
            # Let's assume the first few words are the name.
            # IMPROVEMENT: The user input example has "Model" and "Backdrop". 
            
            gift_name = "Unknown"
            model = None
            backdrop = None
            
            # Very loose parsing based on labels if they exist
            # If not, we might capture too much text.
            
            lines = [l.strip() for l in card.strings if l.strip()]
            
            # Heuristic: Name is often the first line, or first line that isn't "Price"
            if lines:
                gift_name = lines[0] # Best guess
                # Remove serial number (e.g., #12345) from the name
                gift_name = re.sub(r'\s+#\d+$', '', gift_name).strip()
            
            # Try to find Model/Backdrop in lines
            for line in lines:
                if "Model" in line:
                    model = line.replace("Model", "").replace(":", "").strip()
                if "Backdrop" in line:
                    backdrop = line.replace("Backdrop", "").replace(":", "").strip()
            
            processed_parents.add(card)
            
            item = {
                "listing_uid": listing_uid,
                "gift_name": gift_name,
                "model": model,
                "backdrop": backdrop,
                "price_ton": price_ton,
                "listing_url": listing_url,
                "source": "PORTAL",
                "timestamp_seen": datetime.datetime.now().isoformat()
            }
            listings.append(item)
            
    print(f"[Portal] Extracted {len(listings)} items (heuristic). First: {listings[0] if listings else 'None'}")
    return listings
