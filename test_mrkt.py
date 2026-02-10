import os, requests, json
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

URL = "https://api.tgmrkt.io/api/v1/gifts/saling"
AUTH = os.getenv("MRKT_AUTH_TOKEN","").strip()
if not AUTH:
    raise SystemExit("MRKT_AUTH_TOKEN missing")

headers = {
    "Authorization": AUTH,
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Origin": "https://cdn.tgmrkt.io",
    "Referer": "https://cdn.tgmrkt.io/",
    "User-Agent": "Mozilla/5.0",
}

payload = {
    "count": 20,
    "cursor": "",
    "collectionNames": [],
    "modelNames": [],
    "backdropNames": [],
    "symbolNames": [],
    "craftable": None,
    "giftType": None,
    "isNew": None,
    "isPremarket": None,
    "isTransferable": None,
    "lowToHigh": False,
    "luckyBuy": None,
    "maxPrice": None,
    "minPrice": None,
    "number": None,
    "ordering": "None",
    "query": None,
    "removeSelfSales": None,
}

r = requests.post(URL, headers=headers, json=payload, timeout=20)
print("STATUS:", r.status_code)
print("BODY (first 800):", r.text[:800])

r.raise_for_status()
data = r.json()

print("\nTop keys:", list(data.keys())[:20] if isinstance(data, dict) else type(data))
# Try common containers
items = None
if isinstance(data, dict):
    for k in ("items","data","result","list","gifts"):
        if k in data and isinstance(data[k], list):
            items = data[k]
            print("Container:", k, "len:", len(items))
            break

if items is None and isinstance(data, list):
    items = data
    print("List len:", len(items))

if items:
    print("\nFirst item sample:\n", json.dumps(items[0], ensure_ascii=False, indent=2)[:1200])
else:
    print("\nNo items detected; show full JSON (truncated):")
    print(json.dumps(data, ensure_ascii=False)[:1200])
