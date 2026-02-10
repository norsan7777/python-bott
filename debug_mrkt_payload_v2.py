import requests
import config
import logging
import json

logging.basicConfig(level=logging.INFO)

def main():
    if not config.MRKT_AUTH_TOKEN:
        print("No token.")
        return

    url = "https://api.tgmrkt.io/api/v1/gifts/saling"
    token = config.MRKT_AUTH_TOKEN.strip()
    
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
    
    # Payload based on error message hints
    payload = {
        "ModelNames": [],
        "SymbolNames": [],
        "BackdropNames": [],
        "CollectionNames": [],
        "page": 1,
        "limit": 20,
        "sort": "price_asc"
    }
    
    print(f"Testing Payload: {json.dumps(payload, indent=2)}")
    
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("SUCCESS!")
            try:
                data = resp.json()
                print("Keys:", data.keys())
                # Save sample
                with open("debug_mrkt_success.json", "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            except:
                print("Body:", resp.text)
        else:
            print(f"Error: {resp.text}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    main()
