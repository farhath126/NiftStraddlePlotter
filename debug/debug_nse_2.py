import requests
import time

def get_headers():
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Referer": "https://www.nseindia.com/option-chain",
    }

s = requests.Session()
s.headers.update(get_headers())

print("1. Getting Cookies...")
try:
    r = s.get("https://www.nseindia.com", timeout=10)
    print(f"   Status: {r.status_code}")
    print(f"   Cookies: {list(s.cookies.get_dict().keys())}")
except Exception as e:
    print(f"   Error: {e}")

time.sleep(2)

print("2. Fetching Data...")
url = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"
try:
    r = s.get(url, timeout=10)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        if 'records' in data:
            print("   SUCCESS: Got records!")
            print(f"   Spot: {data['records'].get('underlyingValue')}")
        else:
            print("   FAIL: Empty JSON or no records.")
            print(f"   Keys: {list(data.keys())}")
    else:
        print("   FAIL: Non-200 status.")
except Exception as e:
    print(f"   Error: {e}")
