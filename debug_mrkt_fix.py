import requests
import config
import logging
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("debug_mrkt")

def try_request(method, url, headers, json_data=None, label="Test"):
    print(f"\n--- {label} ---")
    print(f"{method} {url}")
    # print(f"Headers: {json.dumps(headers, indent=2)}") # Careful printing secrets
    masked_headers = headers.copy()
    if "Authorization" in masked_headers:
        masked_headers["Authorization"] = masked_headers["Authorization"][:15] + "..."
    if "X-Auth-Token" in masked_headers:
        masked_headers["X-Auth-Token"] = masked_headers["X-Auth-Token"][:15] + "..."
        
    print(f"Headers (Masked): {masked_headers}")
    
    try:
        if method == "POST":
            resp = requests.post(url, headers=headers, json=json_data, timeout=10)
        else:
            resp = requests.get(url, headers=headers, timeout=10)
            
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.text[:500]}")
        return resp.status_code == 200
    except Exception as e:
        print(f"Exception: {e}")
        return False

def main():
    token = config.MRKT_AUTH_TOKEN
    if not token:
        print("MISSING MRKT_AUTH_TOKEN")
        return

    base_url = "https://api.tgmrkt.io/api/v1/gifts/saling"
    
    # Payload
    payload = {"page": 1, "limit": 20, "sort": "price_asc"}
    
    # 1. Standard approach (what api_clients does)
    headers = {
        "Authorization": token, 
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://cdn.tgmrkt.io",
        "Referer": "https://cdn.tgmrkt.io/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try_request("POST", base_url, headers, payload, "1. Standard provided token")
    
    # 2. Force Bearer if not present
    if not token.lower().startswith("bearer"):
        headers["Authorization"] = f"Bearer {token}"
        try_request("POST", base_url, headers, payload, "2. Forced Bearer prefix")
        
    # 3. Try as tma (if looks like init data)
    # usually X-Auth-Token or just Authorization: tma <data>
    if "query_id" in token or "user=" in token:
        headers["Authorization"] = f"tma {token}"
        try_request("POST", base_url, headers, payload, "3. Try as tma prefix")
        
    # 4. Try GET request just in case
    try_request("GET", "https://api.tgmrkt.io/api/v1/gifts", headers, None, "4. Try GET /gifts list")

if __name__ == "__main__":
    main()
