import sys
sys.path.insert(0, r'c:\Users\mehya\test anty')

import storage
import asyncio

async def check_rules():
    rules = await storage.get_rules()
    print(f"\n=== Total Rules: {len(rules)} ===\n")
    
    for i, rule in enumerate(rules):
        print(f"{i+1}. Rule ID: {rule['rule_id']}")
        print(f"   Gift Name: \"{rule['gift_name']}\"")
        print(f"   Model: \"{rule['model']}\"")
        print(f"   Backdrop: \"{rule['backdrop']}\"")
        print(f"   Match Mode: {rule['match_mode']}")
        print(f"   Max Price: {rule['max_price_ton']} TON")
        print()

asyncio.run(check_rules())
