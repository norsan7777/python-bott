
import logging
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Setup basic logging
logging.basicConfig(level=logging.INFO)

# Load env reliably as requested
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)

import config
import api_clients
import json

def main():
    print(f"Testing MRKT API Fix...")
    print(f"Token present: {bool(config.MRKT_AUTH_TOKEN)}")
    
    # Enable debug dump to see raw response
    listings = api_clients.fetch_mrkt_listings(debug_dump=True)
    
    print(f"\nFound {len(listings)} listings.")
    
    if listings:
        print("\n--- First 3 Listings ---")
        for item in listings[:3]:
            print(json.dumps(item, indent=2))
    else:
        print("\nNo listings found. Check logs above.")

if __name__ == "__main__":
    main()
