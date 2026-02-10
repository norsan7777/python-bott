import api_clients
import config
import logging
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("debug_api")

def test_api_clients():
    print("\n--- Testing API Clients (Real Functions) ---")
    
    # Portal
    print("\n[PORTAL] Fetching...")
    portal_listings = api_clients.fetch_portal_listings(debug_dump=True)
    print(f"[PORTAL] Found {len(portal_listings)} listings.")
    if portal_listings:
        print(f"[PORTAL] Sample: {portal_listings[0]}")
    else:
        print("[PORTAL] No listings found (or auth failed).")

    # MRKT
    print("\n[MRKT] Fetching...")
    mrkt_listings = api_clients.fetch_mrkt_listings(debug_dump=True)
    print(f"[MRKT] Found {len(mrkt_listings)} listings.")
    if mrkt_listings:
        print(f"[MRKT] Sample: {mrkt_listings[0]}")
    else:
        print("[MRKT] No listings found (or auth failed). check logs.")

if __name__ == "__main__":
    test_api_clients()
