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
        "User-Agent": "Mozilla/5.0"
    }
    
    # Empty payload triggered the detailed validation error before
    payload = {}
    
    print("Sending empty payload to get full validation errors...")
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"Status: {resp.status_code}")
        print("FULL RESPONSE BODY:")
        print(resp.text)
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    main()
