import sys
sys.path.insert(0, r'c:\Users\mehya\test anty')

import api_clients
import storage
import asyncio
import os
from monitor import matches_rule, normalize, normalize_strong

# Enable debug
os.environ['DEBUG_MATCH'] = '1'

async def test_matching():
    print("="*60)
    print("COMPREHENSIVE MATCHING TEST")
    print("="*60)
    
    # Fetch MRKT listings
    print("\n1. Fetching MRKT listings...")
    listings = api_clients.fetch_mrkt_listings(debug_dump=True)
    print(f"   Found: {len(listings)} listings")
    
    if listings:
        print("\n2. Sample MRKT items:")
        for i, listing in enumerate(listings[:3]):
            print(f"   [{i+1}] {listing['gift_name']} | Model: {listing['model']} | Backdrop: {listing['backdrop']} | Price: {listing['price_ton']} TON")
    
    # Fetch rules
    print("\n3. Fetching rules...")
    rules = await storage.get_rules()
    print(f"   Found: {len(rules)} rules")
    
    mode_count = {'A': 0, 'B': 0, 'C': 0}
    for rule in rules:
        mode = rule.get('match_mode', 'A')
        mode_count[mode] = mode_count.get(mode, 0) + 1
        print(f"   Rule{rule['rule_id']}: Mode {mode} | '{rule['gift_name']}' | Model: '{rule['model']}' | Max: {rule['max_price_ton']} TON")
    
    print(f"\n4. Mode distribution:")
    print(f"   Mode A: {mode_count.get('A', 0)}")
    print(f"   Mode B: {mode_count.get('B', 0)}")
    print(f"   Mode C: {mode_count.get('C', 0)}")
    
    # Test matching
    print("\n5. Testing matches...")
    matches_found = []
    
    for listing in listings:
        for rule in rules:
            if matches_rule(listing, rule):
                matches_found.append((listing, rule))
                print(f"\n   MATCH FOUND!")
                print(f"      Listing: {listing['gift_name']} ({listing['source']})")
                print(f"      Rule {rule['rule_id']}: {rule['gift_name']} (Mode {rule['match_mode']})")
    
    print(f"\n6. Summary:")
    print(f"   Total listings: {len(listings)}")
    print(f"   Total rules: {len(rules)}")
    print(f"   Matches found: {len(matches_found)}")
    
    if len(matches_found) == 0:
        print("\n   NO MATCHES - Debugging first mismatch...")
        if listings and rules:
            listing = listings[0]
            rule = rules[0]
            print(f"\n   Testing: '{listing['gift_name']}' vs Rule '{rule['gift_name']}'")
            print(f"   Listing gift_name: '{listing['gift_name']}' (normalized: '{normalize(listing['gift_name'])}')")
            print(f"   Rule gift_name: '{rule['gift_name']}' (normalized: '{normalize(rule['gift_name'])}')")
            print(f"   Rule mode: {rule['match_mode']}")
            print(f"   Listing price: {listing.get('price_ton')} | Rule max: {rule['max_price_ton']}")
            
            # Try matching
            result = matches_rule(listing, rule)
            print(f"   Match result: {result}")

asyncio.run(test_matching())
