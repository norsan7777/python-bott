import requests
import config
import logging
import json

logging.basicConfig(level=logging.INFO)

def main():
    if not config.MRKT_AUTH_TOKEN: return
    
    url = "https://api.tgmrkt.io/api/v1/gifts/collections"
    token = config.MRKT_AUTH_TOKEN.strip()
    if not token.lower().startswith("bearer") and not token.lower().startswith("tma"):
        token = f"Bearer {token}"
        
    headers = {
        "Authorization": token, 
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            with open("debug_mrkt_collections.json", "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            print("Saved collections to debug_mrkt_collections.json")
            
            # Print first 5 for quick check
            for item in data[:5]:
                print(f"Name (ID): {item.get('name')}, Title: {item.get('title')}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    main()
