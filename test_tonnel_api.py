import asyncio
import sys
sys.path.insert(0, r'c:\Users\mehya\test anty')

import os
os.environ['DEBUG_TONNEL'] = '1'
os.environ['TONNEL_ENABLED'] = '1'

import api_clients

async def test_tonnel():
    print("Testing TONNEL API fetch with rarity stripping...\n")
    
    listings = await api_clients.fetch_tonnel_listings(page=1, limit=5, debug_dump=True)
    
    print(f"\n{'='*60}")
    print(f"TONNEL INTEGRATION TEST")
    print(f"{'='*60}")
    print(f"Total listings: {len(listings)}")
    
    if listings:
        print(f"\nFirst listing details:")
        first = listings[0]
        print(f"  listing_uid: {first['listing_uid']}")
        print(f"  source: {first['source']}")
        print(f"  gift_name: {first['gift_name']}")
        print(f"  model: {first['model']} (rarity stripped)")
        print(f"  backdrop: {first['backdrop']} (rarity stripped)")
        print(f"  symbol: {first.get('symbol', 'N/A')} (rarity stripped)")
        print(f"  price_ton: {first['price_ton']}")
        print(f"  listing_url: {first['listing_url']}")
        
        # Check if rarity was stripped
        has_percent = "%" in first['model'] or "%" in first['backdrop']
        print(f"\n✅ Verification:")
        print(f"  - listing_uid format (id:num): {'✅' if ':' in first['listing_uid'] else '❌'}")
        print(f"  - source is TONNEL: {'✅' if first['source'] == 'TONNEL' else '❌'}")
        print(f"  - Rarity stripped (no %): {'✅' if not has_percent else '❌'}")
        print(f"  - Deep link correct: {'✅' if 'tonnel_network_bot' in first['listing_url'] else '❌'}")
    else:
        print("❌ No listings returned! Check TONNEL_USER_AUTH.")

if __name__ == "__main__":
    asyncio.run(test_tonnel())
