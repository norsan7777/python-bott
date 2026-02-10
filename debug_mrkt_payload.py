import requests
import config
import logging
import json

logging.basicConfig(level=logging.INFO)

def try_payload(payload, label):
    print(f"\n--- {label} ---")
    url = "https://api.tgmrkt.io/api/v1/gifts/saling"
    token = config.MRKT_AUTH_TOKEN.strip()
    
    # Auto-add Bearer if needed (since we know that was likely the fix for 401)
    if not token.lower().startswith("bearer") and not token.lower().startswith("tma"):
        token = f"Bearer {token}"
        
    headers = {
        "Authorization": token, 
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://cdn.tgmrkt.io",
        "Referer": "https://cdn.tgmrkt.io/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=5)
        print(f"Payload: {json.dumps(payload)}")
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("SUCCESS!")
            print(f"Response: {resp.text[:200]}")
            return True
        else:
            print(f"Error: {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"Exception: {e}")
        return False

def main():
    if not config.MRKT_AUTH_TOKEN:
        print("No token.")
        return

    # Payload Variations
    payloads = [
        # 1. Standard pagination
        {"page": 1, "limit": 20},
        
        # 2. Offset pagination
        {"offset": 0, "limit": 20},
        
        # 3. Sort variations
        {"sort": "price_asc", "page": 1, "limit": 20},
        {"sort": {"price": "asc"}, "page": 1, "limit": 20},
        {"direction": "asc", "order": "price", "limit": 20},
        {"orderBy": "price", "orderDirection": "asc"},
        
        # 4. Filters
        {"filters": {}, "page": 1},
        
        # 5. Empty
        {},
        
        # 6. Specific to some Telegram apps
        {"limit": 20, "offset": 0, "sort": "price"},
        
        # 7. Underscored
        {"page_size": 20, "page": 1},
    ]
    
    for i, p in enumerate(payloads):
        if try_payload(p, f"Attempt {i+1}"):
            break

if __name__ == "__main__":
    main()
