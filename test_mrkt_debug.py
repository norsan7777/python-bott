import sys
sys.path.insert(0, r'c:\Users\mehya\test anty')

import api_clients
import json

print("Fetching MRKT listings...")
listings = api_clients.fetch_mrkt_listings(debug_dump=True)

print(f"\nTotal listings: {len(listings)}")

if listings:
    print("\n=== First 3 MRKT Items ===")
    for i, listing in enumerate(listings[:3]):
        print(f"\n[{i+1}]")
        print(f"  listing_uid: {listing.get('listing_uid')}")
        print(f"  source: {listing.get('source')}")
        print(f"  gift_name: '{listing.get('gift_name')}'")
        print(f"  model: '{listing.get('model')}'")
        print(f"  backdrop: '{listing.get('backdrop')}'")
        print(f"  price_ton: {listing.get('price_ton')}")
        
        if listing.get('raw'):
            raw = listing['raw']
            print(f"\n  Raw fields:")
            print(f"    title: '{raw.get('title')}'")
            print(f"    collectionName: '{raw.get('collectionName')}'")
            print(f"    name: '{raw.get('name')}'")
            print(f"    modelName: '{raw.get('modelName')}'")
            print(f"    backdropName: '{raw.get('backdropName')}'")
            print(f"    price: {raw.get('price')}")
else:
    print("No listings returned!")
