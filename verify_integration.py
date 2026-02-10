
import asyncio
import logging
import sys
from unittest.mock import MagicMock

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("verify_integration")

# Mock modules BEFORE importing monitor
sys.modules["tele_webview"] = MagicMock()
sys.modules["storage"] = MagicMock()
sys.modules["notifier"] = MagicMock()

import monitor
import api_clients

async def test_integration():
    print("--- STARTING INTEGRATION TEST ---")
    
    # 1. Setup Mocks
    
    # Mock Storage: Return 1 rule that matches everything
    # We must create the future INSIDE the loop or use a side_effect that returns a future
    
    async def mock_get_rules():
        return [
            {
                "rule_id": 999,
                "user_chat_id": 12345,
                "gift_name": "Mad Pumpkin", 
                "model": "",
                "backdrop": "",
                "match_mode": "A", 
                "max_price_ton": 100000.0
            },
            {
                 "rule_id": 888,
                 "user_chat_id": 12345,
                 "gift_name": "Desk Calendar", 
                 "model": "",
                 "backdrop": "",
                 "match_mode": "A", 
                 "max_price_ton": 100000.0
            }
        ]
    monitor.storage.get_rules = MagicMock(side_effect=mock_get_rules)
    
    # Mock Storage: Always unseen
    async def mock_is_seen(uid):
        return False
    monitor.storage.is_listing_seen = MagicMock(side_effect=mock_is_seen)
    
    # Mock Storage: Mark seen
    async def mock_mark_seen(uid, src):
        pass
    monitor.storage.mark_listing_seen = MagicMock(side_effect=mock_mark_seen)
    
    # Mock Notifier
    async def mock_send_alert(listing, rule_id, chat_id):
        print(f"\n[MOCK ALERT] Sent for {listing['gift_name']} ({listing['price_ton']} TON) from {listing['source']}")
    monitor.notifier.send_alert = MagicMock(side_effect=mock_send_alert)
    
    # 2. Run Check Cycle
    await monitor.check_cycle()
    
    # 3. Verify
    print("\n--- RESULTS ---")
    print(f"Notifier called {monitor.notifier.send_alert.call_count} times.")
    
    if monitor.notifier.send_alert.call_count > 0:
        print("SUCCESS: Integration Verified! API fetched data, matched rules, and triggered alerts.")
    else:
        print("WARNING: No alerts triggered. Check logs above.")

if __name__ == "__main__":
    asyncio.run(test_integration())
