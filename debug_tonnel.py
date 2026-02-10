import asyncio
import httpx
import json

# The exact user_auth from user
user_auth = "user=%7B%22id%22%3A1615649626%2C%22first_name%22%3A%22Solu%22%2C%22last_name%22%3A%22%22%2C%22username%22%3A%22solu7go%22%2C%22language_code%22%3A%22en%22%2C%22allows_write_to_pm%22%3Atrue%2C%22photo_url%22%3A%22https%3A%5C%2F%5C%2Ft.me%5C%2Fi%5C%2Fuserpic%5C%2F320%5C%2F-syxbAB4yuLlXhFz98PgNyDhBj1qdPEwZtrCIjd2d1w.svg%22%7D&chat_instance=-3341614836666758522&chat_type=sender&auth_date=1770544245&signature=CmHfOnfpmcrAODgpHSvbTPgRIm9bZGcP00TOkOaVSUGEa0AzmTImv1dTHCx_EHYijFwizE9DrpXFv5ZIxKX_BA&hash=1afd61f45e01741962d12bdd5875872341a09b61b455d04973e512c09e6a5f61"

async def test():
    url = "https://gifts2.tonnel.network/api/pageGifts"
    
    headers = {
        "Accept": "*/*",
        "Content-Type": "application/json",
        "Origin": "https://marketplace.tonnel.network",
        "Referer": "https://marketplace.tonnel.network/",
        "Accept-Language": "en-US,en;q=0.9,ar;q=0.8,ar-AE;q=0.7,tr;q=0.6",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    payload = {
        "page": 1,
        "limit": 5,
        "sort": "{\"message_post_time\":-1,\"gift_id\":-1}",
        "filter": "{\"price\":{\"$exists\":true},\"buyer\":{\"$exists\":false},\"asset\":\"TON\"}",
        "price_range": None,
        "ref": 0,
        "user_auth": user_auth
    }
    
    print("Testing TONNEL API with debug...")
    print(f"URL: {url}")
    print(f"Payload keys: {list(payload.keys())}")
    print(f"user_auth length: {len(user_auth)}")
    print()
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(url, json=payload, headers=headers)
            
            print(f"Status Code: {response.status_code}")
            print(f"Response Headers: {dict(response.headers)}")
            print()
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ SUCCESS!")
                print(f"Response keys: {list(data.keys())}")
                
                # Try to find items
                items = data.get("data", data.get("gifts", data if isinstance(data, list) else []))
                print(f"Items found: {len(items)}")
                
                if items:
                    print(f"\nFirst item keys: {list(items[0].keys())}")
                    print(f"First item gift_id: {items[0].get('gift_id')}")
                    print(f"First item name: {items[0].get('name')}")
            else:
                print(f"❌ ERROR: {response.status_code}")
                print(f"Response text: {response.text[:500]}")
                
        except Exception as e:
            print(f"❌ Exception: {e}")

if __name__ == "__main__":
    asyncio.run(test())
