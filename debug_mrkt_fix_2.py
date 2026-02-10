import requests
import config
import logging
import json

logging.basicConfig(level=logging.INFO)

def try_req(method, url, headers, json_data=None, label=""):
    print(f"\n[{label}] {method} {url}")
    try:
        resp = requests.request(method, url, headers=headers, json=json_data, timeout=5)
        print(f"Status: {resp.status_code}")
        if resp.status_code != 404 and resp.status_code != 405:
            print(f"Body: {resp.text[:200]}")
        else:
            print("Not Found / Not Allowed")
    except Exception as e:
        print(f"Error: {e}")

def main():
    token = config.MRKT_AUTH_TOKEN
    if not token: return
    
    base_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://cdn.tgmrkt.io",
        "Referer": "https://cdn.tgmrkt.io/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    payload = {"page": 1, "limit": 20, "sort": "price_asc"}
    
    # Header Variants
    auth_headers = {
        "Standard": {"Authorization": token},
        "Bearer": {"Authorization": f"Bearer {token}"},
        "X-Auth": {"X-Auth-Token": token},
        "X-Web-Auth": {"X-Web-Auth": token}
    }
    
    # Endpoint Variants
    endpoints = [
        "/api/v1/gifts/saling",
        "/api/v1/gifts/selling",
        "/api/v1/gifts/list",
        "/api/v1/gifts",
        "/api/v1/market/gifts"
    ]
    
    print("--- BRUTE FORCE CHECK ---")
    
    # 1. Check OPTIONS on base to see valid methods
    try_req("OPTIONS", "https://api.tgmrkt.io/api/v1/gifts/saling", base_headers, label="OPTIONS Check")
    
    # 2. Iterate
    for ep in endpoints:
        url = f"https://api.tgmrkt.io{ep}"
        for name, h in auth_headers.items():
            full_headers = base_headers.copy()
            full_headers.update(h)
            try_req("POST", url, full_headers, payload, label=f"{name} -> {ep}")

if __name__ == "__main__":
    main()
