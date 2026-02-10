import requests
import config
import logging
import json

logging.basicConfig(level=logging.INFO)

def try_payload(payload, label):
    print(f"\n--- {label} ---")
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
        "User-Agent": "Mozilla/5.0"
    }
    
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=5)
        print(f"Payload: {json.dumps(payload)}")
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("SUCCESS!")
            return True
        else:
            print(f"Error: {resp.text[:300]}")
            return False
    except Exception as e:
        print(f"Exception: {e}")
        return False

def main():
    if not config.MRKT_AUTH_TOKEN: return

    payloads = [
        # 1. PascalCase All
        {
            "ModelNames": [],
            "SymbolNames": [],
            "BackdropNames": [],
            "CollectionNames": [],
            "Page": 1,
            "Limit": 20,
            "Sort": "price_asc"
        },
        # 2. PascalCase All but 'sort'
        {
            "ModelNames": [],
            "SymbolNames": [],
            "BackdropNames": [],
            "CollectionNames": [],
            "Page": 1,
            "Limit": 20
        },
        # 3. Null values
        {
            "ModelNames": None,
            "SymbolNames": None,
            "BackdropNames": None,
            "CollectionNames": None,
            "page": 1,
            "limit": 20,
            "sort": "price_asc"
        },
        # 4. Standard Casing but nulls
        {
            "ModelNames": None,
            "SymbolNames": None,
            "BackdropNames": None,
            "CollectionNames": None,
            "page": 1,
            "limit": 20
        }
    ]
    
    for i, p in enumerate(payloads):
        if try_payload(p, f"Attempt {i+1}"):
            break

if __name__ == "__main__":
    main()
