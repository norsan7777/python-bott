import sys
sys.path.insert(0, r'c:\Users\mehya\test anty')

import os
os.environ['DEBUG_MRKT'] = '1'

import api_clients

print("Fetching MRKT with DEBUG_MRKT enabled...\n")
listings = api_clients.fetch_mrkt_listings(debug_dump=True)

print(f"\n{'='*60}")
print(f"VERIFICATION RESULTS")
print(f"{'='*60}")
print(f"Total listings: {len(listings)}")

if listings:
    print(f"\nFirst listing details:")
    first = listings[0]
    print(f"  listing_uid: {first['listing_uid']}")
    print(f"  Has dashes: {'-' in first['listing_uid']}")
    print(f"  gift_name: {first['gift_name']}")
    print(f"  model: {first['model']}")
    print(f"  backdrop: {first['backdrop']}")
    print(f"  price_ton: {first['price_ton']}")
    print(f"  listing_url: {first['listing_url']}")
    print(f"  URL has NO dashes: {'-' not in first['listing_url'].split('startapp=')[-1]}")
    
    print(f"\n✅ Verification:")
    print(f"  - listing_uid with dashes: {'✅' if '-' in first['listing_uid'] else '❌'}")
    print(f"  - listing_url without dashes: {'✅' if '-' not in first['listing_url'].split('startapp=')[-1] else '❌'}")
    print(f"  - gift_name extracted: {'✅' if first['gift_name'] else '❌'}")
    print(f"  - model extracted: {'✅' if first['model'] else '⚠️  (empty is OK)'}")
    print(f"  - backdrop extracted: {'✅' if first['backdrop'] else '⚠️  (empty is OK)'}")
    print(f"  - price_ton extracted: {'✅' if first['price_ton'] > 0 else '❌'}")
else:
    print("❌ No listings returned!")
